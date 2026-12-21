# Video script — File Organiser (SE307-90), about 5 minutes

Lines in **bold** are what you say (in English). Lines starting with ▶ are what you do on screen.
Speak slowly and naturally; you don't have to read word for word — say it in your own words.

Before you start:
- Camera on (small box in a corner), screen recording on.
- Open: the GitHub repo page, File Explorer on `demo_folder`, IDLE with `main.py`.
- Fresh demo files: `python tools/make_demo_folder.py demo_folder` (already done today).

---

## 1. Introduction (0:00 – 0:30)

▶ Camera / GitHub repo page.

**Hello, my name is Mohamed Nabil Atiah, my student number is 250205905.
This is my term project for SE307 Programming with Python. My topic is SE307-90, File Organiser.
I worked on it individually, and all the code is in my GitHub repository, Mohnabil7.**

## 2. The problem (0:30 – 1:00)

▶ File Explorer: show `demo_folder` with all the files mixed together.

**Folders like Downloads become messy very quickly: photos, PDFs, Excel files, music, zip files,
all in one place. It becomes hard to find anything.
My program solves this. It organises a folder automatically, by file type or by date.
It is safe: it shows a preview first, it never overwrites a file, and it can undo the last run.
It can also search for a word inside the files.
This demo folder has eighteen made-up files, so I can test without touching real data.**

## 3. Design (1:00 – 2:00)

▶ IDLE / File Explorer: open the `organiser` folder, point at each file.

**I split the program into small modules, each with one job.
`rules.py` decides which extension belongs to which category. The categories are in a JSON file,
so the user can change them without changing the code.
`scanner.py` lists the files in a folder and makes a summary.
`mover.py` plans and moves the files.
`history.py` saves every run, so it can be undone.
`report.py` writes a CSV report, and `search.py` searches the files.
`main.py` is the menu that connects everything.**

**The most important idea is "plan first, then move".
First, the program only calculates where each file should go — nothing changes on the disk.
Then it shows this plan to the user, and only after the user types "y" it really moves the files.**

## 4. Live demo (2:00 – 3:30)

▶ IDLE: press F5. In the Shell type `2`, then press Enter (uses demo_folder).

**Let me run it. Option 2 shows a summary: how many files of each type, and their size.**

▶ Type `3`, then `1`.

**Option 3 is the preview. It shows where every file would go, but nothing is moved.**

▶ Type `4`, then `y`. Switch to File Explorer and show the new folders.

**Option 4 organises by type. All eighteen files were moved with zero errors,
and you can see the new folders: Images, Documents, Spreadsheets, and so on.**

▶ Back to IDLE. Type `6`, then `y`. Show File Explorer again.

**Option 6 is undo. Every file goes back to its original place, and the empty folders are removed.**

▶ Type `5`, then `y`. Show the `2026` folder in File Explorer.

**Option 5 organises by date, into year and month folders, using the date each file was last changed.**

▶ Type `8`, then `python`.

**Option 8 is search. I search for "python", and it finds the word not only in file names,
but inside an Excel sheet, a Word document, a PowerPoint slide and a PDF page,
and it shows exactly where it was found.**

## 5. Main code decisions (3:30 – 4:15)

▶ Open `organiser/mover.py`, scroll to `unique_destination`.

**Some important decisions in the code. First, the program never overwrites a file.
If "report.pdf" already exists, the new file becomes "report (1).pdf".**

▶ Scroll to `execute_plan`, point at `try` / `except`.

**Second, error handling. Every file has its own try and except. If one file cannot be moved,
it is reported as an error, and the other files continue.**

▶ Open `organiser/search.py`, point at `read_docx`.

**Third, Word, Excel and PowerPoint files are actually ZIP files with XML inside.
So I could read them with Python's standard library, zipfile and xml, without extra packages.**

## 6. Testing (4:15 – 4:40)

▶ Terminal: `python -m unittest discover -s tests -v` (or show the Colab notebook running).

**I wrote thirty-three unit tests. Each test runs in a temporary folder, so no real files are touched.
They test organising, conflicts, undo, broken files and search. All of them pass.
There is also a Colab notebook in the repository that runs every feature step by step.**

## 7. Conclusion (4:40 – 5:00)

▶ Camera.

**Some limitations: the program only organises the top level of a folder, it can undo only the last
run, and images are found only by their name, not by what is in the picture.
In the future I would like to add a duplicate finder and a simple window interface.
I used Claude, an AI assistant, to help me plan and write the code and the tests, and I tested and
reviewed everything myself, as written in the README.
Thank you for watching.**
