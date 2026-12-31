"""Starting, stopping and killing a real run, whose sessions are a stand-in for the host's program."""
from __future__ import annotations

from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time

import pytest

from attestation_support import commit, forge, git, run
from forge_test_helpers import SCRIPT
from parallel_support import planned_project
from test_headless import wait_until
from test_policy import config
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable
from test_project_ledger import AUTH, BILLING, SECTION, plan_auth, project_repo

HOST = '''
import json, pathlib, sys, time
here, args = pathlib.Path(__file__).parent, sys.argv[1:]
if args[0] in ("auth", "login"):
    print((here / "account").read_text())
    raise SystemExit
prompt = sys.stdin.buffer.read().decode("utf-8")
with (here / "calls").open("a", encoding="utf-8") as calls:
    calls.write(json.dumps([args, prompt]) + "\\n")
print(json.dumps({"type": "system", "subtype": "init", "session_id": "s"}), flush=True)
if (here / "tool").exists():
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": "Bash", "input": {}}]}}))
    print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "ok"}]}}), flush=True)
while (here / "gate").exists():
    time.sleep(.05)
unit = prompt.partition("Build unit ")[2].split()[0]
status = {"version": 1, "mode": "state-first", "final": {"source": "captured", "outcome": "passed"}}
(pathlib.Path("project") / unit / "status.json").write_text(json.dumps(status), encoding="utf-8")
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": f"Commit: feat: build {unit}",
                  "session_id": "s", "total_cost_usd": .5}))
'''
PLAN = '{"loggedIn": true, "authMethod": "claude.ai", "subscriptionType": "max"}'


