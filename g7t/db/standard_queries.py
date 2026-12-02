"""Predefined ("standard") SQL queries.

The queries are stored in config/standard_queries.json so they can be
edited or extended without changing the code:

    {
      "format_version": 1,
      "queries": [
        {"name": "Last 100 events",
         "sql": "SELECT * FROM g7tdb.app_log order by TS desc limit 100;"}
      ],
      "defaults_added": ["Last 100 events"]
    }

If the file does not exist it is created with DEFAULT_QUERIES.

When a new version of the app brings new default queries, they are appended
to an existing file once. "defaults_added" records which defaults have
already been added, so a default query the user deleted (or renamed) is not
added again.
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


# Order here = order in the dropdown for a new file; new defaults go at the end.
DEFAULT_QUERIES = (
    StandardQuery(
        "Last 100 events",
        "SELECT * FROM g7tdb.app_log order by TS desc limit 100;",
    ),
    StandardQuery(
        "Last analyses",
        "SELECT * FROM g7tdb.analysis order by a_ts desc limit 100;",
    ),
    StandardQuery("Sieves", "SELECT * FROM g7tdb.sieve;"),
    StandardQuery("Users", "SELECT * FROM g7tdb.users;"),
    StandardQuery(
        "Products",
        "SELECT Product_Code, Product_Code_Minera, Product, Granularity, Value, "
        "Sieving_Aid, Sample_Range FROM product;",
    ),
)


def _to_file_data(queries, defaults_added):
    return {
        "format_version": FORMAT_VERSION,
        "queries": [{"name": q.name, "sql": q.sql} for q in queries],
        "defaults_added": list(defaults_added),
    }


def _parse_queries(data, file_name, warnings):
    queries, seen = [], set()
    for index, item in enumerate(data.get("queries", []) or [], start=1):
        if not isinstance(item, dict):
            warnings.append(f"{file_name}: entry {index} is not an object - skipped.")
            continue
        name = str(item.get("name", "")).strip()
        sql = str(item.get("sql", "")).strip()
        if not name or not sql:
            warnings.append(f"{file_name}: entry {index} has no name or no SQL - skipped.")
            continue
        if name.casefold() in seen:
            warnings.append(f"{file_name}: duplicate query name '{name}' - skipped.")
            continue
        seen.add(name.casefold())
        queries.append(StandardQuery(name, sql))
    return queries


def _defaults_added(data):
    """Names of defaults already handled for this file.

    Files written before "defaults_added" existed (v0.5.0) only ever received
    the first default, so it counts as added; the others are new to them.
    """
    recorded = data.get("defaults_added")
    if isinstance(recorded, list):
        return [str(n) for n in recorded]
    return [DEFAULT_QUERIES[0].name]


def load_standard_queries(path=None):
    """Return (queries, warnings, added_names).

    - A missing file is created with DEFAULT_QUERIES.
    - Defaults not yet recorded in "defaults_added" are appended to the file
      once (unless a query with that name already exists); `added_names`
      lists them so the UI can mention it.
    - An unreadable file is renamed to `<name>.corrupt-<timestamp>` and the
      defaults are used (and written to a new file).
    - Entries without a name or SQL, and duplicate names, are skipped with a warning.
    """
    path = path or paths.standard_queries_file()
    warnings = []

    if path.exists():
        try:
            data = read_json(path)
        except ConfigError as exc:
            try:
                backup = move_aside(path, "corrupt")
                warnings.append(f"{exc}\nThe file was renamed to {backup.name}; "
                                "the default queries are used.")
            except ConfigError as move_exc:
                warnings.append(f"{exc}\n{move_exc}")
                return list(DEFAULT_QUERIES), warnings, []
            data = None
    else:
        data = None

    if data is None:  # new (or replaced) file
        queries = list(DEFAULT_QUERIES)
        try:
            write_json_atomic(path, _to_file_data(queries, [q.name for q in queries]))
        except ConfigError as exc:
            warnings.append(f"Could not create {path.name}: {exc}")
        return queries, warnings, []

    queries = _parse_queries(data, path.name, warnings)
    defaults_added = _defaults_added(data)
    handled = {n.casefold() for n in defaults_added}
    existing = {q.name.casefold() for q in queries}

    added = []
    for default in DEFAULT_QUERIES:
        if default.name.casefold() in handled:
            continue
        defaults_added.append(default.name)
        if default.name.casefold() not in existing:
            queries.append(default)
            added.append(default.name)

    if defaults_added != data.get("defaults_added"):
        # Rewrite only when something changed. The user's entries are kept
        # exactly as they were (including any skipped as invalid), as are
        # any other keys in the file; new defaults are appended.
        raw_entries = data.get("queries", []) or []
        new_entries = list(raw_entries) + [{"name": q.name, "sql": q.sql}
                                           for q in DEFAULT_QUERIES if q.name in added]
        out = dict(data)
        out["format_version"] = FORMAT_VERSION
        out["queries"] = new_entries
        out["defaults_added"] = defaults_added
        try:
            write_json_atomic(path, out)
        except ConfigError as exc:
            warnings.append(f"Could not update {path.name}: {exc}")
    return queries, warnings, added
