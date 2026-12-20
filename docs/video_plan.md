# Presentation video plan (about 5 minutes)

Rules from the "Term Project — Submission" announcement (deadline 5 January, 23:59):
- Present **in English**, and you must appear in the video.
- **Explaining your work over the code is enough.** No PowerPoint is needed.
- Upload the video to **Google Drive**, set sharing to "Anyone with the link" (or share it with
  selma.guzel@uskudar.edu.tr), and paste the link at the top of README.md.

Record your screen and camera together (small webcam box in a corner), e.g. with Microsoft
Clipchamp or Zoom (record a meeting with only yourself).

| Time | Show on screen | What to say (in your own words) |
|---|---|---|
| 0:00–0:30 | Camera, then the GitHub repo page | Name, student number, SE307, topic SE307-90 File Organiser. |
| 0:30–1:00 | A messy demo folder in File Explorer | The problem: folders like Downloads get messy; goal: organise safely, with preview and undo, and find files by a word. |
| 1:00–2:00 | VS Code / IDLE: the `organiser/` folder, each file briefly | One module per job (rules, scanner, mover, history, report, search) + `main.py`. The "plan first, then move" idea. |
| 2:00–3:30 | Run `main.py` | Live demo on `demo_folder`: 2 summary → 3 preview → 4 organise by type (show folders in Explorer) → 6 undo → 5 organise by date → 8 search "python" (matches inside Excel, Word, PowerPoint, PDF). |
| 3:30–4:15 | Code: `unique_destination()` in `mover.py`, the try/except in `execute_plan()`, `undo_last_run()` in `history.py`, `read_docx()` in `search.py` | Main code decisions: never overwrite, one error doesn't stop the run, how undo works, Office files are ZIP + XML. |
| 4:15–4:40 | Terminal: `python -m unittest discover -s tests -v` (or the Colab notebook) | 33 tests in temporary folders, all pass; the Colab notebook runs everything step by step. |
| 4:40–5:00 | Camera | Limitations / future ideas; you used Claude as an assistant (as in the README). Thanks. |

Before recording:
1. `python tools/make_demo_folder.py demo_folder` (fresh demo files).
2. Open the demo folder in File Explorer next to the program.
3. Do one practice run so you know what to say.
