# File Organiser — SE307-90

SE307 Programming with Python · Term Project (Individual) · Üsküdar University, Fall 2026
Instructor: Dr. Selma Güzel

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Mohnabil7/se307-90-file-organiser/blob/main/SE307_90_File_Organiser.ipynb)

| Name | Student no. | GitHub username |
|---|---|---|
| Mohamed Nabil Atiah | 250205905 | [Mohnabil7](https://github.com/Mohnabil7) |

**Presentation video:** [Google Drive](https://drive.google.com/file/d/18DoD3orFj78qNvXDnElJ6HIY22770_YG/view?usp=drive_link) ·
copy in this repository: [`video/presentation.mp4`](video/presentation.mp4)

**Colab notebook:** [`SE307_90_File_Organiser.ipynb`](SE307_90_File_Organiser.ipynb), which runs the whole project step by step on made-up demo files.

---

## 1. Problem

Most of us have at least one folder that is a mess. For me it is the Downloads folder: lecture PDFs,
screenshots, Excel files from group work, zip files and installers all end up in the same place.
After a few weeks it is hard to find anything, and cleaning it by hand is boring, so nobody does it.

The goal of this project is a Python program that does this cleaning. The user chooses a folder, and
the program moves every file into a sub-folder, either **by type** (Images, Documents, Audio, …) or
**by date** (for example `2026/2026-12`). It can also **search** the folder for a word, in file names
and inside documents. Because the program moves real files, it has to be **safe**: it never deletes or
overwrites a file, it shows what it will do before doing it, and the last run can be undone.

## 2. What the program does

A command-line program with a numbered menu:

```
========== FILE ORGANISER ==========
Folder: C:\...\demo_folder
1. Choose folder
2. Show summary (files per category)
3. Preview organising (nothing is moved)
4. Organise by file type
5. Organise by date (year/month)
6. Undo last organise
7. Show category rules
8. Search files (by name and content)
0. Exit
====================================
```

- **Summary:** how many files of each category are in the folder and their total size.
- **Preview (dry run):** prints `file -> new place` for every file without moving anything.
- **Organise by type** (by extension) or **by date** (`year/year-month`, from the modification date).
  The user sees the full plan and must type `y` before anything moves.
- **Safe names:** if a file with the same name already exists, the new one becomes `name (1).ext`;
  nothing is overwritten.
- **Undo:** the last run is reversed; files go back and empty folders are removed.
- **CSV report** of every run in `reports/` (source, destination, status, message).
- **Editable rules:** categories live in `config/rules.json`, e.g. add `"Books": [".epub", ".mobi"]`.
  If the file is missing or broken, the program warns and uses built-in defaults.
- **Search by name and content:** finds a word (case-insensitive, Arabic works too) in file names and
  inside `.txt`, `.py`, `.csv`, `.md`, `.ipynb`, `.docx`, `.xlsx`, `.pptx` files, and inside `.pdf`
  files when the optional `pypdf` package is installed. It shows where the word was found:

```
Choose an option: 8
Search for (word or phrase): python

8 file(s) match "python":
  budget.xlsx
      sheet 1: Item | Cost | Rent | 5000 | Python course | 300 | Internet | 250
  cv_draft.docx
      paragraph 2: Skills: Python, Excel, teamwork
  lecture_notes.pdf
      page 1: Lecture notes - Week 9 Python modules and packages Virtual environmen...
  slides_week7.pptx
      slide 2: Reading CSV files in Python
  ...
```

## 3. How to install and run

**Easiest: Google Colab.** Click the *Open in Colab* badge above and choose *Runtime → Run all*.

**On your own computer** (Python 3.10 or newer; only the standard library is required):

```bash
git clone https://github.com/Mohnabil7/se307-90-file-organiser.git
cd se307-90-file-organiser

# optional: search inside PDF files too
pip install -r requirements.txt

# create a folder of made-up test files (safe to experiment with)
python tools/make_demo_folder.py demo_folder

# start the program; on the folder question press Enter to use demo_folder
python main.py            # (or open main.py in IDLE and press F5)

# run the automatic tests
python -m unittest discover -s tests -v
```

## 4. Design

### 4.1 Folder structure and modules

The code is split into a small package `organiser` plus `main.py` for the menu. Each module has one
job, so each one can be tested without the menu (Week 9: Python files and modules).

```
main.py                       interactive menu (entry point)
organiser/
    rules.py                  categories: load/validate rules.json, extension -> category
    scanner.py                list the files of a folder, summary per category
    mover.py                  plan the moves (by type / by date) and execute them
    history.py                save each run to a JSON history file, undo the last run
    report.py                 CSV report and on-screen tables
    search.py                 search file names and contents (text, Word, Excel, PowerPoint, PDF)
config/rules.json             editable category rules
tools/make_demo_folder.py     creates 18 made-up demo files (some with made-up text inside)
tests/test_organiser.py       33 unit tests (unittest), run in temporary folders
SE307_90_File_Organiser.ipynb Colab notebook that demonstrates every feature
requirements.txt              optional package (pypdf) for searching inside PDFs
video/presentation.mp4        presentation video
docs/                         video plan and script
reports/                      CSV reports created by the program (not in Git)
```

### 4.2 Data the program keeps

- **Rules:** a dictionary from category to extensions, `{"Images": [".jpg", ".png"], ...}`, easy to
  read and edit as JSON. For searching it is turned into the opposite dictionary,
  `{".jpg": "Images", ...}`, so finding a file's category is one dictionary lookup.
- **Plan:** a list of `(source, destination)` tuples, one per file.
- **Result:** one dictionary per file with `source`, `destination`, `status` (`moved`, `preview`,
  `error`) and `message`. The same dictionaries feed the CSV report and the history.
- **History:** a JSON list of runs in a hidden file `.file_organiser_history.json` inside the
  organised folder; each run has a time and its list of moves.

### 4.3 Plan first, then move

The main design idea is to organise in **two steps**. `plan_moves()` only calculates where each file
should go; nothing on disk changes. `execute_plan()` then really moves the files. Because of this,
the preview is the same plan printed, and the user always sees the full list before confirming.

```
main.py (option 4)
  -> scanner.scan_folder()      list the files
  -> mover.plan_moves()         decide the new place of every file
  -> report.print_plan()        show the plan, ask "Continue? (y/n)"
  -> mover.execute_plan()       move the files, one try/except per file
  -> history.record_run()       save the moves for undo
  -> report.write_csv_report()  save reports/run_<date>_<time>.csv
```

## 5. Main code decisions

- **Error handling (Week 7, `try/except`).** A missing or broken `rules.json` is caught
  (`FileNotFoundError`, `json.JSONDecodeError`, `ValueError`) and the defaults are used. In
  `execute_plan()` every file has its own `try/except`: if one file fails it gets status `error` and the
  others are still moved. Wrong menu input and wrong folder paths give a clear message, and Ctrl+C ends
  the program without a traceback.
- **Never overwrite.** `shutil.move` can replace an existing file. `unique_destination()` checks that
  the destination does not exist *and* is not already used by another file in the same plan, and tries
  `name (1).ext`, `name (2).ext`, … until a name is free.
- **Undo.** Only moves that succeeded are saved. `undo_last_run()` moves the files back in reverse
  order, skips (and reports) a file that is missing or whose old place is taken, and removes the
  folders that became empty with `rmdir()`, which can never delete a folder that still has files.
  Only folders inside the chosen folder are removed.
- **Search inside Office files without extra libraries.** `.docx`, `.xlsx` and `.pptx` files are ZIP
  archives of XML files, so `zipfile` and `xml.etree.ElementTree` can read them: Word text is in
  `word/document.xml` (one `<w:p>` per paragraph), each PowerPoint slide is `ppt/slides/slideN.xml`, and
  each Excel sheet is `xl/worksheets/sheetN.xml`, where most text cells point into
  `xl/sharedStrings.xml`. A damaged file is reported and still matched by name. PDF text needs `pypdf`,
  which is optional: without it PDFs are searched by name only.
- **Other choices.** Extensions are compared in lower case (`Photo.JPG` → Images). Only files directly
  in the chosen folder are organised (running it twice does not move files again); the search, however,
  looks into sub-folders so it still finds files after organising. Hidden files are skipped.
  `pathlib.Path` is used for all paths so the code works on Windows, macOS and Linux (and in Colab).

## 6. Testing

**Automatic tests:** 33 unit tests with `unittest`. Each test creates a temporary folder with
`tempfile.mkdtemp()` and deletes it afterwards, so no real files are touched.

| Area | Tests | What is checked |
|---|---|---|
| Rules | 7 | upper-case extensions, unknown/missing extensions, cleaning `JPG` → `.jpg`, wrong structure raises an error, loading JSON, broken/missing JSON falls back to defaults |
| Scanner | 4 | sub-folders and hidden files skipped, missing folder raises an error, counts per category, size formatting |
| Mover | 6 | organise by type, dry run moves nothing, name conflict gives `a (1).jpg` and keeps the old file, organise by date, unknown mode raises an error, one failing file does not stop the others |
| History | 4 | undo restores files and removes empty folders, undo only reverses the last run, nothing to undo, damaged history ignored |
| Report | 2 | CSV header and rows, counting results by status |
| Search | 10 | name match, line number in text files, paragraph/sheet/slide in Word/Excel/PowerPoint, Arabic text, files without extension, sub-folders searched but hidden files skipped, damaged file reported, empty query, snippet, the demo folder |

```
$ python -m unittest discover -s tests
.................................
Ran 33 tests

OK
```

**Manual test:** with the 18 demo files I ran summary → preview → organise by type → undo →
organise by date → search. Organising moved all 18 files with 0 errors into 9 category folders; undo
restored all 18 and removed the empty folders; organising by date created `2026/2026-07` …
`2026/2026-12`; searching for `python` found 8 files, including matches inside the Excel, Word,
PowerPoint and PDF files. The Colab notebook repeats this test step by step, with the output of each
step.

## 7. Limitations and future work

- Only the top level of the chosen folder is organised; files in sub-folders are not moved.
- Only the last run can be undone, one step at a time. Files moved or renamed by hand in between
  cannot be restored automatically (they are reported instead).
- Organising by date uses the modification date; for photos the date taken (EXIF) would be better.
- The search finds exact words only, not similar words or meanings. Images are found only by their
  file name: finding a photo by what it shows (e.g. "a big house from above") would need an
  image-recognition model such as CLIP.
- No graphical interface; ideas for later are a duplicate-file finder (`hashlib`) and a Tkinter window.

## 8. Who did what (contributions)

This is an individual project. **Mohamed Nabil Atiah** is responsible for every part:

- category rules and `config/rules.json` (`organiser/rules.py`)
- folder scanning and summary (`organiser/scanner.py`)
- planning and moving by type and by date, safe names (`organiser/mover.py`)
- history and undo (`organiser/history.py`)
- CSV report and tables (`organiser/report.py`)
- search by name and content (`organiser/search.py`)
- interactive menu (`main.py`), demo data (`tools/make_demo_folder.py`)
- unit tests (`tests/test_organiser.py`), Colab notebook, this README and the video

The GitHub commit history shows this work module by module. AI assistance is described below.

## 9. Data sources

No external data is used. The demo folder is generated by `tools/make_demo_folder.py` with made-up
dummy files and made-up text. The program does not store any personal data.

## 10. External code, libraries and AI tools

- **Libraries:** the Python standard library (`pathlib`, `shutil`, `json`, `csv`, `datetime`, `os`,
  `zipfile`, `xml.etree`, `re`, `unittest`, `tempfile`), and optionally `pypdf` to read text from PDF
  files. No code was copied from other projects.
- **AI tools:** I used **Claude (Anthropic)** as an assistant during the project. It helped me plan the
  module structure, write and debug the code, the unit tests and the Colab notebook, and prepare the
  first drafts of this README. I reviewed, ran and tested everything myself. Commits made with its help
  carry a `Co-Authored-By: Claude` line.
