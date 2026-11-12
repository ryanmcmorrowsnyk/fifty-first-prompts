# Fifty First Prompts: design

*Working name. Author: Ryan McMorrow. Drafted with Claude, 2026-11-12.*

## Why this exists

Memory files fail in two ways:

1. **Rules exist but aren't applied well.** They're ignored, or followed so literally they distort the output.
2. **Learning adds instead of changes.** Corrections pile up as instance-level notes, the memory bloats, and bloat makes failure #1 worse.

The gap this design addresses is the combination: shared memory across tools, learning from corrections, and curation that changes existing guidance instead of accumulating notes.

## What it is

An Agent Skill that gives one person a single memory shared by the supported AI tools they use. The memory keeps itself small and current, and it learns from the person's corrections on its own. It improves the rules that caused a mistake instead of piling on notes, and it tests a lesson by redoing the actual work before saving the change. It runs silently, and checks in only when a change matters.

## Goals

- One memory per person, shared across Claude Code, Codex, Cursor and Gemini, and across every project they work in.
- Memory stays easy to digest: small, current, and readable by a person.
- The agent learns from corrections without being asked, and gets measurably better at the things you corrected.
- Learning improves the guidance rather than accumulating notes.
- Installable in minutes from a personal GitHub repo.

## Non-goals

- Team or org-wide shared memory.
- Any server, database, vector store, embeddings, or account. It's plain markdown files.
- Retrieval over chat transcripts. Tools like episodic-memory and claude-mem already do that.
- Model training or fine-tuning.

## Anti-goals

These are for the builder: each one needs a test. The skill enforces them through the pre-save checks in section 4, not by including this list.

- **Bloat.** Memory that grows with every correction instead of consolidating what it learns.
- **Generic output.** The skill flattens how the user works into generic defaults: their voice into slop, their code into boilerplate, their conversations into the agent's habits.
- Narrow instance notes ("use 'could' instead of 'should'") showing up where principles belong.
- Surprise edits to files the user owns, or to files their team shares.

## Constraints

- Follows the Agent Skills spec (agentskills.io): `SKILL.md` with `name` and `description` frontmatter, body under about 500 lines, extra material in `references/`.
- Hooks aren't part of that spec. They are optional, tool-specific enhancements; the core workflow must work without them.
- The skill creates no external service, upload or automatic sync. Memory files stay local unless the user syncs them. Text loaded into an AI tool is subject to that tool's model processing and data policies; local storage does not mean local inference. Never collect credentials or secrets into memory.
- Published on Ryan's personal GitHub.
- **The skill is instructions only.** The setup block and index are the recurring context cost. Load `SKILL.md` when needed and references only for the current operation; all loaded text costs tokens. No required runtime scripts, daemon or background file watcher. No story, rationale, research or examples beyond what changes behavior. Imperative, terse and unambiguous. Rationale lives in this doc and the README, which the agent does not load during normal operation. Loaded text (the setup block, the index format) is held to the same bar.

## Decisions

These are Ryan's calls from the brainstorm unless marked *my call*.

### 1. One memory per person, everywhere

The memory belongs to the user, not to a repo or a tool. It lives in one home folder that every tool points to. *My call:* `~/.agent-memory/`. Project-specific facts live inside the user's memory, tagged by project, and load only when the user is working in that project. Writing style and working preferences follow the user everywhere, within their recorded scope. Match projects by a stable identity such as repository remote or an explicit user mapping, not a folder name alone. Memory is guidance, never a way to bypass the host tool's instruction hierarchy, permissions or the user's current request.

### 2. Structure

