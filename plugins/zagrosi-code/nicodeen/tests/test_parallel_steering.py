"""What somebody does beside several agents that build a plan, with pretended hosts: change it, stop, give up, start agents by hand."""

from __future__ import annotations

import os
import re
import shlex
import time

import pytest

from attestation_support import PLAN, commit, forge as load, git, run
from forge_test_helpers import ROOT
from parallel_support import (ONE, PAIR, PARTS, THREE, TWO, Hosts, Part, answer, build, building, desk, do, do_git, in_process, parallel, plan_repo,
                              planned_project, record, records, until, write_files)
from runtime_support import runtime_scope
from test_parallel_claims import Desk
from test_project_ledger import AUTH, BILLING


@pytest.fixture(scope="module")
def runtime():
    with runtime_scope():
        yield load()


@pytest.fixture
def hosts(runtime, tmp_path, monkeypatch):
    in_process(runtime, monkeypatch)
    return Hosts(tmp_path / "bin", monkeypatch)


def test_a_plan_that_somebody_changes_beside_the_builder(runtime, hosts, tmp_path, monkeypatch):
    """It may not hold for a moment then. The agents at work go on, and so does the command once it holds again."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["wait"])
    page = repo / PLAN / f"sections/{TWO}.md"
    whole = page.read_text(encoding="utf-8")
    with building(repo, "--host", "claude", "--workers", "1") as coordinator:
        until(lambda: hosts.log(ONE))
        page.write_text("# Two\n", encoding="utf-8")
        time.sleep(3)  # It looks every second.
        assert coordinator.poll() is None
        page.write_text(whole, encoding="utf-8")
        (hosts.folder / "go").touch()
        assert answer(coordinator)["came_in"] == [ONE, TWO]


def test_a_plan_that_broke_is_said_to(runtime, hosts, tmp_path, monkeypatch):
    repo = plan_repo(tmp_path, PAIR)
    page, turn = repo / PLAN / f"sections/{TWO}.md", runtime.parallel_build.Build.turn

    def broken(build) -> tuple[bool, str]:
        page.write_text("# Two\n", encoding="utf-8")
        return turn(build)
    whole = page.read_text(encoding="utf-8")
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_build.Build, "turn", broken)
        report = build(runtime, repo, "--host", "claude", "--workers", "1", code=1)
    assert report["decide"][0]["says"].startswith("it does not hold as it is now, so nothing more is handed out or merged: ") and not hosts.log(ONE)
    page.write_text(whole, encoding="utf-8")
    assert do(runtime, report["next_command"])["state"] == "in"


def test_an_agent_ends_when_its_section_is_recorded_here(runtime, hosts, tmp_path):
    """Somebody built it in this checkout meanwhile, so nobody needs what it still does."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["hang"])
    build(runtime, repo, "--host", "claude", "--workers", "1", "--wait", "0")
    until(lambda: hosts.log(ONE))
    record(runtime, repo, ONE, *PARTS[ONE].owns)
    commit(repo, "by hand")
    assert build(runtime, repo)["came_in"] == [TWO] and set(records(repo)) == set(PAIR) and len(hosts.log(ONE)) == 1
    found = runtime.parallel_ledger.find(repo / PLAN, repo)
    assert runtime.parallel_worker.pulse(found, found.workers[ONE]).why == "it was stopped"