class House:
    """A project on its own branch, and a host program that builds a unit whenever it is asked to."""

    def __init__(self, tmp_path: Path, monkeypatch):
        self.runtime = forge()
        self.root, self.project = project_repo(tmp_path)
        (self.root / ".gitignore").write_text("*.lock\n", encoding="utf-8")
        (self.root / "package.json").write_text('{"scripts": {"test": "node --test"}}', encoding="utf-8")
        git(self.root, "switch", "-q", "-c", "night")
        commit(self.root, "Start")
        self.hosts = tmp_path / "hosts"
        self.hosts.mkdir()
        (self.hosts / "host.py").write_text(HOST, encoding="utf-8")
        for name in ("claude", "codex"):
            if os.name == "nt":
                (self.hosts / f"{name}.cmd").write_text(f'@"{sys.executable}" "{self.hosts / "host.py"}" %*\n', encoding="utf-8")
            else:
                (self.hosts / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "{self.hosts / "host.py"}" "$@"\n', encoding="utf-8")
                (self.hosts / name).chmod(0o755)
        self.account(PLAN)
        monkeypatch.setenv("PATH", f"{self.hosts}{os.pathsep}{os.environ['PATH']}")
        for name in ("ANTHROPIC_API_KEY", "CODEX_API_KEY", "CODEX_SANDBOX", "SANDBOX_RUNTIME"):
            monkeypatch.delenv(name, raising=False)

    def account(self, said: str) -> None:
        (self.hosts / "account").write_text(said, encoding="utf-8")

    def start(self, *options: str) -> tuple[int, dict]:
        return run(self.runtime, "overnight", "start", "--path", str(self.project), *options)

    def helper(self, *args: str) -> dict:
        """As an agent or a terminal runs it: a process that is over long before the run is."""
        done = subprocess.run([sys.executable, str(SCRIPT), "overnight", args[0], "--path", str(self.project), *args[1:]],
                              capture_output=True, text=True, encoding="utf-8", timeout=180)
        return json.loads(done.stdout)

    def begin(self, *options: str) -> dict:
        said = self.helper("start", *options)
        assert said.get("started"), said
        return said

    def approved(self, *options: str) -> list[str]:
        return [*options, "--approve", self.start(*options)[1]["next_command"].split()[-1]]

    def calls(self) -> list:
        path = self.hosts / "calls"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    @property
    def state(self) -> dict:
        return self.runtime.storage.load_json(self.root / ".git/nicodeen/overnight/run.json")  # Which waits while the runner saves it.

    def over(self) -> bool:
        return wait_until(lambda: self.state["ended"] and self.runtime.unattended.running(self.root) is None, 120)


@pytest.fixture
def house(tmp_path, monkeypatch):
    return House(tmp_path, monkeypatch)


def test_nothing_starts_before_the_user_agrees_to_exactly_what_it_may_do(house):
    code, said = house.start("--until", "07:00")
    assert code == 1 and said["error_code"] == "approval-required" and not house.calls()
    assert said["units_left"] == [AUTH, BILLING] and said["first_step"].startswith(f"plan unit {AUTH}")
    assert said["may"][1] == "run `npm run test`, `npm test`, with any arguments" and "push, release, deploy or publish" in said["never"]
    assert "07:00" in said["ends"][0] and "--max-budget-usd 20" in said["session_command"]
    assert any("cannot install packages" in note for note in said["notes"])
    agreed = said["next_command"].split()[-1]
    code, other = house.start("--until", "07:00", "--allow", "npm install", "--approve", agreed)
    assert code == 1 and "That approval is for something else" in other["error"] and not house.calls()
    assert other["may"][1] == "run `npm install`, `npm run test`, `npm test`, with any arguments"
    assert other["next_command"].split()[-1] != agreed


def test_a_yes_covers_no_other_limit_host_or_way_to_work(house):
    agreed = house.approved("--until", "07:00")
    for more in (["--max-usd", "50"], ["--max-tokens", "1000"], ["--session-usd", "5"], ["--model", "opus"], ["--each", "section"],
                 ["--sandbox"], ["--until", "08:00"], ["--host", "codex"], ["--host", "codex", "--network"]):
        code, said = house.start(*agreed, *more)
        assert code == 1 and "That approval is for something else" in said["error"], (more, said)
    assert not house.calls()


def test_a_yes_to_what_the_plan_pays_for_is_none_to_a_bill(house):
    agreed = house.approved("--max-usd", "2")
    house.account('{"loggedIn": true, "authMethod": "api_key"}')
    code, said = house.start(*agreed)
    assert code == 1 and "That approval is for something else" in said["error"] and not house.calls()
    assert "Every token is billed to your api_key account." in said["notes"]


def test_the_printed_command_means_the_same_wherever_it_is_typed(house, monkeypatch):
    house.account("Logged in using ChatGPT")
    monkeypatch.delenv("CLAUDECODE", raising=False)
    monkeypatch.setenv("CODEX_THREAD_ID", "t")
    printed = house.start("--hours", "1.23456789")[1]["next_command"]
    monkeypatch.delenv("CODEX_THREAD_ID")
    assert " --host codex " in printed and house.start("--host", "codex", "--hours", "1.23456789")[1]["next_command"] == printed
    assert " --hours 1.23456789 " in printed


def test_a_repository_with_a_team_board_is_left_to_the_team(house):
    (house.root / ".nicodeen").mkdir()
    (house.root / ".nicodeen/team.json").write_text("{}", encoding="utf-8")
    commit(house.root, "Join the team")
    code, said = house.start()
    assert code == 1 and "team board, where work is claimed" in said["error"]


def test_what_the_users_own_settings_let_out_of_a_sandbox_is_named(house, tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    for path, sandbox in ((tmp_path / "claude/settings.json", {"excludedCommands": ["docker *"], "enabled": True}),
                          (house.root / ".claude/settings.json", {"network": {"allowedDomains": ["example.com"]}})):
        path.parent.mkdir()
        path.write_text(json.dumps({"sandbox": sandbox, "permissions": {"allow": ["Bash(secret *)"]}}), encoding="utf-8")
    commit(house.root, "Settings")
    notes = " ".join(house.start("--sandbox")[1]["notes"])
    assert "Your own Claude Code settings let more out of the sandbox: `docker *`, example.com." in notes and "secret" not in notes
    assert "out of the sandbox" not in " ".join(house.start()[1]["notes"])


def test_a_run_of_another_version_is_left_to_it(house):
    folder = house.root / ".git/nicodeen/overnight"
    folder.mkdir(parents=True)
    (folder / "run.json").write_text('{"version": 2, "ended": null, "sessions": []}', encoding="utf-8")
    for action in ("start", "stop", "report"):
        code, said = run(forge(), "overnight", action, "--path", str(house.project))
        assert code == 1 and "Another version of nicodeen wrote" in said["error"], said


def test_a_run_goes_on_by_itself_and_tells_what_it_did(house):
    git(house.root, "branch", "-m", "main")
    git(house.root, "branch", "overnight/project")  # The last run's, merged since.
    assert house.start()[1]["may"][0].endswith("commit on overnight/project-2, a new branch from main")
    assert git(house.root, "branch", "--show-current") == "main"
    said = house.begin(*house.approved())
    assert "overnight stop" in said["stop_command"], said
    assert house.over(), house.state
    assert house.state["ended"]["how"] == "complete" and [entry["unit"] for entry in house.state["rounds"]] == [AUTH, BILLING]
    assert git(house.root, "log", "-2", "--format=%s").splitlines() == [f"feat: build {BILLING}", f"feat: build {AUTH}"]
    (args, prompt), _ = house.calls()
    assert args[0] == "-p" and str(house.root / ".git/nicodeen/overnight/settings.json") in args and AUTH in prompt
    report = house.helper("report")
    assert report["run"]["how"] == "complete" and report["cost"]["dollars"] == 1.0 and report["run"]["branch"] == "overnight/project-2"
    code, said = house.start()
    assert code == 1 and "nothing to build now" in said["error"]


def test_a_killed_run_goes_on_with_the_session_that_outlived_it(house):
    gate = house.hosts / "gate"
    gate.touch()
    go = house.approved()
    house.begin(*go)
    assert wait_until(house.calls)
    os.kill(house.state["pid"], signal.SIGTERM)
    assert wait_until(lambda: forge().unattended.running(house.root) is None)
    assert house.helper("report")["run"] | {"state": "cut off", "session_still_works": True} == house.helper("report")["run"]
    deadline = house.state["ends"]
    unit = plan_auth(house.root, house.project)  # A half-written plan already names commands nobody was asked about.
    section = unit / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text(encoding="utf-8") + "\nCommand: `node other.js`\n", encoding="utf-8")
    assert house.start("--hours", "3", *go)[1]["error_code"] == "approval-required"
    house.begin(*go)
    gate.unlink()
    assert house.over() and house.state["ended"]["how"] == "complete"
    assert [entry["how"] for entry in house.state["rounds"]] == ["finished", "finished"] and len(house.calls()) == 2
    assert house.state["ends"] == deadline


def test_a_run_is_stopped_together_with_its_session(house):
    (house.hosts / "gate").touch()
    go = house.approved()
    house.begin(*go)
    assert wait_until(house.calls)
    assert "is going on here already" in house.helper("start", *go)["error"]
    other = house.root / "other"
    other.mkdir()
    (other / "project-manifest.md").write_text("# Other\n", encoding="utf-8")
    code, said = run(forge(), "overnight", "stop", "--path", str(other))
    assert code == 1 and f"The run here builds {house.project}" in said["error"]
    assert house.helper("stop")["stopped"] and house.state["ended"]["how"] == "stopped"
    folder = house.root / ".git/nicodeen/overnight/rounds/0001"
    assert not forge().headless.running(folder) and house.state["rounds"][0]["how"] == "stopped"
    assert house.helper("stop")["next_action"].startswith("nothing to stop")


def test_a_run_in_a_terminal_can_let_its_session_finish(house):
    (house.hosts / "gate").touch()
    process = subprocess.Popen([sys.executable, str(SCRIPT), "overnight", "start", "--path", str(house.project), *house.approved(),
                                "--foreground"], stdout=subprocess.PIPE)
    assert wait_until(house.calls)
    assert not house.helper("stop", "--after-session")["stopped"]
    (house.hosts / "gate").unlink()
    said = json.loads(process.communicate(timeout=120)[0])
    assert said["ended"] == "stopped" and [entry["how"] for entry in house.state["rounds"]] == ["finished"]


def last_night(house) -> None:
    """A run's branch with a commit that the project's main branch does not have."""
    git(house.root, "branch", "-m", "main")
    git(house.root, "switch", "-q", "-c", "overnight/project")
    (house.root / "built.py").write_text("BUILT = True\n", encoding="utf-8")
    commit(house.root, "Last night")
    git(house.root, "switch", "-q", "main")


def changed(house, name: str = "notes.txt") -> None:
    (house.root / name).parent.mkdir(exist_ok=True)
    (house.root / name).write_text("Mine.\n", encoding="utf-8")


@pytest.mark.parametrize("prepare, options, said", [
    (lambda house: last_night(house), (),
     "overnight/project holds work that main does not: go on there with `git switch overnight/project`, or merge it first. If you have "
     "what you want of it, delete it with `git branch -D overnight/project`."),
    (lambda house: (git(house.root, "config", "commit.gpgsign", "true"), git(house.root, "config", "gpg.program", "no-such-program")), (),
     "and Git can commit nothing here: "),
    (lambda house: git(house.root, "switch", "-q", "--detach"), (), "No branch is checked out here"),
    *((lambda house, name=name: changed(house, name), (), "Commit your own changes first, or put them where Git ignores them, since "
       f"sessions commit what they find: {name}") for name in ("notes.txt", "project/src/cart.py")),
    (lambda house: os.environ.update(CODEX_SANDBOX="seatbelt"), (), "itself runs in a sandbox"),
    (lambda house: house.account('{"loggedIn": false}'), (), "run `claude auth login` first"),
    (lambda house: house.account('{"loggedIn": true, "authMethod": "api_key"}'), (),
     "billed to your api_key account: say the most it may use with --max-usd"),
    (lambda house: os.environ.update(ANTHROPIC_API_KEY="set"), (), "billed to ANTHROPIC_API_KEY"),
    *((None, ("--allow", given), f"`{given}` lets sessions run `{reaches}`, which reaches others, and what is published waits for you")
      for given, reaches in (("git push origin night", "git push"), ("gh", "gh pr"), ("npm", "npm publish"), ("npx wrangler", "wrangler"),
                             ("pnpm --filter web", "pnpm publish"), ("yarn workspace web", "yarn publish"), ("cargo +nightly", "cargo publish"),
                             ("npm --prefix web publish", "npm publish"), ("npm exec -- vercel", "vercel"))),
    (None, ("--allow", "git push"), "`git push` reaches others, and what is published waits for you"),
    *((None, ("--allow", given), f"--allow {given}: name the Git command you mean") for given in ("git", "git -C web", "/usr/bin/git")),
    *((None, ("--allow", f"cd {folder} && npm test"), f"--allow cd {folder} && npm test: {folder} is not in ") for folder in (
        "../lib", "/tmp", "web/../..")),
    (lambda house: (os.environ.update(CODEX_API_KEY="set"), house.account("Logged in using ChatGPT")), ("--host", "codex"),
     "billed to CODEX_API_KEY, which Codex prefers to your plan: say the most it may use with --max-tokens"),
    *((None, ("--allow", text), f"--allow {text}: give the plain words a command starts with") for text in (
        "*", "npm run *", "CI=1 npm test", "npm test | tee log", "npm test && npm run lint", "~/bin/check", "$TOOL test")),
    (None, ("--allow=-v",), "--allow -v: give the plain words a command starts with"),
    (None, ("--allow", "npm 'test"), "--allow npm 'test: No closing quotation."),
    (None, ("--until", "late"), "--until takes a time such as 07:00"), (None, ("--hours", "0"), "--hours takes up to 168"),
    (None, ("--network",), "--network opens Codex's sandbox"), (None, ("--host", "codex", "--sandbox"), "--sandbox is Claude Code's"),
    (None, ("--host", "codex", "--allow", "npm test"), "--allow is for Claude Code"),
    (None, ("--host", "codex", "--max-usd", "5"), "use --max-tokens instead")])
def test_what_cannot_go_well_is_refused_before_anything_runs(house, monkeypatch, prepare, options, said):
    monkeypatch.setattr(os, "environ", os.environ.copy() if os.name == "nt" else os.environ)
    for name in ("CODEX_SANDBOX", "ANTHROPIC_API_KEY", "CODEX_API_KEY"):  # Set again by a case, and gone with the test.
        monkeypatch.setenv(name, "")
    if prepare:
        prepare(house)
    code, payload = house.start(*options)
    assert code == 1 and said in payload["error"], payload
    assert not (house.root / ".git/nicodeen/overnight/run.json").exists()


def test_what_the_user_wrote_is_committed_before_the_first_session(house):
    (house.project / AUTH / "notes.md").write_text("Written tonight.", encoding="utf-8")
    hook = house.root / ".git/hooks/commit-msg"
    hook.write_text("#!/bin/sh\necho 'no ticket number' >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    approved = house.approved("--foreground")
    code, said = house.start(*approved)
    assert code == 1 and "Git refuses that here" in said["error"] and "no ticket number" in said["error"] and not house.calls()
    hook.unlink()
    assert house.start(*approved)[0] == 0
    first = git(house.root, "log", "--format=%H %s", "--reverse", "--grep=^docs: keep project as it was").splitlines()[0]
    assert f"project/{AUTH}/notes.md" in git(house.root, "show", "--name-only", "--format=", first.split()[0])


def test_a_night_that_was_merged_squashed_leaves_its_branch_and_takes_another(house):
    last_night(house)
    git(house.root, "merge", "-q", "--squash", "overnight/project")
    commit(house.root, "Last night, squashed")
    assert "commit on overnight/project-2, a new branch from main" in house.start()[1]["may"][0]
    git(house.root, "branch", "-q", "-m", "overnight/project", "overnight")
    assert "commit on overnight-project, a new branch from main" in house.start()[1]["may"][0], "Git takes no branch below another."


@pytest.mark.parametrize("name", ["trunk", "develop", "production"])
def test_a_branch_that_others_build_on_gets_no_commit_of_a_run(house, name):
    git(house.root, "branch", "-m", name)
    git(house.root, "branch", "other")
    assert f"commit on overnight/project, a new branch from {name}" in house.start()[1]["may"][0]


def test_a_project_is_named_as_git_spells_it(house):
    if not (house.root / "PROJECT").exists():
        pytest.skip("this disk tells upper and lower case apart")
    assert forge().overnight_start.place(str(house.root / "PROJECT")) == (house.root, house.project)


def test_a_command_for_a_folder_is_allowed_there(house):
    said = house.start("--allow", "cd web && npm run lint")[1]
    assert "`npm run lint` in web" in said["may"][1] and "There is no folder web here yet, which `npm run lint` in web is for." in said["notes"]
    (house.root / "web").mkdir()
    assert not any("no folder web" in note for note in house.start("--allow", "cd web && npm run lint")[1]["notes"])


def test_the_user_hears_which_commands_can_run_anything(house):
    anything = ["node", "npx", "pnpx", "time", "npm exec", "uv run", "docker compose exec", "docker compose run", "docker compose exec -T web",
                "docker run --rm node:22", "docker run --rm -v .:/w -w /w node:22", "docker compose exec -u root web", "npx -y", "npm exec --",
                "npm exec -w web", "bash -c", "python3.12 -c", "uv run python", "uv run --frozen", "mise exec --", "direnv exec .",
                "nix develop -c", "cross-env CI=1", "docker compose", "yarn run"]
    options = [part for text in (*anything, "cd web && npx", "npm -s run", "npm run", "mise run", "cargo run", "pnpm -r test", "make",
                                 "docker compose run --rm app pytest", "docker build", "docker compose up", "uv run pytest", "npx vitest")
               for part in ("--allow", text)]
    said = [note for note in house.start(*options)[1]["notes"] if note.endswith("can run anything, so allowing it allows everything.")]
    assert [note.split("`")[1] for note in said] == [*anything, "npx"]


def test_a_check_in_a_plan_that_reaches_others_waits_for_the_user_instead_of_stopping_the_start(house):
    unit = plan_auth(house.root, house.project)
    section = unit / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text(encoding="utf-8") + "\nCommand: `terraform validate`\n", encoding="utf-8")
    commit(house.root, "Plan")
    said = house.start()[1]
    assert said["error_code"] == "approval-required" and "terraform" not in said["may"][1]
    assert any("Sessions may not run" in note and "`terraform validate`" in note for note in said["notes"])


def test_a_script_waits_for_the_user_where_one_of_its_commands_would(house):
    """They agree to a list, in which the middle of a script is easy to overlook."""
    unit, shown = plan_auth(house.root, house.project), lambda script: f"`{house.runtime.wording.pretty_command(['sh', '-c', script])}`"
    section = unit / "sections" / f"{SECTION}.md"
    beside, out = ".claude/worktrees/mine", f"{'../' * 40}elsewhere"
    (house.root / ".gitignore").write_text("*.lock\n.claude/worktrees/\n", encoding="utf-8")
    commit(house.root, "Ignore the worktrees")
    git(house.root, "worktree", "add", "-q", "-b", "mine", str(house.root / beside))
    fine = ["sh -c 'npx tsc && node --test | tee log'", "sh -c 'if npx jest; then node lint.js; fi'",
            "sh -c 'cd web && npm test && cd .. && npm run lint'", "sh -c 'npm test && cd \"$X\" && npm run lint'",
            f"sh -c 'npm test && cd {Path(tempfile.gettempdir()).resolve().as_posix()} && npm run lint'"]
    waits = ["sh -c 'npx tsc && terraform apply'", "sh -c 'dropdb shop_test; npm test'",
             "sh -c 'npm run db:reset && npx jest tests/cart.test.ts'", "sh -c 'make deploy && pytest tests/test_smoke.py::test_a'",
             "sh -c 'make test deploy && npx jest test/cart.test.ts'", "sh -c 'docker buildx build --push . && npx jest test/cart.test.ts'",
             "bash -lc 'if npm test; then npx prisma db push --force-reset; fi'", "sh -c 'npm test && psql -c \"DROP TABLE carts\"'",
             "sh -c 'X=$(helm list) npm test'", "timeout 60 sh -c 'cd web && kubectl get pods'",
             "sh -c 'echo \"DROP SCHEMA public CASCADE\" | psql shop && npm test'", "dropdb shop_test", "cd ../api && npm run lint",
             "sh -c 'bash -c \"npm run deploy\"; npm test'", "sh -c 'X=$(npm run db:reset) npm test'",
             f"sh -c 'npm test && cd {out} && npm run lint'", f"sh -c 'npm test; (cd {beside} && npm run lint)'"]
    section.write_text("\n".join([section.read_text(encoding="utf-8"), *(f"Command: `{line}`" for line in fine + waits)]), encoding="utf-8")
    offered, others = house.runtime.overnight_session.commands(house.root, house.project, house.runtime.decision_policy.read(house.root))
    assert [line for line in fine + waits if shlex.split(line) in offered] == fine
    assert [line for line in fine + waits if house.runtime.overnight_words.words(line) in others] == waits
    commit(house.root, "Plan")
    said = house.start("--allow", "sh -c 'dropdb shop_test; npm test'")[1]  # Their own word for it is enough.
    assert said["error_code"] == "approval-required" and shown("dropdb shop_test; npm test") in said["may"][1], said
    note, = (note for note in said["notes"] if note.startswith("Sessions may not run "))
    assert note.startswith(f"Sessions may not run {shown('npx tsc && terraform apply')}, ") and "dropdb shop_test; npm test" not in note
    said = house.start("--allow", "sh -c 'npx tsc && terraform apply'")[1]["error"]
    assert f"{shown('npx tsc && terraform apply')} lets sessions run `terraform`, which reaches others" in said
    assert "give the plain words a command starts with" in house.start("--allow", "sh -c 'dropdb shop; npm test'")[1]["error"]
    assert f"../api is not in {house.root}" in house.start("--allow", "cd ../api && npm run lint")[1]["error"]
    for line, there in (waits[-2], "elsewhere"), (waits[-1], "mine"):
        assert f"{there} is not in {house.root}, and a run works only there." in house.start("--allow", line)[1]["error"]


def test_a_start_asks_git_no_more_often_however_many_checks_a_plan_names(house, monkeypatch):
    """Each question starts a process: some 20 ms, and more on Windows."""
    section, asked, git = plan_auth(house.root, house.project) / "sections" / f"{SECTION}.md", [], house.runtime.storage.git
    monkeypatch.setattr(house.runtime.storage, "git", lambda argv, *args, **options: asked.append(argv) or git(argv, *args, **options))
    said, checks = [], (f"Command: `cd p{name} && npm test`\nCommand: `sh -c 'cd web{name} && npx tsc && cd ../api && npx jest'`"
                        for name in range(40))
    for more in ("", "\n".join(checks)):
        section.write_text(f"{section.read_text(encoding='utf-8')}\n{more}", encoding="utf-8")
        commit(house.root, "Plan")
        asked.clear()
        assert house.start()[1]["error_code"] == "approval-required"
        said.append(len(asked))
    assert said[0] == said[1]


def test_a_unit_that_was_set_up_for_another_folder_is_named_before_the_night(house, tmp_path):
    """Up to 0.10.0, no plan said where it lay when it was set up, so nobody can tell which folder here is meant."""
    saved = plan_auth(house.root, house.project) / "implementation/zagrosi_implement_config.json"
    saved.parent.mkdir(exist_ok=True)
    (house.root / ".gitignore").write_text("*.lock\n.claude/worktrees/\n", encoding="utf-8")
    commit(house.root, "Ignore the worktrees")
    beside = house.root / ".claude/worktrees/mine"  # Where a session set it up whose branch was merged since.
    git(house.root, "worktree", "add", "-q", "-b", "mine", str(beside))
    for target, named in ((tmp_path / "old", True), (house.root, False), (house.root / "web", False), (beside, True), (beside / "web", True)):
        saved.write_text(json.dumps({"target_dir": str(target)}), encoding="utf-8")
        notes = [note for note in house.start()[1]["notes"] if note.startswith(f"{AUTH} was set up for ")]
        assert len(notes) == named and all(f"{target}, and sessions work only in {house.root}. " in note for note in notes)
    code, said = house.start("--allow", "cd .claude/worktrees/mine && npm test")
    assert code == 1 and f".claude/worktrees/mine is not in {house.root}, and a run works only there" in said["error"]


def test_the_user_works_on_where_no_session_changes_anything(house):
    """The guard keeps Claude out of other checkouts in this one, but cannot see where an approved command goes. Codex has only its sandbox."""
    for host, why in (("claude", "a command it may run, such as a formatter, can change what lies in it"),
                      ("codex", "nothing keeps Codex from changing what lies in it")):
        assert (f"Until it ends, work in another copy of the project, outside this folder, since {why}. Ask, answer and stop here, in {house.root}."
                in house.start("--host", host)[1]["notes"])


@BOUND_BY_PERMISSIONS
def test_a_checkout_that_this_user_cannot_enter_stops_no_start(house):
    (house.root / ".gitignore").write_text("*.lock\n.claude/\n", encoding="utf-8")
    commit(house.root, "Ignore the worktrees")
    closed = [house.root / ".claude/locked", house.root / ".claude/worktrees/mine", house.root.parent / "away"]
    for place in (closed[0] / "a", closed[1], closed[2] / "b"):
        git(house.root, "worktree", "add", "-q", "-b", place.name, str(place))
    with unreadable(*closed):
        said = house.start()[1]
    assert "next_command" in said, said
    assert "Git ignores these too, and the run cannot copy them: .claude/locked/ (not readable)." in " ".join(said["notes"])


def test_what_git_ignored_before_the_last_run_has_to_be_settled_before_the_next(house):
    (house.root / ".gitignore").write_text("*.lock\n.env\n", encoding="utf-8")
    commit(house.root, "Ignore")
    (house.root / ".env").write_text("MODE=mine\n", encoding="utf-8")
    assert house.begin(*house.approved()) and house.over()
    (house.project / BILLING / "status.json").unlink()
    (house.root / ".gitignore").write_text("*.lock\n", encoding="utf-8")  # As a session may have left it.
    git(house.root, "commit", "-q", "-a", "-m", "More to do")
    code, said = house.start()
    assert code == 1 and "Git ignored .env before the last run and does not now, so a session would commit that" in said["error"]
    (house.root / ".gitignore").write_text("*.lock\n.env\n", encoding="utf-8")
    commit(house.root, "Ignore it again")
    assert house.start()[1]["error_code"] == "approval-required"


def test_a_run_that_is_over_before_anyone_looks_has_begun(house, monkeypatch):
    agreed = house.approved()
    monkeypatch.setattr(house.runtime.unattended, "LOOK", 100)  # So the first look at its lock waits until it is over.
    code, said = house.start(*agreed)
    assert code == 0 and said["started"] and said["ended"] == house.state["ended"]["how"] == "complete", said
    assert "overnight report" in said["next_command"]


def test_a_start_tells_its_own_run_from_the_last_one(house, monkeypatch):
    agreed = house.approved()
    house.begin(*agreed)
    assert house.over()
    spawn, storage, path = house.runtime.headless.spawn, house.runtime.storage, house.root / ".git/nicodeen/overnight/run.json"

    def ends_the_last(*args):  # As a run first does whose time was up right after the command had looked: the last one was cut off.
        storage.write_json(path, {**house.state, "ended": {**house.state["ended"], "how": "stopped"}})
        return spawn(*args)

    def over_at_once(*_):  # In a container, where every run gets the same pid.
        storage.write_json(path, {**house.state, "started_at": "2026-12-26T00:00:00+00:00"})
        return subprocess.Popen([sys.executable, "-c", ""])
    for begins in (ends_the_last, over_at_once):
        (house.project / BILLING / "status.json").unlink()
        commit(house.root, "More to do")
        monkeypatch.setattr(house.runtime.headless, "spawn", begins)
        said = house.start(*agreed)[1]
        assert said.get("started") and said.get("ended") in (None, "complete"), said
        assert house.over() and house.state["ended"]["how"] == "complete"


def test_a_run_that_never_began_tells_what_it_said(house, monkeypatch):
    agreed, broken = house.approved(), house.hosts / "broken.py"
    broken.write_text("raise SystemExit('no such luck')", encoding="utf-8")
    monkeypatch.setattr(house.runtime.overnight_start, "CLI_PATH", broken)
    code, said = house.start(*agreed)
    assert code == 1 and said["error"] == "The run did not begin: no such luck", said


def test_a_start_with_other_options_ends_the_run_that_was_cut_off(house):
    gate = house.hosts / "gate"
    gate.touch()
    house.begin(*house.approved())
    session = house.root / ".git/nicodeen/overnight/rounds/0001"
    assert wait_until((session / forge().headless.SEEN).is_file)  # Until then its files are its own, though it says nothing.
    os.kill(house.state["pid"], signal.SIGTERM)
    assert wait_until(lambda: forge().unattended.running(house.root) is None)
    other = house.approved("--hours", "2")
    assert "A session of the last run is still at work" in house.helper("start", *other)["error"]
    gate.unlink()
    assert wait_until(lambda: not forge().headless.running(session))
    assert house.begin(*other) and house.over()
    before = json.loads((house.root / ".git/nicodeen/overnight/previous/run.json").read_text(encoding="utf-8"))
    assert before["ended"]["said"] == "another run took its place" and before["rounds"][0]["state"] == "done"
    assert house.state["ended"]["how"] == "complete" and [entry["unit"] for entry in house.state["rounds"]] == [BILLING]


@pytest.mark.usefixtures("house")
@pytest.mark.parametrize("whole", [True, False])
def test_neither_a_run_nor_several_agents_begin_beside_the_other(tmp_path, whole):
    """Two that build one plan would write the same sections."""
    runtime = forge()
    (tmp_path / "second").mkdir()
    repo, project = planned_project(tmp_path / "second")
    git(repo, "switch", "-q", "-c", "night")
    what = ("--project-dir", project) if whole else ("--planning-dir", project / AUTH)
    several = ("parallel", "start", *map(str, what), "--target-dir", str(repo), "--host", "claude")
    folder = runtime.unattended.folder(repo)
    folder.mkdir(parents=True)
    with runtime.storage.file_lock(folder / "run"):
        code, said = run(runtime, *several)
    assert code == 1 and "`overnight stop` ends it" in said["error"] and not (repo.parent / "repo-workers").exists()
    assert run(runtime, *several)[0] == 0
    code, said = run(runtime, "overnight", "start", "--path", str(project))
    assert code == 1 and f"Several agents are building {AUTH} at once: see how the parallel build stands" in said["error"]


def test_a_run_elsewhere_that_builds_this_project_is_named(house):
    there = house.root.parent / "night"
    git(house.root, "worktree", "add", "-q", "-b", "elsewhere", str(there))
    runtime = forge()
    folder = runtime.unattended.folder(there)
    folder.mkdir(parents=True)
    project = (there / "project").resolve()
    (folder / "run.json").write_text(json.dumps({"version": 1, "ended": None, "asked": {"project": "project"}}), encoding="utf-8")
    with runtime.storage.file_lock(folder / "run"):
        assert f"A run is building this project already, in {project}" in house.start()[1]["error"]
        assert f"One builds this project in {project}" in house.helper("stop")["next_action"]
        said = house.helper("report")
        assert said["also_built_in"] == str(project)
        assert f"A run is building it now in {project}: ask there." in runtime.overnight_report._text(said)


@pytest.mark.skipif(os.name == "nt", reason="a shell script stands in for the program that signs")
def test_a_key_that_signs_commits_has_to_stay_open(house):
    signs = house.hosts / "signs"
    signs.write_text("#!/bin/sh\ncat > /dev/null\necho '[GNUPG:] SIG_CREATED ' >&2\nprintf '%s\\n' "
                     "'-----BEGIN PGP SIGNATURE-----' '' 'eA==' '-----END PGP SIGNATURE-----'\n", encoding="utf-8")
    signs.chmod(0o755)
    git(house.root, "config", "commit.gpgsign", "true")
    git(house.root, "config", "gpg.program", str(signs))
    assert "Commits are signed here, so your key has to stay unlocked until it ends." in house.start()[1]["notes"]
    house.begin(*house.approved())
    assert house.over() and "\ngpgsig " in git(house.root, "cat-file", "commit", "HEAD")


def test_a_plan_on_its_own_is_no_run(house):
    unit = house.root / "alone"
    unit.mkdir()
    (unit / "spec.md").write_text("REQ-001: Build it.\n", encoding="utf-8")
    code, said = run(forge(), "overnight", "start", "--path", str(unit))
    assert code == 1 and "is no project: a run builds one unit after another" in said["error"]


def test_the_policy_decides_whether_sessions_may_publish(house):
    config(house.root, {"publishing": "decide", "money": "decide"})
    commit(house.root, "Let it publish")
    _, said = house.start("--allow", "git push")
    assert said["error_code"] == "approval-required" and "`git push`" in said["may"][1]
    assert not any("push, release" in line for line in said["never"])
    assert any("your policy leaves money to the agent" in note for note in said["notes"])


def test_a_changed_policy_needs_the_users_yes_again(house):
    go = house.approved()
    house.begin(*go)
    assert house.over()
    (house.project / BILLING / "status.json").unlink()
    config(house.root, {"security": "decide"})
    commit(house.root, "Again")
    code, said = house.start(*go)
    assert code == 1 and said["changed_since_last_run"] == [
        "sign-in, permissions, secrets and personal data: it decides by itself and logs it"]


def test_a_codex_run_works_in_its_sandbox_and_leaves_the_commit_to_the_run(house):
    house.account("Logged in using ChatGPT")
    _, said = house.start("--host", "codex")
    assert ("run any command in a sandbox, which writes only in this checkout and in temporary folders, and reaches no network"
            in said["may"])
    assert re.search(r"\bcodex(?:\.CMD)?[\"']? exec --json -s workspace-write", said["session_command"])
    asked = {"host": "codex", "project": "project", "each": "unit", "commands": None, "network": False}
    session = forge().overnight_session
    prompt = session.prompt(asked, forge().overnight_units.Step(AUTH, "plan it"), "07:00")
    assert "skills/nicodeen/SKILL.md and follow it" in prompt.replace(os.sep, "/") and "`Commit: `" in prompt
    house.account("Logged in using an API key")
    assert "say the most it may use with --max-tokens" in house.start("--host", "codex")[1]["error"]


def test_the_checks_a_plan_names_are_offered_without_what_they_ran_on(house):
    unit = plan_auth(house.root, house.project)
    section = unit / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text(encoding="utf-8") + "\nCommand: `node --test test/cart.test.js`\nCommand: <test command>\n",
                       encoding="utf-8")
    session = forge().overnight_session
    decisions = forge().decision_policy.read(house.root)
    found = session.commands(house.root, house.project, decisions)
    assert ["node", "--test"] in found[0] and ["npm", "run", "test"] in found[0]
    section.write_text(section.read_text(encoding="utf-8") + "\ntest_command: TODO\n", encoding="utf-8")
    assert session.commands(house.root, house.project, decisions) == found
    section.write_text(section.read_text(encoding="utf-8")
                       + "\nCommand: `cd web && CI=1 npm run test -- cart`\nCommand: cd web && npm run x\nCommand: cd ../api && npm test\n",
                       encoding="utf-8")
    offered, others = session.commands(house.root, house.project, decisions)
    assert ["sh", "-c", "cd web && npm run test"] in offered and ["sh", "-c", "cd web && npm run x"] in offered
    assert others == [*found[1], ["sh", "-c", "cd ../api && npm test"]]  # A run works only in this checkout.


