#!/usr/bin/env python3
"""
Export file metadata into one JSON file per creation year.

Each yearly JSON file contains a list of dictionaries, one dictionary per file.
Files are searched recursively inside the selected main folder.
Generated JSON files are written to an output folder and source files are not modified.
Hidden files and common system/cache files are skipped by default.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

IGNORED_FILE_NAMES = {
    ".DS_Store",
    "Thumbs.db",
    "desktop.ini",
}
IGNORED_DIRECTORY_NAMES = {
    "__pycache__",
    ".git",
}


def creation_timestamp(path: Path) -> float:
    """Return the best available filesystem creation timestamp for a file."""
    stat = path.stat()

    # macOS exposes the real creation time as st_birthtime.
    # On platforms without it, fall back to ctime, which may mean metadata
    # change time rather than original creation time.
    return getattr(stat, "st_birthtime", stat.st_ctime)


def format_timestamp(timestamp: float) -> dict[str, Any]:
    """Return a timestamp in Unix, local ISO, and UTC ISO forms."""
    local_datetime = datetime.fromtimestamp(timestamp).astimezone()
    utc_datetime = datetime.fromtimestamp(timestamp, tz=timezone.utc)

    return {
        "unix": timestamp,
        "unix_seconds": int(timestamp),
        "local": local_datetime.isoformat(),
        "utc": utc_datetime.isoformat(),
    }


def should_skip(
    path: Path,
    root: Path,
    output_directory: Path,
    script_path: Path,
    include_hidden: bool,
) -> bool:
    """Return whether a file should be excluded from the metadata export."""
    try:
        relative_parts = path.relative_to(root).parts
    except ValueError:
        relative_parts = path.parts

    if path.resolve() == script_path:
        return True
    if output_directory in path.resolve().parents:
        return True
    if any(part in IGNORED_DIRECTORY_NAMES for part in relative_parts):
        return True
    if path.name in IGNORED_FILE_NAMES or path.name.startswith("._"):
        return True
    if not include_hidden and any(part.startswith(".") for part in relative_parts):
        return True
    return False


def is_regular_file(path: Path) -> bool:
    """Return whether a path is a regular file."""
    return path.is_file() and not path.is_symlink()


def file_metadata(path: Path, root: Path) -> dict[str, Any]:
    """Build a JSON-friendly metadata dictionary for one file."""
    stat = path.stat()
    created_timestamp = creation_timestamp(path)
    created = datetime.fromtimestamp(created_timestamp)
    mime_type, encoding = mimetypes.guess_type(path.name)

    metadata: dict[str, Any] = {
        "name": path.name,
        "stem": path.stem,
        "extension": path.suffix,
        "relative_path": str(path.relative_to(root)),
        "absolute_path": str(path),
        "parent": str(path.parent),
        "size_bytes": stat.st_size,
        "mime_type": mime_type,
        "encoding": encoding,
        "creation_year": created.strftime("%Y"),
        "created": format_timestamp(created_timestamp),
        "modified": format_timestamp(stat.st_mtime),
        "accessed": format_timestamp(stat.st_atime),
        "metadata_changed": format_timestamp(stat.st_ctime),
    }

    return metadata


def export_metadata(
    directory: Path,
    output_directory: Path,
    include_hidden: bool,
) -> None:
    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {directory}")

    output_directory.mkdir(parents=True, exist_ok=True)

    script_path = Path(__file__).resolve()
    files = sorted(
        path
        for path in directory.rglob("*")
        if is_regular_file(path)
        and not should_skip(path, directory, output_directory, script_path, include_hidden)
    )

    if not files:
        print(f"No files found in {directory}")
        return

    metadata_by_year: dict[str, list[dict[str, Any]]] = {}

    for path in files:
        try:
            metadata = file_metadata(path, directory)
        except FileNotFoundError:
            print(f"SKIPPED MISSING: {path}")
            continue

        metadata_by_year.setdefault(metadata["creation_year"], []).append(metadata)

    for year, entries in sorted(metadata_by_year.items()):
        output_file = output_directory / f"{year}.json"
        with output_file.open("w", encoding="utf-8") as file:
            json.dump(entries, file, indent=2, ensure_ascii=False)
            file.write("\n")
        print(f"WROTE: {output_file} ({len(entries)} files)")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export file metadata into one JSON file per creation year."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        type=Path,
        help="Directory containing the files to scan. Defaults to the current directory.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Directory for generated JSON files. Defaults to metadata_by_year inside the scanned directory.",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Also include hidden files. System/cache files are still skipped.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    directory = args.directory.expanduser().resolve()
    output_directory = (
        args.output.expanduser().resolve()
        if args.output
        else directory / "metadata_by_year"
    )

    export_metadata(
        directory,
        output_directory,
        include_hidden=args.include_hidden,
    )


if __name__ == "__main__":
    main()
