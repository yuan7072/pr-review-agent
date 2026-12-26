from __future__ import annotations

import unittest

import draft_review


class DraftReviewTest(unittest.TestCase):
    def setUp(self) -> None:
        self.item = {"id": "bug_01_null_cancel", "title": "cancelOrder 缺少 null 检查"}
        self.comments = [
            {
                "file": "src/main/java/com/example/review/OrderService.java",
                "line": 14,
                "severity": "high",
                "category": "bug",
                "rule": "R01",
                "message": "原有 null 检查被删除",
                "evidence": "order 可能为 null",
                "suggestion": "补充 null 检查",
                "source": "static+llm",
            }
        ]

    def test_draft_has_status_and_counts(self) -> None:
        draft = draft_review.build_draft(self.item, self.comments, summary="总结", ignored_count=2)
        self.assertEqual(draft["json"]["status"], "draft")
        self.assertEqual(draft["json"]["kept_count"], 1)
        self.assertEqual(draft["json"]["ignored_count"], 2)
        self.assertIn("DRAFT", draft["markdown"])
        self.assertIn("忽略：2 条", draft["markdown"])
        self.assertIn("R01", draft["markdown"])
        self.assertIn("补充 null 检查", draft["markdown"])

    def test_empty_draft(self) -> None:
        draft = draft_review.build_draft(self.item, [])
        self.assertIn("没有保留的意见", draft["markdown"])
        self.assertEqual(draft["json"]["kept_count"], 0)


if __name__ == "__main__":
    unittest.main()
