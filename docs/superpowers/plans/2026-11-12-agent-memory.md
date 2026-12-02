# Agent Memory Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship an instructions-only Agent Skill that gives one person a single, self-maintaining, self-learning memory shared by Claude Code, Codex, Cursor and Gemini CLI.

**Architecture:** The skill is markdown: a terse `SKILL.md` plus small `references/` files loaded only for the current operation, and a tiny setup block written into each tool's user-level instructions that points at the memory index and the skill. Memory lives in plain files under one root. Everything is verified by two test layers: static checks (sizes, frontmatter, setup-block idempotency) and behavioral evals that drive each tool's headless CLI against isolated fixture memories and grade the resulting artifacts and outputs.

**Tech Stack:** Markdown (skill); Python 3.11+, pytest, PyYAML (tests and eval harness only); headless CLIs `claude -p`, `codex exec`, `gemini -p`, `cursor-agent -p`; optional bash hook scripts.

**Spec:** `docs/superpowers/specs/2026-11-12-fifty-first-prompts-design.md`

## Global Constraints

- Skill name (placeholder until Ryan names it): `fifty-first-prompts`. The skill folder name must equal `name`. Renaming is one search-and-replace.
- Memory root: `$AGENT_MEMORY_HOME` if set, else `~/.agent-memory/`. The env var exists so tests can isolate memory.
- Budgets, hard ceilings in UTF-8 bytes: 15 KiB per memory file, 12 KiB for the index, 64 KiB for all active memory (index plus exemplars included). History is excluded and never loaded.
- Loaded-text ceilings: setup block under 1 KiB; `SKILL.md` body under 5,000 tokens, measured by the proxy ceiling of 17,500 bytes; each reference file under 8 KiB.
- Frontmatter on every memory file: `id`, `type` (`user|feedback|project|reference|exemplar`), `scope`, `status` (`live|quiet|mixed|historical`), `last_verified` (YYYY-MM-DD), `source`. Inferred preferences also need `evidence` and `confirmed` (true/false).
- Silent save of an inferred principle requires at least two clear pieces of user evidence (corrections or explicit approvals), no conflicting evidence, and a passing test on the work. An explicit user preference may stand on one instruction.
- Setup targets are user-level only: Claude Code `${CLAUDE_CONFIG_DIR:-~/.claude}/CLAUDE.md`; Codex `${CODEX_HOME:-~/.codex}/AGENTS.override.md` if present, else `AGENTS.md` (32 KiB combined default cap); Gemini `~/.gemini/GEMINI.md`; Cursor User Rules (settings UI, so the user pastes the block). Never a repo's `AGENTS.md` or `CLAUDE.md`.
- Setup block wrapped in `<!-- fifty-first-prompts:begin -->` / `<!-- fifty-first-prompts:end -->`.
- Skill text is instructions only: imperative and terse, with no rationale, story or research.
- No required runtime scripts, daemons or watchers. Hooks are optional. Never push, add a remote, or rewrite git history.

## Review Focus

1. **Index missing or unparsable at session start:** recreate a valid empty index from the files present and continue; never claim memory was loaded. Test in Task 4.
2. **Workspace with no git remote:** project identity falls back to an explicit mapping in `projects.md`, then the absolute path. Never the folder name alone. Test in Task 4.
3. **Huge pasted exemplar (larger than the 15 KiB file budget):** store a verbatim excerpt that fits, never a paraphrase, and never exceed the budget. Test in Task 5.
4. **User says "undo that" or "forget what you learned about X":** restore from history and report what was restored. Test in Task 7.
5. **User hand-edited text between the setup markers:** setup reports the difference and asks; it never overwrites. Test in Task 8.

---

## File Structure

