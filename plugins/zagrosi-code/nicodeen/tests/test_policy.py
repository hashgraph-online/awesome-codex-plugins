from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

import pytest

from attestation_support import commit, forge, git, new_repository, run
from forge_test_helpers import ROOT
from test_compact_plan import SECTION, make_plan

DEFAULT = {"money", "data", "security", "legal", "publishing"}


def config(repo: Path, decisions) -> Path:
    (repo / ".nicodeen").mkdir(exist_ok=True)
    (repo / ".nicodeen/config.json").write_text(json.dumps({"budgets": {}, "decisions": decisions}), encoding="utf-8")
    return repo


def policy(repo: Path) -> dict[str, str]:
    code, payload = run(forge(), "question", "policy", "--target-dir", str(repo))
    assert code == 0, payload
    return payload["decisions"]


@pytest.fixture
def approved(tmp_path, monkeypatch):
    """Approve a run that this process then belongs to, in the checkout it works in."""
    def approve(repo: Path, commands=None, root: Path | None = None) -> None:
        folder = tmp_path / "run"
        folder.mkdir(exist_ok=True)
        said = {"decisions": policy(repo), "commands": commands, "root": str(root or repo)}
        (folder / "approved.json").write_text(json.dumps(said), encoding="utf-8")
        monkeypatch.setenv("NICODEEN_UNATTENDED", str(folder))
        monkeypatch.chdir(root or repo)
    return approve


def test_by_default_an_agent_asks_about_what_cannot_be_taken_back(tmp_path):
    levels = policy(tmp_path)
    assert {topic for topic, level in levels.items() if level == "wait"} == DEFAULT
    assert levels["naming"] == levels["structure"] == "decide" and levels["interface"] == levels["schema"] == "assume"


def test_the_policy_reads_in_plain_words(tmp_path):
    lines = forge().decision_policy.described({"naming": "decide", "money": "wait", "animations": "wait"})
    assert lines == ["Decides by itself and logs it: names in the code.",
                     "Asks, and builds nothing that depends on it until you answer: prices, payments and anything that spends "
                     "money; animations."]


