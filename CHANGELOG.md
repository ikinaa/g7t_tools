# Changelog

All notable changes to g7t Tools are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-02

### Added
- Main application window "g7t Tools" built with tkinter (standard library only).
- Window title shows the app name and version; window opens centred at 900×600 with a 500×350 minimum size.
- Status bar showing the current version.

### Technical
- Single entry point `g7t_tools.py`; `__version__` in that file is the authoritative project version.
- `DEVELOPMENT_RULES.md` added to the project root.
- `.gitignore` added for Python bytecode caches and virtual environments.
