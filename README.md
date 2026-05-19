# File Organization Scripts

Small Python utilities for organizing local files by creation metadata and folder structure.

These scripts are designed to be safe by default: they show a preview first and only change files when run with `--apply`.

## Scripts

### `rename_by_creation_date.py`

Renames files in a directory using their filesystem creation date.

Filename format:

```text
unix-timestamp-DD-MM-YYYY_HH-MM-SS.ext
```

Example:

```text
photo.jpg -> 1779048725-17-05-2026_22-12-05.jpg
```

Preview:

```bash
python3 rename_by_creation_date.py /path/to/directory
```

Apply:

```bash
python3 rename_by_creation_date.py /path/to/directory --apply
```

### `move_by_creation_year.py`

Moves files into folders named after their filesystem creation year.

Example:

```text
/photos/image.jpg -> /photos/2020/image.jpg
```

Preview:

```bash
python3 move_by_creation_year.py /path/to/directory
```

Apply:

```bash
python3 move_by_creation_year.py /path/to/directory --apply
```

### `flatten_files_to_parent.py`

Recursively moves files from subfolders into the selected parent folder, then deletes emptied subfolders.

Example:

```text
/d1/d2/file.txt -> /d1/file.txt
```

Preview:

```bash
python3 flatten_files_to_parent.py /path/to/parent
```

Apply:

```bash
python3 flatten_files_to_parent.py /path/to/parent --apply
```

### `export_metadata_by_year.py`

Recursively scans files and exports available filesystem metadata into one JSON file per creation year.

Example output:

```text
metadata_by_year/2020.json
metadata_by_year/2021.json
metadata_by_year/2022.json
```

Each JSON file contains a list of dictionaries, one dictionary per file.

Run:

```bash
python3 export_metadata_by_year.py /path/to/directory
```

Choose a custom output folder:

```bash
python3 export_metadata_by_year.py /path/to/directory --output /path/to/output
```

## Collision Handling

When a target filename already exists, the scripts preserve both files by adding a numeric suffix:

```text
file.jpg
file_1.jpg
file_2.jpg
```

## Skipped Files

The scripts skip common system and cache files by default, including:

```text
.DS_Store
._*
Thumbs.db
desktop.ini
__pycache__
.git
```

Hidden files are skipped by default. Scripts that support it can include hidden files with:

```bash
--include-hidden
```

System/cache files remain skipped even with that option.

## Notes

Filesystem creation dates depend on the operating system and drive format. On macOS, the scripts use the real creation time when available. On systems that do not expose creation time, Python may fall back to metadata change time.
