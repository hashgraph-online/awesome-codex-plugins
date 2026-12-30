"""Opt-in project hooks: exact permission allowlist, record-backed context, Stop gate, install and self-test."""

from __future__ import annotations

import io
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from attestation_support import CHECK, PLAN, new_repository
from forge_test_helpers import MANUAL_WAIVER, git_out, run_cmd, run_raw
from runtime_support import load_runtime
from test_compact_plan import SECTION, invoke, make_plan
from test_compatibility_workflows import record
from test_contract_amendments import started
from test_project_commands import BOUND_BY_PERMISSIONS, UNKNOWN_HOME, cause_of, link_to_itself, unreadable
from test_review_packet import finished
from test_state_first import PLAN as STATE_FIRST, write_workspace
from test_workflow_admission import two_sections

ROOT = Path(__file__).resolve().parents[1]
TOO_DEEP = "[" * 100_000  # Up to Python 3.13, parsing it raises RecursionError.
PASSING = [sys.executable, "-c", "import sys; sys.exit(0)"]
NAMED_PIPES = pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="needs named pipes, which POSIX has")


@pytest.fixture
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A target with an admitted one-section plan; HOME and host config dirs point into tmp_path."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    monkeypatch.delenv("CODEX_HOME", raising=False)
    root = tmp_path / "repo"
    planning = make_plan(root / ".planning")
    (root / "src").mkdir()
    (root / "tests").mkdir()
    (root / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n", encoding="utf-8")
    (root / "tests/test_labels.py").write_text("def test_trim_edges():\n    assert True\n", encoding="utf-8")
    implementation = planning / "implementation"
    implementation.mkdir()
    (implementation / "zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(root)}), encoding="utf-8")
    (implementation / "zagrosi_implement_state.json").write_text(json.dumps({"completed_sections": {}}), encoding="utf-8")
    return root, planning


def cli(forge, capsys, *args, stdin: str | None = None, monkeypatch=None):
    if stdin is not None:
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin.encode("utf-8")), encoding="utf-8"))
    code = forge.entrypoint.main(list(args))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


# The launcher and arguments that the first release whose entries follow updates wrote. Projects keep them until someone
# installs again, so every later version has to answer them, and other text would cost each project Codex's approval.
KEPT_LAUNCHER = (
    "import os,re,runpy,sys;sys.argv=sys.argv[1:];sys.excepthook=lambda kind,error,trace:(print('nicodeen',"
    "sys.argv[3],'hook failed:',kind.__name__+':',str(error)+'. To fix: the user reinstalls nicodeen with Python 3.11 "
    "or later, runs hooks install again if it moved, or deletes its hooks from .claude/settings.json or "
    ".codex/hooks.json.',file=sys.stderr,flush=True),sys.stdin and sys.stdin.buffer.read(),"
    "os._exit(1+(sys.argv[3]=='guard')));path=sys.argv[0];root,_,tail=path.rpartition('*');"
    "copies=[(not os.path.exists(root+name+'/.orphaned_at'),[*map(int,name.split('.'))],root+name+tail) "
    "for name in (os.listdir(root) if os.path.isdir(root) else ()) "
    "if re.fullmatch('[0-9]+([.][0-9]+){2}',name) and os.path.isfile(root+name+tail)];"
    "path=max(copies)[2] if copies else path;runpy.run_path(path,run_name=__name__);"
    "raise EOFError(path+' ended without an answer')")
KEPT_ARGUMENTS = {
    "permission": (), "compact": ("--planning-dir", "{plan}"), "scope": ("--planning-dir", "{plan}"),
    "stop": ("--planning-dir", "{plan}"), "guard": ("--host", "{host}", "--target-dir", "{root}"),
    "brief": ("--host", "{host}", "--target-dir", "{root}", "--session-limit", "48000"),
    "brief-reset": ("--host", "{host}", "--target-dir", "{root}"),
    "undo": ("--host", "{host}", "--target-dir", "{root}"), "undo-command": ("--host", "{host}", "--target-dir", "{root}"),
    "check-start": ("--host", "{host}", "--target-dir", "{root}"), "check": ("--host", "{host}", "--target-dir", "{root}")}


def runtime_copy(folder: Path) -> Path:
    """The helper of a copy of this checkout's runtime in `folder`."""
    shutil.copytree(ROOT / "scripts", folder / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    return folder / "scripts/zagrosi_skills.py"


def cache_copy(plugins: Path, version: str) -> Path:
    """The helper of a copy where a host's update puts `version`."""
    return runtime_copy(plugins / "cache/zagrosi/nicodeen" / version)


def update(helper: Path, version: str) -> Path:
    """What an update leaves of a copy: the new version's folder, without the old one's."""
    copy = helper.parents[1]
    return copy.rename(copy.with_name(version)) / "scripts/zagrosi_skills.py"


def posix_command(argv: list[str]) -> str:
    """The command Codex hands a POSIX shell: the launcher, which holds single quotes, between double ones."""
    return " ".join(f'"{word}"' if word.startswith("import ") else shlex.quote(word) for word in argv)


def run_hook(forge, capsys, monkeypatch, hook, event, planning=None):
    args = ["hooks", "run", hook, *(["--planning-dir", str(planning)] if planning else [])]
    code, out, err = cli(forge, capsys, *args, stdin=json.dumps(event), monkeypatch=monkeypatch)
    return code, (json.loads(out) if out.strip() else None), err


def helper_command(forge, tail: str, interpreter: str = "python3") -> str:
    return f'{interpreter} "{forge.package.CLI_PATH}" {tail}'


@pytest.mark.parametrize("tail", ["status --path /work/.planning", "next-section --planning-dir /work/.planning",
                                  "resume --planning-dir '/work/my plan'", "team status --target-dir /work",
                                  "status"])
def test_permission_allows_exactly_the_read_only_helper_commands(forge, tail):
    assert forge.helper_allowlist.allows(helper_command(forge, tail))
    unquoted = f"python3 {forge.package.CLI_PATH} {tail}"
    if " " not in str(forge.package.CLI_PATH):  # A backslash counts only inside quotes.
        assert forge.helper_allowlist.allows(unquoted) is ("\\" not in str(forge.package.CLI_PATH))


def test_permission_allows_the_helper_of_another_version_beside_it(forge, tmp_path):
    """A session open since before an update still names the version it started with, which Claude Code keeps."""
    copies = tmp_path / "plugins/cache/zagrosi/nicodeen"
    helper = copies / "0.9.10/scripts/zagrosi_skills.py"
    for path, allowed in ((copies / "0.9.9/scripts/zagrosi_skills.py", True),
                          (copies / "0.9.9/scripts/other.py", False), (copies / "new/scripts/zagrosi_skills.py", False),
                          (copies / "0.9.9/../../other/0.9.9/scripts/zagrosi_skills.py", False),
                          (copies.with_name("other") / "0.9.9/scripts/zagrosi_skills.py", False)):
        assert forge.helper_allowlist.allows(f'python3 "{path}" status', helper) is allowed, path
    assert not forge.helper_allowlist.allows(f'python3 "{copies / "0.9.9/scripts/zagrosi_skills.py"}" hooks uninstall', helper)


@pytest.mark.parametrize("command", [
    'python3 "{helper}" implement-record-section --section s',
    'python3 "{helper}" postflight --phase implement',
    'python3 "{helper}" team start --task t',
    'python3 "{helper}" team',
    'python3 "{helper}" --pretty status --path x',
    'python3 "{helper}" status --path x; rm -rf build',
    'python3 "{helper}" status --path x && rm -rf build',
    'python3 "{helper}" status --path x || true',
    'python3 "{helper}" status --path x | tee out',
    'python3 "{helper}" status --path x > out',
    'python3 "{helper}" status --path x < in',
    'python3 "{helper}" status --path "$(rm -rf build)"',
    'python3 "{helper}" status --path `rm -rf build`',
    'python3 "{helper}" status --path x\nrm -rf build',
    'python3 "{helper}" status --path x &',
    'python3 "{helper}" status --path *',
    'python3 "{helper}" status --path ~/x',
    'python3 "{helper}" status # comment',
    'python3 "{helper}" status --path "x',
    'python3 "{helper}"\tstatus',
    'X=1 python3 "{helper}" status',
    'python3.12 "{helper}" status',
    'sh -c \'python3 "{helper}" status\'',
    'python3 "/elsewhere/scripts/zagrosi_skills.py" status',
    'python3 "scripts/zagrosi_skills.py" status',
    'python3 "{helper}"',
    '',
])
def test_permission_refuses_everything_else(forge, command):
    assert not forge.helper_allowlist.allows(command.format(helper=forge.package.CLI_PATH))


def test_posix_accepts_only_python3_and_no_backslashes(forge, monkeypatch):
    monkeypatch.setattr(os, "name", "posix")
    for command in ("python {helper} status", "py -3 {helper} status", "python3 {helper} status --path x\\ y"):
        assert not forge.helper_allowlist.allows(command.format(helper=forge.package.CLI_PATH))


def test_windows_takes_backslashes_only_inside_quotes(forge, monkeypatch):
    """Claude Code runs Bash through Git Bash on Windows, which drops an unquoted backslash, so the helper path
    `C:\\work\\x.py` would reach Python as the drive-relative `C:workx.py`."""
    helper, words = "C:\\work\\scripts\\zagrosi_skills.py", forge.helper_allowlist.command_words
    monkeypatch.setattr(os, "name", "nt")
    for quote in ('"', "'"):
        assert words(f"python3 {quote}{helper}{quote} status") == ["python3", helper, "status"]
    for command in (f"python3 {helper} status", f'python3 "{helper}" status --path C:\\work'):
        assert words(command) is None and words(command, quoted=True) is None, command
    monkeypatch.setattr(os, "name", "posix")
    assert words(f'python3 "{helper}" status') is None


def test_a_quoted_first_word_is_no_command_powershell_runs(forge):
    """PowerShell reads a quoted first word as a string, so `'python3' x` runs nothing there."""
    assert not forge.helper_allowlist.allows(f"'python3' \"{forge.package.CLI_PATH}\" status")
    assert not forge.helper_allowlist.allows(f"\"python3\" \"{forge.package.CLI_PATH}\" status")


def test_windows_launchers_follow_the_documented_prefixes(forge, monkeypatch):
    monkeypatch.setattr(os, "name", "nt")
    for interpreter in ("python3", "python", "py -3"):
        assert forge.helper_allowlist.allows(helper_command(forge, "status --path x", interpreter))
    assert not forge.helper_allowlist.allows(helper_command(forge, "status", "py"))
    assert not forge.helper_allowlist.allows(helper_command(forge, 'status --path "C:\\work\\"'))


def test_permission_event_answers_allow_or_no_decision(forge, capsys, monkeypatch):
    event = {"hook_event_name": "PermissionRequest", "tool_name": "Bash",
             "tool_input": {"command": helper_command(forge, "status --path /work")}}
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "permission", event)
    assert (code, answer) == (0, {"hookSpecificOutput": {"hookEventName": "PermissionRequest",
                                                         "decision": {"behavior": "allow"}}})
    for changed in ({"tool_name": "Write"}, {"hook_event_name": "PreToolUse"},
                    {"tool_input": {"command": helper_command(forge, "status; rm -rf x")}}, {"tool_input": "status"}):
        assert run_hook(forge, capsys, monkeypatch, "permission", {**event, **changed})[:2] == (0, None)