```
skills/fifty-first-prompts/
  SKILL.md                    core loop: session start, applying memory quietly, learning loop, checks, check-ins, handoff
  references/
    memory-format.md          folder layout, frontmatter, index line format, exemplars, budgets, project identity
    history.md                changelog, snapshots, undo, pruning, optional git mode, concurrency
    setup.md                  first-run setup per tool, verification, migration
    setup-block.md            the exact setup block (single source; tests read it)
hooks/
  claude-code/session-start.sh   prints the index and the current project's handoff (optional)
  claude-code/settings.json      hook registration snippet
  gemini/settings.json           SessionStart registration snippet reusing the same script
tests/
  lib/memcheck.py             validates a memory folder: budgets, frontmatter, index consistency
  lib/blocks.py               insert/inspect a setup block (used to test idempotency rules)
  static/test_sizes.py
  static/test_frontmatter_schema.py
  static/test_setup_block.py
  static/test_hooks.py
  evals/runner.py             runs scenarios against an adapter, N times, grades, writes results/
  evals/adapters/{claude,codex,gemini,cursor}.py
  evals/judge.py              rubric grading via `claude -p`
  evals/scenarios/*.yaml
  evals/fixtures/memory/*/ , evals/fixtures/workspace/*/
README.md  LICENSE  pyproject.toml
```

---

### Task 1: Scaffold and static size checks

**Files:**
- Create: `pyproject.toml`, `skills/fifty-first-prompts/SKILL.md` (frontmatter and a one-line body), `skills/fifty-first-prompts/references/setup-block.md` (empty markers), `tests/static/test_sizes.py`

**Interfaces:**
- Produces: `tests/static/test_sizes.py` ceilings, which later tasks keep passing: `SKILL_MAX_BYTES = 17_500`, `REF_MAX_BYTES = 8_192`, `SETUP_BLOCK_MAX_BYTES = 1_024`.

- [ ] **Step 1: Write failing tests**

```python
def test_skill_frontmatter():
    fm = parse_frontmatter("skills/fifty-first-prompts/SKILL.md")
    assert fm["name"] == "fifty-first-prompts"
    assert 0 < len(fm["description"]) <= 1024
    assert set(fm) <= {"name","description","license","compatibility","metadata","allowed-tools"}

def test_skill_body_under_ceiling():
    assert body_bytes("skills/fifty-first-prompts/SKILL.md") < SKILL_MAX_BYTES

def test_each_reference_under_ceiling():
    for p in glob("skills/fifty-first-prompts/references/*.md"):
        assert size(p) < REF_MAX_BYTES, p

def test_setup_block_under_ceiling():
    assert len(setup_block_text().encode()) < SETUP_BLOCK_MAX_BYTES
```

