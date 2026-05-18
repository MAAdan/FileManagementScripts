#!/usr/bin/env python3
"""
Rename files in a directory using their filesystem creation date.

New filename format:
    unix-timestamp-DD-MM-YYYY_HH-MM-SS.ext

By default, the script only previews the changes. Pass --apply to rename files.
Hidden files and common system/cache files are skipped by default.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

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


def should_skip(path: Path, script_path: Path, include_hidden: bool) -> bool:
    """Return whether a file should be excluded from renaming."""
    if path.resolve() == script_path:
        return True
    if any(part in IGNORED_DIRECTORY_NAMES for part in path.parts):
        return True
    if path.name in IGNORED_FILE_NAMES or path.name.startswith("._"):
        return True
    if not include_hidden and any(part.startswith(".") for part in path.parts):
        return True
    return False


def unique_target(path: Path, directory: Path, used_targets: set[Path]) -> Path:
    """Build a non-conflicting target path for a file."""
    created_timestamp = creation_timestamp(path)
    created = datetime.fromtimestamp(created_timestamp)
    unix_timestamp = int(created_timestamp)
    formatted_timestamp = created.strftime("%d-%m-%Y_%H-%M-%S")
    base_name = f"{unix_timestamp}-{formatted_timestamp}"
    target = directory / f"{base_name}{path.suffix}"

    counter = 1
    while target.exists() or target in used_targets:
        target = directory / f"{base_name}_{counter}{path.suffix}"
        counter += 1

    used_targets.add(target)
    return target


def rename_files(
    directory: Path,
    apply: bool,
    recursive: bool,
    include_hidden: bool,
) -> None:
    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {directory}")

    pattern = "**/*" if recursive else "*"
    script_path = Path(__file__).resolve()
    files = sorted(
        path
        for path in directory.glob(pattern)
        if path.is_file() and not should_skip(path, script_path, include_hidden)
    )

    if not files:
        print(f"No files found in {directory}")
        return

    used_targets: set[Path] = set()
    changes: list[tuple[Path, Path]] = []

    for path in files:
        target = unique_target(path, path.parent, used_targets)
        if path.name != target.name:
            changes.append((path, target))

    if not changes:
        print("All files already match the target naming format.")
        return

    for source, target in changes:
        action = "RENAMED" if apply else "PREVIEW"
        print(f"{action}: {source} -> {target.name}")
        if apply:
            source.rename(target)

    if not apply:
        print("\nPreview only. Run again with --apply to rename the files.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rename files using filesystem creation date metadata."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        type=Path,
        help="Directory containing the files to rename. Defaults to the current directory.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually rename files. Without this flag, only a preview is shown.",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Rename files in subdirectories too.",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Also rename hidden files. System/cache files are still skipped.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rename_files(
        args.directory.expanduser().resolve(),
        args.apply,
        args.recursive,
        args.include_hidden,
    )


if __name__ == "__main__":
    main()
