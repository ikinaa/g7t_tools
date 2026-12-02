# Changelog

All notable changes to g7t Tools are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.6.1] - 2026-12-02

### Added
- New standard query "Products" – `SELECT Product_Code, Product_Code_Minera, Product, Granularity, Value, Sieving_Aid, Sample_Range FROM product;` (the table name is not prefixed with a schema, so it uses the database set in the selected DB connection). Added automatically at the end of an existing `config/standard_queries.json`.

## [0.6.0] - 2026-12-02

### Added
- Status bar of the Standard Queries window: separate field at the bottom right showing the number of rows returned by the last query ("Rows: 100"; "Rows: 10 000+ (limit)" when the result was cut; "Rows: 0" for statements without a result set).
- New standard queries:
  - "Last analyses" – `SELECT * FROM g7tdb.analysis order by a_ts desc limit 100;`
  - "Sieves" – `SELECT * FROM g7tdb.sieve;`
  - "Users" – `SELECT * FROM g7tdb.users;`
- New default queries are added automatically to an existing `config/standard_queries.json` (once, at the end of the list); the status bar says which ones were added.

### Technical
- `standard_queries.json` gets a `defaults_added` list recording which default queries have already been added, so a default query that was deleted or renamed is not added again. Files from v0.5.0 (without the list) receive the three new queries. Existing entries and any other keys in the file are kept unchanged.
- `load_standard_queries()` now returns `(queries, warnings, added_names)`.

## [0.5.0] - 2026-12-02

### Added
- "Standard Queries" button on the main window (below Config) opening a new Standard Queries window:
  - dropdowns to choose the DB connection and the query, an "Exec" button (also F5), the SQL of the selected query shown read-only, and a scrollable result table with a status bar (row count, duration).
  - queries run in the background; the window stays responsive. Errors (e.g. unknown table, missing rights, wrong password) are shown with the server's error code; the previous result stays visible.
  - connections with an unreadable password are refused with "Invalid password for DB connection '…' – please re-enter it in Config."
  - the connection list is re-read when the dropdown is opened and before each run, so changes made in Config are picked up.
- Hand-editing of the SQL: the pen button (✎) next to the SQL makes it editable; Exec (or F5 / Ctrl+Enter) then runs the SQL as modified, and the status bar shows "(modified)". Edits are not saved to the query file; ↺ restores the saved SQL. Choosing another query or closing the window with unsaved edits asks first.
- Sorting the result table by clicking a column header: first click A→Z (▲), next click Z→A (▼). Numbers and dates sort by value (not as text), NULL first; rows with equal values keep their previous order.
- Tooltips on the ✎ and ↺ buttons.
- First standard query: "Last 100 events" – `SELECT * FROM g7tdb.app_log order by TS desc limit 100;`
- Standard queries are stored in `config/standard_queries.json` (created with the default query if missing; can be edited to add queries).

### Changed
- Only one Config and one Standard Queries window can be open at a time (clicking the button again brings the open one to the front).

### Technical
- `g7t/db/client.py`: new `run_query()` and `QueryResult`; the connection's default database is selected so queries may use unqualified table names; at most 10,000 rows are fetched (status bar says when the result was cut); query timeout 120 s; nothing is committed (statements that change data are rolled back on InnoDB tables).
- New modules: `g7t/db/standard_queries.py` (load/create the query file; invalid or duplicate entries are skipped with a warning, an unreadable file is renamed to `.corrupt-<timestamp>`), `g7t/widgets/tooltip.py` (hover tooltips), `g7t/widgets/result_table.py` (reusable, sortable result table: NULL shown as "NULL", binary as hex, date-times with milliseconds, line breaks shown as ⏎, long values shortened, column widths fitted to the content), `g7t/windows/standard_queries_window.py`.
- `g7t/config/paths.py`: new `standard_queries_file()`.
- `MainWindow`: shared `_open_single()` helper for single-instance windows.

## [0.4.0] - 2026-12-02

### Added
- Clear handling of passwords that cannot be decrypted (saved by another Windows user or on another computer): when the config window opens, a dialog says "Invalid password for DB connection '…'" and asks to re-enter it; the connection is marked with ⚠ in the list and a red hint is shown under the password field. Test is blocked until a password is entered.
- Automatic migration of the v0.3.0 `config.json`: its connections are moved to individual files and the old file is renamed to `config.json.migrated-<timestamp>`.

### Changed
- Configuration moved to a `config` folder next to the app; each DB connection is stored in its own JSON file in `config/db_connections/` (file named after the connection, e.g. `g7t.json`). A single connection can be shared by copying its file.
- An undecryptable password is no longer lost: unless a new password is entered, the original encrypted value is written back unchanged. Saving one connection no longer rewrites the others.
- Renaming a connection renames its file; deleting a connection deletes its file.
- Config window height increased to 450 to fit the password hint.

