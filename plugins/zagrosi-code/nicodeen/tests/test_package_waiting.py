"""A project can make its installs wait with new releases. Nothing here aims at a version that such an install refuses."""

import datetime

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    KEPT,
    PYTHON,
    Desk,
    made,
    made_for_python,
    npm_lock,
    said,
    step_of,
    uv_lock,
)
from runtime_support import load_runtime

VERSIONS = {**KEPT, "1.2.0": "2026-12-21"}
SHOP = {"name": "shop", "license": "MIT", "dependencies": {"helper": "^1.0.0"}}
OF_NPM = {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}
OF_PYTHON = {"pyproject.toml": PYTHON % '"helper>=1"', "uv.lock": uv_lock(helper="1.0.3")}
# For each file and setting, a week in its own words, and the words that let one package out.
NPM = {
    "minimumReleaseAge": ("pnpm-workspace.yaml", "minimumReleaseAge: 10080 # a week\n", ("minimumReleaseAgeExclude:\n- helper\n", "minimumReleaseAgeExclude:\n- 'other'\n- 'helper@1.1.9 || 1.2.0'\n")),
    "npmMinimalAgeGate": (".yarnrc.yml", "npmMinimalAgeGate: 1w\n", ("npmPreapprovedPackages:\n- helper\n", "npmPreapprovedPackages:\n- help*@^1.2.0\n")),
    "min-release-age": (".npmrc", "min-release-age = 7 ; days\n", ("min-release-age-exclude[]=other\nmin-release-age-exclude[]=help*\n",)), "before": (".npmrc", "before=2026-12-17\n", ()),
    "minimum-release-age": (".npmrc", "minimum-release-age=10080\n", ("minimum-release-age-exclude[]=helper\n",)),
    "install.minimumReleaseAge": ("bunfig.toml", "[install]\nminimumReleaseAge = 604800\n", ('minimumReleaseAgeExcludes = ["helper"]\n',))}
PYPI = {
    "exclude-newer": ("uv.toml", 'exclude-newer = "7 days"\n', ("exclude-newer-package = { helper = false }\n", 'exclude-newer-package = { helper = "2026-12-22T00:00:00Z" }\n')),
    "solver.min-release-age": ("poetry.toml", "[solver]\nmin-release-age = 7\n", ('min-release-age-exclude = ["Helper"]\n',)), "strategy.exclude-newer": ("pdm.toml", '[strategy]\nexclude-newer = "7d"\n', ()),
    "tool.uv.exclude-newer": ("pyproject.toml", '[tool.uv]\nexclude-newer = "P7D"\n', ("[tool.uv.exclude-newer-package]\nhelper = false\n",)),
    "tool.pdm.resolution.exclude-newer": ("pyproject.toml", '[tool.pdm.resolution]\nexclude-newer = "2026-12-17"\n', ('[tool.pdm.resolution.exclude-newer-override]\nhelper = "1d"\n',))}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    return Desk(forge, tmp_path, monkeypatch, capsys)


def project(ecosystem, file="", text=""):
    """A project with this text in one of its files, and what its registry answers."""
    files = OF_NPM if ecosystem == "npm" else OF_PYTHON
    versions = {number: at if ecosystem == "npm" else (at, None) for number, at in VERSIONS.items()}
    return {**files, **({file: files.get(file, "") + text} if file else {})}, made(versions=VERSIONS) if ecosystem == "npm" else made_for_python("helper", versions)


CASES = [(ecosystem, setting, file, text, spared) for ecosystem, table in (("npm", NPM), ("pypi", PYPI)) for setting, (file, text, spared) in table.items()]


@pytest.mark.parametrize("ecosystem,setting,file,text,spared", CASES, ids=[row[1] for row in CASES])
def test_no_plan_aims_at_a_version_that_the_project_waits_with(desk, ecosystem, setting, file, text, spared):
    files, answers = project(ecosystem, file, text)
    desk.write(files)
    report = desk("upgrade", "helper", answers=answers)
    assert report["target"] == "1.1.0" and len(report["left_out"]) == 1, report
    key = setting.rpartition(".")[2]
    assert f"1.2.0 is newer than 1.1.0, but not yet a version to move to: it came out on 2026-12-21 10:00 UTC, and {key} in {file} takes nothing newer than 2026-12-17" in report["left_out"][0]
    assert "1.1.0" in str(desk("outdated", answers=answers)) and "1.2.0" not in str(desk("outdated", answers=answers)["together"])
    for words in spared:
        desk.write({file: files[file] + words})
        report = desk("upgrade", "helper", answers=answers)
        assert report["target"] == "1.2.0" and report["left_out"] == [], (words, report)


@pytest.mark.parametrize("value,days", [("3d", 3), ("36 hours", 1.5), ("1 week, 2 days", 9), ("P1W", 7), ("PT48H", 2), ("P1DT12H", 1.5), ("4320m", 3), ("2wks", 14), ("0", None), ("false", None), ("0.5", 0.5)])
def test_every_way_to_write_a_time(forge, value, days):
    assert forge.waiting_times._span(value, "d") == (days and datetime.timedelta(days=days))


@pytest.mark.parametrize("value", ["2026-12-17", "2026-12-17T00:00:00Z", "2026-12-17T01:00:00+01:00", datetime.date(2026, 12, 17), datetime.datetime(2026, 12, 17)])
def test_every_way_to_write_a_moment(forge, value):
    assert forge.waiting_times._span(value, "") == datetime.datetime(2026, 12, 17, tzinfo=datetime.UTC)


