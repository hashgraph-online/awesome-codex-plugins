"""What a change asks for anew although no lockfile has another version: extras, ties to an index, markers, overrides, and peers that nobody adds."""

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
from test_package_followed import PNPM, POETRY, SHOP, TOOL


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def step(forge, tmp_path, monkeypatch, capsys):
    """What the check says of the way from one set of files to another."""
    return step_of(Desk(forge, tmp_path, monkeypatch, capsys))


UVICORN = "uvicorn==0.30.0\n"


@pytest.mark.parametrize("before,after,told", [
    ({"requirements.txt": UVICORN}, {"requirements.txt": "uvicorn[standard]==0.30.0\n"}, "what uvicorn[standard] brings along was not checked, because requirements.txt lists only what somebody wrote into it"),
    ({"requirements.txt": UVICORN}, {"requirements/base.txt": "uvicorn[standard]==0.30.0\n"}, "what uvicorn[standard] brings along was not checked"),
    ({"pyproject.toml": PYTHON % '"uvicorn"', "uv.lock": uv_lock(uvicorn="0.30.0")}, {"pyproject.toml": PYTHON % '"uvicorn[Standard,watch]"'},
     "what uvicorn[standard,watch] brings along was not checked, because uv.lock does not hold what pyproject.toml asks for"),
    ({"pyproject.toml": '[tool.poetry.dependencies]\nuvicorn = "^0.30"\n', "poetry.lock": POETRY.replace("helper", "uvicorn").replace("1.0.3", "0.30.0") % ""},
     {"pyproject.toml": '[tool.poetry.dependencies]\nuvicorn = {version = "^0.30", extras = ["standard"]}\n'}, "what uvicorn[standard] brings along was not checked"),
    ({"pyproject.toml": PYTHON % '"uvicorn"'}, {"pyproject.toml": PYTHON % '"uvicorn[standard]"'}, "what uvicorn brings along was not checked, because no lockfile holds it")],
    ids=["a pin", "a pin in a file with another name", "uv", "poetry", "no lockfile"])
def test_an_extra_that_brings_more_along(step, before, after, told):
    answers = made_for_python("uvicorn", {"0.30.0": "2026-01-01"})
    assert told in said(step(before, after, gone=set(before) - {"pyproject.toml"} if "requirements/base.txt" in after else (), answers=answers))[1]


@pytest.mark.parametrize("before,after", [
    ({"requirements.txt": "uvicorn[standard]==0.30.0\n"}, {"requirements.txt": UVICORN}),
    ({"pyproject.toml": PYTHON % '"uvicorn[standard]"'}, {"pyproject.toml": PYTHON % '"uvicorn"'}),
    ({"pyproject.toml": PYTHON % '"uvicorn"', "uv.lock": uv_lock(uvicorn="0.30.0")}, {"pyproject.toml": PYTHON % '"uvicorn[standard]"', "uv.lock": uv_lock(uvicorn="0.30.0") + "\n# written again\n"})],
    ids=["taken out of a pin", "taken out of a range", "locked along"])
def test_an_extra_that_brings_nothing_new(step, before, after):
    assert said(step(before, after)) == ({}, "")


def test_an_index_that_a_package_is_no_longer_tied_to(step):
    """The next lock asks PyPI for a name that only the own index has."""
    index = '\n[[tool.uv.index]]\nname = "own"\nurl = "https://pypi.acme.dev/simple"\nexplicit = true\n'
    tied = PYTHON % '"helper"' + '[tool.uv.sources]\nhelper = { index = "own" }\n' + index
    lock = uv_lock(helper="1.0").replace("https://pypi.org/simple", "https://pypi.acme.dev/simple")
    report = step({"pyproject.toml": tied, "uv.lock": lock}, {"pyproject.toml": PYTHON % '"helper"' + index})
    assert not report["success"] and "what helper brings along was not checked, because uv.lock does not hold what pyproject.toml asks for" in said(report)[1]


def test_the_address_of_an_index_for_one_package_only(step):
    index = '\n[[tool.uv.index]]\nname = "own"\nurl = "https://%s/simple"\nexplicit = true\n'
    before = {"pyproject.toml": PYTHON % '"helper"' + '[tool.uv.sources]\nhelper = { index = "own" }\n' + index % "pypi.acme.dev",
              "uv.lock": uv_lock(helper="1.0").replace("https://pypi.org/simple", "https://pypi.acme.dev/simple")}
    text = said(step(before, {"pyproject.toml": before["pyproject.toml"].replace("pypi.acme.dev", "evil.example")}))[1]
    assert "pyproject.toml names evil.example as the index own now, so what is taken from it can be another one than before" in text


@pytest.mark.parametrize("marker,told", [("python_version >= '3.8'", True), ("sys_platform == 'win32'", False), ("platform_system == 'Windows' and python_version >= '3.8'", False), ("os_name == 'nt'", False),
                                         ("sys_platform != 'win32'", True), ("sys_platform == 'linux'", True), ("platform_machine == 'x86_64'", True),
                                         ("sys_platform == 'win32' or python_version >= '3.8'", True)])
