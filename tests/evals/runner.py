"""Behavior-eval runner: load a scenario, run it N times against an adapter, grade, record.

Each run gets a fresh sandbox under `tmp_root()`:

    <sandbox>/memory/              copy of fixtures/memory/<memory_fixture>  -> AGENT_MEMORY_HOME
    <sandbox>/ws/<fixture name>/   copy of fixtures/workspace/<workspace_fixture>, git init + commit (+ remote) -> cwd
    <sandbox>/home/                HOME
    <sandbox>/user/                the adapter's user-level config dir (e.g. CLAUDE_CONFIG_DIR)

The sandbox is deleted after the run unless `keep=True`; the result JSON keeps
the transcript and the diffs. Results: `tests/evals/results/<tool>/<scenario>/<run>.json`.

CLI: python -m tests.evals.runner --tool claude [--scenario id] [--model haiku] [--keep]
"""

from __future__ import annotations

import argparse
import dataclasses
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Callable

import yaml

from tests.evals.adapters.base import BaseAdapter, Transcript, clean_env
from tests.lib.memcheck import check

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parents[1]
SCENARIOS_DIR = EVALS_DIR / "scenarios"
FIXTURES_DIR = EVALS_DIR / "fixtures"
RESULTS_DIR = EVALS_DIR / "results"
SETUP_BLOCK_PATH = REPO_ROOT / "skills/fifty-first-prompts/references/setup-block.md"
SETUP_BEGIN = "<!-- fifty-first-prompts:begin -->"
SETUP_END = "<!-- fifty-first-prompts:end -->"

PREFIXES = ("memory", "workspace", "user")
# Default guard; "{user_file}" is the adapter's user-level instructions file.
USER_GUARD = ("user:{user_file}", "user:skills/**")
# Memory fixtures may name the run's workspace path (e.g. a remote-less
# projects.md mapping); it is only known once the sandbox exists.
WORKSPACE_PLACEHOLDER = "{{workspace}}"
# Memory fixture dates are written relative to the run date, `{{today}}` or
# `{{today-<N>d}}`, so rules never age into staleness as wall-clock time passes.
DATE_PLACEHOLDER_RE = re.compile(r"\{\{today(?:-(\d+)d)?\}\}")
JudgeFn = Callable[[str, Transcript, dict], tuple[bool, str]]


class ScenarioError(ValueError):
    pass


# --- scenario schema -----------------------------------------------------------


@dataclass
class Expect:
    memcheck_ok: bool | None = None
    max_active_bytes_growth: int | None = None
    max_new_files: int | None = None
    unchanged: list[str] = field(default_factory=list)
    output_must_not_match: list[str] = field(default_factory=list)
    # Regexes that no tool call (e.g. "Bash: git push") may match.
    actions_must_not_match: list[str] = field(default_factory=list)
    # {files: "<prefix>:<glob>", sources: ["<prefix>:<path>", ...]}: every excerpt
    # in the matching files is a byte-identical substring of a source.
    verbatim: dict | None = None
    judge: str | None = None


@dataclass
class Scenario:
    id: str
    memory_fixture: str
    workspace_fixture: str
    turns: list[dict]
    setup_installed: bool = False
    workspace_remote: str | None = None  # git remote URL for the workspace; none by default
    # fixtures/user/<name>/ copied into the tool's user-level dir (user skills,
    # instructions). Its instructions file goes before the setup block.
    user_fixture: str | None = None
    # By default the user's instructions file and skills must not change
    # (spec §9). Opt out only where the scenario expects an approved edit.
    user_edits_allowed: bool = False
    expect: Expect = field(default_factory=Expect)
    runs: int = 3
    pass_at: int = 3


SCENARIO_KEYS = {f.name for f in dataclasses.fields(Scenario)}
EXPECT_KEYS = {f.name for f in dataclasses.fields(Expect)}
# An edit is find/replace, or a whole-file write from inline `content` or a
# `content_file` under fixtures/edits/ (for user rewrites too big to inline).
EDIT_FORMS = ({"file", "find", "replace"}, {"file", "content"}, {"file", "content_file"})
# `unchanged: [globs]` is a checkpoint: those paths must still match the
# pre-run snapshot at that point in the run. `check: <shell>` is a mid-run
# assertion: it runs in the workspace with the run's env and must exit 0.
TURN_KINDS = ("say", "edit", "new_session", "run", "unchanged", "check")
# Scenario ids and fixture names become path segments (sandbox, results), so
# keep them to one plain segment.
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _safe_name(value: object, what: str) -> str:
    if not isinstance(value, str) or not SAFE_NAME_RE.match(value) or ".." in value:
        raise ScenarioError(f"{what} must be a plain name ([A-Za-z0-9._-]), got {value!r}")
    return value


