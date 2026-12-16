#!/usr/bin/env python3
"""Automated documentation, contract, hook, and CI parity checker.

Stdlib-only and Python 3.9+ compatible. Designed to fail loudly under --strict
rather than silently skipping missing interpreters, files, or contract checks.

Customize the `# === PROJECT CONFIG ===` section when adopting this starter in a real repo.
"""

from __future__ import annotations

import argparse
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

# === PROJECT CONFIG ===
# Add your project's source directories here (e.g., "src/", "backend/", "frontend/")
# so concrete backticked repo paths in live docs are verified against disk.
DOC_PATH_PREFIXES: Tuple[str, ...] = (
    "scripts/",
    "docs/",
    ".agents/",
    ".githooks/",
    ".github/",
    "templates/",
)

ROOT_FILES_TO_CHECK: Set[str] = {
    "AGENTS.md",
    "README.md",
    "STARTER_GUIDE.md",
    "setup.sh",
    ".env.example",
    ".rgignore",
    ".gitignore",
}

# Add runtime-generated paths mentioned in prose (e.g., "logs/app.log", ".env") if needed.
IGNORED_BACKTICK_PATHS: Set[str] = set()

# Auto-loaded AGENTS.md line-count budgets (prevents context bloat over time).
ROOT_AGENTS_MAX_LINES = 65
SCOPED_AGENTS_MAX_LINES = 25

# Required command tokens mirrored across hooks, local runner, and CI.
PARITY_TARGETS: Dict[str, Tuple[str, ...]] = {
    ".githooks/pre-commit": (
        "generate_code_map.py --check",
        "check_doc_parity.py --strict",
        "bash -n",
    ),
    ".githooks/pre-push": (
        "scripts/run_checks.sh",
    ),
    "scripts/run_checks.sh": (
        "generate_code_map.py --check",
        "check_doc_parity.py --strict",
        "bash -n",
    ),
    ".github/workflows/ci.yml": (
        "generate_code_map.py --check",
        "check_doc_parity.py --strict",
        "bash -n",
    ),
}

# Optional: map an env template to a single canonical doc table that repeats defaults.
# Example: ENV_OWNER_DOC = (".env.example", "docs/config.md")
ENV_OWNER_DOC: Optional[Tuple[str, str]] = None

# Optional: register contract/type checks when you add an API schema (OpenAPI, GraphQL, etc.).
# Each entry is (label, command_list). Under --strict, missing binaries or diffs exit 1.
# Example:
#   CONTRACT_CHECKS = [
#       ("openapi-types", ["npx", "openapi-typescript", "openapi.json", "-o", "/tmp/api.d.ts"]),
#   ]
CONTRACT_CHECKS: List[Tuple[str, List[str]]] = []

# Optional: shell scripts/hooks that must remain executable (+x).
EXECUTABLE_FILES: Tuple[str, ...] = (
    "setup.sh",
    ".githooks/pre-commit",
    ".githooks/pre-push",
    "scripts/run_checks.sh",
)
# === END PROJECT CONFIG ===

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
ENV_LINE_RE = re.compile(r"^([A-Z_][A-Z0-9_]*)=(.*)$")
SKIP_WALK_DIRS: Set[str] = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "build",
    "dist",
    "out",
    "target",
    "__pycache__",
}
PLACEHOLDER_CHARS = ("<", ">", "*", "?", "{", "}", "$")


def strip_fenced_blocks(text: str) -> List[Tuple[int, str]]:
    """Return (1-based line_no, line_text) outside fenced code blocks."""
    out: List[Tuple[int, str]] = []
    fence_char: Optional[str] = None
    fence_len = 0
    for idx, line in enumerate(text.splitlines(), start=1):
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence_char is None:
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                fence_char = None
                fence_len = 0
            continue
        if fence_char is None:
            out.append((idx, line))
    return out


def slugify_heading(raw: str) -> str:
    """Approximate GitHub markdown anchor slugification."""
    # Strip inline markdown links and backticks before slugging.
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw)
    cleaned = cleaned.replace("`", "").strip().lower()
    cleaned = re.sub(r"[^\w\s-]", "", cleaned, flags=re.UNICODE)
    cleaned = re.sub(r"\s+", "-", cleaned)
    cleaned = re.sub(r"-+", "-", cleaned).strip("-")
    return cleaned


def collect_anchors(md_path: Path, cache: Dict[Path, Set[str]]) -> Set[str]:
    if md_path in cache:
        return cache[md_path]
    anchors: Set[str] = set()
    seen_counts: Dict[str, int] = {}
    text = md_path.read_text(encoding="utf-8", errors="replace")
    for _ln, line in strip_fenced_blocks(text):
        match = HEADING_RE.match(line)
        if not match:
            continue
        base = slugify_heading(match.group(2))
        if not base:
            continue
        count = seen_counts.get(base, 0)
        seen_counts[base] = count + 1
        anchors.add(base if count == 0 else f"{base}-{count}")
    cache[md_path] = anchors
    return anchors


