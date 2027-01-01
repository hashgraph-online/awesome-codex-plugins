"""A branch split into steps: what the check proves, what it asks a person to look at, and that the project stays as it was."""

import json
import os
from pathlib import Path
import sys

import pytest

from forge_test_helpers import install_editable, run_raw
from test_mutation_gate import symlinks_work
from test_undo import disk, git, write

CONFTEST = "import pathlib, sys\nsys.path.insert(0, str(pathlib.Path(__file__).parents[1] / 'src'))\n"
CHECK = ("--", sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
MONEY = {"src/money.py": "def money(value):\n    return f'${value:.2f}'\n",
         "tests/test_money.py": "from money import money\n\n\ndef test_money():\n    assert money(2) == '$2.00'\n"}
CART = {"src/cart.py": "from money import money\n\n\ndef total(rows):\n    return money(sum(rows))\n",
        "tests/test_cart.py": "from cart import total\n\n\ndef test_total():\n    assert total([1, 2]) == '$3.00'\n"}


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "shop").resolve()
    write(root, {"src/cart.py": "def total(rows):\n    return sum(rows)\n", "tests/conftest.py": CONFTEST, "README.md": "Shop\n",
                 "tests/test_cart.py": "from cart import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"})
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "first")
    return root


def step(root, name, start, files, *gone):
    """A branch that starts at another one and holds one commit with these files."""
    git(root, "switch", "-qc", name, start)
    write(root, files)
    if gone:
        git(root, "rm", "-q", *gone)
    git(root, "add", "-A")
    git(root, "commit", "-qm", name, "--allow-empty")


def split(root, whole, *steps, args=(), check=(), code=0):
    named = [part for name in steps for part in ("--step", name)]
    run = run_raw("pr", "split", "--target-dir", str(root), "--whole", whole, *named, *args, *check)
    assert run.returncode == code, run.stdout + run.stderr
    return json.loads(run.stdout) if "--pretty" not in args else run.stdout


def python(code):
    """A check of a few lines: it counts as one test."""
    return ("--", sys.executable, "-c", f"import os, pathlib, shutil, sys\n{code}\nprint('Ran 1 test in 0.0s\\n\\nOK')")


def passes(report):
    return [row["check"]["passed"] for row in report["steps"]]


def looks(report):
    return [[lead["kind"] for lead in row["look_at"]] for row in report["steps"]]


def lines(count, word="value"):
    return "".join(f"{word}_{number} = {number}\n" for number in range(count))


def test_a_good_split_holds_all_of_it_and_each_step_passes(repo):
    step(repo, "whole", "main", MONEY | CART)
    step(repo, "one", "main", MONEY)
    step(repo, "two", "one", CART)
    git(repo, "switch", "-q", "whole")
    write(repo, {"notes.txt": "mine\n"})

    def state():
        return [git(repo, *command) for command in (("show-ref",), ("status", "--porcelain"), ("worktree", "list"), ("count-objects", "-v"),
                                                    ("reflog", "--all"), ("config", "--list", "--local"))]

    before = state()
    report = split(repo, "whole", "one", "two", check=CHECK)
    assert report["same"] and not report["findings"] and state() == before
    assert [(row["name"], row["commits"], row["files"], row["check"]["passed"], row["check"]["tests"]["passed"]) for row in report["steps"]] == [
        ("one", 1, 2, True, 2), ("two", 1, 2, True, 2)]
    assert looks(report) == [[], []] and report["uncommitted"] == ["notes.txt"] and "yes" in report["next_action"]
    shown = split(repo, "whole", "one", "two", args=["--pretty"], check=CHECK)
    assert "2. two · 1 commit · 2 files · 7 changed lines · passes, 2 tests" in shown
    assert "Nothing is lost: the steps end in exactly what whole holds." in shown and "Not committed, so in no step: notes.txt" in shown


def test_without_a_check_it_says_what_it_did_not_look_at(repo):
    step(repo, "whole", "main", MONEY | CART)
    step(repo, "one", "main", MONEY)
    step(repo, "two", "one", CART)
    report = split(repo, "whole", "one", "two")
    assert report["same"] and "command" not in report and "check" not in report["steps"][0] and "Add --" in report["next_action"]


