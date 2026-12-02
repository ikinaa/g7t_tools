"""Named MySQL / MariaDB connection definitions.

Connections are stored in the `db_connections` section of the JSON
configuration file. Each entry looks like:

    {
      "name": "Production",
      "host": "db.example.lan",
      "port": 3306,
      "user": "app",
      "password": "dpapi:...",   # see g7t.utils.secret
      "database": "inventory"
    }

Passwords are kept decrypted in memory only; they are encrypted when saved.
"""

from dataclasses import dataclass, replace

from ..config.settings_store import SettingsStore
from ..utils import secret

SECTION = "db_connections"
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
        return {
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": secret.protect(self.password),
            "database": self.database,
        }

    @classmethod
    def from_dict(cls, data):
        """Build a connection from stored data.

        Returns (connection, warning). If the password cannot be decrypted the
        connection is still returned, with an empty password and a warning.
        """
        warning = None
        try:
            password = secret.unprotect(data.get("password", ""))
        except secret.SecretError as exc:
            password = ""
            warning = f"Connection '{data.get('name', '?')}': {exc}"
        try:
            port = int(data.get("port", DEFAULT_PORT))
        except (TypeError, ValueError):
            port = DEFAULT_PORT
        conn = cls(
            name=str(data.get("name", "")),
            host=str(data.get("host", "")),
            port=port,
            user=str(data.get("user", "")),
            password=password,
            database=str(data.get("database", "")),
        )
        return conn, warning


class ConnectionManager:
    """Keeps the list of named connections and persists it via SettingsStore."""

    def __init__(self, store=None):
        self.store = store or SettingsStore()
        self._connections = []
        self.warnings = []

    def load(self):
        """Load connections from the configuration file."""
        self.store.load()
        self.warnings = [self.store.load_warning] if self.store.load_warning else []
        self._connections = []
        for item in self.store.get_section(SECTION, []) or []:
            if not isinstance(item, dict):
                continue
            conn, warning = DbConnection.from_dict(item)
            if warning:
                self.warnings.append(warning)
            if conn.name:
                self._connections.append(conn)
        self._sort()
        return self

    def save(self):
        """Write all connections to the configuration file."""
        self.store.set_section(SECTION, [c.to_dict() for c in self._connections])
        self.store.save()

    # --- queries -----------------------------------------------------------

    def names(self):
        return [c.name for c in self._connections]

    def get(self, name):
        """Return a copy of the named connection, or None."""
        index = self._index_of(name)
        return replace(self._connections[index]) if index is not None else None

    # --- changes (each one saved immediately) ------------------------------

    def upsert(self, conn, original_name=None):
        """Add a new connection, or update/rename an existing one.

        `original_name` is the name the connection had before editing
        (None for a new connection). Names are unique, case-insensitive.
        """
        conn = replace(conn, name=conn.name.strip(), host=conn.host.strip(),
                       user=conn.user.strip(), database=conn.database.strip())
        conn.validate()

        existing = self._index_of(conn.name)
        original = self._index_of(original_name) if original_name else None
        if existing is not None and existing != original:
            raise InvalidConnectionError(f"A connection named '{conn.name}' already exists.")

        backup = list(self._connections)
        if original is not None:
            self._connections[original] = conn
        else:
            self._connections.append(conn)
        self._sort()
        try:
            self.save()
        except Exception:
            self._connections = backup
            raise
        return conn

    def delete(self, name):
        index = self._index_of(name)
        if index is None:
            return
        backup = list(self._connections)
        del self._connections[index]
        try:
            self.save()
        except Exception:
            self._connections = backup
            raise

    # --- helpers -----------------------------------------------------------

    def _index_of(self, name):
        if name is None:
            return None
        key = name.strip().casefold()
        for i, c in enumerate(self._connections):
            if c.name.casefold() == key:
                return i
        return None

    def _sort(self):
        self._connections.sort(key=lambda c: c.name.casefold())
