from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap
import time

import pytest

from forge_test_helpers import ROOT, SCRIPT
from runtime_support import load_runtime

headless = load_runtime(SCRIPT).headless
NOW = datetime(2026, 12, 23, 22, 30)  # A Wednesday.
CLAUDE_USE = {"claude-opus-5-6": {"inputTokens": 5, "outputTokens": 7, "cacheReadInputTokens": 100, "cacheCreationInputTokens": 20}}


def session(folder: Path, host: str = "claude", events=(), err: str = "") -> Path:
    """A session's folder as its host left it."""
    folder.mkdir()
    (folder / headless.RECORD).write_text(json.dumps({"host": host, "pid": 1}), encoding="utf-8")
    (folder / headless.OUT).write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    (folder / headless.ERR).write_text(err, encoding="utf-8")
    return folder


def result(**fields) -> dict:
    return {"type": "result", "subtype": "success", "is_error": False, "result": "Done.", "session_id": "s-1",
            "total_cost_usd": 1.5, "modelUsage": CLAUDE_USE, "permission_denials": [], **fields}


def limit(status: str, **fields) -> dict:
    return {"type": "rate_limit_event", "session_id": "s-1", "rate_limit_info": {"status": status, "resetsAt": 1798128000, **fields}}


def wait_until(ready, seconds: float = 60) -> bool:
    end = time.monotonic() + seconds
    while not ready():
        if time.monotonic() > end:
            return False
        time.sleep(.05)
    return True


def python(body: str) -> list[str]:
    return [sys.executable, "-c", textwrap.dedent(body)]


def test_a_session_outlives_the_process_that_started_it(tmp_path):
    folder, gate = tmp_path / "s", tmp_path / "gate"
    body = f"""
        import json, os, sys, time
        asked = sys.stdin.buffer.read().decode("utf-8")
        while not os.path.exists({str(gate)!r}):
            time.sleep(.05)
        print(json.dumps({{"type": "result", "subtype": "success", "result": asked + " in " + os.environ["PWD"], "session_id": "s-1"}}))
    """
    starter = f"""
        import os, sys
        from pathlib import Path
        sys.path.insert(0, {str(ROOT / "tests")!r})
        from runtime_support import load_runtime
        headless = load_runtime({str(SCRIPT)!r}).headless
        elsewhere = {{**os.environ, "PWD": "/elsewhere"}}
        headless.start(Path({str(folder)!r}), "claude", {python(body)!r}, Path({str(tmp_path)!r}), "Günaydın", elsewhere)
    """
    subprocess.run(python(starter), check=True, timeout=120)
    assert headless.running(folder)
    gate.touch()
    assert wait_until(lambda: not headless.running(folder))
    ending = headless.read(folder)
    assert (ending.how, ending.said, ending.session) == ("finished", f"Günaydın in {tmp_path}", "s-1")
    with pytest.raises(FileExistsError):  # One folder holds one session.
        headless.start(folder, "claude", python("pass"), tmp_path, "", dict(os.environ))


def test_a_session_that_cannot_be_ended_is_said_to_go_on(tmp_path):
    folder, done = tmp_path / "s", tmp_path / "done"
    body = f"""
        import pathlib, time
        while not pathlib.Path({str(done)!r}).exists():
            time.sleep(.05)
    """
    headless.start(folder, "codex", python(body), tmp_path, "", dict(os.environ))
    record = folder / headless.RECORD
    told = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(json.dumps({**told, "pid": None}), encoding="utf-8")  # As a runner leaves it that is killed at that moment.
    try:
        with pytest.raises(OSError, match="process number is not known"):
            headless.stop(folder)
    finally:
        done.touch()
    assert wait_until(lambda: not headless.running(folder))


