from __future__ import annotations

import unittest

import core
import merge_review
import static_checks

FILE = "src/main/java/com/example/review/OrderService.java"


class MergeReviewTest(unittest.TestCase):
    def test_static_and_llm_on_same_line_merge(self) -> None:
        files = core.parse_patch(core.load_patch("bug_01_null_cancel"))
        findings = static_checks.run_static_checks(files)
        llm = [{
            "file": FILE,
            "line": findings[0]["line"],
            "severity": "high",
            "category": "bug",
            "evidence": "LLM evidence",
            "suggestion": "LLM suggestion",
            "source": "llm",
        }]
        merged = merge_review.merge_reviews(findings, llm)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["source"], "static+llm")
        self.assertEqual(merged[0]["rule"], "R01")
        self.assertEqual(merged[0]["suggestion"], "LLM suggestion")
        self.assertIn("LLM evidence", merged[0]["evidence"])

    def test_repeated_static_rule_is_collapsed(self) -> None:
        files = core.parse_patch(core.load_patch("bug_09_thread_unsafe_formatter"))
        findings = static_checks.run_static_checks(files)
        self.assertGreaterEqual(len(findings), 2)
        merged = merge_review.merge_reviews(findings, [])
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["source"], "static")
        self.assertEqual(merged[0]["rule"], "R09")

    def test_llm_only_item_kept(self) -> None:
        llm = [{
            "file": FILE,
            "line": 999,
            "severity": "low",
            "category": "style",
            "evidence": "ev",
            "suggestion": "sug",
            "source": "llm",
        }]
        merged = merge_review.merge_reviews([], llm)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["source"], "llm")
        self.assertEqual(merged[0]["rule"], "")

    def test_sorting_and_limit(self) -> None:
        findings = []
        for i in range(1, 13):
            findings.append({
                "file": FILE,
                "line": i,
                "severity": "low" if i % 2 == 0 else "high",
                "message": f"m{i}",
                "evidence": f"e{i}",
                "rule": "R01",
                "source": "static",
            })
        merged = merge_review.merge_reviews(findings, [])
        self.assertEqual(len(merged), 10)
        self.assertEqual(merged[0]["severity"], "high")


if __name__ == "__main__":
    unittest.main()
