"""What an upgrade plan says of the packages around the one that moves: who holds it, what goes with it, what it newly needs, and what no command can move."""

import json

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    PYTHON,
    Desk,
    edits,
    flaw,
    made,
    made_for_python,
    npm_lock,
    said,
    step_of,
    uv_lock,
)
from runtime_support import load_runtime

TWO = {"1.0.0": "2020-01-01", "2.0.0": "2026-01-01"}
THREE = {**TWO, "3.0.0": "2026-06-01"}
NEVER, ALREADY = "no newer version of it fits yet", "that is so with the version in use too, so nothing changes for it"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    return Desk(forge, tmp_path, monkeypatch, capsys)


@pytest.fixture
def step(desk):
    return step_of(desk)


def shop(desk, *names, has=None, asks=None, **more):
    """A project that asks for these packages, all of them at 1.0.0 unless `has` says more."""
    versions = {**dict.fromkeys(names, "1.0.0"), **(has or {})}
    manifest = {"name": "shop", "license": "MIT", "dependencies": {name: f"^{versions[name]}" for name in names}, **more}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, versions, asks)})


def beside(name, versions, peers, records=None):
    """The answers about a package whose versions ask for these packages beside them."""
    return made(name, {number: (at, {"peerDependencies": peers[number]} if number in peers else {}) for number, at in versions.items()}, records)


ONE = {"1.0.0": {"helper": "^1"}}


def test_a_step_that_another_package_refuses_gets_no_command(desk):
    """npm refuses to lock it, and whoever forces it runs what nobody answers for."""
    shop(desk, "helper", "gadget")
    answers = made(versions=TWO) | beside("gadget", {"1.0.0": "2020-01-01", "1.1.0": "2026-01-01"}, {**ONE, "1.1.0": {"helper": "^1"}})
    report = desk("upgrade", "helper", answers=answers)
    holder = {"package": "npm:gadget", "has": "1.0.0", "range": "^1", "ready": None, "when": NEVER}
    assert report["steps"] == [] and report["target"] == "1.0.0" and report["held_back"] == [{"to": "2.0.0", "published": "2026-01-01", "held_by": [holder]}]
    assert "Tell the user" in report["next_action"] and "`packages upgrade helper --to 2.0.0`" in report["next_action"] and "newest version" not in report["next_action"]
    text = desk("upgrade", "helper", answers=answers, text=True)
    assert "npm:helper 1.0.0: no step to take\n" in text and f"Held back: 2.0.0, published 2026-01-01\n  held by npm:gadget 1.0.0, which works with ^1: {NEVER}\n" in text
    forced, = desk("upgrade", "helper", "--to", "2", answers=answers)["steps"]
    assert forced["holders"] == [holder] and edits(forced) == [("helper", "^1.0.0", "^2.0.0")]


@pytest.mark.parametrize("at,entry,why", [("2026-02-01", {"deprecated": "broken"}, "its publisher advises against it"), ("2026-12-24", {}, "it came out less than a day ago"),
                                          ("2026-02-01", {"engines": {"node": ">=26"}}, "it needs Node >=26")])
def test_a_version_of_the_holder_that_is_none_to_move_to_is_named(desk, at, entry, why):
    shop(desk, "helper", "gadget", engines={"node": ">=20"})
    gadget = made("gadget", {"1.0.0": ("2020-01-01", {"peerDependencies": {"helper": "^1"}}), "2.0.0": (at, {"peerDependencies": {"helper": "^2"}, **entry})})
    row, = desk("upgrade", "helper", answers=made(versions=TWO) | gadget)["held_back"]
    assert row["held_by"][0]["when"] == f"2.0.0 fits, but {why}"


@pytest.mark.parametrize("later,to,passes,shut", [("^1 || ^3", ["3.0.0"], ["2"], []), ("^1 || ^2", ["2.0.0"], None, ["3.0.0"])])
def test_the_way_passes_a_line_that_others_refuse_and_ends_where_none_is_open(desk, later, to, passes, shut):
    shop(desk, "helper", "gadget")
    answers = made(versions=THREE) | beside("gadget", TWO, {**ONE, "2.0.0": {"helper": later}})
    report = desk("upgrade", "helper", answers=answers)
    assert [row["to"] for row in report["steps"]] == to and report["steps"][0].get("passes") == passes and [row["to"] for row in report["held_back"]] == shut
    assert ("What is held back" in report["next_action"]) == bool(shut) and report["steps"][0]["holders"][0]["when"] == "before this step"
    assert "2.0.0 fits, move it before this step with `packages upgrade gadget --to 2.0.0`" in desk("upgrade", "helper", answers=answers, text=True)


def test_who_refuses_the_version_in_use_as_well_holds_nothing(desk):
    shop(desk, "helper", "gadget", has={"helper": "2.0.0"})
    answers = made(versions=THREE) | beside("gadget", {"1.0.0": "2020-01-01"}, ONE)
    row, = desk("upgrade", "helper", answers=answers)["steps"]
    assert row["to"] == "3.0.0" and [holder["when"] for holder in row["holders"]] == [ALREADY]
    text = desk("upgrade", "helper", answers=answers, text=True)
    assert "  not made for the version in use either, so nothing changes for gadget\n" in text and "held by" not in text


