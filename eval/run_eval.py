"""Day 9 evaluation: baseline (single prompt) vs current workflow.

Run from the project root:
    .venv\\Scripts\\python.exe eval\\run_eval.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core  # noqa: E402
import merge_review  # noqa: E402
import static_checks  # noqa: E402

EVAL_DIR = ROOT / "eval"

# Keyword checks are only a coarse evaluation aid for the baseline; they are not
# a substitute for human review. Results must be read with this limitation.
RULE_KEYWORDS = {
    "R01": ["null", "空指针", "判空"],
    "R02": ["异常", "exception", "catch", "吞"],
    "R03": ["资源", "close", "关闭", "泄漏", "reader"],
    "R04": ["sql", "注入", "拼接", "prepared"],
    "R05": ["密钥", "key", "硬编码", "secret"],
    "R06": ["手机号", "phone", "pii", "脱敏", "日志"],
    "R07": ["n+1", "循环", "findbyid", "重复查询"],
    "R08": ["边界", "100", "compareto", ">=", "优惠"],
    "R09": ["simpledateformat", "线程安全", "日期"],
    "R10": ["getstatus", "null", "常量", "equals"],
}


def _text(comments: list[dict]) -> str:
    parts = []
    for c in comments:
        parts.extend([
            str(c.get("message", "")),
            str(c.get("evidence", "")),
            str(c.get("suggestion", "")),
        ])
    return "\n".join(parts).lower()


def _keyword_hit(rule: str | None, comments: list[dict]) -> bool | None:
    if not rule:
        return None
    text = _text(comments)
    return any(word.lower() in text for word in RULE_KEYWORDS.get(rule, []))


def baseline_review(item: dict, files: list[dict], patch: str) -> dict:
    """Single prompt, no context/rules/static checks, no JSON retry."""
    start = time.perf_counter()
    system = """你是 Java 代码评审助手。只根据本次 diff 输出 JSON：
{"summary": "本次变更的主要风险", "comments": [{"file": "...", "line": 12, "severity": "high|medium|low", "category": "bug|security|performance|style", "evidence": "...", "suggestion": "..."}]}
没有明确问题时 comments 返回 []。只输出一个 JSON 对象，不要 markdown 代码块。"""
    user = f"""项目：{item['title']}

Diff:
```diff
{patch}
```

