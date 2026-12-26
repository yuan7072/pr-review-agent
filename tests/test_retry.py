from __future__ import annotations

import json
import unittest
from unittest.mock import patch

import core
import static_checks


class LlmRetryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.item = [m for m in core.load_manifest() if m["id"] == "bug_01_null_cancel"][0]
        self.patch = core.load_patch(self.item["id"])
        self.files = core.parse_patch(self.patch)
        self.context = core.read_context(self.files[0]["path"], self.patch)
        self.hits = core.retrieve_rules(core.build_query(self.item, self.files), k=3)
        self.findings = static_checks.run_static_checks(self.files)
        self.file = self.files[0]["path"]
        self.line = self.files[0]["hunks"][0]["lines"][0]["new_line"]
        self.valid = json.dumps({
            "summary": "ok",
            "comments": [{
                "file": self.file,
                "line": self.line,
                "severity": "high",
                "category": "bug",
                "evidence": "e",
                "suggestion": "s",
            }],
        }, ensure_ascii=False)

    def _run(self, side_effect):
        with patch.object(core, "llm_configured", return_value=True), \
             patch.object(core, "call_llm", side_effect=side_effect) as mocked, \
             patch("core.time.sleep", return_value=None):
            result = core.llm_review(
                self.item, self.files, self.context, self.hits, self.findings, self.patch
            )
        return result, mocked

    def test_transient_error_retries_once(self) -> None:
        result, mocked = self._run([
            (None, "LLM 调用失败：TimeoutError: timed out"),
            (self.valid, None),
        ])
        self.assertIsNone(result["error"])
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(len(result["comments"]), 1)
        self.assertEqual(mocked.call_count, 2)
        self.assertTrue(result["retry_reasons"])

    def test_invalid_json_retries_once(self) -> None:
        result, mocked = self._run([("not json at all", None), (self.valid, None)])
        self.assertIsNone(result["error"])
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(len(result["comments"]), 1)
        self.assertIn("invalid_json", " ".join(result["retry_reasons"]))
        self.assertEqual(mocked.call_count, 2)

    def test_auth_error_does_not_retry(self) -> None:
        result, mocked = self._run([(None, "LLM HTTP 401: invalid key"), (self.valid, None)])
        self.assertIn("HTTP 401", result["error"])
        self.assertEqual(result["attempts"], 1)
        self.assertEqual(mocked.call_count, 1)

    def test_no_key_does_not_call(self) -> None:
        with patch.object(core, "llm_configured", return_value=False), \
             patch.object(core, "call_llm") as mocked:
            result = core.llm_review(
                self.item, self.files, self.context, self.hits, self.findings, self.patch
            )
        self.assertEqual(result["error"], "LLM_API_KEY 未配置")
        self.assertEqual(result["attempts"], 0)
        self.assertEqual(mocked.call_count, 0)


if __name__ == "__main__":
    unittest.main()
