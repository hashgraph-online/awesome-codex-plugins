"""What an upgrade plan may never do: end at a bad version, pass over a flawed copy of the same package, or print a command that moves too much or nothing."""

import datetime

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    KEPT,
    NOW,
    PYTHON,
    Desk,
    edits,
    flaw,
    made,
    made_for_python,
    npm_lock,
    uv_lock,
)
from runtime_support import load_runtime

MALWARE = flaw("helper", "2.1.0", known="MAL-2026-1")
TWO = {"1.0.0": "2020-01-01", "2.0.0": "2026-01-01"}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    return Desk(forge, tmp_path, monkeypatch, capsys)


def asking(desk, wanted, packages=None, rest=None, **more):
    """A project that asks for these packages, with what its lockfile holds and other files."""
    manifest = {"name": "shop", "license": "MIT", "dependencies": wanted, **more}
    lock = npm_lock(manifest, packages or {})
    for place, entry in (rest or {}).items():
        name = place.rpartition("node_modules/")[2]
        lock["packages"][place] = {**entry, **({"resolved": f"https://registry.npmjs.org/{name}/-/{name}-{entry['version']}.tgz"} if "version" in entry else {})}
    desk.write({"package.json": manifest, "package-lock.json": lock})


def in_order(text, *words):
    assert [text.find(word) for word in words] == sorted(text.index(word) for word in words), text


@pytest.mark.parametrize("newest,records,more,why", [
    ("2026-12-24", None, {}, "it came out less than a day ago"), (("2026-02-01", {"deprecated": "broken"}), None, {}, "its publisher advises against it"),
    (("2026-02-01", {"engines": {"node": ">=26"}}), None, {"engines": {"node": ">=20"}}, "it needs Node >=26"),
    ("2026-02-01", flaw("helper", "2.1.0"), {}, "it has a known vulnerability"), ("2026-02-01", MALWARE, {}, "OSV lists it as malware")])
def test_the_second_plan_does_not_go_where_the_first_would_not(desk, newest, records, more, why):
    """From the newest good version there is no step, however bad ones lie beyond it."""
    asking(desk, {"helper": "^2.0.0"}, {"helper": "2.0.0"}, **more)
    report = desk("upgrade", "helper", answers=made("helper", {**TWO, "2.1.0": newest}, records))
    assert report["steps"] == [] and report["target"] == "2.0.0" and report["left_out"] == [f"2.1.0 is newer than 2.0.0, but not yet a version to move to: {why}"]
    waits, raises = "look again later" in report["next_action"], "only they can raise that" in report["next_action"]
    assert (waits, raises) == ("Node" not in why, "Node" in why) and "Commit" not in report["next_action"]  # No waiting brings a newer Node.


def test_a_line_without_a_good_version_gets_no_stop(desk):
    asking(desk, {"helper": "^1.0.0"}, {"helper": "1.0.0"})
    versions = {"1.0.0": "2020-01-01", "2.0.0": "2025-01-01", "3.0.0": "2026-01-01"}
    step, = desk("upgrade", "helper", answers=made("helper", versions, flaw("helper", "2.0.0", "3.0.0", known="MAL-2026-1")))["steps"]
    assert (step["to"], step["passes"]) == ("3.0.0", ["2"])


def test_a_package_that_only_has_pre_releases_moves_like_any_other(desk):
    """Parts of OpenTelemetry never had a finished version, and each takes a single version of its API."""
    days = {"1.37.0": "2025-09-01", "1.45.3": "2026-11-01"}
    answers = made_for_python("telemetry-api", days, flaw("telemetry-api", mended="1.45.2", ecosystem="PyPI")) | made_for_python(
        "telemetry-names", {"0.58b0": (days["1.37.0"], ["telemetry-api==1.37.0"]), "0.66b3": (days["1.45.3"], ["telemetry-api==1.45.3"])})
    desk.write({"pyproject.toml": PYTHON % '"telemetry-api>=1.37", "telemetry-names>=0.58b0"', "uv.lock": uv_lock(**{"telemetry-api": "1.37.0", "telemetry-names": "0.58b0"})})
    step, = desk("upgrade", "telemetry-api", answers=answers)["steps"]
    assert (step["to"], step["along"]) == ("1.45.3", {"telemetry-names": "0.66b3"}), step
    assert [step["to"] for step in desk("upgrade", "telemetry-names", answers=answers)["steps"]] == ["0.66b3"]
    assert desk("upgrade", "telemetry-names", "--to", "0.66", answers=answers)["target"] == "0.66b3"