def test_a_step_that_needs_a_later_one_fails(repo):
    step(repo, "whole", "main", MONEY | CART)
    step(repo, "one", "main", CART)
    step(repo, "two", "one", MONEY)
    report = split(repo, "whole", "one", "two", check=CHECK, code=1)
    assert report["same"] and [row["check"]["passed"] for row in report["steps"]] == [False, True] and report["before"]["passed"]
    assert "No module named 'money'" in report["steps"][0]["check"]["output"]
    assert report["findings"] == [{"kind": "step-fails", "step": 1, "text": "Step 1, one, doesn't pass on its own."}]
    assert report["next_action"] == "Give step 1 what it needs from a later one, or join it with step 2. Then run this again."


def test_a_check_that_never_passed_or_ran_nothing_proves_nothing(repo):
    step(repo, "whole", "main", MONEY | CART)
    step(repo, "one", "main", MONEY)
    step(repo, "two", "one", CART)
    broken = split(repo, "whole", "one", "two", check=("--", sys.executable, "-c", "raise SystemExit(3)"), code=1)
    assert not broken["before"]["passed"] and "before the first step too" in broken["next_action"]
    empty = split(repo, "whole", "one", "two", check=("--", sys.executable, "-c", "print('collected 0 items\\n\\n==== 3 deselected in 0.01s ====')"), code=1)
    assert empty["steps"][0]["check"]["problem"].startswith("the check ran no tests")


def test_a_check_that_mends_a_step_first_proves_nothing(repo):
    """Such as a formatter, however many files it mends: what passed then is in no commit. A file of its own is no change."""
    many = {f"src/{'long_name_' * 6}{number}.py": "x = 1\n" for number in range(250)}
    files = many | {"build/steps.py": "x = 1\n"}  # Ownership needs the whole listing, beyond the rehearsal log limit.
    step(repo, "whole", "main", MONEY | CART | files)
    step(repo, "one", "main", MONEY | files)
    step(repo, "two", "one", CART)
    neat = "[path.write_text(path.read_text() + '# neat\\n') for path in pathlib.Path('src').glob({})]"
    report = split(repo, "whole", "one", "two", check=python(neat.format("'cart.py'")), code=1)
    assert passes(report) == [False, False] and report["steps"][0]["check"]["changed"] == ["src/cart.py"]
    assert report["next_action"].startswith("Step 1 passes only with what the check changed in src/cart.py: put that into the step")
    report = split(repo, "whole", "one", "two", check=python(neat.format("'long*.py'")), code=1)
    assert passes(report) == [False, False] and set(report["steps"][0]["check"]["changed"]) < set(many)
    assert passes(split(repo, "whole", "one", "two", check=python("pathlib.Path('built.txt').write_text('x')"))) == [True, True]


def test_a_last_step_that_fails_is_the_branchs_own_fault(repo):
    wrong = CART | {"src/cart.py": "def total(rows):\n    return 0\n"}
    step(repo, "whole", "main", MONEY | wrong)
    step(repo, "one", "main", MONEY)
    step(repo, "two", "one", wrong)
    report = split(repo, "whole", "one", "two", check=CHECK, code=1)
    assert report["next_action"].startswith("The last step fails, and it is the same as whole")


def test_what_is_missing_and_what_is_extra_is_named_and_no_check_runs(repo):
    step(repo, "whole", "main", MONEY | CART)
    step(repo, "one", "main", MONEY | {"left.py": "x = 1\n"})
    step(repo, "two", "one", {"src/cart.py": CART["src/cart.py"]})
    report = split(repo, "whole", "one", "two", check=CHECK, code=1)
    assert not report["same"] and "check" not in report["steps"][0] and report["findings"][0]["text"].endswith("2 files differ.")
    assert report["differs"] == [{"path": "left.py", "missing": 0, "extra": 1}, {"path": "tests/test_cart.py", "missing": 1, "extra": 1}]
    shown = split(repo, "whole", "one", "two", args=["--pretty"], code=1)
    assert "  left.py: 1 line that the branch doesn't have" in shown
    assert "  tests/test_cart.py: 1 line in no step, 1 line that the branch doesn't have" in shown


def test_a_step_that_conflicts_with_the_ones_before_it(repo):
    step(repo, "whole", "main", CART | MONEY)
    step(repo, "one", "main", {"src/cart.py": CART["src/cart.py"], "README.md": "One\n"} | MONEY)
    step(repo, "two", "main", {"src/cart.py": "def total(rows):\n    return 7\n", "README.md": "Two\n"})
    report = split(repo, "whole", "one", "two", check=CHECK, code=1)
    assert report["steps"][1]["conflicts"] == ["README.md", "src/cart.py"] and "same" not in report
    assert report["findings"][0]["text"] == "Step 2, two, conflicts with what comes before it in README.md, src/cart.py."
    assert report["next_action"].startswith("Start two from one")
    assert "2. two · conflicts in README.md, src/cart.py" in split(repo, "whole", "one", "two", args=["--pretty"], code=1)


