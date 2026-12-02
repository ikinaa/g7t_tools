"""Helpers for reading and writing JSON configuration files."""

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

FORMAT_VERSION = 1


class ConfigError(Exception):
    """Raised when a configuration file cannot be read or written."""


def read_json(path):
    """Read a JSON file that must contain an object.

    Raises ConfigError if the file cannot be read or is not a JSON object.
    """
    path = Path(path)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name}: the file does not contain a JSON object")
    return data


def write_json_atomic(path, data):
    """Write `data` as JSON, atomically (temp file + rename)."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
            os.replace(tmp_name, path)
        except BaseException:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)
            raise
    except OSError as exc:
        raise ConfigError(f"Cannot write {path}: {exc}") from exc


def move_aside(path, label):
    """Rename `path` to `<name>.<label>-<timestamp>` and return the new path.

    Used to keep unreadable or migrated files without loading them again.
    """
    path = Path(path)
    target = path.with_name(f"{path.name}.{label}-{datetime.now():%Y%m%d-%H%M%S}")
    try:
        shutil.move(str(path), str(target))
    except OSError as exc:
        raise ConfigError(f"Cannot rename {path}: {exc}") from exc
    return target


def delete_file(path):
    """Delete a file; a missing file is not an error."""
    try:
        Path(path).unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise ConfigError(f"Cannot delete {path}: {exc}") from exc
