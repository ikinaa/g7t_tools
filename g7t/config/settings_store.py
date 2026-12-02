"""Read and write the JSON configuration file.

File layout (one file, one top-level section per feature):

    {
      "format_version": 1,
      "db_connections": [ ... ]
    }
"""

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from .paths import config_file

FORMAT_VERSION = 1


class ConfigError(Exception):
    """Raised when the configuration file cannot be read or written."""


class SettingsStore:
    """Loads and saves the configuration file as a dictionary of sections."""

    def __init__(self, path=None):
        self.path = Path(path) if path else config_file()
        self.data = {"format_version": FORMAT_VERSION}
        self.load_warning = None  # set when an unreadable file had to be set aside

    def load(self):
        """Load the file. A missing file gives an empty configuration.

        If the file exists but is not valid JSON, it is renamed to
        `config.json.corrupt-<timestamp>` (so nothing is lost) and an empty
        configuration is used; `load_warning` then describes what happened.
        """
        self.load_warning = None
        if not self.path.exists():
            self.data = {"format_version": FORMAT_VERSION}
            return self.data
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("top-level JSON value is not an object")
        except (OSError, ValueError) as exc:
            backup = self.path.with_name(
                f"{self.path.name}.corrupt-{datetime.now():%Y%m%d-%H%M%S}"
            )
            try:
                shutil.move(str(self.path), str(backup))
                self.load_warning = (
                    f"The configuration file could not be read ({exc}).\n"
                    f"It was renamed to:\n{backup}\n"
                    "Starting with an empty configuration."
                )
            except OSError as move_exc:
                raise ConfigError(
                    f"Cannot read configuration file {self.path}: {exc}\n"
                    f"and cannot move it aside: {move_exc}"
                ) from exc
            data = {}
        data.setdefault("format_version", FORMAT_VERSION)
        self.data = data
        return self.data

    def get_section(self, name, default=None):
        """Return a top-level section of the configuration."""
        return self.data.get(name, default)

    def set_section(self, name, value):
        """Replace a top-level section (call save() to persist)."""
        self.data[name] = value

    def save(self):
        """Write the configuration atomically (temp file + rename)."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(self.data, fh, indent=2, ensure_ascii=False)
                    fh.write("\n")
                os.replace(tmp_name, self.path)
            except BaseException:
                if os.path.exists(tmp_name):
                    os.remove(tmp_name)
                raise
        except OSError as exc:
            raise ConfigError(f"Cannot write configuration file {self.path}: {exc}") from exc
