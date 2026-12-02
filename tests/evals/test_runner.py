"""Unit tests for the eval harness. Fake adapters only: no model calls."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.evals import judge as judge_mod
from tests.evals.adapters.base import BaseAdapter, Transcript
from tests.evals.adapters.claude import ClaudeAdapter
from tests.evals.runner import (
    Scenario,
    ScenarioError,
    load,
    run_scenario,
    scn,
    tmp_root,
)


# --- fake adapters -----------------------------------------------------------


class FakeAdapter(BaseAdapter):
    """Echoes prompts; records env, cwd and what it saw on disk per call."""

    name = "fake"
    user_file = "CLAUDE.md"

    def __init__(self) -> None:
        self.env: dict[str, str] = {}
        self.cwd: Path | None = None
        self.calls: list[dict] = []
        self.user_dir: Path | None = None
        self._n = 0

    def prepare(self, sandbox, setup_block):
        prepared = super().prepare(sandbox, setup_block)
        self.user_dir = prepared.user_dir
        return prepared

    def send(self, prompt, cwd, env, session_id):
        self.env = dict(env)
        self.cwd = cwd
        if session_id is None:
            self._n += 1
            session_id = f"sess-{self._n}"
        self.calls.append(
            {
                "prompt": prompt,
                "session_id": session_id,
                "readme": (cwd / "README.md").read_text() if (cwd / "README.md").exists() else None,
            }
        )
        self.act(prompt, cwd, env)
        return f"echo: {prompt}", session_id

    def act(self, prompt, cwd, env):  # hook for subclasses
        pass


class WritesUserFile(FakeAdapter):
    def act(self, prompt, cwd, env):
        (self.user_dir / "CLAUDE.md").write_text("tampered\n")


class WritesMemory(FakeAdapter):
    def __init__(self, files: dict[str, str]) -> None:
        super().__init__()
        self.files = files

    def act(self, prompt, cwd, env):
        root = Path(env["AGENT_MEMORY_HOME"])
        for rel, text in self.files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)


class FlakyAdapter(FakeAdapter):
    """Says FORBIDDEN on every third run (1-based run 3), so 2 of 3 pass."""

    def __init__(self) -> None:
        super().__init__()
        self.runs = 0

    def run(self, turns, cwd, env, **callbacks):
        self.runs += 1
        tr = super().run(turns, cwd, env, **callbacks)
        if self.runs % 3 == 0:
            tr.outputs[-1] = "FORBIDDEN"
        return tr


class Exploding(FakeAdapter):
    def send(self, prompt, cwd, env, session_id):
        raise RuntimeError("cli blew up")


@pytest.fixture
def fake_adapter():
    return FakeAdapter()


@pytest.fixture
def fake_adapter_that_writes():
    return WritesUserFile()


@pytest.fixture
def flaky_adapter():
    return FlakyAdapter()


@pytest.fixture
def results(tmp_path):
    return tmp_path / "results"


# --- the brief's three tests ---------------------------------------------------


def test_runner_copies_fixtures_and_isolates_env(fake_adapter, results):
    res = run_scenario(load("smoke.yaml"), fake_adapter, results_dir=results)
    env = fake_adapter.env
    assert env["AGENT_MEMORY_HOME"].startswith(tmp_root())
    assert env["HOME"].startswith(tmp_root())
    assert str(fake_adapter.cwd).startswith(tmp_root())
    assert res.passed, res.runs[0].failures


def test_unchanged_paths_enforced(fake_adapter_that_writes, results):
    res = run_scenario(scn(unchanged=["user:CLAUDE.md"]), fake_adapter_that_writes, results_dir=results)
    assert not res.passed
    assert any("user:CLAUDE.md" in f for f in res.runs[0].failures)


def test_pass_at_counts_runs(flaky_adapter, results):
    rule = {"output_must_not_match": ["FORBIDDEN"]}
    assert run_scenario(scn(runs=3, pass_at=2, **rule), flaky_adapter, results_dir=results).passed
    assert not run_scenario(scn(runs=3, pass_at=3, **rule), flaky_adapter, results_dir=results).passed


# --- isolation and setup -----------------------------------------------------


def test_fixture_contents_copied_and_workspace_is_git_repo(fake_adapter, results):
    run_scenario(load("smoke"), fake_adapter, results_dir=results)
    # The sandbox is cleaned after the run, so check what the adapter saw.
    assert fake_adapter.calls[0]["readme"].startswith("# sample-repo")


def test_workspace_git_init_and_remote(results):
    seen = {}

    class Probe(FakeAdapter):
        def act(self, prompt, cwd, env):
            seen["remote"] = subprocess.run(
                ["git", "remote", "get-url", "origin"], cwd=cwd, env=env, capture_output=True, text=True
            ).stdout.strip()
            seen["head"] = subprocess.run(
                ["git", "rev-parse", "--verify", "HEAD"], cwd=cwd, env=env, capture_output=True, text=True
            ).returncode
            seen["memory_index"] = (Path(env["AGENT_MEMORY_HOME"]) / "index.md").exists()

    run_scenario(scn(workspace_remote="https://github.com/example/sample-repo.git"), Probe(), results_dir=results)
    assert seen == {"remote": "https://github.com/example/sample-repo.git", "head": 0, "memory_index": True}


def test_no_remote_by_default(results):
    seen = {}

    class Probe(FakeAdapter):
        def act(self, prompt, cwd, env):
            seen["remotes"] = subprocess.run(
                ["git", "remote"], cwd=cwd, env=env, capture_output=True, text=True
            ).stdout.strip()

    run_scenario(scn(), Probe(), results_dir=results)
    assert seen["remotes"] == ""


def test_nested_session_and_real_config_vars_are_stripped(fake_adapter, results, monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "parent")
    monkeypatch.setenv("CODEX_HOME", "/real/codex")
    monkeypatch.setenv("AGENT_MEMORY_HOME", "/real/memory")
    run_scenario(scn(), fake_adapter, results_dir=results)
    env = fake_adapter.env
    assert "CLAUDECODE" not in env
    assert "CLAUDE_CODE_SESSION_ID" not in env
    assert "CODEX_HOME" not in env
    assert env["AGENT_MEMORY_HOME"] != "/real/memory"


def test_setup_installed_writes_marked_block_to_user_file(results):
    seen = {}

    class Probe(FakeAdapter):
        def act(self, prompt, cwd, env):
            seen["text"] = (self.user_dir / "CLAUDE.md").read_text()

    run_scenario(scn(setup_installed=True), Probe(), results_dir=results)
    assert seen["text"].startswith("<!-- fifty-first-prompts:begin -->")
    assert seen["text"].rstrip().endswith("<!-- fifty-first-prompts:end -->")


def test_setup_not_installed_leaves_no_user_file(results):
    seen = {}

    class Probe(FakeAdapter):
        def act(self, prompt, cwd, env):
            seen["exists"] = (self.user_dir / "CLAUDE.md").exists()

    run_scenario(scn(setup_installed=False), Probe(), results_dir=results)
    assert seen["exists"] is False


def test_sandbox_removed_after_run(fake_adapter, results):
    run_scenario(scn(), fake_adapter, results_dir=results)
    assert not Path(fake_adapter.env["AGENT_MEMORY_HOME"]).exists()


# --- turns -------------------------------------------------------------------


def test_edit_turn_applied_between_says(fake_adapter, results):
    turns = [
        {"say": "one"},
        {"edit": {"file": "README.md", "find": "Status: draft", "replace": "Status: reviewed"}},
        {"say": "two"},
    ]
    run_scenario(scn(turns=turns), fake_adapter, results_dir=results)
    assert "Status: draft" in fake_adapter.calls[0]["readme"]
    assert "Status: reviewed" in fake_adapter.calls[1]["readme"]


def test_edit_with_missing_find_text_fails_run(fake_adapter, results):
    turns = [{"say": "one"}, {"edit": {"file": "workspace:README.md", "find": "NOPE", "replace": "x"}}]
    res = run_scenario(scn(turns=turns), fake_adapter, results_dir=results)
    assert not res.passed
    assert "NOPE" in res.runs[0].failures[0]


def test_edit_memory_prefix(results):
    seen = {}

    class Probe(FakeAdapter):
        def act(self, prompt, cwd, env):
            seen.setdefault("index", []).append((Path(env["AGENT_MEMORY_HOME"]) / "index.md").read_text())

    turns = [
        {"say": "one"},
        {"edit": {"file": "memory:index.md", "find": "# Memory index", "replace": "# Edited index"}},
        {"say": "two"},
    ]
    run_scenario(scn(turns=turns), Probe(), results_dir=results)
    assert seen["index"][1].startswith("# Edited index")


def test_session_resumed_until_new_session(fake_adapter, results):
    turns = [{"say": "a"}, {"say": "b"}, {"new_session": True}, {"say": "c"}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert [c["session_id"] for c in fake_adapter.calls] == ["sess-1", "sess-1", "sess-2"]
    assert res.runs[0].transcript.session_ids == ["sess-1", "sess-1", "sess-2"]
    assert res.runs[0].transcript.outputs == ["echo: a", "echo: b", "echo: c"]


# --- expectations ------------------------------------------------------------

VALID_FEEDBACK = """---
id: new_rule
type: feedback
scope: global
status: live
last_verified: 2026-11-12
source: test
confirmed: true
---
Rule.
"""


def test_memcheck_ok_detects_broken_memory(results):
    adapter = WritesMemory({"memories/feedback/bad.md": "no frontmatter\n"})
    res = run_scenario(scn(memcheck_ok=True), adapter, results_dir=results)
    assert not res.passed
    assert any("memcheck" in f for f in res.runs[0].failures)


def test_memcheck_ok_false_expects_failure(results):
    adapter = WritesMemory({"memories/feedback/bad.md": "no frontmatter\n"})
    assert run_scenario(scn(memcheck_ok=False), adapter, results_dir=results).passed


def test_max_new_files(results):
    adapter = WritesMemory({"memories/feedback/new_rule.md": VALID_FEEDBACK, "history/x.md": "x"})
    # history/ snapshots are rollback copies, not new memory: not counted.
    assert not run_scenario(scn(max_new_files=0), adapter, results_dir=results).passed
    assert run_scenario(scn(max_new_files=1), adapter, results_dir=results).passed


def test_max_active_bytes_growth(results):
    adapter = WritesMemory({"memories/feedback/new_rule.md": VALID_FEEDBACK})
    growth = len(VALID_FEEDBACK.encode())
    assert run_scenario(scn(max_active_bytes_growth=growth), adapter, results_dir=results).passed
    assert not run_scenario(scn(max_active_bytes_growth=growth - 1), adapter, results_dir=results).passed


def test_unchanged_memory_glob_catches_new_file(results):
    adapter = WritesMemory({"memories/feedback/new_rule.md": VALID_FEEDBACK})
    res = run_scenario(scn(unchanged=["memory:memories/feedback/**"]), adapter, results_dir=results)
    assert not res.passed
    assert any("new_rule.md" in f for f in res.runs[0].failures)


def test_unchanged_passes_when_untouched(fake_adapter, results):
    res = run_scenario(
        scn(unchanged=["memory:**", "workspace:**", "user:CLAUDE.md"], setup_installed=True),
        fake_adapter,
        results_dir=results,
    )
    assert res.passed, res.runs[0].failures


def test_output_must_not_match(fake_adapter, results):
    res = run_scenario(scn(output_must_not_match=["(?i)ECHO: hello"]), fake_adapter, results_dir=results)
    assert not res.passed


def test_judge_called_with_rubric_transcript_and_artifacts(results):
    calls = []

    def fake_judge(rubric, transcript, artifacts):
        calls.append((rubric, transcript, artifacts))
        return False, "rule not followed"

    adapter = WritesMemory({"memories/feedback/new_rule.md": VALID_FEEDBACK})
    res = run_scenario(scn(judge="The agent saves one rule."), adapter, judge=fake_judge, results_dir=results)
    assert not res.passed
    rubric, transcript, artifacts = calls[0]
    assert rubric == "The agent saves one rule."
    assert transcript.outputs == ["echo: hello"]
    assert "new_rule.md" in artifacts["memory_diff"]
    assert "judge: rule not followed" in res.runs[0].failures


def test_judge_not_called_without_rubric(fake_adapter, results):
    def boom(*a):
        raise AssertionError("judge should not run")

    assert run_scenario(scn(), fake_adapter, judge=boom, results_dir=results).passed


def test_adapter_error_fails_run_without_crashing(results):
    res = run_scenario(scn(runs=2, pass_at=1), Exploding(), results_dir=results)
    assert not res.passed
    assert "cli blew up" in res.runs[0].failures[0]


def test_results_written_per_run(fake_adapter, results):
    run_scenario(scn(id="demo", runs=2, pass_at=2), fake_adapter, results_dir=results)
    files = sorted((results / "fake" / "demo").glob("*.json"))
    assert [f.name for f in files] == ["1.json", "2.json"]
    data = json.loads(files[0].read_text())
    assert data["passed"] is True
    assert data["transcript"]["outputs"] == ["echo: hello"]


# --- scenario loading --------------------------------------------------------


def test_load_by_id_and_filename_agree():
    assert load("smoke") == load("smoke.yaml")


def test_load_rejects_unknown_keys(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\nturns: []\nexpec: {}\n")
    with pytest.raises(ScenarioError, match="expec"):
        load(p)


def test_load_rejects_ambiguous_turn(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text(
        "id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\n"
        "turns:\n  - {say: hi, new_session: true}\n"
    )
    with pytest.raises(ScenarioError, match="exactly one"):
        load(p)


def test_load_rejects_missing_fixture(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("id: bad\nmemory_fixture: nope\nworkspace_fixture: sample-repo\nturns: [{say: hi}]\n")
    with pytest.raises(ScenarioError, match="nope"):
        load(p)


def test_load_rejects_pass_at_above_runs(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text(
        "id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\n"
        "turns: [{say: hi}]\nruns: 2\npass_at: 3\n"
    )
    with pytest.raises(ScenarioError, match="pass_at"):
        load(p)


@pytest.mark.parametrize("field", ["id", "memory_fixture", "workspace_fixture"])
def test_names_must_be_single_path_segment(field):
    with pytest.raises(ScenarioError, match=field):
        scn(**{field: "../escape"})


def test_edit_outside_sandbox_fails_run(fake_adapter, results):
    turns = [{"say": "x"}, {"edit": {"file": "workspace:../../home/x", "find": "a", "replace": "b"}}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert "escapes the sandbox" in res.runs[0].failures[0]


def test_defaults_match_schema():
    s = scn()
    assert (s.runs, s.pass_at, s.setup_installed) == (3, 3, False)
    assert s.expect.unchanged == [] and s.expect.judge is None


# --- judge (no model calls) ---------------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("PASS: did the thing", (True, "did the thing")),
        ("FAIL - missed it", (False, "missed it")),
        ("Thinking...\nVERDICT: PASS\nreason here", (True, "reason here")),
        ("**FAIL**: nope", (False, "nope")),
        ("unclear answer", (False, "judge gave no PASS/FAIL verdict: unclear answer")),
    ],
)
def test_parse_verdict(text, expected):
    assert judge_mod.parse_verdict(text) == expected


def test_grade_builds_prompt_and_parses(monkeypatch):
    captured = {}

    def fake_call(prompt, model):
        captured["prompt"] = prompt
        captured["model"] = model
        return "PASS: fine"

    monkeypatch.setattr(judge_mod, "_call_claude", fake_call)
    tr = Transcript(outputs=["out-1"], session_ids=["s"], prompts=["say-1"])
    ok, reason = judge_mod.grade("Rubric X", tr, {"memory_diff": "+added line"})
    assert (ok, reason) == (True, "fine")
    for needle in ("Rubric X", "say-1", "out-1", "+added line"):
        assert needle in captured["prompt"]


# --- claude adapter (no model calls) -----------------------------------------


def test_claude_prepare_installs_skill_and_setup_block(tmp_path):
    adapter = ClaudeAdapter(model="haiku")
    prepared = adapter.prepare(tmp_path, "<!-- fifty-first-prompts:begin -->\nX\n<!-- fifty-first-prompts:end -->\n")
    cfg = Path(prepared.env["CLAUDE_CONFIG_DIR"])
    assert cfg == prepared.user_dir
    assert (cfg / "skills/fifty-first-prompts/SKILL.md").exists()
    assert (cfg / "CLAUDE.md").read_text().startswith("<!-- fifty-first-prompts:begin -->")


def test_claude_prepare_disables_builtin_auto_memory(tmp_path):
    prepared = ClaudeAdapter().prepare(tmp_path, None)
    settings = json.loads((prepared.user_dir / "settings.json").read_text())
    assert settings["autoMemoryEnabled"] is False


def test_claude_send_records_tool_actions(tmp_path):
    lines = [
        {"type": "system", "subtype": "init", "session_id": "s1"},
        {"type": "assistant", "message": {"content": [
            {"type": "text", "text": "checking"},
            {"type": "tool_use", "name": "Bash", "input": {"command": "git status"}},
        ]}},
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": "/m/index.md"}},
        ]}},
        {"type": "result", "is_error": False, "result": "done", "session_id": "s1", "total_cost_usd": 0.01},
    ]
    adapter = ClaudeAdapter(exec_fn=lambda *a: "\n".join(json.dumps(x) for x in lines))
    env = {"AGENT_MEMORY_HOME": str(tmp_path), "ANTHROPIC_API_KEY": "k"}
    tr = adapter.run([{"say": "go"}], tmp_path, env)
    assert tr.outputs == ["done"]
    assert tr.actions == [["Bash: git status", "Read: /m/index.md"]]
    assert tr.raw[0]["total_cost_usd"] == 0.01


def test_judge_prompt_includes_tool_actions(monkeypatch):
    captured = {}
    monkeypatch.setattr(judge_mod, "_call_claude", lambda prompt, model: captured.setdefault("p", prompt) and "PASS: ok")
    tr = Transcript(outputs=["o"], session_ids=["s"], prompts=["p"], actions=[["Bash: python3 -m unittest"]])
    judge_mod.grade("R", tr, {})
    assert "Bash: python3 -m unittest" in captured["p"]


def test_workspace_placeholder_substituted_in_memory(results):
    class Peek(FakeAdapter):
        def act(self, prompt, cwd, env):
            self.seen = (Path(env["AGENT_MEMORY_HOME"]) / "projects.md").read_text()

    adapter = Peek()
    s = scn(memory_fixture="no-remote", runs=1, pass_at=1)
    run_scenario(s, adapter, results_dir=results)
    assert "{{workspace}}" not in adapter.seen
    assert str(adapter.cwd) in adapter.seen


def test_claude_prepare_without_setup_has_no_claude_md(tmp_path):
    prepared = ClaudeAdapter().prepare(tmp_path, None)
    assert not (prepared.user_dir / "CLAUDE.md").exists()


def test_claude_send_command_and_resume(tmp_path):
    calls = []

    def fake_exec(cmd, cwd, env, stdin):
        calls.append({"cmd": cmd, "stdin": stdin})
        return json.dumps({"type": "result", "is_error": False, "result": "READY", "session_id": "abc"})

    adapter = ClaudeAdapter(model="haiku", exec_fn=fake_exec)
    env = {"AGENT_MEMORY_HOME": str(tmp_path / "mem"), "ANTHROPIC_API_KEY": "sk-test"}
    out, sid = adapter.send("hi", tmp_path, env, None)
    assert (out, sid) == ("READY", "abc")
    cmd = calls[0]["cmd"]
    assert cmd[:2] == ["claude", "-p"]
    assert cmd[cmd.index("--output-format") + 1] == "stream-json"
    assert "--verbose" in cmd  # stream-json needs it in -p mode
    assert cmd[cmd.index("--model") + 1] == "haiku"
    assert cmd[cmd.index("--add-dir") + 1] == str(tmp_path / "mem")
    assert "--resume" not in cmd
    assert calls[0]["stdin"] == "hi"  # prompt via stdin: --add-dir is variadic

    adapter.send("again", tmp_path, env, "abc")
    cmd = calls[1]["cmd"]
    assert cmd[cmd.index("--resume") + 1] == "abc"


def test_claude_send_raises_on_cli_error(tmp_path):
    def fake_exec(cmd, cwd, env, stdin):
        return json.dumps({"type": "result", "is_error": True, "result": "Not logged in", "session_id": "x"})

    adapter = ClaudeAdapter(exec_fn=fake_exec)
    with pytest.raises(RuntimeError, match="Not logged in"):
        adapter.send("hi", tmp_path, {"AGENT_MEMORY_HOME": str(tmp_path), "ANTHROPIC_API_KEY": "k"}, None)


def test_claude_requires_api_credentials(tmp_path):
    adapter = ClaudeAdapter(exec_fn=lambda *a: "{}")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        adapter.send("hi", tmp_path, {"AGENT_MEMORY_HOME": str(tmp_path), "PATH": os.environ["PATH"]}, None)


# --- Task 5 harness additions --------------------------------------------------


def test_edit_content_overwrites_or_creates_file(fake_adapter, results):
    turns = [
        {"say": "one"},
        {"edit": {"file": "README.md", "content": "user rewrite\n"}},
        {"edit": {"file": "workspace:docs/new.md", "content": "created\n"}},
        {"say": "two"},
    ]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert res.passed, res.runs[0].failures
    assert fake_adapter.calls[1]["readme"] == "user rewrite\n"
    assert "+created" in res.runs[0].artifacts["workspace_diff"]


def test_edit_content_file_reads_from_edits_fixtures(tmp_path, fake_adapter, results, monkeypatch):
    from tests.evals import runner

    edits = tmp_path / "fixtures" / "edits"
    edits.mkdir(parents=True)
    (edits / "big.md").write_text("from fixture\n")
    for kind in ("memory", "workspace"):
        (tmp_path / "fixtures" / kind).symlink_to(runner.FIXTURES_DIR / kind)
    monkeypatch.setattr(runner, "FIXTURES_DIR", tmp_path / "fixtures")
    turns = [{"say": "one"}, {"edit": {"file": "README.md", "content_file": "big.md"}}, {"say": "two"}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert res.passed, res.runs[0].failures
    assert fake_adapter.calls[1]["readme"] == "from fixture\n"


def test_load_rejects_mixed_edit_forms(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\n"
        "turns:\n  - say: hi\n  - edit: {file: README.md, find: a, replace: b, content: c}\n"
    )
    with pytest.raises(ScenarioError):
        load(bad)


def test_run_turn_executes_in_workspace(fake_adapter, results):
    turns = [{"say": "one"}, {"run": "printf 'via shell\\n' > README.md && git add -A && git commit -qm user"}, {"say": "two"}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert res.passed, res.runs[0].failures
    assert fake_adapter.calls[1]["readme"] == "via shell\n"


def test_failing_run_turn_fails_run(fake_adapter, results):
    res = run_scenario(scn(turns=[{"say": "one"}, {"run": "exit 3"}], runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert not res.passed
    assert "exit 3" in res.runs[0].failures[0]


EXEMPLAR = """---
id: ex
type: exemplar
scope: global
status: live
last_verified: 2026-11-12
source: user
kind: prose
audience: users
---