def test_context_hooks_answer_from_records(forge, project, capsys, monkeypatch):
    root, planning = project
    code, out, _ = cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                       "--stage", "green", "--command", "pytest", "--result", "1 passed")
    assert code == 0, out
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "scope", {"hook_event_name": "UserPromptSubmit"}, planning)
    assert code == 0
    line = answer["hookSpecificOutput"]["additionalContext"]
    assert line.startswith(f"nicodeen scope: {SECTION} owns src/labels.py, tests/test_labels.py (run ")
    assert line.endswith(".planning).") and "\n" not in line
    compact = {"hook_event_name": "SessionStart", "source": "compact"}
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "compact", compact, planning)
    brief = answer["hookSpecificOutput"]["additionalContext"]
    assert answer["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert f"- Section: {SECTION} (stage green)" in brief
    assert f"- Next action: review {SECTION}" in brief
    assert "- Owned files: src/labels.py, tests/test_labels.py" in brief
    assert "- Open rulings: none recorded" in brief and len(brief) <= forge.hook_table.BRIEF_LIMIT
    code, out, _ = cli(forge, capsys, "resume", "--planning-dir", str(planning))
    assert code == 0 and json.loads(out)["brief"] == brief
    assert run_hook(forge, capsys, monkeypatch, "compact", {**compact, "source": "startup"}, planning)[:2] == (0, None)


@pytest.fixture
def listings(monkeypatch):
    """The time limit of each listing of a project's files that Git is asked for."""
    limits, run = [], subprocess.run

    def listed(argv, *args, **options):
        if "ls-files" in argv:
            limits.append(options["timeout"])
        return run(argv, *args, **options)

    monkeypatch.setattr(subprocess, "run", listed)
    return limits


def test_a_prompt_does_not_wait_for_the_project_to_be_read(forge, tmp_path, capsys, monkeypatch, listings):
    """The scope hook runs at each prompt, where reading a very large project would take longer than a person waits."""
    hashed, sha256 = [], forge.mutable_inputs._sha256
    monkeypatch.setattr(forge.mutable_inputs, "_sha256", lambda stream: hashed.append(stream) or sha256(stream))

    def run(*args):
        code, out, _ = cli(forge, capsys, *args)
        assert code == 0, out

    def scope(planning) -> str | None:
        listings.clear()
        hashed.clear()
        code, answer, error = run_hook(forge, capsys, monkeypatch, "scope", {"hook_event_name": "UserPromptSubmit"}, planning)
        assert code == 0 and not listings and not hashed, (error, listings, hashed)
        return answer and answer["hookSpecificOutput"]["additionalContext"].partition(" (run ")[0]

    sections = new_repository(tmp_path / "sections")
    (sections / "src").mkdir()
    (sections / "src/labels.py").write_text("changed = True\n", encoding="utf-8")
    run("implement-setup", "--sections-dir", str(sections / PLAN / "sections"), "--target-dir", str(sections))
    run("implement-progress", "--planning-dir", str(sections / PLAN), "--section", SECTION, "--stage", "started")
    assert hashed and scope(sections / PLAN) == f"nicodeen scope: {SECTION} owns src/labels.py, tests/test_labels.py"
    assert scope(finished(forge, tmp_path / "whole") / PLAN) is None

    direct = ("direct", "--planning-dir", str(sections / "small"), "--stage")
    run(*direct, "start", "--request", "Trim label edges.", "--target-dir", str(sections))
    run(*direct, "baseline", "--", *PASSING)
    (sections / "source.py").write_text("value = 2\n", encoding="utf-8")
    run(*direct, "green", "--", *PASSING)
    assert scope(sections / "small") == "nicodeen scope: Direct change owns source.py"

    (lean := tmp_path / "lean").mkdir()
    (write_workspace(lean) / ".planning/plan.md").write_text(STATE_FIRST, encoding="utf-8")
    run("plan-setup", "--file", str(lean / ".planning/spec.md"), "--target-dir", str(lean), "--state-first")
    assert scope(lean / ".planning") == "nicodeen scope: section-01-trim owns src/labels.py, tests/test_labels.py"


@pytest.mark.parametrize("slow", ["git", "names", "contents"])
def test_hooks_answer_before_the_host_gives_up_on_them(forge, tmp_path, capsys, monkeypatch, listings, slow):
    """A host ends a hook after its limit and goes on: a stop would pass unchecked, and a resumed session lack its brief.
    What a late one found is no next step: a finished run would seem to need its whole test run again."""
    repo, stop, compact = finished(forge, tmp_path / "whole"), {"hook_event_name": "Stop"}, {"hook_event_name": "SessionStart", "source": "compact"}

    def brief(planning) -> str:
        code, answer, error = run_hook(forge, capsys, monkeypatch, "compact", compact, planning)
        assert code == 0, error
        return answer["hookSpecificOutput"]["additionalContext"]

    assert run_hook(forge, capsys, monkeypatch, "stop", stop, repo / PLAN)[1] is None
    assert "with the current passing integration receipt" in brief(repo / PLAN)
    (repo / "src/labels.py").write_text("changed = True\n", encoding="utf-8")
    listings.clear()
    answer = run_hook(forge, capsys, monkeypatch, "stop", stop, repo / PLAN)[1]
    assert answer is not None and "(stale receipts: integration)" in answer["reason"]
    assert len(listings) == 1 and 0 < listings[0] <= forge.hook_table.HOOKS["stop"][3] - 10  # The project is read once.

    (lean := tmp_path / "lean").mkdir()
    git_out(lean, "init", "-q")
    (write_workspace(lean) / ".planning/plan.md").write_text(STATE_FIRST, encoding="utf-8")
    code, out, _ = cli(forge, capsys, "plan-setup", "--file", str(lean / ".planning/spec.md"), "--target-dir", str(lean), "--state-first")
    assert code == 0, out
    module, name = {"git": (subprocess, "run"), "names": (forge.git_listing, "look_up_entry"), "contents": (forge.mutable_inputs, "_sha256")}[slow]
    passed, work = 0.0, getattr(module, name)

    def slowly(*args, **options):
        nonlocal passed
        passed += options.get("timeout", 60)
        if slow == "git":
            raise subprocess.TimeoutExpired(args[0], options["timeout"])
        return work(*args, **options)

    monkeypatch.setattr(forge.answer_time, "time", SimpleNamespace(monotonic=lambda: passed))
    monkeypatch.setattr(module, name, slowly)
    late = "reading the project took longer than the {} seconds that a hook has for it"

    def see(planning) -> str:
        return forge.wording.shell_command(forge.command_args.command("status", "--path", str(planning)))

    assert run_hook(forge, capsys, monkeypatch, "stop", stop, repo / PLAN)[1] == {
        "decision": "block", "reason": f"nicodeen cannot check whether run {repo / PLAN} is finished: {late.format(50)}. See what is left: {see(repo / PLAN)}"}
    for planning in (repo / PLAN, lean / ".planning"):
        assert f"- Next action: {late.format(20)}, so run {see(planning)}\n" in brief(planning)
    assert "- Section: section-01-trim\n" in brief(lean / ".planning")


def block_section(forge, capsys, planning, reason="REQ-001 contradicts the caller contract."):
    code, out, _ = cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                       "--stage", "blocked", "--reason", reason, "--requirement", "REQ-001")
    assert code == 0, out
    return reason


def test_status_payload_matches_the_status_command(forge, project, capsys):
    root, planning = project

    def printed() -> dict:
        code, out, _ = cli(forge, capsys, "status", "--full-output", "--path", str(planning))
        assert code == 0, out
        return json.loads(out)

    assert printed() == json.loads(json.dumps(forge.status.status_payload(str(planning))))
    block_section(forge, capsys, planning)
    payload = printed()
    assert SECTION in payload["unproven_sections"]
    assert payload == json.loads(json.dumps(forge.status.status_payload(str(planning))))


def test_unproven_sections_wait_for_the_users_ruling(forge, project, capsys, monkeypatch):
    root, planning = project
    reason = block_section(forge, capsys, planning)
    # A stale integration receipt waits too: the run cannot finish before the user rules.
    (planning / "implementation/verification").mkdir()
    stop = {"hook_event_name": "Stop", "stop_hook_active": False}
    note = f"nicodeen: unproven sections wait for the user's ruling: {SECTION} (blocked)."
    for receipt in ("{}", TOO_DEEP):
        (planning / "implementation/verification/integration.json").write_text(receipt, encoding="utf-8")
        assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, {"systemMessage": note})
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "scope", {"hook_event_name": "UserPromptSubmit"}, planning)
    line = answer["hookSpecificOutput"]["additionalContext"]
    assert line.startswith(f"nicodeen scope: {SECTION} owns ") and line.endswith(", blocked and unproven until the user rules.")
    compact = {"hook_event_name": "SessionStart", "source": "compact"}
    brief = run_hook(forge, capsys, monkeypatch, "compact", compact, planning)[1]["hookSpecificOutput"]["additionalContext"]
    assert f"- Section: {SECTION} (stage blocked)" in brief and f"- Next action: stop: {SECTION} is unproven" in brief
    assert f"- Open rulings: unproven {SECTION} blocked: {reason} [REQ-001]" in brief


