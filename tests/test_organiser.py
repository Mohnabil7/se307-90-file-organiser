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

from organiser import history, mover, report, rules, scanner  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
