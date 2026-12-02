"""Locations of the configuration files.

All configuration is stored with the application, in a `config` folder next
to g7t_tools.py:

    <app folder>\\config\\db_connections\\<connection name>.json
    <app folder>\\config\\standard_queries.json

If the app is ever packaged as an executable (e.g. PyInstaller), the folder
of the executable is used as the app folder.

Set the environment variable G7T_TOOLS_HOME to use another app folder
(useful for testing).
"""

import os
import sys
from pathlib import Path

HOME_ENV_VAR = "G7T_TOOLS_HOME"
CONFIG_DIR_NAME = "config"
DB_CONNECTIONS_DIR_NAME = "db_connections"
STANDARD_QUERIES_FILE_NAME = "standard_queries.json"
LEGACY_CONFIG_FILE_NAME = "config.json"  # single-file format used by v0.3.0


def app_dir():
    """Return the application's root folder."""
    override = os.environ.get(HOME_ENV_VAR)
    if override:
        return Path(override)
    if getattr(sys, "frozen", False):  # packaged executable
        return Path(sys.executable).resolve().parent
    # This file is <app folder>/g7t/config/paths.py
    return Path(__file__).resolve().parents[2]


def config_dir():
    """Folder holding all configuration files."""
    return app_dir() / CONFIG_DIR_NAME


def db_connections_dir():
    """Folder holding one JSON file per database connection."""
    return config_dir() / DB_CONNECTIONS_DIR_NAME


def standard_queries_file():
    """JSON file with the predefined SQL queries."""
    return config_dir() / STANDARD_QUERIES_FILE_NAME


def legacy_config_file():
    """The v0.3.0 configuration file (migrated automatically if present)."""
    return app_dir() / LEGACY_CONFIG_FILE_NAME
