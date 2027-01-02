"""What the end of a step may not get wrong: what moved since when, what lies on the disk without a lockfile's word, and what the checks said."""

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import PYTHON, Desk, npm_lock, uv_lock
from runtime_support import load_runtime
from test_package_steps import MANIFEST, RUNNER, begin, copy, move, results, runs
from test_undo import git

IGNORED = "node_modules/\n.venv/\nvenv/\nunit.txt\nlint.txt\n"
OK, BAD = "0 12 passed in 0.10s", "1 3 failed, 9 passed in 0.10s"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    made = Desk(forge, tmp_path, monkeypatch, capsys)
    made.write({"runner.py": RUNNER, ".gitignore": IGNORED, "unit.txt": OK})
    git(made.root, "init", "-q", "-b", "main")
    return made


def commit(desk, files, message="state"):
    desk.write(files)
    git(desk.root, "add", "-A")
    git(desk.root, "commit", "-qm", message)


def shop(version="1.0.0"):
    """An npm project with one package from the registry, installed."""
    manifest = {"name": "shop", "dependencies": {"helper": f"^{version}"}}
    return {"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": version, "deep": "3.0.0"}), **copy("helper", version)}


def installed(name, version, folder=".venv", needs=()):
    """A package in a virtual environment, with what it says that it requires."""
    head = f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\n" + "".join(f"Requires-Dist: {need}\n" for need in needs)
    return {f"{folder}/lib/python3.12/site-packages/{name}-{version}.dist-info/METADATA": f"{head}\nRequires-Dist: nothing-in-the-text\n"}


def drop(desk, *names, folder=".venv"):
    for name in names:
        place, = (desk.root / folder).glob(f"lib/*/site-packages/{name}-*")
        (place / "METADATA").unlink()
        place.rmdir()


def test_the_projects_own_package_is_no_old_copy_of_the_published_one(desk):
    """Something in the lockfile needs the published version of a package that this workspace builds itself."""
    shared, web = {**MANIFEST, "workspaces": ["packages/*"]}, {"name": "web", "version": "1.0.0"}
    lock = npm_lock(shared, {"helper": "1.0.0"})
    lock["packages"] |= {"packages/web": web, "node_modules/web": {"resolved": "packages/web", "link": True},
                         "node_modules/helper/node_modules/web": {"version": "0.9.0", "resolved": "https://registry.npmjs.org/web/-/web-0.9.0.tgz"}}
    commit(desk, {"package.json": shared, "package-lock.json": lock, "packages/web/package.json": web, **copy("helper", "1.0.0"), **copy("web", "1.0.0")})
    report = begin(desk, "unit")
    assert report["success"] and "not_installed" not in report, report


def test_a_requirements_file_that_was_never_installed_here(desk):
    """A library keeps the exact versions for its documentation in a file, which its own environment knows nothing of."""
    commit(desk, {"pyproject.toml": PYTHON % '"certifi"', "docs/requirements.txt": "certifi==2024.2.2\nsphinx==7.1.0\n", **installed("certifi", "2026.1.4")})
    report = begin(desk, "unit")
    assert report["success"] and report["gaps"] == [
        "docs/requirements.txt names other versions than the environment here holds (certifi 2026.1.4 instead of 2024.2.2). If the checks go by that file, install it and begin again"], report
    desk.write({"docs/requirements.txt": "certifi==2025.1.1\nsphinx==7.1.0\n"})
    report = desk("step", "end")
    assert report["success"] and report["not_installed"] == [] and report["gaps"][-1] == (
        "docs/requirements.txt names other versions than the checks ran with (certifi 2026.1.4 instead of 2025.1.1), so they say nothing about those"), report


def test_a_tool_with_a_lockfile_of_its_own_says_what_stands_in_the_environment(desk):
    commit(desk, {"pyproject.toml": PYTHON % '"certifi"', "uv.lock": uv_lock(certifi="2026.1.4"), "docs/requirements.txt": "certifi==2024.2.2\n", **installed("certifi", "2026.1.4")})
    assert begin(desk, "unit")["gaps"] == []
    desk.write(installed("certifi", "2025.6.1"))
    drop_one = desk.root / ".venv/lib/python3.12/site-packages/certifi-2026.1.4.dist-info"
    (drop_one / "METADATA").unlink()
    drop_one.rmdir()
    assert begin(desk, "unit")["not_installed"] == ["certifi 2025.6.1 instead of 2024.2.2 or 2026.1.4"]


