SE307 Programming with Python — Term Project Final Report

File Organiser (SE307-90)

Mohamed Nabil Atiah · Student no. 250205905 · GitHub: Mohnabil7
Repository: https://github.com/Mohnabil7/se307-90-file-organiser
Instructor: Dr. Selma Güzel · Üsküdar University · Fall 2026 · Individual project

1. Problem

Most of us have at least one folder that is a mess. For me it is the Downloads folder: lecture PDFs, screenshots, Excel files from group work, zip files and random installers all end up in the same place. After a few weeks it is hard to find anything, and cleaning it by hand is boring, so nobody does it.

The goal of this project was to write a Python program that does this cleaning for me. The user chooses a folder, and the program moves every file into a sub-folder, either by type (Images, Documents, Audio, …) or by date (for example 2026/2026-12). Because the program moves real files, I wanted it to be safe: it should never delete or overwrite a file, it should show what it is going to do before doing it, and it should be possible to undo a run.

2. What the program does

The program is a command-line application with a simple numbered menu. It only uses the Python standard library, so it runs on any computer with Python 3.10 or newer and nothing has to be installed with pip. The main features are:

- Summary: shows how many files of each category are in the folder and their total size.
- Preview (dry run): prints "file -> new place" for every file without moving anything.
- Organise by type: moves each file into a category folder based on its extension.
- Organise by date: moves each file into a year/year-month folder based on its last modification date.
- Safe names: if a file with the same name already exists, the new file becomes "name (1).ext" instead of overwriting the old one.
- Undo: the last run can be reversed; files go back to their old place and empty folders are removed.
- CSV report: every run writes a report with the source, destination and status of each file.
- Editable rules: categories are stored in config/rules.json, so the user can add a category (for example "Books": [".epub"]) without changing the code.
- Search: the user types a word (for example "python") and the program lists every file in the folder and its sub-folders that has the word in its name or inside it, with the place where it was found (line, paragraph, sheet or slide). It reads text and code files, Word, Excel and PowerPoint files, and PDF files if the optional pypdf package is installed.

3. Design

3.1 Modules

I split the program into a small package called organiser plus a main.py file for the menu. Each module has one job. This was one of the ideas from Week 9 (Python files and modules), and it made the code much easier to test, because I could test each module without the menu.

Table 1. Files of the project and what each one does.
File | Lines | Responsibility
organiser/rules.py | 96 | Default categories, loading and checking rules.json, finding the category of a file.
organiser/scanner.py | 57 | Listing the files of a folder and making the summary per category.
organiser/mover.py | 78 | Planning where each file goes (by type or date) and executing the moves.
organiser/history.py | 104 | Saving each run to a JSON history file and undoing the last run.
organiser/report.py | 52 | Writing the CSV report and printing tables on screen.
organiser/search.py | 214 | Searching file names and contents (text, Word, Excel, PowerPoint, PDF).
main.py | 227 | The interactive menu: reads the user's choice and calls the modules.
tools/make_demo_folder.py | 161 | Creates a folder with 18 made-up files (with made-up contents) for safe testing.
tests/test_organiser.py | 257 | 33 automatic unit tests.

3.2 Data the program keeps

- Rules are a dictionary from category to a list of extensions: {"Images": [".jpg", ".png"], ...}. This is easy for a person to read and edit in JSON.
- For searching, the rules are turned into the opposite dictionary, a lookup from extension to category: {".jpg": "Images", ...}. Finding the category of a file is then one dictionary access.
- A plan is a list of tuples (source, destination), one per file.
- A result is a dictionary per file with source, destination, status (moved, preview or error) and message. The same dictionaries are used for the CSV report and for the history.
- The history is a JSON list of runs stored in a hidden file .file_organiser_history.json inside the organised folder. Each run has a time and the list of moves.

3.3 Plan first, then move

The most important design decision was to organise in two steps. First plan_moves() only calculates where every file should go; nothing on the disk changes. Then execute_plan() really moves the files. Because of this split, the preview is almost free (it is the same plan, just printed), and the user always sees the full list and has to type "y" before anything is moved. Figure 1 shows what happens when the user chooses "Organise by file type".