def is_archived_doc(root: Path, md_path: Path, text: str) -> bool:
    rel = md_path.relative_to(root).as_posix()
    if rel.startswith("docs/archive/") and rel != "docs/archive/README.md":
        return True
    for _ln, line in strip_fenced_blocks(text):
        if "<!-- doc-parity: archived -->" in line:
            return True
    return False


def discover_markdown_files(root: Path) -> List[Path]:
    files: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_WALK_DIRS)
        base = Path(dirpath)
        for fname in sorted(filenames):
            if fname.endswith(".md"):
                files.append(base / fname)
    return files


def check_executable_bits(root: Path, errors: List[str]) -> None:
    for rel in EXECUTABLE_FILES:
        path = root / rel
        if not path.is_file():
            errors.append(f"Executable check: missing `{rel}`.")
            continue
        mode = path.stat().st_mode
        if not (mode & stat.S_IXUSR):
            errors.append(f"Executable check: `{rel}` is not executable (run `chmod +x {rel}`).")


def check_agents_budgets(root: Path, errors: List[str]) -> None:
    root_agents = root / "AGENTS.md"
    if not root_agents.is_file():
        errors.append("AGENTS budget: missing root `AGENTS.md`.")
    else:
        count = len(root_agents.read_text(encoding="utf-8").splitlines())
        if count > ROOT_AGENTS_MAX_LINES:
            errors.append(
                f"AGENTS budget: `AGENTS.md` has {count} lines (max {ROOT_AGENTS_MAX_LINES}). "
                "Move procedures into `.agents/skills/` or `docs/`."
            )

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_WALK_DIRS)
        if Path(dirpath) == root:
            continue
        if "AGENTS.md" in filenames:
            scoped = Path(dirpath) / "AGENTS.md"
            rel = scoped.relative_to(root).as_posix()
            count = len(scoped.read_text(encoding="utf-8").splitlines())
            if count > SCOPED_AGENTS_MAX_LINES:
                errors.append(
                    f"AGENTS budget: `{rel}` has {count} lines (max {SCOPED_AGENTS_MAX_LINES}). "
                    "Keep scoped guides focused on invariants and link to root AGENTS.md."
                )


def parse_frontmatter(text: str) -> Dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    meta: Dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return meta
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip().strip('"').strip("'")
    return {}


def check_skill_frontmatter(root: Path, errors: List[str]) -> None:
    skills_dir = root / ".agents" / "skills"
    if not skills_dir.is_dir():
        return
    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"Skills: `{entry.relative_to(root).as_posix()}` is missing `SKILL.md`.")
            continue
        meta = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        name = meta.get("name", "")
        desc = meta.get("description", "")
        rel = skill_md.relative_to(root).as_posix()
        if not name:
            errors.append(f"Skills: `{rel}` frontmatter is missing `name`.")
        elif name != entry.name:
            errors.append(f"Skills: `{rel}` name `{name}` does not match folder `{entry.name}`.")
        if not desc:
            errors.append(f"Skills: `{rel}` frontmatter is missing `description`.")


def check_links_and_anchors(
    root: Path, md_files: Sequence[Path], errors: List[str]
) -> None:
    anchor_cache: Dict[Path, Set[str]] = {}
    for md_path in md_files:
        text = md_path.read_text(encoding="utf-8", errors="replace")
        rel = md_path.relative_to(root).as_posix()
        if is_archived_doc(root, md_path, text):
            continue
        for line_no, line in strip_fenced_blocks(text):
            for match in MD_LINK_RE.finditer(line):
                raw_target = match.group(1).strip()
                if raw_target.startswith(("http://", "https://", "mailto:", "conversation://")):
                    continue
                if raw_target.startswith("#"):
                    anchor = raw_target[1:].lower()
                    if anchor not in collect_anchors(md_path, anchor_cache):
                        errors.append(f"Broken anchor: `{rel}:{line_no}` -> `#{anchor}`.")
                    continue

                path_part, _, frag = raw_target.partition("#")
                target = (md_path.parent / path_part).resolve()
                if not target.exists():
                    errors.append(f"Broken link: `{rel}:{line_no}` -> `{raw_target}`.")
                    continue
                if frag and target.is_file() and target.suffix.lower() == ".md":
                    if not re.match(r"^L\d+(?:-L\d+)?$", frag):
                        anchor = frag.lower()
                        if anchor not in collect_anchors(target, anchor_cache):
                            errors.append(
                                f"Broken anchor: `{rel}:{line_no}` -> `{raw_target}`."
                            )


def normalize_backtick_path(token: str) -> Optional[str]:
    cleaned = token.strip()
    if not cleaned or " " in cleaned or "\t" in cleaned:
        return None
    if cleaned.startswith(("-", "~", "@", "/", "http://", "https://")):
        return None
    if "..." in cleaned or any(ch in cleaned for ch in PLACEHOLDER_CHARS):
        return None
    if cleaned.startswith("./"):
        cleaned = cleaned[2:]
    # Strip trailing line anchors such as :12 or #L10-L20.
    cleaned = re.sub(r"#L\d+(?:-L\d+)?$", "", cleaned)
    cleaned = re.sub(r":\d+(?::\d+)?$", "", cleaned)
    cleaned = cleaned.rstrip(".,;:")
    return cleaned or None


