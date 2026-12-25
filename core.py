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


def fixture_label(item: dict) -> str:
    kind = "BUG" if item["kind"] == "bug" else "CLEAN"
    return f"[{kind}] {item['id']}：{item['title']}"