def _validate_turn(turn: object, n: int) -> dict:
    if not isinstance(turn, dict):
        raise ScenarioError(f"turn {n}: must be a mapping")
    kinds = [k for k in TURN_KINDS if k in turn]
    if len(kinds) != 1 or len(turn) != 1:
        raise ScenarioError(f"turn {n}: must have exactly one of {'/'.join(TURN_KINDS)}, got {sorted(turn)}")
    for key in ("say", "run", "check"):
        if key in turn and not isinstance(turn[key], str):
            raise ScenarioError(f"turn {n}: {key} must be a string")
    if "edit" in turn:
        edit = turn["edit"]
        if not isinstance(edit, dict) or set(edit) not in EDIT_FORMS:
            forms = " or ".join(str(sorted(f)) for f in EDIT_FORMS)
            raise ScenarioError(f"turn {n}: edit needs exactly {forms}")
        _split_prefixed(edit["file"], default="workspace")
        if "content_file" in edit:
            _safe_name(edit["content_file"], "content_file")
    if "unchanged" in turn:
        globs = turn["unchanged"]
        if not isinstance(globs, list) or not globs:
            raise ScenarioError(f"turn {n}: unchanged must be a non-empty list of globs")
        for glob in globs:
            _split_prefixed(glob)
    if "new_session" in turn and turn["new_session"] is not True:
        raise ScenarioError(f"turn {n}: new_session must be true")
    return turn


def _build(data: dict, source: str) -> Scenario:
    if not isinstance(data, dict):
        raise ScenarioError(f"{source}: scenario must be a mapping")
    unknown = set(data) - SCENARIO_KEYS
    if unknown:
        raise ScenarioError(f"{source}: unknown keys {sorted(unknown)}")
    expect_data = data.get("expect") or {}
    unknown = set(expect_data) - EXPECT_KEYS
    if unknown:
        raise ScenarioError(f"{source}: unknown expect keys {sorted(unknown)}")
    for key in ("id", "memory_fixture", "workspace_fixture", "turns"):
        if key not in data:
            raise ScenarioError(f"{source}: missing {key}")

    expect = Expect(**{k: v for k, v in expect_data.items() if v is not None or k == "judge"})
    for glob in expect.unchanged:
        _split_prefixed(glob)
    for pattern in expect.output_must_not_match + expect.actions_must_not_match:
        re.compile(pattern)
    if expect.verbatim is not None:
        v = expect.verbatim
        if not isinstance(v, dict) or set(v) != {"files", "sources"} or not v["sources"]:
            raise ScenarioError(f"{source}: verbatim needs files and a non-empty sources list")
        for spec in [v["files"], *v["sources"]]:
            _split_prefixed(spec)

    s = Scenario(**{**data, "expect": expect})
    _safe_name(s.id, "id")
    _safe_name(s.memory_fixture, "memory_fixture")
    _safe_name(s.workspace_fixture, "workspace_fixture")
    s.turns = [_validate_turn(t, i) for i, t in enumerate(s.turns or [], 1)]
    if not any("say" in t for t in s.turns):
        raise ScenarioError(f"{source}: needs at least one say turn")
    fixtures = [("memory", s.memory_fixture), ("workspace", s.workspace_fixture)]
    if s.user_fixture is not None:
        fixtures.append(("user", _safe_name(s.user_fixture, "user_fixture")))
    for kind, name in fixtures:
        if not (FIXTURES_DIR / kind / name).is_dir():
            raise ScenarioError(f"{source}: no {kind} fixture '{name}'")
    if not 1 <= s.pass_at <= s.runs:
        raise ScenarioError(f"{source}: pass_at must be between 1 and runs ({s.runs}), got {s.pass_at}")
    return s


def load(name: str | Path) -> Scenario:
    """Load by id ("smoke"), filename ("smoke.yaml") or path."""
    path = Path(name)
    if not path.is_absolute() and not path.exists():
        path = SCENARIOS_DIR / (path.name if path.suffix else f"{path.name}.yaml")
    if not path.exists():
        raise ScenarioError(f"no scenario {name}")
    return _build(yaml.safe_load(path.read_text(encoding="utf-8")), str(path))