def test_a_pre_release_in_use_goes_on_to_the_next_one(desk):
    """Whoever chose a beta that leaks needs the next beta, and no snapshot, no other release and not the older line that the registry calls the latest."""
    versions = {"5.0.0-beta.25": "2025-01-01", "5.0.0-beta.32": "2026-11-01", "0.0.0-manual.2824fa11": "2026-11-02", "6.0.0-alpha.1": "2026-11-03", "4.24.0": "2026-11-04"}
    asking(desk, {"signin-kit": "^5.0.0-beta.25"}, {"signin-kit": "5.0.0-beta.25"})
    answers = made("signin-kit", versions, flaw("signin-kit", "5.0.0-beta.0", "5.0.0-beta.32", weight="CRITICAL"))
    step, = desk("upgrade", "signin-kit", answers=answers)["steps"]
    assert step["to"] == "5.0.0-beta.32" and step["do"][0]["run"] == ["npm update signin-kit --package-lock-only --ignore-scripts"] and step["mends"]["worst"] == "critical"
    text = desk("outdated", answers=answers, text=True)
    assert "mended in 5.0.0-beta.32 -> 5.0.0-beta.32, together\n" in text and "npm:signin-kit 5.0.0-beta.25 -> 5.0.0-beta.32\n" in text, text


def test_nobody_is_led_to_malware_that_was_asked_for(desk):
    asking(desk, {"helper": "^1.0.0"}, {"helper": "1.0.0"})
    answers = made("helper", {**TWO, "2.1.0": "2026-02-01"}, MALWARE)
    assert "OSV lists helper 2.1.0 as malware" in desk("upgrade", "helper", "--to", "2.1.0", answers=answers)["error"]
    assert desk("upgrade", "helper", "--to", "2", answers=answers)["target"] == "2.0.0"


def test_a_plan_asks_osv_again_about_every_version(desk):
    """What a saved answer of an hour ago did not know yet decides where the plan ends."""
    asking(desk, {"helper": "^2.0.0"}, {"helper": "2.0.0"})
    versions = {**TWO, "2.1.0": "2026-02-01"}
    assert desk("upgrade", "helper", answers=made("helper", versions))["target"] == "2.1.0"
    assert desk("upgrade", "helper", answers=made("helper", versions, MALWARE), now=NOW + datetime.timedelta(hours=1))["steps"] == []


COPY = {"node_modules/react/node_modules/helper": {"version": "1.0.3"}}


@pytest.mark.parametrize("has,steps", [("1.1.0", 0), ("1.0.10", 1)])
def test_a_flawed_copy_that_others_brought_in_is_named_beside_the_projects_own(desk, has, steps):
    asking(desk, {"helper": f"^{has}"}, {"helper": has, "react": "18.3.1"}, COPY)
    answers = made(records=flaw("helper", mended="1.0.5"))
    for report in (desk("upgrade", "helper", answers=answers), desk("outdated", "helper", answers=answers)):
        assert [(row["package"], row["has"]) for row in report["came_along"]["packages"]] == [("npm:helper", "1.0.3")]
        assert report["came_along"]["brought_in_by"] == ["npm ls helper --package-lock-only"] and "Every package that could be checked is at" not in report["next_action"]
    assert len(desk("upgrade", "helper", answers=answers)["steps"]) == steps
    assert "npm:helper came along in other versions (1):" in desk("upgrade", "helper", text=True, answers=answers)
    assert "came_along" not in desk("upgrade", "helper", answers=made(), now=NOW + datetime.timedelta(hours=7))


