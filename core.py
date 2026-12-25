"""Core helpers for the Day 1 UI (no LLM call yet)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"


def load_env_file() -> None:
    """Load simple KEY=VALUE lines from .env without printing values."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key:
            os.environ.setdefault(key, value.strip().strip('"').strip("'"))


def llm_configured() -> bool:
    load_env_file()
    return bool(os.getenv("LLM_API_KEY", "").strip())


def find_maven() -> str:
    if shutil.which("mvn"):
        return shutil.which("mvn") or ""
    for path in [
        Path(r"D:\Maven\apache-maven-3.9.6-bin\apache-maven-3.9.6\bin\mvn.cmd"),
        Path(r"D:\Maven\apache-maven-3.9.6\bin\mvn.cmd"),
    ]:
        if path.exists():
            return str(path)
    return ""


def run_version(cmd: list[str]) -> str:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        text = (result.stdout or result.stderr or "").strip().splitlines()
        return text[0] if text else "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def environment() -> dict[str, str]:
    load_env_file()
    return {
        "python": "3.13.13",
        "streamlit": "已安装",
        "git": run_version(["git", "--version"]),
        "java": run_version(["java", "-version"]),
        "maven": find_maven() or "NOT FOUND",
        "llm_key": "已配置" if llm_configured() else "未配置（先看静态 diff，Day 5 再接 LLM）",
    }


def load_manifest() -> list[dict]:
    path = FIXTURES / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_patch(fixture_id: str) -> str:
    path = FIXTURES / f"{fixture_id}.patch"
    return path.read_text(encoding="utf-8")


def changed_files(patch: str) -> list[str]:
    return re.findall(r"^diff --git a/(.*?) b/", patch, flags=re.MULTILINE)


HUNK_RE = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: (.*))?$"
)
DIFF_GIT_RE = re.compile(r"^diff --git a/(.*?) b/(.*)$")


def parse_patch(patch: str) -> list[dict]:
    """Parse a unified diff into files -> hunks -> lines with new/old line numbers."""
    files: list[dict] = []
    current: dict | None = None
    hunk: dict | None = None
    old_no = 0
    new_no = 0

    for raw in patch.splitlines():
        line = raw.rstrip("\r")

        m = DIFF_GIT_RE.match(line)
        if m:
            current = {
                "path": m.group(2),
                "old_path": m.group(1),
                "new_path": m.group(2),
                "hunks": [],
                "added": [],
                "removed": [],
            }
            files.append(current)
            hunk = None
            continue

        if current is None:
            continue

        # File headers only occur before the first hunk of a file.
        if hunk is None and (line.startswith("--- ") or line.startswith("+++ ")):
            if line.startswith("+++ ") and line[4:].strip() != "/dev/null":
                current["new_path"] = line[4:].strip()
            continue

        hm = HUNK_RE.match(line)
        if hm:
            old_no = int(hm.group(1))
            new_no = int(hm.group(3))
            hunk = {
                "header": line,
                "old_start": old_no,
                "old_count": int(hm.group(2) or 1),
                "new_start": new_no,
                "new_count": int(hm.group(4) or 1),
                "section": (hm.group(5) or "").strip(),
                "lines": [],
            }
            current["hunks"].append(hunk)
            continue

        if hunk is None:
            continue

        if line.startswith("\\ No newline"):
            continue

        if line.startswith("+"):
            text = line[1:]
            hunk["lines"].append({"kind": "add", "old_line": None, "new_line": new_no, "text": text})
            current["added"].append({"line": new_no, "text": text})
            new_no += 1
        elif line.startswith("-"):
            text = line[1:]
            hunk["lines"].append({"kind": "del", "old_line": old_no, "new_line": None, "text": text})
            current["removed"].append({"line": old_no, "text": text})
            old_no += 1
        elif line.startswith(" "):
            text = line[1:]
            hunk["lines"].append({"kind": "context", "old_line": old_no, "new_line": new_no, "text": text})
            old_no += 1
            new_no += 1

    return files


def patch_summary(files: list[dict]) -> dict:
    return {
        "files": len(files),
        "hunks": sum(len(f["hunks"]) for f in files),
        "added": sum(len(f["added"]) for f in files),
        "removed": sum(len(f["removed"]) for f in files),
    }


def fixture_label(item: dict) -> str:
    kind = "BUG" if item["kind"] == "bug" else "CLEAN"
    return f"[{kind}] {item['id']}：{item['title']}"
