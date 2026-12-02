"""Validator for an fifty-first-prompts store.

`check(root)` grades a memory folder against the layout and budgets in
`skills/fifty-first-prompts/references/memory-format.md`: frontmatter completeness,
the three size ceilings, and index/file consistency. Eval tasks use it to
grade scenarios (`memcheck_ok`); static tests use it to lock the format in.

Not a general-purpose markdown linter: it only understands the specific
layout this skill writes (`index.md`, `memories/<type>/<id>.md`,
`exemplars/<kind>/<id>.md`, `handoffs/<project-id>.md`, `history/`,
`projects.md`, `CHANGELOG.md`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FILE_MAX_BYTES = 15_360
INDEX_MAX_BYTES = 12_288
ACTIVE_MAX_BYTES = 65_536
HANDOFF_MAX_BYTES = 2_048

VALID_TYPES = {"user", "feedback", "project", "reference", "exemplar"}
VALID_STATUS = {"live", "quiet", "mixed", "historical"}
REQUIRED_FIELDS = ("id", "type", "scope", "status", "last_verified", "source")
LAST_VERIFIED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Dirs whose *.md files are "active memory": loaded every session and
# counted toward ACTIVE_MAX_BYTES. `history/` is deliberately excluded.
ACTIVE_DIRS = ("memories", "exemplars", "handoffs")

INDEX_LINE_RE = re.compile(
    r"^-\s*\[(?P<title>[^\]]*)\]\((?P<path>[^)]+)\)\s*—\s*(?P<hook>.*)$"
)


@dataclass
class Report:
    ok: bool
    errors: list[str] = field(default_factory=list)
    active_bytes: int = 0
    file_count: int = 0
    index_entries: dict[str, str] = field(default_factory=dict)


def _read_frontmatter(path: Path) -> tuple[dict | None, str | None]:
    """Return (frontmatter, error). error is None on success."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None, "no frontmatter"
    _, _, rest = text.partition("---\n")
    fm_text, sep, _body = rest.partition("\n---")
    if not sep:
        return None, "frontmatter not closed with '---'"
    try:
        fm = yaml.safe_load(fm_text) or {}
    except yaml.YAMLError as exc:
        return None, f"invalid frontmatter yaml ({exc})"
    if not isinstance(fm, dict):
        return None, "frontmatter is not a mapping"
    return fm, None


def _check_frontmatter(fm: dict, rel: str, errors: list[str]) -> None:
    for name in REQUIRED_FIELDS:
        value = fm.get(name)
        if value in (None, ""):
            errors.append(f"{rel}: missing {name}")

    type_ = fm.get("type")
    if type_ is not None and type_ not in VALID_TYPES:
        errors.append(f"{rel}: invalid type '{type_}'")

    status = fm.get("status")
    if status is not None and status not in VALID_STATUS:
        errors.append(f"{rel}: invalid status '{status}'")

    last_verified = fm.get("last_verified")
    if last_verified is not None and not LAST_VERIFIED_RE.match(str(last_verified)):
        errors.append(f"{rel}: last_verified must be YYYY-MM-DD")

    if type_ == "exemplar":
        for name in ("kind", "audience"):
            if fm.get(name) in (None, ""):
                errors.append(f"{rel}: exemplar missing {name}")

    # Inferred preferences (unconfirmed feedback) must carry evidence.
    if type_ == "feedback":
        if "confirmed" not in fm:
            errors.append(f"{rel}: feedback missing confirmed")
        elif fm.get("confirmed") is False and fm.get("evidence") in (None, ""):
            errors.append(f"{rel}: inferred preference (confirmed: false) missing evidence")


def _parse_index(index_path: Path) -> dict[str, str]:
    """Return {relative path: raw index line} for every indexed entry."""
    entries: dict[str, str] = {}
    for line in index_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        m = INDEX_LINE_RE.match(line)
        if m:
            entries[m.group("path")] = line
    return entries


def check(root: Path) -> Report:
    root = Path(root)
    errors: list[str] = []
    active_bytes = 0
    file_count = 0

    index_path = root / "index.md"
    path_to_line: dict[str, str] = {}
    if not index_path.exists():
        errors.append("missing index.md")
    else:
        index_size = index_path.stat().st_size
        active_bytes += index_size
        file_count += 1
        if index_size > INDEX_MAX_BYTES:
            errors.append(f"index over {INDEX_MAX_BYTES} bytes: index.md ({index_size} bytes)")
        path_to_line = _parse_index(index_path)

    indexable_paths: set[str] = set()
    path_to_id: dict[str, str] = {}

    for dirname in ACTIVE_DIRS:
        dir_path = root / dirname
        if not dir_path.exists():
            continue
        for p in sorted(dir_path.rglob("*.md")):
            rel = p.relative_to(root).as_posix()
            size = p.stat().st_size
            active_bytes += size
            file_count += 1

            if dirname == "handoffs":
                if size > HANDOFF_MAX_BYTES:
                    errors.append(f"handoff over {HANDOFF_MAX_BYTES} bytes: {rel} ({size} bytes)")
                continue  # handoffs carry no frontmatter schema and are never indexed

            indexable_paths.add(rel)
            if size > FILE_MAX_BYTES:
                errors.append(f"file over {FILE_MAX_BYTES} bytes: {rel} ({size} bytes)")

            fm, fm_error = _read_frontmatter(p)
            if fm_error:
                errors.append(f"{rel}: {fm_error}")
                continue
            _check_frontmatter(fm, rel, errors)
            mem_id = fm.get("id")
            if mem_id:
                path_to_id[rel] = str(mem_id)

    if active_bytes > ACTIVE_MAX_BYTES:
        errors.append(f"active memory over {ACTIVE_MAX_BYTES} bytes: {active_bytes} bytes")

    for rel in sorted(indexable_paths):
        if rel not in path_to_line:
            errors.append(f"{rel} not in index")

    index_entries: dict[str, str] = {}
    for rel, line in path_to_line.items():
        if (root / rel).exists():
            key = path_to_id.get(rel, rel)
            index_entries[key] = line
        else:
            errors.append(f"index.md: missing file: {rel}")

    return Report(
        ok=not errors,
        errors=errors,
        active_bytes=active_bytes,
        file_count=file_count,
        index_entries=index_entries,
    )