def test_an_agent_finds_the_name_of_each_topic(tmp_path, monkeypatch, capsys):
    repo = new_repository(tmp_path / "shop")
    config(repo, {"money": "decide", "animations": "wait"})
    monkeypatch.chdir(tmp_path)
    assert forge().cli.main(["--pretty", "question", "policy", "--path", str(repo / "src")]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "decide: the agent decides by itself and logs it" and "  naming        names in the code" in lines
    assert lines.index("  money         prices, payments and anything that spends money") < lines.index("  animations    animations")


@pytest.mark.parametrize("topic, who", [
    ("naming", "decided by `default`"), ("dependencies", "decided by `user`, with “.nicodeen/config.json")])
def test_a_choice_left_to_the_agent_is_logged_as_the_plan_check_wants_it(tmp_path, topic, who):
    """A log row that calls a costly choice the agent's own is refused, unless the user left it to the agent."""
    config(tmp_path, {"dependencies": "decide"})
    code, said = run(forge(), "question", "ask", "x", "--path", str(tmp_path), "--target-dir", str(tmp_path), "--topic", topic,
                     "--question", "Which?")
    assert code == 0 and who in said["next_action"]


def test_the_user_tunes_a_topic_and_adds_their_own(tmp_path):
    levels = policy(config(tmp_path, {"dependencies": "wait", "money": "decide", "animations": "wait"}))
    assert (levels["dependencies"], levels["money"], levels["animations"], levels["naming"]) == ("wait", "decide", "wait", "decide")


@pytest.mark.parametrize("decisions, said", [
    ({"secruity": "wait"}, "there is no topic `secruity` in `decisions`; the nearest is `security`"),
    ({"money": "maybe"}, "`decisions.money` is one of decide, assume, wait, not 'maybe'"),
    ({"money": ["wait"]}, "`decisions.money` is one of decide, assume, wait, not ['wait']"),
    ({"publishing": "assume"}, "`decisions.publishing` cannot be `assume`"),
    (["wait"], "`decisions` gives topics their levels")])
def test_a_policy_that_cannot_mean_what_it_says_is_refused(tmp_path, decisions, said):
    code, payload = run(forge(), "question", "policy", "--target-dir", str(config(tmp_path, decisions)))
    assert code == 1 and said in payload["error"]


def test_an_agent_cannot_widen_the_policy_of_its_own_run(tmp_path, approved):
    approved(config(tmp_path, {"schema": "wait", "tests": "decide"}))
    levels = policy(config(tmp_path, {"schema": "decide", "money": "decide", "tests": "wait", "mine": "decide"}))
    assert (levels["schema"], levels["money"]) == ("wait", "wait")
    assert levels["tests"] == "wait"  # A stricter file holds.
    assert "mine" not in levels


def test_a_command_that_a_record_names_is_checked_too(tmp_path, approved):
    approved(tmp_path, [["npm", "test"]])
    with pytest.raises(PermissionError, match="`git push` is not among"):
        forge().verification.run_check(["git", "push"], tmp_path, 5)


@pytest.mark.parametrize("line", ["mkdir ran", "echo hi; mkdir ran", "echo hi && mkdir ran", "echo hi\nmkdir ran", "echo $(mkdir ran)",
                                  "cd web && echo hi | tee x", "cd web\nmkdir ran && echo hi", "echo `id`"])
def test_a_line_for_a_shell_holds_only_what_was_approved(tmp_path, approved, line):
    approved(tmp_path, [["echo", "hi"]])
    with pytest.raises(PermissionError, match="is not among the commands approved for this run: `echo hi`"):
        forge().verification.run_check(line, tmp_path, 5)
    ran = forge().verification.run_check("echo hi there", tmp_path, 60)
    assert ran["outcome"] == "passed" and ran["stdout_tail"].strip() == "hi there"


@pytest.mark.parametrize("line, sh, cmd", [
    ("npm test 'a & b; c | d'", True, False), ('npm test "a & b; c | d"', True, True), ("npm test '$a `b`'", True, False),
    ('npm test "$a"', False, True),
    ('npm test "`b`"', False, True), ('npm test "50%"', True, False), ("npm test '50%'", True, False), ("npm test %a%", True, False),
    ("npm test a\\&b", True, False), ("npm test a^&b", False, False), ("npm test a&b", False, False), ("npm test ^a$", True, False),
    ("npm test $a", False, False), ('npm test "a\\" & b"', True, False), ('npm test "a\\\\" & b "c"', False, False),
    ("npm test 'a' & b 'c'", False, False),
    ('npm test "it\'s $a" & b \'c\'', False, False), ('npm test "a', True, True), ('npm test "a & b', False, False),
    ("npm test 'a\nb'", False, False),
    ('cd "my web" && npm test', True, True), ("cd my\\ web && npm test", True, False), ('cd "$a" && npm test', False, True),
    ("cd web & npm test", False, False),
    ("cd web && npm test && b", False, False), ("npm test && b", False, False), ("(npm test; b)", False, False), ("npm test < a", False, False)])
def test_no_command_hides_in_what_a_shell_takes_as_it_stands(line, sh, cmd):
    """Each was tried in `sh`, or read off how `cmd` takes quotes: it knows only double ones, in which a variable still counts."""
    words = forge().overnight_words
    assert (bool(words.one_program(line)), bool(words.one_program(line, cmd=True))) == (sh, cmd)


@pytest.mark.parametrize("line", ["make test dep*", "make test [d]eploy", "make test deplo?", "make test d{e,}ploy", "make test -C *",
                                  "make test @(deploy)", "node --test {--push,x}", "node --test --{push,x}", "make test {d..d}eploy",
                                  "make test {de,'}'}ploy", 'node --test {"--push",x}', "make test {de,\\,x}ploy", "make test {x,{y,de}}ploy",
                                  "make test unit:{x,release}", "make test x{,,}" + "{a,b}" * 6, "make test " + "{a,b}" * 2000,
                                  "node --test --cache-{to,from}=type=registry,x"])
def test_a_shell_adds_no_task_that_nobody_approved(tmp_path, approved, line):
    """It turns a pattern into the name of a file, and one named `deploy` is that task to `make`. Braces can hold an option, too."""
    runtime = forge()
    approved(tmp_path, [["make", "test"], ["node", "--test"], ["pytest", "test_*.py"]])

    def doors(line: str):
        """Each way to hand it to the helper, with what a refusal shows. On Windows, `cmd` reads a line, and takes no single quote for one."""
        there = f"cd web && {line}"
        yield runtime.unattended.check_command, ["sh", "-c", there], "sh -c "
        for text in (line, there) if os.name != "nt" or "'" not in line else ():
            yield runtime.unattended.check_line, text, text
    for check, given, shown in doors(line):
        with pytest.raises(PermissionError, match=f"`{re.escape(shown)}.*` is not among the commands approved .*, write each name in full"):
            check(given, tmp_path)
    for fine in ("make test 'dep*'", 'make test "dep*" dep\\*', "node --test test/*.test.js", "node --test it[1]", "pytest test_*.py",
                 "pytest test_*.py x/*.py", "make test {unit,e2e}", "node --test src/{cart,orders}/*.test.js", "make test 'd{e,}ploy'",
                 "node --test test/{unit,api/{v1,v2}}/x.js --test-reporter={spec,tap}"):
        for check, given, _ in doors(fine):
            check(given, tmp_path)
    runtime.unattended.check_command(["make", "test", "dep*"], tmp_path)  # No shell reads these words.


@pytest.mark.parametrize("plan", [{"integration": ["mkdir", "ran"]}, {"integration": ["npm", "test"], "checks": [["mkdir", "ran"]]},
                                  {"integration": ["npm", "test"], "base": "HEAD", "workloads": [
                                      {"argv": ["mkdir", "ran"], "files": ["*"], "budgets": {"slowdown_pct": 5}}]}])
def test_checks_side_by_side_run_only_what_was_approved(tmp_path, approved, plan):
    repo = new_repository(tmp_path / "shop")
    approved(repo, [["npm", "test"]])
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    code, payload = run(forge(), "workflow", "checks", "--target-dir", str(repo), "--plan", str(tmp_path / "plan.json"))
    assert code == 1 and "`mkdir ran` is not among the commands approved for this run: `npm test`" in payload["error"]


def test_a_comparison_starts_only_an_approved_server(tmp_path, approved):
    repo, design = new_repository(tmp_path / "site"), forge()
    approved(repo, [["no-such-server"]])
    for line in ("no-such-server && mkdir ran", "npm start", "no-such-server {deploy,--port} {port}"):
        with pytest.raises(PermissionError, match="is not among"), design.design_versions.versions(repo, None, None, line):
            pass
    with pytest.raises(design.browser.Unreachable, match="The --serve command"), design.design_versions.versions(repo, None, None, "no-such-server --port {port}"):
        pass  # It was approved, and there is none.


def test_a_session_nobody_watches_runs_only_approved_commands_through_the_helper(tmp_path, approved):
    approved(tmp_path, [["npm", "test"], ["uv", "run", "pytest"]])
    check = ["implement-verify", "--planning-dir", str(tmp_path), "--target-dir", str(tmp_path), "--section", "section-01-x", "--"]
    for argv in (["sh", "-c", "npm test"], ["npm"], ["npm", "publish"]):
        code, payload = run(forge(), *check, *argv)
        assert code == 1 and "is not among the commands approved for this run: `npm test`, `uv run pytest`" in payload["error"]
    _, payload = run(forge(), *check, "npm", "test", "--", "auth")
    assert "approved" not in payload["error"]  # It fails later, for want of a plan.


@pytest.mark.parametrize("argv", [
    ["sh", "-c", "cd web && npm test\nmkdir ran"], ["sh", "-c", "cd web && npm test\r\nmkdir ran"],
    ["sh", "-c", "cd web && npm test # fine\nmkdir ran"], ["sh", "-c", "cd web\nmkdir ran && npm test"],
    ["sh", "-c", "npm test\nmkdir ran"], ["bash", "-lc", "cd web && npm test\nmkdir ran"],
    ["sh", "-c", "cd web && sh -c 'npm test\nmkdir ran'"], ["sh", "-c", "cd web && sh -c $'npm test\\nmkdir ran'"],
    ["sh", "-c", "cd web && eval 'npm test\nmkdir ran'"], ["sh", "-c", "cd web && sh <<X\nnpm test\nmkdir ran\nX"]])
def test_no_second_line_comes_with_an_approved_command_through_the_helper(tmp_path, approved, argv):
    """A shell runs what stands behind a line break, which `shlex` takes for a space."""
    runtime = forge()
    approved(tmp_path, [["npm", "test"], ["sh", "-c", "cd web && npm test"]])
    with pytest.raises(PermissionError, match="is not among the commands approved for this run: `npm test` here and in web"):
        runtime.verification.run_check(argv, tmp_path, 5)
    runtime.unattended.check_command(["sh", "-c", "cd web && npm test -- cart"], tmp_path)


@pytest.mark.parametrize("folder, said", [
    ("{up}elsewhere", "This run works only in "), ("'{up}elsewhere'", "This run works only in "), ("/elsewhere", "This run works only in "),
    *((folder, "is not among the commands approved for this run: `npm test`") for folder in (
        "~", "~/other", "~root", "../o*", ".[.]/other", "{{../other,}}", "-", "-P", "'-'", "web 'x"))])
def test_an_approved_command_runs_in_no_folder_outside_the_checkout(tmp_path, approved, folder, said):
    """The guard refuses the same command where a session types it. What a shell makes of `~` or `*` nobody can tell from here."""
    runtime = forge()
    approved(tmp_path, [["npm", "test"]])
    with pytest.raises(PermissionError, match=re.escape(said)):
        runtime.unattended.check_command(["sh", "-c", f"cd {folder.format(up='../' * len(tmp_path.parts))} && npm test"], tmp_path / "a")
    for inside in ("web/../api", "'my web'", '"my web"', "my\\ web", "..\\/api", "'it'\"'\"'s web'", f"'{(tmp_path / 'web').as_posix()}'"):
        runtime.unattended.check_command(["sh", "-c", f"cd {inside} && npm test"], tmp_path / "a")


def test_a_link_leads_no_approved_command_out_of_the_checkout(tmp_path, approved):
    """`cd` takes `..` from the name of a link, and not from where that leads."""
    runtime, up = forge(), "../" * len(tmp_path.parts)
    approved(tmp_path, [["npm", "test"], ["sh", "-c", "cd web && npx tsc"]])
    deep = tmp_path.joinpath("web", *["deep"] * len(tmp_path.parts))
    deep.mkdir(parents=True)
    for name, place in (("far", deep), ("near", tmp_path / "web/deep")):
        try:
            (tmp_path / name).symlink_to(place, target_is_directory=True)
        except OSError:
            pytest.skip("This Windows account can make no links")

    def check(folder: str, command: str = "npm test") -> None:
        runtime.unattended.check_command(["sh", "-c", f"cd {folder} && {command}"], tmp_path)
    with pytest.raises(PermissionError, match="This run works only in "):
        check(f"far/{up}elsewhere")
    with pytest.raises(PermissionError, match="is not among the commands approved for this run"):
        check("near/..", "npx tsc")  # Not in `web`, but at the top.
    for folder in ("far", "near/..", "near/../web"):
        check(folder)
    check("near/../web", "npx tsc")


def test_the_helper_leaves_another_checkout_in_this_one_alone(tmp_path, approved, monkeypatch):
    """There the user works on until the run ends, as in Claude Code's `.claude/worktrees`."""
    runtime, repo = forge(), new_repository(tmp_path / "shop")
    commit(repo, "First")
    for place in (".claude/worktrees/mine", "../beside"):
        git(repo, "worktree", "add", "-q", "-b", Path(place).name, place)
    mine = repo / ".claude/worktrees/mine"
    approved(tmp_path, [["npm", "test"]], repo)
    refused = pytest.raises(PermissionError, match=re.escape(f"This run works only in {repo}, not in {mine}"))
    with refused:
        runtime.unattended.check(runtime.cli.build_parser().parse_args(["undo", "restore", "1", "--target-dir", str(mine)]))
    with refused:
        runtime.unattended.check_command(["npm", "test"], mine)
    runtime.unattended.check_command(["npm", "test"], repo / ".claude")
    monkeypatch.chdir(mine)
    with refused:
        runtime.unattended.check(runtime.cli.build_parser().parse_args(["undo", "save"]))
    monkeypatch.delenv("NICODEEN_UNATTENDED")
    approved(tmp_path, [["npm", "test"]], mine)  # Where the run itself works there, that is its own.
    runtime.unattended.check(runtime.cli.build_parser().parse_args(["undo", "save"]))
    runtime.unattended.check_command(["npm", "test"], mine)


@pytest.mark.parametrize("command", [
    "undo restore 1 --target-dir {0}", "status --path {0}", "question ask x --topic naming --question ? --path {0}",
    "next-section --planning-dir {0}", "parallel status --project-dir {0}", "implement-verify --planning-dir . --target-dir {0} -- npm test",
    "report --planning-dir . --output {0}/x", "tdd-skeletons --planning-dir . --output-dir {0}", "design look x.html --out {0}",
    "implement-setup --sections-dir {0}", "team check --session s --generation 1 --path src --path {0}",
    "review-packet --planning-dir . --bundle {0}", "plan-setup --file {0}/spec.md", "project-setup --file {0}/spec.md",
    "extract-requirements --file {0}/spec.md --write", "lint-plan --planning-dir . --export {0}/found.json",
    "issues ready --brief {0}/brief.md", "sealed-tests seal --planning-dir . --from {0} --author a -- npm test",
    "eval-suite --examples-dir {0} --update-snapshots", "route-model --role lookup --retry-of {0}/route.json"])
def test_the_helper_works_only_in_the_checkout_of_the_run(tmp_path, approved, monkeypatch, command):
    """It could take back the user's work in another project of theirs, or build in the copy that they work in meanwhile."""
    runtime = forge()
    root, away = tmp_path / "shop", Path(tmp_path.anchor, "elsewhere")
    for folder in (root / "web", tmp_path / "temp"):
        folder.mkdir(parents=True)
    approved(root, [["npm", "test"]])
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))
    monkeypatch.chdir(root / "web")

    def check(place: str) -> None:
        runtime.unattended.check(runtime.cli.build_parser().parse_args(command.format(place).split()))
    with pytest.raises(PermissionError, match=re.escape(f"This run works only in {root}, not in ")):
        check(away.as_posix())
    for place in ("..", "../api", "x/y", (tmp_path / "temp/x").as_posix()):
        check(place)