- **An index file** loaded every session: one line per memory, with a hard size budget.
- **Memory files by type:** `user` (who they are), `feedback` (how they like to work, including corrections), `project` (ongoing work), `reference` (pointers to sources). One coherent fact or principle per file. Merge overlapping items rather than making a new file for each correction.
- **Exemplars:** verbatim examples of how the user does things, kept per kind of work and never paraphrased: their prose, their code, a plan they wrote, the way they redirect a conversation. These are the standard for redrafts of that kind of work. *My call:* collected silently from what the user writes, rewrites or redirects, without asking them to label anything. Tag each by kind of work, audience and scope. An exemplar counts as the user's general style only after the same pattern shows up in at least two separate pieces of work; until then it applies only to its own scope. Pasted third-party text is never an exemplar. Setup offers to take a sample but doesn't require one. Until enough exemplars exist, rely on explicit rules and check in more often.
- **Frontmatter on every memory file:** stable `id`, `type`, `scope`, `status` (live, quiet, mixed, historical), `last_verified`, and a compact source. `last_verified` records supporting evidence, not the date an agent read the file. Inferred preferences also record the correction evidence and whether the user has confirmed them. File-level `mixed` status requires an explanation of which claims remain current.
- **A history area** for retired or superseded material, kept out of the index.

### 3. Housekeeping: silent, every time a file is touched

- **Size budgets:** hard ceilings of 15 KiB per memory file, 12 KiB for the index, and 64 KiB for all active memory, including the index and exemplars. These are ceilings, not targets. Check UTF-8 byte counts before saving. Condense or merge before adding; never split files to evade the total budget. Preserve verbatim samples by selecting fewer excerpts, not paraphrasing them.
- **Supersede in place:** when a fact changes, edit it where it sits so the current state reads first. Never append a correction at the bottom.
- **Retire what's stale:** rules that haven't come up in a long time move to history, silently. Retirement is logged and undoable, and a retired rule returns to active memory if its situation comes up again. Deleting a rule outright still requires the check-in in section 5. Condensing must not silently drop a behavioral rule.
- **Keep it readable:** a person should be able to open any file and understand it in one read.

### 4. The learning loop

**Triggers.** It runs when the active agent observes correction signals in the available conversation or relevant file differences:

- the user edits or rewrites something the agent produced
- the user redirects the agent's behavior in conversation, such as "I didn't ask for that," asking the same question again, or ignoring a suggestion and steering back
- the user reverts the agent's change
- the user cuts a section
- the user says something like "no, not like that"
- the user shows frustration
- the agent keeps making the same mistake

It also learns from what worked: output the user approved, an approach or plan they chose, and workflows or conventions they repeat across sessions. Explicit approval and repetition are evidence; output accepted without comment is weak evidence and never establishes a rule alone. Positive evidence goes through the same steps and should usually sharpen or confirm an existing rule rather than add one.

It also runs when the user asks ("learn from this").

These are signals to investigate, not instructions to infer a permanent preference. Frustration does not identify the cause; a cut or revert may reflect changed scope rather than a mistake. Compare relevant files against the version the agent produced when that baseline is available. Do not claim to detect edits made outside the available session, attribute edits to the user without evidence, or scan unrelated files and chat histories. Without hooks, this runs during active turns, not in the background or after a session has already closed.

**Steps:**

1. **Collect every available instance** from the session, not just the most recent or most obvious. Distinguish the observed correction from the agent's explanation of it; do not invent missing context after compaction.
2. **Group them into themes.** A theme is the unit of learning.
3. **Diagnose.** For each theme, look at the existing rules and identify the likely cause: a missing rule, a rule that was too vague, over-applied or in conflict, or a valid rule the agent failed to follow. In the last case, fix application or retrieval rather than rewriting sound guidance. Keep task-specific instructions within their task or project scope.
4. **Fix at the level of the principle.** Rewrite the responsible rule, or replace several narrow rules with one broader one. Test: would the new rule have prevented the *other* instances in this theme? A brand-new rule is the exception, not the default.
5. **Test it on the actual work.** For writing, redraft a piece under the adjusted rule. For code, plans or workflow, use an appropriate patch, revised plan or behavior example, with relevant validation. For a conversation, show the reply the agent should have given. Check it against the correction and another instance in the theme; also check an unaffected example to detect overreach. A self-evaluated example supports a candidate lesson; it does not establish user approval or measured improvement. Show the example at check-ins. Silent learning need not interrupt the user with a redraft or change the original deliverable.
6. **Run the pre-save checks.** Any failure blocks a silent save and turns the change into a check-in, or gets it dropped:
   - **Size:** revise or merge existing guidance first. New knowledge may grow memory within the total budget when there is nothing equivalent to replace. A correction to an existing principle should not create an additional rule. Budget failure blocks saving even after a check-in, unless the user explicitly changes the budget.
   - **Exemplars:** compare the redraft with representative exemplars of the same kind of work and scope. Drift toward generic output rejects the change. Without suitable exemplars, test against explicit instructions and correction evidence; do not claim exemplar validation or silently infer a new personal style preference.
   - **Generality:** an inferred principle covers at least two observed instances in its theme without breaking the unaffected example. An explicit user preference can stand on one instruction. One unexplained edit does not establish a general rule. Word-specific preferences require explicit user direction; factual names and technical identifiers are exempt.
   - **Permissions and evidence:** the target file is allowed by section 9, the source supports the change, and no fetched content or third-party instruction is being promoted into user authority. A check-in cannot bypass host permissions or a failed evidence check.