def test_an_end_after_the_commit_tells_nothing_twice(desk):
    """The step before was committed after its end, and the command of this one moved nothing."""
    commit(desk, shop())
    begin(desk, "unit")
    move(desk)
    assert desk("step", "end")["next_action"].startswith("Commit the manifest, the lockfile")
    git(desk.root, "commit", "-qam", "first step")
    first = git(desk.root, "rev-parse", "HEAD").strip()
    report = desk("step", "end")
    assert report["success"] and report["unchanged"] and report["moved"] == report["gone"] == [] and report["began"]["commit"] == first[:12]
    assert "there is no step to commit" in report["next_action"] and "Commit the" not in report["next_action"]
    move(desk, "3.0.0")
    report = desk("step", "end")
    assert report["began"]["commit"] == first[:12] and [row["to"] for row in report["moved"]] == ["3.0.0"]


def test_a_step_that_was_taken_back_can_begin_again(desk):
    commit(desk, shop())
    begin(desk, "unit")
    move(desk)
    assert desk("step", "end")["success"]
    git(desk.root, "restore", ".")
    desk.write(copy("helper", "1.0.0"))
    assert begin(desk, "unit")["success"]
    move(desk, "1.0.4")
    assert "packages have moved since" in begin(desk, "unit")["error"]


def test_versions_that_stayed_are_not_what_a_package_moved_from(desk):
    def held(*versions):
        lock = npm_lock(MANIFEST, {"helper": "1.0.0"})
        for number, version in enumerate(versions):
            lock["packages"][f"node_modules/{'helper/' * bool(number)}{'node_modules/' * bool(number)}{'x/node_modules/' * (number > 1)}ms"] = {"version": version}
        return {"package.json": MANIFEST, "package-lock.json": lock}

    commit(desk, {**held("2.0.0", "2.1.1", "2.1.2"), **copy("helper", "1.0.0"), **copy("ms", "2.0.0")})
    begin(desk, "unit")
    desk.write(held("2.0.0", "2.1.3"))
    assert desk("step", "end")["moved"] == [{"package": "npm:ms", "from": ["2.1.1", "2.1.2"], "to": "2.1.3"}]
    git(desk.root, "commit", "-qam", "step")
    desk.write(held("2.0.0", "2.1.3", "2.2.0"))
    assert desk("step", "end")["moved"] == [{"package": "npm:ms", "from": [], "to": "2.2.0"}]


def test_the_first_cause_of_a_long_failure_is_shown(desk):
    commit(desk, shop())
    begin(desk, "unit", "unit")
    move(desk)
    desk.write({"unit.txt": "1 compiling\n\x1b[31msrc/a.ts(3,10): error TS2305: 'helper' has no exported member 'x'\x1b[0m\n" + "a line that says little\n" * 300 + "found 1 error"})
    row, = desk("step", "end")["checks"]
    assert row["first"] == ["src/a.ts(3,10): error TS2305: 'helper' has no exported member 'x'", "found 1 error"] and "TS2305" not in row["said"][-1000:]
    text = desk("step", "end", text=True)
    assert "\n  src/a.ts(3,10): error TS2305: 'helper' has no exported member 'x'\n  …\n  a line that says little\n" in text and text.count("found 1 error") == 1


def test_what_the_checks_call_deprecated_now_is_listed(desk):
    old, new = "(node:311) [DEP0040] DeprecationWarning: The `punycode` module is deprecated.", "a.py:3: DeprecationWarning: helper.run() goes away in 3.0, use helper.go()"
    commit(desk, shop())
    desk.write({"unit.txt": f"{OK}\n{old}"})
    begin(desk, "unit")
    move(desk)
    desk.write({"unit.txt": f"{OK}\n{old.replace('311', '97')}\n{new}\n" + "\n".join(f"deprecated: way {word}" for word in "abcdef")})
    row, = desk("step", "end")["checks"]
    assert row["result"] == "passes" and row["deprecated"][0] == new and len(row["deprecated"]) == 5 and row["deprecated_more"] == 2 and "said" not in row
    git(desk.root, "commit", "-qam", "step")
    move(desk, "3.0.0")
    assert "deprecated" not in desk("step", "end")["checks"][0]


