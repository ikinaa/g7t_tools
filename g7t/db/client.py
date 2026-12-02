"""Connecting to MySQL / MariaDB servers.

Uses PyMySQL (pure Python, no compiler or client libraries needed). It is
imported only when a connection is made, so the rest of the application
still works if it is not installed.
"""

import time
from dataclasses import dataclass, field

CONNECT_TIMEOUT = 5   # seconds
READ_TIMEOUT = 15     # seconds, for the connection test
QUERY_TIMEOUT = 120   # seconds, for running queries
MAX_ROWS = 10000      # rows fetched at most per query (protects memory and the UI)

# Schemas created by the server itself.
SYSTEM_SCHEMAS = {"information_schema", "mysql", "performance_schema", "sys"}


class DbClientError(Exception):
    """Raised when a connection or query fails; the message is user-readable."""


@dataclass
class ConnectionTestResult:
    server_version: str
    databases: list = field(default_factory=list)  # names visible to the user
    default_database_found: bool = True  # False if the configured database is not visible


@dataclass
class QueryResult:
    columns: list = field(default_factory=list)  # empty if the statement returns no rows
    rows: list = field(default_factory=list)     # list of tuples
    truncated: bool = False                      # True if more than MAX_ROWS rows existed
    affected_rows: int = 0                       # for statements without a result set
    elapsed: float = 0.0                         # seconds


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


def _connect(conn, use_database, timeout):
    """Open a PyMySQL connection or raise DbClientError."""
    pymysql = _import_driver()
    try:
        return pymysql.connect(
            host=conn.host,
            port=conn.port,
            user=conn.user,
            # As UTF-8 bytes: PyMySQL would otherwise encode a str as latin-1
            # and fail on characters such as "€".
            password=conn.password.encode("utf-8"),
            database=(conn.database or None) if use_database else None,
            connect_timeout=CONNECT_TIMEOUT,
            read_timeout=timeout,
            write_timeout=timeout,
            charset="utf8mb4",
        )
    except DbClientError:
        raise
    except Exception as exc:  # driver raises several unrelated types
        raise DbClientError(_friendly_error(exc)) from exc


def _close(db):
    try:
        db.close()
    except Exception:
        pass


def test_connection(conn):
    """Connect with the given DbConnection and list the visible databases.

    The connection is made without selecting a database, so the list is
    returned even if the configured default database does not exist.
    """
    db = _connect(conn, use_database=False, timeout=READ_TIMEOUT)
    try:
        with db.cursor() as cur:
            cur.execute("SELECT VERSION()")
            version = cur.fetchone()[0]
            cur.execute("SHOW DATABASES")
            databases = sorted((row[0] for row in cur.fetchall()), key=str.casefold)
    except Exception as exc:
        raise DbClientError(_friendly_error(exc)) from exc
    finally:
        _close(db)

    found = True
    if conn.database:
        found = conn.database.casefold() in (d.casefold() for d in databases)
    return ConnectionTestResult(version, databases, found)


def run_query(conn, sql, max_rows=MAX_ROWS):
    """Run one SQL statement and return its result.

    The connection's default database (if any) is selected, so queries may
    use unqualified table names. At most `max_rows` rows are fetched.
    Nothing is committed: the connection is closed without COMMIT, so a
    data-changing statement on a transactional (InnoDB) table is rolled back.
    """
    db = _connect(conn, use_database=True, timeout=QUERY_TIMEOUT)
    started = time.perf_counter()
    try:
        with db.cursor() as cur:
            affected = cur.execute(sql)
            if cur.description is None:  # INSERT/UPDATE/SET/... - no result set
                return QueryResult(affected_rows=affected or 0,
                                   elapsed=time.perf_counter() - started)
            columns = [d[0] for d in cur.description]
            rows = list(cur.fetchmany(max_rows + 1))
            truncated = len(rows) > max_rows
            return QueryResult(
                columns=columns,
                rows=rows[:max_rows],
                truncated=truncated,
                elapsed=time.perf_counter() - started,
            )
    except Exception as exc:
        raise DbClientError(_friendly_error(exc)) from exc
    finally:
        _close(db)
