"""`packages check --changed` says what is new about a package that the project had already, and nothing that was true of the version before."""

import json

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    KEPT,
    PYTHON,
    Desk,
    flaw,
    made,
    made_for_python,
    npm_lock,
    step_of,
    uv_lock,
)
from runtime_support import load_runtime

SHOP = {"name": "shop", "license": "MIT", "engines": {"node": ">=20"}, "dependencies": {"helper": "^1.0.0", "react": ">=17"}}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def step(forge, tmp_path, monkeypatch, capsys):
    """What the check says of the way from one set of files to another."""
    return step_of(Desk(forge, tmp_path, monkeypatch, capsys))


def shop(helper, react="18.3.1"):
    return {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": helper, "react": react})}


def raised(entry, had=None, **rest):
    """The answers about a helper whose 1.1.0 has one more line in its manifest, and whose 1.0.10 has another one."""
    return made(versions={**KEPT, "1.0.10": (KEPT["1.0.10"], entry if had is None else had), "1.1.0": (KEPT["1.1.0"], entry)}, **rest)


@pytest.mark.parametrize("entry,words", [
    ({"license": "SEE LICENSE IN LICENSE.md"}, "its licence is one of its own: read it"), ({"license": "GPL-3.0-only"}, "can oblige you to publish your own code"),
    ({"license": None}, "it states no licence"), ({"engines": {"node": ">=22"}}, "needs Node >=22, and this project supports >=20 (package.json)"),
    ({"peerDependencies": {"react": "^17"}}, "it needs react ^17, and this project has 18.3.1 (package.json)")])
def test_what_the_version_before_had_too_is_no_news(step, entry, words):
    """Else a package under a licence of its own would be worth a look again with every release."""
    [row] = step(shop("1.0.10"), shop("1.1.0"), answers=raised(entry))["packages"]
    assert row["verdict"] == "fine" and row["reasons"] == [] and row["notes"][0].startswith("1.0.10 had this too: ") and words in row["notes"][0], row
    [row] = step.desk("check", "--changed", "--base", "HEAD", "--fresh", answers=raised(entry, had={}))["packages"]
    assert row["verdict"] == "look first" and words in row["reasons"][0] and "notes" not in row, row
    assert words in step.desk("check", "helper", answers=raised(entry))["packages"][0]["reasons"][0]  # Who asks about the package itself hears all of it.


def test_another_licence_or_another_demand_is_news(step):
    for entry, had, words in (({"license": "BUSL-1.1"}, {"license": "GPL-3.0-only"}, '"BUSL-1.1", limits'), ({"engines": {"node": ">=24"}}, {"engines": {"node": ">=22"}}, "1.1.0 needs Node >=24")):
        [row] = step(shop("1.0.10"), shop("1.1.0"), "--fresh", answers=raised(entry, had=had))["packages"]
        assert row["verdict"] == "look first" and words in row["reasons"][0], row


def test_a_demand_that_only_this_change_breaks_is_news(step):
    """Both versions want react 17, and the project had it until now."""
    report = step(shop("1.0.10", "17.0.2"), shop("1.1.0"), answers=raised({"peerDependencies": {"react": "^17"}}))
    row = next(row for row in report["packages"] if row["package"] == "npm:helper")
    assert row["verdict"] == "look first" and "it needs react ^17, and this project has 18.3.1" in row["reasons"][0], row


@pytest.mark.parametrize("had,beside,verdict", [("^16 || ^17", [], "fine"), (None, [], "look first"), ("^16 || ^17", ["react"], "look first")])
def test_a_package_that_was_missing_beside_it_before_is_no_news(step, had, beside, verdict):
    """A release that takes one more version of it changes nothing for a project which never had it; one that comes as the project drops it does."""
    def files(version, names):
        manifest = {**SHOP, "dependencies": dict.fromkeys(["helper", *names], ">=1")}
        return {"package.json": manifest, ".npmrc": "legacy-peer-deps=true\n", "package-lock.json": npm_lock(manifest, {"helper": version, **dict.fromkeys(names, "17.0.2")})}

    answers = raised({"peerDependencies": {"react": "^16 || ^17 || ^18"}}, had={"peerDependencies": {"react": had}} if had else {})
    [row] = step(files("1.0.10", beside), files("1.1.0", []), answers=answers)["packages"]
    said = "it needs react ^16 || ^17 || ^18 beside it, which this project does not have, and npm leaves it to you to add it"
    assert row["verdict"] == verdict and said in " ".join(row["reasons"] if verdict != "fine" else row["notes"]), row


def test_a_flaw_and_a_script_stay_worth_a_look(step):
    """The one harms as long as it is there, and the code behind the other is another one with each version."""
    script = {"scripts": {"postinstall": "node x.js"}}
    [row] = step(shop("1.0.10"), shop("1.1.0"), answers=raised(script, records=flaw("helper")))["packages"]
    assert row["verdict"] == "look first" and "1.1.0 still has a known vulnerability" in " ".join(row["reasons"]) and "runs a script when it is installed" in " ".join(row["reasons"]), row


def test_a_lost_build_record_is_news_about_what_came_along_too(step):
    """Most packages come along with others, and a stolen one does its harm there as well."""
    built = {"dist": {"attestations": {"url": "x", "provenance": {}}}}
    manifest = {**SHOP, "dependencies": {"middle": "^1.0.0"}}
    before, after = ({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"middle": "1.0.10", "helper": version})} for version in ("1.0.10", "1.1.0"))
    [row] = step(before, after, answers=made("middle") | made(versions={**KEPT, "1.0.10": (KEPT["1.0.10"], built)}))["packages"]
    assert row["came_along"] and row["verdict"] == "look first" and "1.1.0 was published without a build record, which 1.0.10 had" in row["reasons"][0], row


