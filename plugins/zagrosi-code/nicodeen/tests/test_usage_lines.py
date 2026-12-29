"""Usage lines read each request once from the host's own transcripts."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
import errno
import itertools
import json
import shutil
import subprocess
import sys
import tempfile

import pytest

from detached_test_support import make_detached_record_fixture
from forge_test_helpers import DETACHED_POSIX_ONLY, load_zagrosi_module, seed_red
from test_compact_plan import SECTION
from test_direct import CHECK, FIX, REQUEST, RULINGS, SUITE, git as direct_git, step
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable
from test_state_first import ready, write_workspace
from test_verification_receipts import invoke, workspace

CLAUDE = "8f0c6a52-6a43-4d5e-9d0a-0f5f6f1c2b3a"
# Invented IDs: none names a real session.
THREAD = "0a0b0c0d-1e2f-7a3b-8c4d-5e6f7a8b9c0d"
CHILD = "0a0b0c0d-1e2f-7a3b-8c4d-5e6f7a8b9c0e"
OTHER = "5d1c0e3f-2b7a-4c8e-9f60-7a1b2c3d4e5f"


def forge():
    return load_zagrosi_module()


def lines(path, *rows, end="\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows[:-1]) + json.dumps(rows[-1]) + end)
    return path


def assistant(message, at, output, *, model="claude-opus-5-5", agent=None, **usage):
    row = {"type": "assistant", "sessionId": CLAUDE, "timestamp": at,
           "message": {"id": message, "model": model,
                       "usage": {"input_tokens": usage.get("fresh", 10), "cache_creation_input_tokens": usage.get("write", 5),
                                 "cache_read_input_tokens": usage.get("read", 100), "output_tokens": output}}}
    if agent:
        row.update(agentId=agent, isSidechain=True)
    return row


def rollout(thread, *events, parent=None):
    meta = {"timestamp": "2026-12-03T10:00:00.000Z", "type": "session_meta", "payload": {"id": thread}}
    rows = [meta]
    if parent:
        meta["payload"].update(forked_from_id=parent, source={"subagent": {"thread_spawn": {"parent_thread_id": parent}}})
        rows.append({"timestamp": "2026-12-03T10:00:00.000Z", "type": "session_meta", "payload": {"id": parent}})
    rows.append({"timestamp": "2026-12-03T10:00:00.000Z", "type": "turn_context", "payload": {"model": "gpt-6.2-astra"}})
    rows += [{"timestamp": at, "type": "event_msg",
              "payload": {"type": "token_count", "info": None if total is None else
                          {"total_token_usage": {"input_tokens": total, "cached_input_tokens": total // 2,
                                                 "output_tokens": total // 10}}}}
             for at, total in events]
    return rows


def forked(*own):
    """A spawned rollout as Codex writes it: its header, its parent's copied history, a line naming it, its own work."""
    rows = rollout(CHILD, *own, parent=THREAD)
    copied = rollout(THREAD, ("2026-12-03T10:05:00Z", 100))[1:]  # Copied lines carry the time of the copy.
    named = {"timestamp": "2026-12-03T10:05:00Z", "type": "event_msg",
             "payload": {"type": "thread_settings_applied", "thread_id": CHILD}}
    return [*rows[:2], *copied, named, *rows[2:]]


