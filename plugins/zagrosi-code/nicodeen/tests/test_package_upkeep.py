"""`packages outdated`: every package of a project in the order in which to renew it."""

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    HELD,
    KEPT,
    NEXT,
    PYTHON,
    Desk,
    flaw,
    made,
    made_for_python,
    npm_lock,
    uv_lock,
)
from runtime_support import load_runtime

HOLDS = "lockfileVersion: '9.0'\nimporters:\n  %s:\n    dependencies:\n      helper:\n        specifier: ^1.0.0\n        version: %s\npackages:\n  helper@%s:\n    resolution: {integrity: sha512-a}\n"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    return Desk(forge, tmp_path, monkeypatch, capsys)


@pytest.fixture
def shop(desk):
    desk.write({"package.json": NEXT, "package-lock.json": npm_lock(NEXT, HELD)})
    return desk


@pytest.fixture
def behind(shop):
    """A project with a flawed package, one that can move inside its line, one that needs a step, and a flawed one that came along."""
    manifest = {**NEXT, "dependencies": {"next": "14.2.30", "react": "^18.2.0", "react-dom": "^18.2.0", "helper": "^1.0.0", "@acme/ui": "^1.0.0"}}
    held = {"next": "14.2.30", "react": "18.2.0", "react-dom": "18.2.0", "helper": "1.0.3", "@acme/ui": "1.0.0", "event-stream": "3.3.6", "brought": "1.0.0"}
    shop.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, held), ".npmrc": "@acme:registry=https://npm.acme.example/\n"})
    shop.answers = made(versions={**KEPT, "2.0.0": "2026-01-01"}) | made("brought", records=flaw("brought", mended="1.0.5"))
    return shop


def test_outdated_packages_stand_in_the_order_in_which_to_renew_them(behind):
    report = behind("outdated", answers=behind.answers)
    assert [(row["package"], row["mended_by"], row["how"]) for row in report["fix_first"]] == [("npm:next", "15.5.29", "one at a time")] and report["success"]
    along = report["came_along"]
    assert [(row["package"], row["verdict"], row["mended_by"]) for row in along["packages"]] == [("npm:brought", "stop", "1.1.0"), ("npm:event-stream", "stop", "4.0.1")]
    assert along["do"][0]["run"] == ["npm update brought event-stream --package-lock-only --ignore-scripts"] and along["brought_in_by"] == ["npm ls brought event-stream --package-lock-only"]
    assert report["together"]["packages"] == [{"package": "npm:helper", "has": "1.0.3", "to": "1.1.0"}, {"package": "npm:react", "has": "18.2.0", "to": "18.3.1"},
                                              {"package": "npm:react-dom", "has": "18.2.0", "to": "18.3.1"}]
    assert report["together"]["do"][0]["run"] == ["npm update helper react react-dom --package-lock-only --ignore-scripts"]
    assert report["one_at_a_time"] == [{"package": "npm:helper", "has": "1.0.3", "newest": "2.0.0", "lines": 1}, {"package": "npm:next", "has": "14.2.30", "newest": "16.5.3", "lines": 2},
                                       {"package": "npm:react", "has": "18.2.0", "newest": "19.3.1", "lines": 1, "held_by": ["next"]},
                                       {"package": "npm:react-dom", "has": "18.2.0", "newest": "19.3.1", "lines": 1, "held_by": ["next"]}]
    assert report["current"] == 0 and [row["package"] for row in report["not_checked"]] == ["npm:@acme/ui"] and not any("acme" in line for line in behind.asked)


def test_a_flawed_copy_of_a_package_that_the_project_asks_for_too(desk):
    manifest = {"dependencies": {"helper": "^1.1.0"}}
    lock = npm_lock(manifest, {"helper": "1.1.0", "react": "18.3.1"})
    lock["packages"]["node_modules/react/node_modules/helper"] = {"version": "1.0.3", "resolved": "https://registry.npmjs.org/helper/-/helper-1.0.3.tgz"}
    desk.write({"package.json": manifest, "package-lock.json": lock})
    report = desk("outdated", answers=made(records=flaw("helper", mended="1.1.0")))
    assert report["fix_first"] == [] and [(row["package"], row["has"]) for row in report["came_along"]["packages"]] == [("npm:helper", "1.0.3")] and report["current"] == 1


