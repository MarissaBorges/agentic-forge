#!/usr/bin/env python3
"""Deterministic repository map (files, symbols, keywords) stored in SQLite.

Zero LLM cost: Python uses ``ast``; JS/TS/JSX/TSX and CSS use light regex.
Incremental: only files whose (size, mtime_ns) changed are re-parsed.
"""
from __future__ import annotations

import ast
import os
import re
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from typing import Any

from sm_core import SkillPaths

SKIP_DIRS = {
    ".git", ".session-manager", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".next", ".idea", ".vscode", "target", "coverage", ".pytest_cache",
}
JS_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
CSS_EXT = {".css", ".scss", ".less"}
TEXT_EXT = JS_EXT | CSS_EXT | {".py", ".html", ".vue", ".svelte"}
MAX_KEYWORDS = 40
MAX_SCAN_LINES = 400

_JS_DECL = [
    (re.compile(r"^\s*export\s+default\s+(?:async\s+)?function\s+(\w+)"), "function"),
    (re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s*\*?\s*(\w+)"), "function"),
    (re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(\w+)"), "class"),
    (re.compile(r"^\s*(?:export\s+)?interface\s+(\w+)"), "interface"),
    (re.compile(r"^\s*(?:export\s+)?type\s+(\w+)\s*(?:<[^>]*>)?\s*="), "type"),
    (re.compile(r"^\s*(?:export\s+)?enum\s+(\w+)"), "enum"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*(?::[^=]+)?=>"), "function"),
    (re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:React\.)?(?:memo|forwardRef|styled)\b"), "component"),
    (re.compile(r"^\s*export\s+(?:const|let|var)\s+(\w+)\b"), "const"),
]
_JS_IMPORT = re.compile(r"""(?:import\s+(?:[^'"]*?\sfrom\s+)?|require\()\s*['"]([^'"]+)['"]""")
_JS_NAMES = re.compile(r"import\s+(?:(\w+)\s*,?\s*)?(?:\{([^}]*)\})?\s*from")
_JS_NOTABLE = re.compile(
    r"\b(use[A-Z]\w*|requestAnimationFrame|IntersectionObserver|ResizeObserver|"
    r"MutationObserver|localStorage|sessionStorage|fetch|WebSocket|Worker|canvas|"
    r"addEventListener|setInterval|setTimeout)\b"
)
_ROUTE = re.compile(r"""\b(?:app|router)\.(get|post|put|delete|patch)\(\s*['"]([^'"]+)['"]""")
_CSS_CLASS = re.compile(r"\.([A-Za-z_][\w-]*)")
_CSS_PROP = re.compile(
    r"\b(backdrop-filter|filter|animation|transition|transform|will-change|"
    r"grid-template|display\s*:\s*grid|display\s*:\s*flex|position\s*:\s*(?:fixed|sticky)|"
    r"@keyframes|@media|@container)\b"
)


def _js_end(lines: list[str], start: int) -> int:
    """Approximate block end (1-based) by brace/paren balance."""
    depth = 0
    seen = False
    limit = min(len(lines), start - 1 + MAX_SCAN_LINES)
    for i in range(start - 1, limit):
        line = re.sub(r"(['\"`])(?:\\.|(?!\1).)*\1", "", lines[i])
        line = re.sub(r"//.*", "", line)
        for ch in line:
            if ch in "({[":
                depth += 1
                seen = True
            elif ch in ")}]":
                depth -= 1
        if seen and depth <= 0:
            return i + 1
        if not seen and line.rstrip().endswith(";"):
            return i + 1
    return start


def _parse_python(text: str) -> tuple[list[tuple[str, str, int, int]], set[str]]:
    symbols: list[tuple[str, str, int, int]] = []
    keywords: set[str] = set()
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return symbols, keywords
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            keywords.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            keywords.add(node.module.split(".")[0])
    for node in tree.body:
        end = getattr(node, "end_lineno", node.lineno) or node.lineno
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append((node.name, "function", node.lineno, end))
        elif isinstance(node, ast.ClassDef):
            symbols.append((node.name, "class", node.lineno, end))
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append(
                        (f"{node.name}.{sub.name}", "method", sub.lineno, sub.end_lineno or sub.lineno)
                    )
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id.isupper():
                    symbols.append((tgt.id, "const", node.lineno, end))
    return symbols, keywords


def _parse_js(text: str) -> tuple[list[tuple[str, str, int, int]], set[str]]:
    lines = text.splitlines()
    symbols: list[tuple[str, str, int, int]] = []
    keywords: set[str] = set()
    seen_names: set[str] = set()
    for idx, line in enumerate(lines, start=1):
        if line.startswith((" ", "\t")) and not line.lstrip().startswith("export"):
            continue  # only top-level declarations
        for rx, kind in _JS_DECL:
            m = rx.match(line)
            if m:
                name = m.group(1)
                if name in seen_names:
                    break
                seen_names.add(name)
                if kind == "function" and name[:1].isupper():
                    kind = "component"
                elif kind == "function" and name.startswith("use") and name[3:4].isupper():
                    kind = "hook"
                symbols.append((name, kind, idx, _js_end(lines, idx)))
                break
        rm = _ROUTE.search(line)
        if rm:
            symbols.append((f"{rm.group(1).upper()} {rm.group(2)}", "route", idx, idx))
    for m in _JS_IMPORT.finditer(text):
        src = m.group(1)
        keywords.add(src if not src.startswith(".") else Path(src).name)
    for m in _JS_NAMES.finditer(text):
        if m.group(1):
            keywords.add(m.group(1))
        if m.group(2):
            keywords.update(n.strip().split(" as ")[0] for n in m.group(2).split(",") if n.strip())
    keywords.update(_JS_NOTABLE.findall(text))
    return symbols, keywords


def _parse_css(text: str) -> tuple[list[tuple[str, str, int, int]], set[str]]:
    symbols: list[tuple[str, str, int, int]] = []
    keywords: set[str] = set(re.sub(r"\s+", " ", p) for p in _CSS_PROP.findall(text))
    lines = text.splitlines()
    seen: set[str] = set()
    for idx, line in enumerate(lines, start=1):
        if "{" in line and not line.startswith((" ", "\t")):
            for cls in _CSS_CLASS.findall(line.split("{")[0]):
                if cls not in seen:
                    seen.add(cls)
                    symbols.append((f".{cls}", "css-class", idx, _js_end(lines, idx)))
    return symbols, keywords


def parse_file(rel: str, text: str) -> tuple[list[tuple[str, str, int, int]], set[str]]:
    ext = Path(rel).suffix.lower()
    if ext == ".py":
        return _parse_python(text)
    if ext in JS_EXT:
        return _parse_js(text)
    if ext in CSS_EXT:
        return _parse_css(text)
    return [], set()


def _list_files(root: Path, extra_exclude: set[str]) -> list[str]:
    out: list[str] = []
    try:
        res = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
            capture_output=True, text=True, timeout=20, check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            out = [p for p in res.stdout.splitlines() if p]
    except (OSError, subprocess.SubprocessError):
        out = []
    if not out:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                out.append(os.path.relpath(os.path.join(dirpath, fn), root).replace("\\", "/"))
    result = []
    for p in out:
        parts = set(p.split("/"))
        if parts & SKIP_DIRS or parts & extra_exclude:
            continue
        if Path(p).suffix.lower() in TEXT_EXT:
            result.append(p)
    return sorted(set(result))


def refresh_repomap(paths: SkillPaths, full: bool = False) -> dict[str, int]:
    """Incrementally update files/symbols/keywords tables. Returns counters."""
    from sm_db import ensure_schema

    ensure_schema(paths.database_file)
    cfg = paths.config
    max_bytes = int(cfg.get("repomap_max_file_kb", 512)) * 1024
    extra = set(cfg.get("repomap_exclude", []) or [])
    found = _list_files(paths.root, extra)
    stats = {"scanned": len(found), "updated": 0, "removed": 0, "symbols": 0}
    with closing(sqlite3.connect(paths.database_file)) as conn, conn:
        known = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT path, size, mtime_ns FROM files")}
        for gone in set(known) - set(found):
            for tbl in ("symbols", "keywords", "files"):
                conn.execute(f"DELETE FROM {tbl} WHERE path = ?", (gone,))
            stats["removed"] += 1
        for rel in found:
            fp = paths.root / rel
            try:
                st = fp.stat()
            except OSError:
                continue
            if st.st_size > max_bytes:
                continue
            if not full and known.get(rel) == (st.st_size, st.st_mtime_ns):
                continue
            try:
                text = fp.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            symbols, keywords = parse_file(rel, text)
            for tbl in ("symbols", "keywords", "files"):
                conn.execute(f"DELETE FROM {tbl} WHERE path = ?", (rel,))
            conn.execute(
                "INSERT INTO files (path, lang, line_count, size, mtime_ns) VALUES (?, ?, ?, ?, ?)",
                (rel, Path(rel).suffix.lower().lstrip("."), len(text.splitlines()), st.st_size, st.st_mtime_ns),
            )
            conn.executemany(
                "INSERT INTO symbols (path, name, kind, start_line, end_line) VALUES (?, ?, ?, ?, ?)",
                [(rel, n, k, s, e) for n, k, s, e in symbols],
            )
            conn.executemany(
                "INSERT OR IGNORE INTO keywords (path, keyword) VALUES (?, ?)",
                [(rel, kw) for kw in sorted(keywords)[:MAX_KEYWORDS]],
            )
            stats["updated"] += 1
            stats["symbols"] += len(symbols)
    return stats


def query_repomap(db_path: Path, text: str, limit: int = 15) -> list[dict[str, Any]]:
    """Return compact hits: symbol ranges first, then keyword/path matches."""
    from sm_db import ensure_schema

    if not db_path.exists():
        return []
    ensure_schema(db_path)
    like = f"%{text}%"
    rows: list[dict[str, Any]] = []
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        for r in conn.execute(
            "SELECT path, name, kind, start_line, end_line FROM symbols "
            "WHERE name LIKE ? ORDER BY length(name), path LIMIT ?",
            (like, limit),
        ):
            rows.append({"path": r["path"], "start": r["start_line"], "end": r["end_line"],
                         "name": r["name"], "kind": r["kind"]})
        if len(rows) < limit:
            seen = {r["path"] for r in rows}
            for r in conn.execute(
                "SELECT f.path, f.line_count, "
                "(SELECT group_concat(keyword, ',') FROM keywords k WHERE k.path = f.path AND k.keyword LIKE ?) AS kws "
                "FROM files f WHERE f.path LIKE ? OR EXISTS "
                "(SELECT 1 FROM keywords k WHERE k.path = f.path AND k.keyword LIKE ?) "
                "ORDER BY f.path LIMIT ?",
                (like, like, like, limit),
            ):
                if r["path"] in seen or len(rows) >= limit:
                    continue
                rows.append({"path": r["path"], "start": 1, "end": r["line_count"],
                             "name": r["kws"] or "", "kind": "file"})
    return rows