def test_stopping_a_session_ends_what_it_started_too(tmp_path):
    folder, alive = tmp_path / "s", tmp_path / "alive"
    child = f"""
        import time
        while True:
            open({str(alive)!r}, "a").write("x")
            time.sleep(.05)
    """
    body = f"""
        import subprocess, sys, time
        subprocess.Popen({python(child)!r}, stdout=subprocess.DEVNULL, start_new_session=True)
        time.sleep(300)
    """
    headless.start(folder, "codex", python(body), tmp_path, "", dict(os.environ))
    assert wait_until(alive.exists) and headless.running(folder)
    headless.stop(folder, patience=20)
    assert wait_until(lambda: not headless.running(folder))
    time.sleep(.3)
    size = alive.stat().st_size
    time.sleep(.5)
    assert alive.stat().st_size == size
    assert headless.read(folder).how == "cut"
    headless.stop(folder)  # Nothing left to end.


CLAUDE = {
    "finished": ([limit("allowed"), result()], {"how": "finished", "said": "Done.", "dollars": 1.5, "tokens": 132}),
    "its own cap": ([result(subtype="error_max_budget_usd", is_error=True, errors=["Reached maximum budget ($20)"])], {"how": "budget"}),
    "plan used up": ([limit("rejected"), result(is_error=True, result="You've hit your session limit · resets 3:45pm")],
                     {"how": "limit", "resets_at": 1798128000, "said": ""}),
    "plan used up, no event": ([result(is_error=True, result="You've hit your weekly limit · resets Thu 12:00am")], {"how": "limit"}),
    "killed at the limit": ([limit("rejected")], {"how": "limit", "resets_at": 1798128000}),
    "beyond the plan": ([limit("allowed", isUsingOverage=True), result()], {"how": "finished", "extra": True, "resets_at": 1798128000}),
    "spend limit": ([result(is_error=True, result="You've hit your monthly spend limit")], {"how": "account"}),
    "signed out": ([result(is_error=True, result="Not logged in · Please run /login")], {"how": "account"}),
    "revoked": ([result(is_error=True, result="API Error: 401 OAuth token has expired", api_error_status=401)], {"how": "account"}),
    "overloaded": ([result(is_error=True, result="API Error: Repeated 529 Overloaded errors", api_error_status=529)],
                   {"how": "unavailable"}),
    "throttled": ([result(is_error=True, result="Server is temporarily limiting requests", api_error_status=429)], {"how": "unavailable"}),
    "no network": ([result(is_error=True, result="Unable to connect to API (ECONNREFUSED)")], {"how": "unavailable"}),
    "broken": ([result(subtype="error_during_execution", is_error=True, result=None, errors=["boom"])], {"how": "failed", "error": "boom"}),
    "killed": ([{"type": "system", "subtype": "init", "session_id": "s-1"}], {"how": "cut", "session": "s-1"}),
}


@pytest.mark.parametrize("events, expected", CLAUDE.values(), ids=CLAUDE)
def test_how_a_claude_session_ended(tmp_path, events, expected):
    ending = headless.read(session(tmp_path / "s", events=events))
    assert {name: getattr(ending, name) for name in expected} == expected


def test_a_refused_call_is_named_by_what_it_was_about(tmp_path):
    denials = [{"tool_name": "Bash", "tool_input": {"command": "git push\n  origin x"}},
               {"tool_name": "Edit", "tool_input": {"file_path": "/etc/hosts"}}, {"tool_name": "WebSearch", "tool_input": {}}]
    assert headless.read(session(tmp_path / "s", events=[result(permission_denials=denials)])).denied == (
        ("Bash", "git push\n  origin x"), ("Edit", "/etc/hosts"), ("WebSearch", ""))


