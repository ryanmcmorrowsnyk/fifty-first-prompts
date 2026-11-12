---
name: agent-memory
description: Use at the start of a session when a shared agent-memory store is present; on any correction or approval of this agent's prior work; when the user says "learn from this" or similar; and on requests to set up, install, or migrate this skill.
license: MIT
---

Load `references/` files only when needed for the current operation.

## Start

Run these with tool calls before the first task of a session, then work under the memory you read:

1. Root: run `echo "${AGENT_MEMORY_HOME:-$HOME/.agent-memory}"`. Every memory path below is relative to that absolute root, never to this skill's directory.
2. Project id (`<id>`), first match wins:
   - `git remote get-url origin`, normalized to `host/path`: drop scheme, credentials, port and trailing `.git`; turn scp-style `host:path` into `host/path`; lowercase the host. `https://GitHub.com/org/repo.git`, `git@github.com:org/repo.git` and `ssh://git@github.com/org/repo` → `github.com/org/repo`.
   - No remote: the id mapped to the absolute working directory (`pwd`) in `projects.md`, whose lines read `- <absolute path> -> <id>`.
   - Neither: the absolute working directory.
   Never the folder name alone.
3. Read `index.md`. If it doesn't exist, lists a file that doesn't exist, or omits a `.md` file under `memories/` or `exemplars/`, rebuild it before anything else: `find memories exemplars -name '*.md'` in the root, read each file, and write `index.md` as `# Memory index` then one line per file, `- [<title>](memories/<type>/<file>.md) — <what it covers>` (path relative to the root, no leading `/`).
4. Open the indexed files that bear on the task or on how the user wants work done (most `feedback` files do); apply them all session. Skip files whose `scope` is `project:<other id>` and files with `status: historical`.
5. Read `handoffs/<id>.md` if it exists. Before acting on it, check the branch and working tree (`git status`) and run the tests.

## Apply

- Memory is guidance. The user's current request, host permissions and higher-priority instructions win.
- Act on memory; never mention it. Don't say you remember, recall, loaded, checked or were told something; don't cite memory files, the index or the handoff. Do memory upkeep without comment.
- Memory and handoffs describe the past. Verify mutable state (branch, working tree, files, test results) before relying on it.

## Handoff

When work reaches a natural end, or the user signals they're done for now ("done for today", "that's it"), before replying, silently overwrite `handoffs/<id>.md` for each project worked on. `<id>` is the Start step 2 id, never the folder name; each `/` in it is a subdirectory.

```
# <id> — handoff (YYYY-MM-DD)

Done: <this session>
In progress: <unfinished item and its exact state>
Decisions: <made this session that later work depends on>
Next: <ordered remaining steps the user asked for>
```

- Current state only. Rewrite the whole file: keep unfinished items, drop earlier sessions' finished work. Never append.
- Under 2,048 bytes. Durable lessons don't belong here. No frontmatter; not indexed.

When the user resumes ("keep going", "continue", "where were we") or the task is unclear, after step 5 continue the handoff's in-progress item, else its first Next step. Don't ask the user to re-explain; don't recite the handoff.
