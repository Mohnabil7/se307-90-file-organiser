"""File Organiser (SE307-90) - interactive menu.

Run:  python main.py
"""

from datetime import datetime
from pathlib import Path

from organiser import history, mover, report, rules, scanner, search

PROJECT_DIR = Path(__file__).resolve().parent
RULES_FILE = PROJECT_DIR / "config" / "rules.json"
REPORTS_DIR = PROJECT_DIR / "reports"

MENU = """
========== FILE ORGANISER ==========
Folder: {folder}
1. Choose folder
2. Show summary (files per category)
3. Preview organising (nothing is moved)
4. Organise by file type
5. Organise by date (year/month)
6. Undo last organise
7. Show category rules
8. Search files (by name and content)
0. Exit
===================================="""


DEMO_FOLDER = PROJECT_DIR / "demo_folder"


def find_folder(text):
    """Turn what the user typed into an existing folder, or None.

    Relative names are tried from the current folder first, then from the
    project folder, so typing just 'demo_folder' works from IDLE too.
    """
    path = Path(text).expanduser()
    for candidate in (path, PROJECT_DIR / path):
        if candidate.is_dir():
            return candidate.resolve()
    return None


def ask_folder():
    """Ask the user for a folder until a valid one is given.

    Pressing Enter alone chooses the demo folder (if it exists); 'q' cancels.
    """
    while True:
        if DEMO_FOLDER.is_dir():
            prompt = "Folder path (press Enter for demo_folder, q to cancel): "
        else:
            prompt = "Folder path (q to cancel): "
        text = input(prompt).strip().strip('"')
        if text.lower() == "q":
            return None
        if not text and DEMO_FOLDER.is_dir():
            folder = DEMO_FOLDER.resolve()
        else:
            folder = find_folder(text) if text else None
        if folder is not None:
            print(f"Selected folder: {folder}")
            return folder
        print("That folder does not exist. Please try again.")


def ask_yes_no(question):
    answer = input(f"{question} (y/n): ").strip().lower()
    return answer in ("y", "yes")


def ask_mode():
    answer = input("Organise by (1) type or (2) date? ").strip()
    return mover.MODE_DATE if answer == "2" else mover.MODE_TYPE


def get_files(folder):
    """Scan the folder, printing a message instead of crashing on errors."""
    try:
        return scanner.scan_folder(folder)
    except (FileNotFoundError, NotADirectoryError, PermissionError) as error:
        print(f"Error: {error}")
        return None


def show_summary(folder, lookup):
    files = get_files(folder)
    if files is not None:
        report.print_summary(scanner.summarise(files, lookup))


def preview(folder, lookup):
    files = get_files(folder)
    if not files:
        print("No files to organise.")
        return
    mode = ask_mode()
    plan = mover.plan_moves(folder, files, lookup, mode)
    print(f"\n{len(plan)} file(s) would be moved:")
    report.print_plan(plan, folder)


def organise(folder, lookup, mode):
    files = get_files(folder)
    if not files:
        print("No files to organise.")
        return

    plan = mover.plan_moves(folder, files, lookup, mode)
    print(f"\n{len(plan)} file(s) will be moved:")
    report.print_plan(plan, folder)
    if not ask_yes_no("\nContinue?"):
        print("Cancelled. Nothing was moved.")
        return

    results = mover.execute_plan(plan)
    saved = history.record_run(folder, results)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = report.write_csv_report(results, REPORTS_DIR / f"run_{stamp}.csv")

    counts = report.count_by_status(results)
    print(f"\nMoved: {counts.get('moved', 0)}   Errors: {counts.get('error', 0)}")
    for row in results:
        if row["status"] == "error":
            print(f"  ! {row['source']}: {row['message']}")
    print(f"Report saved to: {csv_path}")
    if saved:
        print("You can undo this with option 6.")


def undo(folder):
    if not ask_yes_no("Move the files of the last run back?"):
        return
    restored, problems = history.undo_last_run(folder)
    print(f"Restored {restored} file(s).")
    for message in problems:
        print(f"  ! {message}")


def search_files(folder):
    query = input("Search for (word or phrase): ").strip()
    if not query:
        print("Nothing to search for.")
        return
    try:
        results, skipped = search.search_folder(folder, query)
    except (OSError, ValueError) as error:
        print(f"Error: {error}")
        return

    if not results:
        print(f'No files match "{query}".')
    else:
        print(f'\n{len(results)} file(s) match "{query}":')
        for result in results:
            print(f"  {result['path'].relative_to(folder)}")
            if result["name_match"]:
                print("      (file name)")
            for place, snippet in result["hits"]:
                print(f"      {place}: {snippet}")
    if skipped:
        print(f"({skipped} file(s) could not be read and were searched by name only.)")
    if search.PdfReader is None and any(p.suffix.lower() == ".pdf" for p in search.list_all_files(folder)):
        print("(PDF files were searched by name only: install the optional 'pypdf' package "
              "to search inside them.)")


def show_rules(lookup_rules):
    print(f"Rules file: {RULES_FILE}")
    for category, extensions in lookup_rules.items():
        print(f"  {category:<15}{', '.join(extensions)}")
    print(f"  {rules.OTHER_FOLDER:<15}(everything else)")


def main():
    # Create the editable rules file the first time the program runs.
    if not RULES_FILE.exists():
        rules.save_rules(rules.DEFAULT_RULES, RULES_FILE)

    current_rules = rules.load_rules(RULES_FILE)
    lookup = rules.build_lookup(current_rules)
    folder = None

    while True:
        print(MENU.format(folder=folder or "(not selected)"))
        choice = input("Choose an option: ").strip()

        if choice == "0":
            print("Goodbye!")
            break
        if choice == "1":
            folder = ask_folder() or folder
            continue
        if choice == "7":
            show_rules(current_rules)
            continue
        if choice not in ("2", "3", "4", "5", "6", "8"):
            print("Invalid option, please enter a number from the menu.")
            continue
        if folder is None:
            print("First, choose the folder to work on.")
            folder = ask_folder()
            if folder is None:
                continue

        if choice == "2":
            show_summary(folder, lookup)
        elif choice == "3":
            preview(folder, lookup)
        elif choice == "4":
            organise(folder, lookup, mover.MODE_TYPE)
        elif choice == "5":
            organise(folder, lookup, mover.MODE_DATE)
        elif choice == "6":
            undo(folder)
        elif choice == "8":
            search_files(folder)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user.")