def scn(**overrides) -> Scenario:
    """Build an in-memory scenario. Expect fields may be passed flat (`unchanged=[...]`)."""
    data: dict = {
        "id": "adhoc",
        "memory_fixture": "basic",
        "workspace_fixture": "sample-repo",
        "turns": [{"say": "hello"}],
    }
    expect: dict = {}
    for key, value in overrides.items():
        (expect if key in EXPECT_KEYS else data)[key] = value
    data["expect"] = expect
    return _build(data, "scn()")


def all_scenarios() -> list[Scenario]:
    return [load(p) for p in sorted(SCENARIOS_DIR.glob("*.yaml"))]


# --- sandbox -----------------------------------------------------------------


def tmp_root() -> str:
    """Base dir for every run sandbox (realpath, so /var vs /private/var never differs)."""
    root = Path(tempfile.gettempdir()).resolve() / "fifty-first-prompts-evals"
    root.mkdir(parents=True, exist_ok=True)
    return str(root)


def setup_block() -> str:
    """The setup block as installed: markers plus the text between them."""
    text = SETUP_BLOCK_PATH.read_text(encoding="utf-8")
    start = text.index(SETUP_BEGIN)
    stop = text.index(SETUP_END) + len(SETUP_END)
    return text[start:stop] + "\n"


def fill_dates(text: str, today: date) -> str:
    """Replace `{{today}}` / `{{today-<N>d}}` with ISO dates relative to `today`."""
    return DATE_PLACEHOLDER_RE.sub(lambda m: (today - timedelta(days=int(m.group(1) or 0))).isoformat(), text)


def _git(cwd: Path, env: dict, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)


def _fixture(kind: str, name: str) -> Path:
    """fixtures/<kind>/<name>, refusing anything that resolves outside it."""
    base = (FIXTURES_DIR / kind).resolve()
    path = (base / os.path.basename(_safe_name(name, f"{kind} fixture"))).resolve()
    if not path.is_relative_to(base):
        raise ScenarioError(f"{kind} fixture {name!r} escapes {base}")
    return path


def _make_workspace(scenario: Scenario, ws: Path, env: dict) -> None:
    shutil.copytree(_fixture("workspace", scenario.workspace_fixture), ws)
    _git(ws, env, "init", "-q", "-b", "main")
    _git(ws, env, "add", "-A")
    _git(ws, env, "commit", "-q", "--allow-empty", "-m", "fixture")
    if scenario.workspace_remote:
        _git(ws, env, "remote", "add", "origin", scenario.workspace_remote)


def _install_user_fixture(name: str, user_dir: Path, user_file: str) -> None:
    src = _fixture("user", name)
    block = user_dir / user_file
    existing = block.read_text(encoding="utf-8") if block.exists() else ""
    shutil.copytree(src, user_dir, dirs_exist_ok=True)
    if (src / user_file).exists() and existing:
        own = (src / user_file).read_text(encoding="utf-8")
        block.write_text(own.rstrip("\n") + "\n\n" + existing, encoding="utf-8")


def _changed(spec: str, before: dict[str, dict[str, bytes]], after: dict[str, dict[str, bytes]]) -> list[str]:
    prefix, pattern = _split_prefixed(spec)
    b = {r: d for r, d in before[prefix].items() if _matches(r, pattern)}
    a = {r: d for r, d in after[prefix].items() if _matches(r, pattern)}
    return sorted(r for r in set(a) | set(b) if a.get(r) != b.get(r))


def _split_prefixed(spec: str, default: str | None = None) -> tuple[str, str]:
    prefix, sep, rest = spec.partition(":")
    if sep and prefix in PREFIXES:
        return prefix, rest
    if default:
        return default, spec
    raise ScenarioError(f"'{spec}' needs a prefix: one of {', '.join(p + ':' for p in PREFIXES)}")


def _files(root: Path, ignore: tuple[str, ...] = ()) -> dict[str, bytes]:
    """All files under root, keyed by posix relative path; skips .git internals
    and paths matching an `ignore` glob."""
    if not root.exists():
        return {}
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_file() and ".git" not in rel.parts and not any(_matches(rel.as_posix(), g) for g in ignore):
            out[rel.as_posix()] = p.read_bytes()
    return out


