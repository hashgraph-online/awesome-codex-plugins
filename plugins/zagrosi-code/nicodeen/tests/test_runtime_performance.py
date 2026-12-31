"""Verify removed work and gate isolation without timing performance assertions."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
import tracemalloc
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

import pytest
from forge_test_helpers import DETACHED_POSIX_ONLY, SCRIPT, git_out, home_env, load_zagrosi_module, write_lean_plan_fixture
from runtime_support import load_entrypoint

requires_interval_timer = pytest.mark.skipif(
    not all(hasattr(signal, name) for name in ("setitimer", "getitimer", "ITIMER_REAL", "SIGALRM")),
    reason="The in-process gate path requires Unix interval timers.",
)


@pytest.fixture
def forge():
    return load_zagrosi_module()


@pytest.fixture
def plan(tmp_path):
    return write_lean_plan_fixture(tmp_path / "plan")


def call_gate(forge, monkeypatch, capsys, tmp_path, command, **kwargs):
    def status(_args):
        return forge.output.print_json(forge.gates.run_internal_gate(command[0], command, **kwargs))

    monkeypatch.setattr(forge.status, "status", status)
    assert forge.entrypoint.main(["status", "--path", str(tmp_path)]) == 0
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("phase", ["preflight", "postflight"])
@requires_interval_timer
def test_local_plan_flights_do_not_start_python_children(forge, monkeypatch, capsys, plan, phase):
    def forbidden(*_args, **_kwargs):
        pytest.fail("A local plan gate started a child process")

    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(forge.child_process, "execute", forbidden)
    args = [phase, "--phase", "plan"]
    args += ["--file", str(plan / "spec.md")] if phase == "preflight" else ["--planning-dir", str(plan)]
    assert forge.entrypoint.main(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["success"]
    assert all(gate["success"] for gate in payload["gates"])


@pytest.mark.parametrize("strict_failure", [False, True])
def test_local_gate_matches_process_payload(forge, monkeypatch, capsys, tmp_path, plan, strict_failure):
    command = ["lint-plan", "--planning-dir", str(tmp_path if strict_failure else plan), "--strict"]
    expected = forge.gates.run_internal_gate("lint-plan", command)
    actual = call_gate(forge, monkeypatch, capsys, tmp_path, command)
    assert actual == expected
    assert actual["success"] is not strict_failure


def test_pretty_flight_and_following_json_are_isolated(forge, capsys, plan):
    assert forge.entrypoint.main(["postflight", "--phase", "plan", "--planning-dir", str(plan), "--pretty"]) == 0
    assert not capsys.readouterr().out.startswith("{")
    assert forge.entrypoint.main(["status", "--path", str(plan)]) == 0
    output = capsys.readouterr().out
    assert len(output.splitlines()) == 1
    assert json.loads(output)["success"]
    assert forge.session._CLI_CONTEXT.get() is None
    assert forge.session._GATE_STREAMS.get() is None


@pytest.mark.parametrize("failure", ["invalid-args", "exception", "exit-after-output", "no-output"])
@requires_interval_timer
def test_local_gate_failures_restore_streams_cwd_and_timer(forge, monkeypatch, capsys, tmp_path, failure):
    original_cwd, original_stdout, original_stderr = Path.cwd(), sys.stdout, sys.stderr
    original_handler = signal.getsignal(signal.SIGALRM)

    def doctor(_args):
        if failure == "no-output":
            return 0
        forge.output.print_json({"success": True})
        if failure == "exit-after-output":
            raise SystemExit(3)
        raise RuntimeError("test command failed")

    monkeypatch.setattr(forge.doctor, "doctor", doctor)
    command = ["doctor", "--depth", "invalid"] if failure == "invalid-args" else ["doctor"]
    gate = call_gate(forge, monkeypatch, capsys, tmp_path, command)
    assert not gate["success"]
    assert Path.cwd() == original_cwd
    assert sys.stdout is original_stdout and sys.stderr is original_stderr
    assert signal.getsignal(signal.SIGALRM) is original_handler
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    assert forge.session._CLI_CONTEXT.get() is None
    assert forge.session._GATE_STREAMS.get() is None


@requires_interval_timer
def test_local_gate_timeout_retains_failure_contract(forge, monkeypatch, capsys, tmp_path):
    set_timer = signal.setitimer
    original_handler = signal.getsignal(signal.SIGALRM)

    def short_timer(kind, seconds, interval=0):
        return set_timer(kind, min(seconds, 0.01), interval)

    def doctor(_args):
        time.sleep(1)
        return forge.output.print_json({"success": True})

    monkeypatch.setattr(signal, "setitimer", short_timer)
    monkeypatch.setattr(forge.doctor, "doctor", doctor)
    gate = call_gate(forge, monkeypatch, capsys, tmp_path, ["doctor"])
    assert not gate["success"]
    assert gate["returncode"] == 124
    assert gate["payload"]["error_code"] == "gate-timeout"
    assert gate["payload"]["timeout_seconds"] == 120
    assert signal.getsignal(signal.SIGALRM) is original_handler
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)


@pytest.mark.parametrize("kind", [
    "custom-cwd", "timeout", "writer", "relative-path",
    pytest.param("alarm", marks=requires_interval_timer),
])
def test_unsafe_or_explicit_gate_calls_keep_process_semantics(forge, monkeypatch, capsys, tmp_path, kind):
    calls = []

    def process(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, '{"success":true}\n', "")

    monkeypatch.setattr(subprocess, "run", process)
    command, kwargs = ["doctor"], {}
    if kind == "custom-cwd":
        kwargs["cwd"] = tmp_path
    elif kind == "timeout":
        kwargs["timeout_seconds"] = 9
    elif kind == "writer":
        command = ["traceability", "--planning-dir", str(tmp_path), "--write"]
    elif kind == "relative-path":
        command = ["status", "--path", "."]
    else:
        signal.setitimer(signal.ITIMER_REAL, 60)
    try:
        gate = call_gate(forge, monkeypatch, capsys, tmp_path, command, **kwargs)
        assert gate["success"]
        assert len(calls) == 1
        assert calls[0][0][2:] == [*command, "--full-output"]
        assert calls[0][1]["timeout"] == (9 if kind == "timeout" else 120)
        if kind == "custom-cwd":
            assert calls[0][1]["cwd"] == tmp_path
        if kind == "alarm":
            assert signal.getitimer(signal.ITIMER_REAL)[0] > 0
    finally:
        if kind == "alarm":
            signal.setitimer(signal.ITIMER_REAL, 0)


@requires_interval_timer
def test_mixed_batch_retains_concurrent_processes_and_input_order(forge, monkeypatch, capsys, tmp_path):
    barrier = threading.Barrier(2)
    threads = set()

    def process(argv, **_kwargs):
        assert argv[2] != "doctor"
        threads.add(threading.get_ident())
        assert forge.session._CLI_CONTEXT.get() is None
        barrier.wait(timeout=2)
        return subprocess.CompletedProcess(argv, 0, '{"success":true}\n', "")

    def doctor(_args):
        assert threading.current_thread() is threading.main_thread()
        return forge.output.print_json({"success": True})

    def status(_args):
        gates = forge.gates.run_internal_gate_batch([
            ("doctor", ["doctor"], True),
            ("report", ["report", "--planning-dir", str(tmp_path)], False),
            ("forge-score", ["forge-score", "--planning-dir", str(tmp_path), "--write-history"], True),
        ])
        return forge.output.print_json({"gates": gates})

    monkeypatch.setattr(subprocess, "run", process)
    monkeypatch.setattr(forge.status, "status", status)
    monkeypatch.setattr(forge.doctor, "doctor", doctor)
    assert forge.entrypoint.main(["status", "--path", str(tmp_path)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [gate["name"] for gate in payload["gates"]] == ["doctor", "report", "forge-score"]
    assert len(threads) == 2


def test_nonmain_invocation_uses_one_worker_without_changing_signal_handlers(forge, monkeypatch, capsys, plan):
    calls = []
    execute = forge.child_process.execute

    def process(argv, *args, **kwargs):
        calls.append(argv)
        return execute(argv, *args, **kwargs)

    def forbidden(*_args, **_kwargs):
        pytest.fail("A worker thread attempted to manage process signal handlers")

    monkeypatch.setattr(forge.child_process, "execute", process)
    monkeypatch.setattr(signal, "setitimer", forbidden, raising=False)
    with ThreadPoolExecutor(max_workers=1) as executor:
        result = executor.submit(forge.entrypoint.main, ["postflight", "--phase", "plan", "--planning-dir", str(plan)]).result()
    assert result == 0
    assert len(calls) == 1 and calls[0][2] == "gate-batch"
    assert json.loads(capsys.readouterr().out)["success"]
    assert forge.session._CLI_CONTEXT.get() is None


def test_platform_without_interval_timer_uses_process_fallback(forge, monkeypatch, capsys, tmp_path):
    calls = []

    def process(argv, **kwargs):
        calls.append(kwargs["timeout"])
        return subprocess.CompletedProcess(argv, 0, '{"success":true}\n', "")

    monkeypatch.delattr(signal, "setitimer", raising=False)
    monkeypatch.setattr(subprocess, "run", process)
    assert call_gate(forge, monkeypatch, capsys, tmp_path, ["doctor"])["success"]
    assert calls == [120]


@requires_interval_timer
def test_local_postflight_builds_one_parser_and_reads_each_file_once(forge, monkeypatch, capsys, plan):
    reads, parsers = Counter(), []
    original_read, original_parser = Path.read_text, forge.cli.build_parser

    def read(path, *args, **kwargs):
        reads[path.absolute()] += 1
        return original_read(path, *args, **kwargs)

    def parser():
        parsers.append(True)
        return original_parser()

    monkeypatch.setattr(Path, "read_text", read)
    monkeypatch.setattr(forge.cli, "build_parser", parser)
    assert forge.entrypoint.main(["postflight", "--phase", "plan", "--planning-dir", str(plan)]) == 0
    assert json.loads(capsys.readouterr().out)["success"]
    assert len(parsers) == 1
    assert reads[plan / "codex-plan.md"] == 1
    assert reads[plan / "sections" / "section-01-lean-default.md"] == 1


def test_read_cache_detects_same_length_rewrite_and_does_not_cross_invocations(forge, monkeypatch, capsys, tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("old")
    reads = []
    original_read = Path.read_text

    def read(target, *args, **kwargs):
        if target == path:
            reads.append(True)
        return original_read(target, *args, **kwargs)

    def status(_args):
        assert forge.storage.read_text(path) == forge.storage.read_text(path) == "old"
        old_stat = path.stat()
        path.write_text("new")
        os.utime(path, ns=(old_stat.st_atime_ns, old_stat.st_mtime_ns))
        assert forge.storage.read_text(path) == "new"
        return forge.output.print_json({"success": True})

    monkeypatch.setattr(Path, "read_text", read)
    monkeypatch.setattr(forge.status, "status", status)
    assert forge.entrypoint.main(["status", "--path", str(tmp_path)]) == 0
    assert len(reads) == 2
    path.write_text("old")
    assert forge.entrypoint.main(["status", "--path", str(tmp_path)]) == 0
    assert len(reads) == 4
    assert forge.session._CLI_CONTEXT.get() is None
    capsys.readouterr()


@DETACHED_POSIX_ONLY
def test_detached_handoff_retains_exact_shape_and_bypasses_runtime_cache(forge, monkeypatch, capsys, tmp_path):
    section = next(iter(forge.detached_contract.HANDOFF_SECTION_CONTRACTS))

    def handoff(_args):
        assert forge.session._CLI_CONTEXT.get()["texts"] is None
        assert not forge.session._CLI_CONTEXT.get()["local_gates"]
        return forge.output.print_json({"success": True})

    monkeypatch.setattr(forge.handoff, "detached_implement_evidence_handoff", handoff)
    command = ["implement-evidence-handoff", "--implementation-root", str(tmp_path), "--section", section]
    assert forge.entrypoint.main([*command, "--pretty"]) == 2
    assert capsys.readouterr().out == ""
    assert forge.entrypoint.main(command) == 0
    assert json.loads(capsys.readouterr().out)["success"]
    assert forge.session._CLI_CONTEXT.get() is None


def test_the_loader_asks_for_no_more_than_the_sources_hold():
    """Windows goes through every page of the buffer that a read asks for. With 16 MiB for each source, every command started
    more than a second later."""
    entrypoint = load_entrypoint(SCRIPT)
    tracemalloc.start()
    try:
        entrypoint.load_runtime()
        kept, most = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert most - kept < 1 << 19


# The hooks of one turn that a project can have, and what each may do when nothing changed: KiB of nicodeen's sources to compile,
# which every start does anew, and programs to start. People wait for them at every prompt and command. So before you raise a
# number, load what few calls need in the function that needs it. A run's own hooks still load the whole command line.
TURN = {"check-start": (195, 9), "undo": (180, 12), "permission": (110, 0), "undo-command": (55, 0), "guard": (340, 0),
        "brief": (175, 0), "check": (195, 9)}
EVENTS = {"check-start": ("UserPromptSubmit", {"prompt": "go on"}), "undo": ("UserPromptSubmit", {"prompt": "go on"}),
          "permission": ("PermissionRequest", {}), "undo-command": ("PreToolUse", {}), "guard": ("PreToolUse", {}),
          "brief": ("PostToolUse", {}), "check": ("Stop", {})}
# Runs the helper as a program and says on the last line of stderr what it did.
WATCHED = """
import json, runpy, sys, tracemalloc
did = {"opened": [], "compiled": [], "started": []}
def watch(event, args):
    if event == "open":
        did["opened"].append(str(args[0]))
    elif event == "compile" and isinstance(args[0], bytes):
        did["compiled"].append((str(args[1]), len(args[0])))
    elif event == "subprocess.Popen":
        did["started"].append(str(args[1])[-80:])
