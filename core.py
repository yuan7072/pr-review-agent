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
REPO_ROOT = ROOT / "sample_repo"
JAVA_ROOT = REPO_ROOT / "src" / "main" / "java"
RULES_PATH = ROOT / "rules" / "CODING_RULES.md"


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


# ---------------------------------------------------------------------------
# BM25 rule retrieval (stdlib only)
# ---------------------------------------------------------------------------
def tokenize(text: str) -> list[str]:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"[_\-]", " ", text).lower()
    words = re.findall(r"[a-z0-9]+", text)
    cjk = re.findall(r"[\u4e00-\u9fff]", text)
    bigrams = [cjk[i] + cjk[i + 1] for i in range(len(cjk) - 1)]
    return words + cjk + bigrams


class BM25:
    def __init__(self, docs: list[dict], k1: float = 1.5, b: float = 0.75):
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.tokens = [tokenize(d["content"]) for d in docs]
        self.avgdl = sum(len(t) for t in self.tokens) / max(1, len(self.tokens))
        self.df: dict[str, int] = {}
        for toks in self.tokens:
            for term in set(toks):
                self.df[term] = self.df.get(term, 0) + 1
        self.n = len(docs)

    def _idf(self, term: str) -> float:
        freq = self.df.get(term, 0)
        return 0.0 if freq == 0 else (self.n - freq + 0.5) / (freq + 0.5) + 1.0

    def search(self, query: str, k: int = 3) -> list[tuple[float, dict]]:
        q = tokenize(query)
        scored: list[tuple[float, dict]] = []
        for doc, toks in zip(self.docs, self.tokens):
            tf: dict[str, int] = {}
            for term in toks:
                tf[term] = tf.get(term, 0) + 1
            dl = len(toks)
            score = 0.0
            for term in q:
                if term not in tf:
                    continue
                denom = tf[term] + self.k1 * (1 - self.b + self.b * dl / max(1, self.avgdl))
                score += self._idf(term) * tf[term] * (self.k1 + 1) / max(1e-9, denom)
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:k]


def load_rules() -> list[dict]:
    text = RULES_PATH.read_text(encoding="utf-8")
    blocks = re.split(r"(?m)^## ", text)[1:]
    docs: list[dict] = []
    for block in blocks:
        first, _, body = block.partition("\n")
        first = first.strip()
        m = re.match(r"(R\d+)\s+(.*)", first)
        rule_id = m.group(1) if m else first[:4]
        title = first
        docs.append({"id": rule_id, "title": title, "content": block.strip()})
    return docs


def retrieve_rules(query: str, k: int = 3) -> list[dict]:
    docs = load_rules()
    bm25 = BM25(docs)
    hits = []
    for score, doc in bm25.search(query, k=k):
        hits.append({**doc, "score": round(score, 3)})
    return hits


def build_query(item: dict, files: list[dict]) -> str:
    parts = [item["title"]]
    for file in files:
        parts.append(file["path"])
        parts.extend(row["text"] for row in file["added"])
        parts.extend(row["text"] for row in file["removed"])
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Context reading
# ---------------------------------------------------------------------------
def read_context(file_path: str, patch: str, limit: int = 3) -> dict:
    current_file = REPO_ROOT / file_path
    current_content = current_file.read_text(encoding="utf-8")
    current_stem = Path(file_path).stem

    # Capitals in the current file, intersected with classes that exist in sample_repo.
    repo_files = sorted(JAVA_ROOT.rglob("*.java"))
    stems = {p.stem: p for p in repo_files}
    referenced = set(re.findall(r"\b[A-Z][A-Za-z0-9_]{2,}\b", current_content)) - {current_stem}
    related_stems = [stem for stem in sorted(referenced) if stem in stems and stem != current_stem]

    related = []
    for stem in related_stems[:limit]:
        path = stems[stem]
        related.append({
            "path": str(path.relative_to(REPO_ROOT)).replace("\\", "/"),
            "reason": f"当前文件引用了 {stem}",
            "content": path.read_text(encoding="utf-8"),
        })

    return {
        "current": {
            "path": file_path,
            "content": current_content,
        },
        "related": related,
    }


def fixture_label(item: dict) -> str:
    kind = "BUG" if item["kind"] == "bug" else "CLEAN"
    return f"[{kind}] {item['id']}：{item['title']}"