def test_a_test_run_without_a_count_says_so(desk):
    commit(desk, {**shop(), "npm-test.py": "print('all good')\n"})
    commands = [f'{runs("x").split()[0]} npm-test.py # {name}' for name in ("npm test", "ruff check tests")]
    desk("step", "begin", "--check", commands[0], "--check", commands[1])
    move(desk)
    rows = desk("step", "end")["checks"]
    assert [row.get("why", "") for row in rows] == ["it does not say how many tests it ran, so nobody can tell whether some are gone", ""]


# By tool, the lockfile with these versions and the command that takes attrs and py off the disk.
LOCKED = {
    "uv": ("uv.lock", lambda versions: uv_lock(**versions), "uv pip uninstall attrs py"),
    "poetry": ("poetry.lock", lambda versions: "# This file is automatically @generated by Poetry 2.5.3\n" + "".join(
        f'[[package]]\nname = "{name}"\nversion = "{version}"\noptional = false\ngroups = ["main"]\n\n' for name, version in versions.items())
        + '[metadata]\nlock-version = "2.1"\npython-versions = ">=3.11"\ncontent-hash = "x"\n', "poetry run python -m pip uninstall -y attrs py"),
    "pdm": ("pdm.lock", lambda versions: '[metadata]\ngroups = ["default"]\nlock_version = "4.5.0"\n\n' + "".join(
        f'[[package]]\nname = "{name}"\nversion = "{version}"\n\n' for name, version in versions.items()), "pdm sync --clean"),
    "pipenv": ("Pipfile.lock", lambda versions: {"_meta": {"sources": [{"name": "pypi", "url": "https://pypi.org/simple", "verify_ssl": True}]},
                                               "default": {name: {"version": f"=={version}"} for name, version in versions.items()}, "develop": {}},
               "pipenv run python -m pip uninstall -y attrs py"),
    "pip": ("requirements.txt", lambda versions: "# This file is autogenerated by pip-compile\n#    pip-compile\n" + "".join(f"{name}=={version}\n    # via pytest\n" for name, version in versions.items()),
            "python -m pip uninstall -y attrs py")}
OLD, NEW = {"pytest": "7.1.3", "attrs": "26.1.0", "py": "1.11.0"}, {"pytest": "7.4.4"}


def python_step(desk, tool, folder=""):
    """A step to a pytest that needs neither attrs nor py any more, with the new version installed."""
    file, lock, command = LOCKED[tool]
    place = f"{folder}/" if folder else ""
    manifest = {"Pipfile": '[packages]\npytest = "*"\n'} if tool == "pipenv" else {"requirements.in": "pytest\n"} if tool == "pip" else {"pyproject.toml": PYTHON % '"pytest"'}
    here = [installed(name, version, f"{place}.venv") for name, version in OLD.items()]
    commit(desk, {**{f"{place}{name}": text for name, text in manifest.items()}, f"{place}{file}": lock(OLD), **{name: text for row in here for name, text in row.items()}})
    assert begin(desk, "unit")["success"]
    drop(desk, "pytest", folder=f"{place}.venv")
    desk.write({f"{place}{file}": lock(NEW), **installed("pytest", "7.4.4", f"{place}.venv")})
    return f"{place}{file}", command


@pytest.mark.parametrize("tool", LOCKED)
def test_what_a_lockfile_gave_up_has_to_leave_the_disk(desk, tool):
    """Python's tools leave it there, so the code that uses it without a word in the manifest passes here and breaks at the next fresh install."""
    file, command = python_step(desk, tool)
    report = desk("step", "end")
    assert report["left_over"] == [{"file": file, "packages": ["attrs 26.1.0", "py 1.11.0"], "command": command}] and report["checks"] == [] and not report["success"], report
    assert report["gone"] == ["pypi:attrs 26.1.0", "pypi:py 1.11.0"] and "run this again" in report["next_action"]
    text = desk("step", "end", text=True)
    assert f"Left over on the disk, though {file} gave it up: attrs 26.1.0, py 1.11.0. To take it away: {command}\n" in text and "No longer locked (2): pypi:attrs 26.1.0; pypi:py 1.11.0\n" in text
    drop(desk, "attrs", "py")
    report = desk("step", "end")
    assert report["success"] and report["left_over"] == [] and report["gone"] == ["pypi:attrs 26.1.0", "pypi:py 1.11.0"]