def test_a_package_that_only_came_along_has_its_own_command(desk):
    asking(desk, {"react": "^18.2.0"}, {"react": "18.3.1", "helper": "1.0.3"})
    assert "run `packages upgrade helper`" in desk("outdated", "helper", answers=made())["error"]


@pytest.mark.parametrize("args", [("upgrade", "helper"), ("outdated",)])
def test_what_came_along_is_judged_before_anybody_installs_it(desk, args):
    asking(desk, {"react": "18.3.1"}, {"react": "18.3.1", "helper": "1.0.3"})
    report = desk(*args, answers=made(records=flaw("helper", mended="1.0.5")) | made("react", {"18.3.1": "2024-04-26"}))
    assert report["came_along"]["do"][0]["run"] == ["npm update helper --package-lock-only --ignore-scripts"]
    in_order(report["next_action"], "`packages step begin`", "the command", "`packages check --changed --base HEAD`", "the install", "`packages step end`")


def beside(desk, name, versions, records=None, more=None, **rest):
    """helper and another package of the same repository, both at 1.0.0."""
    mine = {number: (at, {"repository": "acme/helper", **(entry if isinstance(entry, dict) else {})}) for number, (at, entry) in versions.items()}
    asking(desk, {"helper": "^1.0.0", name: "^1.0.0", **{other: f"^{version}" for other, version in (more or {}).items()}}, {"helper": "1.0.0", name: "1.0.0", **(more or {})}, **rest)
    return made("helper", TWO) | made(name, mine, records)


def test_what_moves_along_has_needs_of_its_own(desk):
    answers = beside(desk, "mate", {"1.0.0": ("2020-01-01", {}), "2.0.0": ("2026-01-01", {"peerDependencies": {"base": "^2"}})}, more={"base": "1.0.0"})
    base = {"1.0.0": "2020-01-01", "2.0.0": "2025-01-01"}
    step, = desk("upgrade", "helper", answers=answers | made("base", base))["steps"]
    assert step["along"] == {"mate": "2.0.0", "base": "2.0.0"} and [(row["package"], row["for"], row["ready"]) for row in step["needs"]] == [("npm:base", "mate", "2.0.0")]
    assert [name for name, _, _ in edits(step)] == ["helper", "mate", "base"]
    assert "  mate, which moves along, needs npm:base ^2" in desk("upgrade", "helper", text=True, answers=answers | made("base", base))
    # What the plan names for others to move to is looked up as well.
    for records, why in ((flaw("base", "2.0.0"), "it has a known vulnerability"), (flaw("base", "2.0.0", known="MAL-2026-1"), "OSV lists it as malware")):
        row, = desk("upgrade", "helper", "--fresh", answers=answers | made("base", base, records))["held_back"]
        assert [(need["package"], need["ready"], need["when"]) for need in row["held_by"]] == [("npm:base", None, f"2.0.0 fits, but {why}")]
    step, = desk("upgrade", "helper", "--fresh", answers=answers | made("base", base, flaw("base")))["steps"]  # The version in use has that one as well.
    assert step["needs"][0]["ready"] == "2.0.0" and any("base 2.0.0 belongs to this step, but look at it too: 2.0.0 still has a known vulnerability" in reason for reason in step["look_first"])
    report = desk("upgrade", "helper", "--fresh", answers=answers | made("base", base) | {"osv npm base": "OSV answered 503"})
    assert not report["success"] and any("known vulnerabilities of base, which may have to move too, could not be asked for" in gap for gap in report["gaps"])


@pytest.mark.parametrize("at,entry,records,moves,said", [
    ("2026-01-01", {"deprecated": "use x"}, None, True, "mate 2.0.0 belongs to this step, but look at it too: "), ("2026-12-24", {}, None, True, "mate 2.0.0 belongs to this step, but look at it too: "),
    ("2026-01-01", {}, flaw("mate", "2.0.0", known="MAL-2026-1"), False, "mate 2.0.0 belongs to this step, but stays where it is: ")])
