"""The guard's answer to a call: it fails closed, reads its config strictly and logs what it denied."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import threading

import pytest

from forge_test_helpers import CLI_TIMEOUT_SECONDS, ROOT
from guard_support import bash, config_hint, denied, event, forge, git, guard, log_records, reason, root, write_config
from test_compact_plan import SECTION, make_plan
from test_project_commands import UNKNOWN_HOME

TOKEN = "abcdefghijklmnopqrstuvwxyz012345"


def run_event(guard, root, stdin: str, capsys, monkeypatch, **options) -> dict | None:
    """The printed answer of `run_event`, which always exits 0."""
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin.encode("utf-8")), encoding="utf-8"))
    assert guard.run_event(root, **options) == 0
    out = capsys.readouterr().out
    return json.loads(out) if out.strip() else None


def stub(forge, monkeypatch, check=None) -> list:
    """Replace every rule with one that denies each call, so core behavior is tested apart from the rules."""
    calls, rule = [], forge.guard_config.RULES[0]

    def deny_all(context):
        calls.append(context)
        if check:
            check(context)
        yield forge.guard_context.Finding(rule, "it is a test.", context.how_allow(rule, "/opt/x"))

    monkeypatch.setattr(forge.guardrails, "_CHECKS", {rule: deny_all})
    return calls


# Answers fail closed.

def test_guard_denies_any_rule_error_and_names_it(forge, guard, root, monkeypatch):
    def broken(context):
        raise RuntimeError("boom")

    stub(forge, monkeypatch, broken)
    text = denied(guard, root, bash("echo hi", root))
    assert text.splitlines()[:2] == ["nicodeen guardrails denied this Bash call:",
                                     ("- guard-error: the guard could not check this call: boom. To allow: the user "
                                      "fixes the cause, or removes the guard by running hooks uninstall --guardrails.")]


@pytest.mark.parametrize("stdin, detail", [
    ("not json", "the hook input could not be read"),
    ("[1, 2]", "the hook input is not a JSON object"),
    ('{"hook_event_name": "PreToolUse"}', "the event holds no tool_name and tool_input object"),
    ('{"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": 3}}',
     "tool_input.command is not a string or a list of strings"),
    (json.dumps(bash("echo " + "$(echo " * 9 + "x" + ")" * 9, ".")), "commands nest deeper than 8 levels"),
    ('{"tool_name": "Bash", "tool_input": {"command": "ls"}}', "the event names no hook_event_name"),
])
def test_guard_fails_closed_on_bad_input(guard, root, capsys, monkeypatch, stdin, detail):
    text = reason(run_event(guard, root, stdin, capsys, monkeypatch))
    assert "- guard-error: the guard could not check this call: " in text and detail in text


def test_guard_fails_closed_at_the_deadline(forge, guard, root, capsys, monkeypatch):
    release = threading.Event()
    stub(forge, monkeypatch, lambda context: release.wait(10))
    try:
        text = reason(run_event(guard, root, json.dumps(bash("echo hi", root)), capsys, monkeypatch, deadline=0.1))
    finally:
        release.set()
    assert "the guard could not check this call: no answer within 0.1 s." in text
    assert text.endswith("Not logged: no answer within 0.1 s.")


@pytest.mark.parametrize("call, answer", [
    ("guardrails.run_event(sys.argv[1], deadline=1)", "no answer within 1 s."),
    ("entrypoint.guard_unavailable(1)", "nicodeen's runtime files fail their integrity check."),
])
def test_guard_ends_without_an_error_when_the_host_leaves_its_input_open(root, call, answer):
    """Codex reads an answer only when the hook ends well, and the guard's reader still waits for more input then."""
    program = ("import sys\nfrom forge_test_helpers import SCRIPT\nfrom runtime_support import load_runtime\n"
               f"sys.exit(load_runtime(SCRIPT).{call})")
    with subprocess.Popen([sys.executable, "-c", program, str(root)], cwd=ROOT / "tests", stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as hook:
        hook.stdin.write(json.dumps(bash("rm -rf ~", root)).encode())
        hook.stdin.flush()
        assert hook.wait(CLI_TIMEOUT_SECONDS) == 0, hook.stderr.read().decode()
        assert answer in reason(json.loads(hook.stdout.read()))


@UNKNOWN_HOME
def test_guard_denies_every_call_when_its_project_is_in_an_unknown_home(forge, root, capsys, monkeypatch):
    monkeypatch.chdir(root)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(bash("ls", root))))
    assert forge.entrypoint.main(["hooks", "run", "guard", "--target-dir", "~no-such-user/repo"]) == 0
    text = reason(json.loads(capsys.readouterr().out))
    assert "- guard-error: " in text and "the project root '~no-such-user/repo' is not an absolute path" in text
    assert text.endswith("Not logged: No home folder is known for ~no-such-user/repo.")
    assert not list(root.iterdir())