def test_a_marker_that_a_compiled_list_does_not_explain(step, marker, told):
    """Compiled on another system, it rightly leaves out what only Windows needs. Whatever else it lacks was not looked at."""
    before = {"requirements.in": "helper\n", "requirements.txt": "# This file is autogenerated by pip-compile with Python 3.12\n#    pip-compile requirements.in\nhelper==1.0\n"}
    verdicts, _ = said(step(before, {"requirements.in": f"helper\nevil-tool; {marker}\n"}, answers=TOOL))
    assert ("pypi:evil-tool" in verdicts) is told


COMPILED = "# This file is autogenerated by pip-compile with Python 3.12\n#    pip-compile requirements.in\nhelper==%s\n"


@pytest.mark.parametrize("asked", ["helper==1.0.3\n", "helper>=1\n"])
def test_a_version_that_moves_in_the_source_of_a_compiled_list(step, asked):
    """The compiled list says what comes along, whatever its source pins."""
    before = {"requirements.in": asked, "requirements.txt": COMPILED % "1.0.3"}
    report = step(before, {"requirements.in": asked.replace("1.0.3", "1.0.10"), "requirements.txt": COMPILED % "1.0.10"}, answers=made_for_python("helper", KEPT))
    assert report["success"] and [(row["package"], row["version"], row["before"]) for row in report["packages"]] == [("pypi:helper", "1.0.10", ["1.0.3"])], report


@pytest.mark.parametrize("sources", ["requirements-dev.in --constraints requirements.txt", "requirements-dev.in --constraint requirements.txt", "requirements-dev.in -c requirements.txt",
                                     "requirements.txt requirements-dev.in"])
def test_a_compiled_list_that_another_one_was_compiled_with(step, sources):
    """It is installed by itself all the same, so what changes in it counts."""
    before = {"requirements.in": "helper\n", "requirements.txt": COMPILED % "1.0.3", "requirements-dev.in": "tinytool\n",
              "requirements-dev.txt": f"# This file was autogenerated by uv via the following command:\n#    uv pip compile {sources} -o requirements-dev.txt\ntinytool==2.0.0\n"}
    report = step(before, {"requirements.txt": COMPILED % "1.0.10"}, answers=made_for_python("helper", KEPT))
    assert [(row["package"], row["version"], row["before"]) for row in report["packages"]] == [("pypi:helper", "1.0.10", ["1.0.3"])], report


def test_a_compiled_list_that_moves_without_its_source(step):
    """Dependabot may raise the compiled list alone. Whoever compiles again goes back, so the source is named."""
    before = {"requirements.in": "helper==1.0.3\n", "requirements.txt": COMPILED % "1.0.3"}
    report = step(before, {"requirements.txt": COMPILED % "1.0.10"}, answers=made_for_python("helper", KEPT))
    assert {(row["package"], row["version"]) for row in report["packages"]} >= {("pypi:helper", "1.0.10")} and not report["success"], report
    assert all(row["version"] not in row.get("before", []) for row in report["packages"]) and "requirements.txt does not hold what requirements.in asks for" in said(report)[1]


def test_a_marker_that_no_longer_keeps_a_package_out(step):
    asks = PYTHON % '"helper>=1", "evil-tool>=1%s"'
    before = {"pyproject.toml": asks % "; python_version < '3.9'", "uv.lock": uv_lock(helper="1.0")}
    assert "pypi:evil-tool" in said(step(before, {"pyproject.toml": asks % ""}, answers=TOOL))[0]


def test_an_override_inside_one_package_that_puts_another_in_the_place(step):
    before = {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}
    assert "npm:evil" in said(step(before, {"package.json": {**SHOP, "overrides": {"middle": {"helper": "npm:evil@1.0.3"}}}}, answers=made("evil", KEPT)))[0]


def test_an_override_of_another_tool_answers_for_nothing(step):
    """npm passes over the resolutions of yarn's, so the next install takes a version of the new line."""
    had = {**SHOP, "resolutions": {"helper": "1.0.3"}}
    before = {"package.json": had, "package-lock.json": npm_lock(had, {"helper": "1.0.3"})}
    report = step(before, {"package.json": {**had, "dependencies": {"helper": "^2.0.0"}}}, answers=made(versions={**KEPT, "2.0.0": "2026-10-01"}))
    assert not report["success"] and "package-lock.json does not hold what package.json asks for" in said(report)[1]


@pytest.mark.parametrize("files", [{"pnpm-lock.yaml": PNPM.replace("importers:", "settings:\n  autoInstallPeers: false\n\nimporters:", 1) % ""},
                                   {"package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"}), ".npmrc": "legacy-peer-deps = true\n"}], ids=["pnpm", "npm"])
def test_a_peer_that_the_project_has_to_add_itself(step, files):
    assert said(step({"package.json": SHOP, **files}, {"package.json": {**SHOP, "peerDependencies": {"react": ">=18"}}})) == ({}, "")
