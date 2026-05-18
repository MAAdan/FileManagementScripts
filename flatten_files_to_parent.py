#!/usr/bin/env python3
"""
Move all files from subfolders into the selected parent directory.

Example:
    /d1/d2/file.txt -> /d1/file.txt

After files are moved, empty subfolders are deleted.
By default, the script only previews the changes. Pass --apply to make changes.
Hidden files and common system/cache files are skipped by default.
"""

from __future__ import annotations

import argparse
import sys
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


def is_movable_file(path: Path) -> bool:
    """Return whether a path is a regular file that can be moved."""
    return path.is_file() and not path.is_symlink()


def should_skip(path: Path, script_path: Path, root: Path, include_hidden: bool) -> bool:
    """Return whether a path should be excluded from moving."""
    try:
        relative_parts = path.relative_to(root).parts
    except ValueError:
        relative_parts = path.parts

    if path.resolve() == script_path:
        return True
    if any(part in IGNORED_DIRECTORY_NAMES for part in relative_parts):
        return True
    if path.name in IGNORED_FILE_NAMES or path.name.startswith("._"):
        return True
    if not include_hidden and any(part.startswith(".") for part in relative_parts):
        return True
    return False


def is_ignored_system_file(path: Path) -> bool:
    """Return whether a file is disposable system metadata."""
    return path.name in IGNORED_FILE_NAMES or path.name.startswith("._")


def unique_target(path: Path, parent_directory: Path, used_targets: set[Path]) -> Path:
    """Build a non-conflicting target path in the parent directory."""
    target = parent_directory / path.name

    counter = 1
    while target.exists() or target in used_targets:
        target = parent_directory / f"{path.stem}_{counter}{path.suffix}"
        counter += 1

    used_targets.add(target)
    return target


def empty_subdirectories(parent_directory: Path) -> list[Path]:
    """Return empty subdirectories, deepest first."""
    directories = sorted(
        (
            path
            for path in parent_directory.rglob("*")
            if path.is_dir()
            and not any(part in IGNORED_DIRECTORY_NAMES for part in path.parts)
        ),
        key=lambda path: len(path.parts),
        reverse=True,
    )
    return [path for path in directories if path.exists() and not any(path.iterdir())]


def subdirectories_empty_after_moves(
    parent_directory: Path,
    moved_sources: list[Path],
) -> list[Path]:
    """Return subdirectories that would only contain moved or ignored files."""
    moved_source_paths = {path.resolve() for path in moved_sources}
    deletable_paths: set[Path] = set()
    deletable: list[Path] = []
    directories = sorted(
        (
            path
            for path in parent_directory.rglob("*")
            if path.is_dir()
            and not any(part in IGNORED_DIRECTORY_NAMES for part in path.parts)
        ),
        key=lambda path: len(path.parts),
        reverse=True,
    )

    for directory in directories:
        if not directory.exists():
            continue
        remaining_children = [
            child
            for child in directory.iterdir()
            if child.resolve() not in moved_source_paths
            and child.resolve() not in deletable_paths
            and not (child.is_file() and is_ignored_system_file(child))
        ]
        if not remaining_children:
            deletable.append(directory)
            deletable_paths.add(directory.resolve())

    return deletable


def delete_empty_subdirectories(parent_directory: Path) -> None:
    """Delete disposable metadata files and empty subdirectories."""
    while True:
        for path in parent_directory.rglob("*"):
            if path.parent == parent_directory:
                continue
            if path.is_file() and is_ignored_system_file(path):
                print(f"DELETED SYSTEM FILE: {path}")
                try:
                    path.unlink()
                except FileNotFoundError:
                    continue

        directories = empty_subdirectories(parent_directory)
        if not directories:
            return

        for directory in directories:
            print(f"DELETED: {directory}")
            try:
                directory.rmdir()
            except FileNotFoundError:
                continue


def flatten_files(parent_directory: Path, apply: bool, include_hidden: bool) -> None:
    if not parent_directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {parent_directory}")
    if not parent_directory.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {parent_directory}")

    script_path = Path(__file__).resolve()
    files = sorted(
        path
        for path in parent_directory.rglob("*")
        if is_movable_file(path)
        and path.parent != parent_directory
        and not should_skip(path, script_path, parent_directory, include_hidden)
    )

    if not files:
        print(f"No files found in subfolders of {parent_directory}")
        return

    used_targets: set[Path] = set()
    moves: list[tuple[Path, Path]] = []

    for path in files:
        target = unique_target(path, parent_directory, used_targets)
        moves.append((path, target))

    for source, target in moves:
        action = "MOVED" if apply else "PREVIEW"
        print(f"{action}: {source} -> {target}")
        if apply:
            try:
                source.rename(target)
            except FileNotFoundError:
                print(f"SKIPPED MISSING: {source}")

    if apply:
        delete_empty_subdirectories(parent_directory)
    else:
        directories_to_delete = subdirectories_empty_after_moves(
            parent_directory,
            [source for source, _target in moves],
        )

        for directory in directories_to_delete:
            print(f"PREVIEW DELETE: {directory}")

    if not apply:
        print("\nPreview only. Run again with --apply to move files and delete empty folders.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Move files from all subfolders into the selected parent folder."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        type=Path,
        help="Parent directory where all files should be moved. Defaults to the current directory.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually move files and delete empty folders. Without this flag, only a preview is shown.",
    )
    parser.add_argument(
        "--include-hidden",
        action="store_true",
        help="Also move hidden files. System/cache files are still skipped.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    flatten_files(
        args.directory.expanduser().resolve(),
        args.apply,
        args.include_hidden,
    )


if __name__ == "__main__":
    main()
