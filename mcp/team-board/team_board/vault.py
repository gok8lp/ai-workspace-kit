"""Read-only access to the brain vault for the team board (stdlib only).

- read_note(vault, path): a vault-relative Markdown note. Paths that leave the vault, hidden or
  closed folders (.claude, .git, _archive, _arsiv, receipts) and notes marked
  `remote_allowed: false` or `visibility: private` are refused.
- search(vault, query): tries `beyin.py context` in the vault, falls back to a plain text search.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

CLOSED_PARTS = {".claude", ".git", "_archive", "_arsiv", "receipts", "claude-memory"}
MAX_NOTE = 60000
PRIVATE_MARKERS = ("remote_allowed: false", "visibility: private")
CONFIG = Path.home() / ".config/ai-workspace-kit/config.env"


def find_vault(explicit=None):
    """--vault, then $AI_KIT_VAULT, then AI_KIT_VAULT in ~/.config/ai-workspace-kit/config.env."""
    if explicit:
        return Path(explicit).expanduser()
    if os.environ.get("AI_KIT_VAULT"):
        return Path(os.environ["AI_KIT_VAULT"]).expanduser()
    try:
        for line in CONFIG.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "AI_KIT_VAULT":
                return Path(value.strip().strip('"')).expanduser()
    except OSError:
        pass
    return None


def front_matter(text):
    if not text.startswith("---"):
        return ""
    parts = text.split("---", 2)
    return parts[1] if len(parts) > 2 else ""


def is_private(text):
    head = front_matter(text).lower()
    return any(marker in head for marker in PRIVATE_MARKERS)


def safe_path(vault, relative):
    """Resolve a vault-relative path; raise ValueError when it is not allowed."""
    if not relative or os.path.isabs(relative):
        raise ValueError("give a path relative to the vault, e.g. knowledge/decisions.md")
    root = Path(vault).resolve()
    target = (root / relative).resolve()
    if root not in target.parents:
        raise ValueError("path leaves the vault")
    parts = target.relative_to(root).parts
    if any(p in CLOSED_PARTS for p in parts):
        raise ValueError("this folder is closed to the team board")
    if target.suffix.lower() not in (".md", ".txt"):
        raise ValueError("only .md and .txt notes can be read")
    return target


def read_note(vault, relative):
    target = safe_path(vault, relative)
    if not target.is_file():
        raise ValueError("note not found")
    text = target.read_text(encoding="utf-8", errors="replace")
    if is_private(text):
        raise ValueError("note is marked private")
    if len(text) > MAX_NOTE:
        text = text[:MAX_NOTE] + "\n\n[cut: note is longer]"
    return text


def brain_context(vault, query, limit):
    script = Path(vault) / "beyin.py"
    if not script.is_file():
        return None
    command = [sys.executable, str(script), "--vault", str(vault), "--json",
               "context", "--no-sync", "--limit", str(limit), "--", query]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        records = json.loads(result.stdout)["records"]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return None
    results = []
    for record in records:
        source = str(record.get("source", "?"))
        if any(part in CLOSED_PARTS for part in Path(source).parts):
            continue
        results.append({"source": source, "text": " ".join((record.get("text") or "").split())[:600]})
    return results


def plain_search(vault, query, limit):
    """Case-insensitive search for the longest word of the query in open Markdown notes."""
    word = max(query.split(), key=len).lower()
    root = Path(vault).resolve()
    hits = []
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if any(p in CLOSED_PARTS or p.startswith(".") for p in relative.parts[:-1]):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if word not in text.lower() or is_private(text):
            continue
        lines = [line.strip()[:200] for line in text.splitlines() if word in line.lower()][:2]
        hits.append({"source": str(relative), "text": " / ".join(lines)})
        if len(hits) >= limit:
            break
    return hits


def search(vault, query, limit=5):
    if not query or not query.strip():
        raise ValueError("query is empty")
    records = brain_context(vault, query, limit)
    if records:
        return {"method": "beyin.py context", "results": records}
    return {"method": "plain text search", "results": plain_search(vault, query, limit)}