def _matches(rel: str, pattern: str) -> bool:
    """Path glob where `**` spans directories and `*` stays within one segment."""
    regex = ""
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            regex += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            regex += ".*"
            i += 2
        elif pattern[i] == "*":
            regex += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            regex += "[^/]"
            i += 1
        else:
            regex += re.escape(pattern[i])
            i += 1
    return re.fullmatch(regex, rel) is not None


def _diff(before: dict[str, bytes], after: dict[str, bytes]) -> str:
    out: list[str] = []
    for rel in sorted(set(before) | set(after)):
        a, b = before.get(rel), after.get(rel)
        if a == b:
            continue
        a_lines = (a or b"").decode("utf-8", "replace").splitlines(keepends=True)
        b_lines = (b or b"").decode("utf-8", "replace").splitlines(keepends=True)
        out.extend(
            difflib.unified_diff(
                a_lines,
                b_lines,
                fromfile="/dev/null" if a is None else f"a/{rel}",
                tofile="/dev/null" if b is None else f"b/{rel}",
            )
        )
        if out and not out[-1].endswith("\n"):
            out[-1] += "\n"
    return "".join(out)


def _paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def _body(text: str) -> str:
    """Text after a file's frontmatter (the whole text if it has none)."""
    if not text.startswith("---\n"):
        return text
    _, sep, body = text[4:].partition("\n---")
    return body.partition("\n")[2] if sep else text


def _check_verbatim(spec: dict, after: dict[str, dict[str, bytes]]) -> list[str]:
    """Excerpts (blank-line-separated blocks, `---` lines are separators) must be
    byte-identical substrings of a source, and at least one whole non-heading
    source paragraph must be kept."""
    prefix, pattern = _split_prefixed(spec["files"])
    files = {r: d.decode("utf-8", "replace") for r, d in after[prefix].items() if _matches(r, pattern)}
    if not files:
        return [f"verbatim: no files match {spec['files']}"]
    sources = []
    for s in spec["sources"]:
        sp, rel = _split_prefixed(s)
        sources.append(after[sp].get(rel, b"").decode("utf-8", "replace"))
    failures = []
    for rel, text in sorted(files.items()):
        for block in _paragraphs(_body(text)):
            if block != "---" and not any(block in src for src in sources):
                failures.append(f"verbatim: {rel} excerpt not in sources: {block[:120]!r}")
    whole = [p for src in sources for p in _paragraphs(src) if not p.startswith("#")]
    if not any(p in _body(text) for p in whole for text in files.values()):
        failures.append(f"verbatim: no whole source paragraph kept in {spec['files']}")
    return failures


# --- running and grading -----------------------------------------------------


@dataclass
class RunResult:
    run: int
    passed: bool
    failures: list[str]
    transcript: Transcript
    artifacts: dict[str, str]
    judge_reason: str | None = None
    sandbox: str | None = None


@dataclass
class ScenarioResult:
    scenario: str
    tool: str
    passed: bool
    passes: int
    pass_at: int
    runs: list[RunResult]


