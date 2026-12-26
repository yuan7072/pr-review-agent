"""Day 0 environment check. Does not print secret values."""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core  # noqa: E402


def which(name: str) -> str:
    return shutil.which(name) or ""


def find_maven() -> str:
    if which("mvn"):
        return which("mvn")
    candidates = [
        Path(r"D:\Maven\apache-maven-3.9.6-bin\apache-maven-3.9.6\bin\mvn.cmd"),
        Path(r"D:\Maven\apache-maven-3.9.6\bin\mvn.cmd"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return ""


def find_java(version_hint: str) -> str:
    candidates = {
        "11": [Path(r"D:\Java\JDK\bin\java.exe")],
        "17": [Path(r"D:\Java17\JDK\bin\java.exe")],
    }.get(version_hint, [])
    for path in candidates:
        if path.exists():
            return str(path)
    return ""


def version(cmd: list[str], env: dict | None = None) -> str:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=20, env=env)
        text = (result.stdout or result.stderr or "").strip().splitlines()
        return text[0] if text else "unknown"
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def main() -> None:
    print("== Python ==")
    print(sys.version.split()[0], sys.executable)
    print("streamlit installed:", importlib.util.find_spec("streamlit") is not None)
    print("== Git ==")
    print("git:", which("git") or "NOT FOUND")
    print(version(["git", "--version"]))
    print("== Java ==")
    print("java on PATH:", which("java") or "NOT FOUND")
    print("javac on PATH:", which("javac") or "NOT FOUND")
    print("java -version:", version(["java", "-version"]))
    print("javac -version:", version(["javac", "-version"]))
    java11 = find_java("11")
    java17 = find_java("17")
    print("JDK 11:", java11 or "NOT FOUND")
    print("JDK 17:", java17 or "NOT FOUND")
    print("== Maven ==")
    mvn = find_maven()
    print("mvn:", mvn or "NOT FOUND")
    if mvn:
        env = os.environ.copy()
        if java17:
            env["JAVA_HOME"] = str(Path(java17).parent.parent)
        print("maven version:", version([mvn, "-version"], env=env))
    print("== LLM env (values hidden) ==")
    core.load_env_file()
    key = os.getenv("LLM_API_KEY", "").strip()
    print("LLM_API_KEY:", f"set (len={len(key)})" if key else "not set")
    print("LLM_BASE_URL:", os.getenv("LLM_BASE_URL", "not set"))
    print("LLM_MODEL:", os.getenv("LLM_MODEL", "not set"))
    print("OPENAI_API_KEY:", "set" if os.getenv("OPENAI_API_KEY") else "not set")
    print("== Project ==")
    print("root:", ROOT)
    print("rules:", (ROOT / "rules" / "CODING_RULES.md").exists())
    print("fixtures:", len(list((ROOT / "fixtures").glob("*.patch"))))
    print("sample java files:", len(list((ROOT / "sample_repo" / "src").rglob("*.java"))))


if __name__ == "__main__":
    main()
