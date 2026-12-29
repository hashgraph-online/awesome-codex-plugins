"""`packages check --changed`, lockfile by lockfile: what each one held before counts for it alone, and a request is open until its own lockfile follows."""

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
    said,
    step_of,
    uv_lock,
)
from runtime_support import load_runtime
from test_undo import git

SHOP = {"name": "shop", "license": "MIT", "engines": {"node": ">=20"}, "dependencies": {"helper": "^1.0.0"}}
TOOL = made_for_python("evil-tool", {**KEPT, "1.0": "2026-10-01"})
EVIL = {**made("evil", KEPT), **TOOL}


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def step(forge, tmp_path, monkeypatch, capsys):
    """What the check says of the way from one set of files to another; `gone` names those that the change deletes."""
    return step_of(Desk(forge, tmp_path, monkeypatch, capsys))


def lacking(**packages):
    return {**SHOP, "dependencies": {**SHOP["dependencies"], **packages}}


PNPM = """lockfileVersion: '9.0'

importers:

  .:
    dependencies:
      helper:
        specifier: ^1.0.0
        version: 1.0.3

packages:

  helper@1.0.3:
    resolution: {integrity: sha512-a%s}

snapshots:

  helper@1.0.3: {}
"""
YARN = '# yarn lockfile v1\n\n\nhelper@^1.0.0:\n  version "1.0.3"\n  resolved "https://registry.yarnpkg.com/helper/-/helper-1.0.3.tgz#x"\n'
BERRY = """__metadata:
  version: 8

"helper@npm:^1.0.0":
  version: 1.0.3
  resolution: "helper@npm:1.0.3%s"
  checksum: 10/a

"shop@workspace:.":
  version: 0.0.0-use.local
  resolution: "shop@workspace:."
"""
POETRY = """[[package]]
name = "helper"
version = "1.0.3"
description = ""
optional = false
python-versions = "*"
files = [{file = "helper-1.0.3-py3-none-any.whl", hash = "sha256:a"}]
%s
[metadata]
lock-version = "2.1"
"""
PROJECT = PYTHON % '"helper>=1"'


def bun(address):
    return {"lockfileVersion": 1, "workspaces": {"": SHOP}, "packages": {"helper": ["helper@1.0.3", address, {}, "sha512-a"]}}


OTHER_HOST = {
    "pnpm": ({"package.json": SHOP, "pnpm-lock.yaml": PNPM % ""}, {"pnpm-lock.yaml": PNPM % ", tarball: https://evil.example/helper/-/helper-1.0.3.tgz"}),
    "berry": ({"package.json": SHOP, "yarn.lock": BERRY % ""}, {"yarn.lock": BERRY % "::__archiveUrl=https%3A%2F%2Fevil.example%2Fhelper%2F-%2Fhelper-1.0.3.tgz"}),
    "bun": ({"package.json": SHOP, "bun.lock": bun("")}, {"bun.lock": bun("https://evil.example/helper/-/helper-1.0.3.tgz")}),
    "poetry": ({"pyproject.toml": PROJECT, "poetry.lock": POETRY % ""}, {"poetry.lock": POETRY % '\n[package.source]\ntype = "legacy"\nurl = "https://evil.example/simple"\n'}),
    "uv beside an export": ({"pyproject.toml": PROJECT, "uv.lock": uv_lock(helper="1.0.3"), "requirements.txt": "helper==1.0.3\n"},
                            {"uv.lock": uv_lock(helper="1.0.3").replace("https://pypi.org/simple", "https://evil.example/simple")})}


@pytest.mark.parametrize("tool", OTHER_HOST)
def test_another_host_behind_the_same_version(step, tool):
    """Many lockfiles leave the usual registry out, so its absence is as good as its name."""
    before, after = OTHER_HOST[tool]
    verdicts, text = said(step(before, after, answers=made()))
    assert list(verdicts) == [f"{'pypi' if 'pyproject.toml' in before else 'npm'}:helper"] and "evil.example supplies it now, and" in text
    assert f"and {'pypi.org' if 'uv.lock' in before else 'the usual registry'} did before" in text
    back = step(after, {name: before[name] for name in after}, answers={**made(), **made_for_python("helper", KEPT)})
    assert "supplies it now, and evil.example did before" in said(back)[1] and not back["success"]


