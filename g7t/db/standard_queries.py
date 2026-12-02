"""Predefined ("standard") SQL queries.

The queries are stored in config/standard_queries.json so they can be
edited or extended without changing the code:

    {
      "format_version": 1,
      "queries": [
        {"name": "Last 100 events",
         "sql": "SELECT * FROM g7tdb.app_log order by TS desc limit 100;"}
      ]
    }

If the file does not exist it is created with the default queries below.
"""

from dataclasses import dataclass

from ..config import paths
from ..config.settings_store import (
    FORMAT_VERSION,
    ConfigError,
    move_aside,
    read_json,
    write_json_atomic,
)


@dataclass(frozen=True)
class StandardQuery:
    name: str
    sql: str


DEFAULT_QUERIES = (
    StandardQuery(
        "Last 100 events",
        "SELECT * FROM g7tdb.app_log order by TS desc limit 100;",
    ),
)


def _to_file_data(queries):
    return {
        "format_version": FORMAT_VERSION,
        "queries": [{"name": q.name, "sql": q.sql} for q in queries],
    }


def load_standard_queries(path=None):
    """Return (queries, warnings).

    A missing file is created with DEFAULT_QUERIES. An unreadable file is
    renamed to `<name>.corrupt-<timestamp>` and the defaults are used.
    Entries without a name or SQL, and duplicate names, are skipped with a warning.
    """
    path = path or paths.standard_queries_file()
    warnings = []

    if not path.exists():
        try:
            write_json_atomic(path, _to_file_data(DEFAULT_QUERIES))
        except ConfigError as exc:
            warnings.append(f"Could not create {path.name}: {exc}")
        return list(DEFAULT_QUERIES), warnings

    try:
        data = read_json(path)
    except ConfigError as exc:
        try:
            backup = move_aside(path, "corrupt")
            warnings.append(f"{exc}\nThe file was renamed to {backup.name}; "
                            "the default queries are used.")
        except ConfigError as move_exc:
            warnings.append(f"{exc}\n{move_exc}")
        return list(DEFAULT_QUERIES), warnings

    queries, seen = [], set()
    for index, item in enumerate(data.get("queries", []) or [], start=1):
        if not isinstance(item, dict):
            warnings.append(f"{path.name}: entry {index} is not an object - skipped.")
            continue
        name = str(item.get("name", "")).strip()
        sql = str(item.get("sql", "")).strip()
        if not name or not sql:
            warnings.append(f"{path.name}: entry {index} has no name or no SQL - skipped.")
            continue
        if name.casefold() in seen:
            warnings.append(f"{path.name}: duplicate query name '{name}' - skipped.")
            continue
        seen.add(name.casefold())
        queries.append(StandardQuery(name, sql))
    return queries, warnings