def of_members(tool):
    """A workspace whose member `core` lies beside a lockfile of its own, with another version."""
    if tool == "uv":
        return {"pyproject.toml": '[tool.uv.workspace]\nmembers = ["core"]\n', "uv.lock": uv_lock(helper="1.0.3"), "core/pyproject.toml": PYTHON % '"helper>=1"', "core/uv.lock": uv_lock(helper="1.0.0")}
    core, file = {"name": "core", "dependencies": {"helper": "^1.0.0"}}, "package-lock.json" if tool == "npm" else "pnpm-lock.yaml"
    held = [npm_lock(core, {"helper": version}) if tool == "npm" else HOLDS % (place, version, version) for place, version in (("core" if tool == "pnpm" else ".", "1.0.3"), (".", "1.0.0"))]
    around = {"package.json": {"name": "shop", "workspaces": ["core"]}, **({} if tool == "npm" else {"pnpm-workspace.yaml": "packages: [core]\n"})}
    return {**around, file: held[0], "core/package.json": core, f"core/{file}": held[1]}


@pytest.mark.parametrize("tool,has", [("uv", "1.0.3"), ("npm", "1.0.3"), ("pnpm", "1.0.3"), ("pnpm with one for each", "1.0.0")])
def test_an_older_lockfile_in_a_member_that_somebody_stands_in(desk, tool, has):
    """An install there takes the lockfile of the workspace. pnpm alone can be told to give each member one of its own."""
    desk.write(of_members(tool))
    report = desk("outdated", folder="core", answers=made(versions={**KEPT, "2.0.0": "2026-01-01"}) | made_for_python("helper", {**KEPT, "2.0.0": "2026-01-01"}))
    assert [(row["package"].partition(":")[2], row["has"]) for row in report["one_at_a_time"]] == [("helper", has)], report


def test_a_flawed_version_that_a_member_of_the_workspace_asks_for(desk):
    """The lockfile holds the mended version too, for somebody else."""
    root, web = {"workspaces": ["packages/*"], "dependencies": {"helper": "^1.1.0"}}, {"name": "web", "dependencies": {"helper": "^1.0.0"}}
    lock = npm_lock(root, {"helper": "1.1.0"})
    lock["packages"] |= {"packages/web": web, "node_modules/web": {"resolved": "packages/web", "link": True},
                         "packages/web/node_modules/helper": {"version": "1.0.3", "resolved": "https://registry.npmjs.org/helper/-/helper-1.0.3.tgz"}}
    desk.write({"package.json": root, "packages/web/package.json": web, "package-lock.json": lock})
    report = desk("outdated", answers=made(records=flaw("helper", mended="1.1.0")))
    assert [(row["package"], row["has"]) for row in report["fix_first"]] == [("npm:helper", "1.0.3")] and report["came_along"] == {}, report