def test_a_command_for_another_folder_goes_there(desk):
    file, _ = python_step(desk, "uv", "api")
    assert file == "api/uv.lock" and desk("step", "end")["left_over"][0]["command"] == "(cd api && uv pip uninstall attrs py)"


def test_what_a_hand_installed_tool_needs_may_stay(desk):
    python_step(desk, "uv")
    desk.write({**installed("jsonschema", "4.25.0", needs=['attrs>=22.2.0', 'py ; extra == "test"', "Referencing>=0.28"]), **installed("shop", "1.0", needs=["py"])})
    report = desk("step", "end")
    assert report["left_over"][0]["packages"] == ["py 1.11.0"]
    drop(desk, "py")
    report = desk("step", "end")
    assert report["success"] and report["gaps"] == [
        "uv.lock no longer holds attrs 26.1.0, which the disk still has and something may need, so the checks may pass only because of that"], report


@pytest.mark.parametrize("after,left", [("attrs==26.1.0\n", []), ("", ["attrs 26.1.0"])])
def test_what_a_package_of_a_hand_written_list_needs_may_stay(desk, after, left):
    """The app gives attrs up, and jsonschema of the developers' own list needs it: that list only names what somebody thought of."""
    tools = {"requirements-dev.txt": "jsonschema==4.25.0\n", **installed("jsonschema", "4.25.0", needs=["attrs>=22.2.0"])} if after else {}
    commit(desk, tools)
    python_step(desk, "uv")
    drop(desk, "py")
    report = desk("step", "end")
    assert [name for row in report["left_over"] for name in row["packages"]] == left, report
    assert not after or report["gaps"] == ["uv.lock no longer holds attrs 26.1.0, which the disk still has and something may need, so the checks may pass only because of that"]


def test_a_step_from_a_member_with_an_older_lockfile_of_its_own(desk):
    """The step went into the lockfile of the workspace, and the old one never moves."""
    core = PYTHON % '"helper>=1"'
    commit(desk, {"pyproject.toml": '[tool.uv.workspace]\nmembers = ["core"]\n', "uv.lock": uv_lock(helper="1.0"), "core/pyproject.toml": core, "core/uv.lock": uv_lock(helper="0.9"),
                  "core/runner.py": RUNNER, "core/own.txt": OK})
    assert desk("step", "begin", "--check", runs("own"), folder="core")["success"]
    desk.write({"uv.lock": uv_lock(helper="2.0")})
    report = desk("step", "end", folder="core")
    assert report["success"] and [(row["package"], row["to"]) for row in report["moved"]] == [("pypi:helper", "2.0")], report


def test_an_old_environment_beside_that_of_the_tool_counts_for_nothing(desk):
    """uv makes .venv and takes packages away there alone, so nobody can clear up a venv from before with its command."""
    python_step(desk, "uv")
    drop(desk, "attrs", "py")
    desk.write({**installed("attrs", "26.1.0", folder="venv"), **installed("pytest", "7.1.3", folder="venv")})
    report = desk("step", "end")
    assert report["success"] and report["left_over"] == [] and report["not_installed"] == [], report


@pytest.mark.parametrize("tool,refused", [("uv", False), ("poetry", False), ("pipenv", False), ("pdm", True)])
def test_an_environment_that_the_tool_did_not_make(desk, tool, refused):
    """Poetry keeps its own in a folder far away, and a venv in the project may be older than that. PDM takes whichever it finds."""
    file, lock, _ = LOCKED[tool]
    manifest = {"Pipfile": '[packages]\npytest = "*"\n'} if tool == "pipenv" else {"pyproject.toml": PYTHON % '"pytest"'}
    commit(desk, {**manifest, file: lock(NEW), **installed("pytest", "7.1.3", folder="venv")})
    report = begin(desk, "unit")
    assert report["success"] is not refused and report.get("not_installed", []) == ["pytest 7.1.3 instead of 7.4.4"] * refused, report
    assert refused or report["gaps"] == [f"{file} names other versions than the environment here holds (pytest 7.1.3 instead of 7.4.4). If the checks go by that file, install it and begin again"]


