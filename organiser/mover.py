"""Planning and executing file moves.

Organising is done in two steps:
1. plan_moves()    -> decide where every file should go (nothing changes on disk)
2. execute_plan()  -> actually move the files (or only pretend, in dry-run mode)

Keeping the plan separate makes a "preview" (dry run) easy and safe.
"""

import shutil
from datetime import datetime
from pathlib import Path

from organiser.rules import get_category

MODE_TYPE = "type"  # Images/, Documents/, ...
MODE_DATE = "date"  # 2026/2026-12/, ...


def target_folder_name(file, lookup, mode):
    """Return the relative folder (as a Path) a file belongs to."""
    if mode == MODE_TYPE:
        return Path(get_category(file.name, lookup))
    if mode == MODE_DATE:
        modified = datetime.fromtimestamp(file.stat().st_mtime)
        return Path(str(modified.year)) / modified.strftime("%Y-%m")
    raise ValueError(f"Unknown mode: {mode!r} (use '{MODE_TYPE}' or '{MODE_DATE}')")


def unique_destination(destination, taken):
    """Return a path that does not exist yet and is not already planned.

    report.pdf -> report (1).pdf -> report (2).pdf ...
    `taken` is a set of destinations already used by this plan.
    """
    candidate = destination
    number = 1
    while candidate.exists() or candidate in taken:
        candidate = destination.with_name(f"{destination.stem} ({number}){destination.suffix}")
        number += 1
    return candidate


def plan_moves(folder, files, lookup, mode=MODE_TYPE):
    """Build a list of (source, destination) pairs. Nothing is moved here."""
    folder = Path(folder)
    plan = []
    taken = set()
    for file in files:
        sub_folder = target_folder_name(file, lookup, mode)
        destination = unique_destination(folder / sub_folder / file.name, taken)
        taken.add(destination)
        plan.append((file, destination))
    return plan


def execute_plan(plan, dry_run=False):
    """Move the files in the plan.

    Returns a list of result dictionaries, one per file:
    {"source": str, "destination": str, "status": "moved" | "preview" | "error", "message": str}
    One failing file does not stop the others.
    """
    results = []
    for source, destination in plan:
        result = {"source": str(source), "destination": str(destination), "status": "", "message": ""}
        if dry_run:
            result["status"] = "preview"
        else:
            try:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(destination))
                result["status"] = "moved"
            except (OSError, shutil.Error) as error:
                result["status"] = "error"
                result["message"] = str(error)
        results.append(result)
    return results
