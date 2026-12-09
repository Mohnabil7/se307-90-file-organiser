# Final report outline — File Organiser (SE307-90)

Target length: 4–6 pages (individual). Export to PDF as `docs/final_report.pdf`.
Write it in your own words, so you can explain every part.

1. **Problem** – Why a messy folder (Downloads, Desktop) is a problem; goal of the program.
2. **Design**
   - Modules and their jobs (rules / scanner / mover / history / report / main).
   - Two-step idea: *plan* the moves first, then *execute* → makes preview and safety easy.
   - Data kept: rules as `{category: [extensions]}`, a reverse lookup `{extension: category}`,
     history as a JSON list of runs, CSV report per run.
3. **Main code decisions**
   - Why a dictionary lookup for extensions (fast, easy to edit in JSON).
   - Name conflicts: `unique_destination()` adds ` (1)`, never overwrites.
   - Error handling with `try/except`: bad rules file → defaults; one file failing doesn't stop the run.
   - Undo: reverse order, check the file still exists, remove empty folders only inside the organised folder.
   - Only standard library → runs anywhere without installing anything.
4. **Testing** – Unit tests with `unittest` in temporary folders (list the main cases: type, date,
   conflict, dry run, missing file, undo, broken JSON). Add a screenshot of the passing tests and
   screenshots of the program before/after organising the demo folder.
5. **Limitations and future work** – Only top-level files (no sub-folders); undo only the last run;
   date = modification date, not photo date; no GUI; possible extensions (duplicate finder, watching a folder).
6. **Contributions** – Individual project: all work by Mohamed Nabil Atiah (matches the commit history).
7. **External code / AI tools statement**.