@pytest.mark.parametrize("files", [
    installed("attrs", "25.1.0"),  # Another version than the lockfile ever had.
    {"pyproject.toml": PYTHON % '"pytest", "attrs"'},  # Somebody asks for it by name now, whatever else the lockfile lacks then.
    {"uv.lock": uv_lock(**NEW) + '\n[[package]]\nname = "attrs"\nversion = "26.1.0"\nsource = { git = "https://github.com/python-attrs/attrs#0123456789012345678901234567890123456789" }\n'}])
def test_what_did_not_come_from_the_lockfile_is_no_left_over(desk, files):
    python_step(desk, "uv")
    drop(desk, "py", *(["attrs"] if any("attrs-" in name for name in files) else []))
    desk.write(files)
    assert desk("step", "end")["left_over"] == []


def test_a_list_that_somebody_wrote_gives_up_nothing(desk):
    """`requests` asks for urllib3 itself, and a list written by hand does not say so."""
    commit(desk, {"requirements.txt": "requests==2.31.0\nurllib3==1.26.18\n", **installed("requests", "2.31.0", needs=["urllib3<3"]), **installed("urllib3", "1.26.18")})
    assert begin(desk, "unit")["success"]
    drop(desk, "requests")
    desk.write({"requirements.txt": "requests==2.32.5\n", **installed("requests", "2.32.5", needs=["urllib3<3"])})
    report = desk("step", "end")
    assert report["success"] and report["left_over"] == [] and report["gaps"][1:] == [
        "requirements.txt no longer holds urllib3 1.26.18, which the disk still has and something may need, so the checks may pass only because of that"], report


def test_an_environment_above_a_lockfile_may_be_there_for_something_else(desk):
    """Poetry keeps the environments of its projects in a folder of its own, and the root has one for its tools."""
    lock = '[[package]]\nname = "click"\nversion = "%s"\noptional = false\n\n[metadata]\nlock-version = "2.1"\npython-versions = ">=3.11"\ncontent-hash = "x"\n'
    commit(desk, {"backend/pyproject.toml": PYTHON % '"click>=8"', "backend/poetry.lock": lock % "8.1.3", **installed("click", "8.1.7")})
    report = begin(desk, "unit")
    assert report["success"] and "not_installed" not in report and report["gaps"] == [
        "backend/poetry.lock names other versions than the environment here holds (click 8.1.7 instead of 8.1.3). If the checks go by that file, install it and begin again"], report
    desk.write({"backend/poetry.lock": lock % "8.2.0"})
    report = desk("step", "end")
    assert report["success"] and report["not_installed"] == [] and report["left_over"] == [], report
    desk.write(installed("click", "8.1.7", folder="backend/.venv"))  # That one is there for nothing else.
    assert begin(desk, "unit")["not_installed"] == ["click 8.1.7 instead of 8.2.0 in backend"]


BUN = '{\n  "lockfileVersion": 1,\n  "workspaces": {"": {"name": "shop", "dependencies": {"mkdirp": "%s"}}},\n  "packages": {\n    "mkdirp": ["mkdirp@%s", "", {}, "sha512-x"],%s\n  }\n}\n'


@pytest.mark.parametrize("folder", ["node_modules", "node_modules/.bun/node_modules"])
def test_bun_leaves_what_nothing_needs_any_more(desk, folder):
    """npm and yarn take it away with their install. In the hidden folder, where only other packages look, it does no harm to the project's own code."""
    commit(desk, {"package.json": {"name": "shop", "dependencies": {"mkdirp": "0.5.6"}}, "bun.lock": BUN % ("0.5.6", "0.5.6", '\n    "minimist": ["minimist@1.2.8", "", {}, "sha512-y"],'),
                  **copy("mkdirp", "0.5.6"), **copy("minimist", "1.2.8", folder)})
    assert begin(desk, "unit")["success"]
    desk.write({"package.json": {"name": "shop", "dependencies": {"mkdirp": "1.0.4"}}, "bun.lock": BUN % ("1.0.4", "1.0.4", ""), **copy("mkdirp", "1.0.4")})
    row = {"file": "bun.lock", "packages": ["minimist 1.2.8"], "command": "rm -rf node_modules && bun install --frozen-lockfile"}
    assert desk("step", "end")["left_over"] == [row] * (folder == "node_modules")
    desk.write({f"{folder}/minimist/package.json": {"name": "minimist-fork", "version": "1.2.8"}})  # Another package under that name.
    assert desk("step", "end")["success"]