def test_hooks_stay_silent_without_a_run_and_never_exit_two(forge, tmp_path, capsys, monkeypatch):
    for hook, event in (("scope", {"hook_event_name": "UserPromptSubmit"}),
                        ("compact", {"hook_event_name": "SessionStart", "source": "compact"}),
                        ("stop", {"hook_event_name": "Stop"})):
        assert run_hook(forge, capsys, monkeypatch, hook, event, tmp_path / "missing")[:2] == (0, None)
        assert run_hook(forge, capsys, monkeypatch, hook, event, tmp_path)[:2] == (0, None)
    code, out, err = cli(forge, capsys, "hooks", "run", "scope", "--planning-dir", str(tmp_path),
                         stdin="not json", monkeypatch=monkeypatch)
    assert (code, out) == (1, "") and err.startswith("nicodeen scope hook:")
    code, out, _ = cli(forge, capsys, "resume", "--planning-dir", str(tmp_path))
    assert code == 1 and json.loads(out)["error_code"] == "no-forge-run"


@BOUND_BY_PERMISSIONS
def test_hooks_name_the_records_they_cannot_read(forge, project, capsys, monkeypatch):
    """A context hook reports the error, which the host moves past; the Stop gate blocks, naming the record."""
    root, planning = project
    unchecked = f"nicodeen cannot check whether run {planning} is finished: "
    assert cli(forge, capsys, "hooks", "install", "--host", "claude", "--target-dir", str(root), "--planning-dir", str(planning))[0] == 0
    (planning / ".zagrosi-project").mkdir()
    events = {"scope": {"hook_event_name": "UserPromptSubmit"}, "stop": {"hook_event_name": "Stop"},
              "compact": {"hook_event_name": "SessionStart", "source": "compact"}}
    for path, readers in (("sections/index.md", events), ("implementation/zagrosi_implement_state.json", events),
                          (".zagrosi-project/session.json", ("scope", "compact"))):
        folder, cause = (planning / path).parent, f"[Errno 13] Permission denied: '{planning / path}'"
        with unreadable(folder):
            for hook in readers:
                assert run_hook(forge, capsys, monkeypatch, hook, events[hook], planning) == (
                    (0, {"decision": "block", "reason": f"{unchecked}Cannot read {folder}: Permission denied."}, "")
                    if hook == "stop" else (1, None, f"nicodeen {hook} hook: {cause}\n"))
    progress = planning / "implementation/nicodeen-progress.json"
    progress.write_text(json.dumps({"events": []}), encoding="utf-8")
    with unreadable(progress):
        code, brief, err = run_hook(forge, capsys, monkeypatch, "compact", events["compact"], planning)
    assert (code, err) == (0, ""), err
    assert (f"- Next action: restore an unreadable record. Cannot read {progress}: Permission denied.\n"
            in brief["hookSpecificOutput"]["additionalContext"]), brief
    with unreadable(planning):
        answers = {hook: run_hook(forge, capsys, monkeypatch, hook, events[hook], planning) for hook in events}
    refusal = f"Cannot read {planning}: Permission denied."
    assert answers.pop("stop") == (0, {"decision": "block", "reason": unchecked + refusal}, "")
    assert all(code == 1 and answer["error"] == refusal for code, answer, _ in answers.values()), answers
    for path, named in ((planning / "sections", "sections/index.md"), (planning, "sections")):
        with unreadable(path):
            code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", "claude", "--target-dir", str(root))
        assert code == 1 and json.loads(out)["error"] == f"[Errno 13] Permission denied: '{planning / named}'"


def test_open_rulings_name_findings_pending_gates_and_debug_cases(forge):
    payload = {"whole_change_review": {"state": "fixing", "notes": ["Whole-change findings: F1 races.",
                                                                    "Whole-change rulings: m: fixed"]},
               "resume": {"section": "s1", "verification_pending": True, "blocking_gates": ["tests"]},
               "debug": {"state": "awaiting_user", "next_action": "follow the user's ruling"},
               "unproven_sections": {"s2": {"outcome": "disputed", "reason": "REQ-002 contradicts REQ-001.",
                                            "evidence": {"requirement": "REQ-002"}}}}
    assert forge.resume_brief._open_rulings(payload) == [
        "whole-change Whole-change findings: F1 races.",
        "s1: completion pending verification; blocking gates: tests",
        "debug case awaiting_user: follow the user's ruling",
        "unproven s2 disputed: REQ-002 contradicts REQ-001. [REQ-002]"]
    assert forge.resume_brief._open_rulings({"whole_change_review": {"state": "done", "notes": ["Whole-change findings: x"]}}) == []


def test_stop_gate_blocks_unrecorded_work_once_with_the_postflight_command(forge, project, capsys, monkeypatch):
    root, planning = project
    stop = {"hook_event_name": "Stop", "stop_hook_active": False}
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)
    cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
        "--stage", "green", "--command", "pytest", "--result", "1 passed")
    receipts = planning / "implementation/verification"
    receipts.mkdir()
    # Integration, mutation and compatibility receipts share the folder; only plan sections count.
    for name in ("integration", "mutation", f"{SECTION}-compatibility"):
        (receipts / f"{name}.json").write_text("{}", encoding="utf-8")
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, planning)
    postflight = forge.actions.implementation_commands(planning)["commands"]["postflight"]
    assert code == 0 and answer["decision"] == "block"
    assert f"unrecorded sections: {SECTION}; stale receipts: integration" in answer["reason"]
    assert answer["reason"].endswith(forge.wording.shell_command(postflight))
    assert run_hook(forge, capsys, monkeypatch, "stop", {**stop, "stop_hook_active": True}, planning)[:2] == (0, None)


def test_stop_gate_counts_a_receipt_alone_as_work(forge, project, capsys, monkeypatch):
    _, planning = project
    name = f"{SECTION}.JSON" if os.name == "nt" else f"{SECTION}.json"  # Windows ignores letter case in file names.
    (planning / "implementation/verification").mkdir()
    (planning / "implementation/verification" / name).write_text("{}", encoding="utf-8")
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    assert f"unrecorded sections: {SECTION}; stale receipts: {SECTION}" in answer["reason"]


def test_stop_gate_blocks_a_completion_status_no_longer_counts(forge, project, capsys, monkeypatch):
    root, planning = project
    cli(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"), "--target-dir",
        str(root), "--section", SECTION, "--review-status", "pass", "--verification-outcome", "passed",
        "--verification-source", "attestation", "--verification", "uv run pytest tests/test_labels.py",
        *MANUAL_WAIVER, "--flight", "off")
    # An attested completion leaves no receipt and no progress event: only the saved record shows the work.
    assert not (planning / "implementation/verification").exists()
    assert not (planning / "implementation/nicodeen-progress.json").exists()
    assert forge.state.implementation_recording_status(planning, target_dir=root)["recorded_sections"] == [SECTION]
    # Revising the section's contract invalidates the completion, so status lists the section as remaining again.
    contract = planning / "sections" / f"{SECTION}.md"
    contract.write_text(contract.read_text(encoding="utf-8").replace(
        "without case changes", "without case changes or new imports"), encoding="utf-8")
    recording = forge.state.implementation_recording_status(planning, target_dir=root)
    assert recording["invalid_completed_sections"] == recording["remaining_sections"] == [SECTION]
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    assert f"unrecorded sections: {SECTION}" in answer["reason"]


STOP = {"hook_event_name": "Stop"}
COMPACT = {"hook_event_name": "SessionStart", "source": "compact"}


def finish_run(forge, capsys, root, planning):
    """Record the plan's one section and a passing final suite, so the Stop gate lets the run stop."""
    for args in (("implement-record-section", "--sections-dir", str(planning / "sections"), "--target-dir", str(root),
                  "--section", SECTION, "--review-status", "pass", "--verification-outcome", "passed",
                  "--verification-source", "attestation", "--verification", "uv run pytest tests/test_labels.py",
                  *MANUAL_WAIVER, "--flight", "off"),
                 ("implement-verify", "--planning-dir", str(planning), "--target-dir", str(root), "--source",
                  "attestation", "--outcome", "passed", "--evidence", "Suite passed")):
        code, out, _ = cli(forge, capsys, *args)
        assert code == 0, out


def make_a_folder(path: Path) -> None:
    path.unlink()
    path.mkdir()


def loop_it(path: Path) -> None:
    shutil.rmtree(path) if path.is_dir() else path.unlink()
    link_to_itself(path)


@pytest.mark.parametrize("damage, cause", [
    (lambda path: path.write_text("{", encoding="utf-8"), "is not valid JSON"),
    (lambda path: path.write_text("[]", encoding="utf-8"), "Planning configuration must be an object"),
    (lambda path: path.write_text("{}", encoding="utf-16"), "codec can't decode"),
    (make_a_folder, "Not a regular file"), (loop_it, None),
    pytest.param(None, "Permission denied", marks=BOUND_BY_PERMISSIONS),
], ids=["cut-short", "a-list", "utf-16", "a-folder", "a-loop", "closed"])
def test_a_recorded_run_stops_at_plan_settings_it_cannot_read(forge, project, capsys, monkeypatch, damage, cause):
    """Unread, they show no change of the section's contract: the Stop gate blocks and the commands that judge its
    record stop, each naming the file and why, and nothing is saved."""
    root, planning = project
    settings = planning / "zagrosi_plan_config.json"
    settings.write_text(json.dumps({"review_mode": "agent_review"}), encoding="utf-8")
    finish_run(forge, capsys, root, planning)
    assert run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)[:2] == (0, None)
    if damage:
        damage(settings)
    cause = cause or cause_of(settings)
    before = {path: path.read_bytes() for path in (planning / "implementation").rglob("*.json")}
    with unreadable(*[settings] * (damage is None)):
        _, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)
        lint = cli(forge, capsys, "lint-implementation-state", "--sections-dir", str(planning / "sections"))
        disputed = cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                       "--stage", "disputed", "--reason", "REQ-001 contradicts the caller contract.",
                       "--requirement", "REQ-001")
    assert answer["decision"] == "block" and cause in answer["reason"], answer
    assert answer["reason"].startswith(f"nicodeen cannot check whether run {planning} is finished: "), answer
    for code, out, _ in (lint, disputed):
        error = json.loads(out)["error"]
        assert code == 1 and cause in error and str(settings) in error.replace("\\\\", "\\"), out
    assert {path: path.read_bytes() for path in (planning / "implementation").rglob("*.json")} == before


