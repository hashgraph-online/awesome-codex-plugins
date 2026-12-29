"""Workers with nobody watching: how each host is started, what its output says, and what becomes of one that is stopped, killed or stuck."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from itertools import pairwise
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import pytest

from attestation_support import PLAN, forge as load
from forge_test_helpers import run_raw
from parallel_support import Hosts, Part, desk, parallel, plan_repo, until, write_files
from runtime_support import runtime_scope
from test_usage_lines import assistant, lines

ONE, TWO = "section-01-one", "section-02-two"
PARTS = {ONE: Part(("src/one.py", "tests/test_one.py"))}


@pytest.fixture(scope="module")
def runtime():
    with runtime_scope():
        yield load()


@pytest.fixture
def hosts(tmp_path, monkeypatch):
    return Hosts(tmp_path / "bin", monkeypatch)


@pytest.fixture
def repo(tmp_path):
    return plan_repo(tmp_path, PARTS)


def launch(runtime, repo: Path, *args: str, host: str = "claude") -> dict:
    return parallel(runtime, repo, "start", "--launch", "--host", host, *args)


def stage(runtime, repo: Path) -> dict:
    return parallel(runtime, repo, "status")["sections"][0]


def ended(runtime, repo: Path) -> dict:
    return until(lambda: (row := stage(runtime, repo))["now"] not in {"works", "quiet"} and row)


def half_built(runtime, repo: Path, hosts: Hosts) -> dict:
    """Wait until an agent wrote the first half of its section; what it told about itself."""
    until(lambda: (path := desk(repo, ONE) / "src/one.py").is_file() and path.read_text() == "half\n")
    return hosts.log(ONE)[-1]


def gone(process: int) -> bool:
    if os.name == "nt":
        listed = subprocess.run(["tasklist", "/FI", f"PID eq {process}", "/NH"], capture_output=True, text=True).stdout
        return str(process) not in listed
    try:
        os.kill(process, 0)
    except ProcessLookupError:
        return True
    return False


def test_supervisor_outlives_the_command(runtime, repo, hosts):
    """The command that starts an agent ends at once, and the agent works on until it reports."""
    done = run_raw("parallel", "start", "--launch", "--host", "claude", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--model", "some-model",
                   "--", "--max-budget-usd", "3")
    assert done.returncode == 0, done.stdout + done.stderr
    row = ended(runtime, repo)
    assert (row["now"], row["models"], row["read"], row["cached"], row["wrote"], row["cost"]) == ("ended", ["fake-model-1"], 1000, 900, 50, 0.25)
    assert parallel(runtime, repo, "check")["sections"] == [{"section": ONE, "open": []}]
    log = hosts.log(ONE)
    assert len(log) == 1 and log[0]["worker"] == "1" and log[0]["args"][-4:] == ["--model", "some-model", "--max-budget-usd", "3"]


def test_an_agent_does_not_take_itself_for_its_coordinator(runtime, repo, hosts, monkeypatch):
    for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "ANTHROPIC_API_KEY", "CLAUDE_CONFIG_DIR", "HOME_OF_TESTS"):
        monkeypatch.setenv(name, "1")
    launch(runtime, repo)
    ended(runtime, repo)
    assert hosts.log(ONE)[0]["own"] == ["CLAUDE_CONFIG_DIR"]
    assert set(runtime.parallel_hosts.environment(dict(os.environ))) >= {"ANTHROPIC_API_KEY", "HOME_OF_TESTS", "PATH"}


@pytest.mark.parametrize("host", ("claude", "codex"))
def test_killed_worker_is_dead_and_resumes(runtime, repo, hosts, host):
    """Its files stay, and the same conversation goes on with them."""
    hosts.play(one=["hang", "build"])
    launch(runtime, repo, host=host)
    first = half_built(runtime, repo, hosts)
    assert stage(runtime, repo)["now"] == "works"
    os.kill(first["pid"], getattr(signal, "SIGKILL", signal.SIGTERM))
    row = ended(runtime, repo)
    assert (row["now"], row["says"]) == ("goes on", "its agent is gone without a word")
    parallel(runtime, repo, "resume", "--section", "one", "--say", "Use small letters.")
    row = ended(runtime, repo)
    assert row["now"] == "ended" and parallel(runtime, repo, "check")["success"]
    first, second = hosts.log(ONE)
    assert second["again"] and "You were interrupted" in second["asked"] and "The coordinator says: Use small letters." in second["asked"]
    assert (first["args"][-1] in second["args"]) if host == "claude" else second["args"][-2].startswith("thread-")


def test_resume_can_start_over_with_another_host(runtime, repo, hosts):
    hosts.play(one=["hang", "build"])
    launch(runtime, repo)
    half_built(runtime, repo, hosts)
    refused = parallel(runtime, repo, "resume", "--section", "one", "--host", "codex", code=1)
    assert "is being built. Stop it first" in refused["error"]
    assert parallel(runtime, repo, "stop", "--section", "one")["stopped"] == [ONE]
    parallel(runtime, repo, "resume", "--section", "one", "--host", "codex", "--model", "other")
    ended(runtime, repo)
    second = hosts.log(ONE)[1]
    assert second["host"] == "codex" and not second["again"] and second["asked"].startswith("Read ") and "other" in second["args"]
    page = (desk(repo, ONE) / PLAN / f"implementation/verification/parallel/{ONE}-worker.md").read_text(encoding="utf-8")
    assert "## Still open" in page and "- You were interrupted. Go on from what is in your folder." in page


@pytest.mark.parametrize("play", ("hang", "deaf", "outlive"))
def test_stop_ends_the_whole_group(runtime, repo, hosts, play):
    """An agent ends with what it started, also when it does not listen, and when that has a session of its own, as Codex gives it."""
    hosts.play(one=[play])
    launch(runtime, repo)
    first = half_built(runtime, repo, hosts)
    child = int(until(lambda: (path := hosts.folder / "child").is_file() and path.read_text()))
    assert not gone(first["pid"]) and not gone(child)
    assert parallel(runtime, repo, "stop")["stopped"] == [ONE]
    until(lambda: gone(first["pid"]) and gone(child), 10)
    row = stage(runtime, repo)
    assert (row["now"], row["says"]) == ("yours to decide", "it was stopped") and (desk(repo, ONE) / "src/one.py").read_text() == "half\n"


@pytest.mark.skipif(os.name == "nt", reason="Windows does not say who started a program that has outlived its agent")
def test_a_server_that_an_agent_leaves_behind_ends_with_it(runtime, repo, hosts):
    """One in its folder would keep its port and write on there. What works elsewhere can be a daemon that others use too."""
    hosts.play(one=["leave"])
    launch(runtime, repo)
    ended(runtime, repo)
    server, deaf, daemon = (int((hosts.folder / name).read_text()) for name in ("server", "deaf", "daemon"))
    try:
        assert (gone(server), gone(deaf), gone(daemon)) == (True, True, False)
    finally:
        os.kill(daemon, signal.SIGKILL)


def test_an_agent_that_was_stopped_first_never_starts(runtime, repo, hosts, monkeypatch):
    """The process that watches it reads that before it starts anything."""
    detach = runtime.parallel_worker._detach

    def stopped(argv: list[str], folder: Path) -> subprocess.Popen:
        (folder / "stop").touch()
        return detach(argv, folder)
    monkeypatch.setattr(runtime.parallel_worker, "_detach", stopped)
    launch(runtime, repo)
    row = ended(runtime, repo)
    assert (row["now"], row["says"]) == ("yours to decide", "it was stopped") and hosts.log(ONE) == []


def test_an_agent_that_is_too_late_never_starts(runtime, repo, hosts, monkeypatch):
    """On a busy machine it could else begin beside the one that comes after it."""
    late: list[tuple[list[str], Path]] = []

    def keep(argv: list[str], folder: Path) -> SimpleNamespace:
        (folder / "err.log").touch()
        late.append((argv, folder))
        return SimpleNamespace(poll=lambda: None)
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_worker, "BEGIN_SECONDS", 0)
        patch.setattr(runtime.parallel_worker, "_detach", keep)
        said = parallel(runtime, repo, "start", "--launch", "--host", "claude", code=1)
    assert said["not_in"] == {ONE: "it could not start: its agent did not start"}
    status = parallel(runtime, repo, "status")
    assert status["sections"][0]["says"] == said["not_in"][ONE] and {"try again", "start it with Codex"} <= set(status["decide"][0]["ways"])
    runtime.parallel_worker._detach(*late[0])
    until(lambda: (late[0][1] / "exit.json").is_file())
    assert hosts.log(ONE) == []
    parallel(runtime, repo, "resume", "--section", "one")
    assert ended(runtime, repo)["now"] == "ended" and len(hosts.log(ONE)) == 1


def test_time_that_the_computer_slept_does_not_count(runtime, repo, hosts, monkeypatch):
    """One of its two clocks stands still then."""
    launch(runtime, repo)
    ended(runtime, repo)
    run = runtime.parallel_ledger.find(repo / PLAN, repo)
    worker = run.workers[ONE]
    folder, looks = run.files(worker, worker.attempts[0]), iter([0])  # It sleeps for an hour after the first look at the clock.
    monkeypatch.setattr(runtime.parallel_worker, "time", SimpleNamespace(sleep=time.sleep, monotonic=time.monotonic, time=lambda: time.time() + next(looks, 3600)))
    job = {**json.loads((folder / "job.json").read_text()), "argv": [sys.executable, "-c", "import time; time.sleep(1)"]}
    with (folder / "alive.lock").open("a+b") as alive:
        assert runtime.parallel_worker._watch(folder, job, alive.fileno()) == (0, "")
    over = datetime.fromisoformat(worker.attempts[0].started_at) + timedelta(minutes=62)
    (folder / "exit.json").write_text(json.dumps({"code": 0, "why": "", "at": over.isoformat()}))
    assert round(runtime.parallel_worker.minutes(run, worker, worker.attempts[0]), 1) == 2


def test_a_computer_that_wakes_up_shows_no_quiet_agent(runtime, repo, hosts):
    """What the agent wrote is as old as the sleep was long, until whoever watches it notes how long that was."""
    launch(runtime, repo)
    ended(runtime, repo)
    run, before = runtime.parallel_ledger.find(repo / PLAN, repo), datetime.now().astimezone() - timedelta(hours=1)
    attempt = replace(run.workers[ONE].attempts[0], started_at=before.isoformat())
    runtime.parallel_ledger.change(run, ONE, attempts=[attempt])
    folder = run.files(run.workers[ONE], attempt)
    (folder / "exit.json").unlink()
    for path in folder.iterdir():
        os.utime(path, (before.timestamp(),) * 2)

    def wake() -> None:
        (folder / "slept.json").write_text('{"seconds": 3500}')
        os.utime(folder / "alive.lock")
    with (folder / "alive.lock").open("a+b") as alive, runtime.storage.exclusive_lock(alive.fileno(), 5, TimeoutError):
        assert runtime.parallel_worker.pulse(run, run.workers[ONE]).now == "quiet"
        timer = threading.Timer(0.2, wake)
        timer.start()
        assert runtime.parallel_worker.pulse(run, run.workers[ONE]).now == "works"
        timer.join()


def test_a_clock_that_was_set_back(runtime, repo, hosts):
    """The end of an agent lies in the future then, and still one look at what it did is enough."""
    launch(runtime, repo)
    ended(runtime, repo)
    run = runtime.parallel_ledger.find(repo / PLAN, repo)
    later = datetime.now().astimezone() + timedelta(hours=2)
    (run.files(run.workers[ONE], run.workers[ONE].attempts[0]) / "exit.json").write_text(json.dumps({"code": 0, "why": "", "at": later.isoformat()}))
    assert parallel(runtime, repo, "check")["success"] and stage(runtime, repo)["says"].startswith("nothing is open")


def test_a_lock_is_seen_where_nobody_may_write(runtime, tmp_path):
    """The sandbox of a host keeps its commands from writing in the folder of Git, and `status` runs there as well."""
    path = tmp_path / "alive.lock"
    with path.open("a+b") as alive, runtime.storage.exclusive_lock(alive.fileno(), 5, TimeoutError):
        path.chmod(0o444)
        assert runtime.parallel_marker.locked(path)
    assert not runtime.parallel_marker.locked(path)
    path.chmod(0o644)


def test_what_an_agent_started_is_found_without_ps(runtime, tmp_path, monkeypatch):
    """Small images of Linux have none. The name of a program can hold anything, and one can end between two looks."""
    write_files(tmp_path, {"12/stat": "12 (a b) c) S 7 12 12 0", "13/stat": "13 (sh) S 12 13 13 0", "14/stat": "", "self/stat": "15 (x) S 12", "fs/stat": "x"})
    assert sorted(runtime.parallel_processes._processes(tmp_path)) == [("12", "7"), ("13", "12")]
    monkeypatch.setattr(runtime.parallel_processes, "_processes", lambda: iter([("PID", "PPID"), ("12", "7"), ("13", "12"), ("14", "x"), ("20", "1")]))
    assert runtime.parallel_processes._below(7) == [12, 13]


def test_tokens_come_from_the_hosts_own_log(runtime, repo, hosts, monkeypatch, tmp_path):
    """It has those of an agent that was killed before it printed any, and each request once."""
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude-home"))
    hosts.play(one=["hang"])
    launch(runtime, repo)
    half_built(runtime, repo, hosts)
    parallel(runtime, repo, "stop")
    session = runtime.parallel_ledger.find(repo / PLAN, repo).workers[ONE].attempts[0].session
    first, second = assistant("m1", "2026-12-24T01:00:00Z", 1), assistant("m2", "2026-12-24T01:01:00Z", 7)
    lines(tmp_path / f"claude-home/projects/-repo/{session}.jsonl", first, {**first, "message": {**first["message"]}}, second)
    row = stage(runtime, repo)
    assert (row["read"], row["cached"], row["wrote"], row["unpriced"]) == (230, 200, 8, ["claude"])


def test_an_agent_ends_when_its_time_is_over(runtime, repo, hosts):
    hosts.play(one=["hang"])
    launch(runtime, repo, "--minutes", "0.05")
    first = until(lambda: hosts.log(ONE))[0]
    row = ended(runtime, repo)
    assert (row["now"], row["says"]) == ("goes on", "its 0.05 minutes were over") and gone(first["pid"])


@pytest.mark.parametrize(("play", "now", "says"), (
    ("limit", "yours to decide", "its host is at a limit: You've hit your usage limit. It resets at 5pm."),
    ("broken", "goes on", "its host reports API Error: 500"),
    ("ask", "yours to decide", "it asks: Which one is right?"),
))
def test_what_an_agent_ended_with(runtime, repo, hosts, play, now, says):
    hosts.play(one=[play])
    launch(runtime, repo)
    row = ended(runtime, repo)
    assert (row["now"], row["says"]) == (now, says)


def test_a_silent_agent_is_shown_and_left_alone(runtime, repo, hosts, monkeypatch):
    hosts.play(one=["hang"])
    launch(runtime, repo)
    half_built(runtime, repo, hosts)
    monkeypatch.setattr(runtime.parallel_worker, "QUIET_MINUTES", 0)
    status = parallel(runtime, repo, "status")
    assert status["sections"][0]["now"] == "quiet" and list(status["decide"][0]["ways"]) == ["end it"]
    parallel(runtime, repo, "stop")


def test_a_host_that_cannot_start_is_named(runtime, repo, hosts, monkeypatch):
    broken = hosts.folder / ("claude.cmd" if os.name == "nt" else "claude")
    broken.write_text("@exit /b 3\n" if os.name == "nt" else "#!/bin/sh\necho 'no such option' >&2\nexit 3\n")
    launch(runtime, repo)
    row = ended(runtime, repo)
    assert row["now"] == "goes on" and row["says"].startswith("its agent is gone without a word") and (os.name == "nt" or "no such option" in row["says"])
    which = shutil.which
    monkeypatch.setattr(runtime.parallel_hosts.shutil, "which", lambda name, **more: None if name == "claude" else which(name, **more))
    assert parallel(runtime, repo, "resume", "--section", "one", code=1)["not_in"][ONE].startswith("it could not start: Claude Code is not installed here")


# What a host prints

def told(runtime, tmp_path: Path, host: str, *events: dict | str, errors: str = ""):
    output = tmp_path / "out.jsonl"
    output.write_text("\n".join(event if isinstance(event, str) else json.dumps(event) for event in events), encoding="utf-8")
    (tmp_path / "err.log").write_text(errors)
    return runtime.parallel_hosts.read(host, output, tmp_path / "err.log")


def message(number: int, text: str = "", **usage) -> dict:
    return {"type": "assistant", "message": {"id": f"msg_{number}", "content": [{"type": "text", "text": text}] if text else [], "usage": usage}}


def test_what_claude_prints(runtime, tmp_path):
    init = {"type": "system", "subtype": "init", "session_id": "s-1", "model": "claude-x"}
    first = message(1, "Looking.", input_tokens=5, cache_read_input_tokens=10, output_tokens=1)
    said = told(runtime, tmp_path, "claude", init, first, message(1, input_tokens=5, cache_read_input_tokens=10, output_tokens=7), "not json", '{"type": "assist')
    assert (said.session, said.model, said.read, said.cached, said.wrote, said.said, said.over, said.begun) == ("s-1", "claude-x", 15, 10, 7, "Looking.", False, True)
    result = {"type": "result", "subtype": "success", "is_error": False, "result": "Done.", "total_cost_usd": 0.5, "session_id": "s-1",
              "usage": {"input_tokens": 1, "cache_creation_input_tokens": 2, "cache_read_input_tokens": 3, "output_tokens": 4},
              "permission_denials": [{"tool_name": "Bash", "tool_input": {"command": "git commit"}}]}
    said = told(runtime, tmp_path, "claude", init, first, result)
    assert (said.read, said.cached, said.wrote, said.cost, said.said, said.error, said.over, said.refused) == (6, 3, 4, 0.5, "Done.", "", True, ("Bash(git commit)",))
    failed = {**result, "is_error": True, "result": "You've hit your session limit"}
    assert told(runtime, tmp_path, "claude", init, first, failed).barred == "its host is at a limit: You've hit your session limit"
    assert told(runtime, tmp_path, "claude", {**failed, "result": "", "subtype": "error_max_turns"}).error == "error_max_turns"
    assert not told(runtime, tmp_path, "claude", {**result, "result": "I raised the rate limit of the API."}).barred


def test_what_codex_prints(runtime, tmp_path):
    begin, warning = {"type": "thread.started", "thread_id": "t-1"}, {"type": "item.completed", "item": {"type": "error", "message": "unstable"}}
    noise = "worker quit with fatal: Transport channel closed"
    said = told(runtime, tmp_path, "codex", begin, warning, errors=noise)
    assert (said.session, said.begun, said.error) == ("t-1", False, noise)
    word = {"type": "item.completed", "item": {"type": "agent_message", "text": "Built."}}
    said = told(runtime, tmp_path, "codex", begin, warning, word, errors=noise)
    assert (said.begun, said.error, said.said, said.over) == (True, "", "Built.", False)
    turn = {"type": "turn.completed", "usage": {"input_tokens": 10, "cached_input_tokens": 4, "output_tokens": 3}}
    said = told(runtime, tmp_path, "codex", begin, word, turn, turn)
    assert (said.read, said.cached, said.wrote, said.over) == (10, 4, 3, True), "each turn counts the whole conversation"
    failed = told(runtime, tmp_path, "codex", begin, {"type": "turn.failed", "error": {"message": "You've hit your usage limit."}})
    assert failed.over and failed.barred == "its host is at a limit: You've hit your usage limit."


def test_what_gemini_prints(runtime, tmp_path):
    said = told(runtime, tmp_path, "gemini", {"type": "init", "session_id": "g-1", "model": "gemini-x"}, {"type": "message", "role": "user", "content": "Read it"},
                {"type": "message", "role": "assistant", "content": "Bu", "delta": True}, {"type": "message", "role": "assistant", "content": "ilt.", "delta": True},
                {"type": "result", "status": "success", "stats": {"input_tokens": 9, "cached": 2, "output_tokens": 1}})
    assert (said.session, said.model, said.said, said.read, said.cached, said.wrote, said.over, said.error) == ("g-1", "gemini-x", "Built.", 9, 2, 1, True, "")
    failed = told(runtime, tmp_path, "gemini", {"type": "result", "status": "error", "error": {"message": "Quota exceeded: 429"}})
    assert failed.barred


def test_a_call_of_claude_that_ends_twice(runtime, tmp_path):
    """As when a command that it left in the background ends: each end counts the tokens of its own turn, and the price of the whole call."""
    def end(cost: float, **usage) -> dict:
        return {"type": "result", "subtype": "success", "is_error": False, "result": "done", "total_cost_usd": cost, "usage": usage}
    said = told(runtime, tmp_path, "claude", message(1, input_tokens=1000, cache_read_input_tokens=90000, output_tokens=2),
                message(2, input_tokens=1000, cache_read_input_tokens=99000, output_tokens=2), end(0.5, input_tokens=2000, cache_read_input_tokens=189000, output_tokens=5000),
                message(3, input_tokens=100, cache_read_input_tokens=100000, output_tokens=2), end(0.55, input_tokens=100, cache_read_input_tokens=100000, output_tokens=60))
    assert (said.read, said.cached, said.wrote, said.cost) == (291100, 289000, 5060, 0.55)
    lost = told(runtime, tmp_path, "claude", {"type": "result", "subtype": "error_during_execution", "is_error": True, "errors": ["No conversation found with session ID: 1234"]})
    assert (lost.error, lost.barred, lost.begun) == ("No conversation found with session ID: 1234", "", False)


LIMITS = ("You've hit your session limit \u00b7 resets 5pm", "You've hit your Opus limit \u00b7 resets 5pm", "You\u2019ve hit your usage limit. Upgrade to Pro",
          "You've hit your monthly spend limit \u00b7 /usage-credits to raise it", "You've hit your team's shared budget", "You're out of extra usage \u00b7 resets 5pm",
          "You're out of usage credits. Run /usage-credits to keep using", "Credit balance is too low", "You hit your spend cap set in your workspace.",
          "Quota exceeded. Check your plan and billing details.", "API Error: 429 Too Many Requests")
NEEDS = ("Not logged in \u00b7 Please run /login", "Login expired \u00b7 Please run /login", "Your access token could not be refreshed. Please log out and sign in again.",
         "There's an issue with the selected model (sonet).", "The 'x' model is not supported when using Codex with a ChatGPT account.", "Invalid API key \u00b7 Fix external API key",
         "Please set an Auth method in your settings.json or specify one of the following environment variables before running: GEMINI_API_KEY")
ITS_OWN = ("API Error: 500", "API Error: Server is temporarily limiting requests (not your usage limit)", "error_max_turns", "Reached maximum budget ($3)",
           "No conversation found with session ID: 1234")


def test_why_a_host_works_for_nobody(runtime):
    """The words that the hosts have for it, and the names that Claude Code gives it."""
    def barred(words: str, fault: str = "") -> str:
        return runtime.parallel_hosts.Told(error=words, fault=fault).barred
    assert [words for words in LIMITS if barred(words) != f"its host is at a limit: {words}"] == []
    assert [words for words in NEEDS if barred(words) != f"its host needs you first: {words}"] == []
    assert [words for words in ITS_OWN if barred(words)] == []
    assert barred("x", "rate_limit") == "its host is at a limit: x" and barred("x", "billing_error") == "its host needs you first: x" and not barred("x", "server_error")


# How a host is started

def test_each_host_may_write_in_its_worktree_alone(runtime, hosts, monkeypatch):
    unattended = runtime.parallel_hosts.unattended
    monkeypatch.setattr(runtime.parallel_hosts, "installed", lambda host: host)
    checks = [["env", "CI=1", "npm", "test", "--", "cart"], [sys.executable, "-m", "pytest", "tests/test_a.py"], ["npm", "run", "check"], ["python3", "-m", "shop.check"], ["make", "test"]]
    claude = unattended("claude", session="s", again=False, model=None, checks=checks, more=["--effort", "low"])
    rules = claude[claude.index("--allowedTools") + 1:claude.index("--disallowedTools")]
    assert {"Bash(env CI=1 npm test -- cart)", "Bash(npm test -- cart)", "Bash(npm test *)"} < set(rules)
    helper, *free = [rule for rule in rules if rule.endswith(" *)")]
    assert helper.endswith('zagrosi_skills.py" *)') and len(free) == 2 and free[1].endswith("-m pytest *)"), "no other script, module or target"
    assert claude[claude.index("--permission-mode") + 1] == "acceptEdits" and claude[-4:] == ["--session-id", "s", "--effort", "low"]
    assert "Agent" in claude, "an agent starts no others"
    codex = unattended("codex", session="t", again=True, model="m", checks=checks, more=[])
    assert codex[:3] == ["codex", "exec", "resume"] and codex[-4:] == ["--model", "m", "t", "-"] and 'sandbox_mode="workspace-write"' in codex
    assert "t" not in unattended("codex", session="", again=False, model=None, checks=checks, more=[])
    gemini = unattended("gemini", session="g", again=True, model=None, checks=checks, more=[])
    assert gemini[gemini.index("--approval-mode") + 1] == "auto_edit" and gemini[gemini.index("--resume") + 1] == "g"
    allowed = [after for word, after in pairwise(gemini) if word == "--allowed-tools"]
    assert allowed == [rule.replace("Bash", "run_shell_command").replace(" *)", ")") for rule in (helper, *free)], "and not every Python program"


@pytest.mark.parametrize(("check", "free"), (
    ("uv run --with pytest --with pytest-xdist python -m pytest -q tests", "uv run --with pytest --with pytest-xdist python -m pytest"),
    ("uvx --with pytest-cov pytest tests/a.py", "uvx --with pytest-cov pytest"), ("python3 -m coverage run -m pytest tests", "python3 -m coverage run -m pytest"),
    ("docker compose exec web pytest tests", "docker compose exec web pytest"), ("conda run -n env pytest tests", "conda run -n env pytest"),
    ("uv run --with pytest python tools/run_tests.py", ""), ("npx -p jest node scripts/check.js", ""), ("uvx --with pytest python run.py", ""),
    ("python3 -m coverage run --source pytest run.py", ""), ("docker run -v .:/w pytest sh /w/run.sh", ""), ("npm run check", ""), ("make test deploy", "")))
def test_an_agent_may_put_other_tests_into_a_check_and_no_other_program(runtime, check, free):
    assert " ".join(runtime.parallel_hosts._runner(check.split())) == free


def test_options_for_a_host_need_one_host(runtime, repo, hosts):
    both = ("--host", "claude", "--host", "codex")
    assert "Say whose model fast is" in parallel(runtime, repo, "start", *both, "--model", "fast", code=1)["error"]
    assert "is for one host" in parallel(runtime, repo, "start", *both, "--", "--effort", "low", code=1)["error"]
    assert "come after --" in parallel(runtime, repo, "start", "--host", "claude", "fast", code=1)["error"]
    assert not (repo.parent / "repo-workers").exists()