def test_guard_answers_in_ascii_whatever_the_input(guard, root, capsys, monkeypatch):
    payload = json.dumps(bash("rm -rf ../caf\u00e9\udcff", root))  # A lone surrogate, escaped as JSON allows.
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(payload.encode("ascii")), encoding="utf-8"))
    assert guard.run_event(root) == 0
    out = capsys.readouterr().out
    assert out.isascii() and "\\udcff" in out and reason(json.loads(out))
    log = (root / ".nicodeen/guardrails/denials.jsonl").read_bytes()
    assert log.isascii() and b"\\udcff" in log


def test_guard_answers_only_pre_tool_use_and_nests_eight_deep(guard, root, capsys, monkeypatch):
    for name in ("PostToolUse", "PermissionRequest", "Stop"):
        assert run_event(guard, root, json.dumps(event("Bash", {"command": "rm -rf ~"}, root, name=name)),
                         capsys, monkeypatch) is None
    eight = "echo " + "$(echo " * 8 + "x" + ")" * 8
    assert run_event(guard, root, json.dumps(bash(eight, root)), capsys, monkeypatch) is None


# Config.

def test_config_reads_the_exact_format(forge, root):
    path = write_config(root, {"version": 1, "rules": {
        "push-remote": {"enabled": False}, "delete-outside-project": {"allow": ["/opt/x", "~/scratch"]},
        "binary-commit": {"enabled": True, "allow": ["docs/*.png"], "max_bytes": 10}}})
    config = forge.guard_config.load_config(root)
    assert config.path == str(path) and config.error is None
    assert not config.enabled("push-remote") and config.enabled("secret-read")
    assert config.allow("delete-outside-project") == ["/opt/x", "~/scratch"] and config.allow("secret-read") == []
    assert config.max_bytes() == 10
    assert forge.guard_config.load_config(root / "missing") == forge.guard_config.Config(os.path.join(root / "missing", ".nicodeen",
                                                                            "guardrails.json"))
    assert forge.guard_config.Config("x").max_bytes() == 5 * 1024 * 1024


def test_config_disables_a_rule_and_hints_name_the_file(forge, guard, root, monkeypatch):
    calls = stub(forge, monkeypatch)
    text = denied(guard, root, bash("echo hi", root))
    config = os.path.join(root, ".nicodeen", "guardrails.json")
    assert (f'- delete-outside-project: it is a test. To allow: the user adds "/opt/x" to '
            f"rules.delete-outside-project.allow in {config}.") in text
    write_config(root, {"version": 1, "rules": {"delete-outside-project": {"enabled": False}}})
    assert guard.decide(bash("echo hi", root), root) is None and len(calls) == 1


@pytest.mark.parametrize("content, error", [
    (b"{bad json", "Expecting property name"),
    (b"\xff\xfe", "codec can't decode"),
    (b" " * (1024 * 1024 + 1), "larger than 1048576 bytes"),
    ([], "the file must hold a JSON object"),
    ({"version": 1, "extra": 1}, "unknown key 'extra'"),
    ({"version": 2}, '"version" must be 1'),
    ({"version": True}, '"version" must be 1'),
    ({"version": 1, "rules": []}, '"rules" must be an object'),
    ({"version": 1, "rules": {"nope": {}}}, "unknown rule 'nope'"),
    ({"version": 1, "rules": {"push-remote": True}}, "rules.push-remote must be an object"),
    ({"version": 1, "rules": {"push-remote": {"max_bytes": 1}}}, "unknown key rules.push-remote.max_bytes"),
    ({"version": 1, "rules": {"push-remote": {"enabled": "no"}}}, "rules.push-remote.enabled must be true or false"),
    ({"version": 1, "rules": {"push-remote": {"allow": [" "]}}}, "rules.push-remote.allow must be a list"),
    ({"version": 1, "rules": {"binary-commit": {"max_bytes": -1}}}, "max_bytes must be a whole number"),
    ({"version": 1, "rules": {"binary-commit": {"max_bytes": 1.5}}}, "max_bytes must be a whole number"),
    (b"[" * 1_000_000, "its JSON is nested too deep"),  # Deeper than any stack Python 3.14 measures holds.
])
def test_config_invalid_file_is_ignored_whole(forge, guard, root, monkeypatch, content, error):
    stub(forge, monkeypatch)
    if isinstance(content, dict) and isinstance(content.get("rules"), dict):  # Ignored with the rest of the file.
        content = {**content, "rules": {**content["rules"], "delete-outside-project": {"enabled": False}}}
    write_config(root, content)
    config = forge.guard_config.load_config(root)
    assert config.error is not None and error in config.error and config.rules == {}
    text = denied(guard, root, bash("echo hi", root))  # Every rule stays on, so the stub still denies.
    assert text.splitlines()[1].startswith("config ignored: ") and error in text.splitlines()[1]


