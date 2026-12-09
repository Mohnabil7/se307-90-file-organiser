"""Remembering what was moved, so the last run can be undone.

The history is a JSON file inside the organised folder:
[
    {"time": "2026-12-09 14:30:00", "moves": [{"source": ..., "destination": ...}, ...]},
    ...
]
"""

import json
import shutil
from datetime import datetime
from pathlib import Path

from organiser.scanner import HISTORY_FILE_NAME


def history_path(folder):
    return Path(folder) / HISTORY_FILE_NAME


def load_history(folder):
    """Return the list of past runs (empty list if there is no valid history)."""
    path = history_path(folder)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        print(f"[warning] History file is damaged and will be ignored: {path}")
        return []


def _write_history(folder, runs):
    with open(history_path(folder), "w", encoding="utf-8") as f:
        json.dump(runs, f, indent=4)


def record_run(folder, results):
    """Save the successful moves of one run. Returns how many moves were saved."""
    moves = [
        {"source": r["source"], "destination": r["destination"]}
        for r in results
        if r["status"] == "moved"
    ]
    if not moves:
        return 0
    runs = load_history(folder)
    runs.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "moves": moves})
    _write_history(folder, runs)
    return len(moves)


def remove_empty_folders(folders):
    """Delete the given folders if they are empty (deepest first)."""
    for folder in sorted(set(folders), key=lambda p: len(p.parts), reverse=True):
        try:
            folder.rmdir()  # only works on empty folders, which is what we want
        except OSError:
            pass


def undo_last_run(folder):
    """Move the files of the most recent run back to where they were.

    Returns (restored, problems): number of files restored and a list of messages.
    """
    runs = load_history(folder)
    if not runs:
        return 0, ["Nothing to undo."]

    last = runs.pop()
    restored = 0
    problems = []
    touched_folders = []

    # Undo in reverse order, in case the same name was used more than once.
    for move in reversed(last["moves"]):
        source = Path(move["source"])
        destination = Path(move["destination"])
        if not destination.exists():
            problems.append(f"Missing, cannot restore: {destination}")
            continue
        if source.exists():
            problems.append(f"A file already exists at the original place: {source}")
            continue
        try:
            source.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(destination), str(source))
            restored += 1
            touched_folders.append(destination.parent)
            touched_folders.extend(destination.parent.parents)
        except (OSError, shutil.Error) as error:
            problems.append(f"Could not restore {destination}: {error}")

    # Only clean up folders inside the organised folder.
    root = Path(folder).resolve()
    inside = [p for p in touched_folders if p.resolve() != root and root in p.resolve().parents]
    remove_empty_folders(inside)

    _write_history(folder, runs)
    return restored, problems
