# Presentation video plan (about 5 minutes)

Requirement: you appear in the video and present the project yourself, about 5 minutes.
Record your screen together with your camera (small webcam box in a corner), e.g. with
Microsoft Clipchamp, Zoom (record a meeting with yourself) or OBS.
Upload to YouTube as **Unlisted** (or Google Drive with "anyone with the link can view"),
then put the link in STIX and in README.md.

| Time | Show on screen | What to say (in your own words) |
|---|---|---|
| 0:00–0:30 | Camera, then the GitHub repo page | Name, student number, course SE307, topic SE307-90 File Organiser. |
| 0:30–1:00 | A messy demo folder in File Explorer | The problem: folders like Downloads get messy; goal: organise safely, with preview and undo. |
| 1:00–2:00 | VS Code: the `organiser/` folder, then each file briefly | The design: one module per job (rules, scanner, mover, history, report) + `main.py` menu. Explain the "plan first, then move" idea. |
| 2:00–3:30 | Terminal: `python main.py` | Live demo on `demo_folder`: 1 choose folder → 2 summary → 3 preview → 4 organise by type (show the folders in Explorer) → 6 undo → 5 organise by date → 8 search for "python" (show the matches inside the Excel, Word and PowerPoint files). |
| 3:30–4:15 | Code: `unique_destination()` in `mover.py`, the try/except in `execute_plan()`, `undo_last_run()` in `history.py` | Two or three main code decisions: never overwrite, one error doesn't stop the run, how undo works. |
| 4:15–4:40 | Terminal: `python -m unittest discover -s tests -v` | 23 tests, temporary folders, all pass. |
| 4:40–5:00 | Camera | Limitations / future ideas, and say you used Claude as an assistant (as in the README). Thanks. |

Before recording:
1. `python tools/make_demo_folder.py demo_folder` (fresh demo files).
2. Open the demo folder in File Explorer next to the terminal.
3. Do one practice run so you know what to say.