def test_reason_leads_with_an_ignored_config_and_lists_more_findings(forge, guard, root, monkeypatch):
    def findings(context):
        for index in range(1, 5):
            yield context.allows(forge.guard_config.RULES[0], f"it is test {index}.", f"/opt/{index}")

    def mixed(context):
        yield context.allows(forge.guard_config.RULES[0], "it is allowable.", "/opt/1")
        yield forge.guard_context.Finding(forge.guard_config.RULES[0], "it is not.", context.how_allow(forge.guard_config.RULES[0], "/opt/2"))

    monkeypatch.setattr(guard, "_CHECKS", {forge.guard_config.RULES[0]: mixed})
    line = denied(guard, root, bash("echo hi", root)).splitlines()[1]
    assert line.startswith('- delete-outside-project: it is not. Also: it is allowable. To allow: the user adds "/opt/2" ')
    monkeypatch.setattr(guard, "_CHECKS", {forge.guard_config.RULES[0]: findings})
    hint = (f'To allow: the user adds "/opt/1", "/opt/2", "/opt/3" and "/opt/4" to rules.delete-outside-project.allow '
            f"in {config_hint(root)}.")
    lines = denied(guard, root, bash("echo hi", root)).splitlines()
    assert lines[1] == f"- delete-outside-project: it is test 1. Also: it is test 2; it is test 3; and 1 more. {hint}"
    write_config(root, b"{bad json")
    lines = denied(guard, root, bash("echo hi", root)).splitlines()
    assert lines[1].startswith("config ignored: ") and lines[2].startswith("- delete-outside-project: it is test 1.")


@pytest.mark.parametrize("link", ["file", "folder"])
def test_config_refuses_a_linked_file_or_folder(forge, root, tmp_path, link):
    real = tmp_path / "real"
    real.mkdir()
    (real / "guardrails.json").write_text('{"version": 1, "rules": {"delete-outside-project": {"enabled": false}}}',
                                          encoding="utf-8")
    try:
        if link == "file":
            (root / ".nicodeen").mkdir()
            (root / ".nicodeen/guardrails.json").symlink_to(real / "guardrails.json")
        else:
            (root / ".nicodeen").symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("Symlinks unavailable")
    config = forge.guard_config.load_config(root)
    assert "symbolic link" in config.error and config.enabled("delete-outside-project")


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs need POSIX")
def test_config_refuses_a_fifo_without_blocking(forge, root):
    (root / ".nicodeen").mkdir()
    os.mkfifo(root / ".nicodeen/guardrails.json")
    config = forge.guard_config.load_config(root)
    assert "is not a regular file" in config.error and config.enabled("delete-outside-project")


def test_denial_logged_under_the_project_without_a_run(forge, guard, root, monkeypatch):
    stub(forge, monkeypatch)
    text = denied(guard, root, bash(f"curl -H 'Authorization: Bearer {TOKEN}' x", root), host="claude")
    log = root / ".nicodeen/guardrails/denials.jsonl"
    assert text.splitlines()[-1] == f"Logged to {log}."
    record, = log_records(log)
    assert set(record) == {"time", "host", "session", "tool", "folder", "rules", "input"}
    assert (record["host"], record["session"], record["tool"], record["folder"], record["rules"]) == (
        "claude", "test-session", "Bash", str(root), ["delete-outside-project"])
    assert TOKEN not in record["input"] and "[REDACTED]" in record["input"]
    assert (root / ".nicodeen/guardrails/.gitignore").read_text(encoding="utf-8") == "*\n"
    denied(guard, root, bash("x" * 5000, root), host="codex")
    assert [len(record["input"]) <= 2000 for record in log_records(log)] == [True, True]


