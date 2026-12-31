"""A trusted plan's checks run in copies and count again for an hour; its integration command runs every time."""
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from forge_test_helpers import SCRIPT, git_out, install_editable, load_zagrosi_module, run_raw, write_program
from test_project_commands import BOUND_BY_PERMISSIONS, closed_places, unreadable
from test_verification_symlinks import symlink
from test_workflow_brief import commit, shop as shop, workflow, write

PASS = [sys.executable, "-c", "pass"]
ORDERS = [sys.executable, "-c", "import src.orders"]
MEASURE = [sys.executable, "-c", """print('{"workload": "x", "result": 1, "queries": 0}')"""]


@pytest.fixture
def check(shop):
    """Write a check plan outside the project and run it."""
    def run(*argv, status=0, **plan):
        path = shop.parent / f"{shop.name}.json"
        path.write_text(json.dumps({"integration": PASS} | plan))
        return workflow(shop, "checks", "--plan", str(path), *argv, status=status)
    return run


def test_a_pass_counts_again_for_the_same_inputs_and_integration_always_runs(shop, check):
    runs = shop.parent / f"{shop.name}.runs"
    plan = {"checks": [ORDERS, ORDERS, [sys.executable, "-c", "import src.forms"]], "environment": "locked",
            "integration": [sys.executable, "-c", f"open({str(runs)!r}, 'a').write('x')"]}

    def reused(**changes):
        return [row["reused"] for row in check(**plan | changes)["checks"]]

    assert reused() == [False, False]  # The same command twice runs once.
    assert reused() == [True, True]
    (shop / "ui.py").write_text("# edited\n")
    assert reused() == [False, False]
    assert reused(environment="new-lock") == [False, False]
    del plan["environment"]
    assert reused() == [False, False]
    assert runs.read_text() == "xxxxx"


def test_a_failed_command_is_named_with_its_reason_and_last_words(shop, check):
    said = "print('sizes differ'); print('API_' + 'KEY=' + 'x9' * 12); raise SystemExit(3)"
    bad = [sys.executable, "-c", said]
    report = check(checks=[ORDERS, bad, ["no-such-tool-z9"]], status=1)
    passed, failed, missing = report["checks"]
    assert (passed["argv"], failed["argv"]) == (ORDERS, bad) and "why" not in passed
    assert failed["exit"] == 3 and "sizes differ" in failed["output"] and "x9x9" not in str(report)
    assert "missing" in missing["why"] and report["integration"]["exit"] == 0
    report = check(checks=[ORDERS], integration=bad, status=1)
    assert report["integration"]["exit"] == 3 and "sizes differ" in report["integration"]["output"]
    page = run_raw("--pretty", "workflow", "checks", "--target-dir", str(shop), "--plan", str(shop.parent / f"{shop.name}.json")).stdout
    assert "Integration failed, exit code 3" in page and "sizes differ" in page
    ended = load_zagrosi_module().workflow_checks._ended(
        ("slow",), {"returncode": 124, "timed_out": True, "seconds": 5, "stdout": "", "stderr": ""}, 5, shop)
    assert "5 s" in ended["why"] and "--timeout" in ended["why"]


def test_a_run_that_says_it_ran_no_tests_is_no_pass(shop, check):
    idle = [sys.executable, "-c", "print('running 0 tests\\n\\ntest result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 9 filtered out; finished in 0.00s')"]
    for plan in ({"checks": [idle], "environment": "locked"}, {"integration": idle}):
        for _ in range(2):  # Nor is it kept as one.
            report = check(**plan, status=1)
            row, = [row for row in [*report["checks"], report["integration"]] if "why" in row]
            assert (row["exit"], row["why"], row.get("reused", False)) == (0, "the check ran no tests", False) and "9 filtered out" in row["output"]


def test_the_tests_that_a_run_skipped_are_told_also_for_a_kept_pass(shop, check):
    two, one = ([sys.executable, "-c", f"print('4 passed, {number} skipped in 0.01s')"] for number in (2, 1))
    plan = {"checks": [two, ORDERS], "environment": "locked", "integration": one}
    for reused in (False, True):
        report = check(**plan)
        assert [(row.get("skipped"), row["reused"]) for row in report["checks"]] == [(2, reused), (None, reused)] and report["integration"]["skipped"] == 1
    page = run_raw("--pretty", "workflow", "checks", "--target-dir", str(shop), "--plan", str(shop.parent / f"{shop.name}.json")).stdout
    assert "Every check passed. 3 tests skipped." in page and "Check passed in the last hour with 2 tests skipped" in page


def test_a_folder_of_the_project_is_no_place_to_run_from(shop):
    path = shop.parent / f"{shop.name}.json"
    path.write_text(json.dumps({"integration": PASS}))
    report = workflow(shop / "src", "checks", "--plan", str(path), status=1)
    assert f"--target-dir {shop.resolve()}" in report["error"] and "integration" not in report
    if (shouted := shop.parent / shop.name.upper()).exists():  # A Mac or Windows opens the project by this name too.
        assert workflow(shouted, "checks", "--plan", str(path))["success"]