def test_a_conversation_outlives_a_limit(runtime, hosts, tmp_path):
    """Codex ends a call at its limit without a word. What it built before that is still in the conversation, whose tokens count once."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["lie", "limit", "build"], two=["wait"])
    try:
        paused = build(runtime, repo, "--host", "codex", "--workers", "2", code=1)
        decision, = paused["decide"]
        assert decision["section"] == ONE and "at a limit" in decision["says"]
        # A new run leaves stopped workers alone while a peer is busy. Resume this conversation explicitly.
        do(runtime, decision["ways"]["go on"])
        (hosts.folder / "go").touch()
        report = build(runtime, repo)
    except BaseException as failure:
        try:
            parallel(runtime, repo, "stop")
        except Exception as cleanup:
            failure.add_note(f"Could not stop the test workers: {cleanup}")
        raise
    first, second, third = hosts.log(ONE)
    assert [first["again"], second["again"], third["again"]] == [False, True, True] and second["args"][-2] == third["args"][-2]
    assert (report["sections"][0]["read"], report["sections"][0]["wrote"]) == (2000, 100), "two of its turns came to an end"


def test_words_for_a_host_stay_with_it(runtime, hosts, tmp_path):
    """Its options and its model reach no other host, and to add some takes none of the hosts away."""
    repo = plan_repo(tmp_path, PAIR)
    first = parallel(runtime, repo, "start", "--host", "claude", "--host", "codex", "--model", "codex=fast", "--workers", "2")["start"]
    said = parallel(runtime, repo, "start", "--host", "claude", "--model", "claude=small", "--", "--effort", "low")
    assert said["notes"][0] == "What comes after -- is for Claude Code. Claude Code and Codex go on taking turns."
    assert [row["section"] for row in said["start"]] == [ONE, TWO], "nobody used these lines yet, so it shows them again"
    ends = [row["terminal"].rpartition("says.")[2].replace('"', "'") for row in (*first, *said["start"])]
    assert ends == ["'", "' --model fast", "' --model small --effort low", "' --model fast"], ends
    assert all(len(worker.attempts) == 1 for worker in runtime.parallel_ledger.find(repo / PLAN, repo).workers.values())


def test_an_error_of_the_host_is_tried_again(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["broken", "build"], two=["silent", "build"])
    report = build(runtime, repo, "--host", "claude")
    assert report["state"] == "in" and report["notes"][0].startswith("One at a time: there is too little to build")
    assert len(hosts.log(ONE)) == 2 and "it ended without a report" in hosts.log(TWO)[1]["asked"]


@pytest.mark.parametrize("plays", (["build"], ["broken", "build"]))
def test_an_agent_that_ends_during_a_turn_is_looked_at_in_the_next_one(runtime, hosts, tmp_path, monkeypatch, plays):
    """The turn still saw it at work, and nobody else is."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=plays)
    step, late = runtime.parallel_build.Build.step, []

    def slow(self) -> bool:
        if not (did := step(self)) and not late:
            late.append(until(lambda: not any(runtime.parallel_worker.pulse(self.run, worker).at_work for worker in self.run.open_workers)))
        return did
    monkeypatch.setattr(runtime.parallel_build.Build, "step", slow)
    assert build(runtime, repo, "--host", "claude", "--workers", "1")["state"] == "in" and late


def test_a_command_can_answer_before_the_end(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["wait"], two=["wait"])
    report = build(runtime, repo, "--host", "claude", "--workers", "2", "--wait", "0")
    assert (report["success"], report["state"]) == (True, "works") and [row["now"] for row in report["sections"]] == ["works", "works"]
    (hosts.folder / "go").touch()
    assert build(runtime, repo)["state"] == "in" and len(hosts.log(ONE)) == 1


def test_stop_ends_the_command_that_builds(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["hang", "build"], two=["hang", "build"])
    with building(repo, "--host", "claude", "--workers", "2") as coordinator:
        until(lambda: all((path := desk(repo, name) / PARTS[name].owns[0]).is_file() and path.read_text() == "half\n" for name in PAIR))
        assert parallel(runtime, repo, "stop")["stopped"] == [ONE, TWO]
        said = answer(coordinator)
    assert (said["success"], said["state"]) == (True, "stopped") and "decide" not in said and said["next_action"].startswith("somebody stopped it")
    assert build(runtime, repo)["state"] == "in" and [entry["again"] for entry in hosts.log(ONE)] == [False, True]