### Removed
- Single-file `config.json` storage (replaced by the per-connection files above; existing files are migrated).

### Technical
- `g7t/config/paths.py`: new `config_dir()`, `db_connections_dir()`, `legacy_config_file()`; test override variable renamed to `G7T_TOOLS_HOME` (app folder).
- `g7t/config/settings_store.py`: `SettingsStore` class replaced by JSON helper functions (`read_json`, `write_json_atomic`, `move_aside`, `delete_file`).
- New `g7t/db/legacy_migration.py` (v0.3.0 → v0.4.0 migration) and `g7t/utils/filenames.py` (Windows-safe file names: invalid characters replaced by `_`, reserved names such as `CON` prefixed, name clashes get ` (2)`).
- Unreadable or duplicate connection files are reported; unreadable ones are renamed to `<file>.corrupt-<timestamp>`.

## [0.3.0] - 2026-12-02

### Added
- "DB connections" tab in the config window to manage named MySQL / MariaDB connections (name, host, port, user, password, database): New, Save, Delete, show/hide password.
- Validation: name, host and user required; port 1–65535 (default 3306); connection names unique (case-insensitive). Connections can be renamed.
- "Test" button in the DB connections tab: tests the values currently in the form (saved or not) in the background, then shows the server version and the databases/schemas the user can see. System schemas are hidden unless "Show system schemas" is ticked; a warning is shown if the configured database is not in the list; a database can be copied into the form with "Use as default database" (or a double-click). Errors (wrong password, unreachable host, …) are shown with the server's error code. Connection timeout: 5 seconds.
- Warning before discarding unsaved edits (when selecting another connection, clicking New or closing the window).
- Configuration stored as JSON in `config.json` in the application folder (next to `g7t_tools.py`).
- On Windows, passwords are encrypted with DPAPI (bound to the Windows user account); on other platforms they are stored as plain text and the config window says so.

### Changed
- Config window enlarged to 620×410 and organised in tabs; Escape and the window's X button now go through the same unsaved-changes check as Close.

### Technical
- New modules: `g7t/config/paths.py` (config location: app folder, or the executable's folder if packaged; overridable with `G7T_TOOLS_CONFIG_DIR`), `g7t/config/settings_store.py` (JSON load/save, atomic writes, unreadable files renamed to `config.json.corrupt-<timestamp>` instead of being overwritten), `g7t/db/connections.py` (connection model and manager), `g7t/utils/secret.py` (DPAPI via ctypes, standard library only), `g7t/windows/config_tabs/db_connections_tab.py`.
- New dependency: PyMySQL (pure-Python MySQL/MariaDB driver), listed in `requirements.txt`; imported only when a test runs, so the app still starts without it and shows an install hint. `cryptography` listed as optional (only for MySQL 8 caching_sha2_password accounts).
- New modules: `g7t/db/client.py` (connect + list databases), `g7t/windows/connection_test_window.py` (result window).
- Passwords are passed to the driver as UTF-8 so non-Latin-1 characters (e.g. "€") work.
- JSON file has a `format_version` field to allow future format changes.

## [0.2.1] - 2026-12-02

### Technical
- Split the single-file app into a `g7t` package with a logical file structure:
  - `g7t/version.py` – app name and the single authoritative version.
  - `g7t/windows/main_window.py` – main window (`MainWindow`, formerly `G7tToolsApp`).
  - `g7t/windows/config_window.py` – config window.
  - `g7t/utils/window_helpers.py` – shared window helpers (`center_on_screen`).
- `g7t_tools.py` is now only the entry point; `python g7t_tools.py` still starts the app.
- No functional changes.

## [0.2.0] - 2026-12-02

### Added
- "Config" button at the top of the main window.
- Config window (placeholder, no settings yet) with a Close button; Escape also closes it. Only one config window can be open at a time; clicking Config again brings the existing one to the front.

### Changed
- Main window reduced to 150×250 (also the minimum size).
- Removed the large app-name label from the main window to make room for the button; the name remains in the title bar.
- Status bar text shortened to "v0.2.0" to fit the narrower window.

### Technical
- Window-centring logic moved to a shared `center_on_screen()` helper used by both windows.

## [0.1.0] - 2026-12-02

### Added
- Main application window "g7t Tools" built with tkinter (standard library only).
- Window title shows the app name and version; window opens centred at 900×600 with a 500×350 minimum size.
- Status bar showing the current version.

### Technical
- Single entry point `g7t_tools.py`; `__version__` in that file is the authoritative project version.
- `DEVELOPMENT_RULES.md` added to the project root.
- `.gitignore` added for Python bytecode caches and virtual environments.