def test_a_young_package_is_new_once(step):
    young = made(versions={"1.0.0": "2026-12-01", "1.0.1": "2026-12-20"})
    [row] = step(shop("1.0.0"), shop("1.0.1"), answers=young)["packages"]
    assert row["verdict"] == "fine" and "1.0.0 had this too: it is new: its first version is from 2026-12-01" in row["notes"], row
    assert "1.0.0 had this too: only its publisher says that it comes from github.com/acme/helper: see whether the project there names it" in row["notes"]


@pytest.mark.parametrize("builder,verdict", [("other/helper", "fine"), ("acme/helper", "look first")])
def test_a_package_that_somebody_else_builds_now(step, builder, verdict):
    """A repository that moved says so once; one that changes with this very version is what a stolen account looks like."""
    files = [{"filename": f"helper-{number}.whl", "provenance": f"https://pypi.org/integrity/helper/{number}/helper-{number}.whl/provenance"} for number in ("1.0", "1.1")]
    proofs = {f"proof {file['provenance']}": {"attestation_bundles": [{"publisher": {"kind": "GitHub", "repository": name}}]} for file, name in zip(files, (builder, "other/helper"), strict=True)}
    answers = {**made_for_python("helper", {"0.9": "2024-01-01", "1.0": "2025-01-01", "1.1": "2026-01-01"}), "simple helper": {"files": files}, **proofs}
    before, after = ({"pyproject.toml": PYTHON % '"helper"', "uv.lock": uv_lock(helper=version)} for version in ("1.0", "1.1"))
    [row] = step(before, after, answers=answers)["packages"]
    said = "it was built from github.com/other/helper, and its page links github.com/acme/helper"
    assert row["verdict"] == verdict and said in " ".join(row["reasons"] if verdict == "look first" else row["notes"]), row


POETRY = """[[package]]
name = "helper"
version = "%s"
python-versions = ">=3.13"
groups = ["main"]
markers = "python_version >= \\"3.13\\""

[metadata]
lock-version = "2.1"
python-versions = ">=3.11"
"""


@pytest.mark.parametrize("file,text,verdict", [("uv.lock", None, "fine"), ("poetry.lock", POETRY, "fine"), ("requirements.txt", "# This file was autogenerated by uv via the following command:\n#    uv pip compile pyproject.toml\nhelper==%s\n", "look first")])
def test_a_resolver_knows_which_python_each_version_is_for(step, file, text, verdict):
    """Poetry holds one version for old Pythons and one for new ones. A requirements file is compiled for the one Python that was at hand."""
    answers = made_for_python("helper", KEPT)
    answers["pypi helper"]["releases"]["1.1.0"][0]["requires_python"] = ">=3.13"
    before, after = ({"pyproject.toml": PYTHON % '"helper"', file: text % version if text else uv_lock(helper=version)} for version in ("1.0.10", "1.1.0"))
    [row] = step(before, after, answers=answers)["packages"]
    assert row["verdict"] == verdict and ("1.1.0 needs Python >=3.13, and this project supports >=3.11 (pyproject.toml)" in row["reasons"]) == (verdict != "fine"), row