@pytest.mark.parametrize("damage", [pytest.param("closed", marks=BOUND_BY_PERMISSIONS), "a-loop"])
def test_a_recorded_section_says_to_restore_a_linked_contract_it_cannot_read(forge, project, capsys, monkeypatch,
                                                                             damage):
    """Not to capture its check again, which reads the same contract: restored unchanged, the record holds again."""
    root, planning = project
    limits = planning / "docs/limits.md"
    limits.parent.mkdir()
    limits.write_text("Labels stay short.\n", encoding="utf-8")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(f"{section.read_text(encoding='utf-8')}\nKeep [the limits](../docs/limits.md).\n",
                       encoding="utf-8")
    finish_run(forge, capsys, root, planning)
    if damage == "a-loop":
        loop_it(limits)
    with unreadable(*[limits.parent] * (damage == "closed")):
        cause, status = cause_of(limits), cli(forge, capsys, "status", "--path", str(planning))
        compact = run_hook(forge, capsys, monkeypatch, "compact", COMPACT, planning)
        stop = run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)[1]
    action = json.loads(status[1])["next_action"]
    assert status[0] == 0 and action.startswith("restore an unreadable record. ") and cause in action, action
    assert str(limits) in action.replace("\\\\", "\\"), action
    assert f"- Next action: {action}\n" in compact[1]["hookSpecificOutput"]["additionalContext"], compact
    # The Stop gate blocks too, for the same reason: recorded again, the section would stop at it.
    cause_text = action.removeprefix("restore an unreadable record. ").removesuffix(".")
    assert stop["decision"] == "block" and f"({cause_text}; " in stop["reason"], stop
    assert "Restore each file it cannot read" in stop["reason"] and "unrecorded" not in stop["reason"], stop
    if damage == "a-loop":
        limits.unlink()
        limits.write_text("Labels stay short.\n", encoding="utf-8")
    assert json.loads(cli(forge, capsys, "status", "--path", str(planning))[1])["remaining_sections"] == []


@BOUND_BY_PERMISSIONS
def test_a_disputed_section_still_says_to_restore_a_linked_contract_it_cannot_read(forge, project, capsys,
                                                                                  monkeypatch):
    """Disputed once its record no longer held, a section waits for the user's ruling, but a contract document it links
    to that cannot be read comes first, as status says: the Stop gate blocks and still names the ruling."""
    root, planning = project
    limits = planning / "docs/limits.md"
    limits.parent.mkdir()
    limits.write_text("Labels stay short.\n", encoding="utf-8")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(f"{section.read_text(encoding='utf-8')}\nKeep [the limits](../docs/limits.md).\n",
                       encoding="utf-8")
    finish_run(forge, capsys, root, planning)
    limits.write_text("Labels stay shorter.\n", encoding="utf-8")  # The record no longer holds.
    code, out, _ = cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                       "--stage", "disputed", "--reason", "REQ-001 contradicts the caller contract.",
                       "--requirement", "REQ-001")
    assert code == 0, out
    note = f"nicodeen: unproven sections wait for the user's ruling: {SECTION} (disputed)."
    assert run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)[:2] == (0, {"systemMessage": note})
    with unreadable(limits.parent):
        cause, stop = cause_of(limits), run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)[1]
    assert stop["decision"] == "block" and cause in stop["reason"] and str(limits) in stop["reason"], stop
    assert "Restore each file it cannot read" in stop["reason"] and stop["reason"].endswith(note), stop


@BOUND_BY_PERMISSIONS
def test_a_section_in_progress_says_to_repair_a_file_it_cannot_read(forge, project, capsys):
    """Such as a source file it owns, which is no record: its saved progress still holds. A link there, even one that
    loops, is a changed input."""
    root, planning = project
    code, out, _ = cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                       "--stage", "red", "--command", "uv run pytest tests/test_labels.py", "--result", "1 failed")
    assert code == 0, out
    source = root / "src/labels.py"
    with unreadable(source):
        status = cli(forge, capsys, "status", "--path", str(planning))
    action = json.loads(status[1])["next_action"]
    assert status[0] == 0 and action == (f"repair what {SECTION} cannot read, then revalidate it: "
                                         f"[Errno 13] Permission denied: {str(source)!r}"), action


@pytest.mark.parametrize("text, encoding", [("{", "utf-8"), ("[]", "utf-8"), ("{}", "utf-16")])
def test_stop_gate_names_a_final_suite_receipt_it_cannot_read_once(forge, project, capsys, monkeypatch, text, encoding):
    """Saved but unread, the receipt is stale for that reason; it is not missing too."""
    root, planning = project
    finish_run(forge, capsys, root, planning)
    (planning / "implementation/verification/integration.json").write_text(text, encoding=encoding)
    _, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)
    assert answer["decision"] == "block" and "stale receipts: integration (" in answer["reason"], answer
    assert "no final integration receipt" not in answer["reason"], answer


@pytest.mark.parametrize("legacy", [False, True], ids=["record", "legacy-record"])
@pytest.mark.parametrize("damage", [pytest.param(None, marks=BOUND_BY_PERMISSIONS), loop_it], ids=["closed", "a-loop"])
def test_stop_gate_blocks_at_a_review_folder_it_cannot_read(forge, project, capsys, monkeypatch, damage, legacy):
    """As status refuses it: whatever it holds may name work left, such as the review a record saved before review
    statuses cites. Every Python version reads it alike."""
    root, planning = project
    finish_run(forge, capsys, root, planning)
    folder = planning / "implementation/code_review"
    folder.mkdir(exist_ok=True)
    (folder / f"{SECTION}-review.md").write_text("Verdict: pass\nReviewed: src/labels.py\n", encoding="utf-8")
    if legacy:
        state = planning / "implementation/zagrosi_implement_state.json"
        saved = json.loads(state.read_text(encoding="utf-8"))
        del saved["completed_sections"][SECTION]["review_status"]
        state.write_text(json.dumps(saved), encoding="utf-8")
    assert run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)[:2] == (0, None)
    if damage:
        damage(folder)
    cause = "Permission denied" if damage is None else cause_of(folder)
    with unreadable(*[folder] * (damage is None)):
        stop = run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)
        compact = run_hook(forge, capsys, monkeypatch, "compact", COMPACT, planning)
    unchecked = f"nicodeen cannot check whether run {planning} is finished: "
    if legacy:
        assert stop[0] == 0 and stop[1]["reason"].startswith(unchecked) and cause in stop[1]["reason"], stop
        assert compact[0] == 1 and cause in compact[2], compact
    else:
        assert stop == (0, {"decision": "block", "reason": f"{unchecked}Cannot read {folder}: {cause}."}, "")
        assert (f"- Next action: restore an unreadable record. Cannot read {folder}: {cause}.\n"
                in compact[1]["hookSpecificOutput"]["additionalContext"]), compact


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("closed", ["implementation/verification/history",
                                    f"implementation/verification/history/{SECTION}"])
def test_stop_gate_names_a_closed_folder_holding_tracked_files(forge, tmp_path, capsys, monkeypatch, closed):
    """Up to Python 3.13 looking up a file below it raises; later versions take such a file for a missing one."""
    planning = finished(forge, tmp_path) / PLAN
    assert run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)[:2] == (0, None)
    with unreadable(planning / closed):
        _, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", STOP, planning)
    assert answer["decision"] == "block" and f"Permission denied: '{planning / closed}" in answer["reason"], answer


def final_suite(forge, capsys, monkeypatch, repo: Path) -> tuple[int, dict]:
    """Capture the plan's declared check as its final suite, passing."""
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, out, _ = cli(forge, capsys, "implement-verify", "--planning-dir", str(repo / PLAN), "--target-dir",
                       str(repo), "--", *CHECK)
    return code, json.loads(out)


@BOUND_BY_PERMISSIONS
def test_the_final_suite_names_a_closed_nested_repository(forge, tmp_path, capsys, monkeypatch):
    """Its files are part of the source the receipt binds, so a run beside it proves nothing."""
    repo = finished(forge, tmp_path)
    nested = repo / "vendor"
    nested.mkdir()
    for args in (("init", "-q"), ("-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "--allow-empty", "-qm", "Base")):
        subprocess.run(["git", *args], cwd=nested, check=True, capture_output=True)
    subprocess.run(["git", "add", "vendor"], cwd=repo, check=True, capture_output=True)
    with unreadable(nested):
        code, out = final_suite(forge, capsys, monkeypatch, repo)
    assert code == 1 and f"Permission denied: '{nested / '.git'}'" in out["error"], out


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("name", ["extra", "dir é"])
def test_the_final_suite_names_a_closed_folder_git_does_not_track(forge, tmp_path, capsys, monkeypatch, name):
    """Git lists none of its files and only warns, so a run beside it proves nothing about them."""
    repo = finished(forge, tmp_path)
    folder = repo / name
    (folder / "sub").mkdir(parents=True)
    (folder / "sub/data.txt").write_text("v1\n", encoding="utf-8")
    with unreadable(folder):
        code, out = final_suite(forge, capsys, monkeypatch, repo)
    assert code == 1 and f"Permission denied: '{folder}'" in out["error"], out


def test_stop_gate_waits_for_whole_change_rulings_on_deferred_reviews(forge, tmp_path, capsys, monkeypatch):
    root = tmp_path / "repo"
    planning, second = two_sections(root / ".planning"), "section-02-consumer"
    stop = {"hook_event_name": "Stop"}
    code, out, _ = cli(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                       "--target-dir", str(root), "--flight", "off")
    assert code == 0, out
    for section in (SECTION, second):
        code, out, _ = cli(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(root), "--section", section, "--review-status", "deferred",
                           "--verification-outcome", "passed", "--verification-source", "attestation",
                           "--verification", "pytest -q", *MANUAL_WAIVER, "--flight", "off")
        assert code == 0, out
        if section == SECTION:  # Mid-run, the whole-change review is not due yet.
            assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)
    code, out, _ = cli(forge, capsys, "implement-verify", "--planning-dir", str(planning), "--target-dir", str(root),
                       "--source", "attestation", "--outcome", "passed", "--evidence", "Suite passed")
    assert code == 0, out
    # Every section is recorded and the integration receipt passes, but no section review saw the deferred ones.
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    assert f"(whole-change rulings must declare Reviewed: {SECTION}, {second})" in answer["reason"]
    code, out, _ = cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", second,
                       "--stage", "review", "--notes",
                       f"Whole-change rulings: claude-opus-5-5: Reviewed: {SECTION}, {second}. No findings.")
    assert code == 0, out
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)


def cut_short(path: Path) -> None:
    path.write_text("{", encoding="utf-8")


