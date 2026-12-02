# Changelog

All notable changes to g7t Tools are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