def test_a_check_of_a_unit_in_a_folder_is_offered_for_the_folder_it_leads_to(house, monkeypatch):
    """The plan's checks start in the folder it was set up for, and the user reads names seen from the top."""
    runtime, root, unit = forge(), house.root, plan_auth(house.root, house.project)
    for name in ("web/e2e", "api"):
        (root / name).mkdir(parents=True)
    code, said = run(runtime, "implement-setup", "--sections-dir", str(unit / "sections"), "--target-dir", str(root / "web"), "--flight", "off")
    assert code == 0, said
    leads = {"cd ../api && npm run lint": "api", "cd e2e && CI=1 npm run lint -- cart": "web/e2e", "cd new && npm run lint": "web/new",
             "cd .. && npm run typecheck": "", f"cd {root.as_posix()}/api && npm run build": "api", "cd ../.. && npm run lint": None}
    section, script = unit / "sections" / f"{SECTION}.md", "sh -c 'npx tsc && cd ../api && npm run lint'"
    section.write_text("\n".join([section.read_text(encoding="utf-8"), *(f"Command: `{line}`" for line in (*leads, script))]), encoding="utf-8")
    decisions = runtime.decision_policy.read(root)
    offered, others = runtime.overnight_session.commands(root, house.project, decisions)
    assert shlex.split(script) in offered  # From the top of the checkout, it would lead out.
    assert {runtime.overnight_words.in_folder(argv)[0] for argv in offered} == {"", "api", "web/e2e", "web/new"}
    assert [argv for argv in others if "cd" in argv[-1]] == [["sh", "-c", "cd ../.. && npm run lint"]]
    (house.hosts / "approved.json").write_text(json.dumps({"decisions": decisions, "commands": offered, "root": str(root)}), encoding="utf-8")
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(house.hosts))
    for line in leads:
        argv = ["sh", "-c", line]
        if leads[line] is not None:
            runtime.unattended.check_command(argv, root / "web")
        if leads[line] and root.as_posix() not in line:  # Elsewhere, the same words lead to another folder.
            with pytest.raises(PermissionError, match="is not among the commands approved"):
                runtime.unattended.check_command(argv, root / "api/deeper")