def test_claude_requests_count_each_message_once(tmp_path):
    measurements = forge().build_measurements
    path = lines(tmp_path / "s.jsonl",
                 {"type": "user", "sessionId": CLAUDE, "message": {"content": "usage"}},
                 assistant("m1", "2026-12-03T10:00:01.000Z", 3),
                 assistant("m1", "2026-12-03T10:00:02.000Z", 7),
                 assistant("m2", "2026-12-03T10:01:00.000Z", 4, fresh=1, write=0, read=0),
                 assistant("m3", "2026-12-03T10:02:00.000Z", 0, model="<synthetic>"),
                 assistant("m4", "2026-12-03T10:03:00.000Z", 2, fresh=6, write=None, read=None))
    rows, skipped = measurements.transcript_requests(path, "claude")
    copy, _ = measurements.transcript_requests(lines(tmp_path / "copy.jsonl", assistant("m1", "2026-12-03T10:05:00.000Z", 5)),
                                               "claude")
    merged = measurements.merge_requests(dict(rows), copy)
    assert skipped == 0 and sorted(merged) == ["m1", "m2", "m4"]
    first = merged["m1"]
    assert first.counts == {"input_tokens": 115, "cached_input_tokens": 100, "output_tokens": 7}
    assert first.at == datetime.fromisoformat("2026-12-03T10:00:01+00:00") and first.model == "claude-opus-5-5"
    assert merged["m2"].counts == {"input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 4}
    # A request that used no cache may leave its cache counts null, or out.
    assert merged["m4"].counts == {"input_tokens": 6, "cached_input_tokens": 0, "output_tokens": 2}
    bare = assistant("m5", "2026-12-03T10:04:00.000Z", 2, fresh=6)
    del bare["message"]["usage"]["cache_read_input_tokens"], bare["message"]["usage"]["cache_creation_input_tokens"]
    rows, skipped = measurements.transcript_requests(lines(tmp_path / "bare.jsonl", bare), "claude")
    assert skipped == 0 and rows["m5"].counts == merged["m4"].counts


def test_codex_requests_use_cumulative_differences(tmp_path):
    measurements = forge().build_measurements
    events = [("2026-12-03T10:01:00.000Z", 100), ("2026-12-03T10:02:00.000Z", None), ("2026-12-03T10:03:00.000Z", 250),
              ("2026-12-03T10:04:00.000Z", 250), ("2026-12-03T10:05:00.000Z", 40)]
    path = lines(tmp_path / "sessions/2026/12/03" / f"rollout-2026-12-03T10-00-00-{THREAD}.jsonl", *rollout(THREAD, *events))
    rows, skipped = measurements.transcript_requests(path, "codex")
    assert skipped == 0
    assert [row.counts["input_tokens"] for row in sorted(rows.values(), key=lambda row: row.at)] == [100, 150, 40]
    assert {row.model for row in rows.values()} == {"gpt-6.2-astra"}
    copy = lines(tmp_path / "archived_sessions" / path.name, *rollout(THREAD, *events))
    assert measurements.merge_requests(dict(rows), measurements.transcript_requests(copy, "codex")[0]) == rows
    child = lines(tmp_path / "child.jsonl", *rollout(CHILD, ("2026-12-03T10:06:00.000Z", 30), parent=THREAD))
    child_rows, _ = measurements.transcript_requests(child, "codex")
    assert [key[0] for key in child_rows] == [CHILD]
    assert [row.counts["output_tokens"] for row in child_rows.values()] == [3]


def test_unreadable_candidate_lines_are_counted(tmp_path):
    measurements = forge().build_measurements
    path = tmp_path / "s.jsonl"
    # The deep line is too deep for Python 3.11 to 3.13 to parse.
    path.write_text("\n".join([json.dumps(assistant("m1", "2026-12-03T10:00:01.000Z", 3)), '{"usage": ', "not json",
                               '["usage"]', '"usage"', json.dumps({"type": "user", "toolUseResult": {"usage": 1}}),
                               json.dumps(assistant("m2", "not a time", 3)), '{"usage": ' + "[" * 100000, '{"usage": ']))
    rows, skipped = measurements.transcript_requests(path, "claude")
    assert list(rows) == ["m1"] and skipped == 5
    events = rollout(THREAD, ("2026-12-03T10:01:00.000Z", 100), ("2026-12-03T10:03:00.000Z", 250))
    broken = {"timestamp": "2026-12-03T10:02:00.000Z", "type": "event_msg",
              "payload": {"type": "token_count", "info": {"total_usage": {"input_tokens": 9}}}}
    rows, skipped = measurements.transcript_requests(lines(tmp_path / "r.jsonl", *events[:-1], broken, events[-1]), "codex")
    assert [row.counts["input_tokens"] for row in rows.values()] == [100, 150] and skipped == 1
    odd = {"timestamp": "2026-12-03T10:00:00.000Z", "type": "session_meta", "payload": {"id": ["not", "an", "id"]}}
    rows, skipped = measurements.transcript_requests(lines(tmp_path / "odd.jsonl", odd, *events[1:]), "codex")
    assert len(rows) == 2 and skipped == 1


@pytest.mark.parametrize("rows", [
    [{"type": "session_meta", "payload": {"id": THREAD}}, {"type": "session_meta", "payload": {"id": CHILD}}],
    [{"type": "session_meta", "payload": {"id": CHILD, "forked_from_id": "elsewhere"}},
     {"type": "session_meta", "payload": {"id": THREAD}}],
    [assistant("m1", "2026-12-03T10:00:01.000Z", 3), assistant("m2", "2026-12-03T10:00:02.000Z", 3, agent="a1")],
])
def test_build_report_still_refuses_two_sessions_in_one_file(workspace, capsys, tmp_path, rows):
    path = lines(tmp_path / "mixed.jsonl", *rows)
    code, result = invoke(workspace, capsys, "build-report", "--planning-dir", str(workspace[1]), "--usage", SECTION, str(path))
    assert code == 1 and result["error"] == "Supply one native session per telemetry file."


def test_build_report_refuses_json_nested_too_deep(workspace, capsys, tmp_path):
    deep = tmp_path / "deep.jsonl"
    deep.write_text("[" * 100000 + "\n")  # Too deep for Python 3.11 to 3.13 to parse.
    code, result = invoke(workspace, capsys, "build-report", "--planning-dir", str(workspace[1]), "--usage", SECTION, str(deep))
    assert code == 1 and result["success"] is False


def test_build_report_counts_a_receipt_nested_too_deep_as_incomplete(workspace, capsys):
    verification = workspace[1] / "implementation/verification"
    (verification / "history" / SECTION).mkdir(parents=True)
    (verification / "history" / SECTION / "a.json").write_text(json.dumps(
        {"run_id": "a" * 32, "command": ["pytest"], "exit_code": 0, "outcome": "passed"}))
    (verification / f"{SECTION}.json").write_text("[" * 100000)  # Too deep for Python 3.11 to 3.13 to parse.
    code, result = invoke(workspace, capsys, "build-report", "--planning-dir", str(workspace[1]))
    # The readable run still counts; the unreadable receipt leaves the section's total unknown, not skipped.
    assert code == 0 and result["sections"][SECTION]["observed_checks"] == 1
    assert result["sections"][SECTION]["checks"] is None


def test_build_report_reads_host_transcripts(workspace, capsys, tmp_path):
    session = lines(tmp_path / "claude" / f"{CLAUDE}.jsonl", assistant("m1", "2026-12-03T10:00:01.000Z", 3))
    agent = lines(tmp_path / "claude" / CLAUDE / "subagents/agent-a1.jsonl",
                  assistant("m9", "2026-12-03T10:00:05.000Z", 9, agent="a1"))
    child = lines(tmp_path / "child.jsonl", *rollout(CHILD, ("2026-12-03T10:06:00.000Z", 30), parent=THREAD))
    code, result = invoke(workspace, capsys, "build-report", "--planning-dir", str(workspace[1]), "--usage", SECTION,
                          str(session), "--usage", SECTION, str(agent), "--usage", SECTION, str(child))
    assert code == 0, result
    row = result["sections"][SECTION]
    assert (row["observed_input_tokens"], row["observed_cached_input_tokens"], row["observed_output_tokens"]) == \
        (115 + 115 + 30, 100 + 100 + 15, 3 + 9 + 3)


# A fork's own totals go on from the counts it copied, or start over as Codex's spawned threads do today.
@pytest.mark.parametrize(("total", "observed"), [(150, (150, 75, 15)), (30, (130, 65, 13))])
def test_build_report_leaves_copied_counts_to_the_parent(workspace, capsys, tmp_path, total, observed):
    parent = lines(tmp_path / "parent.jsonl", *rollout(THREAD, ("2026-12-03T10:01:00.000Z", 100)))
    child = lines(tmp_path / "child.jsonl", *forked(("2026-12-03T10:06:00.000Z", total)))
    code, result = invoke(workspace, capsys, "build-report", "--planning-dir", str(workspace[1]),
                          "--usage", SECTION, str(parent), "--usage", SECTION, str(child))
    row = result["sections"][SECTION]
    assert code == 0, result
    assert (row["observed_input_tokens"], row["observed_cached_input_tokens"], row["observed_output_tokens"]) == observed


# --- section-02: links, stages, lines, notes and budgets ---------------------------------------------

PLAN_START = "2026-12-03T09:00:00+00:00"
IMPLEMENT_START = "2026-12-03T10:00:00+00:00"
FIRST_DONE = "2026-12-03T10:10:00+00:00"
SECOND_DONE = "2026-12-03T10:20:00+00:00"
FINISHED = "2026-12-03T10:30:00+00:00"
SECTIONS = ("section-01-normalize", "section-02-consumer")


def git_init(folder):
    subprocess.run(["git", "init", "-q", str(folder)], check=True)


def store(folder):
    """The link store in the Git common dir of the repository a folder is in; None outside Git."""
    found = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=folder,
                           capture_output=True, text=True)
    return Path(found.stdout.strip()) / "nicodeen-usage.json" if found.returncode == 0 else None


def write_progress(planning, events):
    """Progress events as (section, timestamp) for a start, or (section, timestamp, stage)."""
    (planning / "implementation/nicodeen-progress.json").write_text(json.dumps({"events": [
        {"section": name, "stage": stage[0] if stage else "started", "timestamp": at} for name, at, *stage in events]}))


