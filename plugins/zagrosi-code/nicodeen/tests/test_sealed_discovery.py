"""Sealed tests reach unittest discovery, the sealed run's and the project's own, and a skip inside one stays a
blocking flag."""
from __future__ import annotations

import json
import shlex
import subprocess
import sys
from types import SimpleNamespace

import pytest

from forge_test_helpers import declare_test_command
from test_compact_plan import make_plan
from test_sealed_tests import SEALED_TEST, archive, fix_source, forge, git, invoke, repository, reveal, seal, sealed

EXISTING = "import unittest\n\n\nclass Existing(unittest.TestCase):\n    def test_existing(self):\n        pass\n"
UNITTEST = (sys.executable, "-m", "unittest", "discover")
LABELS = "tests/sealed_labels/test_labels_sealed.py"


def project(tmp_path, *command, staged=LABELS):
    target = repository(tmp_path / "repo")
    (target / "tests").mkdir()
    (target / "tests/test_labels.py").write_text(EXISTING)
    git(target, "add", "-A")
    git(target, "commit", "-qm", "tests")
    stage = tmp_path / "stage"
    (stage / staged).parent.mkdir(parents=True)
    (stage / staged).write_text(SEALED_TEST)
    planning = make_plan(tmp_path / "plan", "standard")
    declare_test_command(planning, *command)
    return SimpleNamespace(target=target, planning=planning, stage=stage)


def seal_labels(forge, capsys, p, *extra):
    return seal(forge, capsys, p, *extra, run=[*UNITTEST, "-s", "tests/sealed_labels"])


def paths(p):
    return {item["path"] for item in archive(p)["files"]}


def test_seal_makes_sealed_tests_discoverable_by_unittest(forge, capsys, tmp_path):
    # Replays the first-task run of 2026-12-03: `discover -s tests` skipped tests/sealed_labels, which had no __init__.py.
    p = project(tmp_path, *UNITTEST, "-s", "tests")
    (p.stage / "tests/sealed_labels/deeper").mkdir()
    (p.stage / "tests/sealed_labels/deeper/test_nested_sealed.py").write_text(
        SEALED_TEST.replace("class Acceptance", "class Nested"))
    code, result = seal_labels(forge, capsys, p)
    assert code == 0, result
    assert result["tests_per_requirement"] == {"REQ-001": 4} and "warnings" not in result, result
    assert paths(p) == {"tests/sealed_labels/__init__.py", "tests/sealed_labels/deeper/__init__.py", LABELS,
                        "tests/sealed_labels/deeper/test_nested_sealed.py"}
    fix_source(p)
    code, result = reveal(forge, capsys, p)
    assert code == 0, result
    assert (p.target / "tests/sealed_labels/__init__.py").read_text().startswith("# nicodeen-sealed: ")
    ran = subprocess.run([*UNITTEST, "-s", "tests"], cwd=p.target, capture_output=True, text=True)
    assert ran.returncode == 0 and "Ran 5 tests" in ran.stderr, ran.stderr
    code, result = sealed(forge, capsys, p, "run")
    assert code == 0 and result["outcome"] == "passed" and "Ran 4 tests" in result["stderr_tail"], result
    (p.target / "tests/sealed_labels/__init__.py").write_text("")  # Added package files are sealed bytes too.
    code, result = sealed(forge, capsys, p, "run")
    assert code == 1 and result["error_code"] == "sealed-test-edited", result


def test_reseal_after_reveal_keeps_the_package(forge, capsys, tmp_path):
    p = project(tmp_path, *UNITTEST, "-s", "tests")
    assert seal_labels(forge, capsys, p)[0] == 0
    fix_source(p)
    assert reveal(forge, capsys, p)[0] == 0
    # A sealed test proved wrong: a fresh author restages it, and the plan reseals over the revealed folder.
    (p.stage / "tests/sealed_labels").mkdir(parents=True)
    (p.stage / LABELS).write_text(SEALED_TEST)
    code, result = seal_labels(forge, capsys, p, "--reseal-reason", "REQ-001 example fixed")
    assert code == 0 and "warnings" not in result, result
    assert paths(p) == {"tests/sealed_labels/__init__.py", LABELS}
    code, result = sealed(forge, capsys, p, "reveal")
    assert code == 0, result
    code, result = sealed(forge, capsys, p, "run")
    assert code == 0 and result["outcome"] == "passed", result


