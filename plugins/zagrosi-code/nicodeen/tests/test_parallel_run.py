"""A whole plan built by several agents at once, with pretended hosts: what the user gets and decides."""

from __future__ import annotations

import os

import pytest

from attestation_support import PLAN, forge as load, git, run
from forge_test_helpers import run_raw
from parallel_support import (ONE, PAIR, PARTS, THREE, TWO, Hosts, Part, answer, build, building, desk, do, do_git, in_process, parallel, plan_repo, records,
                              until)
from runtime_support import runtime_scope


@pytest.fixture(scope="module")
def runtime():
    with runtime_scope():
        yield load()


@pytest.fixture
def hosts(runtime, tmp_path, monkeypatch):
    in_process(runtime, monkeypatch)
    return Hosts(tmp_path / "bin", monkeypatch)


def test_run_builds_the_whole_plan(runtime, tmp_path, monkeypatch):
    """Two agents of two hosts build four sections that wait for each other, through the real commands."""
    hosts, repo = Hosts(tmp_path / "bin", monkeypatch), plan_repo(tmp_path, PARTS)
    done = run_raw("parallel", "run", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--workers", "2", "--host", "claude", "--host", "codex",
                   "--model", "codex=fast", "--pretty", timeout=900)
    assert done.returncode == 0, done.stdout + done.stderr
    lines = done.stdout.splitlines()
    assert lines[0].startswith("4 of 4 sections are in: ") and lines[0].endswith("4k tokens in (90% cached) and 200 out, at least $0.50 at API prices (no price from Codex)."), lines[0]
    assert [line.split(":")[0].strip() for line in lines[1:5]] == list(PARTS) and all(": in [" in line for line in lines[1:5])
    assert set(records(repo)) == set(PARTS) and [records(repo)[name]["model"] for name in (ONE, TWO)] == ["fake-model-1", "fast"]
    told = [line[6:] for line in done.stderr.splitlines() if line[2:3] == ":"]
    assert told.index(f"{ONE} came in as {records(repo)[ONE]['commit'][:9]}") < told.index(f"handing out {THREE}"), told
    assert not (repo.parent / "repo-workers").exists() and not git(repo, "branch", "--list", "nicodeen/*") and not git(repo, "status", "--porcelain", "-uno")
    assert [hosts.log(name)[0]["host"] for name in PARTS] == ["claude", "codex", "claude", "codex"]
    assert {hosts.log(name)[0]["worker"] for name in PARTS} == {"1", "2"} and all(len(hosts.log(name)) == 1 for name in PARTS)
    status = parallel(runtime, repo, "status")
    assert do(runtime, status["next_command"])["outcome"] == "passed", "what comes next is the check of the whole plan"


def test_interrupted_run_goes_on(runtime, hosts, tmp_path):
    """The command that builds is killed. Its agents work on, and the same command goes on with what they did."""
    repo = plan_repo(tmp_path, PARTS)
    hosts.play(one=["wait"], two=["wait"])
    with building(repo, "--workers", "2", "--host", "claude") as coordinator:
        until(lambda: hosts.log(ONE) and hosts.log(TWO))
        assert f"(process {coordinator.pid}) builds it" in parallel(runtime, repo, "status")["next_action"]
    status = parallel(runtime, repo, "status")
    assert [row["now"] for row in status["sections"]] == ["works", "works", "waits", "waits"] and "parallel run" in status["next_command"]
    (hosts.folder / "go").touch()
    until(lambda: all(row["now"] == "ended" for row in parallel(runtime, repo, "status")["sections"][:2]))
    assert build(runtime, repo)["state"] == "in" and set(records(repo)) == set(PARTS)
    assert all(len(hosts.log(name)) == 1 for name in PARTS), "no agent had to start again"


