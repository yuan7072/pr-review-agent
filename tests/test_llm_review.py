from __future__ import annotations

import unittest

import core
import static_checks


class LlmReviewHelpersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.item = [m for m in core.load_manifest() if m["id"] == "bug_01_null_cancel"][0]
        self.patch = core.load_patch(self.item["id"])
        self.files = core.parse_patch(self.patch)
        self.context = core.read_context(self.files[0]["path"], self.patch)
        self.hits = core.retrieve_rules(core.build_query(self.item, self.files), k=3)
        self.findings = static_checks.run_static_checks(self.files)

    def test_extract_json_fenced(self) -> None:
        raw = '```json\n{"summary": "ok", "comments": []}\n```'
        self.assertEqual(core.extract_json_object(raw), {"summary": "ok", "comments": []})

    def test_normalize_filters_bad_comments(self) -> None:
        file = self.files[0]["path"]
        good_line = self.files[0]["hunks"][0]["lines"][0]["new_line"]
        data = {
            "summary": "总体风险",
            "comments": [
                {
                    "file": file,
                    "line": good_line,
                    "severity": "high",
                    "category": "bug",
                    "evidence": "证据",
                    "suggestion": "建议",
                },
                {"file": "not/a/file.java", "line": 1, "evidence": "x", "suggestion": "y"},
                {"file": file, "line": 99999, "evidence": "x", "suggestion": "y"},
                {"file": file, "line": good_line, "evidence": "", "suggestion": ""},
            ],
        }
        result = core.normalize_review(data, self.files)
        self.assertEqual(result["summary"], "总体风险")
        self.assertEqual(len(result["comments"]), 1)
        self.assertEqual(result["comments"][0]["source"], "llm")
        self.assertEqual(result["invalid_count"], 3)

    def test_prompt_contains_constraints_and_not_expected(self) -> None:
        system, user = core.build_review_prompt(
            self.item, self.files, self.context, self.hits, self.findings, self.patch
        )
        self.assertIn("只输出一个 JSON 对象", system)
        self.assertIn("不执行", system)
        self.assertIn("## Diff", user)
        self.assertIn("## 静态检查结果", user)
        self.assertNotIn(self.item["expected"], user)


if __name__ == "__main__":
    unittest.main()