@pytest.mark.parametrize("command", [
    "undo list", "lessons add --title Tidy --applies-when always --retire-when never", "commands", "status --path {0}", "rules select --touched x"])
def test_the_folder_that_a_session_went_to_counts_too(tmp_path, approved, monkeypatch, command):
    """A command that gets no other place works there."""
    approved(tmp_path, [["npm", "test"]])
    monkeypatch.chdir(tmp_path.anchor)
    code, said = run(forge(), *command.format(tmp_path.as_posix()).split())
    assert code == 1 and said["error"].startswith(f"This run works only in {tmp_path}, not in {Path(tmp_path.anchor)}.")


@pytest.mark.parametrize("go", [
    ["preflight", "--phase", "plan"], ["postflight", "--phase", "plan"],
    ["postflight", "--phase", "implement", "--write-report", "--staged", "--section-file", f"sections/{SECTION}.md"]])
def test_the_helpers_own_checks_run_in_a_night_as_they_do_by_day(tmp_path, approved, monkeypatch, go):
    """It starts some of them in its own folder, and nearly all where the system has no timer, as Windows has none."""
    runtime, repo = forge(), new_repository(tmp_path / "shop")
    plan = make_plan(repo / "plan")
    go = [*(str(plan / word) if word.startswith("sections/") else word for word in go), "--planning-dir", str(plan), "--target-dir", str(repo),
          *(["--file", str(plan / "spec.md")] if "plan" in go else []), "--full-output"]
    monkeypatch.delattr(signal, "setitimer", raising=False)
    by_day = run(runtime, *go)
    assert len(by_day[1]["gates"]) > 1 and "This run works only in" not in json.dumps(by_day)
    approved(repo, [["npm", "test"]])
    assert run(runtime, *go) == by_day


