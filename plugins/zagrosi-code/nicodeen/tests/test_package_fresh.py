"""What is said on the day of a release, and what an answer that was saved hours ago may not say."""

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    KEPT,
    NOW,
    PYTHON,
    Desk,
    flaw,
    made,
    made_for_python,
    npm_lock,
    said,
    step_of,
    uv_lock,
)
from runtime_support import load_runtime
from test_package_upgrades import one

LATER = NOW.replace(hour=14)  # Two hours after a first look.
FRESH = "2026-12-24"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def desk(forge, tmp_path, monkeypatch, capsys):
    return Desk(forge, tmp_path, monkeypatch, capsys)


def flaws(*answers):
    """One answer of OSV's with the records of several."""
    return {"vulns": [record for answer in answers for record in answer["vulns"]]}


def test_a_mended_version_that_came_out_today(desk):
    """The hole is known, its mend is five hours old: nobody has to look for another package."""
    report = one(desk, {**KEPT, "1.1.1": FRESH}, has="1.1.0", records=flaw("helper", "0", "1.1.1"))
    assert report["steps"] == [] and report["ripening"] == ["1.1.1"] and "mended in 1.1.1" in report["in_use"][0]
    assert "wait and run this again" in report["next_action"] and "`packages upgrade helper --to 1.1.1`" in report["next_action"] and "do without it" not in report["next_action"]
    [step] = one(desk, {**KEPT, "1.1.1": FRESH}, "--to", "1.1.1", has="1.1.0", records=flaw("helper", "0", "1.1.1"))["steps"]
    assert step["to"] == "1.1.1" and "came out less than a day ago" in step["look_first"][0]


def test_a_mend_of_today_beside_a_flaw_that_nobody_mended_yet(desk):
    """Two flaws, and one of them has its mend: that one is worth waiting for, though the other stays."""
    records = flaws(flaw("helper", "0", "1.1.1"), flaw("helper", "0", known="GHSA-dddd-eeee-ffff"))
    report = one(desk, {**KEPT, "1.1.1": FRESH}, has="1.1.0", records=records)
    assert report["steps"] == [] and report["ripening"] == ["1.1.1"] and report["left_out"][0].endswith("not yet a version to move to: it came out less than a day ago"), report
    assert "do without it" not in report["next_action"] and "`packages upgrade helper --to 1.1.1`" in report["next_action"]


def test_two_lines_that_were_both_mended_today(desk):
    """Who cannot take the next major version today learns of the other one as well, and the plan for that one goes less far."""
    report = one(desk, {**KEPT, "1.1.1": FRESH, "2.0.0": "2026-10-01", "2.0.1": FRESH}, has="1.1.0", records=flaws(flaw("helper", "0", "1.1.1"), flaw("helper", "2.0.0", "2.0.1", known="GHSA-dddd-eeee-ffff")))
    why = "but not yet a version to move to: it came out less than a day ago"
    assert report["left_out"] == [f"2.0.1 is newer than 1.1.0, {why}", f"1.1.1 is newer than 1.1.0, {why}"]
    assert "--to 1.1.1`" in report["next_action"]


@pytest.mark.parametrize("newest,records,why,then", [
    ((FRESH, {"deprecated": "broken"}), {"vulns": []}, "its publisher advises against it", "do without it"),
    ((FRESH, {"engines": {"node": ">=26"}}), {"vulns": []}, "it needs Node >=26", "waits for a newer Node or Python: tell the user both"),
    (FRESH, flaw("helper", "1.1.1", known="GHSA-dddd-eeee-ffff"), "it has a known vulnerability", "do without it")])
def test_a_fresh_version_that_no_waiting_makes_better(desk, newest, records, why, then):
    report = one(desk, {**KEPT, "1.1.1": newest}, has="1.1.0", records=flaws(flaw("helper", "0", "1.1.1"), records), manifest={"engines": {"node": ">=20"}})
    assert report["ripening"] == [] and report["left_out"][0].endswith(why) and then in report["next_action"]
    assert ("do without it" in report["next_action"]) != ("Node or Python" in report["next_action"])


def test_a_newer_version_on_the_line_in_use_that_is_too_young(desk):
    """The way leads past it to the next line, so that it is worth a word."""
    report = one(desk, {**KEPT, "1.1.1": FRESH, "2.0.0": "2026-10-01"}, has="1.1.0")
    assert report["target"] == "2.0.0" and [line.partition(",")[0] for line in report["left_out"]] == ["1.1.1 is newer than 1.1.0"]
    report = one(desk, {**KEPT, "1.1.1": FRESH, "2.0.0": FRESH}, has="1.0.3")
    assert report["target"] == "1.1.0" and [line.partition(",")[0] for line in report["left_out"]] == ["2.0.0 is newer than 1.1.0", "1.1.1 is newer than 1.1.0"]