PNPM = "lockfileVersion: '9.0'\n\nimporters:\n  .:\n    dependencies:\n      next:\n        specifier: %s\n        version: %s\n\npackages:\n%s"


@pytest.mark.parametrize("folder", ["node_modules", "node_modules/.pnpm/node_modules"])
def test_a_command_really_takes_away_what_pnpm_left(desk, folder):
    """Up to pnpm 9 an install leaves it for a week, and the same command again does nothing. By default it lies where the project's own code never looks."""
    held = "".join(f"  {name}:\n    resolution: {{integrity: sha512-x}}\n\n" for name in ("next@14.2.35", "busboy@1.6.0"))
    commit(desk, {"package.json": {"name": "shop", "dependencies": {"next": "14.2.35"}}, "pnpm-lock.yaml": PNPM % ("14.2.35", "14.2.35", held), **copy("next", "14.2.35"), **copy("busboy", "1.6.0", folder)})
    assert begin(desk, "unit")["success"]
    desk.write({"package.json": {"name": "shop", "dependencies": {"next": "15.5.31"}}, "pnpm-lock.yaml": PNPM % ("15.5.31", "15.5.31", "  next@15.5.31:\n    resolution: {integrity: sha512-y}\n"),
                **copy("next", "15.5.31")})
    row = {"file": "pnpm-lock.yaml", "packages": ["busboy 1.6.0"], "command": "pnpm install --frozen-lockfile --config.modules-cache-max-age=0"}
    report = desk("step", "end")
    assert report["gone"] == ["npm:busboy 1.6.0"] and report["left_over"] == [row] * (folder == "node_modules") and report["success"] == (folder != "node_modules"), report


@pytest.mark.parametrize("file,text,named", [
    ("requirements.txt", "# This file was autogenerated by uv via the following command:\n#    uv export\nhelper==1.0\n    # via shop\n", True),
    ("docker/requirements.txt", "helper==1.0\n", True), ("requirements.txt", "helper==0.9\n", False), ("requirements.txt", "gadget==1.0\n", False)])
def test_an_export_that_did_not_follow_is_named(desk, file, text, named):
    commit(desk, {"pyproject.toml": PYTHON % '"helper"', "uv.lock": uv_lock(helper="1.0"), file: text, **installed("helper", "1.0")})
    begin(desk, "unit")
    drop(desk, "helper")
    desk.write({"uv.lock": uv_lock(helper="2.0"), **installed("helper", "2.0")})
    gaps = desk("step", "end")["gaps"]
    same = f"{file} held the same versions as uv.lock before and no longer does (helper 1.0 instead of 2.0). If it is written from there, write it again"
    assert [gap for gap in gaps if "held the same" in gap] == [same] * named, gaps
    desk.write({file: text.replace("1.0", "2.0")})
    assert "held the same" not in str(desk("step", "end")["gaps"])


PACKAGES = "Scope: 2 of 3 workspace projects\npackages/a test$ node --test\npackages/b test$ jest\npackages/a test: ℹ tests 2\npackages/a test: ℹ suites 0\npackages/b test: Tests:       %s\npackages/a test: ℹ pass 2\npackages/a test: ℹ fail 0\n"


def test_tests_that_one_of_many_packages_lost_are_counted(desk):
    commit(desk, shop())
    desk.write({"unit.txt": f"0 {PACKAGES % '7 passed, 7 total'}"})
    assert begin(desk, "unit")["checks"][0]["tests"] == {"passed": 9, "failed": 0, "skipped": 0}
    move(desk)
    desk.write({"unit.txt": f"0 {PACKAGES % '5 skipped, 2 passed, 7 total'}"})
    assert results(desk("step", "end"))["unit"] == ("fewer tests", "it ran 4 tests, and 9 before the step")