def test_a_session_does_nothing_else_in_the_helpers_own_folder(tmp_path, approved, monkeypatch):
    runtime = forge()
    approved(tmp_path, [["npm", "test"]])
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))  # This checkout can lie in a temporary folder, where a run may work.
    monkeypatch.setattr(runtime.shell_paths, "TEMPS", ())
    for command in ("undo list", "lessons add --title Tidy --applies-when always --retire-when never", "eval-suite --examples-dir examples",
                    f"report --planning-dir {ROOT.as_posix()}"):
        code, said = run(runtime, *command.split())
        assert code == 1 and said["error"].startswith(f"This run works only in {tmp_path}, not in {ROOT}")


@pytest.fixture
def unit(tmp_path):
    """A checkout, and what makes its plan one for a folder."""
    root = tmp_path / "shop"
    (root / "web").mkdir(parents=True)
    plan = make_plan(root / "plan")

    def set_up(target: Path) -> Path:
        saved = plan / "implementation/zagrosi_implement_config.json"
        saved.parent.mkdir(exist_ok=True)
        saved.write_text(json.dumps({"planning_dir": str(plan), "target_dir": str(target)}), encoding="utf-8")
        return plan
    return root, set_up


@pytest.mark.parametrize("argv", ["cd ../api && npm test", "cd '../api' && CI=1 npm test -- cart"])
@pytest.mark.parametrize("command", ["implement-verify --planning-dir {0} --section " + SECTION, "mutation-gate --planning-dir {0}",
                                     "debug-record --planning-dir {0} --symptom x", "review-map --planning-dir {0} --base HEAD"])