def plan(repo, *, recorded=SECTIONS, provenance=True, progress=()):
    planning = repo / "plan"
    (planning / "sections").mkdir(parents=True, exist_ok=True)
    (planning / "sections/index.md").write_text("<!-- SECTION_MANIFEST\n" + "\n".join(SECTIONS) + "\nEND_MANIFEST -->\n")
    (planning / "zagrosi_plan_config.json").write_text(json.dumps({"created_at": PLAN_START, "depth_mode": "lean"}))
    implementation = planning / "implementation"
    implementation.mkdir()
    done = dict(zip(SECTIONS, (FIRST_DONE, SECOND_DONE)))
    (implementation / "zagrosi_implement_state.json").write_text(json.dumps(
        {"created_at": IMPLEMENT_START, "completed_sections": {name: {"completed_at": done[name]} for name in recorded}}))
    if progress:
        write_progress(planning, progress)
    if provenance:
        (implementation / "provenance.json").write_text(json.dumps({"recorded_at": FINISHED}))
    git_init(repo)
    return planning


def host(monkeypatch, tmp_path, *, claude=None, codex=None):
    for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude-home"))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    if claude:
        monkeypatch.setenv("CLAUDECODE", "1")
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", claude)
    if codex:
        monkeypatch.setenv("CODEX_THREAD_ID", codex)


def link(planning, monkeypatch, tmp_path, **sessions):
    session_links = forge().session_links
    host(monkeypatch, tmp_path, **sessions)
    session_links.link(SimpleNamespace(handler=("implement.progress", "implement_progress"), planning_dir=str(planning)))


def claude_transcript(tmp_path, *rows, session=CLAUDE, name=None):
    folder = tmp_path / "claude-home/projects/-repo"
    return lines(folder / (name or f"{session}.jsonl"), *rows)


def report(planning, depth="lean"):
    return forge().usage.report(planning, planning.parent, depth)


def test_links_stay_local(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    planning = plan(repo)
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    saved = store(planning)
    written = (saved.stat().st_ino, saved.stat().st_mtime_ns)
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)  # Already linked: nothing is written.
    assert (saved.stat().st_ino, saved.stat().st_mtime_ns) == written
    rows = json.loads(saved.read_text())["plans"][str(planning.resolve())]
    assert [(row["host"], row["session"]) for row in rows] == [("claude", CLAUDE)]
    # Links live in `.git`, so no commit carries a session ID, and no other file holds one.
    assert not any(CLAUDE in path.read_text(errors="ignore") for path in repo.rglob("*")
                   if path.is_file() and ".git" not in path.parts)
    saved.unlink()
    for sessions in ({}, {"claude": CLAUDE, "codex": THREAD}, {"claude": "not-a-session"}):
        link(planning, monkeypatch, tmp_path, **sessions)
        assert not saved.exists()
    elsewhere = repo / "not-a-plan"
    elsewhere.mkdir()
    link(elsewhere, monkeypatch, tmp_path, claude=CLAUDE)
    assert not saved.exists() and list(elsewhere.iterdir()) == []
    # A `.git` that refuses writes, as Codex's sandbox does, moves links into a plan folder Git ignores.
    runtime = forge()
    write = runtime.storage.update_json_locked

    def refuse(path, *args, **kwargs):
        if path == saved:
            raise refused
        return write(path, *args, **kwargs)

    monkeypatch.setattr(runtime.storage, "update_json_locked", refuse)
    for refused, session in ((PermissionError(errno.EPERM, "Operation not permitted"), CLAUDE),
                             (OSError(errno.EROFS, "Read-only file system"), OTHER)):
        host(monkeypatch, tmp_path, claude=session)
        runtime.session_links.link(SimpleNamespace(handler=("implement.progress", "implement_progress"), planning_dir=str(planning)))
    local = planning / "implementation/verification/usage"
    rows = json.loads((local / "nicodeen-usage.json").read_text())["plans"][str(planning.resolve())]
    assert not saved.exists() and [row["session"] for row in rows] == [CLAUDE, OTHER]
    untracked = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=repo,
                               capture_output=True, text=True, check=True).stdout
    assert "plan/sections/index.md" in untracked and "usage/" not in untracked
    assert runtime.usage.report(planning, repo, "lean")["notes"] == [
        "partial: 2 linked session(s) have no transcript here; totals may be low"]
    # Any other failure keeps the command's result and says why on stderr.
    monkeypatch.setattr(runtime.storage, "update_json_locked", write)
    saved.mkdir()
    link(planning, monkeypatch, tmp_path, codex=THREAD)
    assert capsys.readouterr().err.startswith("nicodeen: usage link skipped: ")
    # Outside Git there is nowhere private to keep a link.
    outside = tmp_path / "outside"
    shutil.copytree(planning, outside / "plan", ignore=shutil.ignore_patterns("usage"))
    suite = store(Path(__file__).parent)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    monkeypatch.chdir(outside)  # A plan without a target falls back to the current directory.
    runtime.session_links.link(SimpleNamespace(handler=("implement.progress", "implement_progress"), planning_dir=str(outside / "plan")))
    assert not list(outside.rglob("nicodeen-usage.json"))
    # Nor does a test link its plans in the repository the suite runs from; keys are read parsed, since JSON
    # escapes Windows path separators.
    keys = json.loads(suite.read_text())["plans"] if suite is not None and suite.is_file() else {}
    assert str((outside / "plan").resolve()) not in keys


def test_git_variables_never_move_a_link(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    git_init(tmp_path / "other")
    own, other = store(planning), store(tmp_path / "other")
    # Git exports GIT_DIR and the like to its hooks; there they name a repository other than the plan's.
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "other/.git"))
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:05:00Z", 20))
    assert report(planning)["lines"][1].startswith("section-01-normalize: 115 in (86% cached), 20 out, ")
    assert own.is_file() and not other.exists()