@pytest.mark.parametrize("at", ("hand_out", "launch"))
def test_stop_starts_nothing_more(runtime, hosts, tmp_path, monkeypatch, at):
    """It comes while worktrees are being made, or while the first agent starts, which the ledger does not show yet."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["hang", "build"], two=["hang", "build"])
    module = runtime.parallel_packet if at == "hand_out" else runtime.parallel_worker
    real = getattr(module, at)

    def stopped(build, *args, **more):
        answer = real(build, *args, **more)
        (build.folder / "stop").touch()
        return answer
    with monkeypatch.context() as patch:
        patch.setattr(module, at, stopped)
        report = build(runtime, repo, "--host", "claude", "--workers", "2")
    assert (report["success"], report["state"]) == (True, "stopped") and "decide" not in report
    build_ = runtime.parallel_ledger.find(repo / PLAN, repo)
    assert len(build_.workers) == 2 and not any(runtime.parallel_worker.pulse(build_, worker).at_work for worker in build_.workers.values())
    assert [len(worker.attempts) for worker in build_.workers.values()] == ([0, 0] if at == "hand_out" else [1, 0])
    hosts.play()
    assert build(runtime, repo)["state"] == "in"


def test_stop_waits_for_a_command_that_is_busy(runtime, hosts, tmp_path, monkeypatch):
    """While a merge goes on, it says that the command ends after it, and gives nothing up."""
    repo = plan_repo(tmp_path, PAIR)
    parallel(runtime, repo, "start", "--host", "claude", "--workers", "1")
    assert parallel(runtime, repo, "stop", "--section", "one")["stopped"] == [ONE], "whoever started it says so"
    assert parallel(runtime, repo, "stop", "--section", "one")["notes"] == [f"No agent is at work on {ONE}."]
    monkeypatch.setattr(runtime.parallel_run, "STOP_SECONDS", 0)
    folder = runtime.parallel_ledger.find(repo / PLAN, repo).folder
    with (folder / "coordinator.lock").open("r+b") as handle, runtime.storage.exclusive_lock(handle.fileno(), 5, TimeoutError):
        said = parallel(runtime, repo, "stop", "--give-up", code=1)
    assert "ends once the merge or the hand-out that it is in is over" in said["notes"][-1] and "stop --planning-dir" in said["next_command"]
    assert "--give-up" in said["next_command"] and (folder / "stop").exists() and parallel(runtime, repo, "status")["sections"][0]["now"] != "in"


def test_sections_can_be_given_up(runtime, hosts, tmp_path):
    """They are free again, and what an agent wrote stays in its worktree."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["hang", "build"], two=["wait", "build"])
    build(runtime, repo, "--host", "claude", "--workers", "2", "--wait", "0")
    half = desk(repo, ONE)
    until(lambda: (half / "src/one.py").is_file() and (half / "src/one.py").read_text() == "half\n" and hosts.log(TWO))
    said = parallel(runtime, repo, "stop", "--give-up")
    assert said["stopped"] == [ONE, TWO] and said["not_in"] == {ONE: f"{half} stays, because it has changes that are not committed: src/one.py, tests/test_one.py"}
    assert not half.with_name(TWO).exists() and git(repo, "branch", "--list", "nicodeen/*", "--format=%(refname:short)") == f"nicodeen/feature/{ONE}"
    assert "with_agents" not in run(runtime, "status", "--path", str(repo / PLAN))[1] and runtime.parallel_marker.read(half) is None
    assert re.match(r"0 of 2 sections are in, 2 not handed out: .*tokens in", parallel(runtime, repo, "status")["headline"]), "what they took still counts"
    assert build(runtime, repo)["state"] == "in" and (half / "src/one.py").read_text() == "half\n"
    assert [entry["again"] for entry in hosts.log(ONE)] == [False, False] and not half.with_name(TWO).exists()