def test_a_check_passes_at_every_door_as_the_plan_has_it(house, monkeypatch):
    """A session types it, or hands it to the helper, as words or as a line for a shell. On Windows, `cmd` reads that line."""
    runtime, root, unit = house.runtime, house.root, plan_auth(house.root, house.project)
    (root / "web").mkdir()
    only_sh = ["go test -run 'TestCart|TestOrder' ./...", "go test -run ^TestCart$ ./...", "npx vitest run -t 'pays $5 & ships; <b>`now`</b>'",
               "cd web && npx mocha -g 'cart|orders' test/{cart,orders}.js", "sh -c 'npx tsc --noEmit && node --test test/*.test.js'"]
    checks = [*only_sh, 'go test -run "^TestCart$" ./...', "npx jest src/{cart,orders}/*.test.ts --coverage", 'cd web && npx eslint "src/a & b.js"',
              'find ./test -name "*.sh" -exec bash -n {} +', 'cd web && timeout 60 find . -name "*.py" -exec ruff check {} +',
              '/usr/bin/find ./test -name "*.sh" -exec shellcheck {} +']
    section = unit / "sections" / f"{SECTION}.md"
    section.write_text("\n".join([section.read_text(encoding="utf-8"), *(f"Command: `{line}`" for line in checks)]), encoding="utf-8")
    decisions = runtime.decision_policy.read(root)
    offered, _ = runtime.overnight_session.commands(root, house.project, decisions)
    (house.hosts / "approved.json").write_text(json.dumps({
        "decisions": decisions, "commands": offered, "outside": [], "root": str(root), "helper": "/x.py", "unsaved": []}), encoding="utf-8")
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(house.hosts))
    monkeypatch.chdir(root)

    def typed(line: str) -> str:
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root), "session_id": "s", "tool_input": {"command": line}}
        return json.dumps(runtime.guardrails.decide(event, root, host="claude"))
    for line in checks:
        assert typed(line) == "null", line
        runtime.unattended.check_command(["sh", "-c", line] if line.startswith("cd ") else shlex.split(line), root)
        if os.name != "nt" or line not in only_sh:
            runtime.unattended.check_line(line, root)
        for more in ("&& node x.js", "; node x.js", "| node x.js", "$(node x.js)", "\nnode x.js"):
            assert "`node x.js` is not among the commands approved" in typed(f"{line} {more}"), (line, more)
            with pytest.raises(PermissionError, match=r"node x\.js\)?` is not among the commands approved"):
                runtime.unattended.check_line(f"{line} {more}", root)
        for more in ("-exec node x.js {} +", "-o -okdir node x.js {} +", "$MORE") if "find" in line else ():
            assert "is not among the commands approved" in typed(f"{line} {more}"), (line, more)
            with pytest.raises(PermissionError, match="is not among the commands approved"):
                runtime.unattended.check_command(["sh", "-c", f"cd . && {line} {more}"], root)