main.py  (user chooses option 4)
  -> scanner.scan_folder()      list the files in the folder
  -> mover.plan_moves()         decide the new place of every file
  -> report.print_plan()        show the plan, ask "Continue? (y/n)"
  -> mover.execute_plan()       move the files, one try/except per file
  -> history.record_run()       save the moves for undo
  -> report.write_csv_report()  save reports/run_<date>_<time>.csv
Figure 1. Flow of one "organise" run through the modules.

4. Main code decisions

4.1 Handling errors (try / except)

The program works with real files, so many things can go wrong: the folder may not exist, the rules file may be broken, a file may be deleted or locked while the program runs. I used the error handling from Week 7 in three places:

- If rules.json is missing, is not valid JSON, or has the wrong structure, load_rules() catches FileNotFoundError, json.JSONDecodeError or ValueError, prints a warning and uses the default rules instead of crashing.
- In execute_plan() each file has its own try/except. If one file fails, it gets the status "error" with the message, and the other files are still moved. At the end the menu prints how many files were moved and which ones failed.
- The menu checks the folder path and the menu choice, and shows a clear message for wrong input. Ctrl+C is also caught so the program ends with a short message instead of a long traceback.

4.2 Never overwrite a file

shutil.move can overwrite a file that already exists, which would mean losing data. To avoid this, unique_destination() checks if the destination already exists or is already used by another file in the same plan. If yes, it tries "name (1).ext", "name (2).ext" and so on until it finds a free name. Checking the plan too was important: without it, two files with the same name could still collide.

4.3 Undo

For undo, the history only stores moves that really succeeded. undo_last_run() takes the last run and moves the files back in reverse order. Before moving a file back it checks that the file still exists and that nothing new is sitting in its old place; if there is a problem, it skips that file and reports it instead of overwriting something. After undo, the folders that became empty (like Images/) are removed with rmdir(), which only works on empty folders, so it can never delete a folder that still has files in it. I also made sure it only removes folders inside the chosen folder.

4.4 Other small decisions

- Extensions are compared in lower case, so Photo.JPG goes to Images like photo.jpg. Files with no extension or an unknown one go to Others.
- Only files directly inside the chosen folder are organised, not files in sub-folders. This keeps the program predictable: running it twice does not move already-organised files again. Hidden files (starting with a dot) are skipped, including the history file.
- The date mode uses the file's modification time (st_mtime) with datetime and strftime("%Y-%m").
- I used pathlib.Path instead of joining strings, because it handles the differences between Windows and macOS/Linux paths.

4.5 Searching inside Office files

Word, Excel and PowerPoint files (.docx, .xlsx, .pptx) look like single files, but they are really ZIP archives full of XML files. Because of this I could read them with only the standard library: zipfile opens the archive and xml.etree.ElementTree reads the text. In Word the text is in word/document.xml (one <w:p> element per paragraph), in PowerPoint each slide is ppt/slides/slideN.xml, and in Excel each sheet is xl/worksheets/sheetN.xml, where most text cells only store a number that points into a shared list of strings (xl/sharedStrings.xml). The search is case-insensitive, works with Arabic text too, and shows a short piece of text around each match. If a file is damaged (for example a .docx that is not really a ZIP file), the error is caught, the file is still searched by name, and the program tells the user how many files it could not read.

5. Testing

5.1 Automatic tests

I wrote 33 unit tests with the unittest module. Every test creates a temporary folder with tempfile.mkdtemp() and deletes it afterwards, so the tests never touch real files. Table 2 lists what is tested.

Table 2. Unit tests (command: python -m unittest discover -s tests -v).
Area | Tests | What is checked
Rules | 7 | Upper-case extensions, unknown and missing extensions, cleaning "JPG" to ".jpg", wrong structure raises an error, loading from JSON, broken or missing JSON falls back to defaults.
Scanner | 4 | Sub-folders and hidden files are skipped, missing folder raises an error, counts per category, size formatting.
Mover | 6 | Organise by type, dry run moves nothing, name conflict gives "a (1).jpg" and keeps the old file, organise by date, unknown mode raises an error, one failing file does not stop the others.
History | 4 | Undo restores files and removes empty folders, undo only reverses the last run, undo with no history, damaged history file is ignored.
Report | 2 | CSV header and rows, counting results by status.
Search | 10 | Name match (case-insensitive), match in a text file with line number, match inside Word/Excel/PowerPoint with paragraph/sheet/slide, Arabic text, files without extension, sub-folders searched but hidden files skipped, damaged file reported, empty query, snippet, searching the demo folder.

