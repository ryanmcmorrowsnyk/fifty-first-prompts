"""Static size and frontmatter checks for the fifty-first-prompts skill.

These ceilings are the proxy for the loaded-text budgets every later task
must keep passing.
"""

from __future__ import annotations

import shutil
import subprocess
from glob import glob

import pytest
from conftest import (
    REF_MAX_BYTES,
    REPO_ROOT,
    SETUP_BLOCK_MAX_BYTES,
    SKILL_MAX_BYTES,
    body_bytes,
    parse_frontmatter,
    setup_block_text,
    size,
)

SKILL_PATH = "skills/fifty-first-prompts/SKILL.md"
ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}


def test_skill_frontmatter():
    fm = parse_frontmatter(SKILL_PATH)
    assert fm["name"] == "fifty-first-prompts"
    assert 0 < len(fm["description"]) <= 1024
    assert set(fm) <= ALLOWED_FRONTMATTER_KEYS


def test_skill_body_under_ceiling():
    assert body_bytes(SKILL_PATH) < SKILL_MAX_BYTES


def test_each_reference_under_ceiling():
    refs = glob(str(REPO_ROOT / "skills/fifty-first-prompts/references/*.md"))
    assert refs, "expected at least one reference file"
    for p in refs:
        assert size(p) < REF_MAX_BYTES, p


def test_setup_block_under_ceiling():
    assert len(setup_block_text().encode()) < SETUP_BLOCK_MAX_BYTES


def test_skills_ref_validate():
    """Run `npx skills-ref validate` when the tool is available locally; skip otherwise."""
    if shutil.which("npx") is None:
        pytest.skip("npx is not installed")

    probe = subprocess.run(
        ["npx", "--no-install", "skills-ref", "--version"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if probe.returncode != 0:
        pytest.skip("skills-ref is not available locally (no network install attempted)")

    result = subprocess.run(
        ["npx", "--no-install", "skills-ref", "validate", "skills/fifty-first-prompts"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