@pytest.mark.parametrize("line, stem", [
    ("pytest tests/test_a.py -q", "pytest"), ("uv run pytest -q tests", "uv run pytest"),
    ("python -m unittest tests.test_a", "python -m unittest"),
    ("./gradlew test --tests CartTest", "./gradlew test"), ("npx tsc --noEmit", "npx tsc"), ("go test ./cart/...", "go test"),
    ("vendor/bin/phpunit tests/CartTest.php", "vendor/bin/phpunit"), ("python manage.py test shop", "python manage.py test"),
    # Without the word that makes them a check, these would allow anything.
    *((line, line) for line in (
        "pnpm --filter @shop/api test", "npm --prefix web/app test", "make -C web/app test", "timeout 60 scripts/test.sh",
        "uv run scripts/check.py", "docker compose -f x.yml run --rm app npm test", "psql -f tests/check.sql",
        "node --import tsx --test-name-pattern=a deploy.js"))])
def test_a_check_is_cut_only_after_the_word_that_makes_it_one(line, stem):
    assert forge().overnight_session._stem(line.split()) == stem.split()


def test_a_check_of_a_part_that_is_named_like_a_task_is_offered(house):
    offered = ["pnpm --filter upload-service test", "yarn workspace release-notes lint", "npx nx run push:test",
               "./gradlew :deploy-tools:check", "make -C seed test", "docker compose exec push-gateway npm test"]
    left = ["pnpm --filter web deploy:test", "npx nx run web:deploy", "./gradlew publish check", "make deploy test",
            "docker compose exec web npm run reset:test", "--filter web"]  # The last names no program.
    section = plan_auth(house.root, house.project) / "sections" / f"{SECTION}.md"
    section.write_text("\n".join([section.read_text(encoding="utf-8"), *(f"Command: `{line}`" for line in (*offered, *left))]), encoding="utf-8")
    runtime = forge()
    allowed, others = runtime.overnight_session.commands(house.root, house.project, runtime.decision_policy.read(house.root))[:2]
    assert [line for line in (*offered, *left) if line.split() in allowed] == offered
    assert [line for line in (*offered, *left) if line.split() in others] == left


