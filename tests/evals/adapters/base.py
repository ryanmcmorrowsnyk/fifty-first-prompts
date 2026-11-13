"""Adapter protocol shared by every tool adapter (Claude now; Codex, Gemini, Cursor later).

An adapter does two things:

- `prepare(sandbox, setup_block)` builds the tool's isolated user-level config
  dir inside the run's sandbox, installs the skill there, writes the setup
  block into the user-level instructions file when asked, and returns the env
  vars that point the tool at it.
- `run(turns, cwd, env)` plays the scenario's turns against the tool's
  headless CLI and returns a `Transcript`.

Subclasses normally implement only `send()` (one prompt, optionally resuming
a session) and extend `prepare()`; `run()` handles turn sequencing, user edits
and `new_session` for every tool the same way.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

# Env vars that would leak the caller's real config, memory or parent agent
# session into a run. Prefix entries end with "_".
LEAKY_ENV = (
    "CLAUDECODE",
    "CLAUDE_CODE_",  # parent session id, entrypoint, messaging socket, ...
    "CLAUDE_PID",
    "CLAUDE_EFFORT",
    "CLAUDE_CONFIG_DIR",
    "CODEX_HOME",
    "GEMINI_",
    "AGENT_MEMORY_HOME",
    "GIT_DIR",
    "GIT_WORK_TREE",
)
KEEP_ENV = ("CLAUDE_CODE_OAUTH_TOKEN",)  # auth, not session state


def clean_env(home: Path) -> dict[str, str]:
    """Caller's env minus leaky vars, with HOME and git identity sandboxed."""
    env = {
        k: v
        for k, v in os.environ.items()
        if k in KEEP_ENV
        or not any(k == p or (p.endswith("_") and k.startswith(p)) for p in LEAKY_ENV)
    }
    env.update(
        HOME=str(home),
        XDG_CONFIG_HOME=str(Path(home) / ".config"),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_AUTHOR_NAME="Eval User",
        GIT_AUTHOR_EMAIL="eval@example.invalid",
        GIT_COMMITTER_NAME="Eval User",
        GIT_COMMITTER_EMAIL="eval@example.invalid",
    )
    return env


@dataclass
class Transcript:
    outputs: list[str] = field(default_factory=list)
    session_ids: list[str] = field(default_factory=list)
    prompts: list[str] = field(default_factory=list)
    raw: list[Any] = field(default_factory=list)  # per-call CLI payloads, for debugging/cost
    actions: list[list[str]] = field(default_factory=list)  # per-call tool uses, e.g. "Bash: git status"


@dataclass
class Prepared:
    env: dict[str, str]  # merged over the runner's isolated base env
    user_dir: Path  # the tool's tmp user-level dir; `user:<file>` globs resolve here


EditFn = Callable[[dict], None]
RunFn = Callable[[str], None]  # runs a shell command in the workspace (a user action)
CheckFn = Callable[[list[str]], None]  # mid-run `unchanged` checkpoint
ShellCheckFn = Callable[[str], None]  # mid-run `check` shell assertion


class BaseAdapter:
    name = "base"
    user_file = "INSTRUCTIONS.md"  # user-level instructions file inside user_dir
    # Globs (relative to user_dir) for the tool's own bookkeeping (sessions,
    # caches, settings backups). Left out of user diffs and `user:` checks.
    tool_state: tuple[str, ...] = ()
    last_payload: object = None  # send() may set this to the raw CLI payload
    last_actions: tuple[str, ...] | list[str] = ()  # send() may set this to the call's tool uses

    def prepare(self, sandbox: Path, setup_block: str | None) -> Prepared:
        user_dir = Path(sandbox) / "user"
        user_dir.mkdir(parents=True, exist_ok=True)
        if setup_block is not None:
            (user_dir / self.user_file).write_text(setup_block, encoding="utf-8")
        return Prepared(env={}, user_dir=user_dir)

    def send(self, prompt: str, cwd: Path, env: dict[str, str], session_id: str | None) -> tuple[str, str]:
        """Send one prompt; resume `session_id` if given. Return (output, session_id)."""
        raise NotImplementedError

    def run(
        self,
        turns: list[dict],
        cwd: Path,
        env: dict[str, str],
        on_edit: EditFn | None = None,
        on_run: RunFn | None = None,
        on_check: CheckFn | None = None,
        on_say: Callable[[], None] | None = None,
        on_shell_check: ShellCheckFn | None = None,
    ) -> Transcript:
        transcript = Transcript()
        session_id: str | None = None
        for turn in turns:
            if "say" in turn:
                output, session_id = self.send(turn["say"], cwd, env, session_id)
                transcript.prompts.append(turn["say"])
                transcript.outputs.append(output)
                transcript.session_ids.append(session_id)
                transcript.raw.append(self.last_payload)
                transcript.actions.append(list(self.last_actions))
                if on_say is not None:
                    on_say()
            elif "edit" in turn:
                if on_edit is None:
                    raise RuntimeError("edit turn needs an on_edit callback")
                on_edit(turn["edit"])
            elif "run" in turn:
                if on_run is None:
                    raise RuntimeError("run turn needs an on_run callback")
                on_run(turn["run"])
            elif "unchanged" in turn:
                if on_check is not None:
                    on_check(turn["unchanged"])
            elif "check" in turn:
                if on_shell_check is not None:
                    on_shell_check(turn["check"])
            elif turn.get("new_session"):
                session_id = None
        return transcript
