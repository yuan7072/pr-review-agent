"""Day 6: merge static findings and LLM comments, dedupe and rank."""
from __future__ import annotations

RULE_CATEGORY = {
    "R01": "bug",
    "R02": "bug",
    "R03": "bug",
    "R04": "security",
    "R05": "security",
    "R06": "security",
    "R07": "performance",
    "R08": "bug",
    "R09": "concurrency",
    "R10": "bug",
}

SEVERITY_RANK = {"high": 3, "medium": 2, "low": 1}
MAX_ITEMS = 10


def _merge_evidence(*parts: str) -> str:
    seen = []
    for part in parts:
        text = (part or "").strip()
        if text and text not in seen:
            seen.append(text)
    return "\n".join(seen)


def _higher(a: str, b: str) -> str:
    return a if SEVERITY_RANK.get(a, 0) >= SEVERITY_RANK.get(b, 0) else b


def _static_groups(findings: list[dict]) -> list[dict]:
    """Collapse repeated static hits for the same rule+message in one file."""
    groups: dict[tuple, dict] = {}
    for item in findings:
        key = (item.get("file", ""), item.get("rule", ""), item.get("message", ""))
        if key not in groups:
            groups[key] = {
                "file": item.get("file", ""),
                "line": item.get("line", 0),
                "severity": item.get("severity", "medium"),
                "category": RULE_CATEGORY.get(item.get("rule", ""), "review"),
                "rule": item.get("rule", ""),
                "message": item.get("message", ""),
                "evidence": item.get("evidence", ""),
                "suggestion": "",
                "source": "static",
            }
        else:
            g = groups[key]
            g["line"] = min(g["line"], item.get("line", 0))
            g["severity"] = _higher(g["severity"], item.get("severity", "medium"))
            g["evidence"] = _merge_evidence(g["evidence"], item.get("evidence", ""))
    return list(groups.values())


def _llm_groups(comments: list[dict]) -> list[dict]:
    groups: dict[tuple, dict] = {}
    for item in comments:
        key = (item.get("file", ""), item.get("line", 0))
        if key not in groups:
            groups[key] = {
                "file": item.get("file", ""),
                "line": item.get("line", 0),
                "severity": item.get("severity", "medium"),
                "category": item.get("category", "review"),
                "rule": "",
                "message": "",
                "evidence": item.get("evidence", ""),
                "suggestion": item.get("suggestion", ""),
                "source": "llm",
            }
        else:
            g = groups[key]
            g["severity"] = _higher(g["severity"], item.get("severity", "medium"))
            g["evidence"] = _merge_evidence(g["evidence"], item.get("evidence", ""))
            g["suggestion"] = _merge_evidence(g["suggestion"], item.get("suggestion", ""))
    return list(groups.values())


def merge_reviews(static_findings: list[dict], llm_comments: list[dict]) -> list[dict]:
    merged = _static_groups(static_findings)

    for comment in _llm_groups(llm_comments):
        match = next(
            (
                item for item in merged
                if item["file"] == comment["file"] and item["line"] == comment["line"]
            ),
            None,
        )
        if match is None:
            merged.append(comment)
        else:
            match["severity"] = _higher(match["severity"], comment["severity"])
            match["category"] = comment["category"] or match["category"]
            match["evidence"] = _merge_evidence(match["evidence"], comment["evidence"])
            match["suggestion"] = _merge_evidence(match["suggestion"], comment["suggestion"])
            match["source"] = "static+llm"

    merged.sort(key=lambda item: (-SEVERITY_RANK.get(item["severity"], 0), item["file"], item["line"], item["rule"]))
    return merged[:MAX_ITEMS]
