"""Automatic tests for the File Organiser.

Run from the project folder:  python -m unittest discover -s tests -v
Every test works inside a temporary folder, so no real files are touched.
"""

import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from organiser import history, mover, report, rules, scanner, search  # noqa: E402
from tools.make_demo_folder import make_demo_folder, write_docx, write_pptx, write_xlsx  # noqa: E402

LOOKUP = rules.build_lookup(rules.normalise_rules(rules.DEFAULT_RULES))


class TempFolderTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def make(self, *names):
        for name in names:
            (self.folder / name).write_text("x", encoding="utf-8")


class TestRules(TempFolderTest):
    def test_category_is_case_insensitive(self):
        self.assertEqual(rules.get_category("PHOTO.JPG", LOOKUP), "Images")

    def test_unknown_and_missing_extension_go_to_others(self):
        self.assertEqual(rules.get_category("data.xyz", LOOKUP), rules.OTHER_FOLDER)
        self.assertEqual(rules.get_category("README", LOOKUP), rules.OTHER_FOLDER)

    def test_normalise_adds_dot_and_lowercases(self):
        clean = rules.normalise_rules({"Pics": ["JPG", ".Png"]})
        self.assertEqual(clean, {"Pics": [".jpg", ".png"]})

    def test_normalise_rejects_bad_structure(self):
        with self.assertRaises(ValueError):
            rules.normalise_rules({"Pics": ".jpg"})

    def test_load_rules_from_file(self):
        path = self.folder / "rules.json"
        path.write_text(json.dumps({"Books": ["epub"]}), encoding="utf-8")
        self.assertEqual(rules.load_rules(path), {"Books": [".epub"]})

    def test_broken_rules_file_falls_back_to_defaults(self):
        path = self.folder / "rules.json"
        path.write_text("{ not json", encoding="utf-8")
        self.assertIn("Images", rules.load_rules(path))

    def test_missing_rules_file_falls_back_to_defaults(self):
        self.assertIn("Images", rules.load_rules(self.folder / "nope.json"))


class TestScanner(TempFolderTest):
    def test_scan_skips_folders_and_hidden_files(self):
        self.make("a.txt", ".hidden", scanner.HISTORY_FILE_NAME)
        (self.folder / "sub").mkdir()
        names = [p.name for p in scanner.scan_folder(self.folder)]
        self.assertEqual(names, ["a.txt"])

    def test_scan_missing_folder_raises(self):
        with self.assertRaises(FileNotFoundError):
            scanner.scan_folder(self.folder / "missing")

    def test_summary_counts(self):
        self.make("a.jpg", "b.png", "c.pdf")
        summary = scanner.summarise(scanner.scan_folder(self.folder), LOOKUP)
        self.assertEqual(summary["Images"]["count"], 2)
        self.assertEqual(summary["Documents"]["count"], 1)

    def test_format_size(self):
        self.assertEqual(scanner.format_size(500), "500 B")
        self.assertEqual(scanner.format_size(1536), "1.5 KB")


class TestMover(TempFolderTest):
    def test_organise_by_type(self):
        self.make("a.jpg", "b.pdf", "c.xyz")
        plan = mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP)
        results = mover.execute_plan(plan)
        self.assertTrue(all(r["status"] == "moved" for r in results))
        self.assertTrue((self.folder / "Images" / "a.jpg").exists())
        self.assertTrue((self.folder / "Documents" / "b.pdf").exists())
        self.assertTrue((self.folder / "Others" / "c.xyz").exists())

    def test_dry_run_moves_nothing(self):
        self.make("a.jpg")
        plan = mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP)
        results = mover.execute_plan(plan, dry_run=True)
        self.assertEqual(results[0]["status"], "preview")
        self.assertTrue((self.folder / "a.jpg").exists())
        self.assertFalse((self.folder / "Images").exists())

    def test_name_conflict_gets_new_name(self):
        (self.folder / "Images").mkdir()
        (self.folder / "Images" / "a.jpg").write_text("old", encoding="utf-8")
        self.make("a.jpg")
        plan = mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP)
        self.assertEqual(plan[0][1].name, "a (1).jpg")
        mover.execute_plan(plan)
        self.assertEqual((self.folder / "Images" / "a.jpg").read_text(encoding="utf-8"), "old")
        self.assertTrue((self.folder / "Images" / "a (1).jpg").exists())

    def test_organise_by_date(self):
        self.make("old.txt")
        stamp = datetime(2024, 3, 15).timestamp()
        os.utime(self.folder / "old.txt", (stamp, stamp))
        plan = mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP, mover.MODE_DATE)
        self.assertEqual(plan[0][1], self.folder / "2024" / "2024-03" / "old.txt")

    def test_unknown_mode_raises(self):
        self.make("a.txt")
        with self.assertRaises(ValueError):
            mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP, "size")

    def test_error_on_one_file_does_not_stop_others(self):
        self.make("a.jpg", "b.pdf")
        plan = mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP)
        (self.folder / "a.jpg").unlink()  # file disappears before moving
        results = mover.execute_plan(plan)
        statuses = sorted(r["status"] for r in results)
        self.assertEqual(statuses, ["error", "moved"])