def test_steps_beside_each_other_need_no_stack(repo):
    step(repo, "whole", "main", MONEY | {"README.md": "Shop\n\nOpen daily.\n"})
    step(repo, "one", "main", MONEY)
    step(repo, "two", "main", {"README.md": "Shop\n\nOpen daily.\n"})
    report = split(repo, "whole", "one", "two", check=CHECK)
    assert report["same"] and [row["files"] for row in report["steps"]] == [2, 1]


@pytest.mark.parametrize("newer", ["whole", "steps"])
def test_work_that_landed_since_counts_for_nobody(repo, newer):
    git(repo, "branch", "old")
    step(repo, "landed", "main", {"other.py": lines(3)})
    git(repo, "branch", "-f", "main", "landed")
    step(repo, "whole", "main" if newer == "whole" else "old", MONEY | CART)
    step(repo, "one", "main" if newer == "steps" else "old", MONEY)
    step(repo, "two", "one", CART)
    step(repo, "later", "main", {"unrelated.py": lines(3)})
    git(repo, "branch", "-f", "main", "later")
    report = split(repo, "whole", "one", "two", check=CHECK)
    assert report["same"] and [row["files"] for row in report["steps"]] == [2, 2]
    assert report["base"]["commit"] == git(repo, "rev-parse", "landed").strip()


def test_a_branch_that_conflicts_with_its_newer_base_is_named(repo):
    git(repo, "branch", "old")
    step(repo, "landed", "main", {"src/cart.py": "def total(rows):\n    return 9\n"})
    git(repo, "branch", "-f", "main", "landed")
    step(repo, "whole", "old", MONEY | CART)
    step(repo, "one", "main", MONEY)
    report = split(repo, "whole", "one", code=1)
    assert "whole conflicts with the main that the steps start from, in src/cart.py" in report["error"]
    assert git(repo, "rev-parse", "old").strip()[:12] in report["error"]


def test_what_a_reviewer_would_read_twice(repo):
    step(repo, "whole", "main", {"src/rates.py": lines(30, "rate"), "src/keep.py": lines(30), "package-lock.json": lines(30, "two"), "build/steps.py": lines(30, "step")})
    step(repo, "one", "main", {"src/rates.py": lines(30, "draft"), "src/keep.py": lines(30), "package-lock.json": lines(30, "one"), "build/steps.py": lines(30, "draft")})
    step(repo, "two", "one", {"src/rates.py": lines(30, "rate"), "package-lock.json": lines(30, "two"), "build/steps.py": lines(30, "step")})
    report = split(repo, "whole", "one", "two")
    assert looks(report) == [["rewritten", "rewritten"], []]
    rewrites = report["steps"][0]["look_at"]
    assert {item["path"] for item in rewrites} == {"src/rates.py", "build/steps.py"}
    for item in rewrites:
        assert item["lines"] == 30
        assert f"Step 2 changes or removes 30 lines of {item['path']} that this step writes." in item["text"]


def test_lines_that_only_moved_were_not_written_twice(repo):
    step(repo, "old", "main", {"src/big.py": lines(40)})
    git(repo, "branch", "-f", "main", "old")
    changed = lines(40).replace("= ", "= 1 + ")
    step(repo, "whole", "main", {"src/small.py": changed}, "src/big.py")
    step(repo, "one", "main", {"src/small.py": lines(40)}, "src/big.py")
    step(repo, "two", "one", {"src/small.py": changed})
    assert looks(split(repo, "whole", "one", "two")) == [[], []]


def test_a_function_taken_out_of_a_file_was_not_written_twice(repo):
    step(repo, "old", "main", {"src/big.py": lines(40)})
    git(repo, "branch", "-f", "main", "old")
    tail = "".join(lines(40).splitlines(True)[20:])
    step(repo, "whole", "main", {"src/big.py": lines(20), "src/small.py": tail.replace("= ", "= 1 + ")})
    step(repo, "one", "main", {"src/big.py": lines(20), "src/small.py": tail})
    step(repo, "two", "one", {"src/small.py": tail.replace("= ", "= 1 + ")})
    assert looks(split(repo, "whole", "one", "two")) == [[], []]


