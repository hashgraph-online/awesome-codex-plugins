"""`packages upgrade`: the steps from one version to another, who holds them back, what they need, and what would go too far."""


import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    AUTH,
    HELD,
    KEPT,
    NEXT,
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


def one(desk, versions, *args, has=None, wanted="^1.0.0", records=None, manifest=None, **rest):
    """`packages upgrade helper` in a project that has one made-up package."""
    manifest = {"name": "shop", "license": "MIT", "dependencies": {"helper": wanted}, **(manifest or {})}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": has or next(iter(versions))})})
    return desk("upgrade", "helper", "--fresh", *args, answers=made("helper", versions, records), **rest)


def test_no_version_is_a_step_and_left_out_at_once(desk):
    """A stop with a hole that the version in use has too is one to pass through on the way to where somebody wants to go."""
    versions = {"0.1.0": "2020-01-01", "0.1.1": "2020-02-01", "0.2.0": "2020-03-01", "0.3.0": "2020-04-01"}
    report = one(desk, versions, "--to", "0.2.0", wanted="^0.1.0", records=flaw("helper", mended="0.3.0"))
    assert [step["to"] for step in report["steps"]] == ["0.1.1", "0.2.0"] and report["left_out"] == [], report
    assert all("still has a known vulnerability" in step["look_first"][0] for step in report["steps"])


def test_next_goes_one_major_at_a_time(shop):
    report = shop("upgrade", "next", answers=AUTH)
    assert (report["now"], report["target"]) == ("14.2.30", "16.5.3") and [step["to"] for step in report["steps"]] == ["14.2.35", "15.5.29", "16.5.3"]
    first, second, third = report["steps"]
    assert first["do"] == [{"lockfile": "package-lock.json", "edit": [{"file": "package.json", "kind": "dependencies", "name": "next", "from": "14.2.30", "to": "14.2.35"}],
                            "run": ["npm install --package-lock-only --ignore-scripts"], "then_install": "npm ci"}]
    assert "do" not in second and "holders" not in first  # The later steps start from what the first one leaves behind.
    assert second["holders"] == third["holders"] == [
        {"package": "npm:next-auth", "has": "4.24.7", "range": "^12.2.5 || ^13 || ^14", "ready": "4.24.13", "when": "before this step"}]
    assert first["mends"]["count"] == 5 and "still has" in first["look_first"][0] and second["mends"]["worst"] == "critical" and "look_first" not in second
    assert report["notes"] == ["https://github.com/vercel/next.js/releases"] and report["success"] and "14.2.30 has 31 known vulnerabilities" in report["in_use"][0]
    assert report["asked_by"] == [{"file": "package.json", "kind": "dependencies", "range": "14.2.30", "has": "14.2.30"}]


def test_packages_of_one_project_move_together(shop):
    step, = shop("upgrade", "react", answers=AUTH)["steps"]
    assert step["to"] == "19.3.1" and step["along"] == {"react-dom": "19.3.1"}
    assert [(edit["name"], edit["to"]) for edit in step["do"][0]["edit"]] == [("react", "^19.3.1"), ("react-dom", "^19.3.1")]
    assert [(row["package"], row["ready"], row["when"]) for row in step["holders"]] == [
        ("npm:next", "15.5.29", "before this step"), ("npm:next-auth", "4.24.13", "before this step")]


def test_types_move_with_their_package(desk):
    manifest = {"dependencies": {"helper": "^1.0.0"}, "devDependencies": {"@types/helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.0", "@types/helper": "1.0.0"})})
    types = made("@types/helper", {"1.0.0": "2020-01-01", "2.0.3": "2026-01-01", "3.0.0": "2026-02-01"})
    step, = desk("upgrade", "helper", answers=made("helper", {"1.0.0": "2020-01-01", "2.4.0": "2026-01-01"}) | types)["steps"]
    assert step["along"] == {"@types/helper": "2.0.3"} and len(step["do"][0]["edit"]) == 2