def test_only_the_gaps_around_a_package_are_named(step):
    """A lockfile of some benchmark that nobody can read says nothing about whether the app's packages fit."""
    before = {**shop("1.0.10"), "bench/package.json": {"dependencies": {"helper": "1.0.3"}}, "bench/bun.lockb": "\0binary"}
    report = step(before, shop("1.1.0"), answers=made())
    assert report["success"] and report["gaps"] == [] and report["next_action"] == "Every package that the change brought in is fine."
    report = step.desk("check", "--changed", "--base", "HEAD", "helper", answers=made())  # Who names a package may mean the one of the benchmark.
    assert "bench/bun.lockb was not read" in report["gaps"][0]
    report = step({}, {"bench/package.json": {"dependencies": {"helper": "1.0.3", "middle": "1.0.0"}}}, answers=made() | made("middle"))
    assert "bench/bun.lockb was not read" in " ".join(report["gaps"]) and not report["success"]


def test_packages_with_the_same_answer_share_a_line(step):
    """A release of a large project moves dozens of its packages at once, and all of them are a day old."""
    names = [f"gadget-{place}" for place in ("linux", "macos", "windows", "wasm")]
    manifest = {**SHOP, "dependencies": dict.fromkeys(names, "^1.0.0")}
    before, after = ({"package.json": manifest, "package-lock.json": npm_lock(manifest, dict.fromkeys(names, version))} for version in ("1.0.10", "1.1.0"))
    answers = {}
    for name in names:
        answers |= made(name, {**KEPT, "1.1.0": "2026-12-24"})
    text = step(before, after, text=True, answers=answers)
    assert "look first, 4 packages: came out less than a day ago (2026-12-24 10:00 UTC)" in text
    assert "\n  npm:gadget-linux 1.1.0 (was 1.0.10), npm:gadget-macos 1.1.0 (was 1.0.10), npm:gadget-wasm 1.1.0 (was 1.0.10), npm:gadget-windows 1.1.0 (was 1.0.10)\n" in text, text
    report = json.loads(json.dumps(step.desk("check", "--changed", "--base", "HEAD", answers=answers)))
    assert len(report["packages"]) == 4  # An agent still gets a row for each.


@pytest.mark.parametrize("told", [True, False])
def test_the_projects_own_packages_from_a_registry(step, told):
    """A folder may take what the project itself has published. Only the registry that a lockfile says it came from is asked for it."""
    def held(version):
        lock = npm_lock(app, {"@shop/kit": version})
        if not told:
            del lock["packages"]["node_modules/@shop/kit"]["resolved"]
        return {"app/package-lock.json": lock}

    app = {"name": "app", "dependencies": {"@shop/kit": "^1.0.0"}}
    before = {"package.json": {"name": "shop"}, "kit/package.json": {"name": "@shop/kit"}, "app/package.json": app, **held("1.0.0")}
    [row] = step(before, held("1.1.0"), answers=made("@shop/kit", KEPT))["packages"]
    if told:
        assert row["facts"]["published"] == "2026-11-20" and not any("not looked up" in reason for reason in row["reasons"])
    else:
        assert row["reasons"] == ["it was not looked up, because it is this project's own package"] and step.desk.asked == []
    assert (row["version"], row["before"]) == ("1.1.0", ["1.0.0"])  # Whoever asks the user about it can say what moved.


@pytest.mark.parametrize("file,text,answers", [
    ("package.json", '{"dependencies": {"helper": "%s"}}', made(records=flaw("helper", mended="2.0.0"))),
    ("pyproject.toml", PYTHON % '"helper==%s"', made_for_python("helper", KEPT, flaw("helper", mended="2.0.0", ecosystem="PyPI")))])
def test_a_manifest_that_names_one_version_says_which_one_was_there(step, file, text, answers):
    """Without a lockfile, a flaw that the pinned version before had too stops nobody from the newer one either."""
    before = {file: text.replace("%s", "1.0.10")}
    [row] = step(before, {file: text.replace("%s", "1.1.0")}, answers=answers)["packages"]
    assert row["before"] == ["1.0.10"] and row["verdict"] == "look first" and "1.1.0 still has a known vulnerability, high" in row["reasons"][0], row
    [row] = step.desk("check", "helper", answers=answers)["packages"]
    assert row["verdict"] == "stop"