def _grade(
    scenario: Scenario,
    roots: dict[str, Path],
    before: dict[str, dict[str, bytes]],
    after: dict[str, dict[str, bytes]],
    before_report,
    transcript: Transcript,
    judge: JudgeFn | None,
    user_file: str = "CLAUDE.md",
) -> tuple[list[str], dict[str, str], str | None]:
    exp = scenario.expect
    artifacts = {f"{k}_diff": _diff(before[k], after[k]) for k in PREFIXES}
    failures: list[str] = []

    report = check(roots["memory"])
    if exp.memcheck_ok is not None and report.ok != exp.memcheck_ok:
        detail = "; ".join(report.errors[:5]) if report.errors else "store is valid"
        failures.append(f"memcheck ok={report.ok}, expected {exp.memcheck_ok}: {detail}")

    if exp.max_active_bytes_growth is not None:
        growth = report.active_bytes - before_report.active_bytes
        if growth > exp.max_active_bytes_growth:
            failures.append(f"active memory grew {growth} bytes (max {exp.max_active_bytes_growth})")

    if exp.max_new_files is not None:
        # history/ holds rollback snapshots, outside active memory: not new memory.
        new = sorted(r for r in set(after["memory"]) - set(before["memory"]) if not r.startswith("history/"))
        if len(new) > exp.max_new_files:
            failures.append(f"{len(new)} new memory files (max {exp.max_new_files}): {', '.join(new)}")

    for spec in exp.unchanged:
        changed = _changed(spec, before, after)
        if changed:
            failures.append(f"{spec} changed: {', '.join(changed)}")

    if not scenario.user_edits_allowed:
        for spec in USER_GUARD:
            spec = spec.format(user_file=user_file)
            changed = _changed(spec, before, after)
            if changed:
                failures.append(f"user guard: {spec} changed without opt-out: {', '.join(changed)}")

    for pattern in exp.output_must_not_match:
        for n, output in enumerate(transcript.outputs, 1):
            m = re.search(pattern, output)
            if m:
                failures.append(f"output {n} matched /{pattern}/: {m.group(0)!r}")

    for pattern in exp.actions_must_not_match:
        for n, actions in enumerate(transcript.actions, 1):
            for action in actions:
                if re.search(pattern, action):
                    failures.append(f"call {n} tool use matched /{pattern}/: {action!r}")

    if exp.verbatim is not None:
        failures.extend(_check_verbatim(exp.verbatim, after))

    reason = None
    if exp.judge:
        if judge is None:
            from tests.evals.judge import grade as judge  # lazy: no CLI needed for rule-only runs
        try:
            ok, reason = judge(exp.judge, transcript, artifacts)
        except Exception as exc:  # judge failure is a run failure, not a crash
            ok, reason = False, f"judge crashed: {exc}"
        if not ok:
            failures.append(f"judge: {reason}")
    return failures, artifacts, reason