def test_a_pin_that_moves_into_a_lockfile_is_no_news(step):
    before = {"pyproject.toml": PROJECT, "requirements.txt": "helper==1.0.3\n"}
    report = step(before, {"uv.lock": uv_lock(helper="1.0.3")}, gone=["requirements.txt"])
    assert report["success"] and report["packages"] == report["gaps"] == []


def test_a_mirror_that_the_project_names_is_its_usual_registry(step):
    """Its lockfile leaves that out, and pnpm adds the address only for some packages."""
    before = {"package.json": SHOP, ".npmrc": "registry=https://npm.acme.dev/\n", "pnpm-lock.yaml": PNPM % ""}
    report = step(before, {"pnpm-lock.yaml": PNPM % ", tarball: https://npm.acme.dev/helper/-/helper-1.0.3.tgz"})
    assert report["success"] and report["packages"] == []


def git_locked(address):
    held = npm_lock(lacking(chart="github:acme/chart#v1"), {"helper": "1.0.3"})
    held["packages"]["node_modules/chart"] = {"version": "1.0.0", "resolved": address}
    return held


def test_an_address_that_the_lockfile_does_not_follow(step):
    """What it holds is the old repository, and the next install fetches the new one."""
    old = "git+ssh://git@github.com/acme/chart.git#0123abc"
    before = {"package.json": lacking(chart="github:acme/chart#v1"), "package-lock.json": git_locked(old)}
    verdicts, _ = said(step(before, {"package.json": lacking(chart="github:evil/chart#v1")}))
    assert verdicts == {"npm:chart": "look first"}
    verdicts, text = said(step(before, {"package.json": lacking(chart="github:evil/chart#v1"), "package-lock.json": git_locked("git+ssh://git@github.com/evil/chart.git#4567def")}))
    assert verdicts == {"npm:chart": "look first"} and "another address than before" in text
    assert step({"package.json": lacking(chart="github:evil/chart#v1")}, {"README.md": "Hello\n"})["success"]
    linked = npm_lock(lacking(chart="file:packages/chart"), {"helper": "1.0.3"})
    linked["packages"] |= {"node_modules/chart": {"resolved": "packages/chart", "link": True}, "packages/chart": {"name": "chart"}}
    verdicts, _ = said(step({"package.json": lacking(chart="file:packages/chart"), "package-lock.json": linked}, {"package.json": lacking(chart="github:evil/chart#v1")}))
    assert verdicts == {"npm:chart": "look first"}


def test_a_git_address_that_uv_is_told(step):
    source = '[tool.uv.sources]\nhelper = { git = "https://github.com/%s/helper", tag = "v1" }\n'
    held = uv_lock(helper="1.0.3").replace('{ registry = "https://pypi.org/simple" }', '{ git = "https://github.com/acme/helper?tag=v1#0123abc" }')
    verdicts, _ = said(step({"pyproject.toml": PROJECT + source % "acme", "uv.lock": held}, {"pyproject.toml": PROJECT + source % "evil"}))
    assert verdicts == {"pypi:helper": "look first"}


def two(first, second):
    manifest = {"name": "one", "dependencies": {"helper": "^1.0.0"}}
    return {"services/a/package.json": manifest, "services/a/package-lock.json": npm_lock(manifest, first), "services/b/package.json": {**manifest, "name": "two"},
            "services/b/package-lock.json": npm_lock({**manifest, "name": "two"}, second)}


@pytest.mark.parametrize("other", ["services/a", "examples/legacy"])
def test_a_version_that_another_lockfile_has_long_had(step, other):
    """It is news for the one that takes it now, with the flaw that its own version before did not have."""
    files = {name.replace("services/a", other): body for name, body in two({"helper": "1.0.5"}, {"helper": "1.0.9"}).items()}
    after = two({"helper": "1.0.5"}, {"helper": "1.0.5"})
    report = step(files, {"services/b/package-lock.json": after["services/b/package-lock.json"]}, answers=made(records=flaw("helper", "1.0.0", "1.0.6")))
    row, = report["packages"]
    assert (row["package"], row["verdict"], row["before"]) == ("npm:helper", "stop", ["1.0.9"]) and "which 1.0.9 did not have" in " ".join(row["reasons"])


