#!/usr/bin/env python3
"""Generate an on-demand reading map (docs/code-map.md) for large live source files.

Stdlib-only and Python 3.9+ compatible so it works with both system python3 and project venvs.
Preserves hand-maintained sections outside the CODE-MAP:AUTO markers.
"""

from __future__ import annotations

import argparse
import ast
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

AUTO_START = "<!-- CODE-MAP:AUTO:START -->"
AUTO_END = "<!-- CODE-MAP:AUTO:END -->"
DEFAULT_THRESHOLD = 1000
DEFAULT_MAX_SYMBOLS = 40

SKIP_DIRS: Set[str] = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "build",
    "dist",
    "out",
    "target",
    "coverage",
    "htmlcov",
    "__pycache__",
    ".next",
    ".nuxt",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "vendor",
    "third_party",
    "logs",
    "tmp",
}

SOURCE_EXTS: Set[str] = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".swift",
    ".c",
    ".cc",
    ".cpp",
    ".h",
    ".hpp",
    ".sh",
    ".bash",
    ".zsh",
    ".css",
    ".scss",
    ".sql",
    ".rb",
}

SKIP_SUFFIXES: Tuple[str, ...] = (
    ".min.js",
    ".min.css",
    ".d.ts",
    ".map",
    ".pb.go",
    "_pb2.py",
)

BANNER_RE = re.compile(
    r"^\s*(?:#|//|/\*|--)\s*(?:[-=]{3,}\s*(.+?)\s*[-=]{3,}|SECTION:\s*(.+?))\s*(?:\*/)?\s*$"
)
JS_SYMBOL_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
    r"(?:(class)\s+([A-Za-z_]\w*)|"
    r"(function)\s+([A-Za-z_]\w*)\s*\(|"
    r"(?:const|let|var)\s+([A-Za-z_]\w*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_]\w*)\s*=>)"
)
GO_SYMBOL_RE = re.compile(
    r"^\s*(?:(func)\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\(|(type)\s+([A-Za-z_]\w*)\s+(?:struct|interface)\b)"
)
RS_SYMBOL_RE = re.compile(
    r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?"
    r"(fn|struct|enum|trait|impl|mod)\s+([A-Za-z_][\w:<>]*)"
)
SH_FUNC_RE = re.compile(
    r"^\s*(?:function\s+)?([A-Za-z_][A-Za-z0-9_-]*)\s*\(\)\s*\{"
)
JAVA_CS_SYMBOL_RE = re.compile(
    r"^\s*(?:(?:public|private|protected|internal|static|final|abstract|override)\s+)*"
    r"(class|interface|enum|record|struct)\s+([A-Za-z_]\w*)"
)


def load_rgignore_dirs(root: Path) -> Set[str]:
    """Read simple directory entries (e.g., `build/`) from .rgignore."""
    rgignore = root / ".rgignore"
    ignored: Set[str] = set()
    if not rgignore.is_file():
        return ignored
    for raw in rgignore.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        if line.endswith("/") and "*" not in line and "/" not in line[:-1]:
            ignored.add(line[:-1])
    return ignored


def is_skipped_file(path: Path) -> bool:
    name = path.name
    if any(name.endswith(sfx) for sfx in SKIP_SUFFIXES):
        return True
    if ".generated." in name or name.startswith("generated_"):
        return True
    return path.suffix.lower() not in SOURCE_EXTS


def iter_live_source_files(root: Path) -> List[Path]:
    skip_dirs = SKIP_DIRS | load_rgignore_dirs(root)
    files: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in skip_dirs and not d.startswith(".git")
        )
        base = Path(dirpath)
        for fname in sorted(filenames):
            fpath = base / fname
            if is_skipped_file(fpath):
                continue
            files.append(fpath)
    return files


def extract_banners(lines: Sequence[str]) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    for idx, line in enumerate(lines, start=1):
        match = BANNER_RE.match(line)
        if match:
            label = (match.group(1) or match.group(2) or "").strip()
            if label and len(label) <= 64:
                out.append((idx, label))
    return out