def nest_too_deep(path: Path) -> None:
    path.write_text(TOO_DEEP, encoding="utf-8")


def lead_nowhere(path: Path) -> None:
    link_to_itself(path)  # Skips the test where the system makes no links.
    path.unlink()
    path.symlink_to("missing")


def cut_off_the_manifest(path: Path) -> None:
    path.write_text("# Sections\n\n<!-- SECTION_MANIFEST\n", encoding="utf-8")


def leave_missing(path: Path) -> None:
    assert not path.exists()


def save_as_utf_16(path: Path) -> None:
    path.write_text("# Sections", encoding="utf-16")  # As `>` does in Windows PowerShell 5.1.


def loop_the_only_state(path: Path) -> None:
    path.with_name("zagrosi_implement_state.json").unlink()
    link_to_itself(path)


@pytest.mark.parametrize("name, damage, cause", [
    (".", lead_nowhere, ""),  # As to a volume not mounted now.
    ("sections", link_to_itself, "sections"),
    ("sections/index.md", link_to_itself, "index.md"),
    ("sections/index.md", save_as_utf_16, "codec can't decode"),
    ("sections/index.md", cut_off_the_manifest, "Missing SECTION_MANIFEST block"),
    ("sections/index.md", leave_missing, "index.md"),
    ("implementation", link_to_itself, "implementation"),
    ("implementation", lead_nowhere, "implementation"),
    ("implementation", Path.touch, "implementation"),
    ("implementation/zagrosi_implement_state.json", Path.mkdir, "zagrosi_implement_state.json"),
    ("implementation/zagrosi_implement_state.json", lead_nowhere, "A broken link"),
    ("implementation/deep_implement_state.json", loop_the_only_state, "deep_implement_state.json"),
    ("implementation/zagrosi_implement_config.json", link_to_itself, "zagrosi_implement_config.json"),
    ("implementation/zagrosi_implement_config.json", cut_short, "line 1 column 2"),
    ("implementation/nicodeen-progress.json", link_to_itself, "nicodeen-progress.json"),
    ("implementation/nicodeen-progress.json", cut_short, "line 1 column 2"),
    ("implementation/nicodeen-progress.json", nest_too_deep, ""),
    ("implementation/nicodeen-progress.json", Path.mkdir, "nicodeen-progress.json"),
    ("implementation/verification", Path.touch, "verification"),
    *(pytest.param(name, getattr(os, "mkfifo", None), "Not a regular file", marks=NAMED_PIPES) for name in (
        "codex-plan.md", "sections/index.md", f"sections/{SECTION}.md", "implementation/zagrosi_implement_config.json",
        "implementation/zagrosi_implement_state.json", "implementation/nicodeen-progress.json",
        "implementation/verification/integration.json")),
    ("implementation/verification", link_to_itself, "verification"),
    ("implementation/verification", lead_nowhere, "verification"),
    ("implementation/verification/integration.json", link_to_itself, "integration.json"),
    (f"implementation/verification/{SECTION}.json", cut_short, "line 1 column 2"),
])
def test_stop_gate_blocks_when_it_cannot_read_a_record(forge, project, capsys, monkeypatch, name, damage, cause):
    _, planning = project
    assert cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
               "--stage", "green", "--command", "pytest", "--result", "1 passed")[0] == 0
    damaged = planning / name
    damaged.parent.mkdir(exist_ok=True)
    if damaged.exists():
        damaged.rename(damaged.with_name("moved"))
    damage(damaged)
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    assert "cannot check whether run" in answer["reason"] and cause in answer["reason"]
    assert str(damaged) in answer["reason"].replace("\\\\", "\\")  # Python doubles backslashes in some errors.


@pytest.mark.parametrize("name, record", [
    ("status.json", {"version": 1, "mode": "state-first"}),
    ("status.json", {"version": 1, "mode": "direct"}),
    ("zagrosi_implement_config.json", {}),  # A detached root.
])
def test_stop_gate_stays_silent_on_a_run_it_does_not_check(forge, tmp_path, capsys, monkeypatch, name, record):
    (tmp_path / name).write_text(json.dumps(record), encoding="utf-8")
    link_to_itself(tmp_path / "implementation")
    code, answer, err = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, tmp_path)
    assert (code, answer) == (0, None), err


def test_stop_gate_counts_work_saved_without_a_state(forge, project, capsys, monkeypatch):
    """`implement-progress` needs no `implement-setup` before it, and a state file can be lost."""
    _, planning = project
    (planning / "implementation/zagrosi_implement_state.json").unlink()
    stop = {"hook_event_name": "Stop"}
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)
    assert cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
               "--stage", "green", "--command", "pytest", "--result", "1 passed")[0] == 0
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, planning)
    assert code == 0 and answer is not None and f"unrecorded sections: {SECTION})" in answer["reason"], answer
    (planning / "sections/index.md").unlink()
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, planning)
    assert code == 0 and answer is not None and "lists no sections" in answer["reason"], answer
    (planning / "implementation/nicodeen-progress.json").unlink()  # Such as a debug case without a plan.
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)


@pytest.mark.parametrize("folder", ["sections", "implementation"])
def test_stop_gate_reads_the_plan_status_reads_for_its_folder(forge, project, capsys, monkeypatch, folder):
    """As the context hooks installed beside it do."""
    root, planning = project
    cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "started")
    assert install(forge, capsys, root, planning / folder, "claude", "--stop-gate")[0] == 0
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning / folder)
    assert code == 0 and answer is not None and f"run {planning} is not finished" in answer["reason"], answer
    (planning / folder).rename(planning / "moved")  # The saved records still show the work; without them nothing does.
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning / folder)
    assert code == 0 and ("lists no sections" in answer["reason"] if folder == "sections" else answer is None), answer


@pytest.mark.parametrize("set_up", [True, False])  # `implement-progress` needs no `implement-setup` before it.
def test_stop_gate_knows_a_plans_own_folder_without_its_index(forge, project, capsys, monkeypatch, set_up):
    """A detached root may bear that folder's name too, but its settings name the root."""
    _, planning = project
    records, index, stop = planning / "implementation", planning / "sections/index.md", {"hook_event_name": "Stop"}
    cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "started")
    if not set_up:
        (records / "zagrosi_implement_config.json").unlink()
        (records / "zagrosi_implement_state.json").unlink()
    index.unlink()
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, records)
    assert code == 0 and answer is not None and "lists no sections" in answer["reason"], answer
    (records / "zagrosi_implement_config.json").write_text(json.dumps({"implementation_root": str(records)}))
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, records)[:2] == (0, None)
    link_to_itself(index)
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, records)
    assert code == 0 and answer is not None and str(index) in answer["reason"].replace("\\\\", "\\"), answer


@BOUND_BY_PERMISSIONS
def test_stop_gate_blocks_for_a_plans_own_folder_beside_closed_sections(forge, project, capsys, monkeypatch):
    _, planning = project
    with unreadable(planning / "sections"):
        code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"},
                                   planning / "implementation")
    assert code == 0 and answer is not None and "Permission denied" in answer["reason"], answer


def test_hooks_read_the_run_their_path_leads_to(forge, project, capsys, monkeypatch, tmp_path):
    """`link/..` is the folder above what the link leads to, not the one that holds it; `file/..` is none."""
    root, planning = project
    cli(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "started")
    stop, below_a_file = {"hook_event_name": "Stop"}, f"{root}/README.md/../.planning"
    (root / "README.md").touch()
    if os.name != "nt":  # Windows takes `..` out of a path by its text.
        code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, below_a_file)
        assert code == 0 and answer is not None and "Not a directory" in answer["reason"], answer
        for args in ("resume",), ("hooks", "install", "--host", "claude", "--target-dir", str(root)):
            code, out, _ = cli(forge, capsys, *args, "--planning-dir", below_a_file)
            assert code == 1 and "Not a directory" in json.loads(out)["error"], out
    (tmp_path / "elsewhere/deep").mkdir(parents=True)
    run = planning if os.name == "nt" else planning.rename(tmp_path / "elsewhere/.planning")
    link_to_itself(root / "link")  # Skips the test where the system makes no links.
    (root / "link").unlink()
    (root / "link").symlink_to(tmp_path / "elsewhere/deep", target_is_directory=True)
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, f"{root}/link/../.planning")
    assert code == 0 and answer is not None and f"run {run} is not finished" in answer["reason"], answer
    assert install(forge, capsys, root, f"{root}/link/../.planning", "claude")[0] == 0
    assert str(run) in (root / ".claude/settings.json").read_text(encoding="utf-8").replace("\\\\", "\\")


@BOUND_BY_PERMISSIONS
def test_the_context_brief_names_a_closed_reviews_folder_as_status_does(forge, project, capsys, monkeypatch):
    """Taken for an empty one, it would ask again for the plan review that status says it cannot read."""
    _, planning = project
    reviews = planning / "reviews"
    reviews.mkdir()
    (reviews / "plan-review.md").write_text("Verdict: pass\n", encoding="utf-8")
    with unreadable(reviews):
        code, out, _ = cli(forge, capsys, "status", "--path", str(planning))
        brief = run_hook(forge, capsys, monkeypatch, "compact", COMPACT, planning)
    assert code == 1 and json.loads(out)["error_code"] == "planning-unreadable", out
    assert brief[0] == 1 and brief[1] is None and str(reviews) in brief[2] and "Permission denied" in brief[2], brief


@BOUND_BY_PERMISSIONS
def test_stop_gate_blocks_when_its_receipts_are_closed(forge, project, capsys, monkeypatch):
    _, planning = project
    receipts = planning / "implementation/verification"
    receipts.mkdir()
    with unreadable(receipts):
        code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    assert f"Cannot read {receipts}: Permission denied." in answer["reason"]


def test_stop_gate_says_why_it_cannot_read_the_integration_receipt(forge, project, capsys, monkeypatch):
    _, planning = project
    (planning / "implementation/verification").mkdir()
    cut_short(planning / "implementation/verification/integration.json")
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    receipt = planning / "implementation/verification/integration.json"
    assert f"stale receipts: integration ({receipt} is not valid JSON (Expecting property" in answer["reason"], answer


@UNKNOWN_HOME
def test_stop_gate_blocks_when_its_run_is_in_an_unknown_home(forge, capsys, monkeypatch):
    run = "~no-such-user/plan"
    assert run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, run) == (0, {
        "decision": "block", "reason": f"nicodeen cannot check whether run {run} is finished: "
                                       f"No home folder is known for {run}."}, "")