@pytest.mark.parametrize("value", ["3 months", "${DAYS}", "soon", "[7]", "1.2.3", "9" * 400, "P1M"])
def test_a_time_that_nobody_understands_is_named(desk, value):
    files, answers = project("npm", ".npmrc", f"min-release-age={value}\n")
    desk.write(files)
    gap = ".npmrc says how long to wait with new releases in a way that is not understood here"
    for command in (("upgrade", "helper"), ("outdated",)):
        assert gap in desk(*command, answers=answers)["gaps"]
    assert desk("upgrade", "helper", answers=answers)["target"] == "1.2.0" and gap in desk("check", "helper", answers=answers)["gaps"]


def test_a_new_package_is_judged_in_the_version_that_an_install_takes(desk):
    files, _ = project("npm", "pnpm-workspace.yaml", "minimumReleaseAge: 10080\n")
    desk.write(files)
    answers = made("gadget", VERSIONS)
    row = desk.check("gadget", answers=answers)
    assert (row["version"], row["verdict"]) == ("1.1.0", "fine"), row
    row = desk.check("gadget@1.2.0", answers=answers)
    assert (row["version"], row["verdict"], row["instead"]) == ("1.2.0", "look first", "1.1.0") and "an install here passes over 1.2.0, unless the user makes it an exception: it came out on 2026-12-21" in row["why"], row
    row = desk.check("gadget@^1.2.0", answers=answers)  # Nothing else fits, so an install says so itself.
    assert (row["version"], row["verdict"]) == ("1.2.0", "look first")


def test_a_version_that_got_in_although_the_project_waits(forge, tmp_path, monkeypatch, capsys):
    """Another tool may have written the lockfile, which goes by nothing of this."""
    step = step_of(Desk(forge, tmp_path, monkeypatch, capsys))
    files, answers = project("pypi", "uv.toml", 'exclude-newer = "7 days"\n')
    verdicts, text = said(step(files, {"uv.lock": uv_lock(helper="1.2.0")}, answers=answers))
    assert verdicts == {"pypi:helper": "look first"} and "exclude-newer in uv.toml takes nothing newer than 2026-12-17 12:00 UTC" in text
    assert "exclude-newer" not in said(step(files, {"uv.lock": uv_lock(helper="1.1.0")}, answers=answers))[1]


def test_a_step_that_somebody_asked_for_says_that_the_install_refuses_it(desk):
    files, answers = project("npm", ".npmrc", "min-release-age=7\n")
    desk.write(files)
    [step] = desk("upgrade", "helper", "--to", "1.2.0", answers=answers)["steps"]
    assert step["to"] == "1.2.0" and "an install here passes over 1.2.0" in step["look_first"][0], step


@pytest.mark.parametrize("file,text,reaches", [("docs/.npmrc", "min-release-age=7\n", False), ("docs/pnpm-workspace.yaml", "minimumReleaseAge: 10080\n", False), (".npmrc", "min-release-age=7\n", True)])
def test_a_setting_counts_for_the_installs_of_its_own_folder(desk, file, text, reaches):
    files, answers = project("npm", file, text)
    answers |= made("gadget", VERSIONS)
    docs = {"name": "docs", "dependencies": {"gadget": "1.0.0"}}
    desk.write({**files, "docs/package.json": docs, "docs/package-lock.json": npm_lock(docs, {"gadget": "1.0.0"})})
    assert desk("upgrade", "helper", answers=answers)["target"] == ("1.1.0" if reaches else "1.2.0")
    assert desk("upgrade", "gadget", answers=answers)["target"] == ("1.2.0" if reaches else "1.1.0")


@pytest.mark.parametrize("name,reaches", [("uv.toml", True), ("poetry.toml", False)])
def test_uv_goes_by_the_settings_of_the_folders_above(desk, name, reaches):
    files, answers = project("pypi")
    text = 'exclude-newer = "7 days"\n' if name == "uv.toml" else "[solver]\nmin-release-age = 7\n"
    desk.write({name: text, "pyproject.toml": "[tool.other]\n", **{f"api/{file}": content for file, content in files.items()}})
    assert desk("upgrade", "helper", answers=answers)["target"] == ("1.1.0" if reaches else "1.2.0")


def test_an_install_takes_a_version_for_the_files_that_came_in_time(desk):
    """A publisher uploads the files of one version one after the other, and people set the limit to the minute in which they came."""
    files, answers = project("pypi", "pyproject.toml", '[tool.uv]\nexclude-newer = "7 days"\n[tool.uv.exclude-newer-package]\nhelper = "2026-12-21T10:01:00Z"\n')
    release = answers["pypi helper"]["releases"]["1.2.0"]
    release.append({**release[0], "filename": "helper-1.2.0-2.whl", "upload_time_iso_8601": "2026-12-21T10:01:20.000000Z"})
    desk.write(files)
    assert desk("upgrade", "helper", answers=answers)["target"] == "1.2.0"
    del release[0]
    assert desk("upgrade", "helper", "--fresh", answers=answers)["target"] == "1.1.0"


def test_a_setting_for_one_package_alone(desk):
    files, answers = project("pypi", "uv.toml", '[exclude-newer-package]\nhelper = "7 days"\n')
    desk.write(files)
    assert desk("upgrade", "helper", answers=answers)["target"] == "1.1.0"
    desk.write({"uv.toml": '[exclude-newer-package]\nother = "7 days"\n'})
    assert desk("upgrade", "helper", answers=answers)["target"] == "1.2.0"


def test_a_time_longer_than_any_calendar(desk):
    """Somebody took minutes for milliseconds, so the project waits for ever."""
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.0"}), "pnpm-workspace.yaml": "minimumReleaseAge: 2592000000\n"})
    report = desk("outdated", answers=made(versions={"1.0.0": "2020-01-01", "1.1.0": "2026-01-01"}))
    assert not report.get("error") and [(row["package"], row["newest"]) for row in report["waiting"]] == [("npm:helper", "1.1.0")], report