def test_a_session_at_work_shows_which_tools_it_used_and_who_pays(tmp_path):
    def message(role: str, **part) -> dict:
        return {"type": role, "message": {"content": [part]}}

    called = message("assistant", type="tool_use", id="1", name="Bash", input={})
    folder = session(tmp_path / "s", events=[limit("allowed", isUsingOverage=False), called, message("assistant", type="text", text="…")])
    watch = headless.Watch(folder)
    watch.look()
    assert (watch.used, watch.paying) == (set(), False)  # Its result has not come yet.
    answer = json.dumps(message("user", type="tool_result", tool_use_id="1", content="ok")).encode()
    with (folder / "out.jsonl").open("ab") as out:
        out.write(answer[:20])
        out.flush()
        watch.look()
        out.write(answer[20:] + b"\n" + json.dumps(limit("allowed", isUsingOverage=True)).encode() + b"\n")
    assert not watch.used
    watch.look()
    assert (watch.used, watch.paying) == ({"Bash"}, True)
    codex_folder = session(tmp_path / "c", "codex", codex("no such model"))
    headless.Watch(codex_folder).look()
    headless.Watch(tmp_path / "never started").look()


@pytest.mark.parametrize("host, end", [("claude", result()), ("codex", {"type": "turn.completed", "usage": {}}),
                                       ("codex", {"type": "turn.failed", "error": {"message": "It broke."}})])
def test_a_turn_is_over_until_the_host_says_more(tmp_path, host, end):
    folder = session(tmp_path / "s", host, [end])
    watch = headless.Watch(folder)
    watch.look()
    assert watch.over
    with (folder / headless.OUT).open("a", encoding="utf-8") as out:
        out.write('{"type": "system", "subtype": "task_notification"}\n')
    watch.look()
    assert watch.over is None


def test_a_session_that_says_nothing_lasted_until_someone_last_saw_it(tmp_path):
    """Such as one whose command writes files for minutes: they are its own, though they are newer than its last line."""
    folder = session(tmp_path / "s")
    os.utime(folder / headless.OUT, (1000, 1000))
    assert headless.last_word(folder) == 1000
    headless.seen(folder)
    os.utime(folder / headless.SEEN, (5000, 5000))
    assert headless.last_word(folder) == 5000 + headless.UNSEEN
    assert headless.last_word(tmp_path / "none") == 0


def test_a_session_that_was_only_prepared_never_began(tmp_path):
    folder = session(tmp_path / "s")
    assert headless.begun(folder) and not headless.begun(tmp_path / "nothing here")
    (folder / headless.RECORD).write_text('{"host": "claude"}', encoding="utf-8")
    assert not headless.begun(folder)
    (folder / headless.OUT).write_text("{}\n", encoding="utf-8")
    assert headless.begun(folder)


def codex(message: str) -> list[dict]:
    return [{"type": "thread.started", "thread_id": "t-1"}, {"type": "error", "message": "stream disconnected, retrying"},
            {"type": "turn.failed", "error": {"message": message}}]