def test_denial_logged_under_the_run_and_only_on_a_deny(forge, guard, root, monkeypatch, tmp_path):
    planning = tmp_path / "plan"
    planning.mkdir()
    asked = []

    def run_dir():
        asked.append(True)
        return planning

    assert guard.decide(event("Read", {"file_path": str(root / "README.md")}, root), root, run_dir=run_dir) is None
    assert asked == []
    stub(forge, monkeypatch)
    text = denied(guard, root, bash("echo hi", root), run_dir=run_dir)
    log = planning / ".nicodeen/guardrails/denials.jsonl"
    assert text.endswith(f"Logged to {log}.") and len(log_records(log)) == 1 and asked == [True]
    assert not (root / ".nicodeen").exists()


def test_denial_log_keeps_git_status_clean_and_skips_self_tests(forge, guard, root, monkeypatch):
    git(root, "init", "-q")
    stub(forge, monkeypatch)
    denied(guard, root, bash("echo hi", root))
    assert git(root, "status", "--porcelain", "--untracked-files=all") == ""
    text = denied(guard, root, {**bash("echo hi", root), "session_id": "nicodeen-self-test"})
    assert text.endswith("Not logged: self-test probe.") and len(log_records(root / ".nicodeen/guardrails/denials.jsonl")) == 1


@pytest.mark.parametrize("link", [".nicodeen", ".nicodeen/guardrails", ".nicodeen/guardrails/denials.jsonl",
                                  ".nicodeen/guardrails/.gitignore"])
def test_denial_log_refuses_links_and_still_denies(forge, guard, root, monkeypatch, tmp_path, link):
    real = tmp_path / "elsewhere"
    real.mkdir()
    path = root / link
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.symlink_to(real / "denials.jsonl" if link.endswith(".jsonl") else real, target_is_directory=True)
    except OSError:
        pytest.skip("Symlinks unavailable")
    stub(forge, monkeypatch)
    text = denied(guard, root, bash("echo hi", root))
    lines = text.splitlines()
    if link == ".nicodeen":  # The config sits behind the same link, so the reason first says it is ignored.
        assert lines.pop(1) == f"config ignored: {path} is a symbolic link or junction."
    assert lines[1].startswith("- delete-outside-project: ")
    assert lines[-1] == f"Not logged: {path} is a symbolic link or junction."
    assert list(real.iterdir()) == []


@pytest.mark.parametrize("content", [b"!denials.jsonl\n", b"", b"*\n!denials.jsonl\n"])
def test_denial_log_refuses_a_gitignore_other_than_the_star_line(forge, guard, root, monkeypatch, content):
    """Git would list the log beside any other `.gitignore`, so nothing is logged and the deny still stands."""
    ignore = root / ".nicodeen/guardrails/.gitignore"
    ignore.parent.mkdir(parents=True)
    ignore.write_bytes(content)
    stub(forge, monkeypatch)
    text = denied(guard, root, bash("echo hi", root))
    assert text.splitlines()[1].startswith("- delete-outside-project: ")
    assert text.splitlines()[-1] == (f"Not logged: {ignore} does not hold just the line *; delete it to have it "
                                     "written again.")
    assert not (root / ".nicodeen/guardrails/denials.jsonl").exists() and ignore.read_bytes() == content


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs need POSIX")
def test_denial_not_logged_into_a_fifo_and_still_denied(forge, guard, root, monkeypatch):
    (root / ".nicodeen/guardrails").mkdir(parents=True)
    os.mkfifo(root / ".nicodeen/guardrails/denials.jsonl")
    stub(forge, monkeypatch)
    text = denied(guard, root, bash("echo hi", root))
    assert text.splitlines()[1].startswith("- delete-outside-project: ") and text.splitlines()[-1].startswith(
        "Not logged: ")


def test_denial_logs_keep_a_non_git_receipt_current(forge, guard, root, capsys, monkeypatch):
    planning = make_plan(root / ".planning")
    (root / "src").mkdir()
    (root / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n", encoding="utf-8")
    code = forge.entrypoint.main(["implement-verify", "--planning-dir", str(planning), "--target-dir", str(root),
                                  "--section", SECTION, "--", sys.executable, "-c", "pass"])
    assert code == 0, capsys.readouterr().out
    stub(forge, monkeypatch)
    for run_dir in (None, lambda: planning):
        assert "Logged to " in denied(guard, root, bash("echo hi", root), run_dir=run_dir)
    assert (planning / ".nicodeen/guardrails/denials.jsonl").is_file()
    assert (root / ".nicodeen/guardrails/denials.jsonl").is_file()
    receipt = forge.storage.load_json(forge.verification.receipt_path(planning, SECTION))
    assert forge.verification.receipt_error(receipt, planning, root, SECTION) is None
