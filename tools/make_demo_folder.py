"""Create a folder full of made-up files to try the organiser safely.

Run:  python tools/make_demo_folder.py            (creates ./demo_folder)
      python tools/make_demo_folder.py my_test     (creates ./my_test)

All files are small dummy files; no real data is used.
"""

import os
import sys
import time
from pathlib import Path

DEMO_FILES = [
    "holiday_photo.jpg", "screenshot.png", "logo.svg",
    "lecture_notes.pdf", "cv_draft.docx", "todo.txt",
    "budget.xlsx", "grades.csv",
    "slides_week7.pptx",
    "song.mp3", "voice_note.m4a",
    "clip.mp4",
    "backup.zip",
    "script.py", "notebook.ipynb",
    "unknown_file.xyz", "README",
    # upper-case extension -> must still go to Images
    "Photo.JPG",
]

# Spread modification dates over a few months to test "organise by date".
MONTHS_AGO = [0, 1, 2, 5]


def make_demo_folder(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for index, name in enumerate(DEMO_FILES):
        path = folder / name
        path.write_text(f"Demo file: {name}\n" * (index + 1), encoding="utf-8")
        age_days = MONTHS_AGO[index % len(MONTHS_AGO)] * 30
        timestamp = now - age_days * 24 * 3600
        os.utime(path, (timestamp, timestamp))
    return folder


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "demo_folder"
    created = make_demo_folder(target)
    print(f"Created {len(DEMO_FILES)} demo files in: {created.resolve()}")