def test_a_decision_is_settled_while_the_others_go_on(runtime, hosts, tmp_path):
    """The command answers as soon as there is something to decide. Once it runs again, other commands get their turns, and it goes on with what they settle."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["ask", "build"], two=["wait"])
    report = build(runtime, repo, "--host", "claude", "--workers", "2", code=1)
    assert [item["section"] for item in report["decide"]] == [ONE] and report["next_action"].startswith("run this again at once"), report
    with building(repo) as coordinator:
        until(lambda: runtime.parallel_ledger.builder(runtime.parallel_ledger.find(repo / PLAN, repo)))
        beside = build(runtime, repo, "--tries", "3", code=1)  # The question is still open.
        assert f"(process {coordinator.pid}) builds it, and goes on with whatever is settled meanwhile" in beside["next_action"] and coordinator.poll() is None
        do(runtime, report["decide"][0]["ways"]["answer"], "The left one.")
        until(lambda: ONE in records(repo))
        assert coordinator.poll() is None and TWO not in records(repo)
        (hosts.folder / "go").touch()
        said = answer(coordinator)
    assert (said["state"], said["came_in"]) == ("in", [ONE, TWO])
    assert runtime.parallel_ledger.find(repo / PLAN, repo).options["tries"] == 3, "the other command only passed the word"


@pytest.mark.skipif(os.name == "nt", reason="Windows lets whoever owns a file read it")
def test_a_broken_section_keeps_nothing_from_the_others(runtime, hosts, tmp_path):
    """Nobody can read what one agent left, so nothing tells how its section stands. Whoever repairs that says so with the same command."""
    repo = plan_repo(tmp_path, {**PAIR, THREE: Part(PARTS[THREE].owns)})
    hosts.play(one=["closed"])
    report = build(runtime, repo, "--host", "claude", "--workers", "2", code=1)
    while set(records(repo)) != {TWO, THREE}:
        report = build(runtime, repo, code=1)
    assert [item["section"] for item in report["decide"]] == [ONE] and "secret.bin" in report["decide"][0]["says"], report["decide"]
    secret = desk(repo, ONE) / "data/secret.bin"
    secret.chmod(0o600)
    secret.unlink()
    hosts.play()
    assert do(runtime, report["decide"][0]["ways"]["try again"])["state"] == "in"


def test_an_agent_that_cleans_its_plan_away_gets_it_back(runtime, hosts, tmp_path):
    """Git ignores this plan, so that no commit has it, and none of the merges brings one."""
    repo = plan_repo(tmp_path, PAIR, ignore="planning/\n")
    hosts.play(one=["cleaned", "build"])
    assert build(runtime, repo, "--host", "claude", "--workers", "2")["state"] == "in" and len(hosts.log(ONE)) == 2
    assert not git(repo, "ls-files", "planning") and not git(repo, "status", "--porcelain")


def test_a_ruling_is_waited_for_by_name(runtime, hosts, tmp_path):
    """No agent can have the section, and its dependents neither, until the user ruled."""
    repo = plan_repo(tmp_path, {**PAIR, THREE: PARTS[THREE]})
    code, _ = run(runtime, "implement-progress", "--planning-dir", str(repo / PLAN), "--section", ONE, "--stage", "disputed", "--reason",
                  "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001")
    assert code == 0
    report = build(runtime, repo, "--host", "claude", code=1)
    while TWO not in records(repo):
        report = build(runtime, repo, code=1)
    assert report["decide"][0]["says"].startswith(f"it waits for a ruling of the user: {ONE} disputed: REQ-001 contradicts the caller contract.")
    assert report["next_action"].startswith("settle these, and then go on") and not hosts.log(ONE)
    do(runtime, next(iter(report["decide"][0]["ways"].values())))
    assert build(runtime, repo)["state"] == "in" and set(records(repo)) == {ONE, TWO, THREE}


@pytest.mark.parametrize(("play", "says"), (("limit", "its host is at a limit: You've hit your usage limit."), ("login", "its host needs you first: Not logged in"),
                                            ("model", "its host needs you first: There's an issue with the selected model")))
def test_a_host_that_works_for_nobody_gets_no_more_sections(runtime, hosts, tmp_path, play, says):
    """The other named host takes them, and the conversation of the one that waits goes on once somebody says so."""
    repo = plan_repo(tmp_path, {**PAIR, THREE: Part(PARTS[THREE].owns)})
    hosts.play(one=[play, "build"])
    report = build(runtime, repo, "--host", "claude", "--host", "codex", "--workers", "2", code=1)
    assert report["decide"][0]["says"].startswith(says)
    while set(records(repo)) != {TWO, THREE}:
        report = build(runtime, repo, code=1)
    assert [hosts.log(name)[0]["host"] for name in (ONE, TWO, THREE)] == ["claude", "codex", "codex"] and len(hosts.log(ONE)) == 1
    do(runtime, report["decide"][0]["ways"]["go on"])
    assert build(runtime, repo)["state"] == "in" and hosts.log(ONE)[1]["host"] == "claude"


def test_a_question_is_answered(runtime, hosts, tmp_path):
    """The other section goes on meanwhile, and the answer reaches the agent that asked."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["ask", "build"])
    report = build(runtime, repo, "--host", "claude", code=1)
    assert report["decide"][0]["says"] == "it asks: Which one is right?"
    assert build(runtime, repo, code=1)["headline"].startswith("1 of 2 sections is in, 1 handed out")
    do(runtime, report["decide"][0]["ways"]["answer"], "The left one.")
    assert build(runtime, repo)["state"] == "in"
    asked = hosts.log(ONE)[1]
    assert asked["again"] and "You asked: Which one is right?" in asked["asked"] and "The coordinator says: The left one." in asked["asked"]