@pytest.mark.parametrize("case,options,staged,reason", [
    ("start", ("-s", "src"), LABELS, "discovery starts in `src`"),
    ("above", (), LABELS, "a folder above its sealed folder has no `__init__.py`"),
    ("top", ("-s", "tests", "-t", "."), LABELS, "a folder above its sealed folder has no `__init__.py`"),
    ("nested", ("-s", "tests"), "tests/sealed_suite/sealed_labels/test_labels_sealed.py",
     "a folder above its sealed folder has no `__init__.py`"),
    ("pattern", ("-s", "tests", "-p", "*_test.py"), LABELS, "the pattern `*_test.py` skips its name"),
    ("name", ("-s", "tests"), "tests/sealed_labels/test-labels-sealed.py", "its name is not a module name"),
    ("helper", ("-s", "tests"), LABELS,
     "a sealed file imports a module beside it by its top-level name, which fails once their folder is a package"),
    ("names", ("-s", "tests", "-k", "labels"), LABELS, "the `-k` option may skip its tests"),
])
def test_seal_warns_when_discovery_misses_sealed_tests(forge, capsys, tmp_path, case, options, staged, reason):
    p = project(tmp_path, *UNITTEST, *options, staged=staged)
    folder = staged.rsplit("/", 1)[0]
    if case == "helper":
        (p.stage / folder / "helpers.py").write_text("EXPECTED = 'aDA'\n")
        (p.stage / staged).write_text("from helpers import EXPECTED\n" + SEALED_TEST)
    code, result = seal(forge, capsys, p, run=[sys.executable, "-m", "pytest", folder])
    assert code == 0, result
    assert result["warnings"] == [f"The plan's test_command will not run 1 sealed test file: {reason}."], result
    assert "sealed_" not in json.dumps(result) and "labels-sealed" not in json.dumps(result), result
    assert all(path.startswith(folder + "/") for path in paths(p)), paths(p)


RERUN = ("import subprocess\nimport sys\nimport unittest\n\n\nclass Whole(unittest.TestCase):\n"
         "    def test_suite_passes(self):  # nicodeen-req: REQ-001\n"
         "        ran = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'])\n"
         "        self.assertEqual(ran.returncode, 0)\n")
LOOP = ("The plan's test_command reaches 1 sealed test file holding every word of that command and calling no skip, a "
        "match by text alone; a test that starts the command inside its own run starts another each run, so have the "
        "author make the nested run skip it, then seal again.")


@pytest.mark.parametrize("guard", ["", "        if 'NESTED' in __import__('os').environ:\n            self.skipTest('nested')\n"])
def test_seal_warns_when_a_sealed_test_reruns_the_command_that_reaches_it(forge, capsys, tmp_path, guard):
    # The packages seal adds let a sealed test that runs the whole suite reach itself again in that nested run.
    p = project(tmp_path, *UNITTEST, "-s", "tests")
    source = RERUN.replace("REQ-001\n", "REQ-001\n" + guard, 1)
    (p.stage / "tests/sealed_labels/test_whole_sealed.py").write_text(source)
    code, result = seal_labels(forge, capsys, p)
    assert code == 0, result
    assert result.get("warnings", []) == ([] if guard else [LOOP]), result


def test_existing_packages_are_used_not_sealed(forge, capsys, tmp_path):
    p = project(tmp_path, *UNITTEST)
    (p.target / "tests/__init__.py").write_text("")
    git(p.target, "add", "-A")
    git(p.target, "commit", "-qm", "package")
    (p.stage / "tests/sealed_labels/__init__.py").write_text("LABELS = 'sealed'\n")
    code, result = seal(forge, capsys, p, run=[sys.executable, "-m", "pytest", "tests/sealed_labels"])
    assert code == 0 and "warnings" not in result, result
    [package] = [item for item in archive(p)["files"] if item["path"].endswith("__init__.py")]
    assert package["path"] == "tests/sealed_labels/__init__.py" and len(paths(p)) == 2