sys.addaudithook(watch)
tracemalloc.start()
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    did.update(modules=sorted(sys.modules), memory=tracemalloc.get_traced_memory()[1])
    print(json.dumps(did), file=sys.stderr)
"""


def test_the_hooks_of_a_turn_do_little_before_they_answer(forge, tmp_path):
    """What makes a start slow is counted here, as a clock would also tell of the computer: sources read and compiled, modules
    of Python loaded, programs started and memory asked for."""
    root = tmp_path / "app"
    root.mkdir()
    (root / "a.txt").write_text("one\n")
    git_out(root, "init", "-q")
    sources = SCRIPT.parent / "forge"

    def call(hook):
        name, more = EVENTS[hook]
        event = {"session_id": "s1", "cwd": str(root), "hook_event_name": name, "tool_name": "Bash", "tool_input": {"command": "ls"}, **more}
        project = [] if hook == "permission" else ["--host", "claude", "--target-dir", str(root)]
        ran = subprocess.run([sys.executable, "-I", "-S", "-c", WATCHED, str(SCRIPT), "hooks", "run", hook, *project,
                              *(["--check", "exit 0"] if hook == "check" else [])], input=json.dumps(event).encode(), capture_output=True,
                             cwd=root, env=home_env(tmp_path / "home"), timeout=60)
        assert (ran.returncode, ran.stdout) == (0, b""), ran.stderr.decode()
        return json.loads(ran.stderr.splitlines()[-1])

    for hook in ("check-start", "undo"):  # The first turn in a project makes what later ones find.
        call(hook)
    every = sorted(PurePosixPath(name).name for name in forge.package.MODULE_NAMES)
    for hook, (size, programs) in TURN.items():
        did = call(hook)
        read = [Path(name) for name in did["opened"] if name.endswith(".py")]
        assert sorted(name.name for name in read if not name.is_absolute() or sources in name.parents) == every, f"{hook} reads each source once"
        compiled = {name: length for name, length in did["compiled"] if sources in Path(name).parents}
        most = sorted(compiled, key=compiled.get, reverse=True)
        assert sum(compiled.values()) <= size * 1024, f"{hook} compiles {sum(compiled.values()) / 1024:.0f} KiB: {most}"
        assert len(did["started"]) <= programs, f"{hook} starts {did['started']}"
        others = [name for name in did["modules"] if "_runtime" not in name]
        assert len(others) <= 155 and "importlib.abc" not in others, f"{hook} loads {len(others)} modules of Python: {others}"
        assert did["memory"] < 1 << 24, f"{hook} holds {did['memory'] >> 20} MiB at once"
