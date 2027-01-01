"""Ranges are read as npm, pip and Poetry read them: every answer is held against a table the real tools wrote."""

import json
from pathlib import Path

import pytest
from forge_test_helpers import SCRIPT
from runtime_support import load_runtime

TABLE = json.loads((Path(__file__).parent / "fixtures/packages/ranges.json").read_text(encoding="utf-8"))
NPM = ["1.0.0", "1.2.0", "1.9.9", "2.0.0", "2.1.0", "3.0.0-beta.1"]


@pytest.fixture(scope="module")
def ranges():
    return load_runtime(SCRIPT).version_ranges


@pytest.mark.parametrize("ecosystem", ["npm", "pypi", "poetry"])
def test_ranges_agree_with_the_real_tools(ranges, ecosystem):
    wrong = []
    for text, row in TABLE[ecosystem]["ranges"].items():
        for index, version in enumerate(TABLE[ecosystem]["versions"]):
            told, real = ranges.allows(ecosystem, text, version), None if row is None else row[index] == "1"
            if told is not real:
                wrong.append((text, version, told, real))
    assert not wrong, f"{len(wrong)} answers differ, such as {wrong[:8]}"


@pytest.mark.parametrize("ecosystem", ["npm", "pypi"])
def test_versions_sort_as_the_real_tools_sort_them(ranges, ecosystem):
    order = TABLE[ecosystem]["order"]
    assert ranges.newest_first(ecosystem, order)[::-1] == order


@pytest.mark.parametrize("ecosystem,text", [("npm", "1.2"), ("npm", "1.2.3.4"), ("npm", "latest"), ("npm", "1.2.3-01"), ("npm", "١.٢.٣"),
                                            ("pypi", "banana"), ("pypi", "1.0-"), ("pypi", "1..2"), ("pypi", "")])
def test_what_is_no_version_is_told_apart(ranges, ecosystem, text):
    assert ranges.parse(ecosystem, text) is None
    assert ranges.allows(ecosystem, "*" if ecosystem == "npm" else "", text) is None


@pytest.mark.parametrize("wanted,options,taken", [
    ("^1.0.0", {}, "1.9.9"),
    ("*", {"latest": "1.2.0"}, "1.2.0"),  # npm takes the version marked latest where the range allows it, not the highest.
    ("^1.0.0", {"latest": "1.2.0"}, "1.2.0"),
    ("^2.0.0", {"latest": "1.2.0"}, "2.1.0"),
    ("^1.0.0", {"latest": "1.2.0", "avoid": {"1.2.0"}}, "1.9.9"),
    ("^1.0.0", {"avoid": {"1.0.0", "1.2.0", "1.9.9"}}, "1.9.9"),  # All deprecated: the newest is still installed.
    ("^2.0.0", {"unfit": {"2.1.0"}}, "2.0.0"),
    ("^3.0.0-beta.0", {}, "3.0.0-beta.1"),
    ("^3.0.0", {}, None),
    ("^4.0.0", {}, None),
    ("latest", {"latest": "1.2.0"}, None),
])
def test_npm_takes_this_version(ranges, wanted, options, taken):
    assert ranges.pick("npm", wanted, NPM, **options) == taken


@pytest.mark.parametrize("wanted,versions,options,taken", [
    ("", ["1.0", "2.0", "3.0rc1"], {}, "2.0"),
    ("", ["1.0a1", "1.0b1"], {}, "1.0b1"),  # Nothing final to take.
    (">=3.0rc1", ["1.0", "2.0", "3.0rc1"], {}, "3.0rc1"),
    (">=1", ["1.0", "2.0"], {"avoid": {"2.0"}}, "1.0"),  # A yanked version is passed over,
    ("==2.0", ["1.0", "2.0"], {"avoid": {"2.0"}}, "2.0"),  # unless it is the one that was asked for.
    (">=2.0", ["1.0", "2.0"], {"avoid": {"2.0"}}, None),
    ("", ["1.0", "2.0"], {"unfit": {"2.0"}}, "1.0"),
    ("", ["1.0", "2.0"], {"unfit": {"1.0", "2.0"}}, None),
    (">=1,!=2.0rc1", ["1.0", "2.0", "3.0b1"], {}, "2.0"),  # To refuse one pre-release asks for no other.
])
def test_pip_takes_this_version(ranges, wanted, versions, options, taken):
    assert ranges.pick("pypi", wanted, versions, **options) == taken


