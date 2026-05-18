#!/usr/bin/env python3
"""
Move files into folders named after their filesystem creation year.

Example:
    A file created on 12-24-2020 is moved into a folder named 2020.

By default, the script only previews the changes. Pass --apply to move files.
Only regular files are moved; folders are never moved.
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


def should_skip(path: Path, script_path: Path, root: Path, include_hidden: bool) -> bool:
    """Return whether a file should be excluded from moving."""
    if path.resolve() == script_path:
        return True
    if any(part in IGNORED_DIRECTORY_NAMES for part in path.parts):
        return True
    if path.name in IGNORED_FILE_NAMES or path.name.startswith("._"):
        return True
    if not include_hidden and any(part.startswith(".") for part in path.relative_to(root).parts):
        return True
    return False


def is_movable_file(path: Path) -> bool:
    """Return whether a path is a regular file that can be moved."""
    return path.is_file() and not path.is_symlink()


def unique_target(path: Path, year_directory: Path, used_targets: set[Path]) -> Path:
    """Build a non-conflicting target path for a file."""
    target = year_directory / path.name

    counter = 1
    while target.exists() or target in used_targets:
        target = year_directory / f"{path.stem}_{counter}{path.suffix}"
        counter += 1

    used_targets.add(target)
    return target


def move_files(directory: Path, apply: bool, recursive: bool, include_hidden: bool) -> None:
    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {directory}")

    pattern = "**/*" if recursive else "*"
    script_path = Path(__file__).resolve()
    files = sorted(
        path
        for path in directory.glob(pattern)
        if is_movable_file(path)
        and not should_skip(path, script_path, directory, include_hidden)
    )

    if not files:
        print(f"No files found in {directory}")
        return

    used_targets: set[Path] = set()
    changes: list[tuple[Path, Path]] = []

    for path in files:
        year = datetime.fromtimestamp(creation_timestamp(path)).strftime("%Y")
        year_directory = directory / year
        target = unique_target(path, year_directory, used_targets)

        if path.resolve() != target.resolve():
            changes.append((path, target))

    if not changes:
        print("All files are already in their creation-year folders.")
        return

    for source, target in changes:
        action = "MOVED" if apply else "PREVIEW"
        print(f"{action}: {source} -> {target}")
        if apply:
            target.parent.mkdir(parents=True, exist_ok=True)
            source.rename(target)

    if not apply:
        print("\nPreview only. Run again with --apply to move the files.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Move files into folders named by filesystem creation year."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        type=Path,
        help="Directory containing the files to move. Defaults to the current directory.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually move files. Without this flag, only a preview is shown.",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Move files from subdirectories too.",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Also move hidden files. System/cache files are still skipped.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    move_files(
        args.directory.expanduser().resolve(),
        args.apply,
        args.recursive,
        args.include_hidden,
    )


if __name__ == "__main__":
    main()