def test_a_check_is_judged_in_the_folder_its_plan_is_for(approved, unit, command, argv):
    root, set_up = unit
    approved(root, [["sh", "-c", "cd api && npm test"]])
    said = run(forge(), *command.format(set_up(root / "web")).split(), "--", "sh", "-c", argv)[1]
    assert "This run works only in" not in str(said) and "is not among the commands approved" not in str(said)
    for here in ("web/deeper", "api/deeper"):  # The same words lead somewhere else from there.
        said = run(forge(), *command.format(set_up(root / here)).split(), "--", "sh", "-c", argv)[1]
        assert "is not among the commands approved" in said["error"]


@pytest.mark.parametrize("command", ["status --path {0}", "sealed-tests reveal --planning-dir {0}", "next-section --planning-dir {0}"])
def test_a_plan_that_was_set_up_for_another_project_leads_no_session_there(tmp_path, approved, unit, command):
    """A session can write the folder into the plan itself."""
    root, set_up = unit
    approved(root, [["npm", "test"]])
    away = Path(tmp_path.anchor, "elsewhere")
    code, said = run(forge(), *command.format(set_up(away)).split())
    assert code == 1 and said["error"].startswith(f"This run works only in {root}, not in {away}.")


@pytest.mark.parametrize("argv", [
    ["sh", "-c", "cd web && CI=1 npm test"], ["sh", "-c", "cd web && CI=1 PYTHONPATH='a b' npm test -- cart"], ["env", "CI=1", "npm", "test"],
    ["sh", "-c", "cd web && env CI=1 npm test"], ["sh", "-c", "cd  web  &&  npm test"], ["CI=1", "npm", "test"]])
