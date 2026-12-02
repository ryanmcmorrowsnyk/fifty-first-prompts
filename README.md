# Fifty First Prompts

Your AI tools forget you every session. This skill gives them a single memory that's yours, shared across Claude Code, Codex, Gemini CLI and Cursor. It learns from how you correct it, and it keeps itself small.

## What it does

- **One memory per person,** in `~/.agent-memory/`. It's plain markdown, so you can open any file and read it.
- **It learns from corrections, not notes.** When you rewrite, revert or redirect its work, it figures out which rule caused the problem and fixes that rule. It doesn't pile up one-off notes. A lesson only saves silently with two pieces of evidence. Otherwise it checks in first, and shows you the redraft rather than the rule change.
- **It keeps itself small.** Files have hard size budgets. When something changes it's updated in place, and rules nobody uses get retired to history.
- **It stays quiet.** It never announces that it remembered something. It just works the way you like.
- **It picks up where you left off.** It writes a short per-project handoff at the end of a session.
- **Every change can be undone.** There's a changelog and snapshots in `history/`, with optional git if you want sync across machines.

## Install

1. Clone this repo and copy the skill into Claude Code:
   ```
   git clone https://github.com/ryanmcmorrowsnyk/fifty-first-prompts
   cp -R fifty-first-prompts/skills/fifty-first-prompts ~/.claude/skills/
   ```
   For other tools, put `skills/fifty-first-prompts/` anywhere stable.
2. In any of the tools, say **"set up agent memory."** It adds a small block to each tool's user-level instructions, offers to import memory you already have, and tells you if anything needs a manual step. Cursor's User Rules live in Settings, so you'll paste the block in yourself.
3. Open a fresh session and work normally.

It never edits a repo's shared `AGENTS.md` or `CLAUDE.md`. Edits to your own skills or instruction files always get a check-in first.

## Good to know

- **Use a Sonnet-class model or better.** In testing, Haiku read memory fine but never ran the learning loop.
- **The memory files never leave your machine** unless you sync them. Whatever the agent loads still goes to that tool's model under that tool's data policy.
- **Without hooks, learning happens during active turns.** If a session ends abruptly, the handoff may not get written.
- **Only run one session that writes memory at a time.**

## Tests

- `pytest tests/static`: size budgets, file format, and the setup block.
- `tests/evals/` holds behavioral scenarios that drive the real CLIs. Running them makes paid model calls on `ANTHROPIC_API_KEY`. They're optional, and they're tested only against Claude Code so far.

## License

MIT
