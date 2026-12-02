"""Turning free-text names into safe Windows file names."""

import re
from pathlib import Path

_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {
    f"LPT{i}" for i in range(1, 10)
}
MAX_STEM_LENGTH = 100


def safe_file_stem(name, fallback="unnamed"):
    """Return `name` usable as a file name (without extension) on Windows.

    Invalid characters become "_", trailing dots/spaces are removed and
    reserved device names (CON, NUL, COM1, …) get a "_" prefix.
    """
    stem = _INVALID_CHARS.sub("_", name).strip().rstrip(". ")
    stem = stem[:MAX_STEM_LENGTH].rstrip(". ")
    if not stem:
        stem = fallback
    if stem.split(".")[0].upper() in _RESERVED:
        stem = "_" + stem
    return stem


def unique_json_path(directory, stem, exclude=None):
    """Return `<directory>/<stem>.json`, or `<stem> (2).json`, … if taken.

    Comparison is case-insensitive (as on Windows). `exclude` is a path that
    may be reused (e.g. the file of the connection being renamed).
    """
    directory = Path(directory)
    excluded = Path(exclude).name.casefold() if exclude else None
    taken = set()
    if directory.exists():
        taken = {p.name.casefold() for p in directory.iterdir()} - {excluded}
    candidate = f"{stem}.json"
    counter = 2
    while candidate.casefold() in taken:
        candidate = f"{stem} ({counter}).json"
        counter += 1
    return directory / candidate