All 33 tests pass on Python 3.12 on Windows 11:

test_undo_restores_files_and_removes_empty_folders ... ok
test_name_conflict_gets_new_name ... ok
test_error_on_one_file_does_not_stop_others ... ok
...
Ran 33 tests in 2.134s
OK
Figure 2. End of the test output.

5.2 Manual test with the demo folder

I also tested the whole program through the menu. tools/make_demo_folder.py creates 18 dummy files of different types, with modification dates spread over several months. I then ran: summary -> organise by type -> summary -> undo -> organise by date. The summary before organising was:

Category         Files        Size
Archives             1       299 B
Audio                2       507 B
Code                 2       713 B
Documents            3       376 B
Images               4       543 B
Others               2       787 B
Presentations        1       270 B
Spreadsheets         2       352 B
Video                1       252 B
Total               18      4.0 KB
Figure 3. Summary of the demo folder (menu option 2).

Organising by type moved all 18 files with 0 errors and wrote a CSV report. After that, the summary showed no loose files left. Undo restored all 18 files and removed the empty category folders. Organising by date then put the files into 2026/2026-07, 2026/2026-10, 2026/2026-11 and 2026/2026-12, matching the dates set by the demo script.

18 file(s) will be moved:
  backup.zip  ->  Archives\backup.zip
  budget.xlsx  ->  Spreadsheets\budget.xlsx
  Photo.JPG  ->  Images\Photo.JPG
  README  ->  Others\README
  ...
Continue? (y/n): y
Moved: 18   Errors: 0
Report saved to: ...\reports\run_20261209_075254.csv
You can undo this with option 6.
Figure 4. Part of the output of "Organise by file type" (menu option 4).

Finally I tested the search (menu option 8) on the demo folder. Searching for "python" found 7 files, including matches inside the Excel, Word and PowerPoint files:

7 file(s) match "python":
  budget.xlsx
      sheet 1: Item | Cost | Rent | 5000 | Python course | 300 | Internet | 250
  cv_draft.docx
      paragraph 2: Skills: Python, Excel, teamwork
  slides_week7.pptx
      slide 2: Reading CSV files in Python
  todo.txt
      line 1: Finish the Python project
  ...
Figure 5. Searching the demo folder for "python" (menu option 8).

6. Limitations and future work

- Only the top level of the folder is organised; files inside sub-folders are not touched.
- Only the last run can be undone, one step at a time. A full history browser would be nicer.
- Organising by date uses the modification date. For photos, the date the photo was taken (from EXIF data) would be more correct, but reading it needs an extra library.
- If the user moves or renames files by hand between organising and undo, those files cannot be restored automatically (the program reports them instead).
- The search finds exact words only, not similar words or meanings. Images are found only by their file name: finding a photo by what it shows (for example "a big house from above") would need an image-recognition model such as CLIP, which I left for future work.
- There is no graphical interface; the program is used from the terminal.
- Ideas for later: finding duplicate files with hashlib, organising sub-folders recursively, and a simple Tkinter window.

7. Contributions

This is an individual project, so all parts (rules, scanner, mover, history, report, menu, demo script, tests, README and this report) are my responsibility. The work is in the GitHub repository under my account Mohnabil7, split into separate commits for each module, and the commit history matches this description. As explained in Section 8, I used an AI assistant while building the project, and the commits show this with a co-author line.

8. External code, libraries and AI tools

- Libraries: the Python standard library (pathlib, shutil, json, csv, datetime, os, zipfile, xml.etree, re, unittest and tempfile), and optionally pypdf to read text from PDF files. No code copied from other projects.
- Data: no external data. The demo files are made up by the demo script; the program does not store any personal data.
- AI tools: I used Claude (Anthropic) as an assistant during the project. It helped me plan the module structure, write and debug the code and the unit tests, and prepare the first draft of the README and this report. I reviewed, ran and tested everything myself, and I can explain every part of the code.

9. Conclusion

The final program does what I wanted at the start: it turns a messy folder into an organised one in a few seconds, by type or by date, it can find a file by a word inside it, and it is safe to use because of the preview, the conflict handling and the undo. The project helped me practise many topics from the course in one program: dictionaries and lists, functions, files (text, CSV and JSON), error handling with try/except, splitting code into modules, and testing. The source code, README and presentation video link are in the GitHub repository.
