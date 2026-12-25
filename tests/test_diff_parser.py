from __future__ import annotations

import unittest
from pathlib import Path

import core

ROOT = Path(__file__).resolve().parent.parent


class DiffParserTest(unittest.TestCase):
    def test_all_fixtures_parse(self) -> None:
        for path in sorted((ROOT / "fixtures").glob("*.patch")):
            files = core.parse_patch(path.read_text(encoding="utf-8"))
            self.assertEqual(len(files), 1, path.name)
            self.assertGreaterEqual(len(files[0]["hunks"]), 1, path.name)

    def test_removed_lines_and_line_numbers(self) -> None:
        patch = core.load_patch("bug_01_null_cancel")
        files = core.parse_patch(patch)
        file = files[0]
        self.assertEqual(file["path"], "src/main/java/com/example/review/OrderService.java")
        self.assertEqual(len(file["removed"]), 3)
        self.assertEqual(len(file["added"]), 0)
        self.assertIn("order == null", file["removed"][0]["text"])
        self.assertEqual(file["hunks"][0]["new_start"], 11)

    def test_added_line_new_number(self) -> None:
        patch = core.load_patch("clean_01_require_non_null")
        files = core.parse_patch(patch)
        file = files[0]
        self.assertEqual(len(file["added"]), 1)
        self.assertIn("requireNonNull", file["added"][0]["text"])
        self.assertGreater(file["added"][0]["line"], 0)

    def test_security_added_line(self) -> None:
        patch = core.load_patch("bug_07_sql_injection")
        files = core.parse_patch(patch)
        added = files[0]["added"]
        self.assertEqual(len(added), 1)
        self.assertIn("user_id = ", added[0]["text"])
        self.assertIn("userId", added[0]["text"])

    def test_context_lines_increment_both_sides(self) -> None:
        patch = core.load_patch("bug_08_boundary")
        files = core.parse_patch(patch)
        hunk = files[0]["hunks"][0]
        context = [line for line in hunk["lines"] if line["kind"] == "context"]
        self.assertTrue(context)
        for line in context:
            self.assertIsNotNone(line["old_line"])
            self.assertIsNotNone(line["new_line"])


if __name__ == "__main__":
    unittest.main()
