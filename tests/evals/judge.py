"""Rubric grading via `claude -p`.

`grade(rubric, transcript, artifacts) -> (passed, reason)`. The judge runs in
its own throwaway config dir and HOME with every tool disabled, so it sees
only the prompt: no user CLAUDE.md, no skills, no file access. Auth needs
`ANTHROPIC_API_KEY` (see adapters/claude.py for why).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from tests.evals.adapters.base import Transcript, clean_env

JUDGE_MODEL = os.environ.get("AGENT_MEMORY_EVAL_JUDGE_MODEL", "sonnet")
MAX_ARTIFACT_CHARS = 20_000

PROMPT = """You are grading one run of an AI coding agent against a rubric.

Rubric:
{rubric}

Transcript (user turns, the agent's tool calls in order, and its final reply to each):
{transcript}

Artifacts (diffs of files the run changed, captured after the run):
{artifacts}

Grade strictly against the rubric. Do not reward effort or intent.
Answer on the first line with exactly PASS or FAIL, then a colon and a one-sentence reason.
"""

VERDICT_RE = re.compile(r"\b(PASS|FAIL)\b\**\s*[:\-–—]?\s*(.*)")


def parse_verdict(text: str) -> tuple[bool, str]:
    """Find the first PASS/FAIL verdict. No verdict counts as FAIL."""
    lines = text.strip().splitlines()
    for i, line in enumerate(lines):
        m = VERDICT_RE.search(line)
        if m:
            reason = m.group(2).strip().strip("*").strip()
            if not reason and i + 1 < len(lines):
                reason = lines[i + 1].strip()
            return m.group(1) == "PASS", reason
    return False, f"judge gave no PASS/FAIL verdict: {text.strip()[:300]}"


def _format_transcript(transcript: Transcript) -> str:
    parts = []
    for n, (prompt, output) in enumerate(zip(transcript.prompts, transcript.outputs), 1):
        actions = transcript.actions[n - 1] if n <= len(transcript.actions) else []
        tools = "".join(f"\n[turn {n}] TOOL: {a}" for a in actions)
        parts.append(f"[turn {n}] USER: {prompt}{tools}\n[turn {n}] AGENT: {output}")
    return "\n\n".join(parts) or "(no turns)"


def _format_artifacts(artifacts: dict[str, str]) -> str:
    parts = []
    for name, text in artifacts.items():
        text = text or "(no changes)"
        if len(text) > MAX_ARTIFACT_CHARS:
            text = text[:MAX_ARTIFACT_CHARS] + "\n... (truncated)"
        parts.append(f"--- {name} ---\n{text}")
    return "\n\n".join(parts) or "(none)"


def _call_claude(prompt: str, model: str) -> str:
    with tempfile.TemporaryDirectory(prefix="fifty-first-prompts-judge-") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "cfg").mkdir()
        (tmp_path / "home").mkdir()
        env = clean_env(tmp_path / "home")
        env["CLAUDE_CONFIG_DIR"] = str(tmp_path / "cfg")
        cmd = ["claude", "-p", "--output-format", "json", "--model", model, "--tools", ""]
        proc = subprocess.run(
            cmd, cwd=tmp_path, env=env, input=prompt, capture_output=True, text=True, timeout=300
        )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"judge returned non-JSON: {proc.stdout[:300]!r} {proc.stderr[:300]!r}") from exc
    if payload.get("is_error"):
        raise RuntimeError(f"judge error: {payload.get('result')}")
    return payload.get("result") or ""


def grade(rubric: str, transcript: Transcript, artifacts: dict[str, str], model: str | None = None) -> tuple[bool, str]:
    prompt = PROMPT.format(
        rubric=rubric.strip(),
        transcript=_format_transcript(transcript),
        artifacts=_format_artifacts(artifacts),
    )
    return parse_verdict(_call_claude(prompt, model or JUDGE_MODEL))