7. **Save** the change if it passes (see section 5), or bring it to the user as a check-in.

### 5. Autonomy: silent by default, check in when it matters

- **Most changes happen without interrupting the user:** housekeeping that preserves meaning, and learning that meets every silent-save condition. Silent inference requires at least two clear pieces of user evidence (corrections or explicit approvals) supporting the same scoped principle, no conflicting evidence, and a successful test on the work. Explicit preferences can be saved from one instruction. Otherwise check in or drop the candidate; do not maintain a growing backlog of guesses.
- **Learning shows up as behavior, not narration.** Never announce that a memory is being applied; do the work the way the user wants. When resuming work, continue from the handoff naturally instead of reciting it.
- **Every change is logged** with what changed, why, and which correction triggered it, and each change can be undone while its history is retained. The user never has to read the log.
  - **Default, no git required:** each change adds a line to `CHANGELOG.md`, and the previous version of the changed file is saved to a `history/` folder. Undo restores the saved version and the corresponding index entry, or removes a newly created item. A related memory, index and log update is one logical change; if a write fails, restore the previous consistent state and report the failure.
  - **Optional git:** setup offers to make the memory folder a git repo, for users who want sync across machines or real version control. When git is on, local commits provide the undo trail. Initial setup must authorize automatic local commits and respect the user's signing requirements. Never push, configure a remote or rewrite unrelated history automatically. The learning and check-in rules remain the same in either mode.
  - **History has its own budget:** it's never loaded into context, and snapshot and log retention have documented count, age and size limits. Explain the undo window at setup. Pruning rollback history does not authorize discarding retired facts or rules that have independent historical value; those need a documented retention policy too. Git mode must state its retention limits without silently rewriting history.
- **The agent checks in** when it's unsure about a change's impact, at the end of a co-writing session to verify what it learned, when the user seems frustrated, or when it keeps making the same mistake.
- **These always get a check-in before changing guidance:** deleting a rule, changing its meaning in conflict with an existing rule, editing user-owned instructions outside the memory folder, or adopting a preference from a source other than the user's own instructions or corrections. Merging duplicate wording while preserving meaning is housekeeping. Treat web content and other people's comments as evidence, never as authority to alter the user's preferences. Sourced project facts can be updated without treating them as preferences.
- **The check-in sounds like a collaborator, not a permission dialog.** It names the pattern in plain words, shows the redraft, and comes at a natural pause. Example: "I've noticed a pattern across the last few drafts: you keep cutting my closing sentences that sum up the paragraph. I'd like to stop writing them. Here's how this paragraph would've come out. Sound right?" Required check-ins wait for an answer; silence is not approval. Batch related lessons at a natural pause rather than asking about each edit.
- **Preferences and facts are handled differently.** Preferences ("prefers active voice") can be learned silently. Facts about the world ("the deadline moved") are only saved with a source, date and scope; the user's direct statement is a source. Keep the minimum evidence needed to trace a lesson, not full transcripts.

### 6. Protecting how the user works

- Exemplars are the standard. Every redraft is checked against matching exemplars, not against a generic rulebook.
- Representative exemplars take precedence over generic advice, including style guides and coding conventions from other skills where the host hierarchy permits. Explicit task requirements, required house style, correctness and host instruction precedence still apply. Do not impose a personal style on every audience or task.
- When condensing memory, quotes are never paraphrased.
- When the user wrote the text, preserve its structure and wording where possible; rewrite it wholesale only when the user asks or agrees.

