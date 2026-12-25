from __future__ import annotations

import unittest
from pathlib import Path

import core

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_TOP_RULE = {
    "bug_01_null_cancel": "R01",
    "bug_02_n_plus_one": "R07",
    "bug_03_swallow_exception": "R02",
    "bug_04_hardcoded_key": "R05",
    "bug_05_resource_leak": "R03",
    "bug_06_log_pii": "R06",
    "bug_07_sql_injection": "R04",
    "bug_08_boundary": "R08",
    "bug_09_thread_unsafe_formatter": "R09",
    "bug_10_null_status": "R10",
}


class RetrievalTest(unittest.TestCase):
    def test_rules_loaded(self) -> None:
        rules = core.load_rules()
        self.assertEqual(len(rules), 12)
        self.assertEqual(rules[0]["id"], "R01")
        self.assertIn("空指针", rules[0]["title"])

    def test_expected_top_rule_for_bugs(self) -> None:
        manifest = {item["id"]: item for item in core.load_manifest()}
        for fixture_id, expected_rule in EXPECTED_TOP_RULE.items():
            item = manifest[fixture_id]
            files = core.parse_patch(core.load_patch(fixture_id))
            query = core.build_query(item, files)
            hits = core.retrieve_rules(query, k=3)
            self.assertTrue(hits, fixture_id)
            self.assertEqual(hits[0]["id"], expected_rule, fixture_id)

    def test_context_for_order_service(self) -> None:
        patch = core.load_patch("bug_01_null_cancel")
        context = core.read_context("src/main/java/com/example/review/OrderService.java", patch)
        self.assertIn("class OrderService", context["current"]["content"])
        related_paths = {rel["path"] for rel in context["related"]}
        self.assertIn("src/main/java/com/example/review/Order.java", related_paths)
        self.assertIn("src/main/java/com/example/review/OrderRepository.java", related_paths)

    def test_context_for_payment_service(self) -> None:
        patch = core.load_patch("bug_04_hardcoded_key")
        context = core.read_context("src/main/java/com/example/review/PaymentService.java", patch)
        related_paths = {rel["path"] for rel in context["related"]}
        self.assertIn("src/main/java/com/example/review/Order.java", related_paths)


if __name__ == "__main__":
    unittest.main()
