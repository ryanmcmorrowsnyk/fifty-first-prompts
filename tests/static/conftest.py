"""Shared helpers for static checks on the fifty-first-prompts skill.

Kept here (not in skill or application code) because they exist only to
support tests: parsing frontmatter, measuring body size, and reading the
setup-block markers.
"""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]

SKILL_MAX_BYTES = 17_500
REF_MAX_BYTES = 8_192
SETUP_BLOCK_MAX_BYTES = 1_024

SETUP_BLOCK_PATH = REPO_ROOT / "skills/fifty-first-prompts/references/setup-block.md"
SETUP_BLOCK_BEGIN = "<!-- fifty-first-prompts:begin -->"
SETUP_BLOCK_END = "<!-- fifty-first-prompts:end -->"

FRONTMATTER_DELIM = "---\n"


def _resolve(path: str | Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else REPO_ROOT / p


def _split_frontmatter(path: str | Path) -> tuple[str, str]:
    """Split a skill/reference markdown file into (frontmatter, body)."""
    text = _resolve(path).read_text(encoding="utf-8")
    assert text.startswith(FRONTMATTER_DELIM), f"{path} has no frontmatter"
    _, _, rest = text.partition(FRONTMATTER_DELIM)
    frontmatter, sep, body = rest.partition("\n---")
    assert sep, f"{path} frontmatter is not closed with '---'"
    return frontmatter, body.lstrip("\n")


def parse_frontmatter(path: str | Path) -> dict:
    """Parse the YAML frontmatter block of a skill markdown file."""
    frontmatter, _ = _split_frontmatter(path)
    return yaml.safe_load(frontmatter) or {}


def body_bytes(path: str | Path) -> int:
    """Return the UTF-8 byte length of a skill file's body (text after frontmatter)."""
    _, body = _split_frontmatter(path)
    return len(body.encode("utf-8"))


def size(path: str | Path) -> int:
    """Return the size in bytes of a file on disk."""
    return _resolve(path).stat().st_size


def setup_block_text() -> str:
    """Return the text between the setup-block markers (empty for now)."""
    text = SETUP_BLOCK_PATH.read_text(encoding="utf-8")
    start = text.index(SETUP_BLOCK_BEGIN) + len(SETUP_BLOCK_BEGIN)
    stop = text.index(SETUP_BLOCK_END)
    return text[start:stop].strip("\n")