@pytest.mark.parametrize("ecosystem,asked", [("npm", "helper@1.2.0"), ("npm", "helper@^1.2.0"), ("npm", "helper@next"), ("pypi", "pypi:helper==1.2.0"), ("pypi", "pypi:helper>=1.2,<2")])
def test_a_version_that_came_out_after_the_saved_answer(desk, ecosystem, asked):
    """Nobody is told that a version is not there on the word of an answer from this morning."""
    def answers(versions, **rest):
        return made(versions=versions, **rest) if ecosystem == "npm" else made_for_python("helper", {number: (at, None) for number, at in versions.items()})

    desk.check(f"{ecosystem}:helper", answers=answers(KEPT))
    row = desk.check(asked, answers=answers({**KEPT, "1.2.0": FRESH}, **({"dist-tags": {"latest": "1.1.0", "next": "1.2.0"}} if ecosystem == "npm" else {})), now=LATER)
    assert row["version"] == "1.2.0" and "less than a day ago" in row["why"] and f"{ecosystem} helper" in desk.asked, row
    desk.check("helper@^1.0.0" if ecosystem == "npm" else "pypi:helper>=1.0", answers=answers(KEPT), now=LATER.replace(minute=5))
    assert f"{ecosystem} helper" not in desk.asked  # Any other version is known.


def test_a_step_to_a_version_that_came_out_after_the_saved_answer(desk):
    manifest = {"name": "shop", "license": "MIT", "dependencies": {"helper": "^1.0.0"}}
    desk.write({"package.json": manifest, "package-lock.json": npm_lock(manifest, {"helper": "1.1.0"})})
    assert desk("upgrade", "helper", answers=made())["steps"] == []
    [step] = desk("upgrade", "helper", "--to", "1.2.0", answers=made(versions={**KEPT, "1.2.0": FRESH}), now=LATER)["steps"]
    assert step["to"] == "1.2.0"
    assert "npm has no version of helper for 3.0.0" in desk("upgrade", "helper", "--to", "3.0.0", answers=made(), now=LATER)["error"]


def test_what_is_offered_instead_is_not_known_as_malware_by_now(desk):
    versions = {**KEPT, "1.0.3": ("2020-02-03", {"deprecated": "broken"})}
    assert desk.check("helper@1.0.3", answers=made(versions=versions))["instead"] == "1.1.0"
    row = desk.check("helper@1.0.3", answers=made(versions=versions, records=flaw("helper", "1.1.0", known="MAL-2026-1")), now=LATER)
    assert row["instead"] == "1.0.10"


PNPM = "lockfileVersion: '9.0'\nimporters:\n  .:\n    dependencies:\n      acme-billing:\n        specifier: ^1.0.0\n        version: 1.4.0\npackages:\n  acme-billing@1.4.0: {}\n"
SHOP = {"name": "shop", "license": "MIT", "dependencies": {"acme-billing": "^1.0.0"}}
GONE = {"npm acme-billing": None, "pypi acme-billing": None}
PINNED = "acme-billing==1.4.0"


@pytest.mark.parametrize("files,ecosystem,word", [
    ({"package.json": SHOP, "pnpm-lock.yaml": PNPM}, "npm", "not checked"), ({"requirements.in": "acme-billing\n", "requirements.txt": f"{PINNED} --hash=sha256:{'0' * 64}\n"}, "pypi", "not checked"),
    ({"pyproject.toml": PYTHON % f'"{PINNED}"', "pdm.lock": f'[[package]]\nname = "acme-billing"\nversion = "1.4.0"\nfiles = [{{file = "acme_billing-1.4.0.tar.gz", hash = "sha256:{"0" * 64}"}}]\n'}, "pypi", "not checked"),
    ({"requirements.txt": f"{PINNED}\n"}, "pypi", "stop"), ({"package.json": SHOP}, "npm", "stop"),  # Somebody may have made these up.
    ({"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"acme-billing": "1.4.0"})}, "npm", "stop"), ({"pyproject.toml": PYTHON % f'"{PINNED}"', "uv.lock": uv_lock(**{"acme-billing": "1.4.0"})}, "pypi", "stop")])
def test_a_locked_package_that_the_public_registry_does_not_have(desk, files, ecosystem, word):
    """Some lockfiles name no registry. One that a company runs may have supplied what npm or PyPI lacks."""
    desk.write(files)
    report = desk("outdated", answers=GONE)
    told, locked = str(report["not_checked"]), next((name for name in ("pnpm-lock.yaml", "pdm.lock", "requirements.txt") if name in files), "")
    assert ("acme-billing" in str(report["fix_first"])) == (word == "stop"), report
    if word != "stop":
        assert f"has no package of this name, and {locked}, which holds it, does not say which registry had it: a private one may supply it" in told, told


def test_a_locked_package_that_was_taken_away_as_malware(forge, tmp_path, monkeypatch, capsys):
    step = step_of(Desk(forge, tmp_path, monkeypatch, capsys))
    without = {**SHOP, "dependencies": {}}
    before = {"package.json": without, "pnpm-lock.yaml": "lockfileVersion: '9.0'\nimporters:\n  .: {}\npackages: {}\n"}
    for records, word in (({}, "not checked"), (flaw("acme-billing", "0", known="MAL-2026-1"), "stop")):
        report = step(before, {"package.json": SHOP, "pnpm-lock.yaml": PNPM}, answers={"npm acme-billing": None, "osv npm acme-billing": records})
        assert said(report)[0] == {"npm:acme-billing": word}, report
        step(before, before, answers={})