def test_sealed_run_discovery_reaches_every_sealed_test(forge, capsys, tmp_path):
    # Discovery from an ancestor used to pass the sealed gate without entering the sealed folder.
    p = project(tmp_path, sys.executable, "-m", "pytest", "tests")
    code, result = seal(forge, capsys, p, run=[*UNITTEST, "-s", "tests"])
    assert code == 0 and "warnings" not in result, result
    assert paths(p) == {"tests/sealed_labels/__init__.py", LABELS}
    fix_source(p)
    assert reveal(forge, capsys, p)[0] == 0
    code, result = sealed(forge, capsys, p, "run")
    assert code == 0 and "Ran 3 tests" in result["stderr_tail"], result


@pytest.mark.parametrize("options,staged,reason", [
    (("-s", "tests"), "tests/acceptance/sealed_labels/test_labels_sealed.py",
     "a folder above its sealed folder has no `__init__.py`"),
    (("-s", "tests/sealed_labels", "-p", "*_check.py"), LABELS, "the pattern `*_check.py` skips its name"),
])
def test_sealed_run_discovery_that_misses_a_sealed_test_is_refused(forge, capsys, tmp_path, options, staged, reason):
    p = project(tmp_path, sys.executable, "-m", "pytest", "tests", staged=staged)
    code, result = seal(forge, capsys, p, run=[*UNITTEST, *options])
    assert code == 1 and result["error_code"] == "sealed-run-uncovered", result
    assert result["reasons"] == [f"1 sealed test file: {reason}"] and p.stage.exists(), result
    assert "sealed_labels" not in json.dumps(result), result


@pytest.mark.parametrize("argv,found", [
    ("python -m unittest discover -s tests", {"start": "tests"}),
    ("python3 -m unittest Discover tests *_test.py .", {"start": "tests", "pattern": "*_test.py", "top": "."}),
    ("py -3 -m unittest discover --start-directory=tests -ptest_*.py -t .",
     {"start": "tests", "pattern": "test_*.py", "top": "."}),
    ("python -m unittest discover --start tests --pat check_*.py", {"start": "tests", "pattern": "check_*.py"}),
    ("python -munittest", {}),
    ("python -m unittest -v -k labels", {"names": "labels"}),
    ("python -X dev -m unittest discover -s tests", {"start": "tests"}),
    ("uv run --with pytest python -m unittest discover -s tests", {"start": "tests"}),
    ("coverage run --source src --branch -m unittest discover -s tests", {"start": "tests"}),
    ("python -m coverage run -m unittest discover -s tests", {"start": "tests"}),
    ("python -m unittest tests.test_labels", None),
    ("python -m pytest -m unittest", None),
    ("pytest -m unittest tests", None),
    ("coverage run tests/run.py -m unittest", None),
    ("python -c 'import unittest' -m unittest", None),
    ("python manage.py test", None),
])
def test_unittest_discovery_is_read_from_its_command(forge, argv, found):
    assert forge.sealed._discovery_run(shlex.split(argv)) == found


def test_sealed_skip_stays_a_blocking_flag(forge, capsys, tmp_path):
    # The reviewed outcome of that run: a skip inside a sealed test can hide a check that never ran, and the scan
    # cannot tell a recursion guard from such a skip, so it blocks until justified; the sealed test is never edited.
    target = repository(tmp_path / "repo")
    planning = make_plan(tmp_path / "plan")
    path = target / "tests/sealed_labels/test_labels_sealed.py"
    path.parent.mkdir(parents=True)
    path.write_text(SEALED_TEST.replace(
        "    def test_case(self):",
        "    def test_guard(self):  # nicodeen-req: REQ-001\n        self.skipTest('recursion guard')\n\n"
        "    def test_case(self):"))
    code, payload = invoke(forge, capsys, "integrity-scan", "--planning-dir", planning, "--target-dir", target,
                           "--base", "HEAD")
    assert code == 1 and not payload["success"], payload
    [flag] = [flag for flag in payload["flags"] if flag["kind"] == "test-skip"]
    assert flag["path"] == "tests/sealed_labels/test_labels_sealed.py" and flag["blocking"]
    assert payload["unjustified"] == [flag["id"]]