def test_a_move_with_changes_a_large_step_and_an_empty_one(repo):
    step(repo, "old", "main", {"src/big.py": lines(40)})
    git(repo, "branch", "-f", "main", "old")
    moved = lines(40).replace("value_1", "other_1")
    step(repo, "whole", "main", {"src/small.py": moved, "src/new.py": lines(401)}, "src/big.py")
    step(repo, "one", "main", {"src/small.py": moved}, "src/big.py")
    step(repo, "two", "one", {})
    step(repo, "three", "two", {"src/new.py": lines(401)})
    report = split(repo, "whole", "one", "two", "three")
    assert looks(report) == [["moved-and-changed"], ["empty"], ["large"]]
    assert report["steps"][0]["look_at"][0]["text"] == "src/big.py becomes src/small.py and changes 22 lines: move it in a step of its own."


@pytest.mark.parametrize("code,test,found", [
    ("src/money.py", "tests/test_money.py", True), ("src/Money.java", "src/test/MoneyTest.java", True), ("src/money.ts", "src/money.test.ts", True),
    ("src/money-format.ts", "e2e/moneyFormat.spec.ts", True), ("lib/money.rb", "spec/money_spec.rb", True), ("src/latest.py", "tests/test_late.py", False),
    ("src/cart/index.ts", "src/cart/index.test.ts", True), ("src/cart/index.ts", "src/money/index.test.ts", False), ("src/cart/index.ts", "tests/index.test.ts", False)])
def test_a_test_that_comes_after_its_code(repo, code, test, found):
    step(repo, "whole", "main", {code: "a\n", test: "b\n"})
    step(repo, "one", "main", {code: "a\n"})
    step(repo, "two", "one", {test: "b\n"})
    assert looks(split(repo, "whole", "one", "two")) == [["test-apart"] if found else [], []]
    step(repo, "first", "main", {test: "b\n"})
    step(repo, "second", "first", {code: "a\n"})
    assert looks(split(repo, "whole", "first", "second")) == [[], []]


@pytest.mark.parametrize("base,first,gone,second", [
    ({}, {"src/tax.py": lines(3), "tests/test_tax.py": lines(3)}, (), {"tests/test_tax.py": lines(4)}),  # The test came with its code.
    ({"lib/tax.py": lines(9)}, {"src/tax.py": lines(9)}, ("lib/tax.py",), {"tests/test_tax.py": lines(3)}),  # Step one only moves the code.
    ({"old/tax.py": lines(9)}, {}, ("old/tax.py",), {"new/tests/test_tax.py": lines(3)}),  # It goes.
    ({"tax/models.py": lines(9)}, {"cart/models.py": lines(3)}, (), {"tax/tests/test_models.py": lines(3)}),  # Two parts, each with its models.
    ({}, {"src/tax.ts": lines(3)}, (), {"tests/fixtures/tax.json": "{}\n"}),
    ({}, {"src/tax.py": lines(3)}, (), {"src/tax.py": lines(4), "tests/test_tax.py": lines(3)})])  # The code goes on with its test.
def test_a_test_that_came_when_it_should(repo, base, first, gone, second):
    step(repo, "old", "main", base)
    git(repo, "branch", "-f", "main", "old")
    step(repo, "one", "main", first, *gone)
    step(repo, "two", "one", second)
    git(repo, "branch", "whole", "two")
    assert looks(split(repo, "whole", "one", "two")) == [[], []]


def test_packages_that_a_later_step_brings_are_named(repo):
    manifest = {"package.json": '{"dependencies": {"left-pad": "1.0.0"}}\n'}
    step(repo, "whole", "main", MONEY | manifest)
    step(repo, "one", "main", MONEY)
    step(repo, "two", "one", manifest)
    report = split(repo, "whole", "one", "two", check=CHECK)
    assert looks(report) == [["packages"], []] and "A later step changes package.json" in report["steps"][0]["look_at"][0]["text"]


EMPTY = """for entry in pathlib.Path("node_modules").iterdir():
    shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()"""


