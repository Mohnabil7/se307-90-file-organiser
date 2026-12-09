"""Scanning a folder: list the files and summarise them."""

from pathlib import Path

from organiser.rules import get_category

# Our own history file lives inside the organised folder; never move it.
HISTORY_FILE_NAME = ".file_organiser_history.json"


def scan_folder(folder):
    """Return a sorted list of files directly inside `folder` (not sub-folders).

    Hidden files (starting with '.') and our history file are skipped.
    Raises FileNotFoundError / NotADirectoryError for a bad path.
    """
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(f"Folder does not exist: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    files = []
    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith("."):
            files.append(item)
    return sorted(files, key=lambda p: p.name.lower())


def format_size(num_bytes):
    """Turn a number of bytes into a short readable string, e.g. 1536 -> '1.5 KB'."""
    size = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"  # not reached, kept for safety


def summarise(files, lookup):
    """Count files and total size per category.

    Returns {category: {"count": n, "size": bytes}}.
    """
    summary = {}
    for file in files:
        category = get_category(file.name, lookup)
        if category not in summary:
            summary[category] = {"count": 0, "size": 0}
        summary[category]["count"] += 1
        try:
            summary[category]["size"] += file.stat().st_size
        except OSError:
            pass  # file disappeared or no permission: count it, skip its size
    return summary