def test_what_moves_along_is_judged(desk, at, entry, records, moves, said):
    step, = desk("upgrade", "helper", answers=beside(desk, "mate", {"1.0.0": ("2020-01-01", {}), "2.0.0": (at, entry)}, records))["steps"]
    assert any(reason.startswith(said) for reason in step["look_first"]) and ("mate" in step.get("along", {})) == moves and [name for name, _, _ in edits(step)] == ["helper", "mate"][:1 + moves]


def test_an_override_on_what_moves_along_is_named_and_edited(desk):
    asking(desk, {"helper": "^1.0.0"}, {"helper": "1.0.0", "@types/helper": "1.0.0"}, devDependencies={"@types/helper": "^1.0.0"}, overrides={"@types/helper": "1.0.0"})
    answers = made("helper", TWO) | made("@types/helper", {"1.0.0": "2020-01-01", "2.0.3": "2026-01-01"})
    step, = desk("upgrade", "helper", answers=answers)["steps"]
    assert step["pinned_by"] == [{"package": "@types/helper", "file": "package.json", "kind": "overrides", "range": "1.0.0"}]
    assert edits(step) == [("helper", "^1.0.0", "^2.0.0"), ("@types/helper", "^1.0.0", "^2.0.3"), ("@types/helper", "1.0.0", "2.0.3")]
    assert "  @types/helper is forced to 1.0.0 by overrides in package.json: whether that goes is the user's decision" in desk("upgrade", "helper", text=True, answers=answers)


BUN = '{\n  "lockfileVersion": 1,\n  "workspaces": {"": {"name": "shop"}},\n  "packages": {"helper": ["helper@1.0.0", "", {}, "sha512-x"]}\n}\n'


@pytest.mark.parametrize("files,ecosystem,edited,run", [
    ({"package.json": {"dependencies": {"helper": "<2"}}, "package-lock.json": npm_lock({"dependencies": {"helper": "<2"}}, {"helper": "1.0.0"})}, "npm", "<3",
     ["npm install --package-lock-only --ignore-scripts", "npm update helper --package-lock-only --ignore-scripts"]),
    ({"package.json": {"dependencies": {"helper": "<2"}}, "bun.lock": BUN}, "npm", "^2.4.0", ["bun install --lockfile-only --ignore-scripts"]),
    ({"pyproject.toml": '[tool.poetry]\nname = "x"\n[tool.poetry.dependencies]\nhelper = "<2"\n', "poetry.lock": '[[package]]\nname = "helper"\nversion = "1.0.0"\n'}, "pypi", "<3",
     ["poetry lock", "poetry update helper --lock"])])
def test_a_range_that_still_takes_the_old_version_needs_more_than_an_edit(desk, files, ecosystem, edited, run):
    """Every one of these tools keeps what its lockfile holds as long as the range allows that."""
    desk.write(files)
    versions = {"1.0.0": "2020-01-01", "2.4.0": "2026-01-01"}
    move, = desk("upgrade", "helper", answers=made("helper", versions) if ecosystem == "npm" else made_for_python("helper", versions))["steps"][0]["do"]
    assert ([edit["to"] for edit in move["edit"]], move["run"]) == ([edited], run) and "by_hand" not in move


def test_a_command_moves_no_entry_that_is_further_already(desk):
    """npm renews every copy of a name, wherever it stands, so an entry that leads on to a bad version forbids the command."""
    asking(desk, {}, {}, {
        "apps/web": {"name": "web", "dependencies": {"helper": "^1.0.0"}}, "node_modules/web": {"resolved": "apps/web", "link": True}, "node_modules/helper": {"version": "1.0.3"},
        "apps/admin": {"name": "admin", "dependencies": {"helper": "^2.0.0"}}, "node_modules/admin": {"resolved": "apps/admin", "link": True}, "apps/admin/node_modules/helper": {"version": "2.0.0"}},
        workspaces=["apps/*"])
    desk.write({f"apps/{name}/package.json": {"name": name, "dependencies": {"helper": wanted}} for name, wanted in (("web", "^1.0.0"), ("admin", "^2.0.0"))})
    versions = {**KEPT, "2.0.0": "2026-01-01", "2.9.0": "2026-02-01"}
    first = desk("upgrade", "helper", answers=made(versions=versions, records=flaw("helper", "2.9.0")))["steps"][0]
    assert first["to"] == "1.1.0" and first["do"] == [{
        "lockfile": "package-lock.json", "edit": [{"file": "apps/web/package.json", "kind": "dependencies", "name": "helper", "from": "^1.0.0", "to": "^1.1.0"}],
        "run": ["npm install --package-lock-only --ignore-scripts"], "then_install": "npm ci"}]


