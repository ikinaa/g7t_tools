"""Named MySQL / MariaDB connection definitions.

Each connection is stored in its own JSON file in config/db_connections/,
named after the connection (e.g. "Production.json"), so a single connection
can be handed to someone else by copying one file:

    {
      "format_version": 1,
      "name": "Production",
      "host": "db.example.lan",
      "port": 3306,
      "user": "app",
      "password": "dpapi:...",   # see g7t.utils.secret
      "database": "inventory"
    }

Passwords are kept decrypted in memory only. If a stored password cannot be
decrypted (it was saved by another Windows user or on another computer), the
connection is still loaded, flagged with `password_unreadable`, and its
original encrypted value is written back unchanged until a new password is
entered.
"""

from dataclasses import dataclass, field, replace

from ..config import paths
from ..config.settings_store import (
    FORMAT_VERSION,
    ConfigError,
    delete_file,
    move_aside,
    read_json,
    write_json_atomic,
)
from ..utils import secret
from ..utils.filenames import safe_file_stem, unique_json_path
from . import legacy_migration

DEFAULT_PORT = 3306


class InvalidConnectionError(ValueError):
    """Raised for invalid or conflicting connection data."""


@dataclass
class DbConnection:
    name: str
    host: str
    port: int = DEFAULT_PORT
    user: str = ""
    password: str = ""  # plain text in memory
    database: str = ""
    # Set when the stored password could not be decrypted on this account.
    password_unreadable: bool = field(default=False, compare=False, repr=False)
    # The stored (encrypted) password, kept so it is not lost when unreadable.
    stored_password: str = field(default="", compare=False, repr=False)

    def validate(self):
        """Raise InvalidConnectionError if a field is missing or invalid."""
        if not self.name.strip():
            raise InvalidConnectionError("Name is required.")
        if not self.host.strip():
            raise InvalidConnectionError("Host is required.")
        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise InvalidConnectionError("Port must be a number between 1 and 65535.")
        if not self.user.strip():
            raise InvalidConnectionError("User is required.")

    def to_dict(self):
        if self.password_unreadable and not self.password:
            stored = self.stored_password  # keep the value we could not decrypt
        else:
            stored = secret.protect(self.password)
        return {
            "format_version": FORMAT_VERSION,
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": stored,
            "database": self.database,
        }

    @classmethod
    def from_dict(cls, data, fallback_name=""):
        """Build a connection from stored data (never fails on the password)."""
        stored = str(data.get("password", "") or "")
        unreadable = False
        try:
            password = secret.unprotect(stored)
        except secret.SecretError:
            password = ""
            unreadable = True
        try:
            port = int(data.get("port", DEFAULT_PORT))
        except (TypeError, ValueError):
            port = DEFAULT_PORT
        return cls(
            name=str(data.get("name") or fallback_name).strip(),
            host=str(data.get("host", "")),
            port=port,
            user=str(data.get("user", "")),
            password=password,
            database=str(data.get("database", "")),
            password_unreadable=unreadable,
            stored_password=stored if unreadable else "",
        )


class ConnectionManager:
    """Keeps the named connections; each change is written to its own file."""

    def __init__(self, directory=None):
        self.directory = directory or paths.db_connections_dir()
        self._entries = {}       # casefolded name -> (DbConnection, Path)
        self.warnings = []       # problems found while loading
        self.notices = []        # informational messages (e.g. migration)
        self.unreadable = []     # names whose password could not be decrypted

    # --- loading -----------------------------------------------------------

    def load(self):
        """Load all connection files (migrating the v0.3.0 file first)."""
        self._entries = {}
        self.warnings, self.notices, self.unreadable = [], [], []

        if self.directory == paths.db_connections_dir():
            result = legacy_migration.migrate_if_needed(
                paths.legacy_config_file(), self.directory
            )
            if result.notice:
                self.notices.append(result.notice)
            self.warnings.extend(result.warnings)

        if not self.directory.exists():
            return self

        for path in sorted(self.directory.glob("*.json"), key=lambda p: p.name.casefold()):
            try:
                data = read_json(path)
            except ConfigError as exc:
                self._set_aside(path, exc)
                continue
            conn = DbConnection.from_dict(data, fallback_name=path.stem)
            key = conn.name.casefold()
            if key in self._entries:
                self.warnings.append(
                    f"{path.name}: ignored, a connection named '{conn.name}' "
                    f"is already defined in {self._entries[key][1].name}."
                )
                continue
            self._entries[key] = (conn, path)
        self._update_unreadable()
        return self

    def _set_aside(self, path, exc):
        try:
            backup = move_aside(path, "corrupt")
            self.warnings.append(f"{exc}\nThe file was renamed to {backup.name}.")
        except ConfigError as move_exc:
            self.warnings.append(f"{exc}\n{move_exc}")

    # --- queries -----------------------------------------------------------

    def names(self):
        return sorted((c.name for c, _ in self._entries.values()), key=str.casefold)

    def get(self, name):
        """Return a copy of the named connection, or None."""
        entry = self._entries.get((name or "").strip().casefold())
        return replace(entry[0]) if entry else None

    def file_path(self, name):
        entry = self._entries.get((name or "").strip().casefold())
        return entry[1] if entry else None

    # --- changes (each one written immediately) ----------------------------

    def upsert(self, conn, original_name=None):
        """Add a new connection, or update/rename an existing one.

        `original_name` is the name the connection had before editing
        (None for a new connection). Names are unique, case-insensitive.
        """
        conn = replace(conn, name=conn.name.strip(), host=conn.host.strip(),
                       user=conn.user.strip(), database=conn.database.strip(),
                       password_unreadable=False, stored_password="")
        conn.validate()

        key = conn.name.casefold()
        original_key = original_name.strip().casefold() if original_name else None
        original = self._entries.get(original_key) if original_key else None
        if key in self._entries and key != original_key:
            raise InvalidConnectionError(f"A connection named '{conn.name}' already exists.")

        old_path = None
        if original:
            old_conn, old_path = original
            if old_conn.password_unreadable and not conn.password:
                # No new password entered: keep the encrypted value as it was.
                conn.password_unreadable = True
                conn.stored_password = old_conn.stored_password

        stem = safe_file_stem(conn.name)
        if old_path is not None and old_path.stem.casefold() == stem.casefold():
            path = old_path
        else:
            path = unique_json_path(self.directory, stem, exclude=old_path)

        write_json_atomic(path, conn.to_dict())
        if original:
            del self._entries[original_key]
        self._entries[key] = (conn, path)
        self._update_unreadable()

        if old_path is not None and old_path != path:
            delete_file(old_path)  # renamed: remove the old file
        return replace(conn)

    def delete(self, name):
        key = (name or "").strip().casefold()
        entry = self._entries.get(key)
        if not entry:
            return
        delete_file(entry[1])
        del self._entries[key]
        self._update_unreadable()

    def _update_unreadable(self):
        self.unreadable = sorted(
            (c.name for c, _ in self._entries.values() if c.password_unreadable),
            key=str.casefold,
        )
