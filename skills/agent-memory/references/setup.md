# Setup

A request to install or set up this skill authorizes the edits below. Otherwise, check in before changing any instruction file.

1. **Root.** Resolve it with `echo "${AGENT_MEMORY_HOME:-$HOME/.agent-memory}"`. If it's missing, create `index.md` (containing `# Memory index`), `projects.md`, `CHANGELOG.md`, and the folders `memories/`, `exemplars/`, `handoffs/` and `history/`. Never overwrite an existing root.
2. **Block.** Take the text between the markers in `references/setup-block.md`, and replace `<SKILL_PATH>` with the absolute path of this skill's `SKILL.md`.
3. **Targets.** Use user-level files only, never a repo's `AGENTS.md` or `CLAUDE.md`. Configure each installed tool:
   - Claude Code: `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/CLAUDE.md`.
   - Codex: `${CODEX_HOME:-$HOME/.codex}/AGENTS.override.md` if it exists and isn't empty; otherwise `AGENTS.md` in the same folder. Keep the block small, because Codex caps combined instructions at 32 KiB by default.
   - Gemini CLI: `$HOME/.gemini/GEMINI.md`.
   - Cursor: User Rules live in Settings, not in a file. Print the block and ask the user to paste it under Customize → Rules. Don't write Cursor's internal storage.
4. **Insert.** In each target, use the markers:
   - The block is absent: append it and keep the rest of the file byte-identical.
   - An identical block is present: change nothing.
   - The block differs: show the difference and ask before replacing it. Never overwrite it silently.
5. **Migrate.** Look for existing memory: Claude Code's auto memory (`$HOME/.claude/projects/*/memory/*.md`) and memory sections in the target files. If you find any:
   - Show a preview of what you'd import.
   - On approval, import following `references/memory-format.md`: set `source` to the original path, preserve scope, and merge duplicates.
   - Keep the originals. Report any memory still in use elsewhere.
   - Offer to set `"autoMemoryEnabled": false` in Claude Code's `settings.json` so two memories don't compete. Change it only if the user agrees.
6. **Offer, never require:**
   - git mode (`references/history.md`)
   - a pasted sample of the user's own writing or code, stored as an exemplar
7. **Tell the user** the undo window from `references/history.md`, and that only one session should write memory at a time.
8. **Verify and report:**
   - For each edited file, one line naming the file and what you added.
   - For each tool that still needs a manual step, one line saying exactly what to do.
   - Ask the user to open a fresh session in each tool and confirm it follows memory. A missing or unreadable file means setup failed. Say so; never report success.