CODEX = {
    "finished": ([{"type": "thread.started", "thread_id": "t-1"},
                  {"type": "item.completed", "item": {"type": "agent_message", "text": "First."}},
                  {"type": "item.completed", "item": {"type": "command_execution", "command": "git push", "status": "declined"}},
                  {"type": "item.completed", "item": {"type": "agent_message", "text": "Done."}},
                  {"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 90, "output_tokens": 5}}],
                 {"how": "finished", "said": "Done.", "session": "t-1", "tokens": 105, "dollars": None, "denied": (("Bash", "git push"),)}),
    "plan used up": (codex("You’ve hit your usage limit. Visit https://example.test/usage to purchase more credits or "
                           "try again at 3:05 PM."),
                     {"how": "limit"}),
    "no credits": (codex("Your workspace is out of credits. Add credits to continue."), {"how": "account"}),
    "signed out": (codex("unexpected status 401 Unauthorized: Missing bearer authentication"), {"how": "account"}),
    "network": (codex("stream disconnected before completion: error sending request"), {"how": "unavailable"}),
    "killed": ([{"type": "thread.started", "thread_id": "t-1"}], {"how": "cut", "session": "t-1"}),
}


@pytest.mark.parametrize("events, expected", CODEX.values(), ids=CODEX)
def test_how_a_codex_session_ended(tmp_path, events, expected):
    ending = headless.read(session(tmp_path / "s", "codex", events))
    assert {name: getattr(ending, name) for name in expected} == expected
    assert (ending.resets_at is not None) is (expected["how"] == "limit")


def test_a_host_that_never_started_says_why_in_its_other_output(tmp_path):
    refused = headless.read(session(tmp_path / "a", err="error: unknown option '--permission-prompts'\n"))
    assert (refused.how, refused.error) == ("failed", "error: unknown option '--permission-prompts'")
    assert headless.read(session(tmp_path / "b")).how == "cut"
    cut = session(tmp_path / "c", events=[result()])
    with (cut / headless.OUT).open("a", encoding="utf-8") as out:
        out.write('{"type": "resu')  # A kill in the middle of a line.
    assert headless.read(cut).how == "finished"


@pytest.mark.parametrize("text, expected", [
    ("resets 11pm", datetime(2026, 12, 23, 23, 0)), ("resets 3:45am", datetime(2026, 12, 24, 3, 45)),
    ("resets 12:00am", datetime(2026, 12, 24)), ("resets Mon 12:00am", datetime(2026, 12, 28)),
    ("resets Wed 9:00pm", datetime(2026, 12, 30, 21)), ("resets Wed 11pm", datetime(2026, 12, 23, 23)),
    ("try again at 3:05 PM.", datetime(2026, 12, 24, 15, 5)), ("try again at Dec 24th, 2026 3:05 AM.", datetime(2026, 12, 24, 3, 5)),
    ("resets Jan 2, 5pm", datetime(2027, 1, 2, 17)), ("resets Jan 2 at 5pm", datetime(2027, 1, 2, 17)),
    ("try again at Feb 30th, 2027 3:05 AM", None), ("try again later", None)])
def test_a_limit_names_its_end_in_the_hosts_words(text, expected):
    assert headless.reset_time(text, NOW) == (expected and expected.timestamp())


def test_a_session_inherits_the_user_and_not_the_session_around_it():
    mine = {"PATH": "/bin", "ANTHROPIC_API_KEY": "k", "CLAUDE_CONFIG_DIR": "/c", "CODEX_HOME": "/x", "CLAUDE_CODE_USE_BEDROCK": "1",
            "CLAUDE_CODE_OAUTH_TOKEN": "t"}
    hosts = {"CLAUDE_CODE_SESSION_ID": "s", "CLAUDE_CODE_EFFORT_LEVEL": "max", "ANTHROPIC_DEFAULT_OPUS_MODEL": "m", "AI_AGENT": "a"}
    for marker in ("CLAUDECODE", "CODEX_THREAD_ID"):
        assert headless.environment({**mine, **hosts, marker: "1"}) == mine
    assert headless.environment({**mine, **hosts}) == {**mine, **hosts}  # The user's own settings, outside a session.


def test_the_command_refuses_whatever_would_ask(tmp_path, monkeypatch):
    monkeypatch.setattr(headless.shutil, "which", lambda name: str(tmp_path / name))
    claude = headless.command("claude", tmp_path, settings=tmp_path / "s.json", plugin=tmp_path, model="opus", dollars=20)
    assert claude[:2] == [str(tmp_path / "claude"), "-p"] and claude[-2:] == ["--model", "opus"]
    for flag, value in (("--permission-prompts", "none"), ("--permission-mode", "acceptEdits"), ("--max-budget-usd", "20")):
        assert claude[claude.index(flag) + 1] == value
    codex = headless.command("codex", tmp_path)
    assert codex[1:4] == ["exec", "--json", "-s"] and codex[-1] == "-" and 'approval_policy="never"' in codex
    assert "sandbox_workspace_write.network_access=true" not in codex
    monkeypatch.setattr(headless.shutil, "which", lambda name: None)
    with pytest.raises(ValueError, match="Codex is not installed here"):
        headless.command("codex", tmp_path)