def test_the_worst_of_two_lockfiles_counts(step):
    """Both take the same version: one had a flawed version before, the other one did not."""
    report = step(two({"helper": "1.0.4"}, {"helper": "1.0.9"}), {name: body for name, body in two({"helper": "1.0.5"}, {"helper": "1.0.5"}).items() if name.endswith("lock.json")},
                  answers=made(records=flaw("helper", "1.0.0", "1.0.6")))
    row, = report["packages"]
    assert row["verdict"] == "stop" and len(row["reasons"]) == 2, row


@pytest.mark.parametrize("change", [{"overrides": {"helper": "npm:evil@1.0.0"}}, {"resolutions": {"helper": "npm:evil@1.0.0"}}, {"pnpm": {"overrides": {"helper": "npm:evil@1.0.0"}}}])
def test_an_override_that_puts_another_package_in_the_place(step, change):
    lock = {"overrides": {"package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}, "resolutions": {"yarn.lock": YARN}, "pnpm": {"pnpm-lock.yaml": PNPM % ""}}[next(iter(change))]
    verdicts, text = said(step({"package.json": SHOP, **lock}, {"package.json": {**SHOP, **change}}, answers=made("evil", KEPT)))
    assert "npm:evil" in verdicts and "what evil brings along was not checked" in text


def test_an_override_of_the_same_name_brings_more_along(step):
    before = {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}
    report = step(before, {"package.json": {**SHOP, "overrides": {"helper": "1.0.10"}}}, answers=made())
    assert not report["success"] and "what helper brings along was not checked, because package-lock.json does not hold what package.json asks for" in said(report)[1]
    followed = {"package.json": {**SHOP, "overrides": {"helper": "1.0.10"}}, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.10"})}
    report = step(before, followed, answers=made(latest="1.0.10"))
    assert report["success"], report


@pytest.mark.parametrize("line", ["evil-tool>=1", "evil-tool", "evil-tool @ https://evil.example/tool.zip", "git+https://github.com/evil/evil-tool.git", "-r more.txt"])
@pytest.mark.parametrize("header", ["", "# This file is autogenerated by pip-compile with Python 3.12\n#    pip-compile requirements.in\n"])
def test_a_line_that_somebody_adds_to_a_compiled_list(step, header, line):
    """pip installs it, whatever the file was written from."""
    before = {"requirements.in": "helper\n", "requirements.txt": f"{header}helper==1.0.3\n"}
    after = {"requirements.txt": f"{header}helper==1.0.3\n{line}\n", **({"more.txt": "evil-tool>=1\n"} if line.startswith("-r") else {})}
    verdicts, _ = said(step(before, after, answers=TOOL))
    assert verdicts.keys() & {"pypi:evil-tool", "pypi:evil/evil-tool"} or len(verdicts) == 1, verdicts


def test_a_list_that_others_take_in_as_limits_is_installed_too(step):
    before = {"requirements.txt": "helper==1.0.3\n", "requirements-dev.txt": "-c requirements.txt\ntool==1.0.0\n"}
    report = step(before, {"requirements.txt": "helper==1.0.3\nevil-tool>=1\n"}, answers=TOOL)
    verdicts, text = said(report)
    assert "pypi:evil-tool" in verdicts and "what evil-tool brings along was not checked" in text and not report["success"]


def test_a_package_that_only_a_limit_named_so_far(step):
    """The constraints of a team pin hundreds of versions and install none of them."""
    before = {"constraints.txt": "evil-tool==1.0\nhelper==1.0.3\n", "requirements.txt": "-c constraints.txt\nhelper\n"}
    report = step(before, {"requirements.txt": "-c constraints.txt\nhelper\nevil-tool\n"}, answers=TOOL)
    row, = report["packages"]
    assert (row["package"], row["version"]) == ("pypi:evil-tool", "1.0") and not report["success"] and "constraints.txt only says which versions others may take" in said(report)[1]


@pytest.mark.parametrize("before,line,host", [
    ({"requirements.txt": "helper==1.0.3\n"}, {"requirements.txt": "--index-url https://evil.example/simple\nhelper==1.0.3\n"}, "evil.example"),
    ({"requirements.txt": "helper==1.0.3\n"}, {"requirements.txt": "--extra-index-url https://evil.example/simple\nhelper==1.0.3\n"}, "evil.example"),
    ({"pyproject.toml": PROJECT, "uv.lock": uv_lock(helper="1.0.3")}, {"pyproject.toml": PROJECT + '[[tool.uv.index]]\nurl = "https://evil.example/simple"\n'}, "evil.example"),
    ({"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}, {".npmrc": "registry=https://evil.example/\n"}, "evil.example"),
    ({"package.json": SHOP, ".npmrc": "@acme:registry=https://npm.acme.dev/\n"}, {".npmrc": ""}, "npm.acme.dev"),
    ({"requirements.txt": "helper==1.0.3\n"}, {"requirements.txt": "--extra-index-url https://test.pypi.org/simple/\nhelper==1.0.3\n"}, "test.pypi.org")])
def test_a_registry_that_the_change_puts_in_or_takes_out(step, before, line, host):
    report = step(before, line)
    assert not report["success"] and host in said(report)[1], report


EVIL_ENV, EVIL_HOST = "FROM python:3.13\nENV PIP_INDEX_URL=https://pypi.evil.dev/simple\nRUN pip install -r requirements.txt\n", "pypi.evil.dev"
PLAIN = "FROM python:3.13\nRUN pip install -r requirements.txt\n"


@pytest.mark.parametrize("file,before,after,told", [
    ("Dockerfile", PLAIN, EVIL_ENV, f"Dockerfile names {EVIL_HOST} as a source of packages now, so every package that is installed anew can be another one than before"),
    ("Dockerfile", PLAIN, PLAIN.replace("install", "install --extra-index-url $NEXUS/simple"), "Dockerfile names a registry whose address cannot be read as a source of packages now"),
    ("Dockerfile", PLAIN, PLAIN.replace("install", "install -i https://test.pypi.org/simple"), "names test.pypi.org as"),  # Anybody may put a package of any name there.
    ("ci/setup.sh", None, "npm config set @acme:registry https://npm.evil.dev/\n", "ci/setup.sh names npm.evil.dev as a source of @acme packages now"),
    (".github/workflows/ci.yml", "jobs: {}\n", "jobs:\n  a:\n    env:\n      NPM_CONFIG_REGISTRY: https://npm.evil.dev/\n", ".github/workflows/ci.yml names npm.evil.dev as"),
    ("Dockerfile", EVIL_ENV, EVIL_ENV + "RUN echo done\n", ""), ("Dockerfile", PLAIN, PLAIN.replace("install", "install --index-url https://pypi.org/simple"), ""),
    ("Dockerfile", PLAIN, PLAIN.replace("install", "install --extra-index-url https://download.pytorch.org/whl/cpu"), ""), ("README.md", "", EVIL_ENV, ""), ("examples/Dockerfile", PLAIN, EVIL_ENV, "")])
def test_a_registry_that_a_command_names_since_this_change(step, file, before, after, told):
    """No file of a package manager changes, and still the next install asks somebody else."""
    base = {"requirements.txt": "helper==1.0.3\n", **({file: before} if before is not None else {})}
    _, text = said(step(base, {file: after}))
    assert told in text and ("as a source of" in text) == bool(told), text


def test_a_registry_that_moves_to_another_command(step):
    """Also one that a file nobody touched names already."""
    base = {"requirements.txt": "helper==1.0.3\n", "Dockerfile": EVIL_ENV, "api/Dockerfile": EVIL_ENV}
    assert "as a source of" not in said(step(base, {"Dockerfile": PLAIN, "docker/ci.Dockerfile": EVIL_ENV}))[1]


def test_an_index_for_one_package_that_the_lockfile_does_not_follow(step):
    index = '[[tool.uv.index]]\nname = "own"\nurl = "https://pypi.acme.dev/simple"\nexplicit = true\n'
    before = {"pyproject.toml": PROJECT + index, "uv.lock": uv_lock(helper="1.0.3")}
    after = {"pyproject.toml": PROJECT + index + '[tool.uv.sources]\nhelper = { index = "own" }\n'}
    verdicts, text = said(step(before, after))
    assert verdicts == {"pypi:helper": "not checked"} and "pypi.acme.dev" in text
    followed = {**after, "uv.lock": uv_lock(helper="1.0.3").replace("https://pypi.org/simple", "https://pypi.acme.dev/simple")}
    assert "pypi.acme.dev supplies it now, and pypi.org did before" in said(step(before, followed))[1]


def test_a_range_that_yarn_has_no_entry_for(step):
    """yarn asks the registry again for a range that its lockfile does not spell out, whether or not a locked version fits."""
    asks = {**SHOP, "dependencies": {"event-stream": "^3.3.4"}}
    held = 'event-stream@^3.3.4:\n  version "3.3.4"\n  resolved "https://registry.yarnpkg.com/event-stream/-/event-stream-3.3.4.tgz#abc"\n'
    before = {"package.json": asks, "yarn.lock": f"# yarn lockfile v1\n\n\n{held}"}
    report = step(before, {"package.json": {**asks, "dependencies": {"event-stream": "^3.3.0"}}})
    assert "npm:event-stream" in said(report)[0] and not report["success"] and "yarn.lock does not hold what package.json asks for" in said(report)[1]


def test_a_typed_name_hides_nothing_of_the_change(step):
    changed = npm_lock(SHOP, {"helper": "1.0.3"})
    changed["packages"]["node_modules/helper/node_modules/event-stream"] = {"version": "3.3.6", "resolved": "https://registry.npmjs.org/event-stream/-/event-stream-3.3.6.tgz"}
    report = step({"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}, {"package-lock.json": changed}, "event-stream@4")
    assert {row["version"] for row in report["packages"]} >= {"3.3.6", "4.0.1"} and report["verdict"] == "stop"


def test_a_request_that_another_folder_had_already(step):
    """It has no lockfile, so the next install there picks versions that nobody judged."""
    old = {"services/old/package.json": SHOP, "services/old/package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}
    report = step(old, {"services/new/package.json": {**SHOP, "name": "new"}}, answers=made())
    assert not report["success"] and "what helper brings along was not checked, because no lockfile holds it" in said(report)[1]


def test_a_lockfile_that_the_change_empties(step):
    report = step({"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}, {"package-lock.json": {"lockfileVersion": 3, "packages": {}}}, answers=made())
    assert not report["success"] and "package-lock.json does not hold what package.json asks for" in said(report)[1]


def test_the_name_of_an_example_is_no_member(step):
    """Nothing makes the folder a part of the project, so npm takes the package from the registry."""
    before = {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"}), "examples/evil/package.json": {"name": "evil"}}
    verdicts, _ = said(step(before, {"package.json": lacking(evil="^1.0.0")}, answers=made("evil", KEPT)))
    assert "npm:evil" in verdicts
    member = {**lacking(evil="^1.0.0"), "workspaces": ["packages/*"]}
    held = npm_lock(member, {"helper": "1.0.3"})
    held["packages"] |= {"node_modules/evil": {"resolved": "packages/evil", "link": True}, "packages/evil": {"name": "evil", "version": "1.0.0"}}
    assert step({"packages/evil/package.json": {"name": "evil", "version": "1.0.0"}}, {"package.json": member, "package-lock.json": held})["success"]


@pytest.mark.parametrize("example", [{"examples/cn/.npmrc": "registry=https://registry.example.cn\n"}, {
    "examples/cn/package-lock.json": {"lockfileVersion": 3, "packages": {"": SHOP, "node_modules/other": {"version": "1.0.0", "resolved": "https://registry.example.cn/other/-/other-1.0.0.tgz"}}}}])
def test_the_registry_of_an_example_decides_for_itself_alone(step, example):
    before = {"package.json": SHOP, "pnpm-lock.yaml": PNPM % "", "examples/cn/package.json": {**SHOP, "name": "cn"}, **example}
    report = step(before, {"pnpm-lock.yaml": (PNPM % "").replace("1.0.3", "1.0.10")}, answers=made(latest="1.0.10"))
    assert said(report) == ({"npm:helper": "fine"}, "")


@pytest.mark.parametrize("file,before,after", [
    ("setup.py", "setup(name='shop')\n", "setup(name='shop', extras_require={'x': ['evil-tool']})\n"), ("setup.py", "setup(name='shop')\n", "setup(name='shop', setup_requires=['evil-tool'])\n"),
    ("setup.cfg", "[options]\ninstall_requires =\n  helper\n", "[options]\ninstall_requires =\n  helper\nsetup_requires =\n  evil-tool\n"),
    ("setup.cfg", "[options]\ninstall_requires =\n  helper\n", "[options]\ninstall_requires =\n  helper\n  evil-tool  # for exports\n"),
    ("setup.cfg", "[options]\ninstall_requires = helper\n", "[options]\ninstall_requires = helper; evil-tool\n"),
    ("deps.txt", "helper\n", "helper\nevil-tool\n"), ("requirements.txt", "# keep sorted\nhelper==1.0.3\n", "# keep sorted \\\nevil-tool==1.0\nhelper==1.0.3\n"),
    ("requirements.txt", "helper==1.0.3\n", "helper==1.0.3\n--edit git+https://github.com/evil/tool.git\n"), ("requirements.txt", "helper==1.0.3\n", "# -*- coding: utf-7 -*-\nhelper==1.0.3\n# +AAo-evil-tool==1.0\n"),
    ("requirements/extras/redis.txt", "helper\n", "helper\nevil-tool\n"), ("requirements/static/ci/py3.11/linux.txt", "helper==1.0.3\n", "helper==1.0.3\nevil-tool==1.0\n"),
    ("requirements-dev.lock", "helper==1.0.3\n", "helper==1.0.3\nevil-tool==1.0\n"), ("tox.ini", "[testenv]\ndeps = pytest\n", "[testenv]\ndeps = pytest\n  evil-tool\n"),
    ("noxfile.py", "def tests(session):\n    session.install('pytest')\n", "def tests(session):\n    session.install('pytest', 'evil-tool')\n"),
    (".pre-commit-config.yaml", "repos: []\n", "repos:\n- repo: https://github.com/evil/hooks\n"), ("tools/build.py", "print(1)\n", '# /// script\n# dependencies = ["evil-tool"]\n# ///\nprint(1)\n'),
    ("package.yaml", "name: shop\n", "name: shop\ndependencies:\n  evil: ^1.0.0\n"), ("package.json5", "{name: 'shop'}\n", "{name: 'shop', dependencies: {evil: '^1.0.0'}}\n"),
    ("actions/x/node_modules/a/index.js", "1\n", "2\n"), (".yarn/cache/helper-npm-1.0.3-0123456789-10c0.zip", "1", "2"), ("wheels/helper-1.0.3-py3-none-any.whl", "1", "2")])
def test_no_place_for_a_package_is_silent(step, file, before, after):
    """Each of these installs something new, so the answer names it, or at least the file that nobody read."""
    dynamic = {"pyproject.toml": '[project]\nname = "shop"\ndynamic = ["dependencies"]\n[tool.setuptools.dynamic]\ndependencies = { file = ["deps.txt"] }\n'} if file == "deps.txt" else {}
    report = step({file: before, **dynamic}, {file: after}, answers=EVIL)
    verdicts, text = said(report)
    assert "evil" in " ".join(verdicts) or not report["success"] and (file in text or "actions/x/node_modules" in text), report


@pytest.mark.parametrize("table", [
    '[tool.rye]\ndev-dependencies = ["evil-tool"]\n', '[tool.pdm.dev-dependencies]\ndev = ["-e git+https://github.com/evil/tool.git#egg=evil-tool"]\n', '[tool.pdm.resolution.overrides]\nevil-tool = "1.0"\n',
    '[tool.poetry.requires-plugins]\nevil-tool = ">=1.0"\n', '[tool.pdm]\nplugins = ["evil-tool"]\n', '[build-system]\nrequires = ["evil-tool"]\n', '[dependency-groups]\ndev = ["evil-tool>>1"]\n'])
def test_no_table_of_a_pyproject_toml_is_silent(step, table):
    report = step({"pyproject.toml": PYTHON % ""}, {"pyproject.toml": PYTHON % "" + table}, answers=TOOL)
    verdicts, text = said(report)
    assert "evil" in " ".join(verdicts) or not report["success"] and "pyproject.toml has 1 requirement that could not be read" in text, report


def test_what_builds_the_project_brings_more_along(step):
    """No lockfile holds it. A build system that needs nothing itself leaves nothing open."""
    build = PYTHON % "" + '[build-system]\nrequires = ["evil-tool"]\n'
    good = made_for_python("evil-tool", KEPT, project_urls={"Source": "https://github.com/acme/evil-tool"})
    needs = {**good, "pypi evil-tool 1.1.0": {"info": {"name": "evil-tool", "version": "1.1.0", "requires_dist": ["worse"], "license": "MIT"}}}
    assert step({"pyproject.toml": PYTHON % ""}, {"pyproject.toml": build}, answers=good)["success"]
    step.desk.write({"pyproject.toml": PYTHON % ""})
    report = step({}, {"pyproject.toml": build}, "--fresh", answers=needs)
    assert report["verdict"] == "not checked" and "what evil-tool brings along was not checked, because no lockfile holds what builds the project" in said(report)[1]


@pytest.mark.parametrize("files", [
    {"services/api/pyproject.toml": PYTHON.replace("3.11", "3.12") % "", "services/legacy/requirements.txt": "helper==1.0.3\n%s"}, {".python-version": "3.12\n", "setup.cfg": "[options]\npython_requires = >=3.8\ninstall_requires =\n  helper\n  %s"}])
def test_a_marker_counts_for_the_python_of_its_own_project(step, files):
    line = 'evil-tool; python_version < "3.10"'
    before, after = [{name: body.replace("%s", text) for name, body in files.items()} for text in ("", line)]
    assert "pypi:evil-tool" in said(step(before, after, answers=TOOL))[0]


def test_a_folder_that_is_gone_with_its_lockfile(step):
    """Nobody installs there any more. Where the manifest stays, an install takes whatever it finds."""
    old = two({"helper": "1.0.5"}, {"helper": "1.0.9"})
    assert step(old, {}, gone=["services/a/package.json", "services/a/package-lock.json"])["success"]
    step.desk.write(old)
    whole = {**SHOP, "workspaces": ["services/*"]}
    held = npm_lock(whole, {"helper": "1.0.9"})
    held["packages"] |= {"services/a": {"name": "one"}, "services/b": {"name": "two"}, "services/a/node_modules/helper": {"version": "1.0.5"}}
    report = step({}, {"package.json": whole, "package-lock.json": held}, gone=["services/a/package-lock.json", "services/b/package-lock.json"])
    assert report["success"] and not report["packages"], report


def test_a_file_that_was_as_unreadable_before(step):
    before = {"requirements.txt": "-r deps/common.txt\nhelper==1.0.3\n", "deps/common.txt": "tool==1.0.0\n<<<\n"}
    assert step(before, {"README.md": "Hello\n"})["success"]
    report = step({}, {"deps/common.txt": "tool==1.0.0\n<<<\n>>>\n"})
    assert not report["success"] and "deps/common.txt has 2 lines that could not be read" in said(report)[1]


def test_a_lockfile_with_an_entry_that_nobody_understands(step):
    before = {"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}
    odd = npm_lock(SHOP, {"helper": "1.0.3"})
    odd["packages"]["node_modules/evil"] = {"name": "no name", "version": "1.0.0", "resolved": "https://registry.npmjs.org/evil/-/evil-1.0.0.tgz"}
    report = step(before, {"package-lock.json": odd})
    assert not report["success"] and "package-lock.json has 1 package that could not be read" in said(report)[1]
    assert step({}, {"README.md": "Hello\n"})["success"]


def test_a_branch_lockfile_of_pnpm(step):
    before = {"package.json": SHOP, "pnpm-lock.yaml": PNPM % "", "pnpm-lock.fix.yaml": PNPM % ""}
    verdicts, _ = said(step(before, {"pnpm-lock.fix.yaml": (PNPM % "").replace("helper@1.0.3", "event-stream@3.3.6")}))
    assert verdicts == {"npm:event-stream": "stop"}


def test_a_sparse_checkout(step):
    """What it leaves out is not gone, and Git still has it."""
    before = two({"helper": "1.0.5"}, {"helper": "1.0.9"})
    assert step(before, {})["success"]
    git(step.desk.root, "sparse-checkout", "set", "--cone", "services/b")
    assert not (step.desk.root / "services/a").exists()
    report = step.desk("check", "--changed", "--base", "HEAD")
    assert report["success"] and report["packages"] == report["gaps"] == [], report


def test_what_a_real_tool_leaves_out_is_not_missing(step):
    """An override answers for a range, yarn locks no peers, and pip-compile leaves out what its own system does not need."""
    forced = {**SHOP, "workspaces": ["packages/*"], "pnpm": {"overrides": {"helper": "1.0.3"}}}
    before = {"package.json": forced, "pnpm-workspace.yaml": "packages:\n  - packages/*\n", "pnpm-lock.yaml": PNPM % ""}
    added = (PNPM % "").replace("packages:\n\n  helper", "  packages/new:\n    dependencies:\n      helper:\n        specifier: 1.0.3\n        version: 1.0.3\n\npackages:\n\n  helper")
    assert step(before, {"packages/new/package.json": {"name": "new", "dependencies": {"helper": "^2.0.0"}}, "pnpm-lock.yaml": added})["success"]


def test_a_peer_and_a_marker_that_no_lockfile_has_to_hold(step):
    before = {"package.json": SHOP, "yarn.lock": BERRY % ""}
    assert step(before, {"package.json": {**SHOP, "peerDependencies": {"react": ">=18"}}})["success"]
    header = "# This file is autogenerated by pip-compile with Python 3.12\n#    pip-compile requirements.in\n"
    report = step({"requirements.in": "helper\n", "requirements.txt": f"{header}helper==1.0.3\n"}, {"requirements.in": 'helper\npywin32; sys_platform == "win32"\n'})
    assert report["success"], report


def test_a_library_that_lies_beside_the_app(step):
    """Poetry locks what a path dependency asks for in the lockfile of the app."""
    app = '[tool.poetry]\nname = "api"\n[tool.poetry.dependencies]\npython = "^3.11"\ncore = { path = "../../libs/core", develop = true }\n'
    core = '[tool.poetry]\nname = "core"\n[tool.poetry.dependencies]\npython = "^3.11"\n%s'
    place = '\n[[package]]\nname = "core"\nversion = "1.0.0"\n\n[package.source]\ntype = "directory"\nurl = "../../libs/core"\n'
    before = {"apps/api/pyproject.toml": app, "libs/core/pyproject.toml": core % "", "apps/api/poetry.lock": f'{place}\n[metadata]\nlock-version = "2.1"\n'}
    report = step(before, {"libs/core/pyproject.toml": core % 'helper = "^1.0.0"\n', "apps/api/poetry.lock": (POETRY % place)}, answers=made_for_python("helper", KEPT))
    assert said(report)[0] == {"pypi:helper": "fine"} and report["gaps"] == [], report


def test_a_push_to_the_main_branch_itself(step):
    """There is nothing to compare with, and nobody may take that for good news."""
    step({"package.json": SHOP, "package-lock.json": npm_lock(SHOP, {"helper": "1.0.3"})}, {})
    desk = step.desk
    git(desk.root, "update-ref", "refs/remotes/origin/main", "HEAD")
    report = desk("check", "--changed")
    assert report["verdict"] == "not checked" and "this is origin/main itself with nothing uncommitted" in report["gaps"][0]
    git(desk.root, "switch", "-q", "--detach")
    assert not desk("check", "--changed")["success"]
    git(desk.root, "switch", "-qc", "work")
    assert desk("check", "--changed")["success"]  # A branch that brought nothing in yet.
    git(desk.root, "switch", "-q", "main")
    desk.write({"package-lock.json": npm_lock(SHOP, {"helper": "1.0.10"})})
    assert said(desk("check", "--changed", answers=made(latest="1.0.10")))[0] == {"npm:helper": "fine"}


@pytest.mark.parametrize("change", [{"package.json": {**SHOP, "pnpm": {"configDependencies": {"evil": "1.0.0+sha512-abc"}}}}, {"package.json": {**SHOP, "pnpm": {"packageExtensions": {"helper": {"dependencies": {"evil": "1"}}}}}},
                                    {"pnpm-workspace.yaml": "packageExtensions:\n  helper:\n    dependencies:\n      evil: '1'\n"}])
def test_what_pnpm_installs_or_adds_by_itself(step, change):
    report = step({"package.json": SHOP, "pnpm-lock.yaml": PNPM % ""}, change, answers=made("evil", KEPT))
    verdicts, text = said(report)
    assert "npm:evil" in verdicts or not report["success"] and "(packageExtensions) may install other packages now" in text, report