def test_a_command_that_changes_the_project_cannot_turn_it_green(shop, check):
    report = check(checks=[ORDERS], integration=[sys.executable, "-c", "open('ui.py', 'a').write('#')"], status=1)
    assert report["integration"]["exit"] == 0 and not report["current"] and "ui.py" in report["error"]


@pytest.mark.parametrize("on_path", [False, True])
def test_a_tool_installed_in_the_project_never_vouches_for_a_later_run(shop, check, monkeypatch, on_path):
    """`.venv/bin/python` links to a shared Python, whose content says nothing about the packages beside the link."""
    tool, package = shop / ".venv/bin/python", shop / ".venv/package.py"
    tool.parent.mkdir(parents=True)
    symlink(tool, os.path.realpath(sys.executable), directory=False)
    (shop / ".gitignore").write_text(".venv\n")
    package.write_text("works = True\n")
    if on_path:
        monkeypatch.setenv("PATH", f"{tool.parent}{os.pathsep}{os.environ['PATH']}")
    plan = {"checks": [["python" if on_path else str(tool), "-c", f"exec(open({str(package)!r}).read()); assert works"]], "environment": "locked"}
    assert check(**plan)["success"]
    package.write_text("works = False\n")
    assert check(**plan, status=1)["checks"][0]["exit"] == 1


def test_a_copy_has_the_packages_that_the_project_installed(shop, check):
    package = shop / "web/node_modules/tiny/index.js"
    package.parent.mkdir(parents=True)
    package.write_text("ok")
    (shop / "web/package.json").write_text("{}")
    (shop / ".gitignore").write_text("node_modules\n")
    uses = "assert open('web/node_modules/tiny/index.js').read() == 'ok'"
    plan = {"checks": [[sys.executable, "-c", uses]], "environment": "locked"}
    commit(shop)
    (shop / "ui.py").write_text("# edited\n")
    workload = {"files": ["ui.py"], "argv": [sys.executable, "-c", uses + """; print('{"workload": "x", "result": 1, "queries": 0}')"""], "budgets": {"queries": 1}}
    assert check(**plan, base="HEAD", workloads=[workload])["success"]
    package.write_text("broken")  # As an install does, without a change to any file that Git knows.
    assert check(**plan, status=1)["checks"][0]["exit"] == 1


def test_a_check_runs_the_copy_of_a_package_that_is_installed_from_the_project(shop, check):
    (shop / "libs/cart").mkdir(parents=True)
    (shop / "libs/cart/__init__.py").write_text("")
    (shop / ".gitignore").write_text(".venv\n")
    python, _ = install_editable(shop, "libs/cart")
    leaves = [python, "-c", "import cart, pathlib; pathlib.Path(cart.__file__).with_name('made').touch()"]
    assert check(checks=[leaves])["success"] and not (shop / "libs/cart/made").exists()


@pytest.mark.parametrize("known, name", [("VIRTUAL_ENV", "lib/python3/site-packages/_shop.pth"), ("CONDA_PREFIX", "Lib/site-packages/shop.egg-link"),
                                         ("PATH", "lib/python3/site-packages/__editable___shop_finder.py"),
                                         (".venv", "lib/python3/site-packages/shop-1.dist-info/direct_url.json"), (".", "lib/python3/site-packages/_shop.pth")])
def test_a_check_that_installs_the_project_is_no_pass(shop, check, monkeypatch, tmp_path_factory, known, name):
    """As `uv run --active` and `pip install -e .` do. The environment then leads to a copy that is gone."""
    place = (shop / known).resolve() if known.startswith(".") else tmp_path_factory.mktemp("env")
    write(place, {name: str(shop), "pyvenv.cfg": ""})
    (place / name).with_name("0.pth").mkdir()  # What can't be read hides nothing.
    (shop / ".git/info/exclude").write_text(".venv\nlib\npyvenv.cfg\n")
    if known == "PATH":
        write_program(place / "bin", "python3", "")
    if not known.startswith("."):
        monkeypatch.setenv(known, os.pathsep.join([str(place / "bin"), os.environ["PATH"]]) if known == "PATH" else str(place))
    assert check(checks=[ORDERS])["success"]
    report = check(checks=[[sys.executable, "-c", "import os, sys; open(sys.argv[1], 'w').write(os.getcwd())", str(place / name)]], status=1)
    row, = report["checks"]
    assert row["exit"] == 0 and row["why"].startswith(f"it installed a copy, which is gone now, into {place}; install the project there again"), report


