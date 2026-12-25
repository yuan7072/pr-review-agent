"""Day 4 deterministic static checks over parsed diffs.

This is the fallback engine until Checkstyle/SpotBugs are wired through Maven.
It only produces rule-based findings; it does not call an LLM.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

SEVERITY = {
    "R01": "high",
    "R02": "high",
    "R03": "high",
    "R04": "high",
    "R05": "high",
    "R06": "high",
    "R07": "medium",
    "R08": "high",
    "R09": "medium",
    "R10": "medium",
}


def _finding(file: dict, line: int, rule: str, message: str, evidence: str) -> dict:
    return {
        "file": file["path"],
        "line": line,
        "rule": rule,
        "severity": SEVERITY.get(rule, "medium"),
        "message": message,
        "evidence": evidence.strip(),
        "source": "static",
    }


def _maven_path() -> str:
    if shutil.which("mvn"):
        return shutil.which("mvn") or ""
    for path in [
        Path(r"D:\Maven\apache-maven-3.9.6-bin\apache-maven-3.9.6\bin\mvn.cmd"),
        Path(r"D:\Maven\apache-maven-3.9.6\bin\mvn.cmd"),
    ]:
        if path.exists():
            return str(path)
    return ""


def tool_status() -> dict:
    return {
        "engine": "Python rule scanner（规则扫描，Day 4 兜底）",
        "maven": _maven_path() or "NOT FOUND",
        "checkstyle": "未安装，未接入",
        "spotbugs": "未安装，未接入",
        "llm_called": False,
    }


def run_static_checks(files: list[dict]) -> list[dict]:
    findings: list[dict] = []

    for file in files:
        for hunk in file["hunks"]:
            lines = hunk["lines"]
            added = [line for line in lines if line["kind"] == "add"]
            removed = [line for line in lines if line["kind"] == "del"]

            for line in added:
                text = line["text"]
                new_line = line["new_line"]

                # R05: hardcoded secret
                if re.search(
                    r'(?i)\b(api[_-]?key|password|secret|token)\b\s*=\s*"[^"]+"',
                    text,
                ) and "System.getenv" not in text:
                    findings.append(_finding(
                        file, new_line, "R05",
                        "疑似硬编码密钥/密码，应从环境变量或密钥管理读取",
                        text,
                    ))

                # R04: SQL string concatenation
                if re.search(r'(?i)"\s*(select|insert|update|delete)\b[^"]*"\s*\+', text) or re.search(
                    r"user_id\s*=\s*'\s*\"\s*\+", text
                ):
                    findings.append(_finding(
                        file, new_line, "R04",
                        "SQL 字符串拼接，疑似 SQL 注入；改用 PreparedStatement 占位符",
                        text,
                    ))

                # R06: PII in logs
                if re.search(r"(System\.out|log\.)", text) and re.search(
                    r"(phone|contactPhone)", text, re.IGNORECASE
                ) and "mask(" not in text:
                    findings.append(_finding(
                        file, new_line, "R06",
                        "日志中可能输出完整手机号/敏感信息，应脱敏",
                        text,
                    ))

                # R02: swallowed exception via added ignore comment
                if "// ignore" in text:
                    findings.append(_finding(
                        file, new_line, "R02",
                        "异常被静默忽略；应记录、抛出或明确降级",
                        text,
                    ))

                # R03: resource leak
                if (
                    ("new BufferedReader(new FileReader" in text or "new FileInputStream" in text)
                    and "try (" not in text
                ):
                    findings.append(_finding(
                        file, new_line, "R03",
                        "资源未用 try-with-resources 关闭，可能泄漏",
                        text,
                    ))

                # R10: unsafe status comparison order
                if re.search(r"\w+\.getStatus\(\)\.equals\(", text):
                    findings.append(_finding(
                        file, new_line, "R10",
                        "可能为 null 的对象调用 equals；常量应放在前面",
                        text,
                    ))

                # R09: shared SimpleDateFormat
                if "SimpleDateFormat" in text:
                    findings.append(_finding(
                        file, new_line, "R09",
                        "SimpleDateFormat 非线程安全，不应作为共享静态格式器",
                        text,
                    ))

                # R08: amount boundary
                if re.search(r'compareTo\(new BigDecimal\("100"\)\)\s*>\s*0', text):
                    findings.append(_finding(
                        file, new_line, "R08",
                        "金额边界使用 >，等于 100 时可能漏掉优惠；确认 >= 与 > 的业务语义",
                        text,
                    ))

            # R07: N+1: added findById inside a hunk that has a loop
            added_text = "\n".join(line["text"] for line in added)
            all_text = "\n".join(line["text"] for line in lines)
            if "repository.findById(" in added_text and re.search(r"\bfor\s*\(", all_text):
                for line in added:
                    if "repository.findById(" in line["text"]:
                        findings.append(_finding(
                            file, line["new_line"], "R07",
                            "循环内逐条 findById，形成 N+1 查询；考虑批量查询",
                            line["text"],
                        ))

            # R01: a null check was removed and not replaced
            if any("== null" in line["text"] for line in removed) and not any(
                ("== null" in line["text"] or "requireNonNull" in line["text"])
                for line in added
            ):
                target_line = None
                saw_removed = False
                for line in lines:
                    if line["kind"] == "del" and "== null" in line["text"]:
                        saw_removed = True
                    elif saw_removed and line["kind"] == "context" and line["new_line"]:
                        target_line = line["new_line"]
                        break
                findings.append(_finding(
                    file,
                    target_line or hunk["new_start"],
                    "R01",
                    "原有 null 检查被删除，后续访问可能空指针",
                    "\n".join(line["text"] for line in removed),
                ))

    # de-duplicate by file/line/rule/message
    seen = set()
    unique = []
    for item in findings:
        key = (item["file"], item["line"], item["rule"], item["message"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    unique.sort(key=lambda x: (x["file"], x["line"], x["rule"]))
    return unique