@pytest.mark.parametrize("web,held", [({"helper": "^1.0.0"}, False), ({"helper": "^1.0.0", "gadget": "^1.0.0"}, True)])
def test_another_part_of_a_workspace_keeps_its_own_copy(desk, web, held):
    """npm gives `gadget` in the one part the old `helper`, whatever the other part asks for."""
    root, parts = {"name": "shop", "workspaces": ["apps/*"]}, {"web": {"name": "web", "dependencies": web}, "admin": {"name": "admin", "dependencies": {"gadget": "^1.0.0"}}}
    lock = npm_lock(root, {"helper": "1.0.0", "gadget": "1.0.0"})
    lock["packages"] |= {f"apps/{name}": part for name, part in parts.items()}
    desk.write({"package.json": root, "package-lock.json": lock, **{f"apps/{name}/package.json": part for name, part in parts.items()}})
    report = desk("upgrade", "helper", answers=made(versions=TWO) | beside("gadget", {"1.0.0": "2020-01-01"}, ONE))
    assert (len(report["steps"]), len(report["held_back"])) == ((0, 1) if held else (1, 0)) and (held or "holders" not in report["steps"][0])


@pytest.mark.parametrize("later,ready", [({"1.5": ["helper>=2,<3"], "2.0": ["helper>=3"]}, "1.5"), ({"1.5": ["helper<2"], "2.0": ["helper>=3"]}, None)])
def test_every_line_of_a_python_holder_is_asked_about(desk, later, ready):
    """The newest one may ask for more than the step gives, and an older one still fit."""
    desk.write({"pyproject.toml": PYTHON % '"helper>=1,<2", "client>=1,<2"', "uv.lock": uv_lock(helper="1.0", client="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "2.0": "2026-01-01"})
    report = desk("upgrade", "helper", answers=answers | made_for_python("client", {"1.0": ("2020-01-01", ["helper<2"]), **{number: ("2026-01-01", needs) for number, needs in later.items()}}))
    assert [row["ready"] for row in (report["steps"] or [{"holders": report["held_back"][0]["held_by"]}])[0]["holders"]] == [ready] and bool(report["steps"]) == bool(ready)


def test_what_fits_only_together_moves_in_the_same_step(desk):
    shop(desk, "helper", "gadget", "base")
    peers = {**ONE, "2.0.0": {"helper": "^2", "base": "^2"}}
    answers = made(versions=TWO) | beside("gadget", TWO, peers) | made("base", TWO)
    row, = desk("upgrade", "helper", answers=answers)["steps"]
    assert row["along"] == {"gadget": "2.0.0", "base": "2.0.0"} and [name for name, _, _ in edits(row)] == ["helper", "gadget", "base"]
    assert row["holders"] == [{"package": "npm:gadget", "has": "1.0.0", "range": "^1", "ready": "2.0.0", "when": "together with this step"}]
    assert [(need["package"], need["for"], need["when"]) for need in row["needs"]] == [("npm:base", "gadget", "together with this step")]
    assert "which works with ^1: 2.0.0 fits, move it together with this step\n" in desk("upgrade", "helper", answers=answers, text=True)
    bad = answers | beside("gadget", TWO, peers, flaw("gadget", "2.0.0", known="MAL-2026-1"))
    why = "2.0.0 fits, but OSV lists it as malware"
    assert [holder["when"] for holder in desk("upgrade", "helper", "--fresh", answers=bad)["held_back"][0]["held_by"]] == [why]
    row, = desk("upgrade", "helper", "--to", "2", answers=bad)["steps"]  # What gadget alone would need stays as well.
    assert "along" not in row and edits(row) == [("helper", "^1.0.0", "^2.0.0")] and [holder["when"] for holder in row["holders"]] == [why]


def test_the_types_of_all_that_moves_go_along_and_all_uses_are_listed(desk):
    """`@types/react-dom` belongs to `react-dom`, which moves with `react`."""
    shop(desk, "helper", "gadget", "@types/gadget")
    desk.write({"app.ts": 'import { one } from "helper";\nimport { two } from "gadget/client";\n', "types.ts": 'import type { Three } from "@types/gadget";\n'})
    mine = {number: (at, {"repository": "acme/helper"}) for number, at in TWO.items()}
    report = desk("upgrade", "helper", answers=made(versions=TWO) | made("gadget", mine) | made("@types/gadget", {"1.0.0": "2020-01-01", "2.0.5": "2026-02-01"}))
    assert report["steps"][0]["along"] == {"gadget": "2.0.0", "@types/gadget": "2.0.5"} and [row["module"] for row in report["uses"]["modules"]] == ["gadget/client", "helper"]


YARN = {"yarn 4": '__metadata:\n  version: 8\n\n"helper@npm:^1.0.0":\n  version: 1.0.0\n  resolution: "helper@npm:1.0.0"\n  dependencies:\n    middle: "npm:^1.0.0"\n\n'
                  '"middle@npm:^1.0.0":\n  version: 1.0.0\n  resolution: "middle@npm:1.0.0"\n',
        "yarn 1": '# yarn lockfile v1\n\n\nhelper@^1.0.0:\n  version "1.0.0"\n  resolved "https://registry.yarnpkg.com/helper/-/helper-1.0.0.tgz#x"\n  dependencies:\n    middle "^1.0.0"\n\n'
                  'middle@^1.0.0:\n  version "1.0.0"\n  resolved "https://registry.yarnpkg.com/middle/-/middle-1.0.0.tgz#x"\n'}
PEER = made(versions={"1.0.0": "2020-01-01", "2.0.0": ("2026-01-01", {"peerDependencies": {"middle": "^1.0.0"}})}) | made("middle", {"1.0.0": "2020-01-01", "1.2.0": "2025-01-01", "2.0.0": "2026-01-01"})


@pytest.mark.parametrize("tool", YARN)
@pytest.mark.parametrize("kind", ["dependencies", "devDependencies"])
def test_a_peer_that_the_old_version_brought_itself_is_asked_for(desk, tool, kind):
    """yarn adds no peer, so without the edit the new version does not find it."""
    desk.write({"package.json": {"name": "shop", "license": "MIT", kind: {"helper": "^1.0.0"}}, "yarn.lock": YARN[tool]})
    row, = desk("upgrade", "helper", answers=PEER)["steps"]
    assert row["needs"] == [{"package": "npm:middle", "has": None, "range": "^1.0.0", "ready": "1.2.0", "when": "add it together with this step"}]
    assert row["do"][0]["edit"][1] == {"file": "package.json", "kind": kind, "name": "middle", "from": "", "to": "^1.2.0", "new": "beside helper"} and len(row["do"][0]["run"]) == 1
    text = desk("upgrade", "helper", answers=PEER, text=True)
    assert f"  edit package.json, {kind}: add middle ^1.2.0\n" in text and "needs npm:middle ^1.0.0, which no manifest here asks for: add it together with this step, in 1.2.0\n" in text
    assert ("puts the packages on the disk as well" in text) == (tool == "yarn 1")


def test_a_peer_that_others_supply_or_the_tool_adds_needs_no_edit(desk):
    desk.write({"package.json": {"name": "shop", "license": "MIT", "dependencies": {"helper": "^1.0.0"}},
                "yarn.lock": YARN["yarn 4"] + '\n"gadget@npm:^1.0.0":\n  version: 1.0.0\n  resolution: "gadget@npm:1.0.0"\n  dependencies:\n    middle: "npm:^1.0.0"\n'})
    assert "needs" not in desk("upgrade", "helper", answers=PEER)["steps"][0]
    (desk.root / "yarn.lock").unlink()
    shop(desk, "helper")
    row, = desk("upgrade", "helper", answers=PEER)["steps"]
    assert "should add it by itself" in row["needs"][0]["when"] and [name for name, _, _ in edits(row)] == ["helper"]


def test_a_peer_from_a_private_registry_is_not_looked_up(desk):
    desk.write({"package.json": {"name": "shop", "license": "MIT", "dependencies": {"helper": "^1.0.0"}}, ".npmrc": "@acme:registry=https://npm.acme.example/\n",
                "yarn.lock": YARN["yarn 4"].partition("\n  dependencies")[0] + "\n"})
    row, = desk("upgrade", "helper", answers=made(versions={"1.0.0": "2020-01-01", "2.0.0": ("2026-01-01", {"peerDependencies": {"@acme/dom": "^1"}})}))["steps"]
    assert row["needs"][0]["when"] == "add it together with this step. Its registry was not asked which version fits" and "@acme" not in desk.sent and [name for name, _, _ in edits(row)] == ["helper"]


def test_an_extra_that_the_project_asks_for_holds_too(desk):
    """`celery[redis]` limits redis, and uv finds no solution past that. `celery` alone does not."""
    asks = ["kombu>=5.3", 'redis!=4.5.5,<6.0.0,>=4.5.2; extra == "redis"', 'gadget<1; extra == "other-one"']
    answers = made_for_python("celery", {"5.4.0": ("2024-04-17", asks)}) | made_for_python("redis", {"5.0.8": "2024-07-30", "5.2.1": "2024-12-06", "6.4.0": "2025-08-07"})
    for wanted, stops in (("celery[redis]>=5.4", ["5.2.1"]), ("celery>=5.4", ["5.2.1", "6.4.0"])):
        desk.write({"pyproject.toml": PYTHON % f'"{wanted}", "redis>=5,<6"', "uv.lock": uv_lock(celery="5.4.0", redis="5.0.8", kombu="5.3.0")})
        report = desk("upgrade", "redis", answers=answers)
        assert [step["to"] for step in report["steps"]] == stops, report
        assert [row["package"] for held in report["held_back"] for row in held["held_by"]] == ["pypi:celery"] * (len(stops) == 1)


def typescripts(native, plain, helper="1.0.0", **says):
    """TypeScript 7 beside 6, as Microsoft advises: another package lies under the name `typescript`."""
    manifest = {"name": "shop", "license": "MIT", "devDependencies": {"@typescript/native": f"npm:typescript@^{native}", "helper": "^1.0.0", "typescript": f"npm:@typescript/typescript6@^{plain}"}}
    lock = npm_lock(manifest, {"helper": helper}, {"helper": says})
    lock["packages"] |= {f"node_modules/{place}": {"name": name, "version": version, "resolved": f"https://registry.npmjs.org/{name}/-/{name.split('/')[-1]}-{version}.tgz"}
                         for place, name, version in (("@typescript/native", "typescript", native), ("typescript", "@typescript/typescript6", plain))}
    return {"package.json": manifest, "package-lock.json": lock}


def side_by_side(desk, native, plain):
    desk.write(typescripts(native, plain))


def test_a_peer_is_what_lies_under_its_name(desk):
    peers = {"1.1.0": {"typescript": "^5.6.3 || ^6.0.0"}, "2.0.0": {"typescript": "^5.6.3 || ^6.0.0"}}
    answers = beside("helper", {"1.0.0": "2020-01-01", "1.1.0": "2025-01-01", "2.0.0": "2026-01-01"}, peers)
    answers |= made("typescript", {"6.0.2": "2026-03-01", "7.0.2": "2026-07-01"}) | made("@typescript/typescript6", {"6.0.2": "2026-07-01", "5.0.2": "2025-07-01"})
    side_by_side(desk, "7.0.2", "6.0.2")
    report = desk("upgrade", "helper", answers=answers)
    assert [step["to"] for step in report["steps"]] == ["1.1.0", "2.0.0"] and report["held_back"] == [], report
    assert [row["package"] for row in desk("outdated", answers=answers)["together"]["packages"]] == ["npm:helper"]
    assert not any("typescript" in reason for reason in desk.check("helper@2.0.0", answers=answers)["reasons"])
    side_by_side(desk, "6.0.2", "5.0.2")  # Now the package called typescript would fit, and the one under that name does not.
    assert "it needs typescript ^5.6.3 || ^6.0.0, and this project has 5.0.2 (package.json)" in desk.check("helper@2.0.0", answers=answers)["reasons"]
    held, = desk("upgrade", "helper", "--to", "2.0.0", answers=answers)["steps"][0]["needs"]
    assert (held["package"], held["has"]) == ("npm:@typescript/typescript6", "5.0.2")


def test_who_asks_for_the_name_of_an_alias_holds_what_lies_there(desk):
    """`gadget` works with `typescript` 6 alone, and that is another package here, which must not pass it by."""
    side_by_side(desk, "7.0.2", "6.0.2")
    manifest = json.loads((desk.root / "package.json").read_text())
    manifest["devDependencies"]["gadget"] = "^1.0.0"
    desk.write({"package.json": manifest})
    lock = json.loads((desk.root / "package-lock.json").read_text())
    lock["packages"][""] = manifest
    lock["packages"]["node_modules/gadget"] = {"version": "1.0.0", "resolved": "https://registry.npmjs.org/gadget/-/gadget-1.0.0.tgz"}
    desk.write({"package-lock.json": lock})
    answers = made(versions={"1.0.0": "2020-01-01"}) | beside("gadget", {"1.0.0": "2020-01-01"}, {"1.0.0": {"typescript": "^6.0.0"}})
    answers |= made("typescript", {"7.0.2": "2026-07-01", "8.0.0": "2026-10-01"}) | made("@typescript/typescript6", {"6.0.2": "2026-07-01", "7.0.0": "2026-10-01"})
    assert [step["to"] for step in desk("upgrade", "typescript", answers=answers)["steps"]] == ["8.0.0"]
    report = desk("upgrade", "@typescript/typescript6", answers=answers)
    assert report["steps"] == [] and [row["package"] for held in report["held_back"] for row in held["held_by"]] == ["npm:gadget"], report
    assert {row["package"]: row.get("held_by") for row in desk("outdated", answers=answers)["one_at_a_time"]} == {"npm:typescript": None, "npm:@typescript/typescript6": ["gadget"]}


@pytest.mark.parametrize("more,held", [({}, False), ({"b/pyproject.toml": '"gadget>=1", "helper>=1"'}, True), ({"requirements.txt": "gadget==1.0\n"}, False), ({"a/requirements.txt": "gadget==1.0\n"}, True)])
def test_a_python_project_beside_it_holds_nothing(desk, more, held):
    """Each lockfile has an environment of its own. One package holds the other where the same lockfile answers for both, or a list beside it asks for one of them."""
    files = {"a/pyproject.toml": '"helper>=1"', "b/pyproject.toml": '"gadget>=1"', **more}
    desk.write({name: PYTHON % text if name.endswith(".toml") else text for name, text in files.items()} | {"a/uv.lock": uv_lock(helper="1.0"), "b/uv.lock": uv_lock(gadget="1.0", helper="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "2.0": "2026-01-01"}) | made_for_python("gadget", {"1.0": ("2020-01-01", ["helper<2"])})
    assert bool(desk("upgrade", "helper", answers=answers)["held_back"]) is held
    row, = desk("outdated", answers=answers)["one_at_a_time"]
    assert row["package"] == "pypi:helper" and row.get("held_by", []) == ["gadget"] * held


HEADER = "# This file is autogenerated by pip-compile with Python 3.12\n# by the following command:\n#\n#    pip-compile requirements.in\n#\n"
APPS = {  # How an app keeps its versions: %s stands for the one of `helper`.
    "uv": {"pyproject.toml": PYTHON % '"helper==%s"', "uv.lock": uv_lock(helper="%s")}, "pinned by hand": {"requirements.txt": "helper==%s\n"},
    "compiled": {"requirements.in": "helper==%s\n", "requirements.txt": HEADER + "helper==%s\n    # via -r requirements.in\n"},
    "without a lockfile": {"pyproject.toml": PYTHON % '"helper==%s"', "requirements.txt": "helper==%s\n"}}
OF_TOOLS = {"tools/pyproject.toml": PYTHON % '"gadget>=1"', "tools/uv.lock": uv_lock(gadget="1.0", helper="2.0")}
COMPILED = {"tools/requirements.in": "gadget\n", "tools/requirements.txt": f"{HEADER}gadget==1.0\n    # via -r requirements.in\nhelper==2.0\n    # via gadget\n"}


BY_HAND = {"tools/requirements.txt": "gadget==1.0\n"}


@pytest.mark.parametrize("app,tools,named", [
    *((app, OF_TOOLS, False) for app in APPS), ("uv", COMPILED, False), ("uv", BY_HAND, False), ("uv", {"requirements-dev.txt": "gadget==1.0\n"}, True), ("pinned by hand", BY_HAND, True),
    ("without a lockfile", BY_HAND, True)])
def test_a_python_project_takes_nothing_from_the_one_above_it(desk, app, tools, named):
    """The app still has Pydantic 1, and its tools have 2 in a lockfile of their own, or a list that pip installs without a look at the app's lockfile. Lists by hand add up, and one beside a lockfile goes where that goes."""
    helpers = made_for_python("helper", {"1.0": "2020-01-01", "2.0": "2025-01-01"})
    desk.write({**{file: text.replace("%s", "1.0") for file, text in APPS[app].items()}, **tools})
    step, = desk("upgrade", "gadget", answers=helpers | made_for_python("gadget", {"1.0": ("2020-01-01", ["helper"]), "2.0": ("2026-01-01", ["helper>=2"])}))["steps"]
    assert step["to"] == "2.0" and [(row["package"], row["has"]) for row in step.get("needs") or ()] == [("pypi:helper", "1.0")] * named, step
    desk.write({file: text.replace("%s", "2.0") for file, text in APPS[app].items()})  # What the app has moved on to refuses nothing below either.
    report = desk("upgrade", "gadget", "--fresh", answers=helpers | made_for_python("gadget", {"1.0": ("2020-01-01", ["helper"]), "2.0": ("2026-01-01", ["helper<2"])}))
    assert [step["to"] for step in report["steps"]] == ["2.0"] * (not named)


@pytest.mark.parametrize("taken,held", [("", False), ("-r ../old/requirements.txt\n", True), ("-r ../../base.txt\n", True)])
def test_services_with_lists_of_their_own(desk, taken, held):
    """What one asks for holds nothing back in the other, unless a list takes in the other's."""
    desk.write({"services/api/requirements.txt": f"{taken}gadget==1.0\n", "services/old/requirements.txt": "holder==1.0\nhelper==1.0\n", "base.txt": "-r services/old/requirements.txt\n"})
    answers = (made_for_python("gadget", {"1.0": "2020-01-01", "1.1": ("2025-01-01", ["helper>=1.1"]), "2.0": "2025-11-01"}) | made_for_python("helper", {"1.0": "2020-01-01"})
               | made_for_python("holder", {"1.0": ("2020-01-01", ["gadget<2"])}))
    assert ["2.0" in {step["to"] for step in desk("upgrade", "gadget", answers=answers)["steps"]}] == [not held]
    report = desk("outdated", answers=answers)
    assert ([row["package"] for row in (report["together"] or {"packages": []})["packages"]], [row.get("held_by") for row in report["one_at_a_time"]]) == (([], [["holder"]]) if held else (["pypi:gadget"], [None])), report


@pytest.mark.parametrize("kind", ["npm", "pypi"])
@pytest.mark.parametrize("old,new,held", [("<2", ">=1", []), (">=1", "<2", ["2.0.0"])])
def test_another_part_of_the_project_has_an_older_neighbour(desk, kind, old, new, held):
    """Only the version that stands where ours does can hold it back."""
    if kind == "npm":
        parts = {"one": {"gadget": "^1.0.0", "holder": "^2.0.0"}, "two": {"holder": "^1.0.0"}}
        lock = npm_lock({"workspaces": ["apps/*"]}, {"gadget": "1.0.0", "holder": "2.0.0"})
        lock["packages"] |= {f"apps/{name}": {"name": name, "dependencies": asked} for name, asked in parts.items()} | {f"node_modules/{name}": {"resolved": f"apps/{name}", "link": True} for name in parts}
        lock["packages"]["apps/two/node_modules/holder"] = {"version": "1.0.0", "resolved": "https://registry.npmjs.org/holder/-/holder-1.0.0.tgz"}
        desk.write({"package.json": {"workspaces": ["apps/*"]}, "package-lock.json": lock, **{f"apps/{name}/package.json": {"name": name, "dependencies": asked} for name, asked in parts.items()}})
        answers = made("gadget", {"1.0.0": "2020-01-01", "2.0.0": "2025-11-01"}) | beside("holder", {"1.0.0": "2020-01-01", "2.0.0": "2025-01-01"}, {"1.0.0": {"gadget": old}, "2.0.0": {"gadget": new}})
    else:
        desk.write({"one/requirements.txt": "gadget==1.0.0\nholder==2.0.0\n", "two/requirements.txt": "holder==1.0.0\n"})
        answers = made_for_python("gadget", {"1.0.0": "2020-01-01", "2.0.0": "2025-11-01"}) | made_for_python("holder", {"1.0.0": ("2020-01-01", [f"gadget{old}"]), "2.0.0": ("2025-01-01", [f"gadget{new}"])})
    report = desk("upgrade", "gadget", answers=answers)
    assert [row["has"] for back in report["held_back"] for row in back["held_by"]] == held and [step.get("holders") for step in report["steps"]] == [None] * (not held), report
    assert {row["package"]: row.get("held_by") for row in desk("outdated", answers=answers)["one_at_a_time"]}[f"{kind}:gadget"] is None


TOGETHER = uv_lock(gadget="1.0", helper="1.0")


@pytest.mark.parametrize("files", [
    {"pyproject.toml": PYTHON % "" + '[tool.uv.workspace]\nmembers = ["libs/*"]\n', "uv.lock": TOGETHER, "libs/one/pyproject.toml": PYTHON % '"gadget>=1"', "libs/two/pyproject.toml": PYTHON % '"helper==1.0"'},
    {"app/pyproject.toml": PYTHON % '"shared"' + '[tool.uv.sources]\nshared = { path = "../shared", editable = true }\n', "shared/pyproject.toml": PYTHON % '"gadget>=1", "helper"',
     "app/uv.lock": TOGETHER + '\n[[package]]\nname = "shared"\nversion = "1"\nsource = { editable = "../shared" }\n'}])
def test_what_one_lockfile_answers_for_goes_together(desk, files):
    """The parts of a workspace, and a package of the project's own whose lockfile lies in the folder that takes it."""
    desk.write(files)
    answers = made_for_python("gadget", {"1.0": ("2020-01-01", ["helper"]), "2.0": ("2026-01-01", ["helper>=2"])}) | made_for_python("helper", {"1.0": "2020-01-01", "2.0": "2025-01-01"})
    step, = desk("upgrade", "gadget", answers=answers)["steps"]
    assert [(row["package"], row["has"]) for row in step["needs"]] == [("pypi:helper", "1.0")]


def test_what_a_step_asks_for_is_no_holder(desk):
    """The user waits for a release of the package itself then, and not of the one that is too new for it."""
    shop(desk, "helper", "gadget", has={"gadget": "2.0.0"})
    answers = beside("helper", TWO, {"2.0.0": {"gadget": "^1.0.0"}}) | made("gadget", TWO)
    row, = desk("upgrade", "helper", answers=answers)["held_back"]
    assert row["held_by"] == [{"package": "npm:gadget", "has": "2.0.0", "range": "^1.0.0", "ready": None, "when": NEVER, "needed": True}]
    text = desk("upgrade", "helper", answers=answers, text=True)
    assert f"  needs npm:gadget ^1.0.0, and this project has 2.0.0: {NEVER}\n" in text and "held by npm:gadget" not in text and "wait for a release that fits" in text


def test_a_change_that_forgot_the_peer_says_so(step):
    before = {"package.json": {"name": "shop", "license": "MIT", "dependencies": {"helper": "^1.0.0"}}, "yarn.lock": YARN["yarn 4"]}
    after = {"package.json": {**before["package.json"], "dependencies": {"helper": "^2.0.0"}}, "yarn.lock": YARN["yarn 4"].partition("\n  dependencies")[0].replace("1.0.0", "2.0.0") + "\n"}
    row, = step(before, after, answers=PEER)["packages"]
    assert row["verdict"] == "look first" and row["reasons"] == ["it needs middle ^1.0.0 beside it, which this project does not have, and yarn leaves it to you to add it"]


@pytest.mark.parametrize("base,moves,waits", [
    ("2.0.0", {"helper": "1.0.0"}, {"gadget": "it asks for base ^1, and this project has 2.0.0"}),  # Like @types/react-dom 18.3, once @types/react is at 19.
    ("1.0.0", {"gadget": "1.1.0"}, {})])
def test_what_would_not_fit_the_others_does_not_move_with_them(desk, base, moves, waits):
    shop(desk, "gadget", "base", has={"base": base})
    answers = beside("gadget", {"1.0.0": "2020-01-01", "1.1.0": "2026-01-01"}, {"1.1.0": {"base": "^1"}}) | made("base", {number: at for number, at in TWO.items() if number <= base})
    report = desk("outdated", answers=answers)
    assert {row["package"].removeprefix("npm:"): row["to"] for row in report["together"].get("packages", [])} == ({} if waits else moves)
    assert {row["package"].removeprefix("npm:"): row["why"] for row in report["waiting"]} == waits


def test_a_package_stays_where_another_one_needs_it(desk):
    """`base` 1.1 is refused by `gadget`, which has no newer version, and `middle` 1.1 needs just that `base`."""
    shop(desk, "gadget", "base", "middle", "helper")
    more = {"1.0.0": "2020-01-01", "1.1.0": "2026-01-01"}
    answers = (beside("gadget", {"1.0.0": "2020-01-01"}, {"1.0.0": {"base": "~1.0.0"}}) | made("base", more) | beside("middle", more, {"1.0.0": {"base": "^1.0.0"}, "1.1.0": {"base": "^1.1.0"}})
               | beside("helper", more, {"1.0.0": {"gadget": "^3"}, "1.1.0": {"gadget": "^3"}}))
    report = desk("outdated", answers=answers)
    assert [row["package"] for row in report["together"]["packages"]] == ["npm:helper"]  # What did not fit before either is no reason to wait.
    assert [(row["package"], row["why"]) for row in report["waiting"]] == [("npm:base", "gadget 1.0.0 asks for ~1.0.0"), ("npm:middle", "it asks for base ^1.1.0, and this project has 1.0.0")]


def came(desk, asks, versions, records, **has):
    """What `upgrade helper` says of copies that others brought in."""
    shop(desk, *asks, has={"helper": "1.0.3", **has}, asks={name: {"dependencies": {"helper": wanted}} for name, wanted in asks.items()})
    return desk("upgrade", "helper", answers=made(versions=versions, records=records))


@pytest.mark.parametrize("asks,held,moves", [({"gadget": "~1.0.0"}, ["gadget 1.0.0"], False), ({"gadget": "~1.0.0", "middle": "^1.0.0"}, ["gadget 1.0.0"], True), ({"gadget": "^1.0.0"}, [], True)])
def test_a_copy_that_its_holders_never_let_go_gets_no_command(desk, asks, held, moves):
    """A renewal stays inside the ranges of those who ask, so it would move nothing, and nobody would hear why."""
    versions = {"1.0.3": "2020-01-01", "1.1.0": "2026-01-01"}
    along = came(desk, asks, versions, flaw("helper", mended="1.1.0"))["came_along"]
    assert [row["package"] for row in along["packages"][0].get("held_by", [])] == held and bool(along["do"]) == moves and along["brought_in_by"] == ["npm ls helper --package-lock-only"]
    text = desk("upgrade", "helper", answers=made(versions=versions, records=flaw("helper", mended="1.1.0")), text=True)
    assert ("-> 1.1.0, held by gadget 1.0.0 (~1.0.0)" in text) == bool(held) == ("no command moves that copy" in text) and ("npm update helper" in text) == moves


def test_a_copy_without_a_better_version_gets_no_command(desk):
    desk.write({"pyproject.toml": PYTHON % '"gadget>=1"', "uv.lock": uv_lock(gadget="1.0", helper="1.0")})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}, flaw("helper", mended="1.5", ecosystem="PyPI")) | made_for_python("gadget", {"1.0": "2020-01-01"})
    answers["pypi helper"]["releases"]["1.5"][0]["requires_python"] = ">=3.13"
    for args in (("upgrade", "helper"), ("outdated",)):
        report = desk(*args, answers=answers)
        assert report["came_along"]["do"] == [] and report["came_along"]["packages"][0]["waits"] == "1.5 is out, but it needs Python >=3.13" and "Renew" not in report["next_action"]
        assert "tell the user, who may decide on an override" in report["next_action"] and "; 1.5 is out, but it needs Python >=3.13" in desk(*args, answers=answers, text=True)


NODE = {"18.19.0": "2024-01-01", "18.20.0": "2025-01-01", "22.1.0": "2025-02-01", "22.9.0": "2026-01-01", "26.0.0": "2026-06-01"}


@pytest.mark.parametrize("has,together,waiting", [("18.19.0", ["18.20.0"], ["26.0.0"]), ("22.1.0", ["22.9.0"], ["26.0.0"])])
def test_the_types_of_node_follow_the_node_that_the_project_runs(desk, has, together, waiting):
    """They describe the functions of one Node, and newer ones let code through that fails at run time. Who has taken newer ones already still gets their patches."""
    shop(desk, "@types/node", has={"@types/node": has}, engines={"node": ">=18"})
    report = desk("outdated", answers=made("@types/node", NODE))
    assert [row["to"] for row in report["together"]["packages"]] == together and [row["newest"] for row in report["waiting"]] == waiting and report["one_at_a_time"] == []
    row = desk.check("@types/node@26.0.0", answers=made("@types/node", NODE))
    assert row["verdict"] == "fine" and any("describes the functions of Node >=26" in note for note in row["notes"])


def test_the_lines_up_to_the_newest_are_counted(desk):
    """Also those without a good version, and none where the newest stands on the same line."""
    shop(desk, "helper", "gadget")
    helper = made(versions={"1.0.0": "2020-01-01", "2.0.0": ("2021-01-01", {"deprecated": "broken"}), "3.0.0": "2026-01-01"})
    report = desk("outdated", answers=helper | made("gadget", {"1.0.0": "2020-01-01", "1.1.0": "2026-01-01"}))
    assert [(row["package"], row["lines"]) for row in report["one_at_a_time"]] == [("npm:helper", 2)]


def test_a_bound_that_was_named_stands_in_the_answer(desk):
    shop(desk, "helper")
    assert "helper 1.0.0 is the newest version for 1, so" in desk("upgrade", "helper", "--to", "1", answers=made(versions=TWO))["next_action"]


def test_the_files_beyond_the_examples_are_counted(desk):
    shop(desk, "helper")
    desk.write({f"{name}.js": 'import { one } from "helper";\n' for name in "abcde"})
    assert "  helper: one (5); a.js, b.js, c.js and 2 more\n" in desk("upgrade", "helper", answers=made(versions=TWO), text=True)


PAIR = {"package.json": {"name": "shop", "license": "MIT", "dependencies": {"helper": "^1.0.0"}}}


def locked(helper, wanted):
    """A project in which gadget, which came along, asks for a helper beside it."""
    manifest = {**PAIR["package.json"], "dependencies": {"helper": helper}}
    return {"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": helper, "gadget": "1.0.0"}, {"gadget": {"peerDependencies": {"helper": wanted}}})}


@pytest.mark.parametrize("was,helper,wanted,speaks", [("1.0.0", "2.0.0", "^1", True), ("1.0.0", "2.0.0", "^1 || ^2", False), ("1.0.0", "2.0.0", "^3", False), ("1.0.0", "2.0.0-rc.1", "*", False)])
def test_a_change_that_leaves_another_package_with_a_peer_that_does_not_fit(step, was, helper, wanted, speaks):
    """What did not fit before is no news, and a pre-release that somebody chose suits whoever takes any version."""
    versions = {"1.0.0": "2020-01-01", "2.0.0-rc.1": "2025-01-01", "2.0.0": "2026-01-01"}
    row, = step(locked(was, wanted), locked(helper, wanted), answers=made(versions=versions))["packages"]
    told = [reason for reason in row["reasons"] if "suits those that need it beside them" in reason]
    assert told == ([f"no version of it in package-lock.json suits those that need it beside them: gadget 1.0.0 works with {wanted}"] if speaks else [])


def test_a_package_that_came_with_a_peer_that_does_not_fit(step):
    before = {**locked("1.0.0", "^1"), "package-lock.json": npm_lock(PAIR["package.json"], {"helper": "1.0.0"})}
    report = step(before, locked("1.0.0", "^2"), answers=made("gadget", {"1.0.0": "2020-01-01"}))
    row, = report["packages"]
    assert row["package"] == "npm:gadget" and row["reasons"] == ["it needs helper ^2, and package-lock.json has 1.0.0"]


def test_a_peer_of_a_change_is_what_lies_under_its_name(step):
    """A linter for TypeScript 6 finds it under that name, whatever version the package of the same name has beside it."""
    peers = {"peerDependencies": {"typescript": "^5.6.3 || ^6.0.0"}}
    answers = made(versions={"1.0.0": "2020-01-01", "1.1.0": ("2025-01-01", peers)}) | made("@typescript/typescript6", {"6.0.2": "2026-01-01", "7.0.0": "2026-10-01"}) | made("typescript", {"7.0.2": "2026-07-01"})
    assert said(step(typescripts("7.0.2", "6.0.2"), typescripts("7.0.2", "6.0.2", "1.1.0", **peers), answers=answers)) == ({"npm:helper": "fine"}, "")
    row, = step(typescripts("7.0.2", "6.0.2", "1.1.0", **peers), typescripts("7.0.2", "7.0.0", "1.1.0", **peers), answers=answers)["packages"]
    assert row["package"] == "npm:@typescript/typescript6" and "no version of it in package-lock.json suits those that need it beside them: helper 1.1.0 works with ^5.6.3 || ^6.0.0" in row["reasons"]