def test_a_lie_is_sent_back(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["lie", "build"])
    report = build(runtime, repo, "--host", "claude")
    first = report["sections"][0]
    assert first["sent_back"] == 1 and "no recorded run shows it" in hosts.log(ONE)[1]["asked"] and set(records(repo)) == set(PAIR)


def test_one_that_never_gets_there_is_shown(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["barred"])
    report = build(runtime, repo, "--host", "claude", "--tries", "1", code=1)
    decide = report["decide"][0]
    assert decide["says"].startswith("it tried again 1 time, and still its section asks for") and len(hosts.log(ONE)) == 2
    assert do_git(decide["ways"]["read it"]).splitlines()[-1] == "+test_one", "what it did can be read before that"
    assert decide["says"].endswith(". Its last words: Done. Its host did not allow it Bash(make fixtures)") and "'Bash(make fixtures)'" in decide["ways"]["allow it that"]
    do(runtime, decide["ways"]["allow it that"])
    build(runtime, repo, code=1)
    assert ["Bash(make fixtures)" in entry["args"] for entry in hosts.log(ONE)] == [False, False, True, True], "it keeps what it was allowed"
    hosts.play(one=["build"])
    do(runtime, decide["ways"]["give it to a new agent"])
    assert build(runtime, repo)["state"] == "in" and [entry["again"] for entry in hosts.log(ONE)] == [False, True, True, True, False]


def test_sections_that_meet_in_a_file_nobody_named(runtime, hosts, tmp_path):
    """One answer settles the file for every section, and the agent that comes second settles the clash."""
    repo = plan_repo(tmp_path, PAIR, files={"shared.md": "- start\n"})
    hosts.play(one=["outside", "settle"], two=["outside", "settle"])
    report = build(runtime, repo, "--host", "codex", "--workers", "2", code=1)
    while len(report["decide"]) < 2:  # The first one is told at once.
        report = build(runtime, repo, code=1)
    says = [item["says"] for item in report["decide"]]
    assert all("it changed shared.md, which its section does not name. It says: It works as its section says." in item for item in says), says
    report = do(runtime, report["decide"][0]["ways"]["let every section write it"])
    assert report["state"] == "in" and sorted((repo / "shared.md").read_text().splitlines()) == ["- src/one.py", "- src/two.py", "- start"]
    assert sorted(row.get("sent_back", 0) for row in report["sections"]) == [0, 1]


