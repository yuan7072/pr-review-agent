"""Day 0 environment check. Does not print secret values."""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def which(name: str) -> str:
    return shutil.which(name) or "NOT FOUND"


def version(cmd: list[str]) -> str:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        text = (result.stdout or result.stderr or "").strip().splitlines()
        return text[0] if text else "unknown"
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def main() -> None:
    print("== Python ==")
    print(sys.version.split()[0], sys.executable)
    print("streamlit installed:", importlib.util.find_spec("streamlit") is not None)
    print("== Tools ==")
    for name in ["git", "java", "javac", "mvn", "checkstyle", "spotbugs"]:
        print(f"{name}: {which(name)}")
    print("git:", version(["git", "--version"]))
    print("javac:", version(["javac", "-version"]))
    print("== LLM env (bool only) ==")
    for name in ["LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "OPENAI_API_KEY"]:
        print(f"{name}: {'set' if os.getenv(name) else 'not set'}")
    print("== Project ==")
    print("root:", ROOT)
    print("rules:", (ROOT / "rules" / "CODING_RULES.md").exists())
    print("fixtures:", len(list((ROOT / "fixtures").glob("*.patch"))))
    print("sample java files:", len(list((ROOT / "sample_repo" / "src").rglob("*.java"))))


if __name__ == "__main__":
    main()
