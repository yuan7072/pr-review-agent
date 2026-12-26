from __future__ import annotations

import unittest

import core
import static_checks

EXPECTED_RULE = {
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

CLEAN_IDS = [
    "clean_01_require_non_null",
    "clean_02_use_signum",
    "clean_03_refund_guard",
    "clean_04_nio_reader",
    "clean_05_iso_formatter",
    "clean_06_require_order_id",
    "clean_07_sql_constant",
    "clean_08_notify_null_guard",
    "clean_09_order_require_fields",
    "clean_10_date_null_guard",
]


class StaticChecksTest(unittest.TestCase):
    def test_each_bug_fixture_hits_expected_rule(self) -> None:
        for fixture_id, rule in EXPECTED_RULE.items():
            files = core.parse_patch(core.load_patch(fixture_id))
            findings = static_checks.run_static_checks(files)
            self.assertTrue(
                any(item["rule"] == rule for item in findings),
                f"{fixture_id} expected {rule}, got {[x['rule'] for x in findings]}",
            )

    def test_clean_fixtures_have_no_static_findings(self) -> None:
        for fixture_id in CLEAN_IDS:
            files = core.parse_patch(core.load_patch(fixture_id))
            findings = static_checks.run_static_checks(files)
            self.assertEqual(findings, [], fixture_id)

    def test_finding_shape(self) -> None:
        files = core.parse_patch(core.load_patch("bug_07_sql_injection"))
        finding = static_checks.run_static_checks(files)[0]
        self.assertEqual(set(finding), {"file", "line", "rule", "severity", "message", "evidence", "source"})
        self.assertEqual(finding["source"], "static")
        self.assertIsInstance(finding["line"], int)
        self.assertGreater(finding["line"], 0)


if __name__ == "__main__":
    unittest.main()