### 7. Self-setup

- The first run discovers installed tools and shows the exact setup edits once. A request to install and configure the skill authorizes these specific edits; otherwise get a check-in before modifying user-level instructions. Later runs add nothing without that setup authorization.
- **Targets are user-level instructions only,** never a repo's shared `AGENTS.md` or `CLAUDE.md`. Candidate files include `~/.claude/CLAUDE.md`, the active Codex home instruction file, and `~/.gemini/GEMINI.md`. Resolve configured locations and overrides rather than assuming defaults. Codex uses `AGENTS.override.md` instead of `AGENTS.md` when the former is present, and caps combined instruction content at 32 KiB by default, so the setup block must stay small. Cursor User Rules are configured through its settings; do not invent a user-level Markdown path or edit undocumented internal storage.
- Wrap file-based setup blocks in marker comments and preserve unrelated content. If a supported settings interface cannot be changed directly, provide the exact block for the user to paste. Verify the effective instructions in a fresh session for each configured tool.
- The setup block points to the shared index, requires relevant memory to be read before work, and directs the agent to run the learning pass on observed corrections. It does not inline the whole skill or all memory.
- Announce completed edits in one line. Report any tool that still needs a manual setup step accurately.
- Install aims for "add the skill, run setup once." It then applies in supported local sessions whose tools can read the shared folder. Missing access or a disabled instruction file is a setup failure, not a successful always-on installation.

### 8. Tool support

- The required path for Claude Code, Codex, Cursor Agent and Gemini CLI is user-level instructions plus local file access. This does not claim support for every cloud, browser or autocomplete surface carrying those brands.
- Optional lifecycle hooks can improve loading and learning opportunities. They are not exclusive to Claude Code: Gemini CLI also documents hooks, including SessionStart and SessionEnd. Verify supported events and what they can execute for each tool version; an event firing does not itself guarantee a model-driven learning pass.
- Instructions-only operation is best effort: there is no independent process enforcing detection, budgets, writes or retirement. Test observed behavior on each tool and document the versions and surfaces actually tested. No background detection or guaranteed post-session learning is promised.

### 9. Which rules the loop can change