def extract_python_symbols(text: str, lines: Sequence[str], max_symbols: int) -> List[Tuple[int, int, str]]:
    entries: List[Tuple[int, int, str]] = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return [(ln, ln, f"section: {lbl}") for ln, lbl in extract_banners(lines)[:max_symbols]]

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            end = getattr(node, "end_lineno", node.lineno) or node.lineno
            entries.append((node.lineno, end, f"class `{node.name}`"))
            methods = [
                n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            for method in methods[:12]:
                mend = getattr(method, "end_lineno", method.lineno) or method.lineno
                prefix = "async " if isinstance(method, ast.AsyncFunctionDef) else ""
                entries.append((method.lineno, mend, f"  {prefix}`{node.name}.{method.name}()`"))
            if len(methods) > 12:
                entries.append((end, end, f"  _(+{len(methods) - 12} more methods)_"))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", node.lineno) or node.lineno
            prefix = "async def " if isinstance(node, ast.AsyncFunctionDef) else "def "
            entries.append((node.lineno, end, f"{prefix}`{node.name}()`"))

    for ln, lbl in extract_banners(lines):
        entries.append((ln, ln, f"section: {lbl}"))

    entries.sort(key=lambda item: item[0])
    if len(entries) > max_symbols:
        omitted = len(entries) - max_symbols
        entries = entries[:max_symbols] + [(len(lines), len(lines), f"_(+{omitted} more symbols)_")]
    return entries


def extract_regex_symbols(
    ext: str, lines: Sequence[str], max_symbols: int
) -> List[Tuple[int, int, str]]:
    entries: List[Tuple[int, int, str]] = []
    for idx, line in enumerate(lines, start=1):
        bmatch = BANNER_RE.match(line)
        if bmatch:
            label = (bmatch.group(1) or bmatch.group(2) or "").strip()
            if label and len(label) <= 64:
                entries.append((idx, idx, f"section: {label}"))
                continue

        if ext in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
            m = JS_SYMBOL_RE.match(line)
            if m:
                kind = m.group(1) or m.group(3) or "arrow"
                name = m.group(2) or m.group(4) or m.group(5)
                entries.append((idx, idx, f"{kind} `{name}`"))
        elif ext == ".go":
            m = GO_SYMBOL_RE.match(line)
            if m:
                kind = m.group(1) or m.group(3)
                name = m.group(2) or m.group(4)
                entries.append((idx, idx, f"{kind} `{name}`"))
        elif ext == ".rs":
            m = RS_SYMBOL_RE.match(line)
            if m:
                entries.append((idx, idx, f"{m.group(1)} `{m.group(2)}`"))
        elif ext in {".sh", ".bash", ".zsh"}:
            m = SH_FUNC_RE.match(line)
            if m:
                entries.append((idx, idx, f"fn `{m.group(1)}()`"))
        elif ext in {".java", ".kt", ".swift"}:
            m = JAVA_CS_SYMBOL_RE.match(line)
            if m:
                entries.append((idx, idx, f"{m.group(1)} `{m.group(2)}`"))

    if len(entries) > max_symbols:
        omitted = len(entries) - max_symbols
        entries = entries[:max_symbols] + [(len(lines), len(lines), f"_(+{omitted} more symbols)_")]
    return entries


def rel_link(output_dir: Path, target: Path) -> str:
    return Path(os.path.relpath(target, output_dir)).as_posix()


def build_auto_section(
    root: Path, output_path: Path, threshold: int, max_symbols: int
) -> str:
    files = iter_live_source_files(root)
    large: List[Tuple[int, Path, str, List[str]]] = []

    for fpath in files:
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()
        if len(lines) < threshold:
            continue
        large.append((len(lines), fpath, text, lines))

    large.sort(key=lambda item: (-item[0], item[1].as_posix()))

    out: List[str] = [
        f"_Threshold: `>={threshold}` lines | Live source files scanned: `{len(files)}` | Large files indexed: `{len(large)}`._",
        "",
    ]

    if not large:
        out.append(
            f"_No live source files currently meet the `>={threshold}`-line threshold. "
            "Run `python3 scripts/generate_code_map.py` again once large modules appear._"
        )
        return "\n".join(out)

    out_dir = output_path.parent
    summary_by_dir: Dict[str, int] = {}
    for line_count, fpath, _text, _lines in large:
        rel = fpath.relative_to(root).as_posix()
        top = rel.split("/", 1)[0] if "/" in rel else "."
        summary_by_dir[top] = summary_by_dir.get(top, 0) + 1

    dir_summary = ", ".join(f"`{k}`: {v}" for k, v in sorted(summary_by_dir.items()))
    out.append(f"By top-level directory: {dir_summary}")
    out.append("")

    for line_count, fpath, text, lines in large:
        rel = fpath.relative_to(root).as_posix()
        href = rel_link(out_dir, fpath)
        out.append(f"### [{rel}]({href}) ({line_count} lines)")
        if fpath.suffix.lower() == ".py":
            syms = extract_python_symbols(text, lines, max_symbols)
        else:
            syms = extract_regex_symbols(fpath.suffix.lower(), lines, max_symbols)

        if not syms:
            out.append("- _(No named symbols or section banners detected — inspect line ranges directly.)_")
        else:
            for start, end, label in syms:
                span = f"L{start}-L{end}" if end > start else f"L{start}"
                out.append(f"- `{span}` — {label}")
        out.append("")

    return "\n".join(out).rstrip()


def splice_auto_section(existing: str, generated_body: str) -> str:
    if AUTO_START not in existing or AUTO_END not in existing:
        raise ValueError(
            f"Target file must contain both {AUTO_START!r} and {AUTO_END!r} markers."
        )
    before, rest = existing.split(AUTO_START, 1)
    _old, after = rest.split(AUTO_END, 1)
    return f"{before}{AUTO_START}\n{generated_body}\n{AUTO_END}{after}"


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate or check docs/code-map.md.")
    parser.add_argument("--root", type=Path, default=default_root, help="Repository root.")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output markdown path (default: <root>/docs/code-map.md).",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=DEFAULT_THRESHOLD,
        help=f"Minimum line count for indexing (default: {DEFAULT_THRESHOLD}).",
    )
    parser.add_argument(
        "--max-symbols",
        type=int,
        default=DEFAULT_MAX_SYMBOLS,
        help=f"Max symbols listed per large file (default: {DEFAULT_MAX_SYMBOLS}).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the existing map is up to date without modifying it.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    output_path = (args.output or (root / "docs" / "code-map.md")).resolve()

    if not output_path.is_file():
        print(f"ERROR: {output_path} does not exist (expected marker template).", file=sys.stderr)
        return 1

    existing = output_path.read_text(encoding="utf-8")
    body = build_auto_section(root, output_path, args.threshold, args.max_symbols)
    try:
        updated = splice_auto_section(existing, body)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.check:
        if updated != existing:
            rel = output_path.relative_to(root).as_posix() if output_path.is_relative_to(root) else str(output_path)
            print(
                f"ERROR: {rel} is stale. Run: python3 scripts/generate_code_map.py",
                file=sys.stderr,
            )
            return 1
        print("OK: code map is up to date.")
        return 0

    if updated != existing:
        output_path.write_text(updated, encoding="utf-8")
        print(f"UPDATED: {output_path}")
    else:
        print(f"OK: {output_path} already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
