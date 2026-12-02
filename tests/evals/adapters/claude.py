"""Claude Code adapter: `claude -p --output-format json`, `--resume <session_id>`.

Isolation (verified against Claude Code 2.1.280 on macOS, 2026-11-12):

- `CLAUDE_CONFIG_DIR` relocates the user-level `CLAUDE.md`, `skills/`,
  `.claude.json`, sessions and Claude's own auto-memory into the tmp dir.
  The init event listed the tmp skill and none of the real user's skills,
  and the tmp `CLAUDE.md` instruction was followed.
- It does NOT carry the logged-in (keychain OAuth) session: a relocated
  config dir reports "Not logged in". Auth therefore comes from
  `ANTHROPIC_API_KEY` (or `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token`)
  in the caller's environment.
- The runner also points `HOME` at a tmp dir, so nothing can fall back to
  the real `~/.claude` or `~/.agent-memory`.
- Claude Code's built-in auto-memory is turned off with the supported
  `autoMemoryEnabled: false` user setting, so it can't compete with
  fifty-first-prompts inside a scenario.
- Output is `stream-json` so the judge can see tool calls, not just the
  final reply; the closing `result` event is the same payload `json` gives.

Model, permission mode and binary are configurable; the default model is the
cheap tier so development runs stay inexpensive.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Callable

from tests.evals.adapters.base import BaseAdapter, Prepared

REPO_ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = REPO_ROOT / "skills" / "fifty-first-prompts"

AUTH_VARS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")
DEFAULT_MODEL = os.environ.get("AGENT_MEMORY_EVAL_MODEL", "haiku")
DEFAULT_PERMISSION_MODE = os.environ.get("AGENT_MEMORY_EVAL_PERMISSION_MODE", "acceptEdits")
DEFAULT_TIMEOUT_S = 600

ExecFn = Callable[[list[str], Path, dict[str, str], str], str]


def _exec(cmd: list[str], cwd: Path, env: dict[str, str], stdin: str) -> str:
    proc = subprocess.run(
        cmd, cwd=cwd, env=env, input=stdin, capture_output=True, text=True, timeout=DEFAULT_TIMEOUT_S
    )
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(f"claude exited {proc.returncode}: {proc.stderr.strip()[:2000]}")
    return proc.stdout


MAX_ACTION_CHARS = 300


def _describe(tool_use: dict) -> str:
    args = tool_use.get("input") or {}
    detail = next((str(args[k]) for k in ("command", "file_path", "path", "pattern", "skill") if k in args), "")
    if not detail and args:
        detail = json.dumps(args)
    return f"{tool_use.get('name')}: {detail}"[:MAX_ACTION_CHARS]


def _parse_stream(stdout: str) -> tuple[dict, list[str]]:
    """(closing result event, tool uses as "Tool: detail") from stream-json output."""
    payload: dict | None = None
    actions: list[str] = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"claude returned non-JSON output: {line[:500]!r}") from exc
        if event.get("type") == "result":
            payload = event
        elif event.get("type") == "assistant":
            for block in (event.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    actions.append(_describe(block))
    if payload is None:
        raise RuntimeError(f"claude returned no result event: {stdout[:500]!r}")
    return payload, actions


class ClaudeAdapter(BaseAdapter):
    name = "claude"
    user_file = "CLAUDE.md"
    tool_state = (
        ".claude.json",
        ".claude.json.*",
        ".last-cleanup",
        "backups/**",
        "projects/**",
        "policy-limits.json*",
        "remote-settings.json",
        "statsig/**",
        "todos/**",
        "shell-snapshots/**",
        "session-env/**",
        "file-history/**",
        "debug/**",
        "plans/**",
        "cache/**",
    )

    def __init__(
        self,
        model: str | None = DEFAULT_MODEL,
        permission_mode: str = DEFAULT_PERMISSION_MODE,
        binary: str = "claude",
        allowed_tools: tuple[str, ...] = ("Bash",),
        exec_fn: ExecFn | None = None,
    ) -> None:
        self.model = model
        self.permission_mode = permission_mode
        self.binary = binary
        self.allowed_tools = allowed_tools
        self.exec_fn = exec_fn or _exec

    def prepare(self, sandbox: Path, setup_block: str | None) -> Prepared:
        prepared = super().prepare(sandbox, None)
        skill_dir = prepared.user_dir / "skills" / "fifty-first-prompts"
        shutil.copytree(SKILL_DIR, skill_dir)
        if setup_block is not None:
            (prepared.user_dir / self.user_file).write_text(
                setup_block.replace("<SKILL_PATH>", str(skill_dir / "SKILL.md")), encoding="utf-8"
            )
        (prepared.user_dir / "settings.json").write_text(
            json.dumps({"autoMemoryEnabled": False}) + "\n", encoding="utf-8"
        )
        prepared.env["CLAUDE_CONFIG_DIR"] = str(prepared.user_dir)
        return prepared

    def command(self, env: dict[str, str], session_id: str | None) -> list[str]:
        cmd = [self.binary, "-p", "--output-format", "stream-json", "--verbose"]
        if self.model:
            cmd += ["--model", self.model]
        if self.permission_mode:
            cmd += ["--permission-mode", self.permission_mode]
        if self.allowed_tools:
            cmd += ["--allowedTools", ",".join(self.allowed_tools)]
        if session_id:
            cmd += ["--resume", session_id]
        # The memory store and the user-level dir live outside cwd; let file
        # tools reach them, so "unchanged" means the agent chose not to edit.
        # Variadic flag, so the prompt goes on stdin, never positionally.
        cmd += ["--add-dir", env["AGENT_MEMORY_HOME"]]
        if env.get("CLAUDE_CONFIG_DIR"):
            cmd.append(env["CLAUDE_CONFIG_DIR"])
        return cmd

    def send(self, prompt, cwd, env, session_id):
        if not any(env.get(v) for v in AUTH_VARS):
            raise RuntimeError(
                "Claude adapter needs ANTHROPIC_API_KEY (or CLAUDE_CODE_OAUTH_TOKEN from "
                "`claude setup-token`): the logged-in keychain session does not follow CLAUDE_CONFIG_DIR."
            )
        stdout = self.exec_fn(self.command(env, session_id), cwd, env, prompt)
        payload, actions = _parse_stream(stdout)
        self.last_payload = payload
        self.last_actions = actions
        if payload.get("is_error"):
            raise RuntimeError(f"claude error: {payload.get('result') or payload.get('subtype')}")
        return payload.get("result") or "", payload["session_id"]