class TestHistory(TempFolderTest):
    def organise(self):
        plan = mover.plan_moves(self.folder, scanner.scan_folder(self.folder), LOOKUP)
        results = mover.execute_plan(plan)
        history.record_run(self.folder, results)
        return results

    def test_undo_restores_files_and_removes_empty_folders(self):
        self.make("a.jpg", "b.pdf")
        self.organise()
        restored, problems = history.undo_last_run(self.folder)
        self.assertEqual((restored, problems), (2, []))
        self.assertTrue((self.folder / "a.jpg").exists())
        self.assertFalse((self.folder / "Images").exists())
        self.assertEqual(history.load_history(self.folder), [])

    def test_undo_only_last_run(self):
        self.make("a.jpg")
        self.organise()
        self.make("b.pdf")
        self.organise()
        history.undo_last_run(self.folder)
        self.assertTrue((self.folder / "b.pdf").exists())
        self.assertTrue((self.folder / "Images" / "a.jpg").exists())

    def test_undo_with_nothing_to_undo(self):
        restored, problems = history.undo_last_run(self.folder)
        self.assertEqual(restored, 0)
        self.assertEqual(problems, ["Nothing to undo."])

    def test_damaged_history_is_ignored(self):
        (self.folder / scanner.HISTORY_FILE_NAME).write_text("garbage", encoding="utf-8")
        self.assertEqual(history.load_history(self.folder), [])


class TestReport(TempFolderTest):
    def test_csv_report(self):
        results = [{"source": "a", "destination": "b", "status": "moved", "message": ""}]
        path = report.write_csv_report(results, self.folder / "r.csv")
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "source,destination,status,message")
        self.assertEqual(lines[1], "a,b,moved,")

    def test_count_by_status(self):
        results = [{"status": "moved"}, {"status": "moved"}, {"status": "error"}]
        self.assertEqual(report.count_by_status(results), {"moved": 2, "error": 1})


class TestSearch(TempFolderTest):
    def names(self, results):
        return [r["path"].name for r in results]

    def test_match_in_file_name_is_case_insensitive(self):
        self.make("Python_Notes.jpg", "other.jpg")
        results, _ = search.search_folder(self.folder, "python")
        self.assertEqual(self.names(results), ["Python_Notes.jpg"])
        self.assertTrue(results[0]["name_match"])

    def test_match_inside_text_file_gives_line_number(self):
        (self.folder / "notes.txt").write_text("first line\nI like Python a lot\n", encoding="utf-8")
        results, _ = search.search_folder(self.folder, "PYTHON")
        self.assertEqual(results[0]["hits"][0][0], "line 2")
        self.assertIn("Python", results[0]["hits"][0][1])

    def test_match_inside_word_excel_powerpoint(self):
        write_docx(self.folder / "a.docx", ["Hello", "Big house from above"])
        write_xlsx(self.folder / "b.xlsx", [["Item", "Cost"], ["Big house", "100"]])
        write_pptx(self.folder / "c.pptx", ["Intro", "The big house project"])
        results, skipped = search.search_folder(self.folder, "big house")
        self.assertEqual(self.names(results), ["a.docx", "b.xlsx", "c.pptx"])
        places = [r["hits"][0][0] for r in results]
        self.assertEqual(places, ["paragraph 2", "sheet 1", "slide 2"])
        self.assertEqual(skipped, 0)

    def test_file_without_extension_is_searched_as_text(self):
        (self.folder / "README").write_text("Notes about the big house", encoding="utf-8")
        results, _ = search.search_folder(self.folder, "house")
        self.assertEqual(self.names(results), ["README"])

    def test_arabic_text_is_found(self):
        (self.folder / "ar.txt").write_text("هذا بيت كبير", encoding="utf-8")
        results, _ = search.search_folder(self.folder, "بيت كبير")
        self.assertEqual(self.names(results), ["ar.txt"])

    def test_searches_sub_folders_but_not_hidden_files(self):
        (self.folder / "Documents").mkdir()
        (self.folder / "Documents" / "deep.txt").write_text("python", encoding="utf-8")
        (self.folder / ".secret.txt").write_text("python", encoding="utf-8")
        results, _ = search.search_folder(self.folder, "python")
        self.assertEqual(self.names(results), ["deep.txt"])

    def test_damaged_office_file_is_reported_not_crashing(self):
        (self.folder / "broken.docx").write_text("not a zip file", encoding="utf-8")
        (self.folder / "good.txt").write_text("python", encoding="utf-8")
        results, skipped = search.search_folder(self.folder, "python")
        self.assertEqual(self.names(results), ["good.txt"])
        self.assertEqual(skipped, 1)

    def test_no_match_and_empty_query(self):
        self.make("a.txt")
        self.assertEqual(search.search_folder(self.folder, "zzz")[0], [])
        with self.assertRaises(ValueError):
            search.search_folder(self.folder, "   ")

    def test_snippet_is_short_and_marked(self):
        text = "x" * 100 + "python" + "y" * 100
        snippet = search.make_snippet(text, 100, 6)
        self.assertTrue(snippet.startswith("...") and snippet.endswith("..."))
        self.assertIn("python", snippet)

    def test_demo_folder_is_searchable(self):
        make_demo_folder(self.folder)
        results, skipped = search.search_folder(self.folder, "python")
        found = self.names(results)
        for name in ["budget.xlsx", "cv_draft.docx", "slides_week7.pptx", "todo.txt", "script.py"]:
            self.assertIn(name, found)
        self.assertEqual(skipped, 0)
        # The demo PDF is only searched inside when the optional pypdf package is installed.
        self.assertEqual("lecture_notes.pdf" in found, search.PdfReader is not None)


if __name__ == "__main__":
    unittest.main()