def test_scripts_that_reach_others_or_throw_data_away_wait_for_the_user(house):
    scripts = ["test", "build", "typecheck", "dev", "deploy:test", "reset-test-db", "release:check"]
    (house.root / "package.json").write_text(json.dumps({"scripts": dict.fromkeys(scripts, "x")}), encoding="utf-8")
    offered, others = forge().overnight_session.commands(house.root, house.project, forge().decision_policy.read(house.root))
    assert [argv[-1] for argv in offered if argv[:2] == ["npm", "run"]] == ["build", "test", "typecheck"]
    assert [argv[-1] for argv in others] == ["deploy:test", "dev", "release:check", "reset-test-db"]
    commit(house.root, "More scripts")
    notes = " ".join(house.start()[1]["notes"])
    assert "Sessions may not run `npm run deploy:test`, `npm run dev`, " in notes and "add it with --allow" in notes


def test_a_check_of_many_folders_is_named_once():
    commands = [["npm", "test"], *(["sh", "-c", f"cd packages/{name} && npm test"] for name in "abcde"),
                ["sh", "-c", "cd web && npm run lint"]]
    assert forge().unattended.listed(commands) == (
        "`npm test` here and in packages/a, packages/b, packages/c and 2 more folders, `npm run lint` in web")


def test_a_session_gets_its_rules_from_the_run(house):
    runtime = forge()
    asked = {"commands": [["npm", "test"], ["sh", "-c", "cd web && npm run lint"]], "outside": [], "sandbox": False, "host": "claude",
             "decisions": runtime.decision_policy.read(house.root)}
    git(house.root, "worktree", "add", "-q", "-b", "mine", ".claude/worktrees/mine")
    folder, brief = house.root / ".git/nicodeen/overnight", house.project / "requirements.md"
    rules = runtime.overnight_session.rules(asked, house.root, folder, [brief])
    allow, deny = rules["permissions"]["allow"], rules["permissions"]["deny"]
    assert {"Bash(npm test *)", "Bash(npm run lint *)"} <= set(allow) and not any("sh -c" in rule for rule in allow)
    assert f'Bash(python3 "{SCRIPT}" *)' in allow and "Bash(git commit *)" in allow
    assert "Bash(git push *)" in deny and "mcp__*" in deny and rules["disableAllHooks"] is False
    for held in ("/project/requirements.md)", "/.claude/worktrees/mine)", "/.claude/worktrees/mine/**)"):
        assert any(rule.startswith("Edit(//") and rule.endswith(held) for rule in deny), held
    assert rules["hooks"]["PreToolUse"] and "sandbox" not in rules
    asked |= {"commands": None, "outside": [["docker", "compose"]], "sandbox": True}
    sandbox = runtime.overnight_session.rules(asked, house.root, folder, [brief])["sandbox"]
    assert sandbox["allowUnsandboxedCommands"] is False and sandbox["excludedCommands"] == ["docker compose *"]
    assert sandbox["filesystem"]["denyWrite"] == [str(folder)]