def test_a_check_that_installs_leaves_the_projects_packages_alone(repo):
    step(repo, "whole", "main", {".gitignore": "node_modules\n", "package.json": "{}\n"} | MONEY)
    git(repo, "branch", "one")
    write(repo, {"node_modules/pad/index.js": "pad\n", "node_modules/@shop/tax/index.js": "tax\n", "node_modules/.bin/pad": "run\n",
                 "node_modules/.package-lock.json": "{}\n"})
    before = disk(repo)
    used = [f"assert pathlib.Path('node_modules/{name}').read_text() == '{said}\\n'" for name, said in (("pad/index.js", "pad"), ("@shop/tax/index.js", "tax"))]
    report = split(repo, "whole", "one", check=python("\n".join([*used, EMPTY, "assert not os.listdir('node_modules')"])))
    assert passes(report) == [True] and disk(repo) == before


@pytest.mark.parametrize("absolute", [False, True])
def test_a_package_of_the_workspace_is_the_steps_own(repo, tmp_path, absolute):
    if not symlinks_work(tmp_path):
        pytest.skip("Links are unavailable")
    money = "packages/money/index.js"
    step(repo, "whole", "main", {money: "euros\n", "package.json": "{}\n", ".gitignore": "node_modules\n"})
    step(repo, "one", "main", {money: "dollars\n", "package.json": "{}\n", ".gitignore": "node_modules\n"})
    step(repo, "two", "one", {money: "euros\n"})
    (repo / "node_modules").mkdir()
    (repo / "node_modules/money").symlink_to(repo / "packages/money" if absolute else Path("..", "packages", "money"), target_is_directory=True)
    report = split(repo, "whole", "one", "two", check=python("assert pathlib.Path('node_modules/money/index.js').read_text() == 'euros\\n'"), code=1)
    assert passes(report) == [False, True]


@pytest.mark.parametrize("where", ["argument", "text", "variable", "link"])
def test_a_path_into_the_project_leads_into_the_step(repo, tmp_path, monkeypatch, where):
    if where == "link" and not symlinks_work(tmp_path):
        pytest.skip("Links are unavailable")
    step(repo, "whole", "main", {"tools/later.py": "print('Ran 1 test in 0.0s\\n\\nOK')\n"} | MONEY)
    step(repo, "one", "main", MONEY)
    step(repo, "two", "one", {"tools/later.py": "print('Ran 1 test in 0.0s\\n\\nOK')\n"})
    if where == "variable":
        monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(repo.parent), str(repo / "tools")]))
    elif where == "link":
        (tmp_path / "work").symlink_to(repo, target_is_directory=True)
    check = {"argument": ("--", sys.executable, str(repo / "tools/later.py")), "variable": python("import later"),
             "link": ("--", sys.executable, str(tmp_path / "work/tools/later.py")),
             "text": python(f"exec(open({str(repo / 'tools/later.py')!r}).read())")}[where]
    assert passes(split(repo, "whole", "one", "two", check=check, code=1)) == [False, True]


@pytest.mark.skipif(os.name != "posix", reason="a script with an interpreter line")
def test_a_script_that_a_later_step_brings_does_not_run_from_the_project(repo):
    script = {"tools/check": f"#!{sys.executable}\nprint('Ran 1 test in 0.0s\\n\\nOK')\n"}
    step(repo, "whole", "main", MONEY)
    step(repo, "one", "main", MONEY)
    for name in ("whole", "two"):
        git(repo, "switch", "-qc", f"{name}-script", {"whole": "whole", "two": "one"}[name])
        write(repo, script)
        (repo / "tools/check").chmod(0o755)
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "script")
    report = split(repo, "whole-script", "one", "two-script", check=("--", "tools/check"), code=1)
    assert passes(report) == [False, True] and report["steps"][0]["check"]["exit_code"] == 127