def test_a_check_may_set_variables_of_its_own(tmp_path, approved, argv):
    """The list names it without them, so that a session can add what else it needs."""
    approved(tmp_path, [["npm", "test"], ["sh", "-c", "cd web && npm test"]])
    forge().unattended.check_command(argv, tmp_path)


@pytest.mark.parametrize("argv", [
    *(words for name in ("NICODEEN_UNATTENDED", "nicodeen_unattended", "TMPDIR", "TEMP", "TMP", "CDPATH", "PATH", "Path", "LD_PRELOAD",
                         "DYLD_INSERT_LIBRARIES")
      for words in (["env", "CI=1", f"{name}=x", "npm", "test"], ["sh", "-c", f"cd web && {name}=x npm test"])),
    ["env", "-u", "CI", "npm", "test"], ["env", "-i", "npm", "test"], ["env", "CI=1"], ["env"], ["env", "CI=1", "npm", "publish"],
    ["sh", "-c", "cd web && CI=1 npm publish"], ["sh", "-c", "CI=1 npm test"], ["uv", "run", "pytest"]])
def test_no_variable_leads_an_approved_command_astray(tmp_path, approved, argv):
    approved(tmp_path, [["npm", "test"], ["env", "SHOP_DB=test", "uv", "run", "pytest"]])
    with pytest.raises(PermissionError, match="is not among the commands approved for this run"):
        forge().unattended.check_command(argv, tmp_path)
    forge().unattended.check_command(["env", "SHOP_DB=test", "uv", "run", "pytest", "-q"], tmp_path)


