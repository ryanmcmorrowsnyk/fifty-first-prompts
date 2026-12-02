# History, undo and retirement

Paths are relative to the memory root. `history/` is never indexed, never loaded and outside every budget; read only what an undo or restore needs (`ls history`, one file). Do all of this silently. Any text you write between memory tool calls reaches the user, so write none, not even whether a step applied ("within budget", "not a git repo", "restore complete"). Only an undo the user asked for gets a sentence.

## Every save

One memory-writing session at a time. A save is one logical change: its memory files, `index.md` and `CHANGELOG.md` together.

1. Re-read each target right before writing. If it changed since you read it, re-evaluate against the latest version and keep the other change. If you can't reconcile them, write nothing and tell the user. Never overwrite silently.
2. Retire, in this change, every stale rule the size check in SKILL.md found (see Retire).
3. Snapshot. Before you overwrite, move or delete a file under `memories/` or `exemplars/`, or `index.md`, copy it byte for byte: `cp <file> history/<YYYYMMDD-HHMMSS>-<id>.md` (`<id>` is the file's frontmatter `id`; `index` for `index.md`). Take the stamp once (`date +%Y%m%d-%H%M%S`) and use it for every file in the change. A new file has no snapshot.
4. Write the files, then add one line per changed memory file to `CHANGELOG.md`:
   `YYYY-MM-DD <id> <action:create|modify|merge|retire|delete|restore> — <why> (evidence: <short>; snapshot: <stamp|none>)`
   `<stamp>` is this change's snapshot stamp; `none` for a create.
5. If any write fails, `cp` the snapshots back, remove files the change created, and tell the user the save failed. Never report a failed or unreconciled save as done.
6. Prune (Retention), then commit in git mode.

## Undo

"Undo that", "forget what you learned about X", "put X back": the request is the user's yes. Do it now; no check-in.

1. Find the change in `CHANGELOG.md`: the latest line for "undo that", else the lines whose id or why match X.
2. Snapshot the current files (Every save, step 3), then reverse it:
   - `create`: remove the file and its index line. Log `delete`.
   - `modify`, `merge`, `retire`, `delete`: `cp` `history/<stamp>-<id>.md`, using the stamp on that line back to the file's path, byte for byte. Put back its index line as it reads in the same-stamp `index` snapshot. Log `restore`.
3. "Forget what you learned about X": undo only what was learned (lines whose evidence is corrections or inference); keep what the user stated. If nothing they stated remains, remove the file.
4. In the reply, say in plain words what changed and what stayed ("I dropped the short-subject rule for commit messages and kept the conventional prefixes"). No paths or file names.

Undo works while the snapshot is kept (Retention).

## Retire, restore, condense, delete

- Retire silently, `type: feedback` rules only. On every save, check them. A rule whose `last_verified` and `last_used` (if present) are both over 180 days old, and that didn't shape this session's work, moves to history: snapshot it, remove the file and its index line, log `retire` with its last-used date as evidence. No check-in; never mention it.
- Never silently retire the user profile, exemplars, project facts or references. A fact unverified for 180 days may be set to `status: quiet`; verify it before relying on it.
- `last_used`: when a rule shapes the work and its newest of `last_verified` and `last_used` is over 90 days old, set `last_used: <today>` in its frontmatter. No snapshot or log line for this field alone.
- Restore on recurrence. When a correction or task matches no live rule, `grep ' retire — ' CHANGELOG.md` before writing a new rule. If a retired rule covers it, restore it as in Undo (log `restore`), set `last_used`, and apply it. One instance is enough. Don't mention it.
- Condense a file that a change would push over a ceiling: cut repetition, dated notes and spare examples. Every behavioral rule keeps its meaning. If the rules can't fit, don't drop one; check in.
- Delete only after the check-in in SKILL.md and a yes: snapshot, remove the file and its index line, log `delete`.

## Retention

- Snapshots: keep every snapshot under 90 days old and the newest 200 overall, whichever keeps more. Always keep the newest snapshot of each rule still retired; it doesn't count toward the 200. On each save, if `history/` holds more than 200 snapshots, delete the oldest ones outside both limits. Ages come from the file name stamp.
- Hard ceiling: `history/` stays under 5 MiB (`du -sk history` ≤ 5120). Over it, delete the oldest snapshots regardless of age, except the newest snapshot of each rule still retired.
- `CHANGELOG.md`: trim to the newest 500 lines, keeping `retire` lines for rules still retired.

## Git mode

On only when the memory root is the top level of its own git repo (`git -C <root> rev-parse --show-toplevel` prints the root). If the root sits inside another repo, git mode is off; never commit there. Setup creates it only with the user's consent, which authorizes local commits.

- After each logical change, in the root: `git add -A -- . && git commit -q -m "<changelog line>" -- .`. Use the repo's signing config as is; never pass `--no-gpg-sign` or override `commit.gpgsign`. If the commit fails, keep the files, tell the user, and don't retry with signing off.
- Never push, add or change a remote, amend, rebase, reset or otherwise rewrite history. An undo is a new commit.
- Snapshots, the changelog and their retention work the same. Git history is kept in full; prune only `history/`.