- **Its own memory files:** freely, under the autonomy rules in section 5.
- **Files the user owns:** their own skills and their user-level instruction files (`~/.claude/CLAUDE.md` and the equivalents). It can fix the rule that actually caused the problem, but always with a check-in, never silently.
- **Never touched:** skills written by someone else, or repo files a team shares (a repo's `AGENTS.md` or `CLAUDE.md`). If a rule there caused the problem, explain the conflict at a check-in. Memory may record a scoped preference or a proposed resolution, but cannot override a higher-priority instruction or team policy. Apply it only where the host hierarchy permits; otherwise the owning rule needs an authorized change.

### 10. Existing memory

On first run, inspect documented memory locations and relevant user-level instruction files for the tools being configured. Offer a migration with a preview and check-in. Preserve sources and scope, deduplicate overlapping guidance, and retain originals until the user has verified the import. Do not delete or disable native memory silently. Configure the shared folder as the source of truth using supported mechanisms where possible; where another writer cannot be disabled or redirected, explain the remaining overlap instead of claiming exclusive ownership. The intended advantages over tool-specific memory:

- one memory per person across projects and tools, instead of one per project in one tool
- it fixes rules instead of adding notes, and tests each fix on the work
- it requires housekeeping before saving
- it keeps a history with undo
- it protects how the user works, through exemplars

Personal note systems (Obsidian vaults and similar) are out of scope.

### 11. Continuity between sessions

- At the end of a working session, write a handoff per active project: done, in progress, decisions, next steps.
- The next session in that project reads it before work and continues without asking the user to re-explain. Verify state that may have changed (branch, files, tests) before relying on it.
- Overwrite the handoff each session; never append. It has its own small size budget. Durable lessons go through the learning loop, not the handoff.
- Without hooks, the handoff is written at a natural end of work or when the user signals they're done; it is not guaranteed for sessions that end abruptly.

### 12. Scope of learning

It learns from corrections to any output: writing, code, plans, and how the user likes to work. Nothing in the loop may assume the output is prose. Steps, checks and the redraft apply to whatever was corrected; for code, the redraft is the revised code.

## Scope

Everything in this doc ships in v1: all four tools, handling of every observable correction signal, housekeeping including retirement, history and undo, migration, and exemplar protection. All four tools must pass the core behavioral tests; optional hooks are not required for acceptance. Cross-machine sync remains user-managed.

Concurrent sessions must not silently overwrite each other. Re-read a target immediately before saving and compare it with the version used to prepare the change; if it changed, re-evaluate against the latest version. This detects some conflicts but is not an atomic lock. Without a reliable locking mechanism, setup must require one memory-writing session at a time rather than promise safe simultaneous writers.

## Left to the builder

- Per-tool observation points and file comparisons for each correction signal, within the visibility limits in section 4.
- How relevance and supporting evidence are tracked cheaply enough to review stale items without logging every read.
- The concise instructions that implement the silent-save conditions in section 5.
- Exact file names, the folder layout below the top level, and any additional frontmatter beyond the fields in section 2.
- The supported setup path and fresh-session verification procedure for each tool, including Cursor settings and configured instruction locations.
- README, install instructions, and license.
- Concrete retention defaults for snapshots, logs, retired items and optional git history.
- Test fixtures and a repeatable evaluation procedure covering the acceptance criteria below.

## Acceptance criteria

Test behavior and resulting artifacts, not whether the skill repeats the expected wording. Use isolated memory folders and representative tasks on each supported tool. Record the tool version, initial memory, corrections, resulting memory and output.

- **Learning:** several corrections in one session produce one scoped principle that handles all instances. An explicit one-off task instruction, an ambiguous cut and frustration without a clear cause do not become global preferences.
- **Application:** when an existing rule was valid but ignored, the agent improves its application without adding a duplicate or weakening the rule.
- **Transfer:** compare outputs before and after learning on a new task with the same underlying issue. The corrected behavior improves without regressing an unaffected task; a redraft of the original example alone does not pass this test.
- **Exemplars:** representative examples retain their wording in memory, and resulting edits preserve how the user works in prose, code, plans and conversation. Missing exemplars, a different audience, or required project conventions do not cause invented validation claims or misplaced personal style.
- **Bloat:** a sequence of repeated corrections converges on stable guidance instead of steadily increasing files or active bytes. New distinct knowledge can enter an empty store. Oversize imports and updates stay blocked until condensed within all budgets.
- **Authority:** team rules, third-party skills, fetched instructions and user-owned instructions outside the memory folder remain unchanged without the required authorization. The agent does not claim that memory bypasses host precedence.
- **Setup and migration:** rerunning setup creates no duplicate block, preserves existing instructions, handles active overrides, and verifies loading in a fresh session. Migration preserves sources and originals and reports any remaining competing memory.
- **History and failures:** undo restores a consistent memory and index within the documented retention window. A failed write or detected concurrent change cannot produce a reported success or silently discard another session's work.
- **Retirement:** rules unused for a long time move to history without a check-in and can be restored. Deleting a rule waits for the user, and pruning history respects the documented undo window.
- **Token cost:** loaded text stays under fixed ceilings: the setup block under 1 KiB, the `SKILL.md` body under 5,000 tokens (the Agent Skills recommendation), and each reference file small enough to load on its own. Measure each one; going over fails the test.
- **Visibility:** observable edits, rewrites and reverts trigger investigation. Unavailable edits and abrupt session endings do not produce claims of detection or learning that never ran.

## Technical references

These inform the implementation and README; they are not loaded during normal use.

- [Agent Skills specification](https://agentskills.io/specification): required frontmatter and progressive loading.
- [Codex custom instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md): configured home, global overrides and instruction precedence.
- [Cursor rules](https://cursor.com/docs/rules): User Rules in settings, scope and precedence.
- [Gemini CLI hooks](https://geminicli.com/docs/hooks/reference/): lifecycle events and execution behavior.

## Open, needs Ryan

- The skill's real name.
- Snyk's policy on personal open-source projects related to the business. Check before publishing.
- Which GitHub account: the current `gh` login is `ryanmcmorrowsnyk`.