@pytest.mark.parametrize("to,stops", [("15", ["14.2.35", "15.5.29"]), ("15.5.20", ["14.2.35", "15.5.20"]), ("14", ["14.2.35"]), (">=15 <15.5.25", ["14.2.35", "15.5.24"]),
                                      ("16.6.0-canary.3", ["14.2.35", "15.5.29", "16.6.0-canary.3"])])
def test_the_way_ends_where_the_user_says(shop, to, stops):
    report = shop("upgrade", "next", "--to", to, answers=AUTH)
    assert [step["to"] for step in report["steps"]] == stops and report["target"] == stops[-1]


@pytest.mark.parametrize("to,words", [("13", "newer than 13.5.11"), ("99", "npm has no version of next for 99. The newest is 16.5.3")])
def test_a_way_that_leads_nowhere_is_an_error(shop, to, words):
    report = shop("upgrade", "next", "--to", to, answers=AUTH)
    assert not report["success"] and words in report["error"]


def test_a_python_line_is_named_in_two_parts(desk):
    desk.write({"pyproject.toml": PYTHON % '"helper>=1"', "uv.lock": uv_lock(helper="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "5.1.9": "2026-01-01", "5.2.4": "2026-02-01", "6.0": "2026-03-01"})
    assert [step["to"] for step in desk("upgrade", "helper", "--to", "5.2", answers=answers)["steps"]] == ["5.2.4"]


def test_many_lines_before_one_are_passed_in_a_few_steps(desk):
    versions = {f"0.{minor}.0": f"2021-{minor:02d}-01" for minor in range(1, 13)} | {f"{major}.0.0": f"2023-{major:02d}-01" for major in range(1, 4)}
    report = one(desk, versions, wanted="^0.1.0")
    assert [(step["to"], step.get("passes")) for step in report["steps"]] == [
        ("0.3.0", ["0.2"]), ("0.6.0", ["0.4", "0.5"]), ("0.9.0", ["0.7", "0.8"]), ("0.12.0", ["0.10", "0.11"]), ("1.0.0", None), ("2.0.0", None), ("3.0.0", None)]


def test_no_whole_line_is_skipped(desk):
    versions = {f"{major}.{minor}.0": f"20{major + 10}-0{minor + 1}-01" for major in range(1, 11) for minor in range(3)}
    assert [step["to"] for step in one(desk, versions)["steps"]] == ["1.2.0", *(f"{major}.2.0" for major in range(2, 11))]


def test_a_bad_newest_version_is_no_step(desk):
    versions = {"1.0.0": "2020-01-01", "2.0.0": "2026-01-01", "2.1.0": "2026-12-24"}
    report = one(desk, versions)
    assert [step["to"] for step in report["steps"]] == ["2.0.0"]
    assert report["left_out"] == ["2.1.0 is newer than 2.0.0, but not yet a version to move to: it came out less than a day ago"]
    report = one(desk, {**versions, "2.1.0": ("2026-02-01", {"deprecated": "broken"})})
    assert "its publisher advises against it" in report["left_out"][0]
    report = one(desk, {**versions, "2.1.0": ("2026-02-01", {"engines": {"node": ">=26"}})}, manifest={"engines": {"node": ">=20"}})
    assert "it needs Node >=26" in report["left_out"][0]


def test_versions_beyond_the_latest_tag_are_left_alone(desk):
    versions = {"1.0.0": "2020-01-01", "3.0.0": "2026-02-01", "4.0.0-beta.1": "2026-03-01", "2.0.0": "2026-01-01"}  # The last one is the one marked latest.
    assert [step["to"] for step in one(desk, versions)["steps"]] == ["2.0.0"]


def test_a_step_that_brings_a_script_or_another_licence_says_so(desk):
    step, = one(desk, {**KEPT, "2.0.0": ("2026-01-01", {"scripts": {"postinstall": "node x.js"}, "license": "BUSL-1.1"})}, has="1.1.0")["steps"]
    assert any("runs a script when it is installed (postinstall), which 1.1.0 did not" in reason for reason in step["look_first"])
    assert 'its licence changes from "MIT" to "BUSL-1.1"' in step["look_first"]


def test_the_same_licence_in_other_words_is_no_change(forge):
    same = forge.package_licences.same
    assert same("BSD License", "BSD-3-Clause") and same("MIT License", "MIT") and same("Apache Software License", "Apache-2.0") and same("(MIT OR Apache-2.0)", "Apache 2.0 OR MIT")
    assert not same("MIT", "BUSL-1.1") and not same("Apache-2.0", "AGPL-3.0-only") and not same("LGPL-3.0", "GPL-3.0") and same("GNU Lesser General Public License v3", "LGPL-3.0-only")


def test_what_a_step_needs_is_named_with_the_version_that_fits(desk):
    manifest = {"dependencies": {"helper": "^1.0.0", "base": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.0", "base": "1.0.0"})})
    answers = made("base", {"1.0.0": "2020-01-01", "2.0.0": "2025-01-01", "2.5.0": "2025-06-01", "3.0.0": "2026-01-01"})
    peers = {"1.0.0": ("2020-01-01", {"peerDependencies": {"base": "^1 || ^2"}}), "2.0.0": ("2026-01-01", {"peerDependencies": {"base": "^2.5"}})}
    step, = desk("upgrade", "helper", answers=answers | made("helper", peers))["steps"]
    assert step["needs"] == [{"package": "npm:base", "has": "1.0.0", "range": "^2.5", "ready": "2.5.0", "when": "before this step"}] and "look_first" not in step
    peers["1.0.0"] = ("2020-01-01", {"peerDependencies": {"base": "^1"}})
    assert desk("upgrade", "helper", "--fresh", answers=answers | made("helper", peers))["steps"][0]["needs"][0]["when"] == "together with this step"


def test_an_override_that_holds_a_package_is_named(desk):
    report = one(desk, {"1.0.0": "2020-01-01", "2.0.0": "2026-01-01"}, manifest={"overrides": {"helper": "1.0.0"}})
    assert report["steps"][0]["pinned_by"] == [{"file": "package.json", "kind": "overrides", "range": "1.0.0"}]
    assert edits(report["steps"][0]) == [("helper", "^1.0.0", "^2.0.0"), ("helper", "1.0.0", "2.0.0")]


def test_a_package_that_came_along_is_renewed_inside_the_ranges_of_others(desk):
    manifest = {"dependencies": {"react": "^18.2.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"react": "18.3.1", "helper": "1.0.3"})})
    report = desk("upgrade", "helper", answers=made(records=flaw("helper", mended="1.1.0")))
    row, = report["came_along"]["packages"]
    assert row["has"] == "1.0.3" and row["mended_by"] == "1.1.0" and "mended in 1.1.0" in row["why"][0] and report["success"]
    assert report["came_along"]["do"][0]["run"] == ["npm update helper --package-lock-only --ignore-scripts"] and report["came_along"]["brought_in_by"] == ["npm ls helper --package-lock-only"]
    assert "ranges decide its version" in desk("upgrade", "helper", "--to", "2", answers=made())["error"]
    desk.write({"requirements.txt": "flask==3.0.0\n"})  # Now a name could be on either registry, but the lockfile has it from npm.
    assert desk("upgrade", "helper", answers=made())["package"] == "npm:helper"


@pytest.mark.parametrize("name,words", [("vue", "run `packages check vue`"), ("next@15", "without a version"), ("../x", "")])
def test_what_cannot_be_upgraded_is_said(shop, name, words):
    report = shop("upgrade", name, answers=AUTH)
    assert not report["success"] and words in report["error"] and shop.asked == []


def test_a_project_without_a_lockfile_starts_where_an_install_would(desk):
    desk.write({"package.json": {"dependencies": {"helper": "^1.0.0"}}})
    report = desk("upgrade", "helper", answers=made(versions={**KEPT, "2.0.0": "2026-01-01"}))
    assert report["now"] == "1.1.0" and "no lockfile says which version is in use" in report["gaps"][0] and "No lockfile could be read here" in report["steps"][0]["do"][0]["by_hand"]


def test_a_private_neighbour_is_never_asked_about_and_speaks_through_its_installed_copy(shop):
    manifest = {**NEXT, "dependencies": {**NEXT["dependencies"], "@acme/ui": "^2.0.0", "@acme/data": "^1.0.0"}}
    shop.write({".npmrc": "@acme:registry=https://npm.acme.example/\n", "package.json": manifest, "package-lock.json": npm_lock(manifest, {**HELD, "@acme/ui": "2.1.0", "@acme/data": "1.0.0"}),
                "node_modules/@acme/ui/package.json": {"name": "@acme/ui", "version": "2.1.0", "peerDependencies": {"react": "^18"}}})
    report = shop("upgrade", "react", answers=AUTH)
    assert report["steps"][0]["holders"][0] == {"package": "npm:@acme/ui", "has": "2.1.0", "range": "^18", "ready": None, "when": "its registry was not asked"}
    assert report["gaps"] == ["not known whether 1 other package of this project would work with it: @acme/data"] and not any("acme" in line for line in shop.asked)
    assert "was not looked up" in shop("upgrade", "@acme/ui", answers=AUTH)["error"] and shop.asked == []


def test_without_a_network_nothing_is_planned(shop):
    report = shop("upgrade", "next", offline=True)
    assert not report["success"] and "npm gave no answer about next: npm could not be reached" in report["error"]


def test_a_python_package_has_its_holders_and_needs(desk):
    desk.write({"pyproject.toml": PYTHON % '"helper>=1,<2", "client~=1.0", "base>=1"', "uv.lock": uv_lock(helper="1.0", client="1.0", base="1.0")})
    answers = (made_for_python("helper", {"1.0": ("2020-01-01", ["base>=1"]), "2.0": ("2026-01-01", ["base>=2", 'other>=9; extra == "x"'])})
               | made_for_python("client", {"1.0": ("2020-01-01", ["helper<2"]), "1.5": ("2026-02-01", ['helper<2; python_version < "3.12"', "helper>=2"])})
               | made_for_python("base", {"1.0": "2020-01-01", "2.0": "2025-01-01"}))
    step, = desk("upgrade", "helper", answers=answers)["steps"]
    assert step["holders"] == [{"package": "pypi:client", "has": "1.0", "range": "<2", "ready": "1.5", "when": "before this step"}]
    assert step["needs"] == [{"package": "pypi:base", "has": "1.0", "range": ">=2", "ready": "2.0", "when": "before this step"}]
    assert step["do"] == [{"lockfile": "uv.lock", "edit": [{"file": "pyproject.toml", "kind": "dependencies", "name": "helper", "from": ">=1,<2", "to": ">=2,<3"}],
                           "run": ["uv lock --upgrade-package helper==2.0"], "then_install": "uv sync --locked --inexact"}]


def test_what_to_do_next_installs_last(shop):
    """Whatever a lockfile brings is checked before it lands on the disk, from the second step on as well."""
    order = shop("upgrade", "next", answers=AUTH)["next_action"]
    places = [order.index(words) for words in ("Ask the user first", "`packages step begin`", "make the edits and run the command", "`packages check --changed --base HEAD`", "install, mend the code", "`packages step end`", "Commit")]
    assert places == sorted(places)


def test_saved_answers_of_another_shape_are_asked_for_again(shop, forge, monkeypatch):
    shop("upgrade", "react", answers=AUTH)
    shop("upgrade", "react", answers=AUTH)
    assert not any(line.startswith("npm ") for line in shop.asked)
    monkeypatch.setattr(forge.package_facts, "FORMAT", forge.package_facts.FORMAT + " more")
    shop("upgrade", "react", answers=AUTH)
    assert "npm react" in shop.asked


def test_saved_flaws_with_other_fields_are_asked_for_again(desk, forge, monkeypatch):
    manifest = {"name": "shop", "dependencies": {"helper": "^1.0.0", "gadget": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.0.3", "gadget": "1.0.3"})})
    answers = {**made(records=flaw("helper", "1.1.0")), **made("gadget")}
    asked = [desk("outdated", answers=answers) and desk.asked.count("osv npm helper") for _ in range(2)]
    monkeypatch.setattr(forge.package_flaws.Flaw, "_fields", (*forge.package_flaws.Flaw._fields, "more"))
    desk("outdated", answers=answers)
    assert (*asked, desk.asked.count("osv npm helper")) == (1, 0, 1)


def test_the_newest_version_needs_no_step(desk):
    report = one(desk, KEPT, has="1.1.0")
    assert report["success"] and report["steps"] == [] and "needs no step" in report["next_action"] and report["in_use"] == []
    report = one(desk, {**KEPT, "1.1.0": ("2026-01-01", {"deprecated": "Use another"})}, has="1.1.0")
    assert report["steps"] == [] and report["in_use"] == ["its publisher gave it up (deprecated)"] and "another package" in report["next_action"]


@pytest.mark.parametrize("later,answers", [({"1.2.0": "2026-12-24"}, None), ({"1.2.0": ("2026-06-01", {"deprecated": "broken"})}, None), ({"1.2.0": "2026-06-01"}, flaw("helper", "1.2.0"))])
def test_a_command_never_goes_past_the_version_that_was_planned(desk, forge, later, answers):
    """`npm update` takes the newest that the range allows, so a range that allows the bad one is made narrower."""
    versions = {**KEPT, **later}
    step, = one(desk, versions, has="1.0.0", records=answers)["steps"]
    assert step["to"] == "1.1.0" and edits(step) == [("helper", "^1.0.0", "~1.1.0")] and "^1.1.0 would take a newer version too" in step["do"][0]["edit"][0]["narrower"]
    move, = desk("outdated", "--fresh", answers=made(versions=versions, records=answers))["together"]["do"]
    assert not forge.version_ranges.allows("npm", move["edit"][0]["to"], "1.2.0") and forge.version_ranges.allows("npm", move["edit"][0]["to"], "1.1.0")


@pytest.mark.parametrize("wanted,to,expected", [(">=14", "15", "^15.5.29"), ("latest", "15", "^15.5.29"), ("*", "15", "^15.5.29"), (">=14", "", None), ("latest", "", None)])
def test_an_open_range_does_not_lead_past_the_line_that_was_asked_for(shop, wanted, to, expected):
    manifest = {**NEXT, "dependencies": {**NEXT["dependencies"], "next": wanted}}
    shop.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {**HELD, "next": "15.5.20"})})
    step = shop("upgrade", "next", *(["--to", to] if to else []), answers=AUTH)["steps"][-1]
    assert edits(shop("upgrade", "next", *(["--to", to] if to else []), answers=AUTH)["steps"][0])[:1] == [("next", wanted, "^15.5.29")] if expected else step["to"] == "16.5.3"


def test_a_tag_never_skips_a_major(desk, forge):
    step = one(desk, {"1.0.0": "2020-01-01", "1.1.0": "2021-01-01", "2.0.0": "2026-01-01"}, wanted="latest")["steps"][0]
    (_, before, after), = edits(step)
    assert step["to"] == "1.1.0" and before == "latest" and forge.version_ranges.allows("npm", after, "1.1.0") and not forge.version_ranges.allows("npm", after, "2.0.0")


def test_what_holds_the_types_that_move_along_is_named(shop):
    """`@types/react-dom` 18 asks for `@types/react` 18, so npm would refuse the step."""
    manifest = {**NEXT, "devDependencies": {"@types/react": "^18.0.0", "@types/react-dom": "^18.0.0"}}
    shop.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {**HELD, "@types/react": "18.3.1", "@types/react-dom": "18.3.1"})})
    types = {"18.3.1": "2024-05-01", "19.0.0": "2025-01-01", "19.3.0": "2026-10-20"}
    dom = {number: (at, {"peerDependencies": {"@types/react": f"^{number.partition('.')[0]}.0.0"}}) for number, at in types.items()}
    step, = shop("upgrade", "react", answers=AUTH | made("@types/react", types) | made("@types/react-dom", dom))["steps"]
    assert step["along"] == {"react-dom": "19.3.1", "@types/react": "19.3.0", "@types/react-dom": "19.3.0"}


def test_a_package_that_only_an_override_names(desk):
    manifest = {"dependencies": {"react": "^18.2.0"}, "overrides": {"helper": "1.0.3"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"react": "18.3.1", "helper": "1.0.3"})})
    answers = made(records=flaw("helper", mended="1.1.0"))
    step, = desk("upgrade", "helper", answers=answers)["steps"]
    assert edits(step) == [("helper", "1.0.3", "1.1.0")] and step["do"][0]["edit"][0]["kind"] == "overrides"
    for names in (["helper"], []):
        report = desk("outdated", *names, answers=answers)
        assert [(row["package"], row["how"]) for row in report["fix_first"]] == [("npm:helper", "held by an override")] and "user's decision" in report["next_action"]
        assert report["forced"][0]["by"] == [{"file": "package.json", "kind": "overrides", "range": "1.0.3"}] and report["together"] == {}


def test_a_neighbour_that_gave_no_answer_is_a_gap(desk):
    desk.write({"pyproject.toml": PYTHON % '"helper>=1", "client~=1.0"', "uv.lock": uv_lock(helper="1.0", client="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "2.0": "2026-01-01"}) | made_for_python("client", {"1.0": ("2020-01-01", ["helper<2"])}) | {"pypi client 1.0": "pypi.org answered 503"}
    report = desk("upgrade", "helper", answers=answers)
    assert not report["success"] and any("not known whether 1 other package of this project would work with it: client" in gap for gap in report["gaps"])
    report = desk("outdated", "--fresh", answers=answers)
    assert not report["success"] and any("not known what 1 package of this project asks of the others: client" in gap for gap in report["gaps"])


def test_a_line_whose_first_release_has_two_numbers(desk):
    desk.write({"pyproject.toml": PYTHON % '"helper>=1"', "uv.lock": uv_lock(helper="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "5.1.9": "2026-01-01", "5.2": "2026-02-01", "5.2.4": "2026-03-01", "6.0": "2026-04-01"})
    assert [step["to"] for step in desk("upgrade", "helper", "--to", "5.2", answers=answers)["steps"]] == ["5.2.4"]
    assert [step["to"] for step in desk("upgrade", "helper", "--to", "==5.2", answers=answers)["steps"]] == ["5.2"]


def test_a_peer_that_is_missing_or_differs_between_workspaces(desk):
    root = {"workspaces": ["apps/*"]}
    web, admin = {"name": "web", "dependencies": {"helper": "^1.0.0", "base": "^1.0.0"}}, {"name": "admin", "dependencies": {"base": "^2.0.0"}}
    lock = npm_lock(root, {"helper": "1.0.0", "base": "2.5.0"})
    lock["packages"] |= {"apps/web": web, "apps/admin": admin, "apps/web/node_modules/base": {"version": "1.0.0", "resolved": "https://registry.npmjs.org/base/-/base-1.0.0.tgz"}}
    desk.write({"package.json": root, "package-lock.json": lock, "apps/web/package.json": web, "apps/admin/package.json": admin})
    versions = {"1.0.0": "2020-01-01", "2.0.0": ("2026-01-01", {"peerDependencies": {"base": "^2.5", "@acme/dom": "^10", "soft": "^1"}, "peerDependenciesMeta": {"soft": {"optional": True}}})}
    answers = made("base", {"1.0.0": "2020-01-01", "2.5.0": "2025-06-01"}) | made("@acme/dom", {"9.0.0": "2020-01-01", "10.1.0": "2025-01-01"}) | made(versions=versions)
    step, = desk("upgrade", "helper", answers=answers)["steps"]
    assert [(need["package"], need["has"], need["ready"]) for need in step["needs"]] == [("npm:@acme/dom", None, None), ("npm:base", "1.0.0", "2.5.0")]
    assert "the package manager should add it by itself" in step["needs"][0]["when"]


def test_an_alias_and_a_patched_entry_keep_their_form(desk):
    manifest = {"dependencies": {"react-18": "npm:react@^18.2.0", "helper": "patch:helper@npm%3A1.0.3#~/.yarn/patches/helper.patch"}}
    desk.write({"package.json": manifest, "yarn.lock": '__metadata:\n  version: 8\n\n"react-18@npm:react@^18.2.0":\n  version: 18.3.1\n  resolution: "react@npm:18.3.1"\n\n'
                '"helper@npm:1.0.3":\n  version: 1.0.3\n  resolution: "helper@npm:1.0.3"\n\n"helper@patch:helper@npm%3A1.0.3#~/.yarn/patches/helper.patch":\n  version: 1.0.3\n'
                '  resolution: "helper@patch:helper@npm%3A1.0.3#~/.yarn/patches/helper.patch::version=1.0.3&hash=abc"\n'})
    step, = desk("upgrade", "react", answers=AUTH | made())["steps"]
    assert ("react-18", "npm:react@^18.2.0", "npm:react@^19.3.1") in edits(step)
    step, = desk("upgrade", "helper", answers=made())["steps"]
    (name, before, after), = edits(step)
    assert (name, before, after) == ("helper", manifest["dependencies"]["helper"], "1.1.0") and step["patched"] == {"helper": "package.json"}
    assert "  patched by this project (package.json): make the patch for helper again, or drop it" in desk("upgrade", "helper", answers=made(), text=True)


def pipfile(python):
    lock = {"_meta": {"requires": {}, "sources": [{"name": "pypi", "url": "https://pypi.org/simple", "verify_ssl": True}]}, "default": {"helper": {"version": "==1.0"}}, "develop": {}}
    return {"Pipfile": f'[packages]\nhelper = "*"\n\n[requires]\n{python}\n', "Pipfile.lock": lock}


def test_the_python_of_a_pipfile_counts(desk):
    """pipenv takes no version that needs another Python than the one in `[requires]`."""
    answers = made_for_python("helper", {"1.0": "2020-01-01", "1.4": "2025-01-01", "1.5": "2026-01-01"})
    answers["pypi helper"]["releases"]["1.5"][0]["requires_python"] = ">=3.13"
    for wanted, target in (('python_version = "3.10"', "1.4"), ('python_full_version = "3.13.2"', "1.5"), ("", "1.5")):
        desk.write(pipfile(wanted))
        assert desk("upgrade", "helper", answers=answers)["target"] == target
        assert [row["to"] for row in desk("outdated", answers=answers)["together"]["packages"]] == [target]



def with_uv(python):
    return {"pyproject.toml": (PYTHON % '"helper>=1"').replace(">=3.11", python), "uv.lock": uv_lock(helper="1.0")}


POETRY = {"pyproject.toml": '[tool.poetry.dependencies]\npython = "^3.9"\nhelper = "^1.0"\n',
          "poetry.lock": '[[package]]\nname = "helper"\nversion = "1.0"\noptional = false\n\n[metadata]\nlock-version = "2.1"\npython-versions = "^3.9"\ncontent-hash = "x"\n'}


@pytest.mark.parametrize("files,lowest,fits", [
    (pipfile('python_version = "3.9"'), ">=3.9", True), (pipfile('python_version = "3"'), ">=3.9", True), (pipfile('python_full_version = "3.9.1"'), ">=3.9", False),
    ({"requirements.txt": "helper==1.0\n", ".python-version": "3.9\n"}, ">=3.9", True), (with_uv(">=3.9"), ">=3.8", True), (with_uv(">=3.9"), ">=3.9", False), (with_uv(">=3.9"), "<3.9,>=3.8", False),
    (with_uv("==3.9.*"), ">=3.8", True), (with_uv("==3.9.*"), ">=3.9", False), (POETRY, ">=3.8", False), (pipfile('python_full_version = "3.9.0"'), ">=3.8", False),
    ({"requirements.txt": "helper==1.0\n", ".python-version": "3.9.1\n"}, ">=3.8", False), ({"requirements.txt": "helper==1.0\n", ".python-version": "3.9.2\n"}, ">=3.8", True),
    ({**pipfile('python_version = "3.9"'), "tools/pyproject.toml": PYTHON % "", "tools/uv.lock": uv_lock()}, ">=3.9", True)])
def test_a_package_that_passes_over_the_first_releases_of_a_python(desk, files, lowest, fits):
    """cryptography does. Pipenv and pip take it on any later one, uv asks where its range begins, and Poetry wants it to run on each Python that the project names. Who names `3.9.1` has that one."""
    answers = made_for_python("helper", {"1.0": "2024-01-01", "1.1": "2026-01-01"}, flaw("helper", mended="1.1", ecosystem="PyPI"))
    answers["pypi helper"]["releases"]["1.1"][0]["requires_python"] = f"{lowest}, !=3.9.0, !=3.9.1"
    desk.write(files)
    report = desk("upgrade", "helper", answers=answers)
    assert [step["to"] for step in report["steps"]] == ["1.1"] * fits, report


def test_a_bound_that_hides_the_mended_version_is_what_stands_in_the_way(desk):
    versions = {"1.0.0": "2020-01-01", "2.0.0": "2026-01-01"}
    report = one(desk, versions, "--to", "1", records=flaw("helper", mended="2.0.0"))
    assert report["steps"] == [] and "helper 1.0.0 is the newest version for 1 to move to, and what speaks against it stays there" in report["next_action"], report
    assert "`packages upgrade helper`" in report["next_action"] and "do without it" not in report["next_action"]


def test_a_command_that_finds_no_versions_is_explained(desk):
    """What came along may refuse what moves, and only the package manager knows all of that."""
    desk.write({"pyproject.toml": PYTHON % '"boto3>=1.34", "helper>=1"', "uv.lock": uv_lock(boto3="1.34.1", helper="1.0", botocore="1.34.1", aiobotocore="2.13.1")})
    answers = made_for_python("boto3", {"1.34.1": "2024-06-21", "1.42.1": "2025-12-16"}) | made_for_python("helper", {"1.0": "2020-01-01", "1.1": "2026-01-01"})
    for args in (("upgrade", "boto3"), ("outdated",)):
        assert "Where the command finds no versions that go together, nothing has moved" in desk(*args, answers=answers)["next_action"]


def test_a_long_peer_range_still_holds_a_package_back(desk):
    parts = " || ".join(f"5.{minor}.x" for minor in range(10))
    manifest = {"dependencies": {"helper": "~5.9.0", "client": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "5.9.0", "client": "1.0.0"})})
    answers = made(versions={"5.9.0": "2025-01-01", "6.0.0": "2026-01-01"}) | made("client", {"1.0.0": ("2025-01-01", {"peerDependencies": {"helper": parts}})})
    row, = desk("upgrade", "helper", answers=answers)["held_back"]
    assert len(parts) > 80 and [(holder["package"], holder["ready"]) for holder in row["held_by"]] == [("npm:client", None)]