def test_agents_started_by_hand_go_on_by_hand(runtime, hosts, tmp_path):
    """Once the last one that was handed out is in, the next command hands out more. It does not merge nothing."""
    repo = plan_repo(tmp_path, {ONE: PARTS[ONE], TWO: Part(PARTS[TWO].owns, after=(ONE,))})
    parallel(runtime, repo, "start", "--host", "claude")
    assert "parallel merge" in parallel(runtime, repo, "status")["next_command"]
    worker = Desk(runtime, repo, "one")
    worker.build()
    assert worker.report() == {}
    assert "parallel start" in parallel(runtime, repo, "merge")["next_command"]
    status = parallel(runtime, repo, "status")
    assert "parallel start" in status["next_command"] and [row["now"] for row in status["sections"]] == ["in", "can start"]
    assert do(runtime, status["next_command"])["start"][0]["section"] == TWO


def test_what_is_said_for_an_agent_started_by_hand_stays_with_it(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    parallel(runtime, repo, "start", "--host", "claude", "--host", "codex", "--workers", "1")
    parallel(runtime, repo, "stop", "--section", "one")
    for given in (("--model", "small", "--", "--effort", "low"), ()):
        row, = parallel(runtime, repo, "resume", "--section", "one", *given)["start"]
        assert row["terminal"].endswith("--model small --effort low"), row
        parallel(runtime, repo, "stop", "--section", "one")


def test_an_old_report_says_nothing_of_what_its_agent_was_sent_back_for(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    parallel(runtime, repo, "start", "--host", "claude", "--workers", "1")
    worker = Desk(runtime, repo, "one")
    worker.build()
    assert worker.report() == {}
    parallel(runtime, repo, "resume", "--section", "one", "--say", "Do it another way.")
    parallel(runtime, repo, "stop", "--section", "one")
    assert "it was stopped" in parallel(runtime, repo, "merge", "--section", "one", code=1)["not_in"][ONE] and not records(repo)
    parallel(runtime, repo, "resume", "--section", "one")
    assert worker.report() == {} and parallel(runtime, repo, "merge")["came_in"] == [ONE]


def test_another_command_changes_how_many_go_on_at_once(runtime, hosts, tmp_path):
    """The one that builds takes over what a second one was told, although no plan changed."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["wait"], two=["wait"])
    with building(repo, "--host", "claude", "--workers", "1") as coordinator:
        until(lambda: hosts.log(ONE))
        said = build(runtime, repo, "--workers", "2")
        assert f"(process {coordinator.pid}) builds it" in said["next_action"] and not said["came_in"]
        until(lambda: hosts.log(TWO))
        (hosts.folder / "go").touch()
        assert sorted(answer(coordinator)["came_in"]) == [ONE, TWO]  # Both end at the same moment.


def test_the_users_own_changes_stop_only_the_next_hand_out(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, {ONE: PARTS[ONE], TWO: Part(PARTS[TWO].owns, after=(ONE,))})
    hosts.play(one=["wait"])
    build(runtime, repo, "--host", "claude", "--wait", "0")
    write_files(repo, {"mine.txt": "mine\n"})
    commit(repo, "my own commit")
    (hosts.folder / "go").touch()
    until(lambda: parallel(runtime, repo, "status")["sections"][0]["now"] == "ended")
    parallel(runtime, repo, "merge")
    (repo / "mine.txt").write_text("changed\n")
    report = build(runtime, repo, code=1)
    assert report["came_in"] == [] and "no agent can have it: no commit has your changes to mine.txt" in report["decide"][0]["says"]
    commit(repo, "my change")
    assert do(runtime, report["next_command"])["state"] == "in" and (repo / "mine.txt").read_text() == "changed\n"


def test_units_of_a_project_are_built_together(runtime, hosts, tmp_path):
    """The units that can go on are built at once, and the first one to finish is named."""
    repo, project = planned_project(tmp_path)
    where = ("--project-dir", str(project), "--target-dir", str(repo))
    code, report = run(runtime, "parallel", "run", *where, "--host", "claude", "--workers", "4")
    assert code == 0 and report["headline"].startswith("4 of 4 sections are in")
    assert f"{AUTH}/section-01-auth" in [row["section"] for row in report["sections"]] and (project / AUTH).as_posix() in report["next_command"]
    assert BILLING in str(run(runtime, "parallel", "status", *where)[1]["other_units"])


def test_every_way_out_of_a_decision_is_a_command(runtime, hosts, tmp_path):
    """What the output shows can be run as it stands."""
    repo = plan_repo(tmp_path, {**PAIR, THREE: Part(PARTS[THREE].owns)}, files={"shared.md": ""})
    hosts.play(one=["outside"], two=["ask"], three=["limit"])
    while len(build(runtime, repo, "--host", "claude", "--workers", "3", code=1)["decide"]) < 3:
        pass  # It answers as soon as there is something new to decide.
    status, parser = parallel(runtime, repo, "status"), runtime.cli.build_parser()
    shown = [way for item in status["decide"] for way in item["ways"].values()] + [status["next_command"]]
    assert len(shown) >= 7, shown
    for command in shown:
        do_git(command) if command.startswith("git ") else parser.parse_args(shlex.split(command)[2:])


@pytest.mark.skipif(os.name == "nt", reason="A name with these characters cannot be made on Windows")
def test_a_plan_with_an_odd_name(runtime, hosts, tmp_path):
    """Spaces and quotes in the paths reach the agents, the commands and the branches whole."""
    folder = tmp_path / "it's a \"place\" $HOME"
    folder.mkdir()
    repo = plan_repo(folder, PAIR)
    odd = repo / "planning/my plan (new)"
    (repo / PLAN).rename(odd)
    commit(repo, "rename the plan")
    code, report = run(runtime, "parallel", "run", "--planning-dir", str(odd), "--target-dir", str(repo), "--host", "claude", "--host", "codex")
    assert code == 0 and report["state"] == "in" and all(len(hosts.log(name)) == 1 for name in PAIR), report


def test_help_names_the_parallel_commands(runtime, tmp_path):
    code, found = run(runtime, "help", "--target-dir", str(tmp_path), "--question", "Can four agents build this plan at once?")
    assert code == 0 and found["topic"] == "parallel" and {"parallel plan", "parallel run", "parallel status"} <= set(found["commands"]), found


@pytest.mark.parametrize("page", ["docs7/parallel.mdx", "skills/implement/references/parallel.md"])
def test_every_shown_command_parses(runtime, page, capsys):
    """Commands and options as the guide and the agent's reference write them, also in the middle of a sentence."""
    text = (ROOT / page).read_text(encoding="utf-8")
    shown = [line.removesuffix(" --pretty") for line in re.findall(r'^python3 "[^"]+" (parallel .+)$', text, re.MULTILINE)]
    inline = [f"{command} --planning-dir plan" for command in re.findall(r"`(parallel [a-z]+(?: -[^`]+)?)`", text)]
    assert len(shown) >= 3 and {line.split()[1] for line in [*shown, *inline]} >= {"plan", "run", "status", "start", "merge", "stop"}
    parser = runtime.cli.build_parser()
    for command in [*shown, *inline]:
        parser.parse_args([*shlex.split(command), *(["--section", "one"] if command.startswith("parallel resume --pl") else [])])
    for option in re.findall(r"`(--[a-z-]+ [^`]+)`", text):
        parser.parse_args(["parallel", "run", "--planning-dir", "plan", *shlex.split(option)])
    with pytest.raises(SystemExit):
        parser.parse_args(["parallel", "run", "--help"])
    assert set(re.findall(r"`(--[a-z-]+)`", text)) <= set(re.findall(r"--[a-z-]+", capsys.readouterr().out))
