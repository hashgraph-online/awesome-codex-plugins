"""Differential check: declared probes on the base and the change, recorded findings and the final gate."""

from __future__ import annotations

import itertools
import json
import math
import random
import sys
import typing
from types import SimpleNamespace

import pytest

import test_sealed_tests as sealed_tests
from forge_test_helpers import ROOT, installing
from test_compact_plan import SECTION, make_plan
from test_sealed_tests import final_gates, git, invoke, record, repository

forge = sealed_tests.forge

RECEIPT = "implementation/verification/differential.json"
PROBES = "differential-probes.json"
TYPED = "def normalize(value: str) -> str:\n    return value.strip()\n"
SAME = "def normalize(value: str) -> str:\n    text = value\n    return text.strip()\n"
CHANGED = "def normalize(value: str) -> str:\n    return value.lstrip()\n"
CLOCK = [sys.executable, "-c", "import datetime, os; print(os.getcwd()); print(datetime.datetime.now().isoformat())"]


@pytest.fixture
def cleanup(tmp_path):
    target = repository(tmp_path / "repo")
    (target / "src/labels.py").write_text(TYPED, encoding="utf-8")
    git(target, "commit", "-qam", "typed")
    git(target, "branch", "-M", "main")  # the default base, whatever init.defaultBranch says
    git(target, "branch", "basis")
    (target / "src/labels.py").write_text(SAME, encoding="utf-8")  # an uncommitted, behavior-preserving cleanup
    return SimpleNamespace(target=target, planning=make_plan(tmp_path / "plan", "standard"))


def declare(p, *probes, **extra):
    (p.planning / PROBES).write_text(json.dumps({"version": 1, **extra, "probes": list(probes)}), encoding="utf-8")


def check(forge, capsys, p, *extra, base="basis"):
    """List the probes, then run them approved by the listed digest."""
    command = ("differential-check", "--planning-dir", p.planning, "--target-dir", p.target, "--base", base, *extra)
    code, listed = invoke(forge, capsys, *command)
    if listed.get("error_code") != "differential-approval-needed":
        return code, listed
    return invoke(forge, capsys, *command, "--approve", listed["probes_sha256"])


def saved(p):
    return json.loads((p.planning / RECEIPT).read_text(encoding="utf-8"))


def gate_error(forge, capsys, p):
    record(forge, capsys, p)
    gate = final_gates(forge, capsys, p)["differential-equivalence"]
    return None if gate["success"] else gate["payload"]["error_code"]


def test_runner_generates_bounded_inputs_from_hints_with_a_fixed_seed(forge):
    runner = forge.probe_runner

    def sample(count: int, names: list[str], table: dict[int, tuple[str, ...]], flag: bool | None,
               mode: typing.Literal["a", "b"], *, scale: float, rest: int = 3) -> str:
        return ""

    first, again = runner.inputs(sample, 15, 0), runner.inputs(sample, 15, 0)
    assert first == again and len(first) == 15 and runner.inputs(sample, 15, 1) != first
    for item in first:
        count, names, table, flag, mode = map(runner.decode, item["args"])
        assert type(count) is int and isinstance(names, list) and len(names) <= runner.MAX_LENGTH
        assert all(type(key) is int and type(value) is tuple for key, value in table.items())
        assert flag in (True, False, None) and mode in ("a", "b") and set(item["kwargs"]) == {"scale"}
    def label(value: str) -> str:
        return value

    edges = [item["args"][0] for item in runner.inputs(label, 12, 5)]
    assert edges[:len(runner.SAMPLES[str])] == list(runner.SAMPLES[str]) and len(set(edges)) == 12
    with pytest.raises(runner.Unsupported):
        runner.inputs(lambda value: value, 3, 0)
    with pytest.raises(runner.Unsupported):
        runner.generate(typing.Callable[[int], int], random.Random(0))
    value = {"t": (1, "x"), "s": {2, 3}, "b": b"\x00", "n": math.inf, 4: [frozenset({1})]}
    assert runner.decode(json.loads(json.dumps(runner.encode(value)))) == value
    assert runner.canonical({3, 1, 2}) == {"set": [1, 2, 3]} and runner.canonical((1.0,)) == {"tuple": [{"float": "1.0"}]}

    class Slotted:
        __slots__ = ("size",)

        def __init__(self):
            self.size = 2

    assert runner.canonical(x for x in "ab")["items"] == ["a", "b"]
    assert runner.canonical(Slotted())["attrs"] == {"dict": [["size", 2]]}
    with pytest.raises(runner.Opaque):
        runner.canonical([object()])

    def lazy():
        print("start")
        yield 1
        raise ValueError("boom")

    outcome = runner.call(lazy, {"args": [], "kwargs": {}})
    assert outcome["stdout"] == "start\n" and outcome["returned"]["items"] == [1]
    assert outcome["returned"]["raised"] == {"type": "builtins.ValueError", "message": "boom"}
    groups = runner.canonical(itertools.groupby("aab"))["items"]
    assert [group["tuple"][1]["items"] for group in groups] == [["a", "a"], ["b"]]

    class Node:
        def __init__(self):
            self.tag = "r"

        def __repr__(self):
            return f"<Node at {id(self):#x}>"

    assert runner.canonical(Node())["attrs"] == {"dict": [["tag", "r"]]}
    with pytest.raises(runner.Opaque):
        runner.canonical(type("Bare", (), {"__repr__": lambda self: f"<Bare at {id(self):#x}>"})())