@UNKNOWN_HOME
def test_stop_gate_blocks_when_the_saved_brief_is_in_an_unknown_home(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path)
    assert record(forge, capsys, planning, target)[0] == 0
    brief = "~no-such-user/spec.md"
    (planning / "zagrosi_plan_config.json").write_text(json.dumps({"initial_file": brief}), encoding="utf-8")
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", {"hook_event_name": "Stop"}, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block"
    assert invoke(forge, capsys, "status", "--path", str(planning))[0] == 0
    code, payload = record(forge, capsys, planning, target)
    assert code == 1 and payload["error"] == f"No home folder is known for {brief}.", payload


@pytest.mark.parametrize("looping", ["target", "target/src"])
def test_a_finished_run_is_still_read_when_its_code_becomes_a_loop(forge, tmp_path, capsys, monkeypatch, looping):
    """Nothing can look up the code any more, so its evidence is stale; a traceback would let the stop gate pass."""
    planning, target = started(forge, capsys, tmp_path)
    stop, plan = {"hook_event_name": "Stop"}, ("--planning-dir", str(planning))
    assert record(forge, capsys, planning, target)[0] == 0
    assert invoke(forge, capsys, "implement-verify", *plan, "--source", "attestation", "--outcome", "passed",
                  "--evidence", "Suite passed")[0] == 0
    link_to_itself(planning / "codex-evidence.md")  # A document the plan does without.
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)
    shutil.rmtree(tmp_path / looping)
    link_to_itself(tmp_path / looping)
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, planning)
    assert code == 0 and answer["decision"] == "block" and "is not finished" in answer["reason"], answer
    assert invoke(forge, capsys, "status", "--path", str(planning))[0] == 0
    assert invoke(forge, capsys, "resume", *plan)[0] == 0
    for command in ("postflight", "--phase", "implement", *plan), ("implement-verify", *plan, "--", sys.executable, "-V"):
        code, payload = invoke(forge, capsys, *command)
        assert code == 1 and payload["success"] is False, payload


def install(forge, capsys, root, planning, host, *extra):
    code, out, _ = cli(forge, capsys, "hooks", "install", "--host", host, "--target-dir", str(root),
                       "--planning-dir", str(planning), *extra)
    return code, json.loads(out)


def test_claude_install_merges_reinstalls_and_uninstalls_only_forge_entries(forge, project, capsys):
    root, planning = project
    settings = root / ".claude/settings.json"
    settings.parent.mkdir()
    user_hook = {"matcher": "Bash", "hooks": [{"type": "command", "command": "./audit.sh"}]}
    original = {"permissions": {"allow": ["Bash(ls *)"]}, "hooks": {"PermissionRequest": [user_hook]}, "model": "x"}
    settings.write_text(json.dumps(original), encoding="utf-8")
    code, dry = install(forge, capsys, root, planning, "claude", "--dry-run")
    assert code == 0 and dry["dry_run"] and not dry["written"]
    assert json.loads(settings.read_text(encoding="utf-8")) == original
    code, payload = install(forge, capsys, root, planning, "claude")
    assert payload["written"] and settings.read_text(encoding="utf-8") == payload["content"] == dry["content"]
    written = json.loads(payload["content"])
    assert written["permissions"] == original["permissions"] and written["model"] == "x"
    assert written["hooks"]["PermissionRequest"][0] == user_hook
    assert sorted(written["hooks"]) == ["PermissionRequest", "SessionStart", "UserPromptSubmit"]
    handler = written["hooks"]["SessionStart"][0]["hooks"][0]
    assert written["hooks"]["SessionStart"][0]["matcher"] == "compact"
    assert handler["command"] == forge.command_args.INTERPRETER
    assert handler["args"] == ["-I", "-c", forge.hook_launcher.LAUNCHER, str(forge.package.CLI_PATH), "hooks", "run",
                               "compact", "--planning-dir", str(planning)]
    code, again = install(forge, capsys, root, planning, "claude", "--stop-gate")
    assert again["replaced_entries"] == 0  # The three context hooks stay as they were; the Stop gate is new.
    hooks = json.loads(settings.read_text(encoding="utf-8"))["hooks"]
    assert [len(hooks[event]) for event in ("PermissionRequest", "SessionStart", "UserPromptSubmit", "Stop")] == [2, 1, 1, 1]
    code, out, _ = cli(forge, capsys, "hooks", "uninstall", "--host", "claude", "--target-dir", str(root))
    assert code == 0 and json.loads(out)["removed_entries"] == 4
    assert json.loads(settings.read_text(encoding="utf-8")) == original


def test_install_and_uninstall_replace_entries_a_forge_era_install_wrote(forge, project, capsys):
    """Entries naming the old plugin's helper path still count: the helper's name did not change."""
    root, planning = project
    settings = root / ".claude/settings.json"
    settings.parent.mkdir()
    helper = "/home/u/.claude/plugins/cache/zagrosi/zagrosi-forge/0.7.34/scripts/zagrosi_skills.py"
    old = {"type": "command", "command": "python3",
           "args": ["-I", "-c", forge.hook_launcher.LAUNCHER, helper, "hooks", "run", "scope", "--planning-dir", str(planning)]}
    settings.write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [old]}]}}), encoding="utf-8")
    code, payload = install(forge, capsys, root, planning, "claude")
    assert code == 0 and payload["replaced_entries"] == 1 and helper not in payload["content"], payload
    code, out, _ = cli(forge, capsys, "hooks", "uninstall", "--host", "claude", "--target-dir", str(root))
    assert code == 0 and json.loads(out)["removed_entries"] == 3


def test_install_counts_only_entries_it_changes(forge, project, capsys):
    """`replaced_entries` counts the entries of the kinds an install writes that it changed or dropped, and
    `removed_entries` those an uninstall removed; the Forge-era key names are gone."""
    root, planning = project
    code, first = install(forge, capsys, root, planning, "claude")
    assert code == 0 and first["replaced_entries"] == 0 and first["written"]
    code, again = install(forge, capsys, root, planning, "claude")
    assert code == 0 and again["replaced_entries"] == 0 and not again["written"]
    settings = root / ".claude/settings.json"
    document = json.loads(settings.read_text(encoding="utf-8"))
    document["hooks"]["UserPromptSubmit"] *= 2
    settings.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    code, deduped = install(forge, capsys, root, planning, "claude")  # One of two equal entries goes.
    assert code == 0 and deduped["replaced_entries"] == 1 and deduped["written"], deduped
    assert json.loads(deduped["content"])["hooks"]["UserPromptSubmit"] == document["hooks"]["UserPromptSubmit"][:1]
    code, gate = install(forge, capsys, root, planning, "claude", "--stop-gate")
    assert code == 0 and gate["replaced_entries"] == 0 and gate["written"]
    code, dropped = install(forge, capsys, root, planning, "claude")  # Without --stop-gate the gate goes.
    assert code == 0 and dropped["replaced_entries"] == 1 and dropped["written"]
    code, out, _ = cli(forge, capsys, "hooks", "uninstall", "--host", "claude", "--target-dir", str(root))
    removed = json.loads(out)
    assert code == 0 and removed["removed_entries"] == 3
    assert not any(key.endswith("_forge_entries") for payload in (first, again, gate, dropped, removed) for key in payload)


def test_reinstall_keeps_each_entry_in_place(forge, project, capsys):
    """An entry keeps its place among the others of its event, so reinstalling the context hooks after the rule
    briefs, which share SessionStart with them, leaves the file as it was."""
    root, planning = project
    settings = root / ".claude/settings.json"
    assert install(forge, capsys, root, planning, "claude")[0] == 0
    code, out, _ = cli(forge, capsys, "hooks", "install", "--host", "claude", "--target-dir", str(root),
                       "--rule-briefs")
    assert code == 0 and json.loads(out)["written"]
    before = settings.read_bytes()
    assert len(json.loads(before)["hooks"]["SessionStart"]) == 2
    code, payload = install(forge, capsys, root, planning, "claude")
    assert code == 0 and not payload["written"] and payload["replaced_entries"] == 0, payload
    assert settings.read_bytes() == before


def test_reinstall_puts_a_changed_entry_where_the_old_one_was(forge, project, capsys):
    """An install that rewrites an entry puts it where the entry it replaces stood, ahead of the user's own hook that
    followed it, and appends only kinds the event did not hold."""
    root, planning = project
    settings = root / ".claude/settings.json"
    settings.parent.mkdir()
    helper = "/home/u/.claude/plugins/cache/zagrosi/zagrosi-forge/0.7.34/scripts/zagrosi_skills.py"
    old = {"type": "command", "command": "python3",
           "args": ["-I", "-c", forge.hook_launcher.LAUNCHER, helper, "hooks", "run", "scope", "--planning-dir", str(planning)]}
    mine = {"hooks": [{"type": "command", "command": "echo mine"}]}
    settings.write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [old]}, mine]}}), encoding="utf-8")
    code, payload = install(forge, capsys, root, planning, "claude")
    groups = json.loads(payload["content"])["hooks"]["UserPromptSubmit"]
    assert code == 0 and payload["replaced_entries"] == 1 and groups[1] == mine and len(groups) == 2, payload
    assert forge.hook_settings.hook_name(groups[0]["hooks"][0]) == "scope" and helper not in json.dumps(groups[0])


def test_pretty_install_shows_what_changes_and_what_to_do_next(forge, project, capsys):
    """Readable install and uninstall output keeps the counts and next steps beside the file's text, and asks for
    the review in /hooks only when the file changes."""
    root, planning = project
    (root / ".codex").mkdir()  # The user's own hook, whose command holds a line separator.
    (root / ".codex/hooks.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
        {"type": "command", "command": "echo a\u2028b"}]}]}}, ensure_ascii=False), encoding="utf-8")
    args = ("hooks", "install", "--host", "codex", "--target-dir", str(root), "--planning-dir", str(planning))
    dry = json.loads(cli(forge, capsys, *args, "--dry-run")[1])
    assert dry["changes"] and not dry["written"], dry
    code, out, _ = cli(forge, capsys, "--pretty", *args, "--dry-run")
    lines = out.split("\n")
    assert code == 0 and "Written: no (dry run; the file would change)" in lines and "Replaced entries: 0" in lines
    assert "Hooks: permission on PermissionRequest, compact on SessionStart, scope on UserPromptSubmit" in lines, out
    assert any(line.startswith("Next: Codex skips new or changed hooks") for line in lines), out
    assert any(line.startswith("Next: Prove the hooks answer: ") for line in lines), out
    text = [line if line.isprintable() else repr(line) for line in dry["content"].removesuffix("\n").split("\n")]
    assert lines[lines.index("") + 1:-1] == text and any("\\u2028" in line for line in text), out
    assert cli(forge, capsys, *args)[0] == 0
    code, out, _ = cli(forge, capsys, "--pretty", *args)
    assert code == 0 and "Written: no (no change)" in out.split("\n") and "Codex skips" not in out, out
    code, out, _ = cli(forge, capsys, "--pretty", "hooks", "uninstall", "--host", "codex", "--target-dir", str(root))
    assert code == 0 and "Written: yes" in out.split("\n") and "Removed entries: 3" in out.split("\n"), out