def test_copies_that_a_command_renews_as_well_are_named(desk):
    asking(desk, {"helper": "^1.0.0"}, {"helper": "1.0.10", "react": "18.3.1"}, COPY)
    move, = desk("upgrade", "helper", answers=made())["steps"][0]["do"]
    assert move["run"] == ["npm update helper --package-lock-only --ignore-scripts"] and move["renews_too"] == ["helper 1.0.3"]
    assert "  which renews other copies too, inside the ranges that ask for them: helper 1.0.3" in desk("upgrade", "helper", text=True, answers=made())


@pytest.mark.parametrize("version,holds", [("1.0.5", False), ("1.0.3", True)])
def test_an_override_for_the_copy_of_one_parent_leaves_the_commands(desk, version, holds):
    """It may be what holds the flawed copy, unless it asks for another version than this one."""
    asking(desk, {"react": "18.3.1"}, {"react": "18.3.1", "helper": "1.0.3"}, overrides={"@acme/ui": {"helper": version}})
    along = desk("upgrade", "helper", answers=made(records=flaw("helper", mended="1.0.5")))["came_along"]
    assert bool(along["forced"]) == holds == ("how" in along["packages"][0]) and along["brought_in_by"] == ["npm ls helper --package-lock-only"] and along["do"][0]["run"]


def test_an_edit_that_moves_a_package_stands_alone(desk):
    """The peer range of another member takes the new version, so nothing is left to do for it."""
    desk.write({"package.json": {"workspaces": ["*"]}, "web/package.json": {"name": "web", "dependencies": {"helper": "^1.0.0"}}, "ui/package.json": {"name": "ui", "peerDependencies": {"helper": "^1"}},
                "bun.lock": BUN.replace('"": {"name": "shop"}', '"": {"name": "shop"}, "web": {"name": "web", "dependencies": {"helper": "^1.0.0"}}, "ui": {"name": "ui"}')})
    move, = desk("upgrade", "helper", answers=made())["steps"][0]["do"]
    assert [edit["file"] for edit in move["edit"]] == ["web/package.json"] and "by_hand" not in move and move["run"] == ["bun install --lockfile-only --ignore-scripts"]


def installed(*packages, folder=".venv"):
    return {f"{folder}/lib/python3.12/site-packages/{name}-{version}.dist-info/METADATA": "" for name, version in packages}


EXTRA = PYTHON % '"base>=1"' + '[project.optional-dependencies]\ntest = ["pytest>=8"]\ndocs = ["sphinx>=7"]\n'


@pytest.mark.parametrize("files,install", [
    ({"pyproject.toml": EXTRA, "uv.lock": uv_lock(base="1.0", pytest="8.0", sphinx="7.0", helper="1.0"), **installed(("base", "1.0"), ("pytest", "8.0"), ("helper", "1.0"))}, "uv sync --locked --inexact --extra test"),
    ({"pyproject.toml": EXTRA, "uv.lock": uv_lock(base="1.0", pytest="8.0", sphinx="7.0", helper="1.0")}, "uv sync --locked --inexact"),
    ({"pyproject.toml": '[tool.poetry]\nname = "x"\n[tool.poetry.dependencies]\nbase = "^1"\nfast = {version = "^2", optional = true}\n[tool.poetry.extras]\nspeed = ["fast"]\n'
                        '[tool.poetry.group.lint]\noptional = true\n[tool.poetry.group.lint.dependencies]\nruff = "*"\n',
      "poetry.lock": "".join(f'[[package]]\nname = "{name}"\nversion = "{version}"\n' for name, version in (("base", "1.0"), ("fast", "2.0"), ("ruff", "0.1"), ("helper", "1.0"))),
      **installed(("base", "1.0"), ("fast", "2.0"), ("ruff", "0.1"))}, "poetry install --with lint --extras speed")])