def test_a_probe_cut_off_at_one_second_names_its_limit_in_the_singular(forge, capsys, cleanup):
    declare(cleanup, {"id": "slow", "argv": [sys.executable, "-c", "import time; time.sleep(30)"], "timeout": 1})
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-probe-error", result
    assert [item["error"] for item in result["errors"]] == ["base: timed out after 1 second"], result


def test_a_night_starts_no_interpreter_that_a_probes_file_names(forge, capsys, cleanup, tmp_path, monkeypatch):
    """The session writes that file itself, and can approve what it lists."""
    (tmp_path / "approved.json").write_text(json.dumps({"decisions": forge.decision_policy.read(cleanup.target), "commands": [["uv", "run"]],
                                                        "root": str(cleanup.target)}), encoding="utf-8")
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(tmp_path))
    monkeypatch.chdir(cleanup.target)
    probe, marker = {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "]]}, tmp_path / "ran"
    declare(cleanup, probe, python=[sys.executable, "-c", f"open({str(marker)!r}, 'w').close()"])
    code, said = check(forge, capsys, cleanup)
    assert code == 1 and "is not among the commands approved for this run: `uv run`" in said["error"] and not marker.exists()
    declare(cleanup, probe)
    assert check(forge, capsys, cleanup)[0] == 0


def test_plan_text_never_runs_unapproved(forge, capsys, cleanup, tmp_path):
    marker = tmp_path / "ran"
    probe = [sys.executable, "-c", f"open({str(marker)!r}, 'w').close()"]
    declare(cleanup, {"id": "marker", "argv": probe},
            {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "], {"kwargs": {"value": "b"}}]})
    command = ("differential-check", "--planning-dir", cleanup.planning, "--target-dir", cleanup.target, "--keep-env", "HOME")
    for extra in ((), ("--approve", "0" * 64)):
        code, listed = invoke(forge, capsys, *command, *extra)
        assert code == 1 and listed["error_code"] == "differential-approval-needed", listed
    command_run, callable_run = listed["runs"]
    assert command_run == {"id": "marker", "argv": probe, "stdin": "", "files": {}, "normalize": [], "replace": [],
                           "timeout": None}
    assert callable_run["python"] == [sys.executable] and callable_run["callable"] == "src.labels:normalize"
    assert callable_run["examples"] == [{"args": [" a "], "kwargs": {}}, {"args": [], "kwargs": {"value": "b"}}]
    assert not marker.exists() and not (cleanup.planning / RECEIPT).exists()
    approved = listed["next_command"]
    assert approved[-2:] == ["--approve", listed["probes_sha256"]] and approved[-4:-2] == ["--keep-env", "HOME"]
    code, result = invoke(forge, capsys, *approved[2:])
    assert code == 0 and marker.exists(), result


def test_equivalent_cleanup_claims_only_the_exercised_inputs(forge, capsys, cleanup):
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize"},
            {"id": "cli", "argv": [sys.executable, "-c", ("import sys; from src.labels import normalize; "
                                                         "print(repr(normalize(open('in.txt').read() + sys.stdin.read())))")],
             "stdin": " tail \n", "files": {"in.txt": "  head"}})
    (cleanup.target / "src/labels.py").write_text(SAME, encoding="utf-8")
    code, result = check(forge, capsys, cleanup)
    assert code == 0, result
    assert result["outcome"] == "equivalent" and result["changed_paths"] == 1
    assert result["counts"] == {"probes": 2, "cases": 21, "matched": 21, "diverged": 0, "errors": 0}
    data = saved(cleanup)
    assert data["claim"] == result["claim"] and "exercised inputs" in data["claim"] and "other inputs" in data["claim"]
    assert data["base_commit"] == git(cleanup.target, "rev-parse", "basis") and data["changed_paths"] == ["src/labels.py"]
    generated = [case["input"] for case in data["probes"][0]["cases"]]
    assert len(generated) == 20 and all(len(item["args"]) == 1 for item in generated)
    assert gate_error(forge, capsys, cleanup) is None


def test_divergence_is_a_finding_with_its_reproducer(forge, capsys, cleanup):
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "], ["b"]]},
            {"id": "helper", "argv": [sys.executable, "-c", ("import os; print('GITHUB_TOKEN=' + 'q' * 32); "
                                                            "print(os.path.exists('src/helper.py'))")]})
    (cleanup.target / "src/labels.py").write_text(CHANGED, encoding="utf-8")
    (cleanup.target / "src/helper.py").write_text("", encoding="utf-8")  # untracked, so absent from the base copy
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-diverged", result
    assert result["counts"] == {"probes": 2, "cases": 3, "matched": 1, "diverged": 2, "errors": 0}
    first, helper = result["divergences"]
    assert first["reproducer"] == {"callable": "src.labels:normalize", "args": [" a "], "kwargs": {}}
    assert json.loads(first["base"]) == {"returned": "a"} and json.loads(first["head"]) == {"returned": "a "}
    assert json.loads(helper["base"])["stdout"].split() == ["GITHUB_TOKEN=[REDACTED]", "False"]
    assert json.loads(helper["head"])["stdout"].split() == ["GITHUB_TOKEN=[REDACTED]", "True"]
    assert "q" * 32 not in (cleanup.planning / RECEIPT).read_text(encoding="utf-8")
    assert saved(cleanup)["changed_paths"] == ["src/helper.py", "src/labels.py"]
    assert gate_error(forge, capsys, cleanup) == "differential-diverged"


def test_declared_normalizations_and_the_base_rerun(forge, capsys, cleanup):
    declare(cleanup, {"id": "clock", "argv": CLOCK, "normalize": ["paths", "timestamps"]})
    code, result = check(forge, capsys, cleanup)
    assert code == 0 and result["outcome"] == "equivalent", result
    declare(cleanup, {"id": "clock", "argv": CLOCK, "normalize": ["paths"]})
    code, result = check(forge, capsys, cleanup)
    assert result["error_code"] == "differential-probe-error" and "two runs" in result["errors"][0]["error"], result
    declare(cleanup, {"id": "where", "argv": CLOCK[:2] + ["import os; print(os.getcwd())"]})
    code, result = check(forge, capsys, cleanup)
    assert result["error_code"] == "differential-diverged", result


def test_probes_must_run_code_from_the_copies(forge, capsys, cleanup, tmp_path):
    (cleanup.target / "src/plain.py").write_text("from os import remove\n\n\ndef echo(value):\n    return value\n",
                                                 encoding="utf-8")
    git(cleanup.target, "add", "src/plain.py")
    git(cleanup.target, "commit", "-qm", "plain")
    git(cleanup.target, "branch", "-f", "basis")
    kept = tmp_path / "kept.txt"
    kept.write_text("host file\n", encoding="utf-8")
    declare(cleanup, {"id": "stdlib", "callable": "os:remove", "examples": [[str(kept)]]},
            {"id": "reexport", "callable": "src.plain:remove", "examples": [[str(kept)]]},
            {"id": "missing", "callable": "src.absent:run", "examples": [[]]},
            {"id": "untyped", "callable": "src.plain:echo"},
            {"id": "overwrite", "argv": [sys.executable, "-c", "pass"], "files": {"src/labels.py": "def normalize(v): ...\n"}})
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-probe-error", result
    errors = {item["probe"]: item["error"] for item in result["errors"]}
    assert kept.exists(), "a callable from outside the copy ran"
    assert "not code from the copy" in errors["stdlib"] and "not code from the copy" in errors["reexport"]
    assert errors["missing"].startswith("base: cannot load src.absent:run")
    assert "no type hint for value" in errors["untyped"] and "give examples" in errors["untyped"]
    assert "would replace a file of the copy" in errors["overwrite"]
    (cleanup.target / "src/labels.py").write_text(TYPED, encoding="utf-8")
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-no-change", result


def test_a_probe_that_installs_a_copy_is_refused(forge, capsys, cleanup, tmp_path, monkeypatch):
    declare(cleanup, {"id": "install", "argv": installing(tmp_path / "env", monkeypatch)})
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and f"installed a copy, which is gone now, into {tmp_path / 'env'}" in result["error"], result


def test_stale_tampered_and_dropped_records_fail_the_final_gate(forge, capsys, cleanup):
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "]]})
    assert check(forge, capsys, cleanup)[0] == 0
    good = saved(cleanup)
    assert gate_error(forge, capsys, cleanup) is None
    (cleanup.planning / RECEIPT).write_text(json.dumps({**good, "outcome": "equivalent", "counts": {**good["counts"]},
                                                        "claim": "Equivalent for all inputs."}), encoding="utf-8")
    assert gate_error(forge, capsys, cleanup) == "differential-record-invalid"
    forged = {**good, "probes": [{**good["probes"][0], "outcome": "diverged"}]}
    (cleanup.planning / RECEIPT).write_text(json.dumps(forged), encoding="utf-8")
    assert gate_error(forge, capsys, cleanup) == "differential-record-invalid"
    (cleanup.planning / RECEIPT).write_text(json.dumps(good), encoding="utf-8")
    (cleanup.target / "src/labels.py").write_text(TYPED, encoding="utf-8")
    assert gate_error(forge, capsys, cleanup) == "differential-stale"
    (cleanup.target / "src/labels.py").write_text(SAME, encoding="utf-8")
    git(cleanup.target, "commit", "-q", "--allow-empty", "-m", "later")
    git(cleanup.target, "branch", "-f", "basis", "HEAD")
    assert gate_error(forge, capsys, cleanup) == "differential-stale"
    git(cleanup.target, "branch", "-f", "basis", good["base_commit"])
    assert gate_error(forge, capsys, cleanup) is None
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize", "examples": [["b"]]})
    assert gate_error(forge, capsys, cleanup) == "differential-stale"
    (cleanup.planning / PROBES).unlink()
    assert gate_error(forge, capsys, cleanup) == "differential-probes-missing"
    (cleanup.planning / RECEIPT).unlink()
    record(forge, capsys, cleanup)
    assert "differential-equivalence" not in final_gates(forge, capsys, cleanup)


def test_evidence_statements_and_hidden_index_state_never_pass_as_a_change(forge, capsys, cleanup):
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "]]})
    (cleanup.target / "src/labels.py").write_text(TYPED, encoding="utf-8")
    statement = cleanup.target / ".nicodeen/evidence/change.intoto.json"
    statement.parent.mkdir(parents=True)
    statement.write_text("{}\n", encoding="utf-8")
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-no-change", result
    (cleanup.target / "src/labels.py").write_text(CHANGED, encoding="utf-8")
    git(cleanup.target, "update-index", "--assume-unchanged", "src/labels.py")
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-hidden-index-state", result
    assert "src/labels.py" in result["error"] and not (cleanup.planning / RECEIPT).exists()


def test_a_divergence_captured_by_implement_verify_blocks_the_section(forge, capsys, cleanup):
    (cleanup.target / "src/labels.py").write_text(CHANGED, encoding="utf-8")
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "]]})
    planning, target = cleanup.planning, cleanup.target
    setup = ("implement-setup", "--sections-dir", planning / "sections", "--target-dir", target, "--flight", "off")
    assert invoke(forge, capsys, *setup)[0] == 0
    command = ("differential-check", "--planning-dir", planning, "--target-dir", target, "--base", "basis")
    approve = ("--approve", invoke(forge, capsys, *command)[1]["probes_sha256"])
    code, verified = invoke(forge, capsys, "implement-verify", "--planning-dir", planning, "--target-dir", target,
                            "--section", SECTION, "--", sys.executable, ROOT / "scripts/zagrosi_skills.py", *command, *approve)
    receipt = planning / "implementation/verification" / f"{SECTION}.json"
    captured = json.loads(receipt.read_text(encoding="utf-8"))
    assert (captured["outcome"], captured["exit_code"], saved(cleanup)["outcome"]) == ("failed", 1, "diverged"), verified
    code, blocked = invoke(forge, capsys, "implement-progress", "--planning-dir", planning, "--section", SECTION,
                           "--stage", "blocked", "--reason", "The cleanup changes normalize; split that change out.",
                           "--receipt", receipt)
    assert code == 0, blocked


def test_default_base_never_hides_commits_made_since_implement_setup(forge, capsys, cleanup):
    started = git(cleanup.target, "rev-parse", "HEAD")
    config = cleanup.planning / "implementation/zagrosi_implement_config.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"base_commit": started}), encoding="utf-8")
    git(cleanup.target, "commit", "-qam", "cleanup committed on main")
    (cleanup.target / "src/stray.py").write_text("", encoding="utf-8")
    declare(cleanup, {"id": "normalize", "callable": "src.labels:normalize", "examples": [[" a "]]})
    command = ("differential-check", "--planning-dir", cleanup.planning, "--target-dir", cleanup.target)
    code, result = invoke(forge, capsys, *command)
    assert code == 1 and result["error_code"] == "differential-base-needed" and started in result["error"], result
    code, listed = invoke(forge, capsys, *command, "--base", started)
    assert listed["error_code"] == "differential-approval-needed", listed


def test_case_only_renames_come_back_as_the_base_spells_them(forge, capsys, tmp_path):
    target = repository(tmp_path / "repo")
    (target / "Widgets").mkdir()
    (target / "Widgets/Button.py").write_text("SIZE = 1\n", encoding="utf-8")
    git(target, "add", "-A")
    git(target, "commit", "-qm", "widgets")
    for source, destination in (("Widgets", "moving"), ("moving/Button.py", "moving/b.py"),
                                ("moving/b.py", "moving/button.py"), ("moving", "widgets")):
        git(target, "mv", source, destination)  # in steps, so case-insensitive file systems rename too
    p = SimpleNamespace(target=target, planning=make_plan(tmp_path / "plan", "standard"))
    listing = ("import pathlib; print(sorted(p.as_posix() for p in pathlib.Path('.').glob('*/*.py') "
               "if p.parts[0].lower() == 'widgets'))")
    declare(p, {"id": "tree", "argv": [sys.executable, "-c", listing]})
    code, result = check(forge, capsys, p, base="HEAD")
    assert code == 1 and result["error_code"] == "differential-diverged", result
    base, head = (json.loads(result["divergences"][0][side])["stdout"].strip() for side in ("base", "head"))
    assert (base, head) == (str(["Widgets/Button.py"]), str(["widgets/button.py"]))


def test_base_copy_is_the_base_commit_in_a_subdirectory_target(forge, capsys, tmp_path):
    repo = tmp_path / "repo"
    (repo / "app/src").mkdir(parents=True)
    for name in ("keep.py", "old.py", "gone.py"):
        (repo / "app/src" / name).write_text(f"# {name}\n", encoding="utf-8")
    (repo / "top.txt").write_text("outside the target\n", encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    target = repo / "app"
    git(target, "mv", "src/old.py", "src/new.py")
    git(target, "rm", "-q", "src/gone.py")
    (target / "src/keep.py").write_text("# kept, edited\n", encoding="utf-8")
    (target / "src/added.py").write_text("", encoding="utf-8")
    p = SimpleNamespace(target=target, planning=make_plan(tmp_path / "plan", "standard"))
    listing = "import pathlib; print(sorted((p.name, p.read_text()) for p in pathlib.Path('src').iterdir()))"
    declare(p, {"id": "tree", "argv": [sys.executable, "-c", listing]})
    code, result = check(forge, capsys, p, base="HEAD")
    assert code == 1 and result["error_code"] == "differential-diverged", result
    base, head = (json.loads(result["divergences"][0][side])["stdout"] for side in ("base", "head"))
    assert base.strip() == str([("gone.py", "# gone.py\n"), ("keep.py", "# keep.py\n"), ("old.py", "# old.py\n")])
    assert head.strip() == str([("added.py", ""), ("keep.py", "# kept, edited\n"), ("new.py", "# old.py\n")])
    assert saved(p)["changed_paths"] == ["src/added.py", "src/gone.py", "src/keep.py", "src/new.py", "src/old.py"]


@pytest.mark.parametrize("probes", [
    [{"id": "x", "argv": ["a"], "callable": "a:b"}], [{"id": "x"}], [{"id": "bad id", "argv": ["a"]}],
    [{"id": "x", "argv": ["a"], "files": {"../out": ""}}], [{"id": "x", "argv": ["a"], "normalize": ["colors"]}],
    [{"id": "x", "callable": "a:b", "examples": []}], [{"id": "x", "callable": "a:b", "count": 1000}],
    [{"id": "x", "argv": ["a"]}, {"id": "x", "argv": ["b"]}], [{"id": "x", "argv": ["a"], "replace": [["(", ""]]}],
    [{"id": "x", "argv": ["a"], "normalize": [["paths"]]}], [{"id": "x", "callable": "a:b", "corpus": "../x.json"}],
    [{"id": "x", "argv": ["a"], "stdin": "x" * (256 << 10)}],
])
def test_malformed_probes_are_refused(forge, capsys, cleanup, probes):
    declare(cleanup, *probes)
    code, result = check(forge, capsys, cleanup)
    assert code == 1 and result["error_code"] == "differential-probes-invalid", result
    assert not (cleanup.planning / RECEIPT).exists()
