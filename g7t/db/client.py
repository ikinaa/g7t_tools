"""Connecting to MySQL / MariaDB servers.

Uses PyMySQL (pure Python, no compiler or client libraries needed). It is
imported only when a connection is made, so the rest of the application
still works if it is not installed.
"""

from dataclasses import dataclass, field

CONNECT_TIMEOUT = 5  # seconds
READ_TIMEOUT = 15    # seconds

# Schemas created by the server itself.
SYSTEM_SCHEMAS = {"information_schema", "mysql", "performance_schema", "sys"}


class DbClientError(Exception):
    """Raised when a connection or query fails; the message is user-readable."""


@dataclass
class ConnectionTestResult:
    server_version: str
    databases: list = field(default_factory=list)  # names visible to the user
    default_database_found: bool = True  # False if the configured database is not visible


def _import_driver():
    try:
        import pymysql
    except ImportError as exc:
        raise DbClientError(
            "The PyMySQL package is not installed.\n\n"
            "Install it with:\n    pip install -r requirements.txt"
        ) from exc
    return pymysql


def _friendly_error(exc):
    """Turn a driver exception into a readable message."""
    text = str(exc)
    if "cryptography" in text:
        return (
            f"{text}\n\nThis MySQL account uses sha256/caching_sha2 authentication, "
            "which needs the 'cryptography' package:\n    pip install cryptography"
        )
    args = getattr(exc, "args", ())
    if len(args) >= 2 and isinstance(args[0], int):
        return f"Error {args[0]}: {args[1]}"
    return text or exc.__class__.__name__


def test_connection(conn):
    """Connect with the given DbConnection and list the visible databases.

    The connection is made without selecting a database, so the list is
    returned even if the configured default database does not exist.
    """
    pymysql = _import_driver()
    try:
        db = pymysql.connect(
            host=conn.host,
            port=conn.port,
            user=conn.user,
            # As UTF-8 bytes: PyMySQL would otherwise encode a str as latin-1
            # and fail on characters such as "€".
            password=conn.password.encode("utf-8"),
            connect_timeout=CONNECT_TIMEOUT,
            read_timeout=READ_TIMEOUT,
            write_timeout=READ_TIMEOUT,
            charset="utf8mb4",
        )
    except Exception as exc:  # driver raises several unrelated types
        raise DbClientError(_friendly_error(exc)) from exc

    try:
        with db.cursor() as cur:
            cur.execute("SELECT VERSION()")
            version = cur.fetchone()[0]
            cur.execute("SHOW DATABASES")
            databases = sorted((row[0] for row in cur.fetchall()), key=str.casefold)
    except Exception as exc:
        raise DbClientError(_friendly_error(exc)) from exc
    finally:
        try:
            db.close()
        except Exception:
            pass

    found = True
    if conn.database:
        found = conn.database.casefold() in (d.casefold() for d in databases)
    return ConnectionTestResult(version, databases, found)