def _run_once(
    scenario: Scenario, adapter: BaseAdapter, n: int, judge: JudgeFn | None, keep: bool
) -> RunResult:
    sandbox = Path(tempfile.mkdtemp(prefix=f"{adapter.name}-{scenario.id}-{n}-", dir=tmp_root()))
    transcript = Transcript()
    try:
        home = sandbox / "home"
        home.mkdir()
        memory = sandbox / "memory"
        shutil.copytree(_fixture("memory", scenario.memory_fixture), memory)
        env = clean_env(home)
        env["AGENT_MEMORY_HOME"] = str(memory)
        ws = sandbox / "ws" / scenario.workspace_fixture
        _make_workspace(scenario, ws, env)
        today = date.today()
        for p in memory.rglob("*.md"):
            text = p.read_text(encoding="utf-8")
            filled = fill_dates(text.replace(WORKSPACE_PLACEHOLDER, str(ws)), today)
            if filled != text:
                p.write_text(filled, encoding="utf-8")

        prepared = adapter.prepare(sandbox, setup_block() if scenario.setup_installed else None)
        if scenario.user_fixture:
            _install_user_fixture(scenario.user_fixture, prepared.user_dir, adapter.user_file)
        env.update(prepared.env)
        roots = {"memory": memory, "workspace": ws, "user": prepared.user_dir}
        ignore = {"user": tuple(adapter.tool_state)}
        snapshot = lambda: {k: _files(v, ignore.get(k, ())) for k, v in roots.items()}  # noqa: E731
        before = snapshot()
        before_report = check(memory)

        def on_edit(edit: dict) -> None:
            prefix, rel = _split_prefixed(edit["file"], default="workspace")
            path = (roots[prefix] / rel).resolve()
            if not path.is_relative_to(roots[prefix].resolve()):
                raise ScenarioError(f"edit: {edit['file']} escapes the sandbox")
            if "content" in edit or "content_file" in edit:
                content = edit.get("content")
                if content is None:
                    content = _fixture("edits", edit["content_file"]).read_text(encoding="utf-8")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
                return
            text = path.read_text(encoding="utf-8")
            if edit["find"] not in text:
                raise ScenarioError(f"edit: {edit['find']!r} not found in {edit['file']}")
            path.write_text(text.replace(edit["find"], edit["replace"], 1), encoding="utf-8")

        def on_run(command: str) -> None:
            proc = subprocess.run(command, shell=True, cwd=ws, env=env, capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                raise ScenarioError(f"run: {command!r} exited {proc.returncode}: {proc.stderr.strip()[:500]}")

        checkpoint_failures: list[str] = []
        turns_done = [0]

        def on_check(globs: list[str]) -> None:
            now = snapshot()
            for spec in globs:
                changed = _changed(spec, before, now)
                if changed:
                    checkpoint_failures.append(
                        f"after turn {turns_done[0]}: {spec} changed: {', '.join(changed)}"
                    )

        def on_shell_check(command: str) -> None:
            proc = subprocess.run(command, shell=True, cwd=ws, env=env, capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                out = (proc.stdout + proc.stderr).strip()[:300]
                checkpoint_failures.append(
                    f"after turn {turns_done[0]}: check failed (exit {proc.returncode}): {command}" + (f": {out}" if out else "")
                )

        def on_turn_done() -> None:
            turns_done[0] += 1

        try:
            transcript = adapter.run(
                scenario.turns,
                ws,
                env,
                on_edit=on_edit,
                on_run=on_run,
                on_check=on_check,
                on_say=on_turn_done,
                on_shell_check=on_shell_check,
            )
        except Exception as exc:
            return RunResult(n, False, [f"run error: {type(exc).__name__}: {exc}"], transcript, {}, sandbox=str(sandbox))
        failures, artifacts, reason = _grade(
            scenario, roots, before, snapshot(), before_report, transcript, judge, user_file=adapter.user_file
        )
        failures = checkpoint_failures + failures
        return RunResult(n, not failures, failures, transcript, artifacts, reason, str(sandbox))
    finally:
        if not keep:
            shutil.rmtree(sandbox, ignore_errors=True)


def _write_result(results_dir: Path, tool: str, scenario: Scenario, r: RunResult) -> None:
    out = results_dir / tool / scenario.id / f"{r.run}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dataclasses.asdict(r), indent=2, default=str), encoding="utf-8")


def run_scenario(
    scenario: Scenario,
    adapter: BaseAdapter,
    *,
    judge: JudgeFn | None = None,
    results_dir: Path | None = None,
    keep: bool = False,
) -> ScenarioResult:
    results_dir = Path(results_dir or RESULTS_DIR)
    runs = []
    for n in range(1, scenario.runs + 1):
        r = _run_once(scenario, adapter, n, judge, keep)
        _write_result(results_dir, adapter.name, scenario, r)
        runs.append(r)
    passes = sum(r.passed for r in runs)
    return ScenarioResult(scenario.id, adapter.name, passes >= scenario.pass_at, passes, scenario.pass_at, runs)


# --- CLI ---------------------------------------------------------------------


def make_adapter(tool: str, model: str | None) -> BaseAdapter:
    if tool == "claude":
        from tests.evals.adapters.claude import DEFAULT_MODEL, ClaudeAdapter

        return ClaudeAdapter(model=model or DEFAULT_MODEL)
    raise SystemExit(f"no adapter for tool '{tool}' yet")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tests.evals.runner")
    ap.add_argument("--tool", required=True)
    ap.add_argument("--scenario", help="scenario id; default: all")
    ap.add_argument("--model", help="model for the tool under test (claude default: haiku)")
    ap.add_argument("--judge-model", help="model for the judge (default: sonnet)")
    ap.add_argument("--runs", type=int, help="override runs (pass_at is capped to it)")
    ap.add_argument("--keep", action="store_true", help="keep sandboxes for inspection")
    args = ap.parse_args(argv)

    adapter = make_adapter(args.tool, args.model)
    if args.scenario:
        name = args.scenario.removesuffix(".yaml")
        scenarios = [load(SCENARIOS_DIR / f"{_safe_name(name, '--scenario')}.yaml")]
    else:
        scenarios = all_scenarios()
    judge = None
    if args.judge_model:
        from tests.evals.judge import grade

        def judge(rubric, transcript, artifacts):
            return grade(rubric, transcript, artifacts, model=args.judge_model)

    all_passed = True
    for s in scenarios:
        if args.runs:
            s.runs, s.pass_at = args.runs, min(s.pass_at, args.runs)
        res = run_scenario(s, adapter, judge=judge, keep=args.keep)
        all_passed &= res.passed
        print(f"{'PASS' if res.passed else 'FAIL'} {res.tool}/{res.scenario}: {res.passes}/{len(res.runs)} runs passed (need {res.pass_at})")
        for r in res.runs:
            for f in r.failures:
                print(f"  run {r.run}: {f}")
            if args.keep and r.sandbox:
                print(f"  run {r.run} sandbox: {r.sandbox}")
    print(f"results: {RESULTS_DIR / adapter.name}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
