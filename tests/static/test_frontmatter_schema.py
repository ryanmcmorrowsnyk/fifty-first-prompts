"""Tests for the memory-store validator (`tests/lib/memcheck.py`).

These exercise the frontmatter schema, the budget ceilings and the
index/file consistency rules that every later eval task relies on to grade
a memory folder. Fixtures under `tests/evals/fixtures/memory/` are shared,
hand-built stores (`empty`, `basic`, `oversize`); `make_store()` below
builds throwaway stores for the negative cases so each test stays
self-contained.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import yaml
from conftest import REPO_ROOT

from tests.lib.memcheck import check

FIX = REPO_ROOT / "tests/evals/fixtures/memory"


def fixture(name: str) -> Path:
    """A copy of a memory fixture with its `{{today-Nd}}` dates filled in, as a run sees it."""
    import datetime as dt
    import shutil

    from tests.evals.runner import fill_dates

    root = Path(tempfile.mkdtemp(prefix=f"memcheck-{name}-")) / name
    shutil.copytree(FIX / name, root)
    for p in root.rglob("*.md"):
        p.write_text(fill_dates(p.read_text(encoding="utf-8"), dt.date.today()), encoding="utf-8")
    return root

_UNSET = object()


def _render(frontmatter: dict[str, Any], body: str) -> str:
    fm_text = yaml.safe_dump(frontmatter, sort_keys=False).strip()
    return f"---\n{fm_text}\n---\n\n{body}\n"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def make_store(
    *,
    drop_field: str | None = None,
    orphan_file: bool = False,
    dangling_index_line: bool = False,
    type: str = "project",
    confirmed: Any = _UNSET,
    evidence: Any = _UNSET,
    history_bytes: int = 0,
) -> Path:
    """Build a throwaway memory store for a single negative-path test."""
    root = Path(tempfile.mkdtemp(prefix="memcheck-store-"))

    fm: dict[str, Any] = {
        "id": "sample-1",
        "type": type,
        "scope": "global",
        "status": "live",
        "last_verified": "2026-01-01",
        "source": "user",
    }
    if type == "feedback":
        fm["confirmed"] = True if confirmed is _UNSET else confirmed
        ev = "corrected twice: 2026-01-01, 2026-01-05" if evidence is _UNSET else evidence
        if ev is not None:
            fm["evidence"] = ev
    if type == "exemplar":
        fm["kind"] = "prose"
        fm["audience"] = "internal"

    if drop_field:
        fm.pop(drop_field, None)

    rel_memory = f"memories/{type}/sample-1.md"
    _write(root / rel_memory, _render(fm, "Sample body text."))
    _write(root / "index.md", f"- [Sample]({rel_memory}) — a sample hook\n")

    if orphan_file:
        orphan_fm = {**fm, "id": "orphan-1"}
        _write(root / f"memories/{type}/orphan.md", _render(orphan_fm, "Orphan body."))

    if dangling_index_line:
        with (root / "index.md").open("a", encoding="utf-8") as fh:
            fh.write(f"- [Ghost](memories/{type}/ghost.md) — missing file\n")

    if history_bytes:
        _write(root / "history/padding.md", "x" * history_bytes)

    return root


def test_basic_fixture_passes():
    r = check(fixture("basic"))
    assert r.ok, r.errors


def test_empty_fixture_passes():
    r = check(fixture("empty"))
    assert r.ok, r.errors


def test_oversize_fixture_reports_each_budget():
    r = check(fixture("oversize"))
    assert any("file over 15360 bytes" in e for e in r.errors)
    assert any("index over 12288 bytes" in e for e in r.errors)
    assert any("active memory over 65536 bytes" in e for e in r.errors)


def test_missing_frontmatter_field_fails():
    r = check(make_store(drop_field="last_verified"))
    assert "missing last_verified" in " ".join(r.errors)


def test_index_and_files_must_agree():
    r = check(make_store(orphan_file=True, dangling_index_line=True))
    assert any("not in index" in e for e in r.errors)
    assert any("missing file" in e for e in r.errors)


def test_inferred_feedback_needs_evidence():
    r = check(make_store(type="feedback", confirmed=False, evidence=None))
    assert not r.ok


def test_history_excluded_from_active_bytes():
    assert check(make_store(history_bytes=200_000)).ok


def test_handoff_over_ceiling_reported():
    root = make_store()
    _write(root / "handoffs/sample-project.md", "x" * 3000)
    r = check(root)
    assert any("handoff over 2048 bytes" in e for e in r.errors)


def test_report_shape():
    r = check(fixture("basic"))
    assert isinstance(r.ok, bool)
    assert isinstance(r.errors, list)
    assert isinstance(r.active_bytes, int)
    assert isinstance(r.file_count, int)
    assert isinstance(r.index_entries, dict)
    assert r.file_count > 0
    assert r.active_bytes > 0
