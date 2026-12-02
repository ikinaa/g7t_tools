"""One-time migration of the v0.3.0 configuration format.

v0.3.0 stored all connections in a single `config.json` next to the app.
From v0.4.0 each connection has its own file in config/db_connections/.

If the old file exists, its connections are written as individual files
(passwords are copied as stored, without decrypting), and the old file is
renamed to `config.json.migrated-<timestamp>` so nothing is lost.
"""

from dataclasses import dataclass, field

from ..config.settings_store import (
    FORMAT_VERSION,
    ConfigError,
    move_aside,
    read_json,
    write_json_atomic,
)
from ..utils.filenames import safe_file_stem, unique_json_path


@dataclass
class MigrationResult:
    notice: str = ""                      # what was done (empty = nothing)
    warnings: list = field(default_factory=list)


def _existing_names(target_dir):
    names = set()
    if target_dir.exists():
        for path in target_dir.glob("*.json"):
            try:
                names.add(str(read_json(path).get("name") or path.stem).strip().casefold())
            except ConfigError:
                pass
    return names


def migrate_if_needed(legacy_file, target_dir):
    result = MigrationResult()
    if not legacy_file.exists():
        return result

    try:
        data = read_json(legacy_file)
    except ConfigError as exc:
        result.warnings.append(
            f"The old configuration file could not be migrated ({exc}).\n"
            f"It was left unchanged: {legacy_file}"
        )
        return result

    existing = _existing_names(target_dir)
    migrated, skipped = [], []
    try:
        for item in data.get("db_connections", []) or []:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            if name.casefold() in existing:
                skipped.append(name)
                continue
            entry = {"format_version": FORMAT_VERSION, **item, "name": name}
            entry["format_version"] = FORMAT_VERSION
            write_json_atomic(unique_json_path(target_dir, safe_file_stem(name)), entry)
            existing.add(name.casefold())
            migrated.append(name)
        backup = move_aside(legacy_file, "migrated")
    except ConfigError as exc:
        result.warnings.append(
            f"Migration of the old configuration file stopped: {exc}\n"
            f"The old file was left in place: {legacy_file}"
        )
        return result

    lines = [
        f"{len(migrated)} DB connection(s) moved from {legacy_file.name} "
        f"to {target_dir.parent.name}\\{target_dir.name} (one file per connection)."
    ]
    if skipped:
        lines.append("Not moved (a connection with that name already exists): "
                     + ", ".join(skipped))
    lines.append(f"The old file was renamed to {backup.name}.")
    result.notice = "\n".join(lines)
    return result