请输出 JSON。"""
    raw, error = core.call_llm(system, user)
    latency = round((time.perf_counter() - start) * 1000, 1)
    if error or raw is None:
        return {"comments": [], "summary": "", "error": error or "baseline failed", "invalid_count": 0, "latency_ms": latency, "raw": raw}
    try:
        data = core.extract_json_object(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON 根节点不是对象")
    except Exception as exc:  # noqa: BLE001
        return {"comments": [], "summary": "", "error": f"invalid JSON: {exc}", "invalid_count": 0, "latency_ms": latency, "raw": raw}
    normalized = core.normalize_review(data, files)
    for comment in normalized["comments"]:
        comment["source"] = "baseline"
    normalized["error"] = None
    normalized["latency_ms"] = latency
    normalized["raw"] = raw
    return normalized


def workflow_review(item: dict, files: list[dict], patch: str) -> dict:
    start = time.perf_counter()
    context = core.read_context(files[0]["path"], patch)
    hits = core.retrieve_rules(core.build_query(item, files), k=3)
    findings = static_checks.run_static_checks(files)
    result = core.llm_review(item, files, context, hits, findings, patch)
    merged = merge_review.merge_reviews(findings, result.get("comments", []))
    result["merged"] = merged
    result["static_findings"] = findings
    result["rule_hits"] = hits
    result["latency_ms_total"] = round((time.perf_counter() - start) * 1000, 1)
    return result


def main() -> None:
    manifest = core.load_manifest()
    rows = []
    for item in manifest:
        patch = core.load_patch(item["id"])
        files = core.parse_patch(patch)
        wf = workflow_review(item, files, patch)
        base = baseline_review(item, files, patch)

        expected_rule = item.get("expected_rule")
        wf_comments = wf.get("comments", [])
        wf_merged = wf.get("merged", [])
        base_comments = base.get("comments", [])
        wf_rule_hit = None if item["kind"] == "clean" else any(c.get("rule") == expected_rule for c in wf_merged)
        wf_keyword_hit = _keyword_hit(expected_rule, wf_comments)
        base_keyword_hit = _keyword_hit(expected_rule, base_comments)

        rows.append({
            "id": item["id"],
            "kind": item["kind"],
            "expected_rule": expected_rule,
            "workflow_rule_hit": wf_rule_hit,
            "workflow_llm_keyword_hit": wf_keyword_hit,
            "workflow_merged_count": len(wf_merged),
            "workflow_static_count": len(wf.get("static_findings", [])),
            "workflow_error": wf.get("error"),
            "workflow_attempts": wf.get("attempts", 0),
            "workflow_latency_ms": wf.get("latency_ms", 0),
            "workflow_total_latency_ms": wf.get("latency_ms_total", 0),
            "baseline_keyword_hit": base_keyword_hit,
            "baseline_comment_count": len(base_comments),
            "baseline_error": base.get("error"),
            "baseline_invalid_count": base.get("invalid_count", 0),
            "baseline_latency_ms": base.get("latency_ms", 0),
            "baseline_source": "single_prompt",
        })

    bugs = [r for r in rows if r["kind"] == "bug"]
    cleans = [r for r in rows if r["kind"] == "clean"]
    summary = {
        "cases": len(rows),
        "bugs": len(bugs),
        "clean": len(cleans),
        "workflow_bug_rule_hit": f"{sum(bool(r['workflow_rule_hit']) for r in bugs)}/{len(bugs)}",
        "workflow_clean_no_comment": f"{sum(r['workflow_merged_count'] == 0 for r in cleans)}/{len(cleans)}",
        "workflow_llm_bug_keyword_hit": f"{sum(bool(r['workflow_llm_keyword_hit']) for r in bugs)}/{len(bugs)}",
        "workflow_llm_clean_no_comment": f"{sum(r['workflow_merged_count'] == 0 and r['workflow_llm_keyword_hit'] is None for r in cleans)}/{len(cleans)}",
        "baseline_bug_keyword_hit": f"{sum(bool(r['baseline_keyword_hit']) for r in bugs)}/{len(bugs)}",
        "baseline_clean_no_comment": f"{sum(r['baseline_comment_count'] == 0 for r in cleans)}/{len(cleans)}",
        "workflow_errors": sum(bool(r["workflow_error"]) for r in rows),
        "baseline_errors": sum(bool(r["baseline_error"]) for r in rows),
        "avg_workflow_latency_ms": round(sum(r["workflow_latency_ms"] for r in rows) / len(rows), 1),
        "avg_baseline_latency_ms": round(sum(r["baseline_latency_ms"] for r in rows) / len(rows), 1),
        "note": "关键词命中是粗评估，不等同于人工准确率；干净样例的误报应结合人工复核。",
    }

    result = {"summary": summary, "rows": rows}
    (EVAL_DIR / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Day 9 评测结果",
        "",
        "> 基线：单 Prompt 直接看 diff（无上下文、无规则、无静态检查、无 JSON 重试）。",
        "> 工作流：diff 解析 + 上下文 + BM25 规则 + 静态检查 + LLM（重试/校验）+ 合并。",
        "> 注意：关键词命中是粗评估，不等同于人工准确率；数字来自本次真实运行，不能复用。",
        "",
        "## 汇总",
        "",
        "| 指标 | 结果 |",
        "|---|---|",
        f"| 样例数 | {summary['cases']}（{summary['bugs']} bug + {summary['clean']} clean） |",
        f"| 工作流 bug 命中期望规则 | {summary['workflow_bug_rule_hit']} |",
        f"| 工作流 clean 无意见 | {summary['workflow_clean_no_comment']} |",
        f"| 工作流 LLM 意见关键词命中 | {summary['workflow_llm_bug_keyword_hit']} |",
        f"| 基线 bug 关键词命中 | {summary['baseline_bug_keyword_hit']} |",
        f"| 基线 clean 无意见 | {summary['baseline_clean_no_comment']} |",
        f"| 工作流错误数 | {summary['workflow_errors']} |",
        f"| 基线错误数 | {summary['baseline_errors']} |",
        f"| 平均 LLM 耗时（工作流） | {summary['avg_workflow_latency_ms']} ms |",
        f"| 平均耗时（基线） | {summary['avg_baseline_latency_ms']} ms |",
        "",
        "## 逐条结果",
        "",
        "| id | 类型 | 期望规则 | 工作流规则命中 | 工作流合并数 | 工作流LLM关键词 | 基线关键词 | 基线意见数 | 工作流错误 | 基线错误 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} | {r['kind']} | {r['expected_rule'] or '-'} | "
            f"{r['workflow_rule_hit']} | {r['workflow_merged_count']} | "
            f"{r['workflow_llm_keyword_hit']} | {r['baseline_keyword_hit']} | "
            f"{r['baseline_comment_count']} | {r['workflow_error'] or '-'} | {r['baseline_error'] or '-'} |"
        )
    lines += [
        "",
        "## 说明",
        "",
        "- 工作流规则命中由静态检查保证；LLM 关键词命中用于观察 LLM 是否也识别出问题。",
        "- 基线没有静态检查/规则/上下文，结果用于对比，不应把关键词命中当成精确准确率。",
        "- 所有指标来自本次真实运行；请结合人工复核和失败案例阅读。",
    ]
    (EVAL_DIR / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
