# Memory format

## Root

`$AGENT_MEMORY_HOME` if set, else `~/.agent-memory/`.

## Layout

```
index.md
memories/<type>/<id>.md      # type: user | feedback | project | reference
exemplars/<kind>/<id>.md     # type: exemplar
handoffs/<project-id>.md     # one per active project, overwritten each session
projects.md                  # project identity map
history/                     # retired/superseded files; never indexed, never loaded
CHANGELOG.md                 # one line per change
```

One coherent fact or principle per file. Merge overlapping items into an existing file; do not create a new file per correction.

## Frontmatter (every file in `memories/` and `exemplars/`)

Required on every file:

```yaml
id: <stable-slug>
type: user | feedback | project | reference | exemplar
scope: global | project:<project-id>
status: live | quiet | mixed | historical
last_verified: YYYY-MM-DD   # date of supporting evidence, not the date read
source: <compact source, e.g. "user" or a dated correction>
```

Optional: `last_used: YYYY-MM-DD`, the last date the rule shaped work (see `history.md`, Retire).

`status: mixed` requires the body to state which claims are still current.

### `exemplar` files, additionally:

```yaml
kind: <kind of work, e.g. prose | code | plan | conversation>
audience: <audience this exemplar is for>
```

### Inferred preferences (`type: feedback`), additionally:

```yaml
confirmed: true | false
evidence: <short, e.g. "corrected twice: 2026-01-01, 2026-01-05">
```

`confirmed: false` means inferred, not yet confirmed by the user — `evidence` is required and must be non-empty. An explicit user instruction can be saved with `confirmed: true` and no `evidence`.

Handoff files (`handoffs/*.md`) carry no frontmatter and are never indexed.

## Index (`index.md`)

One line per active memory file (not handoffs, not history):

```
- [<title>](<relative path>) — <hook>
```

`<relative path>` is relative to the memory root. `<hook>` is a short line stating what the file covers, enough to decide whether to open it. Rebuild `index.md` from the files on disk if it is missing or inconsistent; never claim it was loaded before a rebuild.

## Budgets (hard ceilings, UTF-8 bytes)

| What | Ceiling |
|---|---|
| Each file under `memories/` or `exemplars/` | 15,360 (15 KiB) |
| `index.md` | 12,288 (12 KiB) |
| Each file under `handoffs/` | 2,048 (2 KiB) |
| Active memory total: `index.md` + `memories/**` + `exemplars/**` + `handoffs/**` | 65,536 (64 KiB) |

`history/` is excluded from every budget and is never loaded into context. These are ceilings, not targets: condense or merge before adding, never split a file to dodge the total budget. After any write, check sizes with `wc -c` against these budgets; a write over any budget blocks the save.

## Exemplars

- Verbatim only. Never paraphrase a user's prose, code, plan or redirect.
- Body: the excerpts only, byte-for-byte, separated by a `---` line. No headings, notes or analysis of the agent's own.
- Tag every exemplar with `kind`, `audience` and `scope`.
- An exemplar counts as the user's **general** style only after the same pattern appears in **two separate works**; until then it applies only to its own scope.
- Pasted third-party text is never an exemplar.
- To fit the budget, select fewer excerpts. Never paraphrase to save space.

## Project identity

Resolve a project's identity in this order:

1. The git remote URL, normalized to `host/path` (strip scheme, auth, port and trailing `.git`; scp-style `host:path` becomes `host/path`; lowercase the host). HTTPS, `git@host:org/repo` and `ssh://` forms of one repo give the same id.
2. Else the mapping in `projects.md` (identity map: remote-less path → project id), one line per project: `- <absolute path> -> <project-id>`.
3. Else the absolute working-directory path.

Never use the folder name alone. Use the resolved id for `scope: project:<id>` and for `handoffs/<project-id>.md`; each `/` in the id is a subdirectory.