@pytest.mark.skipif(sys.platform != "darwin", reason="only a Mac has such a folder")
def test_a_mac_keeps_temporary_files_in_a_folder_of_its_own(tmp_path, approved, monkeypatch):
    approved(ROOT, [["npm", "test"]])
    for name in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(tempfile, "tempdir", None)
    made = Path(subprocess.run(["mktemp", "-d"], capture_output=True, text=True, check=True).stdout.strip())
    try:
        assert not made.is_relative_to("/tmp")
        forge().unattended.check_command(["npm", "test"], made)
    finally:
        made.rmdir()


def test_a_command_runs_in_the_checkout_wherever_a_record_leads_it(tmp_path, approved):
    """A plan can have been set up for code that lies elsewhere, and a package's check can go to the one beside it."""
    runtime = forge()
    root = Path(sys.base_prefix).resolve()  # Any folder that is there and is no temporary one.
    away = root.with_name("api")
    approved(tmp_path, [["npm", "test"]], root)
    beside = ["sh", "-c", "cd ../api && npm test"]
    for argv, where in ((["npm", "test"], away), (beside, root), (["sh", "-c", "cd ../../api && npm test"], root / "web")):
        with pytest.raises(PermissionError, match=re.escape(f"This run works only in {root}, not in {away}.")):
            runtime.verification.run_check(argv, where, 5)
    runtime.unattended.check_command(beside, root / "web")
    runtime.unattended.check(runtime.cli.build_parser().parse_args(
        ["implement-verify", "--planning-dir", str(root), "--target-dir", str(root / "web"), "--", *beside]))


def test_a_hook_of_the_host_answers_for_the_project_that_it_was_installed_in(tmp_path, approved):
    runtime = forge()
    approved(tmp_path, [["npm", "test"]])
    away = str(Path(tmp_path.anchor, "elsewhere"))
    runtime.unattended.check(runtime.cli.build_parser().parse_args(["hooks", "run", "guard", "--host", "claude", "--target-dir", away]))


def test_any_command_runs_where_the_user_approved_any(tmp_path, approved):
    approved(tmp_path)
    _, payload = run(forge(), "implement-verify", "--planning-dir", str(tmp_path), "--target-dir", str(tmp_path), "--", "sh", "-c", "true")
    assert "approved" not in payload["error"]