@pytest.fixture
def environment(repo):
    """An environment in the project, whose editable install leads to a package of it."""
    write(repo, {".gitignore": ".venv\n", "packages/shop/src/shop/__init__.py": "", "packages/shop/src/shop/cart.py": "price = 1\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "shop")
    return install_editable(repo, "packages/shop/src/shop")


USES = "import shop.cart; print(f'Ran {shop.cart.price} tests in 0.0s\\n\\nOK')"


@pytest.mark.parametrize("finder", [False, True])
def test_an_editable_install_leads_to_the_step(repo, environment, finder):
    cart = "packages/shop/src/shop/cart.py"
    if finder:
        install_editable(repo, "packages/shop/src/shop", finder="shop")
    step(repo, "whole", "main", {cart: "price = 3\n"} | MONEY)
    step(repo, "one", "main", {cart: "price = 2\n"} | MONEY)
    step(repo, "two", "one", {cart: "price = 3\n"})
    report = split(repo, "whole", "one", "two", check=("--", environment[0], "-c", USES))
    assert [row["check"]["tests"]["passed"] for row in report["steps"]] == [2, 3] and looks(report) == [[], []]


@pytest.mark.parametrize("name,said", [("tax/__init__.py", "tax"), ("tax.py", "tax"), ("acme/tax.py", "acme.tax")])
def test_a_module_that_only_the_project_has_proves_nothing(repo, environment, name, said):
    source = "packages/shop/src/"
    step(repo, "old", "main", {source + "acme/rates.py": "rate = 1\n"})
    git(repo, "branch", "-f", "main", "old")
    late = {source + "shop/late.py": "def late():\n    from shop import fees\n"}  # Its own package comes first, so nothing is borrowed.
    step(repo, "one", "main", MONEY | late)
    step(repo, "two", "one", {source + "shop/cart.py": f"import json, {said}\nprice = {said}.price\n"})
    step(repo, "three", "two", {source + name: "price = 2\n", source + "shop/fees.py": ""})
    git(repo, "branch", "whole")
    report = split(repo, "whole", "one", "two", "three", check=("--", environment[0], "-c", USES), code=1)
    assert passes(report) == [True] * 3 and looks(report) == [[], ["borrowed"], []] and "an environment of its own" in report["next_action"]
    assert report["steps"][1]["look_at"][0]["text"].startswith(f"It imports {said}, which it lacks. The check may have used {source}{name} of the project")
    assert report["findings"] == [{"kind": "step-unproved", "step": 2, "text": "Step 2, two, may pass only with a later one's code."}]


@pytest.mark.parametrize("before", [True, False])
def test_a_check_that_installs_itself_into_the_project_is_named(repo, environment, before):
    python_path, link = environment
    if not before:
        link.unlink()
    step(repo, "whole", "main", MONEY)
    git(repo, "branch", "one")
    install = "import os, pathlib, site; pathlib.Path(site.getsitepackages()[-1], '_shop.pth').write_text(os.getcwd()); print('Ran 1 test in 0.0s\\n\\nOK')"
    report = split(repo, "whole", "one", check=("--", python_path, "-c", install), code=1)
    assert link.exists() and report["findings"][0]["kind"] == "installed" and "Install the project there" in report["next_action"]


def test_what_the_check_starts_with(repo, tmp_path, monkeypatch):
    step(repo, "whole", "main", MONEY | {"notes.txt": "one\ntwo\n"})
    git(repo, "branch", "one")
    write(tmp_path, {".gitconfig": "[core]\n\tautocrlf = true\n[commit]\n\tgpgSign = true\n[merge]\n\tff = only\n"})
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    monkeypatch.setenv("SHOP_API_TOKEN", "made up")
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "active"))
    held = "assert not {'SHOP_API_TOKEN', 'VIRTUAL_ENV'} & set(os.environ) and pathlib.Path('notes.txt').read_bytes() == b'one\\ntwo\\n'"
    assert passes(split(repo, "whole", "one", check=python(held))) == [True]
    failed = split(repo, "whole", "one", check=python("sys.exit(os.environ.get('SHOP_API_TOKEN', 'no token'))"), code=1)
    assert "SHOP_API_TOKEN" in failed["steps"][0]["check"]["dropped_env"] and failed["steps"][0]["check"]["output"] == "no token"


def test_the_count_covers_the_whole_output_or_is_left_out(repo):
    step(repo, "whole", "main", MONEY)
    git(repo, "branch", "one")
    said = "print('Ran 40 tests in 0.1s\\n\\nOK\\n' + 'a line of a package\\n' * {}); print('Ran 2 tests in 0.1s\\n\\nOK')"
    for lines_between, tests in ((400, 43), (40_000, None)):
        ran = split(repo, "whole", "one", check=python(said.format(lines_between)))["steps"][0]["check"]
        assert ran["passed"] and (ran["tests"] or {}).get("passed") == tests


def test_a_secret_that_a_failing_check_prints_is_taken_out(repo):
    step(repo, "whole", "main", MONEY)
    git(repo, "branch", "one")

    def said(code):
        return split(repo, "whole", "one", check=python(f"sys.exit({code})"), code=1)["steps"][0]["check"]["output"]

    assert said("'no payment with ' + 'sk_' + 'live_' + 'a1B2' * 6") == "no payment with [REDACTED]"
    assert said("'TOKEN=' + 'a1B2' * 500 + ' is wrong'") == "[REDACTED] is wrong"  # Its name is not among the last characters.


