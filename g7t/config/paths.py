"""Location of the configuration files.

The configuration is stored with the application, in its root folder
(the folder that contains g7t_tools.py):

    <app folder>\\config.json

If the app is ever packaged as an executable (e.g. PyInstaller), the folder
of the executable is used instead.

Set the environment variable G7T_TOOLS_CONFIG_DIR to use another folder
(useful for testing).
"""

import os
import sys
from pathlib import Path

CONFIG_FILE_NAME = "config.json"
CONFIG_DIR_ENV_VAR = "G7T_TOOLS_CONFIG_DIR"


def app_dir():
    """Return the application's root folder."""
    if getattr(sys, "frozen", False):  # packaged executable
        return Path(sys.executable).resolve().parent
    # This file is <app folder>/g7t/config/paths.py
    return Path(__file__).resolve().parents[2]


def config_dir():
    """Return the configuration folder."""
    override = os.environ.get(CONFIG_DIR_ENV_VAR)
    if override:
        return Path(override)
    return app_dir()


def config_file():
    """Return the full path of the main configuration file."""
    return config_dir() / CONFIG_FILE_NAME