def test_the_install_takes_in_the_lists_that_are_in_use(desk, files, install):
    """An extra that stands in the virtual environment would keep its old copy otherwise, and a check would run with it."""
    desk.write(files)
    others = {key: answer for name in ("base", "pytest", "sphinx", "fast", "ruff") for key, answer in made_for_python(name, {"1.0": "2020-01-01"}).items()}
    records = flaw("helper", mended="1.5", ecosystem="PyPI")
    along = desk("upgrade", "helper", answers=others | made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}, records))["came_along"]
    assert along["do"][0]["then_install"] == install


def test_a_package_of_poetrys_own_extras_is_installed_with_its_extra(desk):
    desk.write({"pyproject.toml": '[tool.poetry]\nname = "x"\n[tool.poetry.dependencies]\nhelper = {version = "^1.0", optional = true}\n[tool.poetry.extras]\npg = ["helper"]\n',
                "poetry.lock": '[[package]]\nname = "helper"\nversion = "1.0"\n'})
    move, = desk("upgrade", "helper", answers=made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}))["steps"][0]["do"]
    assert move["then_install"] == "poetry install --extras pg" and "edit" not in move


def test_lists_that_exclude_each_other_are_never_installed_together(desk):
    desk.write({"pyproject.toml": PYTHON % "" + '[project.optional-dependencies]\ncpu = ["helper>=1"]\ngpu = ["helper>=1"]\n[tool.uv]\nconflicts = [[{ extra = "cpu" }, { extra = "gpu" }]]\n',
                "uv.lock": uv_lock(helper="1.0")})
    move, = desk("upgrade", "helper", answers=made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}))["steps"][0]["do"]
    assert move["then_install"] == "uv sync --locked --inexact" and "only one of optional-dependencies.cpu, optional-dependencies.gpu at a time" in move["by_hand"]


def without_wheel(answers, name):
    """The same answers about a package that exists as source only."""
    for files in answers[f"pypi {name}"]["releases"].values():
        files[0]["packagetype"] = "sdist"
    return answers


NEWS = "gadget 1.0 would come along and stands in no lockfile yet, so look at it before the command runs: it exists as source only, so its own setup code runs when it is installed"