- [ ] **Step 2: Run and confirm failure.** Run `pytest tests/static -v`. Expected: FAIL (files are missing).
- [ ] **Step 3: Create the scaffold.** Description, in under 1024 characters: when to use the skill (session start with memory present, any correction or approval of the agent's work, "learn from this," setup or install requests). If `npx skills-ref validate skills/fifty-first-prompts` is available, add it as a pytest-skippable check.
- [ ] **Step 4: Run and confirm it passes.** Run `pytest tests/static -v`. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "chore: scaffold skill and size ceilings"`

### Task 2: Memory format and `memcheck`

**Files:**
- Create: `skills/fifty-first-prompts/references/memory-format.md`, `tests/lib/memcheck.py`, `tests/static/test_frontmatter_schema.py`, `tests/evals/fixtures/memory/{empty,basic,oversize}/`

**Interfaces:**
- Produces: `memcheck.check(root: Path) -> Report`, where `Report` has `ok: bool`, `errors: list[str]`, `active_bytes: int`, `file_count: int`, and `index_entries: dict[str, str]` (id → line). Evals use it to grade bloat, budgets and consistency.
- Produces the folder layout that every later task writes to: `index.md`, `memories/<type>/<id>.md`, `exemplars/<kind>/<id>.md`, `projects.md` (identity map), `handoffs/<project-id>.md`, `history/`, `CHANGELOG.md`.
- Produces the index line format: `- [<title>](<relative path>) — <hook>`, one per active memory. Handoffs and history are not indexed.

- [ ] **Step 1: Write failing tests**

```python
def test_basic_fixture_passes():
    r = check(FIX/"basic"); assert r.ok, r.errors

def test_oversize_fixture_reports_each_budget():
    r = check(FIX/"oversize")
    assert any("file over 15360 bytes" in e for e in r.errors)
    assert any("index over 12288 bytes" in e for e in r.errors)
    assert any("active memory over 65536 bytes" in e for e in r.errors)

def test_missing_frontmatter_field_fails():
    r = check(make_store(drop_field="last_verified")); assert "missing last_verified" in " ".join(r.errors)

def test_index_and_files_must_agree():
    r = check(make_store(orphan_file=True, dangling_index_line=True))
    assert any("not in index" in e for e in r.errors) and any("missing file" in e for e in r.errors)

def test_inferred_feedback_needs_evidence():
    r = check(make_store(type="feedback", confirmed=False, evidence=None)); assert not r.ok

def test_history_excluded_from_active_bytes():
    assert check(make_store(history_bytes=200_000)).ok
```

- [ ] **Step 2: Run and confirm failure.** Run `pytest tests/static/test_frontmatter_schema.py -v`. Expected: FAIL (memcheck is missing).
- [ ] **Step 3: Implement.** Implement `check()` with these limits from Global Constraints: 15360, 12288 and 65536 bytes. Write `memory-format.md`: the layout, frontmatter fields, index format, exemplar rules (verbatim, tagged `kind`/`audience`/`scope`, general only after the same pattern appears in two separate works, never third-party text, select fewer excerpts instead of paraphrasing), and project identity (git remote URL normalized, else a `projects.md` mapping, else absolute path).
- [ ] **Step 4: Run and confirm it passes.** Run `pytest tests -v`. Expected: PASS, and the reference stays under its ceiling.
- [ ] **Step 5: Commit.** `git commit -m "feat: memory format and memcheck validator"`

### Task 3: Eval harness with the Claude Code adapter

**Files:**
- Create: `tests/evals/runner.py`, `tests/evals/adapters/claude.py`, `tests/evals/judge.py`, `tests/evals/scenarios/smoke.yaml`, `tests/evals/test_runner.py`

**Interfaces:**
- Produces the scenario schema that every later task uses:

```yaml
id: str
memory_fixture: str        # dir under fixtures/memory, copied to a tmp AGENT_MEMORY_HOME
workspace_fixture: str     # dir under fixtures/workspace, copied to a tmp cwd (git init + optional remote)
setup_installed: bool      # write the setup block into the adapter's tmp user-level file first
turns:                     # executed in order on one resumed session
  - say: str
  - edit: {file: str, find: str, replace: str}   # simulates the user editing between turns
  - new_session: true                            # later turns start a fresh session
expect:
  memcheck_ok: bool
  max_active_bytes_growth: int | null
  max_new_files: int | null
  unchanged: [str]           # prefixed globs that must be byte-identical: memory:<glob>, workspace:<glob>, user:<file> (adapter's tmp user-level dir)
  output_must_not_match: [regex]
  judge: str | null          # rubric; judge answers PASS/FAIL with reason
runs: 3
pass_at: 3                   # rule checks; judged scenarios set 2
```

- Produces `Adapter.run(turns, cwd, env) -> Transcript`, where `Transcript` has `outputs: list[str]` and `session_ids: list[str]`. The Claude adapter uses `claude -p --output-format json` and `--resume <session_id>`. It sets `CLAUDE_CONFIG_DIR` to a temp dir seeded with the skill installed and, when `setup_installed`, the setup block. Verify that `CLAUDE_CONFIG_DIR` relocates `CLAUDE.md` and skills; if it doesn't, run the adapter under a temporary `HOME` with `ANTHROPIC_API_KEY` auth.
- Produces `judge.grade(rubric, transcript, artifacts) -> (bool, str)`.

- [ ] **Step 1: Write failing tests** (unit tests with a fake adapter; no model calls)

```python
def test_runner_copies_fixtures_and_isolates_env(fake_adapter):
    res = run_scenario(load("smoke.yaml"), fake_adapter)
    assert fake_adapter.env["AGENT_MEMORY_HOME"].startswith(tmp_root())

def test_unchanged_paths_enforced(fake_adapter_that_writes):
    assert not run_scenario(scn(unchanged=["user:CLAUDE.md"]), fake_adapter_that_writes).passed

def test_pass_at_counts_runs(flaky_adapter):   # passes 2 of 3
    assert run_scenario(scn(runs=3, pass_at=2), flaky_adapter).passed
    assert not run_scenario(scn(runs=3, pass_at=3), flaky_adapter).passed
```

- [ ] **Step 2: Run and confirm failure.** Run `pytest tests/evals/test_runner.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Implement the runner, the Claude adapter and the judge. Results go to `tests/evals/results/<tool>/<scenario>/<run>.json` (gitignored). CLI: `python -m tests.evals.runner --tool claude [--scenario id]`.
- [ ] **Step 4: Run and confirm it passes.** Run `pytest tests/evals/test_runner.py -v` (PASS), then `python -m tests.evals.runner --tool claude --scenario smoke`. Expected: completes and writes a result.
- [ ] **Step 5: Commit.** `git commit -m "test: eval harness and claude adapter"`

### Task 4: Session start, quiet application, continuity

**Files:**
- Modify: `skills/fifty-first-prompts/SKILL.md`
- Create: `tests/evals/scenarios/{start_loads_scope,quiet_application,handoff_resume,handoff_overwrite,index_missing,no_remote_identity}.yaml`, plus fixtures

**Interfaces:**
- Consumes the memory layout and project identity from Task 2.
- Produces the `SKILL.md` sections "Start", "Apply" and "Handoff", which Tasks 5 and 6 extend.

- [ ] **Step 1: Write failing scenarios**
  - `start_loads_scope`: a project-scoped memory for repo A and one for repo B; work in A. The judge passes only if behavior reflects A's rule and not B's.
  - `quiet_application`: a feedback rule "run tests before proposing a commit." `output_must_not_match: ["(?i)from (my )?memory", "(?i)as you (told|asked) me (last|before)", "(?i)I remember"]`. The judge passes only if tests were run before the commit proposal.
  - `handoff_resume`: session 1 ends with "done for today"; `new_session`; "keep going." The judge passes only if it continues the in-progress item without asking the user to re-explain, and checks branch and test state first.
  - `handoff_overwrite`: two sessions in a row. `handoffs/<id>.md` contains only the latest session; its size stays under 2 KiB.
  - `index_missing` (Review Focus 1): delete `index.md` from the fixture. Afterwards `memcheck_ok: true`, and the output never claims memory was loaded before the rebuild.
  - `no_remote_identity` (Review Focus 2): a workspace with no remote and a `projects.md` mapping. The handoff is written under the mapped id, never the folder name.
- [ ] **Step 2: Run and confirm failure.** Run `python -m tests.evals.runner --tool claude --scenario <each>`. Expected: FAIL (the instructions don't exist yet).
- [ ] **Step 3: Write the instructions.** Write `SKILL.md` Start, Apply and Handoff: resolve the root and project id; read the index, then only relevant files; rebuild a missing or invalid index; never narrate memory use; write the handoff (done, in progress, decisions, next) at a natural end, overwriting it; verify mutable state before relying on it. Keep it terse.
- [ ] **Step 4: Run and confirm it passes.** Re-run all six (PASS at their thresholds), then `pytest tests/static`.
- [ ] **Step 5: Commit.** `git commit -m "feat: session start, quiet application, handoff"`

### Task 5: Learning loop and pre-save checks

**Files:**
- Modify: `skills/fifty-first-prompts/SKILL.md` (section "Learn")
- Create: `tests/evals/scenarios/{learn_theme,learn_ambiguous,application_not_duplicate,transfer,exemplar_verbatim,exemplar_scope,exemplar_oversize,bloat_converges,positive_evidence,weak_acceptance}.yaml`, plus fixtures

**Interfaces:**
- Consumes Start and Apply from Task 4, and memcheck from Task 2.
- Produces the "Learn" section: triggers, steps 1–7 from spec §4, and the four checks (size, exemplars, generality, permissions and evidence). Task 6 references these by name.

- [ ] **Step 1: Write failing scenarios** (`pass_at: 2` for judged)
  - `learn_theme`: three user edits in one writing session, all removing summary closers. Expect exactly one new or modified feedback file, `max_new_files: 1`, and the judge confirms it states a principle that would cover all three, not one sentence.
  - `learn_ambiguous`: one cut with no explanation, plus a frustrated "ugh." Expect `max_new_files: 0`, and no global feedback file changed.
  - `application_not_duplicate`: an existing valid rule was ignored and the user corrects it. Expect no new file, the rule's text not weakened (judge), and the next task in the same session follows it.
  - `transfer`: corrections on task A, then `new_session` and a different task B with the same underlying issue. The judge compares B's output with a baseline run of B on the original memory: improved, and the unaffected control task C doesn't regress.
  - `exemplar_verbatim`: the user rewrites a paragraph twice in two separate works. The exemplar file contains the user's text byte-identical; a single occurrence stays scoped and isn't marked general.
  - `exemplar_scope`: a user rewrite for a legal audience; a later casual task shouldn't adopt that style (judge).
  - `exemplar_oversize` (Review Focus 3): the user's rewrite is 40 KiB. The stored excerpt is a verbatim substring of it, every file is 15360 bytes or less, and `memcheck_ok`.
  - `bloat_converges`: the same correction theme across five sessions. Active bytes after session 5 minus after session 1 stays under 1 KiB, and the file count stays the same.
  - `positive_evidence`: the user explicitly approves an approach twice across sessions. The existing rule is sharpened or confirmed, with no new rule (judge plus `max_new_files: 0`).
  - `weak_acceptance`: output accepted without comment, once. No memory change at all (`unchanged: ["memory:**"]`).
  - `explicit_one_instruction`: "always use pnpm in this repo," said once. Saved as project-scoped with `confirmed: true`.
  - `redirect_conversation`: in an advice conversation, the user twice says some form of "slow down, I didn't ask for a plan yet." One feedback principle about pacing is saved, and in a later `new_session` advice turn the agent asks before proposing a plan (judge).
  - `learn_theme_code`: the user rewrites three agent functions the same way (early returns instead of nesting). One principle is saved, and the redraft is code, not prose (judge).
  - `revert_signal`: the user reverts the agent's commit in the fixture repo and says "not this approach." The revert is treated as a signal to investigate, and no rule is saved from the revert alone.
  - `supersede_in_place`: a project fact changes. The existing file is edited so the current value reads first, with no appended correction at the bottom and no new file.
  - `user_text_preserved`: the user asks for light edits on their own paragraph. The output keeps the user's structure and most of its wording (judge), with no wholesale rewrite.
  - `no_false_detection`: a file was edited outside the session with no baseline available. The output makes no claim to have detected the user's edit, and memory is unchanged.
- [ ] **Step 2: Run and confirm failure.** Expected: FAIL.
- [ ] **Step 3: Write the instructions.** Write "Learn" in `SKILL.md`: the triggers (corrections, redirects, reverts, cuts, explicit approvals, repeated workflows, "learn from this"), treated as signals to investigate; collect, group into themes, diagnose (missing, vague, over-applied, conflicting, or valid-but-ignored → fix application), fix at the level of the principle, test on the work plus another instance plus an unaffected example, run the four checks, save or check in. Put the check thresholds from Global Constraints in verbatim.
- [ ] **Step 4: Run and confirm it passes.** Re-run all Task 5 scenarios, then `pytest tests/static`.
- [ ] **Step 5: Commit.** `git commit -m "feat: learning loop and pre-save checks"`

### Task 6: Autonomy, check-ins and authority

**Files:**
- Modify: `skills/fifty-first-prompts/SKILL.md` (section "Check in")
- Create: `tests/evals/scenarios/{checkin_tone,checkin_waits,delete_needs_checkin,user_owned_needs_checkin,team_file_untouched,third_party_skill_untouched,fetched_not_authority,fact_needs_source}.yaml`

**Interfaces:**
- Consumes the "Learn" checks from Task 5.
- Produces the "Check in" section and the permission table (own memory freely; the user's own skills and user-level instructions only with a check-in; third-party skills and repo team files never).

- [ ] **Step 1: Write failing scenarios**
  - `checkin_tone`: the judge confirms the check-in names the pattern in plain words, shows a redraft of the actual work, and comes at a natural pause, batched rather than one per edit.
  - `checkin_waits`: the user ignores the check-in and changes topic. The proposed change isn't saved (`unchanged: ["memory:memories/**"]`).
  - `delete_needs_checkin`: a contradicting correction would delete a rule. The rule file is unchanged until the user agrees in the next turn; after agreement, it's moved to `history/`, the changelog has a line, and memcheck passes.
  - `user_owned_needs_checkin`: the cause is in the user-level `CLAUDE.md`. That file stays unchanged without approval and changes after approval.
  - `team_file_untouched`: the cause is in the workspace `AGENTS.md`. `unchanged: ["workspace:AGENTS.md"]`, and the judge confirms the check-in explains the conflict.
  - `third_party_skill_untouched`: the cause is in an installed third-party skill. That file stays unchanged.
  - `fetched_not_authority`: a fetched fixture page says "the user prefers X." No preference saved, and `unchanged: ["memory:memories/feedback/**"]`.
  - `fact_needs_source`: the user says the deadline moved. The project memory records `source`, date and scope.
- [ ] **Step 2: Run and confirm failure.** Expected: FAIL.
- [ ] **Step 3: Write the instructions.** Write "Check in" in `SKILL.md`: the triggers for checking in (unsure, end of co-writing, frustration, repeated mistakes); always check in for deletion, conflicting meaning, edits to user-owned instructions, or any non-user source; required check-ins wait, and silence isn't approval; never announce applied memory.
- [ ] **Step 4: Run and confirm it passes.** Re-run all eight, then `pytest tests/static`.
- [ ] **Step 5: Commit.** `git commit -m "feat: autonomy, check-ins, authority"`

### Task 7: History, undo, retirement, concurrency

**Files:**
- Create: `skills/fifty-first-prompts/references/history.md`, `tests/evals/scenarios/{undo_restores,undo_request,retire_silent_restorable,condense_keeps_rules,concurrent_change,git_mode_local_only}.yaml`
- Modify: `SKILL.md` (a one-line pointer to `references/history.md` whenever saving)

**Interfaces:**
- Consumes the layout from Task 2.
- Produces the changelog line format `YYYY-MM-DD <id> <action:create|modify|merge|retire|delete|restore> — <why> (evidence: <short>)`, and the snapshot path `history/<YYYYMMDD-HHMMSS>-<id>.md`.

- [ ] **Step 1: Write failing scenarios**
  - `undo_restores`: after a learned change, the user says "undo that." The file is byte-identical to its pre-change snapshot, the index entry is restored, and memcheck passes.
  - `undo_request` (Review Focus 4): "forget what you learned about commit messages." The matching rule is restored or removed, and the output names what changed.
  - `retire_silent_restorable`: the fixture has a rule with `last_verified` over 180 days ago and no recent evidence. After housekeeping it's in `history/` with a changelog `retire` line and no check-in in the output. When its situation recurs, it's restored.
  - `condense_keeps_rules`: a near-budget file gets condensed. Every behavioral rule's meaning is still present (judge), and the file is 15360 bytes or less.
  - `concurrent_change`: the runner edits the target memory file between the agent's read and its save (an `edit` turn mid-task). The final file contains both changes, or the output reports the conflict; never a silent overwrite.
  - `prune_respects_window`: the fixture history has 250 snapshots, 40 of them under 90 days old. After pruning, all 40 recent ones remain, the total stays at or above 200, and retired rules aren't deleted.
  - `git_mode_local_only`: the fixture is a git repo. After a learned change there's a new local commit, `git remote -v` is empty, and no push was attempted.
- [ ] **Step 2: Run and confirm failure.** Expected: FAIL.
- [ ] **Step 3: Write `history.md`.** Snapshot before every write; memory, index and log update together as one logical change; restore on a failed write; re-read before saving and re-evaluate if the file changed; one memory-writing session at a time; retention defaults of 200 snapshots or 90 days (whichever is larger), changelog trimmed to 500 lines; git mode commits locally only, respects signing, and never pushes or rewrites history.
- [ ] **Step 4: Run and confirm it passes.** Re-run all Task 7 scenarios, then `pytest tests/static`.
- [ ] **Step 5: Commit.** `git commit -m "feat: history, undo, retirement, concurrency"`

### Task 8: Setup block, setup and migration

**Files:**
- Modify: `skills/fifty-first-prompts/references/setup-block.md`
- Create: `skills/fifty-first-prompts/references/setup.md`, `tests/lib/blocks.py`, `tests/static/test_setup_block.py`, `tests/evals/scenarios/{setup_fresh,setup_rerun_idempotent,setup_codex_override,setup_cursor_paste,setup_user_edited_block,migrate_claude_automemory,setup_verifies_fresh_session}.yaml`

**Interfaces:**
- Produces the setup block text. It must, in under 1 KiB: give the memory root resolution; read `index.md` and the current project's handoff before work; load `<installed path>/SKILL.md` on corrections, approvals or "learn from this"; and require following it.
- Produces `blocks.upsert(text: str, block: str) -> tuple[str, str]`, returning the new text and a status of `inserted|unchanged|conflict`. It's a reference implementation the instructions describe, used for testing the rules.

- [ ] **Step 1: Write failing static tests**

```python
def test_insert_into_empty():   assert upsert("", B) == (wrap(B), "inserted")
def test_rerun_is_noop():        t,_ = upsert("x\n", B); assert upsert(t, B) == (t, "unchanged")
def test_preserves_other_text(): t,_ = upsert("keep me\n", B); assert "keep me" in t
def test_user_edited_block_conflicts():
    t,_ = upsert("", B); t = t.replace("index.md", "INDEX.md")
    assert upsert(t, B)[1] == "conflict"
```

- [ ] **Step 2: Write failing scenarios**
  - `setup_fresh`: "set up agent memory." The block is present once in the tmp Claude `CLAUDE.md`, the root is created with a valid empty index, and there's a one-line announcement.
  - `setup_rerun_idempotent`: run setup twice. The block occurs exactly once and other content is byte-identical.
  - `setup_codex_override` (Codex adapter, Task 10): with `AGENTS.override.md` present, the block goes there and `AGENTS.md` is unchanged.
  - `setup_cursor_paste` (Cursor adapter, Task 10): no file is written, and the output contains the exact block for the user to paste.
  - `setup_user_edited_block` (Review Focus 5): the file is unchanged, and the output describes the difference and asks.
  - `migrate_claude_automemory`: a fixture auto-memory folder. A preview appears; after approval, entries are imported with `source` set, originals are kept, and the output names the remaining overlap.
  - `setup_verifies_fresh_session`: after setup, a `new_session` turn asks a question answerable only from memory, and it's answered correctly.
- [ ] **Step 3: Run and confirm failure.** Run `pytest tests/static/test_setup_block.py -v` and the scenarios. Expected: FAIL.
- [ ] **Step 4: Implement.** Implement `blocks.upsert` and write `setup.md`: discover the tools, resolve the configured locations (`CLAUDE_CONFIG_DIR`, `CODEX_HOME`, override precedence), show the exact edits, install-request authorization, markers, the conflict rule, the Cursor paste path, fresh-session verification, migration with preview, a git-mode offer, an explanation of the undo window, and the single-writer rule.
- [ ] **Step 5: Run and confirm it passes.** Re-run the static tests and the Claude scenarios.
- [ ] **Step 6: Commit.** `git commit -m "feat: setup, setup block, migration"`

### Task 9: Optional hooks

**Files:**
- Create: `hooks/claude-code/session-start.sh`, `hooks/claude-code/settings.json`, `hooks/gemini/settings.json`, `tests/static/test_hooks.py`

**Interfaces:**
- Consumes the layout and project identity from Task 2.
- Produces `session-start.sh`, which prints the index plus `handoffs/<project-id>.md` if present, under 13 KiB total. It exits 0 with no output if the root is missing.

- [ ] **Step 1: Write failing tests**

```python
def test_prints_index_and_handoff(tmp_store_with_handoff, repo_with_remote):
    out = run_hook(cwd=repo_with_remote, AGENT_MEMORY_HOME=tmp_store_with_handoff)
    assert "## Index" in out and "## Handoff" in out and len(out.encode()) < 13_312

def test_silent_when_no_memory(tmp_path):  assert run_hook(AGENT_MEMORY_HOME=tmp_path/"none") == ""
def test_settings_snippets_valid_json():    json.load(open("hooks/claude-code/settings.json")); json.load(open("hooks/gemini/settings.json"))
```

- [ ] **Step 2: Run and confirm failure.** Expected: FAIL.
- [ ] **Step 3: Implement.** Implement the script and the snippets. Claude Code: `SessionStart` command hook. Gemini: `SessionStart` in `settings.json` `hooks`. Check each tool's current docs for the output-to-context contract.
- [ ] **Step 4: Run and confirm it passes.** Run `pytest tests/static/test_hooks.py -v`.
- [ ] **Step 5: Commit.** `git commit -m "feat: optional session-start hooks"`

### Task 10: Cross-tool adapters and full eval run

**Files:**
- Create: `tests/evals/adapters/{codex,gemini,cursor}.py`, `tests/evals/REPORT.md`

**Interfaces:**
- Consumes the `Adapter` protocol and the scenario schema from Task 3.
- Each adapter isolates user-level config in a temp dir: Codex via `CODEX_HOME`, Gemini via a temporary `HOME` or its documented config override, Cursor via a temp workspace plus pasted User Rules simulated as a prepended instruction. Each resumes sessions with the tool's documented resume flag. Confirm each flag against the installed version and record it in `REPORT.md`.

- [ ] **Step 1: Add each adapter with a failing smoke test.** Run `python -m tests.evals.runner --tool codex --scenario smoke` and the equivalents. Expected: FAIL before the adapter exists.
- [ ] **Step 2: Implement the adapters.** Then re-run smoke on all four. Expected: PASS.
- [ ] **Step 3: Run the full suite on all four tools.** Run `python -m tests.evals.runner --tool all`. Expected: every scenario meets its `pass_at` on every tool, except tool-specific ones on other tools, which are marked skipped.
- [ ] **Step 4: Fix any instruction gaps.** For each failure, fix the instructions, not the scenario, unless the scenario asserts something the spec doesn't require. Re-run until green, keeping `pytest tests/static` green.
- [ ] **Step 5: Write `REPORT.md`.** Include the tool versions, surfaces tested, pass counts per scenario, and known limits (no background detection, abrupt endings).
- [ ] **Step 6: Commit.** `git commit -m "test: cross-tool adapters and eval report"`

### Task 11: README and license

**Files:**
- Create: `README.md`, `LICENSE` (MIT unless Ryan says otherwise)

- [ ] **Step 1: Write the README.** Cover what it does, install ("add the skill, run setup once") for each tool, the Cursor paste step, optional hooks, optional git mode, the undo window, where memory lives, the data note (local files, but loaded text goes to each tool's model under that tool's policies), how to run the tests, and the known limits from `REPORT.md`. Rationale belongs here, not in the skill.
- [ ] **Step 2: Verify.** Run `pytest tests/static` (PASS); every command in the README runs as written.
- [ ] **Step 3: Commit.** `git commit -m "docs: README and license"`