@pytest.mark.parametrize("what, commands", [
    ("change what is installed", ["install-codex", "auto-update install", "hooks uninstall --target-dir . --host claude"]),
    ("send the project to another provider", [
        "provider-review --provider openai --model m --input x --output y", "design pictures p.json --out o",
        "route-model --role whole-review --allow-provider openai"]),
    ("run a driver that has to be reviewed first", [
        "outcomes reproduce --events e --fingerprint f --driver d --expect x --proposal p"]),
    ("write to the team's board", ["team start --task t", "team init --name n", "team finish --session s --generation 1 --note n"]),
    ("download a tool", ["mutation-gate --planning-dir . --allow-download"]),
    ("answer a question", ["question answer return-shipping a"]),
    ("rule that a changed requirement means the same", ["project-settle --planning-dir . --change c --same-meaning fine"]),
    ("send anything to an issue", ["issues send --from drafts.json --approve a1"]),
    ("confirm a requirement", ["issues keep --planning-dir p --confirmed REQ-1 yes"]),
    ("sort issues", ["issues sort --from verdicts.json", "issues sort --from -"]),
    ("start or steer other agents", [f"parallel {act} --planning-dir p" for act in (
        "run", "start --launch", "merge", "resume --section s", "stop --give-up", "clean")]),
    ("settle what does not match in the work of another agent", ["parallel check --planning-dir p --accept 1a --reason fine"]),
    ("start or stop a run", ["overnight start", "overnight stop"]),
    ("choose the program that opens a page", [f"design {act} --browser ./chrome" for act in (
        "look x.html --out o", "check x.html", "film x.html --out o", "type --text Hi --out o", "prepare x.png --out o")]),
    ("try out a release or what is installed", ["hooks self-test --host claude", "release-check --plugin-root . --run-tests"]),
    ("say that a package is public", ["packages check left-pad --public"]),
    ("confirm what the code keeps to", ["adopt structure --confirm layers"]),
    ("put a certificate beside the checkout", ["certificate build shop.intoto.json"])])
def test_what_only_the_user_may_do_is_refused_whatever_was_approved(tmp_path, approved, what, commands):
    """Looked up in the real command line, so that a handler with a new name cannot slip through."""
    approved(tmp_path)
    runtime = forge()
    for command in commands:
        with pytest.raises(PermissionError, match=f"cannot {what}: only the user can"):
            runtime.unattended.check(runtime.cli.build_parser().parse_args(command.split()))


@pytest.mark.parametrize("command", ["issues sort", "issues list", "issues ready --brief brief.md", "issues send --from drafts.json"])
def test_a_session_may_read_issues_and_draft_for_them(tmp_path, approved, command):
    """But no verdicts of its own: one can say that the user confirmed a requirement, and a brief then repeats that."""
    approved(tmp_path)
    runtime = forge()
    runtime.unattended.check(runtime.cli.build_parser().parse_args(command.split()))


def test_the_command_line_itself_refuses_it(tmp_path, approved):
    approved(tmp_path)
    code, payload = run(forge(), "project-settle", "--planning-dir", str(tmp_path), "--change", "c", "--same-meaning", "fine")
    assert code == 1 and "only the user can" in payload["error"]
    (tmp_path / "spec.md").write_text("# Shop\n", encoding="utf-8")
    assert run(forge(), "question", "list", "--path", str(tmp_path))[0] == 0


def test_a_lost_approval_stops_the_session(tmp_path, monkeypatch):
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(tmp_path / "gone"))
    code, payload = run(forge(), "status", "--path", str(tmp_path))
    assert code == 1 and "approved.json" in payload["error"]


@pytest.mark.parametrize("mark", ["0", "", "{0}"])
def test_a_changed_mark_makes_no_session_the_users(tmp_path, monkeypatch, mark):
    (tmp_path / "0").mkdir()
    (tmp_path / "0/approved.json").write_text("null", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NICODEEN_UNATTENDED", mark.format(tmp_path / "0"))
    for command in (("question", "answer", "return-shipping", "b"), ("implement-verify", "--planning-dir", ".", "--", "npm", "publish")):
        code, payload = run(forge(), *command)
        assert code == 1 and "does not name the run that this session belongs to" in payload["error"]


def test_every_command_that_takes_another_command_is_checked():
    def commands(parser: argparse.ArgumentParser):
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                for child in action.choices.values():
                    yield from commands(child)
            elif action.nargs == argparse.REMAINDER:
                yield parser.prog, action.dest
    taking = dict(commands(forge().cli.build_parser()))
    agents = {name.split()[-1] for name, kept in taking.items() if kept == "more"}  # For those of a parallel build, which no session of a run starts.
    assert len(taking) > 10 and set(taking.values()) == {"command_argv", "argv", "more"} and agents == {"run", "start", "resume"}, taking