def test_the_next_step_fits_the_step_that_fails(repo):
    tools = {"check.py": "import pathlib\nassert pathlib.Path('src/money.py').exists() or not pathlib.Path('tests/test_money.py').exists()\n"}
    step(repo, "whole", "main", tools | MONEY)
    step(repo, "one", "main", tools)
    step(repo, "two", "one", {"tests/test_money.py": MONEY["tests/test_money.py"]})
    step(repo, "three", "two", {"src/money.py": MONEY["src/money.py"]})
    report = split(repo, "whole", "one", "two", "three", check=("--", sys.executable, "check.py"), code=1)  # Step one brings the check.
    assert passes(report) == [True, False, True] and report["next_action"].startswith("Give step 2 what it needs from a later one")
    slow = split(repo, "whole", "three", args=["--timeout", "0.2", "--pretty"], check=python("import time; time.sleep(9)"), code=1)
    assert "FAILS (time was up)" in slow and "Next: Step 1 needs more than 0.2 seconds: give it more with --timeout" in slow


@pytest.mark.parametrize("path,numbers", [("logo.png", (0, 0)), ("run.py", (0, 0)), ("lib", (1, 1))])
def test_a_loss_that_is_easy_to_miss(repo, path, numbers):
    write(repo, {"logo.png": b"\0one", "run.py": "print()\n", ".gitmodules": '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n'})
    (repo / "lib").mkdir()

    def hold(name, start, logo, mode, commit):
        git(repo, "switch", "-qc", name, start)
        write(repo, {"logo.png": logo})
        git(repo, "add", "logo.png", "run.py", ".gitmodules")
        git(repo, "update-index", f"--chmod={mode}", "run.py")
        git(repo, "update-index", "--add", "--cacheinfo", f"160000,{commit * 40},lib")
        git(repo, "commit", "-qm", name)
        git(repo, "reset", "-q", "--hard")

    hold("old", "main", b"\0one", "-x", "1")
    git(repo, "branch", "-f", "main", "old")
    hold("whole", "main", b"\0two", "+x", "2")
    hold("one", "main", b"\0one" if path == "logo.png" else b"\0two", "-x" if path == "run.py" else "+x", "1" if path == "lib" else "2")
    report = split(repo, "whole", "one", code=1)
    assert [(item["path"], (item["missing"], item["extra"])) for item in report["differs"]] == [(path, numbers)]
    assert numbers[0] or f"  {path}: its bytes or its mode differ" in split(repo, "whole", "one", args=["--pretty"], code=1)


def test_a_tag_with_the_name_of_a_branch(repo):
    git(repo, "tag", "whole")
    git(repo, "tag", "one")
    step(repo, "whole", "main", MONEY)
    step(repo, "one", "main", MONEY)
    write(repo, {"näme with space.txt": "mine\n"})
    report = split(repo, "whole", "one")
    assert report["same"] and "uncommitted" not in report  # What lies around belongs to the branch that is checked out.
    git(repo, "switch", "-q", "whole")
    assert split(repo, "whole", "one")["uncommitted"] == ["näme with space.txt"]


@pytest.mark.parametrize("args,said", [
    (("whole", "one", "one"), "Name the whole branch once and each step once"), (("whole", "whole"), "Name the whole branch once"),
    (("whole", "nowhere"), "nowhere names no commit here."), (("main", "one"), "main already holds all of main.")])
def test_what_it_refuses(repo, args, said):
    step(repo, "whole", "main", MONEY)
    step(repo, "one", "main", MONEY)
    assert said in split(repo, *args, code=1)["error"]


def test_it_needs_a_base_and_a_shared_history(repo):
    step(repo, "whole", "main", MONEY)
    git(repo, "switch", "-q", "--orphan", "alone")
    write(repo, MONEY)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "alone")
    assert "alone shares no history with the base." in split(repo, "whole", "alone", code=1)["error"]
    git(repo, "branch", "-m", "main", "trunk")
    assert "Say with --base" in split(repo, "whole", "alone", code=1)["error"]
    step(repo, "again", "trunk", MONEY)
    assert split(repo, "whole", "again", args=["--base", "trunk"])["same"]