def test_a_session_whose_guard_stays_silent_is_ended_at_once(house):
    (house.hosts / "tool").touch()
    (house.hosts / "gate").touch()  # It would go on, and on.
    house.begin(*house.approved())
    assert house.over() and house.state["ended"]["how"] == "error", house.state
    assert "did not call this run's guard" in house.state["ended"]["said"] and len(house.state["rounds"]) == 1
    (house.hosts / "gate").unlink()
    forge().hook_calls.note({}, house.root, "claude", "guard")
    assert not forge().overnight_run.Runner(house.root, house.project, house.root, house.state)._unguarded(
        {"Bash"}, datetime.fromisoformat(house.state["started_at"]))


def test_what_git_cannot_bring_back_is_named_before_the_run_and_after_it(house):
    (house.root / ".gitignore").write_text("*.lock\n/data\n", encoding="utf-8")
    commit(house.root, "Ignore the data")
    (house.root / "data").mkdir()
    (house.root / "data/orders.json").write_text("[1]", encoding="utf-8")
    assert any("Git ignores 1 file that it could not bring back: data/orders.json. " in note for note in house.start()[1]["notes"])
    gate = house.hosts / "gate"
    gate.touch()
    house.begin(*house.approved())
    assert wait_until(house.calls)
    (house.root / "data/orders.json").write_text("[]", encoding="utf-8")
    gate.unlink()
    assert house.over()
    lost, = house.helper("report")["not_in_git"]
    assert (lost["path"], lost["how"]) == ("data/orders.json", "changed") and Path(lost["copy"]).read_text(encoding="utf-8") == "[1]"