def check_backticked_paths(
    root: Path, md_files: Sequence[Path], errors: List[str]
) -> None:
    for md_path in md_files:
        text = md_path.read_text(encoding="utf-8", errors="replace")
        rel = md_path.relative_to(root).as_posix()
        if is_archived_doc(root, md_path, text):
            continue
        for line_no, line in strip_fenced_blocks(text):
            for match in INLINE_CODE_RE.finditer(line):
                candidate = normalize_backtick_path(match.group(1))
                if not candidate or candidate in IGNORED_BACKTICK_PATHS:
                    continue
                should_check = candidate in ROOT_FILES_TO_CHECK or any(
                    candidate.startswith(prefix) for prefix in DOC_PATH_PREFIXES
                )
                if not should_check:
                    continue
                if not (root / candidate).exists():
                    errors.append(
                        f"Missing referenced path: `{rel}:{line_no}` -> `{candidate}`."
                    )


def check_code_map(root: Path, errors: List[str]) -> None:
    generator = root / "scripts" / "generate_code_map.py"
    if not generator.is_file():
        errors.append("Code map: missing `scripts/generate_code_map.py`.")
        return
    proc = subprocess.run(
        [sys.executable, str(generator), "--check"],
        cwd=str(root),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        errors.append(f"Code map check failed: {detail}")


def check_env_example(root: Path, errors: List[str]) -> None:
    env_path = root / ".env.example"
    if not env_path.is_file():
        return
    seen: Dict[str, str] = {}
    for line_no, raw in enumerate(env_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = ENV_LINE_RE.match(line)
        if not match:
            errors.append(f"Env template: `.env.example:{line_no}` is not valid `KEY=value`.")
            continue
        key, val = match.group(1), match.group(2)
        if key in seen:
            errors.append(f"Env template: duplicate key `{key}` in `.env.example:{line_no}`.")
        seen[key] = val

    if ENV_OWNER_DOC is not None:
        _env_rel, doc_rel = ENV_OWNER_DOC
        doc_path = root / doc_rel
        if not doc_path.is_file():
            errors.append(f"Env parity: configured owner doc `{doc_rel}` not found.")
        else:
            doc_text = doc_path.read_text(encoding="utf-8")
            for key in sorted(seen):
                if key not in doc_text:
                    errors.append(f"Env parity: `{key}` missing from `{doc_rel}`.")


def check_target_parity(root: Path, errors: List[str]) -> None:
    for rel, tokens in PARITY_TARGETS.items():
        path = root / rel
        if not path.is_file():
            errors.append(f"Target parity: missing `{rel}`.")
            continue
        text = path.read_text(encoding="utf-8")
        for token in tokens:
            if token not in text:
                errors.append(
                    f"Target parity: `{rel}` is missing required check token `{token}`."
                )


def check_contracts(
    root: Path, strict: bool, check_types: bool, errors: List[str]
) -> None:
    if not CONTRACT_CHECKS:
        if check_types:
            print("INFO: No CONTRACT_CHECKS configured yet (skipping type/contract diff).")
        return
    for label, cmd in CONTRACT_CHECKS:
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            msg = f"Contract check `{label}` could not run `{cmd[0]}`: {exc}"
            if strict:
                errors.append(msg)
            else:
                print(f"WARN: {msg}")
            continue
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            errors.append(f"Contract check `{label}` failed: {detail}")


def check_python_ast_example_guard(root: Path) -> None:
    """Extension hook for project-specific invariants.

    Add checks here for your codebase, e.g.:
      - Registered tools/routes/profiles match counts and names in the single owner doc.
      - Reverse check: every file in `profiles/` or `plugins/` is registered in code.
      - When parsing Python registries with `ast`, handle both `ast.Assign` and
        `ast.AnnAssign`, plus indirect subclasses.
      - When importing an app module for live OpenAPI/schema diffing, mock side effects
        (log files, DB connections, background threads) BEFORE importing.
    """
    _ = root


def run_custom_invariants(root: Path, errors: List[str]) -> None:
    _ = errors
    check_python_ast_example_guard(root)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Check documentation, contract, and CI parity.")
    parser.add_argument("--root", type=Path, default=default_root, help="Repository root.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail loudly if configured contract tools or imports are missing.",
    )
    parser.add_argument(
        "--check-types",
        action="store_true",
        help="Run generated client type checks (if CONTRACT_CHECKS are configured).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    errors: List[str] = []

    md_files = discover_markdown_files(root)
    check_executable_bits(root, errors)
    check_agents_budgets(root, errors)
    check_skill_frontmatter(root, errors)
    check_links_and_anchors(root, md_files, errors)
    check_backticked_paths(root, md_files, errors)
    check_code_map(root, errors)
    check_env_example(root, errors)
    check_target_parity(root, errors)
    check_contracts(root, strict=args.strict, check_types=args.check_types, errors=errors)
    run_custom_invariants(root, errors)

    if errors:
        print(f"FAIL: {len(errors)} parity issue(s) found:", file=sys.stderr)
        for item in errors:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(
        f"OK: doc parity passed ({len(md_files)} markdown files checked, "
        f"strict={args.strict})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