@pytest.mark.parametrize("ecosystem,version,versions,found", [
    ("pypi", "1.0", ["1.0.0", "1.0.1"], "1.0.0"), ("pypi", "1.0.0", ["1.0", "1.1"], "1.0"), ("pypi", "1.0rc1", ["1.0c1"], "1.0c1"), ("pypi", "v1.0", ["1.0"], "1.0"),
    ("pypi", "1.0", ["1.1"], "1.0"), ("npm", "1.0.0", ["1.0.0-rc.1"], "1.0.0")])  # None like it: as it was.
def test_the_spelling_that_a_registry_uses(ranges, ecosystem, version, versions, found):
    assert ranges.spelled(ecosystem, version, versions) == found


@pytest.mark.parametrize("ecosystem,version,line", [
    ("npm", "15.4.2", "15"), ("npm", "0.21.4", "0.21"), ("npm", "0.0.7", "0.0.7"), ("npm", "2.0.0-rc.1", "2"),
    ("pypi", "2.31.0", "2"), ("pypi", "0.115.6", "0.115"), ("pypi", "2024.8.30", "20xx"), ("pypi", "1!2.0", "1!2"), ("pypi", "4", "4")])
def test_versions_that_may_break_each_other_stand_on_different_lines(ranges, ecosystem, version, line):
    assert ranges.line(ecosystem, version) == line


@pytest.mark.parametrize("ecosystem,text,lowest", [
    ("npm", ">=18", "18.0.0"), ("npm", "^20.9 || >=22", "20.9.0"), ("npm", "20.x", "20.0.0"), ("npm", "*", "0.0.0"), ("npm", ">20", "21.0.0"),
    ("npm", "lts/*", None), ("pypi", ">=3.9", "3.9"), ("pypi", ">=3.9,!=3.9.0", "3.9.1"), ("pypi", "==3.12.*", "3.12"), ("poetry", "^3.11", "3.11"),
    ("pypi", "<4", "0"), ("pypi", "three", None)])
def test_the_lowest_version_a_range_allows(ranges, ecosystem, text, lowest):
    assert ranges.lowest(ecosystem, text) == lowest


@pytest.mark.parametrize("ecosystem,version,has,early", [
    ("npm", "5.0.0-beta.32", "", True), ("npm", "5.0.0-beta.32", "5.0.0-beta.25", False), ("npm", "5.0.0-rc.1", "5.0.0-beta.25", False), ("npm", "5.0.0-rc2", "5.0.0-rc1", False),
    ("npm", "5.1.0-beta.1", "5.0.0-beta.25", True), ("npm", "5.0.0-beta.32", "4.24.0", True), ("npm", "5.0.0", "5.0.0-beta.25", False),
    ("npm", "0.0.0-canary-9f3c1a2b-20240102", "0.0.0-canary-1a2b3c4d-20240101", True), ("npm", "5.0.0-manual.2824fa11", "5.0.0-beta.25", True),
    ("pypi", "0.59b0", "0.58b0", True), ("pypi", "1.0rc2", "1.0b1", False), ("pypi", "1.0.dev5", "1.0.dev4", False), ("pypi", "banana", "", False)])
def test_a_pre_release_leads_on_to_those_of_the_same_release(ranges, ecosystem, version, has, early):
    """npm orders snapshots by the letters of a commit, which says nothing about which one is newer."""
    assert ranges.early(ecosystem, version, has) is early


def test_a_hostile_range_ends_quickly(ranges):
    for text in ("^" * 50_000, "1." * 50_000, " ||" * 50_000, ">=1 " * 50_000 + "x", "1.2.3-" + "a." * 50_000 + "!", "9" * 50_000 + ".0.0"):
        assert ranges.allows("npm", text, "1.0.0") is None
        assert ranges.allows("pypi", text.replace(" ", ","), "1.0") is None