def test_a_limit_waits_for_somebody(runtime, hosts, tmp_path):
    """What nobody is at work on goes on with the same command, and with another host if that is named. Then the rest of the build does too."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["limit", "limit", "build"])
    report = build(runtime, repo, "--host", "claude", "--workers", "1", code=1)
    assert report["next_action"].startswith("settle these, and then go on with this"), "the same command would only answer the same"
    assert build(runtime, repo, code=1)["decide"][0]["says"] == report["decide"][0]["says"] and not hosts.log(TWO), "its only host works for nobody"
    assert do(runtime, report["decide"][0]["ways"]["go on with Codex from here on"])["state"] == "in"
    assert [entry["host"] for entry in (*hosts.log(ONE), *hosts.log(TWO))] == ["claude", "claude", "codex", "codex"]


@pytest.mark.parametrize(("workers", "late"), [("1", "free"), ("2", "launch")])
def test_a_limit_counts_from_the_moment_it_is_there(runtime, hosts, tmp_path, monkeypatch, workers, late):
    """The first agent ends while the build looks for a host that is free, or before it starts the second one."""
    repo, real = plan_repo(tmp_path, PAIR), getattr(runtime.parallel_build.Build, late)

    def then_it_ends(at_work, *args, **options):
        found = real(at_work, *args, **options)
        until(lambda: ONE not in (stages := at_work.stages()) or stages[ONE].now != "works")
        return found

    hosts.play(one=["limit", "build"])
    monkeypatch.setattr(runtime.parallel_build.Build, late, then_it_ends)
    report = build(runtime, repo, "--host", "claude", "--workers", workers, code=1)
    assert not hosts.log(TWO) and report["next_action"].startswith("settle these, and then go on with this"), report
    assert do(runtime, report["decide"][0]["ways"]["go on with Codex from here on"])["state"] == "in"


@pytest.mark.parametrize("handed_out", [False, True])
def test_launch_respects_a_limit_reached_between_workers(runtime, hosts, tmp_path, monkeypatch, handed_out):
    """The second section is ready, but its only host stopped accepting work during the first launch."""
    repo = plan_repo(tmp_path, PAIR)
    launch = runtime.parallel_build.Build.launch

    def after_first(building, worker, *args, **kwargs):
        result = launch(building, worker, *args, **kwargs)
        until(lambda: building.stages()[worker.section].now != "works")
        return result

    hosts.play(one=["limit", "build"])
    if handed_out:
        parallel(runtime, repo, "start", "--host", "claude", "--workers", "2")
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_build.Build, "launch", after_first)
        report = parallel(runtime, repo, "start", "--launch", "--host", "codex" if handed_out else "claude", "--workers", "2", code=1)
    assert [row["section"] for row in report["start"]] == [ONE]
    assert "limit" in report["not_in"][TWO] and not hosts.log(TWO)
    if handed_out:
        status = do(runtime, report["next_command"] + " --wait 0", code=1)
        held = next(choice for choice in status["decide"] if choice["section"] == TWO)
        assert "resume" in held["ways"]["try again"]
        do(runtime, held["ways"]["start it with Codex"])
        assert build(runtime, repo, "--wait", "1")["state"] == "in"
    else:
        status = parallel(runtime, repo, "status")
        assert do(runtime, status["decide"][0]["ways"]["go on with Codex from here on"])["state"] == "in"


def test_a_section_stays_with_the_host_it_was_given_to(runtime, hosts, tmp_path):
    """The others go on with those of the build."""
    repo = plan_repo(tmp_path, PAIR)
    hosts.play(one=["ask", "silent", "build"])
    build(runtime, repo, "--host", "claude", "--workers", "1", code=1)
    parallel(runtime, repo, "resume", "--section", "one", "--host", "codex", "--say", "The left one.")
    assert build(runtime, repo)["state"] == "in"
    assert [entry["host"] for entry in (*hosts.log(ONE), *hosts.log(TWO))] == ["claude", "codex", "codex", "claude"]


def test_the_last_word_about_a_file_counts(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PAIR, files={"shared.txt": "", "other.txt": ""})
    saved = lambda: [runtime.parallel_ledger.find(repo / PLAN, repo).options[name] for name in ("share", "apart")]  # noqa: E731
    shared = (repo / "shared.txt").as_posix()
    parallel(runtime, repo, "start", "--host", "claude", "--share", "shared.txt", "--share", "other.txt")
    parallel(runtime, repo, "start", "--apart", "shared.txt")
    assert saved() == [["other.txt"], ["shared.txt"]]
    assert "Say either --share or --apart of other.txt, not both." == parallel(runtime, repo, "start", "--share", "other.txt", "--apart", "other.txt", code=1)["error"]
    parallel(runtime, repo, "start", "--share", "./shared.txt")
    assert saved() == [["other.txt", "shared.txt"], []]
    parallel(runtime, repo, "start", "--apart", shared, "--share", "web")
    assert saved() == [["other.txt", "web"], [shared]], "by whichever name it goes"
    parallel(runtime, repo, "start", "--apart", "web/menu.txt")
    assert saved() == [["other.txt", "web"], [shared, "web/menu.txt"]], "what is said of a folder still holds for its other files"
    parallel(runtime, repo, "start", "--share", "web")
    assert saved() == [["other.txt", "web"], [shared]]
    parallel(runtime, repo, "start", "--apart", "web", "--share", "web/menu.txt")
    assert saved() == [["other.txt", "web/menu.txt"], [shared, "web"]], "both words of one command count, each for what it names"