def test_usage_needs_no_temporary_file(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:05:00Z", 20))

    def refuse(*_, **__):
        raise FileNotFoundError(errno.ENOENT, "No usable temporary directory found")

    # A read-only sandbox, such as Codex's, can leave no folder to write one in.
    for name in ("TemporaryFile", "NamedTemporaryFile", "mkstemp", "mkdtemp"):
        monkeypatch.setattr(tempfile, name, refuse)
    assert report(planning)["lines"][1].startswith("section-01-normalize: 115 in (86% cached), 20 out, ")


def test_a_common_dir_naming_no_folder_is_reported(tmp_path, monkeypatch, capsys):
    planning = plan(tmp_path / "repo")
    runtime = forge()
    host(monkeypatch, tmp_path, claude=CLAUDE)
    gone = tmp_path / "gone/.git"  # Git named it, yet it opens no folder: never create one, and say so.
    monkeypatch.setattr(runtime.provenance, "git_bytes", lambda *_, **__: f"{gone}\n".encode())
    runtime.session_links.link(SimpleNamespace(handler=("implement.progress", "implement_progress"), planning_dir=str(planning)))
    assert not gone.parent.exists() and not store(planning).exists()
    assert capsys.readouterr().err.startswith("nicodeen: usage link skipped: ")


def test_git_before_2_31_still_links(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    runtime = forge()
    run = runtime.provenance.git_bytes

    def old_git(folder, *args, **kwargs):
        # Git before 2.31 echoes options it does not know, such as --path-format, ahead of its answer.
        unknown = [arg for arg in args if arg.startswith("--path-format")]
        answer = run(folder, *(arg for arg in args if arg not in unknown), **kwargs)
        return answer if answer is None else "".join(f"{arg}\n" for arg in unknown).encode() + answer

    monkeypatch.setattr(runtime.provenance, "git_bytes", old_git)
    host(monkeypatch, tmp_path, claude=CLAUDE)
    runtime.session_links.link(SimpleNamespace(handler=("implement.progress", "implement_progress"), planning_dir=str(planning)))
    assert store(planning).is_file()

@pytest.mark.parametrize("name", ["café µ", pytest.param("caf\udce9", marks=pytest.mark.skipif(
    sys.platform != "linux", reason="Only Linux file systems take a name that is not UTF-8"))])
def test_checkouts_named_beyond_ascii_link_into_their_own_git(tmp_path, monkeypatch, name):
    planning = plan(tmp_path / name)
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    assert (tmp_path / name / ".git/nicodeen-usage.json").is_file()
    # Git names a Git directory kept apart, as for linked worktrees and submodules, by its absolute path.
    apart = tmp_path / f"{name}.git"
    subprocess.run(["git", "init", "-q", "--separate-git-dir", str(apart), str(tmp_path / "work")], check=True)
    link(plan(tmp_path / "work"), monkeypatch, tmp_path, claude=CLAUDE)
    assert (apart / "nicodeen-usage.json").is_file()


def test_the_suite_never_links_its_own_session(monkeypatch):
    # Tests that pose as Claude Code find no session, so none links the session running the suite.
    monkeypatch.setenv("CLAUDECODE", "1")
    assert forge().session_links.host_session() is None


def test_deep_json_never_fails_a_command(tmp_path, monkeypatch, capsys):
    planning = plan(tmp_path / "repo")
    monkeypatch.chdir(tmp_path)  # A plan without a target falls back to the current directory.
    store(planning).write_text("[" * 100000)  # Too deep for Python 3.11 to 3.13 to parse.
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    assert capsys.readouterr().err.startswith("nicodeen: usage link skipped: ")
    shown = forge().usage.plan_report(planning, link=True)
    assert shown["notes"][0].startswith("partial: this session could not be linked (")
    assert shown["notes"][1].startswith("unavailable: ") and len(shown["notes"]) == 2


@pytest.mark.parametrize(("handler", "extra"), [
    (("implement.status", "status"), {}),
    (("plan.flights", "postflight"), {"phase": "plan"}),
    (("implement.progress", "implement_progress"), {"implementation_root": "detached-root"}),
])
def test_only_plan_commands_link(tmp_path, monkeypatch, handler, extra):
    planning = plan(tmp_path / "repo")
    host(monkeypatch, tmp_path, claude=CLAUDE)
    forge().session_links.link(SimpleNamespace(handler=handler, planning_dir=str(planning), **extra))
    assert not store(planning).exists()


def test_report_lines_per_stage_and_role(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path,
                      assistant("p1", "2026-12-03T09:30:00Z", 10),
                      assistant("a1", "2026-12-03T10:05:00Z", 20, fresh=500, write=0, read=1000),
                      assistant("b1", "2026-12-03T10:15:00Z", 30),
                      assistant("f1", "2026-12-03T10:25:00Z", 40, model="claude-sonnet-5-5"))
    agent = claude_transcript(tmp_path, assistant("r1", "2026-12-03T10:06:00Z", 5, agent="x"),
                              assistant("r2", "2026-12-03T10:08:00Z", 5, agent="x"),
                              name=f"{CLAUDE}/subagents/agent-x.jsonl")
    agent.with_suffix(".meta.json").write_text(json.dumps({"agentType": "nicodeen:reviewer"}))
    assert report(planning) == {"lines": [
        "plan: 115 in (86% cached), 10 out, 1h 00m, claude-opus-5-5",
        "section-01-normalize: 1,500 in (66% cached), 20 out, 10m 00s, claude-opus-5-5",
        "section-01-normalize reviewer: 230 in (86% cached), 10 out, 2m 00s, claude-opus-5-5",
        "section-02-consumer: 115 in (86% cached), 30 out, 10m 00s, claude-opus-5-5",
        "finish: 115 in (86% cached), 40 out, 10m 00s, claude-sonnet-5-5"]}


@pytest.mark.parametrize(("meta", "role"), [
    ({"agentType": "nicodeen:user-tester"}, "user-tester"),
    ({"agentType": "zagrosi-forge:forge-reviewer"}, "reviewer"),
    ({"agentType": "pr-review-toolkit:code-reviewer"}, "pr-review-toolkit:code-reviewer"),
    ({"agentType": ["not", "a", "name"]}, "subagent"),
    (None, "subagent"),
])
def test_roles_name_delegated_agents(tmp_path, meta, role):
    path = tmp_path / "agent-x.jsonl"
    if meta is not None:
        path.with_suffix(".meta.json").write_text(json.dumps(meta))
    assert forge().usage._role(path) == role


def test_codex_thread_and_child_lines(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo", recorded=(), provenance=False)
    link(planning, monkeypatch, tmp_path, codex=THREAD)
    link(planning, monkeypatch, tmp_path, codex=CHILD)  # A spawned thread that ran a plan command still reads as one.
    sessions = tmp_path / "codex-home/sessions/2026/12/03"
    main = lines(sessions / f"rollout-2026-12-03T10-00-00-{THREAD}.jsonl",
                 *rollout(THREAD, ("2026-12-03T10:01:00Z", 100), ("2026-12-03T10:02:00Z", 300)))
    archived = tmp_path / "codex-home/archived_sessions" / main.name
    archived.parent.mkdir(parents=True)
    shutil.copyfile(main, archived)
    lines(sessions / f"rollout-2026-12-03T10-03-00-{CHILD}.jsonl", *rollout(CHILD, ("2026-12-03T10:04:00Z", 60), parent=THREAD))
    result = report(planning)
    assert result["lines"][0] == "plan: unavailable (no linked transcript covers it)"
    assert result["lines"][1].startswith("section-01-normalize (open): 300 in (50% cached), 30 out, ")
    assert result["lines"][1].endswith(", gpt-6.2-astra")
    assert result["lines"][2] == "section-01-normalize (open) subagent: 60 in (50% cached), 6 out, 0s, gpt-6.2-astra"
    assert "notes" not in result


def test_codex_spawned_threads_need_no_link(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo", recorded=(), provenance=False)
    link(planning, monkeypatch, tmp_path, codex=THREAD)
    grandchild, stranger = THREAD[:-1] + "f", OTHER[:-1] + "0"
    sessions = tmp_path / "codex-home/sessions/2026/12/03"
    for thread, parent, at, total in ((THREAD, None, "10:01", 100), (CHILD, THREAD, "10:04", 60),
                                      (grandchild, CHILD, "10:06", 40), (stranger, OTHER, "10:05", 500)):
        lines(sessions / f"rollout-2026-12-03T{at.replace(':', '-')}-00-{thread}.jsonl",
              *rollout(thread, (f"2026-12-03T{at}:00Z", total), parent=parent))
    result = report(planning)
    assert result["lines"][1].startswith("section-01-normalize (open): 100 in (50% cached), 10 out, ")
    # The thread it spawned and that thread's own child read as subagents; another thread's child is not counted.
    assert result["lines"][2:] == ["section-01-normalize (open) subagent: 100 in (50% cached), 10 out, 2m 00s, gpt-6.2-astra"]


@pytest.mark.parametrize(("total", "own"), [(150, 50), (30, 30)])
def test_forked_threads_count_only_their_own_requests(tmp_path, monkeypatch, total, own):
    planning = plan(tmp_path / "repo", recorded=(), provenance=False)
    link(planning, monkeypatch, tmp_path, codex=THREAD)
    sessions = tmp_path / "codex-home/sessions/2026/12/03"
    lines(sessions / f"rollout-2026-12-03T10-00-00-{THREAD}.jsonl", *rollout(THREAD, ("2026-12-03T10:01:00Z", 100)))
    lines(sessions / f"rollout-2026-12-03T10-05-00-{CHILD}.jsonl", *forked(("2026-12-03T10:06:00Z", total)))
    result = report(planning)
    assert result["lines"][1].startswith("section-01-normalize (open): 100 in (50% cached), 10 out, ")
    # The parent's copied request is the parent's alone; the child adds only what it asked for itself.
    assert result["lines"][2:] == [f"section-01-normalize (open) subagent: {own} in (50% cached), {own // 10} out, 0s, gpt-6.2-astra"]


def test_missing_partial_and_duplicated_transcripts(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    host(monkeypatch, tmp_path)
    assert report(planning) == {"notes": ["unavailable: no host session is linked to this plan"]}
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    assert report(planning)["notes"] == ["partial: 1 linked session(s) have no transcript here; totals may be low"]
    link(planning, monkeypatch, tmp_path, claude=OTHER)  # A resumed session repeats the history it was resumed from.
    first = [assistant("a1", "2026-12-03T10:05:00Z", 20), assistant("b1", "2026-12-03T10:15:00Z", 30)]
    claude_transcript(tmp_path, *first)
    path = claude_transcript(tmp_path, *first, assistant("f1", "2026-12-03T10:25:00Z", 40), session=OTHER)
    path.write_text(path.read_text() + '{"usage": \n')
    # A transcript name that cannot be opened as a file, on every platform.
    (tmp_path / f"claude-home/projects/-repo/{CLAUDE}/subagents/agent-gone.jsonl").mkdir(parents=True)
    result = report(planning)
    assert result["lines"] == ["plan: unavailable (no linked transcript covers it)",
                               "section-01-normalize: 115 in (86% cached), 20 out, 10m 00s, claude-opus-5-5",
                               "section-02-consumer: 115 in (86% cached), 30 out, 10m 00s, claude-opus-5-5",
                               "finish: 115 in (86% cached), 40 out, 10m 00s, claude-opus-5-5"]
    assert result["notes"] == ["partial: 1 transcript file(s) could not be read; totals may be low",
                               "partial: 1 transcript line(s) could not be read; totals may be low"]
    assert CLAUDE not in json.dumps(result) and str(tmp_path) not in json.dumps(result)


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("closed, missing", [
    (f"claude-home/projects/-repo/{CLAUDE}", 0), (f"claude-home/projects/-repo/{CLAUDE}/subagents", 0),
    ("claude-home/projects/-other", 0), ("claude-home/projects", 1), ("codex-home/sessions/2026/12", 0)])
def test_a_transcript_folder_it_cannot_list_is_counted(tmp_path, monkeypatch, closed, missing):
    """Usage never fails the command that shows it, so its notes say that the totals may be low. A session resumed in
    another folder has a transcript under each project."""
    planning = plan(tmp_path / "repo")
    for sessions in ({"claude": CLAUDE}, {"codex": THREAD}):
        link(planning, monkeypatch, tmp_path, **sessions)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:05:00Z", 20))
    claude_transcript(tmp_path, assistant("r1", "2026-12-03T10:06:00Z", 5, agent="x"),
                      name=f"{CLAUDE}/subagents/agent-x.jsonl")
    claude_transcript(tmp_path, assistant("a2", "2026-12-03T10:08:00Z", 30), name=f"../-other/{CLAUDE}.jsonl")
    for day, thread, parent in (("03", THREAD, None), ("04", CHILD, THREAD)):
        lines(tmp_path / f"codex-home/sessions/2026/{'11' if parent is None else '12'}/{day}/rollout-{thread}.jsonl",
              *rollout(thread, ("2026-12-03T10:07:00Z", 100), parent=parent))
    assert "notes" not in report(planning)
    with unreadable(tmp_path / closed):
        result = report(planning)
    assert result.get("notes") == [
        *["partial: 1 linked session(s) have no transcript here; totals may be low"] * missing,
        "partial: 1 transcript folder(s) could not be read; totals may be low"], result
    assert str(tmp_path) not in json.dumps(result)


def test_delegated_transcripts_cover_their_stage(tmp_path, monkeypatch):
    # The linked session sat idle while its delegated agent did the section's work.
    planning = plan(tmp_path / "repo", recorded=SECTIONS[:1], provenance=False)
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("p1", "2026-12-03T09:30:00Z", 10))
    claude_transcript(tmp_path, assistant("r1", "2026-12-03T10:02:00Z", 5, agent="x"),
                      assistant("r2", "2026-12-03T10:04:00Z", 5, agent="x"), name=f"{CLAUDE}/subagents/agent-x.jsonl")
    assert report(planning)["lines"][1:] == [
        "section-01-normalize: 0 in (0% cached), 0 out, 10m 00s, unknown",
        "section-01-normalize subagent: 230 in (86% cached), 10 out, 2m 00s, claude-opus-5-5",
        "section-02-consumer (open): no usage recorded yet"]


def test_stages_closed_in_the_second_they_began_stay_closed(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    (planning / "implementation/provenance.json").write_text(json.dumps({"recorded_at": SECOND_DONE}))
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("b1", "2026-12-03T10:15:00Z", 30), assistant("x1", "2026-12-03T10:25:00Z", 40))
    assert report(planning)["lines"][-1] == "finish: 0 in (0% cached), 0 out, 0s, unknown"
    runtime, at = forge(), datetime.fromisoformat(FIRST_DONE)
    monkeypatch.setattr(runtime.direct, "load", lambda _: {"created_at": FIRST_DONE, "review": {"at": FIRST_DONE}})
    assert runtime.usage._direct_stages(planning, datetime.now(timezone.utc)) == [runtime.usage.Stage("direct", at, at)]


def test_damaged_records_become_notes(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo")
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:05:00Z", 20))
    state = planning / "implementation/zagrosi_implement_state.json"
    state.write_text("[]")
    assert report(planning) == {"notes": ["unavailable: zagrosi_implement_state.json must hold a JSON object"]}
    (planning / "zagrosi_plan_config.json").write_text(json.dumps({"depth_mode": "lean"}))
    assert report(planning) == {"notes": ["unavailable: the plan's records have no start time"]}
    store(planning).write_text(json.dumps({"plans": {str(planning.resolve()): {"claude": CLAUDE}}}))
    assert report(planning) == {"notes": ["unavailable: no host session is linked to this plan"]}


def test_unproven_sections_end_at_their_latest_outcome(tmp_path, monkeypatch):
    blocked = [(SECTIONS[0], "2026-12-03T10:05:00+00:00", "blocked")]
    reopened = [*blocked, (SECTIONS[0], "2026-12-03T10:10:00+00:00")]
    planning = plan(tmp_path / "repo", recorded=(), provenance=False, progress=reopened)
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:15:00Z", 20))
    assert report(planning)["lines"][1].startswith(f"{SECTIONS[0]} (open): 115 in (86% cached), 20 out, ")
    write_progress(planning, [*reopened, (SECTIONS[0], "2026-12-03T10:20:00+00:00", "disputed")])
    assert report(planning)["lines"][1:] == [f"{SECTIONS[0]}: 115 in (86% cached), 20 out, 20m 00s, claude-opus-5-5",
                                             f"{SECTIONS[1]} (open): no usage recorded yet"]


def test_parallel_sections_merge(tmp_path, monkeypatch):
    planning = plan(tmp_path / "repo",
                    progress=[(SECTIONS[0], "2026-12-03T10:01:00+00:00"), (SECTIONS[1], "2026-12-03T10:02:00+00:00")])
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:05:00Z", 20), assistant("b1", "2026-12-03T10:15:00Z", 30))
    assert report(planning)["lines"][1] == \
        "section-01-normalize + section-02-consumer: 230 in (86% cached), 50 out, 20m 00s, claude-opus-5-5"


def test_budget_warnings(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    planning = plan(repo, progress=[(SECTIONS[1], "2026-12-03T10:02:00+00:00")])
    usage = forge().usage
    assert usage.section_report(planning, repo, "lean", SECTIONS[0]) is None
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    claude_transcript(tmp_path, assistant("a1", "2026-12-03T10:05:00Z", 20), assistant("b1", "2026-12-03T10:15:00Z", 30))
    (repo / ".nicodeen").mkdir()
    config = repo / ".nicodeen/config.json"
    config.write_text(json.dumps({"budgets": {"lean": {"section_tokens": 200}, "deep": {"section_tokens": 10_000}}}))
    assert "warnings" not in report(planning) and "warnings" not in report(planning, "deep")
    assert usage.section_report(planning, repo, "lean", SECTIONS[0]) == {}
    config.write_text(json.dumps({"budgets": {"lean": {"section_tokens": 100}}}))
    warning = "section-01-normalize + section-02-consumer used 280 tokens, over the lean budget of 100 per section"
    # `fast` is lean's compatibility alias, so it reads the lean budget.
    assert report(planning)["warnings"] == report(planning, "fast")["warnings"] == [warning]
    assert usage.section_report(planning, repo, "lean", SECTIONS[1]) == {"warnings": [warning]}
    config.write_text(json.dumps({"budgets": {"lean": {"section_tokens": 0}}}))
    assert usage.section_report(planning, repo, "lean", SECTIONS[0]) == {
        "notes": ["budget ignored: .nicodeen/config.json: budgets.lean.section_tokens must be a positive integer"]}
    config.unlink()
    config.mkdir()
    [note] = usage.section_report(planning, repo, "lean", SECTIONS[0])["notes"]
    assert note.startswith("budget ignored: .nicodeen/config.json: ") and str(repo) not in note


@pytest.mark.parametrize("content, cause", [(b"{", "Expecting property name"), ("{}".encode("utf-16"), "not UTF-8")])
def test_a_damaged_budget_is_named_once_without_its_local_path(tmp_path, content, cause):
    config = tmp_path / ".nicodeen/config.json"
    config.parent.mkdir()
    config.write_bytes(content)
    [note] = forge().usage.section_report(tmp_path, tmp_path, "lean", SECTIONS[0])["notes"]
    assert cause in note and note.count("config.json") == 1 and str(tmp_path) not in note, note


# --- section-03: status, next-section, Finish and record surfaces ---------------------------------------------


def later(at, seconds=30):
    return (datetime.fromisoformat(at) + timedelta(seconds=seconds)).isoformat()


def linked(runtime, monkeypatch, tmp_path, session=CLAUDE):
    """A linked Claude Code session on a ticking clock: each saved time is a minute after the one before.

    The clock starts a day back, so times other code reads from the real clock come after every tick.
    """
    start, ticks = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(days=1), itertools.count()
    monkeypatch.setattr(runtime.storage, "now_iso", lambda: (start + timedelta(minutes=next(ticks))).isoformat())
    host(monkeypatch, tmp_path, claude=session)


@pytest.fixture
def surfaces(workspace, monkeypatch, tmp_path):
    runtime, planning, target = workspace
    git_init(target)  # The plan sits outside Git, so its links live in the target's.
    linked(runtime, monkeypatch, tmp_path)
    (planning / "zagrosi_plan_config.json").write_text(json.dumps({"created_at": runtime.storage.now_iso(),
                                                                   "depth_mode": "lean"}))
    return workspace


def built(surfaces, capsys, tmp_path):
    """Set up, verify and record the only section, with one request in the plan stage and one in the section."""
    _, planning, target = surfaces

    def run(command, *args):
        code, result = invoke(surfaces, capsys, command, "--full-output", *args)
        assert code == 0, result
        return result

    run("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(target), "--flight", "off")
    plan_start = json.loads((planning / "zagrosi_plan_config.json").read_text())["created_at"]
    started = json.loads((planning / "implementation/zagrosi_implement_state.json").read_text())["created_at"]
    claude_transcript(tmp_path, assistant("p1", later(plan_start), 10), assistant("s1", later(started), 20))
    seed_red(planning, SECTION, [sys.executable, "-c", "pass"])
    receipt = run("implement-verify", "--planning-dir", str(planning), "--target-dir", str(target), "--section", SECTION,
                  "--integration", "--", sys.executable, "-c", "pass")
    # Agent view: usage passes through it unchanged.
    code, recorded = invoke(surfaces, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                            "--target-dir", str(target), "--section", SECTION, "--review-status", "pass",
                            "--verification-receipt", receipt["receipt_path"], "--flight", "off")
    assert code == 0, recorded
    run("implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "review", "--notes", RULINGS)
    finish = ("postflight", "--phase", "implement", "--planning-dir", str(planning), "--sections-dir",
              str(planning / "sections"), "--target-dir", str(target), "--depth", "lean")
    return run, recorded, finish


def broken(*_):
    raise RuntimeError("defect")


def test_status_and_finish_show_usage(surfaces, capsys, monkeypatch, tmp_path):
    runtime, planning, target = surfaces
    run, recorded, finish = built(surfaces, capsys, tmp_path)
    assert "usage" not in recorded
    expected = runtime.usage.report(planning, target, "lean")
    plan, section, last = expected["lines"]
    assert plan.startswith("plan: 115 in (86% cached), 10 out, ") and plan.endswith(", claude-opus-5-5")
    assert section.startswith(f"{SECTION}: 115 in (86% cached), 20 out, ")
    assert last == "finish: unavailable (no linked transcript covers it)"  # Finish ends now; no request is after it.
    assert run("status", "--path", str(planning))["usage"] == expected
    code, compact = invoke(surfaces, capsys, "status", "--path", str(planning))
    assert code == 0 and compact["usage"] == expected
    assert runtime.entrypoint.main(["status", "--pretty", "--path", str(planning)]) == 0
    assert "\n".join(["Usage:", *(f"  {line}" for line in expected["lines"])]) in capsys.readouterr().out
    # Hooks read status_payload, which reads no transcript.
    reads = []
    monkeypatch.setattr(runtime.usage, "_measure", lambda *args: reads.append(args) or {})
    assert "usage" not in runtime.status.status_payload(str(planning)) and runtime.resume_brief.run_view(planning) and not reads
    monkeypatch.undo()
    linked(runtime, monkeypatch, tmp_path, OTHER)
    # Viewing a plan links nothing; a session whose first plan command is Finish links itself before counting.
    links = store(target).read_bytes()
    run("status", "--path", str(planning))
    assert store(target).read_bytes() == links
    state = json.loads((planning / "implementation/zagrosi_implement_state.json").read_text())
    claude_transcript(tmp_path, assistant("f1", later(state["completed_sections"][SECTION]["completed_at"]), 9),
                      session=OTHER)
    code, finished = invoke(surfaces, capsys, *finish)
    assert code == 0 and finished["usage"] == runtime.usage.report(planning, target, "lean")
    assert finished["usage"]["lines"][-1].startswith("finish: 115 in (86% cached), 9 out, ")
    # Without a linked session the same commands still succeed and say why no lines show.
    host(monkeypatch, tmp_path)
    store(target).unlink()
    for args in (("status", "--path", str(planning)), finish):
        assert run(*args)["usage"] == {"notes": [runtime.usage.UNLINKED]}


def test_failed_finish_shows_no_usage(surfaces, capsys, tmp_path):
    _, _, target = surfaces
    _, _, finish = built(surfaces, capsys, tmp_path)
    (target / "source.py").write_text("value = 2\n")  # The integration receipt no longer matches the code.
    code, result = invoke(surfaces, capsys, *finish)
    assert code == 1 and "usage" not in result


@pytest.mark.parametrize("budget", [None, 100])
def test_budgets_never_block(surfaces, capsys, monkeypatch, tmp_path, budget):
    runtime, planning, target = surfaces
    if budget:
        (target / ".nicodeen").mkdir()
        (target / ".nicodeen/config.json").write_text(json.dumps({"budgets": {"lean": {"section_tokens": budget}}}))
    reads, parse = [], runtime.build_measurements.transcript_requests
    monkeypatch.setattr(runtime.build_measurements, "transcript_requests", lambda *args: reads.append(args) or parse(*args))
    run, recorded, finish = built(surfaces, capsys, tmp_path)
    warnings = [f"{SECTION} used 135 tokens, over the lean budget of 100 per section"] if budget else None
    # Without a budget, recording a section reads no transcript.
    assert recorded.get("usage") == ({"warnings": warnings} if budget else None) and bool(reads) == bool(budget)
    for args in (("status", "--path", str(planning)), finish):
        result = run(*args)
        assert result["success"] and result["usage"].get("warnings") == warnings
    assert runtime.entrypoint.main(["status", "--pretty", "--path", str(planning)]) == 0
    assert ("  Warning: " in capsys.readouterr().out) == bool(budget)


def reads_under_lock(runtime, monkeypatch):
    """For each transcript read, whether the plan's state lock was held then; other commands wait on it."""
    held, locked, lock, parse = [], [], runtime.storage.file_lock, runtime.build_measurements.transcript_requests

    @contextmanager
    def tracked(path, *args, **kwargs):
        with lock(path, *args, **kwargs):
            held.append(path.name)
            try:
                yield
            finally:
                held.remove(path.name)

    monkeypatch.setattr(runtime.storage, "file_lock", tracked)
    monkeypatch.setattr(runtime.build_measurements, "transcript_requests",
                        lambda *args: locked.append(".mutable-state" in held) or parse(*args))
    return locked


def test_budget_reads_wait_for_the_state_lock(surfaces, capsys, monkeypatch, tmp_path):
    """A section's budget reads transcripts only after its record releases the plan's state lock."""
    runtime, planning, target = surfaces
    (target / ".nicodeen").mkdir()
    (target / ".nicodeen/config.json").write_text(json.dumps({"budgets": {"lean": {"section_tokens": 100}}}))
    locked = reads_under_lock(runtime, monkeypatch)
    _, recorded, _ = built(surfaces, capsys, tmp_path)
    assert recorded["usage"]["warnings"] and locked and not any(locked)


def test_usage_never_fails_its_command(surfaces, capsys, monkeypatch, tmp_path):
    runtime, planning, target = surfaces
    (target / ".nicodeen").mkdir()
    config = target / ".nicodeen/config.json"
    config.write_text(json.dumps({"budgets": {"lean": {"section_tokens": 100}}}))
    measure = runtime.usage._measure
    monkeypatch.setattr(runtime.usage, "_measure", broken)
    run, recorded, finish = built(surfaces, capsys, tmp_path)
    failed = {"notes": ["unavailable: RuntimeError: defect"]}
    assert recorded["usage"] == failed
    for args in (("status", "--path", str(planning)), finish):
        assert run(*args)["usage"] == failed
    # A link that fails says so; the command's own link afterwards names the cause on stderr.
    monkeypatch.setattr(runtime.usage, "_measure", measure)
    host(monkeypatch, tmp_path, claude=OTHER)
    store(target).unlink()
    store(target).mkdir()
    shown = run(*finish)["usage"]
    assert shown["notes"][0].startswith("partial: this session could not be linked (")
    assert shown["notes"][1].endswith(": nicodeen-usage.json") and str(tmp_path) not in json.dumps(shown)
    # A config too deep to parse is ignored like any other broken one.
    store(target).rmdir()
    link(planning, monkeypatch, tmp_path, claude=CLAUDE)
    config.write_text("[" * 100000)
    shown = run("status", "--path", str(planning))["usage"]
    assert shown["notes"][0].startswith("budget ignored: .nicodeen/config.json: ") and len(shown["lines"]) == 3


def test_pretty_usage_rows():
    readable_run = forge().readable_run
    shown = {"lines": ["plan: 1 in (0% cached), 1 out, 1s, m"], "warnings": ["over"], "notes": ["partial"]}
    assert readable_run.format_usage(shown) == ["Usage:", "  plan: 1 in (0% cached), 1 out, 1s, m", "  Warning: over",
                                                "  Note: partial"]
    # Provider reviews keep provider token counts under `usage`; those are not usage lines.
    assert readable_run.format_usage({"input_tokens": 3, "notes": 3}) == [] == readable_run.format_usage(None)


def test_state_first_and_direct_lines(tmp_path, capsys, monkeypatch):
    runtime = forge()
    linked(runtime, monkeypatch, tmp_path)
    locked = reads_under_lock(runtime, monkeypatch)

    def call(command, *args):
        code = runtime.entrypoint.main([command, "--full-output", *args])
        return code, json.loads(capsys.readouterr().out)

    def run(*args):
        code, result = call(*args)
        assert code == 0, result
        return result

    (tmp_path / "labels").mkdir()
    git_init(tmp_path / "labels")
    planning = ready(call, write_workspace(tmp_path / "labels"))
    for section in ("section-01-trim", "section-02-docs"):
        run("implement-progress", "--planning-dir", str(planning), "--section", section, "--stage", "done",
            "--notes", f"{section} complete.")
    saved = json.loads((planning / "status.json").read_text())
    requests = [assistant("a1", later(saved["created_at"]), 20),
                assistant("b1", later(saved["sections"]["section-01-trim"]["completed_at"]), 30)]
    claude_transcript(tmp_path, *requests)
    shown = run("status", "--path", str(planning))["usage"]
    first, second, last = shown["lines"]
    assert first.startswith("section-01-trim: 115 in (86% cached), 20 out, ") and first.endswith(", claude-opus-5-5")
    assert second.startswith("section-02-docs: 115 in (86% cached), 30 out, ")
    assert last == "finish: unavailable (no linked transcript covers it)"
    # next-section returns the status payload of state-first and Direct plans.
    assert run("next-section", "--planning-dir", str(planning))["usage"] == shown
    # Finish is the full-suite capture; an explicit postflight afterwards shows the same lines.
    claude_transcript(tmp_path, *requests, assistant("c1", later(saved["sections"]["section-02-docs"]["completed_at"]), 40))
    finished = run("implement-verify", "--planning-dir", str(planning), "--", sys.executable, "-c", "pass")["usage"]
    assert finished["lines"][-1].startswith("finish: 115 in (86% cached), 40 out, ")
    assert run("postflight", "--phase", "implement", "--planning-dir", str(planning))["usage"] == finished

    repo = tmp_path / "direct"
    (repo / "src").mkdir(parents=True)
    (repo / "src/labels.py").write_text("def trim(value):\n    return value\n")
    (repo / ".gitignore").write_text("__pycache__/\n")
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-qm", "Base")):
        direct_git(repo, *args)
    host(monkeypatch, tmp_path, claude=OTHER)
    direct = repo / ".planning/direct"
    run("direct", "--planning-dir", str(direct), "--stage", "start", "--request", REQUEST, "--target-dir", str(repo))
    created = json.loads((direct / "status.json").read_text())["created_at"]
    claude_transcript(tmp_path, assistant("d1", later(created), 7), session=OTHER)
    shown = run("status", "--path", str(direct))["usage"]
    [line] = shown["lines"]
    assert line.startswith("direct: 115 in (86% cached), 7 out, ") and line.endswith(", claude-opus-5-5")
    assert run("next-section", "--planning-dir", str(direct))["usage"] == shown
    # A Direct record's Finish is its review, which returns the postflight.
    assert step(call, direct, "red", *CHECK)[0] == 0
    (repo / "src/labels.py").write_text(FIX)
    for stage, check in (("green", CHECK), ("integration", SUITE)):
        assert step(call, direct, stage, *check)[0] == 0
    code, reviewed = step(call, direct, "review", notes=RULINGS)
    [line] = reviewed["usage"]["lines"]
    assert code == 0 and line.startswith("direct: 115 in (86% cached), 7 out, ") and not line.endswith(" 0s, claude-opus-5-5")
    assert run("postflight", "--phase", "implement", "--planning-dir", str(direct))["usage"] == reviewed["usage"]
    for path in (planning, direct):
        assert "usage" not in runtime.status.status_payload(str(path))
    # Every Finish reads transcripts after it releases the plan's state lock.
    assert locked and not any(locked)


def test_a_reopened_state_first_section_is_open_again(tmp_path, capsys, monkeypatch):
    runtime = forge()
    linked(runtime, monkeypatch, tmp_path)

    def call(command, *args):
        code = runtime.entrypoint.main([command, "--full-output", *args])
        return code, json.loads(capsys.readouterr().out)

    target = tmp_path / "labels"
    target.mkdir()
    git_init(target)
    write_workspace(target)
    (target / ".nicodeen").mkdir()
    (target / ".nicodeen/config.json").write_text(json.dumps({"budgets": {"lean": {"section_tokens": 100}}}))
    planning = ready(call, target)
    progress = ("implement-progress", "--planning-dir", str(planning), "--section", "section-01-trim", "--stage")
    assert call(*progress, "done", "--notes", "Trimmed labels.")[0] == 0
    assert call(*progress, "started")[0] == 0  # Reopened: active again, its first completion time still saved.
    entry = json.loads((planning / "status.json").read_text())["sections"]["section-01-trim"]
    assert entry["state"] == "active" and entry["completed_at"]
    claude_transcript(tmp_path, assistant("r1", later(entry["updated_at"]), 20))
    code, shown = call("status", "--path", str(planning))
    [line] = shown["usage"]["lines"]
    assert code == 0 and line.startswith("section-01-trim (open): 115 in (86% cached), 20 out, ")
    assert shown["usage"]["warnings"] == ["section-01-trim (open) used 135 tokens, over the lean budget of 100 per section"]


@DETACHED_POSIX_ONLY
def test_detached_status_shows_no_usage(tmp_path, capsys, monkeypatch):
    runtime = forge()
    fixture = make_detached_record_fixture(tmp_path)
    asked = []
    monkeypatch.setattr(runtime.usage, "plan_report", lambda *args, **_: asked.append(args))
    assert runtime.entrypoint.main(["status", "--full-output", "--path", str(fixture.implementation_root)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "detached-frozen" and "usage" not in payload and not asked