@pytest.mark.skipif(os.name != "posix", reason="POSIX signals")
def test_a_stop_ends_every_check_and_removes_the_copies(shop):
    begun, temporary = shop.parent / f"{shop.name}-begun", shop.parent / f"{shop.name}-tmp"
    begun.mkdir()
    temporary.mkdir()
    wait = "import os, pathlib, sys, time; pathlib.Path(sys.argv[1], str(os.getpid())).touch(); time.sleep(40)"
    first, second, last = ([sys.executable, "-c", wait, str(begun), name] for name in ("first", "second", "last"))
    plan = shop.parent / f"{shop.name}.json"
    plan.write_text(json.dumps({"checks": [first, second], "integration": last}))
    helper = subprocess.Popen([sys.executable, str(SCRIPT), "workflow", "checks", "--target-dir", str(shop), "--plan", str(plan)],
                              env={**os.environ, "TMPDIR": str(temporary)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 30
        while len(list(begun.iterdir())) < 2:
            assert helper.poll() is None and time.monotonic() < deadline
            time.sleep(.05)
        helper.send_signal(signal.SIGTERM)
        assert helper.wait(timeout=20) == 143
    finally:
        if helper.poll() is None:
            helper.kill()
    checks = [int(path.name) for path in begun.iterdir()]
    assert len(checks) == 2  # The integration command never began.
    for process in checks:
        with pytest.raises(ProcessLookupError):
            os.kill(process, 0)
    assert not list(temporary.iterdir())


@pytest.mark.parametrize("plan,said", [
    ({"check": [ORDERS]}, "'check'"),
    ({"base": "main", "workloads": [{"files": ["*"], "argv": PASS, "budgets": {"query": 1}}]}, "'query'"),
    ({"base": "main", "workloads": [{"files": ["*"], "argv": PASS, "budgets": {"queries": None}}]}, "budgets"),
    ({"base": "main", "workloads": [{"file": ["*"], "argv": PASS, "budgets": {"queries": 1}}]}, "'file'"),
    ({"workloads": [{"files": ["*"], "argv": PASS, "budgets": {"queries": 1}}]}, "base"),
    ({"environment": " "}, "environment"),
])
def test_a_plan_that_would_leave_something_out_is_refused(check, plan, said):
    report = check(**plan, status=1)
    assert said in report["error"] and "integration" not in report


def test_a_workload_that_did_not_run_says_why(shop, check):
    workload = {"files": ["src/orders.py"], "argv": PASS, "budgets": {"queries": 1}}
    row, = check(base="main", workloads=[workload])["workloads"]
    assert row["status"] == "skipped" and "main" in row["why"]
    (shop / "src/orders.py").write_text("# changed")
    nothing, broken = check(base="main", workloads=[workload | {"files": ["src/*.py", "src/ordrs.py"]}, workload], status=1)["workloads"]
    assert "src/ordrs.py" in nothing["why"] and "src/*" not in nothing["why"]
    assert broken["status"] == "error" and broken["argv"] == PASS and "must emit JSON" in broken["why"]
    failing = [sys.executable, "-c", "raise SystemExit('no such table: orders')"]
    row, = check(base="main", workloads=[workload | {"argv": failing}], status=1)["workloads"]
    assert (row["status"], row["why"], row["output"]) == ("error", "exit code 1", "no such table: orders")
    page = run_raw("--pretty", "workflow", "checks", "--target-dir", str(shop), "--plan", str(shop.parent / f"{shop.name}.json")).stdout
    assert "Workload error, exit code 1" in page and "  no such table: orders" in page


def test_the_files_of_a_workload_match_as_rules_do(shop, check):
    """`**` spans folders, a folder stands for all in it, and a bracket is part of a name."""
    write(shop, {"app/[id]/page.tsx": "", "src/deep/er/x.py": ""})
    commit(shop)
    write(shop, {"app/[id]/page.tsx": "// changed", "src/orders.py": "# changed", "src/deep/er/x.py": "# changed"})
    globs = ["src/**/*.py", "src/*.py", "src", "app/[id]/page.tsx", "**/page.tsx", "src/forms.py", "src/*/x.py"]
    rows = check(base="HEAD", workloads=[{"files": [glob], "argv": MEASURE, "budgets": {"queries": 1}} for glob in globs], status=1)["workloads"]
    assert [row["status"] for row in rows] == ["passed"] * 5 + ["skipped", "error"]
    assert rows[5]["why"] == "nothing differs from HEAD in 1 matching file" and "src/*/x.py" in rows[6]["why"]


def test_a_workload_runs_for_a_link_among_its_files_and_for_what_the_link_leads_to(shop, check):
    write(shop, {"old.json": "1", "new.json": "1", "rates.json": "1", "shared/deep/x.py": "", "v1/tax.py": "", "v2/tax.py": ""})
    symlink(shop / "src/prices.json", "../old.json", directory=False)
    symlink(shop / "src/shared", "../shared")
    symlink(shop / "shared/rates.json", "../rates.json", directory=False)
    symlink(shop / "latest", "v1")
    symlink(shop / "src/tax.py", "../latest/tax.py", directory=False)
    commit(shop)
    workloads = [{"files": [glob], "argv": MEASURE, "budgets": {"queries": 1}} for glob in ("src/**", "src/*.json", "src/shared", "src/tax.py")]

    def ran():
        rows = check(base="HEAD", workloads=workloads)["workloads"]
        git_out(shop, "checkout", "-q", ".")
        return [row["files"][0] for row in rows if row["status"] == "passed"]

    (shop / "new.json").write_text("2")
    assert ran() == []
    (shop / "old.json").write_text("2")
    assert ran() == ["src/**", "src/*.json"]
    (shop / "shared/deep/x.py").write_text("# changed")
    assert ran() == ["src/**", "src/shared"]
    (shop / "src/prices.json").unlink()
    symlink(shop / "src/prices.json", "../new.json", directory=False)
    assert ran() == ["src/**", "src/*.json"]
    (shop / "rates.json").write_text("2")
    assert ran() == ["src/**", "src/shared"]
    (shop / "latest").unlink()
    symlink(shop / "latest", "v2")
    assert ran() == ["src/**", "src/tax.py"]


def test_a_workload_compares_memory_time_queries_and_network(shop, check):
    measure = [sys.executable, "-c", """import json
from pathlib import Path
changed = Path("src/orders.py").read_text().startswith("#")
print(json.dumps(dict(workload="orders", result=2, queries=1, network_calls=0, elapsed_ms=100, memory_bytes=200 if changed else 100)))"""]
    limits = {"queries": 1, "network_calls": 0, "slowdown_pct": 5, "memory_bytes": 150}
    (shop / "src/orders.py").write_text("# changed")
    row, = check(base="HEAD", workloads=[{"files": ["src/*.py"], "argv": measure, "budgets": limits}], status=1)["workloads"]
    assert row["timing"]["status"] == "passed" and row["status"] == "regression"
    assert (row["counters"]["memory_bytes"]["before"], row["counters"]["memory_bytes"]["after"]) == (100, 200)
    row, = check(base="HEAD", workloads=[{"files": ["src/*.py"], "argv": measure, "budgets": limits | {"memory_bytes": 200}}])["workloads"]
    assert row["status"] == "passed"


def test_reuse_never_crosses_a_changed_environment(check, monkeypatch):
    plan = {"environment": "python3", "checks": [[sys.executable, "-c", "import os; assert os.environ.get('TRIAL_MODE') == 'one'"]]}
    monkeypatch.setenv("TRIAL_MODE", "one")
    assert check(**plan)["success"]
    monkeypatch.setenv("TRIAL_MODE", "two")
    assert not check(**plan, status=1)["checks"][0]["reused"]


def test_only_a_readable_record_of_the_last_hour_vouches_for_a_check(shop, check):
    def reused(*argv):
        return check(*argv, checks=[ORDERS], environment="locked")["checks"][0]["reused"]

    assert not reused() and reused() and not reused("--timeout", "30")
    record = shop / ".git/nicodeen/checks.json"
    kept = json.loads(record.read_text())
    assert "locked" not in record.read_text() and "orders" not in record.read_text()
    lately = load_zagrosi_module().workflow_checks._passed_lately
    assert lately(record) == kept
    for row in (*([at, 0] for at in (time.time() - 3700, time.time() + 3700, 10**400, True, "now")), time.time(), [time.time()], [time.time(), "2"]):
        record.write_text(json.dumps(dict.fromkeys(kept, row)))
        assert not lately(record)
    record.write_text("{")
    assert not reused() and reused()


def test_a_check_can_ask_git_and_changes_nothing_that_the_project_holds(shop, check):
    write(shop, {"tools/lint.py": """import subprocess, sys
def git(*words):
    return subprocess.run(["git", *words], check=True, capture_output=True, text=True).stdout
names = {"all": ["ls-files"], "changed": ["diff", "--name-only", "HEAD"], "staged": ["diff", "--name-only", "--cached", "main"]}[sys.argv[1]]
sys.exit(any("wrong" in open(name).read() for name in git(*names).split() if name.endswith(".py") and "tools" not in name))""",
                 "tools/spoil.py": """import subprocess
for words in (["add", "-A"], ["commit", "-qm", "x"], ["tag", "made"], ["branch", "-D", "other"], ["gc", "-q", "--prune=now"]):
    subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.org", *words], check=True)
assert not subprocess.run(["git", "remote"], capture_output=True).stdout"""})
    commit(shop)
    git_out(shop, "branch", "other")
    git_out(shop, "remote", "add", "origin", "https://example.org/shop.git")
    asks = {name: [sys.executable, "tools/lint.py", name] for name in ("all", "changed", "staged")}

    def fail(*names):
        rows = check(checks=[*asks.values()], environment="locked", status=1 if names else 0)["checks"]
        return [row["argv"][-1] for row in rows if row["exit"]] == [*names]

    assert fail()
    (shop / "src/orders.py").write_text("wrong = 1")
    assert fail("all", "changed")
    git_out(shop, "add", "-A")  # The files are the same, and Git answers otherwise.
    assert fail("all", "changed", "staged")

    def held():
        return [git_out(shop, *words) for words in (["for-each-ref"], ["status", "--porcelain=v2", "--branch"], ["config", "--local", "--list"], ["count-objects", "-v"])]

    before = held()
    assert check(checks=[[sys.executable, "tools/spoil.py"]])["success"] and held() == before


ANSWERS = """import json, subprocess, sys
asks = ["branch --show-current", "rev-parse HEAD", "diff-files --name-only", "diff --stat", "diff --check other", "diff --name-only origin/main", "log --format=%s -2"]
said = [subprocess.run(["git", *ask.split()], capture_output=True, text=True).stdout for ask in asks]
print(json.dumps(said))
sys.exit(sys.argv[1:] not in ([], [json.dumps(said)]))"""


def test_git_answers_in_a_copy_as_in_the_project(shop, check):
    """By the project's settings: this file system marks files as executable that are none, and a tab in front is an error here."""
    git_out(shop, "branch", "other")
    git_out(shop, "update-ref", "refs/remotes/origin/main", "HEAD")
    write(shop, {"src/orders.py": "if 1:\n\tpass\n"})
    commit(shop)
    (shop / "ui.py").write_text("# edited\n")
    (shop / "src/forms.py").chmod(0o755)
    git_out(shop, "config", "core.filemode", "false")
    git_out(shop, "config", "core.whitespace", "tab-in-indent")
    ask = [sys.executable, "-c", ANSWERS]
    for place in ("main", "--detach", "other~0"):  # A branch, no branch where one stands, and no branch at another commit.
        git_out(shop, "checkout", "-q", place)
        here = subprocess.run(ask, cwd=shop, capture_output=True, text=True, check=True).stdout.strip()
        branch, _, differs, stat, spaces, pushed, _ = json.loads(here)
        assert (branch, differs, stat.count("|"), "tab in indent" in spaces, pushed) == (
            ("main\n", "ui.py\n", 1, True, "src/orders.py\nui.py\n") if place == "main" else ("", "ui.py\n", 1, place == "--detach", pushed))
        assert check(checks=[[*ask, here]])["success"], place


def test_a_pass_counts_again_only_while_git_would_answer_the_same(shop, check):
    def reused():
        return check(checks=[ORDERS], environment="locked")["checks"][0]["reused"]

    assert [reused(), reused()] == [False, True]
    for words in (["tag", "v1"], ["config", "core.whitespace", "tab-in-indent"], ["checkout", "-q", "--detach"]):
        git_out(shop, *words)
        assert not reused(), words


@pytest.fixture
def home(tmp_path_factory, monkeypatch):
    """A home folder whose settings for Git reach every command, also one that a check starts."""
    folder = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(folder))
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    return folder


def test_the_users_own_settings_for_git_stop_no_check_and_change_no_copy(shop, check, home):
    write(home, {"hooks/pre-commit": f"#!/bin/sh\necho > '{(home / 'ran').as_posix()}'\n", "template/made": "", ".gitconfig": f"""[core]
    hooksPath = {(home / "hooks").as_posix()}
    fsmonitor = false-monitor
[init]
    templateDir = {(home / "template").as_posix()}
[clone]
    defaultRemoteName = up
    rejectShallow = true
[protocol "file"]
    allow = never
"""})
    (home / "hooks/pre-commit").chmod(0o755)
    (shop / ".git/shallow").write_text(git_out(shop, "rev-parse", "HEAD") + "\n", newline="\n")
    uses = """import os, subprocess
def git(*words):
    return subprocess.run(["git", *words], check=True, capture_output=True, text=True).stdout.strip()
assert (git("config", "core.fsmonitor"), git("remote"), os.path.exists(".git/made")) == ("false", "", False)
git("-c", "user.name=T", "-c", "user.email=t@example.org", "commit", "-q", "--allow-empty", "-m", "x")"""
    report = check(checks=[[sys.executable, "-c", uses]])
    assert report["success"] and not (home / "ran").exists(), report


def test_a_check_may_make_hooks_and_a_commit_of_what_is_staged(shop, check, home):
    """As `pre-commit install` does, which refuses where a setting names a folder for hooks, and `pre-commit run`, also in a shallow clone."""
    (shop / ".git/shallow").write_text(git_out(shop, "rev-parse", "HEAD") + "\n", newline="\n")
    write(shop, {"new.py": "staged = 1\n"})
    git_out(shop, "add", "-A")
    commits, folder = check(checks=[["git", "write-tree"], ["git", "config", "core.hooksPath"]], status=1)["checks"]
    assert "why" not in commits and folder["exit"] == 1 and not folder["output"], (commits, folder)


@pytest.mark.parametrize("worktree", [False, True], ids=["clone", "worktree"])
def test_a_check_finds_the_commits_that_a_shallow_clone_has(shop, tmp_path_factory, worktree):
    """Also in a worktree of it, whose own folder in Git does not tell where they end. Once there are more, an earlier pass no longer counts."""
    write(shop, {"more.py": ""})
    commit(shop)
    root = tmp_path_factory.mktemp("clones") / "part"
    git_out(shop, "clone", "-q", "--depth", "1", shop.as_uri(), str(root))
    if worktree:
        git_out(root, "worktree", "add", "-q", str(root := root.with_name("tree")))
    one = "import subprocess, sys; sys.exit(len(subprocess.run(['git', 'log', '--format=%h'], capture_output=True, text=True).stdout.split()) != 1)"
    plan = root.with_name("plan.json")
    plan.write_text(json.dumps({"integration": PASS, "checks": [[sys.executable, "-c", one]], "environment": "locked"}))
    assert workflow(root, "checks", "--plan", str(plan))["success"]
    git_out(root, "fetch", "-q", "--unshallow")
    assert workflow(root, "checks", "--plan", str(plan), status=1)["checks"][0]["exit"] == 1


@pytest.mark.skipif(os.name != "posix", reason="The stand-in for Git is a shell script")
def test_a_project_of_another_user_whom_git_was_told_to_trust_can_be_checked(shop, check, home, monkeypatch):
    """As in a container that mounts it. Git has a variable for its own tests that makes each repository look like that."""
    write(home, {".gitconfig": f"[safe]\n\tdirectory = {shop.resolve()}\n",
                 "bin/git": f"#!/bin/sh\ncase $(pwd -P) in '{shop.resolve()}'*) export GIT_TEST_ASSUME_DIFFERENT_OWNER=1;; esac\nexec '{shutil.which('git')}' \"$@\"\n"})
    (home / "bin/git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{home / 'bin'}{os.pathsep}{os.environ['PATH']}")
    assert check(checks=[ORDERS])["success"]


@pytest.mark.skipif(os.name == "nt", reason="No name there can hold a line break")
def test_a_project_with_a_line_break_in_its_path_can_be_checked(shop, tmp_path_factory):
    place = tmp_path_factory.mktemp("two") / 'lines\n"here"'
    shutil.copytree(shop, place)
    (plan := place.with_name("plan.json")).write_text(json.dumps({"integration": PASS, "checks": [["git", "log", "--stat"]]}))
    assert workflow(place, "checks", "--plan", str(plan))["success"]


@pytest.mark.parametrize("options", [["--filter=tree:0"], ["--filter=blob:none", "--depth=1", "--no-single-branch"]], ids=["whole", "shallow"])
def test_a_check_that_needs_what_a_partial_clone_left_at_its_remote_is_no_pass(shop, home, tmp_path_factory, options):
    git_out(shop, "branch", "earlier")
    (shop / "src/orders.py").write_text("wrong = 1")
    commit(shop)
    git_out(shop, "config", "uploadpack.allowFilter", "true")
    part, plan = tmp_path_factory.mktemp("clones") / "part", shop.parent / f"{shop.name}.json"
    git_out(shop, "clone", "-q", *options, shop.as_uri(), str(part))
    write(home, {".gitconfig": '[protocol "file"]\n\tallow = never\n'})
    asks = [[sys.executable, "-c", f"import subprocess; print(subprocess.run(['git', *{words}], capture_output=True, text=True).stdout)"]
            for words in (["diff", "--name-only"], ["show", "origin/earlier:src/orders.py"])]
    plan.write_text(json.dumps({"integration": PASS, "checks": asks}))
    whole, lacking = workflow(part, "checks", "--plan", str(plan), status=1)["checks"]
    assert "why" not in whole and lacking["exit"] == 0 and "partial clone" in lacking["why"]
    assert workflow(shop, "checks", "--plan", str(plan))["success"]


def test_a_pass_that_cannot_be_kept_fails_nothing(shop, check):
    (shop / ".git/nicodeen").write_text("")
    report = check(checks=[ORDERS], environment="locked")
    assert report["success"] and "could not be kept" in report["notes"][0]


def test_an_incomplete_copy_still_runs_integration_and_cannot_certify_checks(shop, check):
    # A Git submodule is incomplete in a source-only copy, even without local symlink support.
    (shop / "vendor").mkdir()
    git_out(shop, "update-index", "--add", "--cacheinfo", f"160000,{git_out(shop, 'rev-parse', 'HEAD')},vendor")
    report = check(checks=[ORDERS], status=1)
    assert report["integration"]["exit"] == 0 and not report["current"] and not report["checks"] and "vendor" in report["error"]


def test_a_sparse_checkout_runs_integration_alone(shop, check):
    """A copy would lack what the checkout leaves out, and Git would call it deleted there."""
    git_out(shop, "sparse-checkout", "set", "src")
    assert check()["success"]
    for plan in ({"checks": [ORDERS]}, {"base": "HEAD", "workloads": [{"files": ["src"], "argv": MEASURE, "budgets": {"queries": 1}}]}):
        report = check(**plan, status=1)
        assert report["integration"]["exit"] == 0 and not report["checks"] and "git sparse-checkout disable" in report["error"], report
    git_out(shop, "sparse-checkout", "disable")
    assert check(checks=[ORDERS])["success"]


def test_a_link_inside_the_project_comes_along_and_one_that_leads_out_is_named(shop, check):
    snapshots = load_zagrosi_module().change_snapshot
    (shop / "guide.md").write_text("rules")
    symlink(shop / "also.md", "guide.md", directory=False)
    symlink(shop / "src/again", "../also.md", directory=False)
    symlink(shop / "shared", "./src")
    assert check(checks=[[sys.executable, "-c", "import shared.orders; assert open('shared/again').read() == 'rules'"]])["success"]
    commit(shop)
    here, there = snapshots.read(shop), snapshots.read(shop, "HEAD")
    assert here.links == there.links == {"also.md": "guide.md", "src/again": "../also.md", "shared": "src"}  # With slashes on Windows too.
    assert not snapshots.changed(shop, there, here)
    (shop / "also.md").unlink()
    symlink(shop / "also.md", "ui.py", directory=False)
    moved = snapshots.read(shop)
    assert snapshots.changed(shop, there, moved) == {"also.md"} and moved.digest() != here.digest()
    (shop / ".gitignore").write_text("built\n")
    (shop / "built").write_text("")
    for name, leads in {"out": str(shop.parent), "up": "../x", "gone": "missing", "made": "built", "loop": "loop"}.items():
        symlink(shop / name, leads, directory=False)
        gap, = snapshots.read(shop).gaps
        assert f"Skipped link {name}." in gap
        (shop / name).unlink()


def test_a_file_that_holds_what_a_link_did_has_changed_unless_git_writes_links_so(shop, check):
    snapshots = load_zagrosi_module().change_snapshot
    symlink(shop / "also.py", "ui.py", directory=False)
    commit(shop)
    replaces = "import os; text = os.readlink('also.py'); os.unlink('also.py'); open('also.py', 'w').write(text)"
    report = check(integration=[sys.executable, "-c", replaces], status=1)
    assert report["integration"]["exit"] == 0 and not report["current"] and "also.py" in report["error"]
    there, here = snapshots.read(shop, "HEAD"), snapshots.read(shop)
    assert here.files["also.py"] == b"ui.py" and snapshots.changed(shop, there, here) == {"also.py"}
    assert json.loads(run_raw("review-diff", "--target-dir", str(shop)).stdout)["not_shown"][0].endswith(": also.py (no longer a link)")
    git_out(shop, "config", "core.symlinks", "false")
    assert not snapshots.changed(shop, there, here)
    (shop / "also.py").write_text("src/forms.py")
    assert snapshots.changed(shop, there, snapshots.read(shop)) == {"also.py"}


def test_a_pass_is_kept_only_where_all_that_a_command_names_is_certain(shop, monkeypatch, tmp_path_factory):
    inputs, place, suffix = load_zagrosi_module().workflow_checks.inputs, tmp_path_factory.mktemp("installed"), ".cmd" if os.name == "nt" else ""
    for folder in ("tools", "shims", "many"):
        write_program(place / folder, f"lint-{folder}", "")
    write_program(place / "tools", "rustup", "")
    symlink(place / f"tools/cargo{suffix}", f"rustup{suffix}", directory=False)
    os.link(place / f"tools/rustup{suffix}", place / f"tools/rustc{suffix}")
    for name in ("id", "size", "test", "date", "users", "link"):  # One file for all, as for python3, git and make on macOS, or for these on Linux.
        os.link(place / f"many/lint-many{suffix}", place / f"many/{name}{suffix}")
    monkeypatch.setenv("PATH", os.pathsep.join([*(str(place / folder) for folder in ("tools", "shims", "many")), os.environ["PATH"]]))
    python = sys.executable
    for argv in (["lint-tools"], ["lint-tools", "--fix", "src/**/*.ts", "app/[id]/(users)/page.tsx", "src/{date,size}.ts", "a/b", "HEAD~2", "x$", "1/2"], [python, "-c", "import src.orders"],
                 [python, "-m", "unittest", "tests/test_a.py::test_x[a/b]"], ["lint-tools", str(place / "tools/lint-tools.py")]):
        assert inputs(shop, argv), argv
    for names in (["10", "lint-tools"], ["-c", "import subprocess; subprocess.run(['lint-tools'])"], ["--with=lint-tools", "tests/lint-many"]):
        assert any("lint-tools" in place for place, _ in inputs(shop, [python, *names])), names  # A program that another one starts can change too.
    write(shop, {".gitignore": "built\n", "built/check.py": ""})
    assert inputs(shop, [python, str(shop / "src/orders.py")]) and inputs(shop, [python, str(shop / "built/check.py")]) is None  # Git ignores what lies beside it.
    for system in ("Darwin", "Linux", "Windows"):
        monkeypatch.setattr(platform, "system", lambda: system)
        assert all((inputs(shop, argv) is None) == (system == "Darwin") for argv in (["lint-many"], ["lint-tools", "test"])), system
    for argv in (["sh", "-c", "lint-tools"], ["env", "lint-tools"], [python, "sh", "-c", "x"], ["lint-shims"], ["cargo"], ["rustc"], [python, "lint-shims"],
                 *(["lint-tools", word] for word in ("~/conf.txt", "--config=~/x", "$HOME/x", "${HOME}/x", "$(which x)", "%USERPROFILE%/x", "-I/usr/include",
                                                     "-isystem/usr/include", "open('/not there/x')", "--config=/etc/no such", "@/etc/words", "https://example.org/x",
                                                     f"--root={shop}", str(place / "gone"), str(place)))):
        assert inputs(shop, argv) is None, argv


def test_a_pass_is_not_kept_for_a_command_that_names_a_file_inside_a_word(shop, check):
    (shop / ".gitignore").write_text("built\n")
    for path in (shop.resolve() / "built", shop.parent / f"tool-{shop.name}.toml"):  # Nothing notices when one of them changes.
        path.write_text("")
        plan = {"environment": "local", "checks": [[sys.executable, "-c", f"open({str(path)!r})"]]}
        assert check(**plan)["success"]
        path.unlink()
        assert not check(**plan, status=1)["checks"][0]["reused"]


@pytest.mark.parametrize("name, value", [("PYTHONPATH", "{}"), ("TOOL_OPTIONS", "-v --from={}")])
def test_a_pass_is_not_kept_where_a_variable_leads_to_what_git_ignores(shop, check, monkeypatch, name, value):
    (shop / ".gitignore").write_text("built\n")
    plan = {"environment": "local", "checks": [[sys.executable, "-c", f"import os, sys; sys.path.insert(0, os.environ[{name!r}].split('=')[-1]); import tool"]]}
    for folder, reused in (("built", False), ("tools", True)):  # A copy has the second, so a change to it is noticed.
        write(shop, {f"{folder}/tool.py": ""})
        monkeypatch.setenv(name, value.format(shop / folder))
        assert check(**plan)["success"] and check(**plan)["checks"][0]["reused"] == reused, folder
        write(shop, {f"{folder}/tool.py": "raise SystemExit(1)"})
        assert not check(**plan, status=1)["checks"][0]["reused"]


@BOUND_BY_PERMISSIONS
def test_a_place_that_is_closed_to_this_user_stops_no_check(shop, check, monkeypatch, tmp_path_factory):
    folder, plan = tmp_path_factory.mktemp("closed"), {"checks": [ORDERS], "environment": "locked", "base": "HEAD",
                                                       "workloads": [{"files": ["ui.py"], "argv": MEASURE, "budgets": {"queries": 1}}]}
    (shop / "ui.py").write_text("# changed")
    with closed_places(monkeypatch, shop, folder):
        for reused in (False, True):
            report = check(**plan)
            assert report["checks"][0]["reused"] is reused and report["workloads"][0]["status"] == "passed", report
        (shop / "node_modules").symlink_to(folder / "in/node_modules")
        assert not check(**plan)["checks"][0]["reused"]  # Nobody can tell what is installed there.


@BOUND_BY_PERMISSIONS
def test_a_pass_is_not_kept_for_a_program_that_may_be_run_but_not_read(shop, monkeypatch, tmp_path_factory):
    """As sudo on a Mac. A link beside it that leads to a closed folder, as one to root's own rustup, tells nothing about it."""
    inputs, place, closed = load_zagrosi_module().workflow_checks.inputs, tmp_path_factory.mktemp("installed"), tmp_path_factory.mktemp("closed")
    write_program(place, "lint-tools", "")
    (place / "rustup").symlink_to(closed / "in/rustup")
    monkeypatch.setenv("PATH", os.pathsep.join([str(place), os.environ["PATH"]]))
    with unreadable(closed):
        assert inputs(shop, ["lint-tools"]) and inputs(shop, ["lint-tools", str(closed / "in/words.txt")]) is None
        with unreadable(place / "lint-tools", mode=0o111):
            assert inputs(shop, ["lint-tools"]) is None


def test_preserving_a_tools_timestamp_does_not_preserve_its_result(shop, check):
    tool = shop.parent / f"{shop.name}-checker.py"
    tool.write_text("#!/bin/sh\nexit 0\n" if os.name == "posix" else "raise SystemExit(0)\n")
    tool.chmod(0o755)
    previous = tool.stat()
    plan = {"environment": "local", "checks": [[str(tool)] if os.name == "posix" else [sys.executable, str(tool)]]}
    assert check(**plan)["success"]
    tool.write_text(tool.read_text().replace("0", "1"))
    os.utime(tool, ns=(previous.st_atime_ns, previous.st_mtime_ns))
    row, = check(**plan, status=1)["checks"]
    assert not row["reused"] and row["exit"] == 1


def test_a_plan_is_read_from_the_system_temporary_folder_but_never_from_the_project(shop):
    with tempfile.TemporaryDirectory(dir="/tmp" if sys.platform == "darwin" else None) as folder:
        plan = Path(folder) / "plan.json"
        plan.write_text(json.dumps({"integration": PASS}))
        assert workflow(shop, "checks", "--plan", str(plan))["success"]
    alternate = shop.with_name(shop.name.swapcase())
    local = (alternate if alternate.exists() and alternate.samefile(shop) else shop) / "plan.json"
    local.write_text(json.dumps({"integration": PASS}))
    assert "outside" in workflow(shop, "checks", "--plan", str(local), status=1)["error"]


def test_line_endings_and_modes_that_git_keeps_out_of_a_commit_are_no_change(shop, check):
    snapshots, target = load_zagrosi_module().change_snapshot, shop / "src/orders.py"

    def changed():
        return snapshots.changed(shop, snapshots.read(shop, "HEAD"), snapshots.read(shop))

    git_out(shop, "config", "core.autocrlf", "true")
    target.write_bytes(b"def load_order(): return 2\r\n")
    commit(shop)
    assert not git_out(shop, "status", "--porcelain") and not changed()
    assert "No changed files" in json.loads(run_raw("review-diff", "--target-dir", str(shop)).stdout)["error"]
    target.write_bytes(b"def load_order(): return 3\r\n")
    assert changed() == {"src/orders.py"}
    commit(shop)
    git_out(shop, "config", "core.filemode", "false")
    git_out(shop, "update-index", "--chmod=+x", "src/orders.py")
    assert changed() == {"src/orders.py"}  # Although the file on disk has no such bit.
    git_out(shop, "-c", "user.name=Test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false", "commit", "-qm", "mode")
    assert not changed()