def test_an_arrow_leads_to_an_older_version_only_where_somebody_could_go_back_to_it(desk):
    """What others brought in, and what is in use, does not go back to an older line: nobody asked for that one."""
    versions = {"6.2.0": "2020-01-01", "10.2.5": "2025-01-01", "10.2.6": "2025-02-01", "11.0.8": ("2025-03-01", {"engines": {"node": ">=30"}})}
    manifest = {"engines": {"node": ">=20"}, "dependencies": {"react": "^18.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"react": "18.3.1", "helper": "10.2.6"})})

    def shown(first, **rest):
        answers = made(versions=versions, records=flaw("helper", first, "11.0.8", weight="MODERATE", **rest))
        row, = desk("outdated", "--fresh", answers=answers)["came_along"]["packages"]
        shown.text = desk("outdated", answers=answers, text=True)
        return row["mended_by"], row.get("how"), row.get("waits")

    waits = "11.0.8 is out, but it needs Node >=30"
    assert shown("7.0.0") == (None, None, waits) and shown("10.2.6") == ("10.2.5", "by going back", waits)
    assert shown("7.0.0", known="MAL-2026-1") == ("6.2.0", "by going back", waits)  # Anything is better than malware.
    assert f"  npm:helper 10.2.6: OSV lists it as malware (MAL-2026-1) -> 6.2.0, by going back; {waits}" in shown.text.splitlines()


def test_newer_types_wait_for_the_package_that_they_describe(desk):
    """`@types/express` 5 beside express 4 no longer builds, though both are fine by themselves."""
    def project(version):
        manifest = {"dependencies": {"helper": f"^{version}"}, "devDependencies": {"@types/helper": "^1.0.0"}}
        desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": version, "@types/helper": "1.0.0"})})
        return desk("outdated", answers=answers), desk("upgrade", "@types/helper", answers=answers)

    answers = made("helper", {"1.0.0": "2020-01-01", "2.0.0": "2025-01-01"}) | made("@types/helper", {"1.0.0": "2020-01-01", "1.0.4": "2025-01-01", "2.0.3": "2026-01-01"})
    behind, plan = project("1.0.0")
    why = "it describes a newer helper than 1.0.0, which is in use, and moves along with that one"
    assert [row["package"] for row in behind["one_at_a_time"]] == ["npm:helper"] and behind["together"]["packages"] == [{"package": "npm:@types/helper", "has": "1.0.0", "to": "1.0.4"}]
    assert behind["waiting"] == [{"package": "npm:@types/helper", "has": "1.0.0", "newest": "2.0.3", "why": why}]
    assert [step["to"] for step in plan["steps"]] == ["1.0.4"] and plan["left_out"][0].endswith(f"not yet a version to move to: {why}") and not plan["ripening"]
    behind, plan = project("2.0.0")
    assert [row["package"] for row in behind["one_at_a_time"]] == ["npm:@types/helper"] and [step["to"] for step in plan["steps"]] == ["1.0.4", "2.0.3"]


def test_types_wait_for_a_package_that_another_one_brought_in(desk):
    """NestJS brings express 4, and nobody asks for it by name: types for express 5 are none to move to there either."""
    manifest = {"dependencies": {"gadget": "^1.0.0"}, "devDependencies": {"@types/helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"gadget": "1.0.0", "helper": "1.2.0", "@types/helper": "1.0.0"}, {"gadget": {"dependencies": {"helper": "^1"}}})})
    answers = made("helper", {"1.2.0": "2020-01-01"}) | made("gadget", {"1.0.0": "2020-01-01"}) | made("@types/helper", {"1.0.0": "2020-01-01", "1.0.4": "2025-01-01", "2.0.3": "2026-01-01"})
    behind = desk("outdated", answers=answers)
    assert behind["one_at_a_time"] == [] and [row["to"] for row in behind["together"]["packages"]] == ["1.0.4"]
    assert behind["waiting"][0]["why"] == "it describes a newer helper than 1.2.0, which is in use, and moves along with that one"
    assert [step["to"] for step in desk("upgrade", "@types/helper", answers=answers)["steps"]] == ["1.0.4"]


def test_types_that_are_ahead_already_still_get_their_patches(desk):
    """`@types/passport` 1 describes passport 0.7: the numbers of the two were never the same. What their next line describes, nobody knows from the numbers."""
    manifest = {"dependencies": {"helper": "^0.7.0"}, "devDependencies": {"@types/helper": "^1.0.12"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "0.7.0", "@types/helper": "1.0.12"})})
    behind = desk("outdated", answers=made("helper", {"0.7.0": "2023-01-01"}) | made("@types/helper", {"1.0.12": "2022-01-01", "1.0.17": "2024-01-01", "2.0.0": "2026-01-01"}))
    assert behind["together"]["packages"] == [{"package": "npm:@types/helper", "has": "1.0.12", "to": "1.0.17"}]
    assert behind["one_at_a_time"] == [] and [row["newest"] for row in behind["waiting"]] == ["2.0.0"]


def test_where_no_version_is_free_of_flaws_the_one_with_fewer_is_worth_a_step(desk):
    """Pillow 13 mends all but one of the 57 flaws of Pillow 11, and nothing mends that one yet."""
    worst, stays, comes = flaw("helper", mended="2.0.0", weight="CRITICAL"), flaw("helper", weight="MODERATE", known="GHSA-dddd-eeee-ffff"), flaw("helper", "2.0.0", known="GHSA-gggg-hhhh-jjjj")
    versions = {"1.0.0": "2020-01-01", "1.1.0": "2021-01-01", "2.0.0": "2025-01-01"}
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.0"})})

    def told(*flaws):
        answers = made(versions=versions, records={"vulns": [row for each in flaws for row in each["vulns"]]})
        row, = desk("outdated", "--fresh", answers=answers)["fix_first"]
        return row["mended_by"], [step["to"] for step in desk("upgrade", "helper", answers=answers)["steps"]]

    assert told(worst, stays) == ("2.0.0", ["1.1.0", "2.0.0"]) and told(worst) == ("2.0.0", ["1.1.0", "2.0.0"])
    assert told(stays) == (None, []) and told(worst, comes) == (None, [])  # Nothing is won there, or one flaw comes for another.


def test_a_name_that_no_manifest_has(behind):
    assert "No manifest of this project names vue" in behind("outdated", "vue", answers=behind.answers)["error"]


PNPM = "catalog:\n  helper: %s\npackages:\n  - ui\n"
PNPM_LOCK = "lockfileVersion: '9.0'\nimporters:\n  .:\n    dependencies:\n      helper:\n        specifier: 'catalog:'\n        version: 1.0.3\npackages:\n  helper@1.0.3:\n    resolution: {integrity: sha512-x}\n"


@pytest.mark.parametrize("overrides,moved,forced", [
    ({"helper": "1.0.3"}, None, "1.0.3"),
    ({"helper": "^1.0.0"}, {"run": ["npm update helper --package-lock-only --ignore-scripts"]}, None),  # It allows the newer one, whatever the manifest says.
    ({"helper@<1.0.3": "1.0.3"}, {"edit": "~1.1.0"}, None),  # It says nothing about requests for the newer one.
    ({"react": {"helper": "1.0.3"}}, {"edit": "~1.1.0"}, None)])
def test_an_override_decides_what_can_move(desk, overrides, moved, forced):
    manifest = {"dependencies": {"helper": "~1.0.3"}, "overrides": overrides}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.3"})})
    report = desk("outdated", answers=made())
    assert report["forced"] == ([{"package": "npm:helper", "has": "1.0.3", "newer": "1.1.0", "by": [{"file": "package.json", "kind": "overrides", "range": forced}]}] if forced else [])
    if moved is None:
        assert report["together"] == {} and "user's decision" in report["next_action"]
        assert "  npm:helper 1.0.3, and 1.1.0 is out: package.json forces 1.0.3 (overrides)" in desk("outdated", answers=made(), text=True).splitlines()
    else:
        step, = report["together"]["do"]
        assert step.get("run") == moved.get("run", step.get("run")) and [row["to"] for row in step.get("edit", [])] == ([moved["edit"]] if "edit" in moved else [])


@pytest.mark.parametrize("forced,held", [("^1.0.3", False), (">=1.0.3", False), ("1.0.3", True), ("~1.0.3", True)])
def test_an_override_that_lets_the_newer_version_in_holds_nothing(desk, forced, held):
    """Many projects force only the least version of a package that came along."""
    manifest = {"overrides": {"helper": forced}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.3"})})
    report = desk("outdated", answers=made())
    assert bool(report["forced"]) == held and bool(report["together"]) != held
    if not held:
        step, = report["together"]["do"]
        assert step["run"] == ["npm update helper --package-lock-only --ignore-scripts"] and "edit" not in step


@pytest.mark.parametrize("override", ["", "overrides:\n  helper: 'catalog:'\n"])
def test_an_entry_of_a_catalog_moves_once_and_never_back(desk, override):
    desk.write({"package.json": {"dependencies": {"helper": "catalog:"}}, "pnpm-workspace.yaml": PNPM % "1.0.3" + override, "pnpm-lock.yaml": PNPM_LOCK,
                "ui/package.json": {"peerDependencies": {"helper": "catalog:"}}})
    step, = desk("outdated", answers=made())["together"]["do"]
    assert step["edit"] == [{"file": "pnpm-workspace.yaml", "kind": "catalog", "name": "helper", "from": "1.0.3", "to": "1.1.0"}]
    # What the entry asks for is newer than what an override lets in: that one decides, and the entry stays as it is.
    desk.write({"pnpm-workspace.yaml": PNPM % "2.0.0" + "overrides:\n  helper: ^1.0.0\n"})
    step, = desk("outdated", "--fresh", answers=made(versions={**KEPT, "2.0.0": "2026-01-01"}))["together"]["do"]
    assert "edit" not in step and step["run"] == ["pnpm update -r helper --lockfile-only --ignore-scripts --no-save"]


def test_a_fault_of_the_newest_version_keeps_it_from_counting_as_good(desk):
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.1.0"})})
    report = desk("outdated", answers=made(versions={**KEPT, "1.1.0": ("2026-01-01", {"deprecated": "Use another"})}))
    assert [row["package"] for row in report["fix_first"]] == ["npm:helper"] and report["current"] == 0


def test_what_got_no_answer_is_never_passed_over(behind):
    """A version whose known flaws could not be asked for is not offered in silence."""
    for asked in (["outdated"], ["upgrade", "helper"]):
        report = behind(*asked, answers=behind.answers | {"osv npm helper": "OSV was too slow"})
        assert not report["success"] and any("got no answer" in gap and "OSV was too slow" in gap for gap in report["gaps"]) and "is not whole" in report["next_action"], asked


@pytest.mark.parametrize("failing", ["osv, many at once", "osv npm helper, alone", "osv npm helper"])
def test_a_version_that_osv_said_nothing_about_is_not_advised(desk, failing):
    """OSV answers for the version in use, but not for the newer one, of which it lists a flaw or is silent."""
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.10"})})
    answers = made(records=flaw("helper", "1.1.0", known="GHSA-mmmm-mmmm-mmmm"))
    report = desk("outdated", answers=answers | {failing: "api.osv.dev answered 503"})
    assert report["together"] == {} and report["current"] == 0 and not report["success"], report
    assert any(row["package"] == "npm:helper" and "answered 503" in row["why"] for row in report["not_checked"]), report


def test_outdated_asks_osv_about_many_versions_at_once(behind):
    behind("outdated", answers=behind.answers)
    assert not {"osv npm helper", "osv npm react"} & set(behind.asked) and "osv npm next" in behind.asked  # Only next has a known flaw.


def test_outdated_without_a_network_is_no_good_news(behind):
    report = behind("outdated", offline=True)
    assert not report["success"] and report["current"] == 0 and "this list is not whole" in report["next_action"] and len(report["not_checked"]) >= 5


def test_what_a_person_reads(shop, behind):
    text = behind("outdated", answers=behind.answers, text=True)
    for line in ("Fix first (1):", "  npm:next 14.2.30: has ", "Came along, with known faults (2):", "  brought in by: npm ls brought event-stream --package-lock-only", "Move together (3):",
                 "  npm:react 18.2.0 -> 19.3.1, 1 line further, held by next", "Not checked: npm:@acme/ui: it was not looked up"):
        assert line in text, line
    text = behind("upgrade", "react", answers=behind.answers, text=True)
    for line in ("npm:react: 18.2.0 -> 19.3.1 in 2 steps", "2. 19.3.1, published 2026-10-14", "  held by npm:next 14.2.30, which works with ^18.2.0: 15.5.29 fits, move it before this step",
                 "  moves along: react-dom 18.3.1", "  run  npm update react react-dom --package-lock-only --ignore-scripts", "  then npm ci", "Used in 0 files.", "Notes: https://github.com/", "run this command again"):
        assert line in text, line


def test_a_long_list_says_how_much_longer_it_is(forge):
    rows = [{"package": f"npm:n{number}", "has": "1.0.0", "newest": "2.0.0", "lines": 1, "why": "x"} for number in range(75)]
    report = {"fix_first": [], "came_along": {}, "together": {}, "forced": [], "patched": [], "one_at_a_time": rows, "waiting": [], "not_checked": rows[:60], "current": 0, "gaps": [], "asked": None}
    lines = forge.package_reports.outdated(report)
    assert lines[0] == "One at a time (75):" and lines[61] == "  and 15 more" and lines[62:122] == [f"Not checked: npm:n{number}: x" for number in range(60)]
    edits = [{"file": "package.json", "kind": "dependencies", "name": f"n{number}", "from": "1.0.0", "to": "1.1.0"} for number in range(75)]
    lines = forge.package_reports.outdated({**report, "one_at_a_time": [], "together": {"packages": [], "do": [{"edit": edits, "run": ["npm install"]}]}})
    assert lines[1] == "  edit package.json, dependencies: n0 1.0.0 -> 1.1.0" and lines[61:63] == ["  and 15 more edits: without --pretty, `do` lists them all", "  run  npm install"]


def test_what_waits_for_a_newer_runtime_is_named(desk):
    manifest = {"engines": {"node": ">=20"}, "dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.1.0"})})
    report = desk("outdated", answers=made(versions={**KEPT, "2.0.0": ("2026-02-01", {"engines": {"node": ">=26"}})}))
    assert report["waiting"] == [{"package": "npm:helper", "has": "1.1.0", "newest": "2.0.0", "why": "it needs Node >=26"}] and report["current"] == 0
    assert "only they can raise that" in report["next_action"]


def test_a_list_without_a_lockfile_says_what_it_rests_on(desk):
    desk.write({"requirements.txt": "helper>=1\n"})
    report = desk("outdated", answers=made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}))
    assert report["current"] == 0 and "at its newest good version" not in report["next_action"] and "could be compared" not in report["next_action"]
    assert "Commit a lockfile" in report["next_action"]
    assert any("no lockfile says which version of 1 package is in use" in gap and "helper" in gap for gap in report["gaps"])


def test_a_package_that_the_project_patches_waits_for_its_patch(desk):
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.3"}), "patches/helper+1.0.3.patch": "--- a\n+++ b\n"})
    report = desk("outdated", answers=made())
    assert report["patched"] == [{"package": "npm:helper", "has": "1.0.3", "newer": "1.1.0", "by": "patches/helper+1.0.3.patch"}] and report["together"] == {}
    assert desk("upgrade", "helper", answers=made())["steps"][0]["patched"] == {"helper": "patches/helper+1.0.3.patch"} and "needs its patch made again" in report["next_action"]