@pytest.mark.parametrize("direct", [True, False])
def test_what_an_upgrade_newly_brings_in_is_looked_up_before_the_command(desk, direct):
    """To lock a package without a wheel, Python's tools run its setup code, so the lockfile would tell too late."""
    desk.write({"pyproject.toml": PYTHON % ('"helper>=1"' if direct else '"known>=1"'), "uv.lock": uv_lock(helper="1.0", known="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "1.5": ("2026-01-01", ["known>=1", "middle>=2", 'extra-tool; extra == "all"'])}, flaw("helper", mended="1.5", ecosystem="PyPI"))
    answers |= made_for_python("known", {"1.0": "2020-01-01"}) | made_for_python("middle", {"2.0": ("2020-01-01", ["gadget"])}) | without_wheel(made_for_python("gadget", {"1.0": "2020-01-01"}), "gadget")
    plan = desk("upgrade", "helper", answers=answers)
    assert (plan["steps"][0] if direct else plan["came_along"])["look_first"] == [NEWS]
    behind = desk("outdated", answers=answers)
    assert behind["together" if direct else "came_along"]["look_first"] == [NEWS]
    text = desk("outdated", text=True, answers=answers)
    in_order(text, f"  look first: {NEWS}", "  run  uv lock --upgrade-package helper")
    answers["pypi helper 1.5"] = None
    assert "nobody says what helper 1.5 asks for, so what it brings in was not looked up" in desk("upgrade", "helper", "--fresh", text=True, answers=answers)


def test_what_no_supported_python_needs_does_not_come_along(desk):
    desk.write({"pyproject.toml": PYTHON % '"helper>=1"', "uv.lock": uv_lock(helper="1.0")})
    needs = ['dataclasses (>=0.7,<0.9) ; python_version >= "3.6" and python_version < "3.7"', 'gadget-one; python_version == "3.8"', 'gadget-two; python_version < "3.12"']
    answers = made_for_python("helper", {"1.0": "2020-01-01", "1.5": ("2026-01-01", needs)}) | without_wheel(made_for_python("gadget-two", {"1.0": "2020-01-01"}), "gadget-two")
    found = desk("upgrade", "helper", answers=answers)["steps"][0]["look_first"]
    assert len(found) == 1 and found[0].startswith("gadget-two 1.0 would come along") and "dataclasses" not in desk.sent and "gadget-one" not in desk.sent


def test_a_plan_looks_up_only_so_many_new_packages(forge, desk, monkeypatch):
    monkeypatch.setattr(forge.package_neighbours, "MOST", 2)
    desk.write({"pyproject.toml": PYTHON % '"helper>=1"', "uv.lock": uv_lock(helper="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "1.5": ("2026-01-01", ["gadget-one", "gadget-two", "gadget-zero"])})
    for name in ("gadget-one", "gadget-two", "gadget-zero"):
        answers |= made_for_python(name, {"1.0": "2020-01-01"})
    report = desk("upgrade", "helper", answers=answers)
    assert report["steps"][0]["look_first"] == ["more than 2 packages would come along that stand in no lockfile yet, and only so many were looked up"] and "gadget-zero" not in desk.sent


def three(desk, files, lists):
    """`outdated` for a project whose packages stand in lists of their own, all of them behind."""
    desk.write(files)
    return desk("outdated", answers={key: answer for name in lists for key, answer in made_for_python(name, {"1.0": "2020-01-01", "1.5": "2026-01-01"}).items()})["together"]["do"][0]


def test_pdm_is_told_which_list_a_package_stands_in(desk):
    lock = "".join(f'[[package]]\nname = "{name}"\nversion = "1.0"\n' for name in ("helper", "gadget", "docs"))
    move = three(desk, {"pyproject.toml": PYTHON % '"helper>=1"' + '[dependency-groups]\ndev = ["gadget>=1"]\n[project.optional-dependencies]\nweb = ["docs>=1"]\n', "pdm.lock": lock}, ("helper", "gadget", "docs"))
    assert move["run"] == ["pdm update --no-sync helper", "pdm update --no-sync -G dev gadget", "pdm update --no-sync -G web docs"] and move["then_install"] == "pdm sync -G dev -G web"


def test_pipenv_installs_every_list_in_one_command(desk):
    """It takes one `--categories`, the last, and then no `--dev`."""
    lock = {"default": {"helper": {"version": "==1.0"}}, "develop": {"gadget": {"version": "==1.0"}}, "tests": {"docs": {"version": "==1.0"}}}
    move = three(desk, {"Pipfile": '[packages]\nhelper = "*"\n[dev-packages]\ngadget = "*"\n[tests]\ndocs = "*"\n', "Pipfile.lock": lock}, ("helper", "gadget", "docs"))
    assert move["then_install"] == "pipenv sync --categories 'packages dev-packages tests'"
    assert move["run"] == ["pipenv upgrade --lock-only helper", "pipenv upgrade --lock-only --categories tests docs", "pipenv upgrade --lock-only --dev gadget"]


def test_outdated_names_the_files_that_nobody_looked_up(desk):
    asking(desk, {"react": "18.3.1"}, {"react": "18.3.1"})
    desk.write({"native/Cargo.lock": 'version = 3\n[[package]]\nname = "serde"\nversion = "1.0.0"\n'})
    assert any("native/Cargo.lock" in gap and "was not" in gap for gap in desk("outdated", answers=made("react", {"18.3.1": "2024-04-26"}))["gaps"])


def test_only_a_reason_that_names_a_runtime_speaks_of_one(desk):
    asking(desk, {"helper": "^2.0.0"}, {"helper": "2.0.0"})
    report = desk("outdated", answers=made("helper", {**TWO, "2.1.0": "2026-12-24"}))
    assert len(report["waiting"]) == 1 and "Node" not in report["next_action"]