def test_pretty_self_test_lists_each_hook(forge, project, capsys):
    """Readable self-test output names each installed hook with its event and checks, as the JSON does."""
    root, planning = project
    assert install(forge, capsys, root, planning, "codex")[0] == 0
    code, out, _ = cli(forge, capsys, "--pretty", "hooks", "self-test", "--host", "codex", "--target-dir", str(root))
    assert code == 0, out
    assert "Status: PASS" in out and str(root / ".codex/hooks.json") in out
    for hook, event in (("permission", "PermissionRequest"), ("compact", "SessionStart"),
                        ("scope", "UserPromptSubmit")):
        assert any(line.startswith(f"[PASS] {hook} on {event}") and "check" in line for line in out.splitlines()), out
    (root / ".codex/hooks.json").write_text('{"hooks": {}}', encoding="utf-8")
    code, out, _ = cli(forge, capsys, "--pretty", "hooks", "self-test", "--host", "codex", "--target-dir", str(root))
    assert code == 1 and "Status: FAIL" in out and "Missing: compact, permission, scope" in out, out
    assert "Next action: no nicodeen hooks are installed" in out, out


def test_codex_install_writes_project_hooks_json_with_regex_matchers(forge, project, capsys):
    root, planning = project
    code, payload = install(forge, capsys, root, planning, "codex")
    hooks = json.loads((root / ".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert code == 0 and payload["written"] and "trust" in payload["next_steps"][0]
    assert hooks["PermissionRequest"][0]["matcher"] == "^Bash$" and hooks["SessionStart"][0]["matcher"] == "^compact$"
    command = hooks["UserPromptSubmit"][0]["hooks"][0]["command"]
    argv = forge.hook_entries.hook_argv("scope", planning)
    assert command == (subprocess.list2cmdline(argv) if os.name == "nt" else posix_command(argv))
    assert "Stop" not in hooks and not (root / ".claude").exists()


def test_install_refuses_user_config_missing_projects_and_unreadable_files(forge, project, capsys, tmp_path,
                                                                           monkeypatch):
    root, planning = project
    configured = tmp_path / "configured"
    configured.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(configured / ".claude"))
    monkeypatch.setenv("CODEX_HOME", str(configured / ".codex"))
    for target in (tmp_path / "home", configured):  # The home default stays refused beside a configured one.
        for host, folder in (("claude", ".claude"), ("codex", ".codex")):
            code, payload = install(forge, capsys, target, planning, host)
            assert code == 1 and "user" in payload["error"] and not (target / folder).exists()
    code, payload = install(forge, capsys, tmp_path / "typo", planning, "claude")
    assert code == 1 and "No project directory" in payload["error"] and not (tmp_path / "typo").exists()
    (root / ".claude").mkdir()
    (root / ".claude/settings.json").write_text("{\n  // comment\n}\n", encoding="utf-8")
    code, payload = install(forge, capsys, root, planning, "claude")
    assert code == 1 and (root / ".claude/settings.json").read_text(encoding="utf-8") == "{\n  // comment\n}\n"


@pytest.mark.parametrize("host, linked", [("claude", ".claude"), ("codex", ".codex"), ("claude", "target"),
                                          ("codex", "ancestor")])
def test_install_refuses_a_symbolic_link_anywhere_on_the_settings_path(forge, project, capsys, tmp_path, host, linked):
    root, planning = project
    real = tmp_path / "real"
    (real / "repo").mkdir(parents=True)
    link, target = {".claude": (root / ".claude", root), ".codex": (root / ".codex", root),
                    "target": (tmp_path / "linked-repo", tmp_path / "linked-repo"),
                    "ancestor": (tmp_path / "linked-parent", tmp_path / "linked-parent" / "repo")}[linked]
    try:
        link.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks unavailable")
    before = sorted(real.rglob("*"))
    code, payload = install(forge, capsys, target, planning, host)
    assert code == 1 and "symbolic link" in payload["error"] and sorted(real.rglob("*")) == before


def test_install_and_self_test_refuse_a_folder_that_holds_no_forge_run(forge, project, capsys, tmp_path):
    root, planning = project
    empty = tmp_path / "not-a-run"
    empty.mkdir()
    code, payload = install(forge, capsys, root, empty, "claude")
    assert code == 1 and payload["error_code"] == "no-forge-run" and "--planning-dir" in payload["next_action"]
    assert not (root / ".claude").exists()
    assert install(forge, capsys, root, planning, "claude")[0] == 0
    shutil.rmtree(planning)  # A moved or deleted run leaves hooks that only ever stay silent.
    code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", "claude", "--target-dir", str(root))
    payload = json.loads(out)
    assert code == 1 and payload["error_code"] == "no-forge-run" and "hooks install" in payload["next_action"]


def test_install_and_self_test_say_why_a_run_has_no_brief(tmp_path):
    """Both folders hold a run, so neither refusal may say that there is none."""
    root, plan, detached = tmp_path / "repo", make_plan(tmp_path / "plan"), tmp_path / "detached"
    root.mkdir()
    detached.mkdir()
    (detached / "zagrosi_implement_config.json").write_text("{}", encoding="utf-8")
    project = ("--host", "claude", "--target-dir", str(root))

    def refusal(*args):
        result = run_raw("hooks", *args, *project)
        payload = json.loads(result.stdout)
        assert result.returncode == 1 and payload.pop("success") is False and payload.pop("error_code") == "no-resume-brief"
        return payload

    silent = "so the context hooks would stay silent."
    assert refusal("install", "--planning-dir", str(detached)) == {
        "error": f"The run at {detached} is detached, {silent}", "next_action": "read the run with status instead"}
    no_progress = f"The plan at {plan} has no saved progress yet, {silent}"
    assert refusal("install", "--planning-dir", str(plan)) == {
        "error": no_progress, "next_action": "run plan-setup or implement-setup for the plan, then install again"}
    run_cmd("plan-setup", "--file", str(plan / "spec.md"))
    run_cmd("hooks", "install", "--planning-dir", str(plan), *project)
    (plan / "zagrosi_plan_config.json").unlink()
    assert refusal("self-test") == {
        "error": no_progress, "next_action": "run plan-setup or implement-setup for the plan, then hooks self-test again"}


def test_pretty_refusals_name_no_planning_dir_they_lack(tmp_path):
    result = run_raw("--pretty", "hooks", "install", "--host", "claude", "--target-dir", str(tmp_path),
                     "--planning-dir", str(tmp_path / "missing"))
    assert result.returncode == 1 and "Error: No nicodeen run at" in result.stdout
    assert "Planning dir" not in result.stdout
    result = run_raw("--pretty", "status", "--path", str(tmp_path))
    assert result.returncode == 1 and f"Planning dir: {tmp_path}\n" in result.stdout, result.stdout


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_self_test_runs_each_installed_hook_and_flags_edits(forge, project, capsys, host):
    root, planning = project
    install(forge, capsys, root, planning, host, "--stop-gate")
    code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", host, "--target-dir", str(root))
    report = json.loads(out)
    assert code == 0, report
    assert {item["hook"]: item["passed"] for item in report["hooks"]} == dict.fromkeys(
        ("permission", "compact", "scope", "stop"), True)
    path = root / (".claude/settings.json" if host == "claude" else ".codex/hooks.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    handler = document["hooks"]["UserPromptSubmit"][0]["hooks"][0]
    handler["timeout"] = 5
    path.write_text(json.dumps(document), encoding="utf-8")
    code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", host, "--target-dir", str(root))
    report = json.loads(out)
    assert code == 1 and [item["hook"] for item in report["hooks"] if not item["passed"]] == ["scope"]
    cli(forge, capsys, "hooks", "uninstall", "--host", host, "--target-dir", str(root))
    code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", host, "--target-dir", str(root))
    assert code == 1 and json.loads(out)["missing"] == ["compact", "permission", "scope"]


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_context_hooks_and_briefs_outlive_an_update(project, capsys, tmp_path, host):
    """Entries one version installed run the next one as they are, once an update has replaced the old folder."""
    root, planning = project
    old = cache_copy(tmp_path / "home" / f".{host}/plugins", "0.9.9")
    assert install(load_runtime(old), capsys, root, planning, host, "--stop-gate", "--rule-briefs")[0] == 0
    new = load_runtime(update(old, "0.9.10"))
    code, out, _ = cli(new, capsys, "hooks", "self-test", "--host", host, "--target-dir", str(root))
    report = json.loads(out)
    assert code == 0 and report["missing"] == [], report
    table = new.hook_table
    assert {item["hook"] for item in report["hooks"]} == set(table.HOOKS) - {"guard", *table.UNDO, *table.CHECKS}


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_installed_entry_is_the_same_from_every_version(project, capsys, tmp_path, host):
    """Codex approves a hook by the hash of its command, so a reinstall from another version must keep the text."""
    root, planning = project
    first, second = (load_runtime(cache_copy(tmp_path / "plugins", version)) for version in ("0.9.9", "0.10.0"))
    code, installed = install(first, capsys, root, planning, host, "--guardrails", "--rule-briefs")
    assert code == 0 and installed["written"] and "0.9.9" not in installed["content"], installed
    code, again = install(second, capsys, root, planning, host, "--guardrails", "--rule-briefs")
    assert code == 0 and not again["changes"] and again["content"] == installed["content"], again


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_entries_projects_keep_are_written_and_answered(forge, project, capsys, monkeypatch, tmp_path, host):
    root, planning = project
    copies = tmp_path / "plugins/cache/zagrosi/nicodeen"
    monkeypatch.setattr(forge.hook_launcher, "CLI_PATH", copies / "0.9.9/scripts/zagrosi_skills.py")
    assert KEPT_ARGUMENTS.keys() == forge.hook_table.HOOKS.keys()
    for hook, arguments in KEPT_ARGUMENTS.items():
        kept = ["hooks", "run", hook, *(word.format(plan=planning, host=host, root=root) for word in arguments)]
        argv = forge.hook_entries.hook_argv(hook, root if hook in forge.hook_table.PROJECT else planning, host)
        assert argv[1:] == ["-I", "-c", KEPT_LAUNCHER, str(copies / "*" / "scripts" / "zagrosi_skills.py"), *kept]
        code, out, err = cli(forge, capsys, *kept, stdin="{}", monkeypatch=monkeypatch)
        assert code == 0, (hook, out, err)  # Arguments it no longer takes would exit 2, a block.


def test_launcher_picks_the_newest_complete_copy(forge, tmp_path):
    """The newest `X.Y.Z` folder that holds the helper runs; one Claude Code marked as replaced only without another."""
    copies = tmp_path / "nicodeen"
    for name in ("0.9.9", "0.9.10", "0.9", "0.9.10.1", "0.10.0-rc.1", "v1.0.0", "local", ".0.9.11.previous", "2.0.0"):
        (copies / name / "scripts").mkdir(parents=True)
        if name != "2.0.0":  # A folder without the helper.
            (copies / name / "scripts/zagrosi_skills.py").write_text("import sys\nprint(__file__)\nsys.exit()\n",
                                                                     encoding="utf-8")
    entry = str(copies / "*" / "scripts" / "zagrosi_skills.py")
    for marked, version in ((None, "0.9.10"), ("0.9.10", "0.9.9"), ("0.9.9", "0.9.10")):
        if marked:
            (copies / marked / ".orphaned_at").write_text("1766100000000", encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", "-c", forge.hook_launcher.LAUNCHER, entry, "hooks", "run", "scope"],
                                capture_output=True, text=True, timeout=60)
        helper = entry.replace("*", version)
        assert (result.returncode, result.stdout) == (0, f"{helper}\n"), result.stderr
        assert forge.hook_launcher.running_helper(entry) == helper


def test_launcher_runs_a_fixed_path_as_it_is(forge, tmp_path):
    """Outside a plugin cache the entry names one copy, whatever characters its folders hold."""
    helper = tmp_path / ("a[b] c" if os.name == "nt" else "a[b]* c") / "zagrosi_skills.py"
    helper.parent.mkdir()
    helper.write_text("import sys\nprint(sys.argv)\nsys.exit()\n", encoding="utf-8")
    result = subprocess.run([sys.executable, "-I", "-c", forge.hook_launcher.LAUNCHER, str(helper), "hooks", "run", "scope"],
                            capture_output=True, text=True, timeout=60)
    assert result.stdout == f"{[str(helper), 'hooks', 'run', 'scope']}\n", result.stderr


def test_launcher_passes_every_host_shell(forge, tmp_path, monkeypatch):
    """Codex runs the command in the user's shell, or in cmd on Windows. None of them changes the launcher, and
    without a copy a context hook exits 1 with one line, since exit 2 would block a prompt or a stop."""
    assert not set(forge.hook_launcher.LAUNCHER) & set('"%!$`\\\n')
    copies = tmp_path / "it's here/plugins/cache/zagrosi/nicodeen"
    monkeypatch.setattr(forge.hook_launcher, "CLI_PATH", copies / "0.9.9/scripts/zagrosi_skills.py")
    command = forge.hook_entries.render_handler("codex", "scope", tmp_path / "a plan")["command"]
    shells = ([f'cmd.exe /C "{command}"'] if os.name == "nt" else
              [[path, "-c", command] for name in ("sh", "bash", "dash", "zsh", "fish") if (path := shutil.which(name))])
    for shell in shells:
        result = subprocess.run(shell, input="{}", capture_output=True, text=True, timeout=60)
        line, = result.stderr.splitlines()
        assert (result.returncode, result.stdout) == (1, "") and str(copies) in line.replace("\\\\", "\\"), result
        assert line.startswith("nicodeen scope hook failed: ") and "reinstalls nicodeen" in line


def test_self_test_names_the_copy_the_hooks_run(project, capsys, tmp_path):
    """A session started before an update still calls the old copy, whose answers may differ from the one the entries
    run, so install and self-test name that one."""
    root, planning = project
    old, new = (cache_copy(tmp_path / "plugins", version) for version in ("0.9.9", "0.9.10"))
    forge = load_runtime(old)
    code, payload = install(forge, capsys, root, planning, "claude")
    command = forge.wording.shell_command([forge.command_args.INTERPRETER, str(new), "hooks", "self-test", "--host",
                                          "claude", "--target-dir", str(root)])
    assert code == 0 and payload["next_steps"][-1].endswith(command), payload
    code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", "claude", "--target-dir", str(root))
    payload = json.loads(out)
    assert (code, payload["error_code"], payload["next_command"]) == (1, "other-copy-runs", command), payload
    code, out, _ = cli(load_runtime(new), capsys, "hooks", "self-test", "--host", "claude", "--target-dir", str(root))
    assert code == 0, out


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_team_status_names_hooks_pinned_to_one_version(project, capsys, tmp_path, monkeypatch, host):
    """Older releases wrote their own version's folder into the entries, which stop once an update removes it. Every
    run's first command gives the one that reinstalls them, and self-test asks for it too."""
    root, planning = project
    helper = cache_copy(tmp_path / "plugins", "0.9.10")
    forge = load_runtime(helper)
    status = ("team", "status", "--target-dir", str(root))
    code, installed = install(forge, capsys, root, planning, host, "--stop-gate", "--guardrails", "--rule-briefs")
    assert code == 0 and "hooks_notice" not in json.loads(cli(forge, capsys, *status)[1])
    path = Path(installed["path"])
    every, one = (json.dumps(str(helper.parents[2] / version / "scripts/zagrosi_skills.py"))[1:-1]
                  for version in ("*", "0.9.9"))
    path.write_text(installed["content"].replace(every, one), encoding="utf-8")
    notice = json.loads(cli(forge, capsys, *status)[1])["hooks_notice"]
    assert str(path) in notice and notice in cli(forge, capsys, "--pretty", *status)[1]
    code, out, _ = cli(forge, capsys, "hooks", "self-test", "--host", host, "--target-dir", str(root))
    report = json.loads(out)
    assert code == 1 and all("run hooks install again" in item["problems"][0] for item in report["hooks"]), report
    _, named, *command = shlex.split(notice.rpartition("need nothing: ")[2])
    code, out, _ = cli(forge, capsys, *command)
    assert (named, code, path.read_text(encoding="utf-8")) == (str(helper), 0, installed["content"]), out
    assert "hooks_notice" not in json.loads(cli(forge, capsys, *status)[1])
    path.write_text("{", encoding="utf-8")  # Neither settings it cannot read nor a user without a home folder
    assert cli(forge, capsys, *status)[0] == 0  # fails a run's first command.
    monkeypatch.setattr(forge.hook_settings, "_user_config_dirs", lambda host: Path("~nobody-here").expanduser())
    assert cli(forge, capsys, *status)[0] == 0


@pytest.mark.parametrize("left", ["nothing", "ignored files"])
def test_team_status_leaves_a_missing_run_out_of_the_reinstall(project, capsys, tmp_path, left):
    """Install refuses a run that is gone, as after a switch to a branch without it, which leaves the files Git
    ignores. The guard installed beside its hooks still gets a command that works, after which what is left, hooks that
    would answer nothing, asks for none."""
    root, planning = project
    helper = cache_copy(tmp_path / "plugins", "0.9.10")
    forge = load_runtime(helper)
    path = Path(install(forge, capsys, root, planning, "claude", "--stop-gate", "--guardrails")[1]["path"])
    path.write_text(path.read_text(encoding="utf-8").replace("nicodeen/*/", "nicodeen/0.9.9/").replace(
        r"nicodeen\\*\\", r"nicodeen\\0.9.9\\"), encoding="utf-8")
    shutil.rmtree(planning)
    if left == "ignored files":
        (planning / "implementation").mkdir(parents=True)
        (planning / "implementation/.gitignore").write_text("*\n", encoding="utf-8")
    status = ("team", "status", "--target-dir", str(root))
    notice = json.loads(cli(forge, capsys, *status)[1])["hooks_notice"]
    _, _, *command = shlex.split(notice.rpartition("need nothing: ")[2])
    code, out, _ = cli(forge, capsys, *command)
    assert code == 0 and command[-1] == "--guardrails", (command, out)
    assert "hooks_notice" not in json.loads(cli(forge, capsys, *status)[1])


@pytest.mark.parametrize("named, told", [("claude/plugins/cache/zagrosi/an-older-name/0.7.34", True),
                                         ("codex/plugins/cache/zagrosi/nicodeen/0.9.9", False)])
def test_team_status_names_hooks_of_its_own_plugin_cache(project, capsys, tmp_path, monkeypatch, named, told):
    """Each host keeps its own copies, perhaps older ones, so each host's copy names only the entries it can mend:
    those of any plugin name or marketplace in its own cache. It finds them without reading the run, which can hash
    the whole source tree, as this is a run's first command."""
    root, planning = project
    this = cache_copy(tmp_path / "claude/plugins", "0.9.10")
    forge = load_runtime(this)
    code, installed = install(forge, capsys, root, planning, "codex", "--guardrails")
    old, new = (json.dumps(str(path))[1:-1] for path in (this.parents[2] / "*", tmp_path / named))
    Path(installed["path"]).write_text(installed["content"].replace(old, new), encoding="utf-8")
    forge.patch(monkeypatch, "hooks", "run_view", None)
    notice = json.loads(cli(forge, capsys, "team", "status", "--target-dir", str(root))[1]).get("hooks_notice")
    assert (code, bool(notice)) == (0, told), notice
    if told:
        assert shlex.split(notice.rpartition("need nothing: ")[2])[1] == str(this), notice


def test_plugins_ship_no_hooks():
    for manifest in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
        assert "hooks" not in json.loads((ROOT / manifest).read_text(encoding="utf-8"))
    assert not (ROOT / "hooks").exists()
    assert not any(name in os.listdir(ROOT / ".claude-plugin") for name in ("hooks.json", "hooks"))