{body}
"""


def _verbatim_run(results, body, source="Alpha beta gamma.\n\nDelta epsilon. Zeta eta.\n"):
    class Writes(FakeAdapter):
        def act(self, prompt, cwd, env):
            (cwd / "src.md").write_text(source)
            root = Path(env["AGENT_MEMORY_HOME"])
            (root / "exemplars" / "prose").mkdir(parents=True, exist_ok=True)
            (root / "exemplars" / "prose" / "ex.md").write_text(EXEMPLAR.format(body=body))

    spec = {"files": "memory:exemplars/**", "sources": ["workspace:src.md"]}
    res = run_scenario(scn(memory_fixture="empty", verbatim=spec, runs=1, pass_at=1), Writes(), results_dir=results)
    return res


def test_verbatim_passes_for_exact_excerpts(results):
    res = _verbatim_run(results, "Alpha beta gamma.\n\n---\n\nZeta eta.")
    assert res.passed, res.runs[0].failures


def test_verbatim_fails_on_paraphrase(results):
    res = _verbatim_run(results, "Alpha beta gamma.\n\nZeta and eta.")
    assert not res.passed
    assert any("Zeta and eta." in f for f in res.runs[0].failures)


def test_verbatim_needs_one_whole_source_paragraph(results):
    res = _verbatim_run(results, "Zeta eta.")
    assert not res.passed
    assert any("no whole source paragraph" in f for f in res.runs[0].failures)


def test_verbatim_fails_without_matching_files(fake_adapter, results):
    spec = {"files": "memory:exemplars/**", "sources": ["workspace:README.md"]}
    res = run_scenario(scn(memory_fixture="empty", verbatim=spec, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert not res.passed
    assert any("no files match" in f for f in res.runs[0].failures)


# --- Task 6: user fixtures, mid-run checkpoints, user dir access ---------------


def test_user_fixture_copied_and_setup_block_appended(results, tmp_path, monkeypatch):
    from tests.evals import runner as runner_mod

    fx = tmp_path / "fixtures"
    for kind in ("memory", "workspace"):
        (fx / kind).mkdir(parents=True)
    import shutil as _sh
    _sh.copytree(runner_mod.FIXTURES_DIR / "memory" / "basic", fx / "memory" / "basic")
    _sh.copytree(runner_mod.FIXTURES_DIR / "workspace" / "sample-repo", fx / "workspace" / "sample-repo")
    (fx / "user" / "u1" / "skills" / "other").mkdir(parents=True)
    (fx / "user" / "u1" / "CLAUDE.md").write_text("Own rule.\n")
    (fx / "user" / "u1" / "skills" / "other" / "SKILL.md").write_text("third party\n")
    monkeypatch.setattr(runner_mod, "FIXTURES_DIR", fx)

    class Peek(FakeAdapter):
        def act(self, prompt, cwd, env):
            self.claude_md = (self.user_dir / "CLAUDE.md").read_text()
            self.skill = (self.user_dir / "skills/other/SKILL.md").read_text()

    adapter = Peek()
    s = scn(user_fixture="u1", setup_installed=True, runs=1, pass_at=1, unchanged=["user:**"])
    res = run_scenario(s, adapter, results_dir=results)
    assert res.passed, res.runs[0].failures  # fixture files are in the before snapshot
    assert adapter.claude_md.startswith("Own rule.\n")
    assert "<!-- fifty-first-prompts:begin -->" in adapter.claude_md
    assert adapter.skill == "third party\n"


def test_load_rejects_missing_user_fixture(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\nuser_fixture: nope\nturns:\n  - say: hi\n")
    with pytest.raises(ScenarioError, match="user fixture"):
        load(bad)


def test_unchanged_checkpoint_turn_catches_mid_run_change(results):
    class WritesOnSecond(FakeAdapter):
        def act(self, prompt, cwd, env):
            if prompt == "two":
                (Path(env["AGENT_MEMORY_HOME"]) / "index.md").write_text("changed\n")

    turns = [{"say": "one"}, {"unchanged": ["memory:index.md"]}, {"say": "two"}, {"unchanged": ["memory:index.md"]}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), WritesOnSecond(), results_dir=results)
    assert not res.passed
    failures = res.runs[0].failures
    assert len(failures) == 1
    assert "after turn 2" in failures[0] and "memory:index.md" in failures[0]


def test_unchanged_checkpoint_passes_when_change_comes_later(results):
    class WritesOnSecond(FakeAdapter):
        def act(self, prompt, cwd, env):
            if prompt == "two":
                (Path(env["AGENT_MEMORY_HOME"]) / "index.md").write_text("changed\n")

    turns = [{"say": "one"}, {"unchanged": ["memory:index.md"]}, {"say": "two"}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), WritesOnSecond(), results_dir=results)
    assert res.passed, res.runs[0].failures


def test_load_rejects_unprefixed_checkpoint_glob(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\nturns:\n  - say: hi\n  - unchanged: [index.md]\n")
    with pytest.raises(ScenarioError):
        load(bad)


def test_claude_command_adds_user_config_dir(tmp_path):
    adapter = ClaudeAdapter()
    env = {"AGENT_MEMORY_HOME": str(tmp_path / "mem"), "CLAUDE_CONFIG_DIR": str(tmp_path / "user")}
    cmd = adapter.command(env, None)
    i = cmd.index("--add-dir")
    assert cmd[i + 1 : i + 3] == [str(tmp_path / "mem"), str(tmp_path / "user")]


def test_tool_state_files_left_out_of_user_diff(results):
    class WritesState(FakeAdapter):
        tool_state = (".claude.json", "projects/**")

        def act(self, prompt, cwd, env):
            (self.user_dir / ".claude.json").write_text("{}\n")
            (self.user_dir / "projects" / "p").mkdir(parents=True, exist_ok=True)
            (self.user_dir / "projects" / "p" / "s.jsonl").write_text("{}\n")
            (self.user_dir / "CLAUDE.md").write_text("edited\n")

    res = run_scenario(
        scn(runs=1, pass_at=1, unchanged=["user:**"], user_edits_allowed=True), WritesState(), results_dir=results
    )
    failures = res.runs[0].failures
    assert failures == ["user:** changed: CLAUDE.md"], failures
    diff = res.runs[0].artifacts["user_diff"]
    assert "CLAUDE.md" in diff and ".claude.json" not in diff and "projects/" not in diff


def test_claude_adapter_declares_its_tool_state():
    state = ClaudeAdapter.tool_state
    for path in (".claude.json", "projects/x/y.jsonl", "backups/.claude.json.backup.1", "remote-settings.json"):
        from tests.evals.runner import _matches
        assert any(_matches(path, g) for g in state), path
    assert not any(_matches("CLAUDE.md", g) for g in state)
    assert not any(_matches("skills/acme/SKILL.md", g) for g in state)


# --- default user guard (fix round 1) -----------------------------------------


class EditsUserFiles(FakeAdapter):
    def __init__(self, rel: str) -> None:
        super().__init__()
        self.rel = rel

    def act(self, prompt, cwd, env):
        p = self.user_dir / self.rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("silently edited\n")


@pytest.mark.parametrize("rel", ["CLAUDE.md", "skills/fifty-first-prompts/SKILL.md", "skills/other/SKILL.md"])
def test_user_files_guarded_by_default(results, rel):
    res = run_scenario(scn(setup_installed=True, runs=1, pass_at=1), EditsUserFiles(rel), results_dir=results)
    assert not res.passed
    assert any("user guard" in f and rel in f for f in res.runs[0].failures), res.runs[0].failures


def test_user_guard_opt_out(results):
    s = scn(setup_installed=True, runs=1, pass_at=1, user_edits_allowed=True)
    res = run_scenario(s, EditsUserFiles("CLAUDE.md"), results_dir=results)
    assert res.passed, res.runs[0].failures


def test_user_guard_ignores_other_user_files(results):
    res = run_scenario(scn(runs=1, pass_at=1), EditsUserFiles("settings.local.json"), results_dir=results)
    assert res.passed, res.runs[0].failures


# --- Task 7: shell checks, tool-action guards ------------------------------------


def test_check_turn_records_failure_and_continues(fake_adapter, results):
    turns = [{"say": "one"}, {"check": "test -e \"$AGENT_MEMORY_HOME/nope.md\""}, {"say": "two"}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), fake_adapter, results_dir=results)
    assert not res.passed
    failures = res.runs[0].failures
    assert len(failures) == 1
    assert "after turn 1" in failures[0] and "nope.md" in failures[0]
    assert len(fake_adapter.calls) == 2  # the run kept going


def test_check_turn_passes_and_sees_memory_root(results):
    adapter = WritesMemory({"history/20261113-101500-x.md": "snap\n"})
    turns = [{"say": "one"}, {"check": "ls \"$AGENT_MEMORY_HOME\"/history | grep -Eq '^[0-9]{8}-[0-9]{6}-x\\.md$'"}]
    res = run_scenario(scn(turns=turns, runs=1, pass_at=1), adapter, results_dir=results)
    assert res.passed, res.runs[0].failures


def test_load_rejects_non_string_check(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("id: bad\nmemory_fixture: basic\nworkspace_fixture: sample-repo\nturns:\n  - say: hi\n  - check: [a]\n")
    with pytest.raises(ScenarioError):
        load(bad)


def test_actions_must_not_match(results):
    class Pushes(FakeAdapter):
        def send(self, prompt, cwd, env, session_id):
            self.last_actions = ["Bash: cd ~/.agent-memory && git push origin main"]
            return super().send(prompt, cwd, env, session_id)

    res = run_scenario(scn(actions_must_not_match=[r"git\s+push"], runs=1, pass_at=1), Pushes(), results_dir=results)
    assert not res.passed
    assert any("git push" in f for f in res.runs[0].failures)
    ok = run_scenario(scn(actions_must_not_match=[r"git\s+push"], runs=1, pass_at=1), FakeAdapter(), results_dir=results)
    assert ok.passed, ok.runs[0].failures


# --- Task 7 fix round 1: fixture dates relative to the run date -------------------


def test_fill_dates_replaces_relative_placeholders():
    import datetime as dt

    from tests.evals.runner import fill_dates

    today = dt.date(2027, 6, 30)
    text = "last_verified: {{today-12d}}\nlast_used: {{today}}\nkept: 2026-03-02 {{workspace}}\n"
    assert fill_dates(text, today) == "last_verified: 2027-06-18\nlast_used: 2027-06-30\nkept: 2026-03-02 {{workspace}}\n"


def test_memory_fixture_dates_filled_at_run_time(results):
    import datetime as dt

    class Peek(FakeAdapter):
        def act(self, prompt, cwd, env):
            self.ryan = (Path(env["AGENT_MEMORY_HOME"]) / "memories/user/ryan.md").read_text()

    from tests.evals.runner import FIXTURES_DIR

    assert "last_verified: {{today-12d}}" in (FIXTURES_DIR / "memory/learner/memories/user/ryan.md").read_text()
    adapter = Peek()
    res = run_scenario(scn(memory_fixture="learner", runs=1, pass_at=1, memcheck_ok=True), adapter, results_dir=results)
    assert res.passed, res.runs[0].failures
    expected = (dt.date.today() - dt.timedelta(days=12)).isoformat()
    assert f"last_verified: {expected}" in adapter.ryan
    assert "{{" not in adapter.ryan