@BOUND_BY_PERMISSIONS
def test_what_cannot_be_copied_is_named_and_stops_no_run(house, tmp_path):
    (house.root / ".gitignore").write_text("*.lock\n/data\nsecret.key\n", encoding="utf-8")
    commit(house.root, "Ignore")
    closed = [house.root / "data/shut", house.root / "secret.key"]
    closed[0].mkdir(parents=True)
    closed[1].write_text("k", encoding="utf-8")
    (house.root / "data/kept.json").write_text("[1]", encoding="utf-8")
    (house.root / "data/link").symlink_to(tmp_path)
    modes = [path.stat().st_mode for path in closed]
    for path in closed:
        path.chmod(0)
    try:
        notes = " ".join(house.start()[1]["notes"])
        assert all(said in notes for said in ("data/link (a link)", "data/shut/ (not readable)", "secret.key (not readable)"))
        house.begin(*house.approved())
        assert house.over() and house.state["ended"]["how"] == "complete"
        assert set(house.state["unsaved"]["taken"]) == {"data/kept.json"}
        assert set(house.helper("report")["not_copied"]) == {"data/link", "data/shut/", "secret.key"}
    finally:
        for path, mode in zip(closed, modes, strict=True):
            path.chmod(mode)


def test_the_time_a_run_ends_is_the_next_one_on_the_clock():
    until, now = forge().overnight_start._until, time.time()
    assert all(now < until(f"{hour:02}:30").timestamp() <= now + 25 * 3600 for hour in range(24))


def test_a_yes_to_a_run_until_seven_is_for_that_morning(house, monkeypatch):
    runtime, monday = forge(), datetime(2032, 3, 1, 7)
    codes = []
    for day in (monday, monday, monday + timedelta(days=1)):
        monkeypatch.setattr(runtime.overnight_start, "_until", lambda given, day=day: day)
        said = run(runtime, "overnight", "start", "--path", str(house.project), "--until", "07:00")[1]
        codes.append(said["next_command"].split()[-1])
    assert codes[0] == codes[1] != codes[2]
