"""What to edit and what to run so that the real package manager writes the lockfile, and moves nothing else."""


import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import (
    PYTHON,
    Desk,
    edits,
    files_of,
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


@pytest.mark.parametrize("grammar,text,version,newest,kind,raised", [
    ("npm", "^14.0.0", "15.5.29", "", "", "^15.5.29"), ("npm", "~14.2.0", "15.5.29", "", "", "~15.5.29"), ("npm", "14.2.3", "15.5.29", "", "", "15.5.29"), ("npm", "14.x", "15.5.29", "", "", "15.x"),
    ("npm", "14.2.x", "15.5.29", "", "", "15.5.x"), ("npm", ">=14 <15", "15.5.29", "", "", "^15.5.29"), ("npm", "<15", "15.5.29", "", "", "<16"), ("npm", "*", "15.5.29", "16.0.0", "", "^15.5.29"),
    ("npm", ">=14", "15.5.29", "16.0.0", "", "^15.5.29"), ("npm", "^17 || ^18", "19.3.1", "", "peerDependencies", "^17 || ^18 || ^19"), ("npm", "latest", "4.0.0", "", "", "^4.0.0"),
    ("pypi", "==2.31.0", "2.34.2", "", "", "==2.34.2"), ("pypi", ">=2.31,<3", "3.1.4", "", "", ">=3.1,<4"), ("pypi", ">=2.31, !=2.32.0, <3.0.0", "3.1.4", "", "", ">=3.1, !=2.32.0, <4.0.0"),
    ("pypi", "~=1.4.2", "2.0.45", "", "", "~=2.0.45"), ("pypi", ">=1.2,<1.5", "1.26.4", "", "", ">=1.26,<1.27"), ("pypi", "==1.2.*", "2.34.2", "", "", "==2.34.*"), ("pypi", "", "3.1", "4.0", "", ">=3.1,<4"),
    ("poetry", "^1.4", "2.0.45", "", "", "^2.0"), ("poetry", "1.*", "2.0.45", "", "", "2.*"), ("poetry", "^1.4 || ^2", "3.0", "", "", "^3.0"), ("poetry", "1.4.2", "2.0.45", "", "", "2.0.45")])
def test_a_range_keeps_its_style(forge, grammar, text, version, newest, kind, raised):
    row = forge.package_rows.Wanted("npm" if grammar == "npm" else "pypi", "x", text, grammar, "file", kind or "dependencies")
    assert forge.manager_commands.raised(row, version, [newest] if newest else []) == raised and forge.version_ranges.allows(grammar, raised, version)
    assert not newest or not forge.version_ranges.allows(grammar, raised, newest)


@pytest.mark.parametrize("tool,name,version,edited,run,install", [
    ("npm", "is-odd", "4.0.0", ("packages/web/package.json", "^4.0.0"), ["npm install --package-lock-only --ignore-scripts"], "npm ci"),
    ("npm", "@types/ms", "0.7.99", None, ["npm update @types/ms --package-lock-only --ignore-scripts"], "npm ci"),
    ("pnpm", "is-odd", "4.0.0", ("pnpm-workspace.yaml", "^4.0.0"), ["pnpm install --lockfile-only --ignore-scripts"], "pnpm install --frozen-lockfile"),
    ("pnpm", "@types/ms", "0.7.99", None, ["pnpm update -r @types/ms --lockfile-only --ignore-scripts --no-save"], "pnpm install --frozen-lockfile"),
    ("berry", "is-odd", "4.0.0", ("packages/web/package.json", "^4.0.0"), ["yarn install --mode=update-lockfile"], "yarn install --immutable"),
    ("berry", "@types/ms", "0.7.99", None, ["yarn up -R @types/ms --mode=update-lockfile"], "yarn install --immutable"),
    ("yarn1", "@types/ms", "0.7.99", ("package.json", "~0.7.99"), ["yarn install --ignore-scripts"], "yarn install --frozen-lockfile"),
    ("bun", "@types/ms", "0.7.99", ("package.json", "~0.7.99"), ["bun install --lockfile-only --ignore-scripts"], "bun install --frozen-lockfile"),
    ("uv", "requests", "3.1.0", ("pyproject.toml", ">=3.1,<4"), ["uv lock --upgrade-package requests==3.1.0"], "uv sync --locked --inexact"),
    ("uv", "iniconfig", "2.5", None, ["uv lock --upgrade-package iniconfig==2.5"], "uv sync --locked --inexact --extra fast"),
    ("poetry", "requests", "3.1.0", ("pyproject.toml", "^3.1"), ["poetry lock"], "poetry install")])
def test_the_real_package_manager_writes_the_lockfile(forge, desk, tool, name, version, edited, run, install):
    desk.write(files_of(tool))
    ecosystem = "pypi" if tool in ("uv", "poetry") else "npm"
    move, = forge.manager_commands.moves(forge.package_projects.read(desk.root), {(ecosystem, name): version}, {})
    assert [(edit["file"], edit["to"]) for edit in move.get("edit", [])] == ([edited] if edited else []) and move["run"] == run and move["then_install"] == install


def test_commands_for_older_tools_and_other_folders(forge, desk):
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"my web/package.json": manifest, "my web/package-lock.json": npm_lock(manifest, {"helper": "1.0.0"}), "requirements.in": "client>=1\n", "requirements.txt": "client==1.0\n"})
    project = forge.package_projects.read(desk.root)
    moves = {move["lockfile"]: move for move in forge.manager_commands.moves(project, {("npm", "helper"): "2.0.0", ("pypi", "client"): "2.0"}, {})}
    assert moves["my web/package-lock.json"]["run"] == ["(cd 'my web' && npm install --package-lock-only --ignore-scripts)"]
    assert moves["requirements.txt"]["by_hand"] == (
        "Write requirements.txt again with the tool that made it, never by hand: the command stands in its header, and --upgrade-package client==2.0 goes with it")
    desk.write({"poetry/pyproject.toml": '[tool.poetry]\nname = "x"\n[tool.poetry.dependencies]\nclient = "^1.0"\n',
                "poetry/poetry.lock": '# This file is automatically @generated by Poetry 1.8.3 and should not be changed by hand.\n[[package]]\nname = "client"\nversion = "1.0"\n'})
    project = forge.package_projects.read(desk.root)
    assert next(move for move in forge.manager_commands.moves(project, {("pypi", "client"): "2.0"}, {}) if move["lockfile"].startswith("poetry"))["run"] == ["(cd poetry && poetry lock --no-update)"]


PIPFILE = '[packages]\nhelper = "*"\nother = "*"\n[dev-packages]\ngadget = ">=1"\n'
PIPFILE_LOCK = {"_meta": {"sources": [{"name": "pypi", "url": "https://pypi.org/simple"}]}, "default": {"helper": {"version": "==1.0"}, "other": {"version": "==1.0"}}, "develop": {"gadget": {"version": "==1.0"}}}


@pytest.mark.parametrize("name,wanted,run,install", [
    ("helper", "*", "pipenv upgrade --lock-only helper", "pipenv sync"), ("gadget", ">=1", "pipenv upgrade --lock-only --dev gadget", "pipenv sync --dev")])
def test_pipenv_moves_one_package_and_reads_its_ranges(desk, forge, name, wanted, run, install):
    desk.write({"Pipfile": PIPFILE, "Pipfile.lock": PIPFILE_LOCK})
    versions, rest = {"1.0": "2020-01-01", "1.5": "2021-01-01"}, {key: answer for each in ("helper", "other", "gadget") for key, answer in made_for_python(each, {"1.0": "2020-01-01"}).items()}
    step, = desk("upgrade", name, answers=rest | made_for_python(name, versions))["steps"]
    assert "edit" not in step["do"][0] and (step["do"][0]["run"], step["do"][0]["then_install"]) == ([run], install)
    step = desk("upgrade", name, "--fresh", answers=rest | made_for_python(name, {**versions, "2.0": "2026-01-01"}))["steps"][0]
    (_, before, after), = edits(step)
    assert before == wanted and forge.version_ranges.allows("pypi", after, "1.5") and not forge.version_ranges.allows("pypi", after, "2.0")


def test_commands_name_the_folder_as_seen_from_the_shell(desk, monkeypatch):
    """An agent's shell stays where the last command went, and a target may lie elsewhere."""
    manifest = {"dependencies": {"helper": "^1.0.0"}}
    desk.write({"web/package.json": manifest, "web/package-lock.json": npm_lock(manifest, {"helper": "1.0.0"}), "docs/a.md": ""})
    for here, target, place in (("", "", "web"), ("", "web", "web"), ("web", "web", ""), ("web", "", ""), ("docs", "", (desk.root / "web").as_posix())):
        monkeypatch.chdir(desk.root / here)
        move, = desk("upgrade", "helper", folder=target, answers=made())["steps"][0]["do"]
        for command, plain in ((move["run"][0], "npm update helper --package-lock-only --ignore-scripts"), (move["then_install"], "npm ci")):
            assert command == (f"(cd {place} && {plain})" if place else plain), (here, target)


HASHED = "#\n# This file is autogenerated by pip-compile with Python 3.12\n#    pip-compile --generate-hashes pyproject.toml\n#\nhelper==1.0 \\\n    --hash=sha256:" + "a" * 64 + "\n    # via shop (pyproject.toml)\n"


@pytest.mark.parametrize("files,edited,hand,install", [
    ({"requirements.txt": "-c constraints.txt\nhelper\n", "constraints.txt": "helper==1.0\nother==1.0\n"}, ("constraints.txt", "==1.5"), "", "pip install -r requirements.txt"),
    ({"pyproject.toml": PYTHON % '"helper>=1"', "requirements.txt": HASHED}, None, "--upgrade-package helper==1.5 goes with it", "pip install -r requirements.txt")])
def test_requirements_that_somebody_else_pins(desk, files, edited, hand, install):
    desk.write(files)
    move, = desk("upgrade", "helper", answers=made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}))["steps"][0]["do"]
    assert [(edit["file"], edit["to"]) for edit in move.get("edit", [])] == ([edited] if edited else []) and hand in move.get("by_hand", "") and move["then_install"] == install


@pytest.mark.parametrize("table,row,run", [
    ('[project.optional-dependencies]\ntest = ["helper>=1"]', "uv.lock", "uv sync --locked --inexact --extra test"), ('[dependency-groups]\ndocs = ["helper>=1"]', "uv.lock", "uv sync --locked --inexact --group docs"),
    ('[tool.poetry]\nname = "x"\n[tool.poetry.group.docs.dependencies]\nhelper = ">=1"', "poetry.lock", "poetry install --with docs"),
    ('[tool.pdm.dev-dependencies]\nlint = ["helper>=1"]', "pdm.lock", "pdm sync -G lint")])
def test_the_install_takes_in_the_list_that_a_package_stands_in(desk, table, row, run):
    desk.write({"pyproject.toml": f"{table}\n", row: '[[package]]\nname = "helper"\nversion = "1.0"\n'})
    move, = desk("upgrade", "helper", answers=made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}))["steps"][0]["do"]
    assert move["then_install"] == run


MEMBER = '\n[[package]]\nname = "core"\nversion = "1.0"\nsource = { editable = "packages/core" }\n'


@pytest.mark.parametrize("member,install", [("", "uv sync --locked --inexact"), (MEMBER, "uv sync --locked --inexact --all-packages")])
def test_a_workspace_is_installed_whole_for_what_came_along(forge, desk, member, install):
    """The project at its root may not need what only a member brings in."""
    desk.write({"pyproject.toml": PYTHON % "", "uv.lock": uv_lock(helper="1.0") + member})
    move, = forge.manager_commands.renewals(forge.package_projects.read(desk.root), {("pypi", "helper")})
    assert (move["run"], move["then_install"]) == (["uv lock --upgrade-package helper"], install)


@pytest.mark.parametrize("tool,commands", [
    ("yarn1", ["yarn why is-odd", "yarn why left-pad"]), ("berry", ["yarn why is-odd", "yarn why left-pad"]), ("pnpm", ["pnpm why -r is-odd left-pad"]), ("bun", ["bun why is-odd", "bun why left-pad"]),
    ("uv", ["uv tree --invert --package idna", "uv tree --invert --package pysocks"]), ("poetry", ["poetry show --tree --why idna", "poetry show --tree --why pluggy"])])
def test_one_question_for_each_package_where_a_tool_takes_no_more(forge, desk, tool, commands):
    desk.write(files_of(tool))
    ecosystem = "pypi" if tool in ("uv", "poetry") else "npm"
    names = {(ecosystem, name) for name in (["is-odd", "left-pad"] if ecosystem == "npm" else [command.rpartition(" ")[2] for command in commands])}
    assert forge.manager_commands.why(forge.package_projects.read(desk.root), names) == commands


def environment(**versions):
    """The records of a virtual environment, as `.venv` keeps them."""
    return {f".venv/lib/python3.12/site-packages/{name}-{version}.dist-info/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n" for name, version in versions.items()}


@pytest.mark.parametrize("groups,run,install", [
    ('["default"]', "pdm update --no-sync helper", "pdm sync"), ('["default", "more"]', "pdm update --no-sync helper", "pdm sync -G more"), ("", "pdm update --no-sync helper", "pdm sync -G more")])
def test_pdm_hears_of_no_list_that_its_lockfile_was_not_written_for(desk, groups, run, install):
    """It stops at such a name. The main list needs none, also where another one asks for more of the same package."""
    metadata = f"\n[metadata]\ngroups = {groups}\n" if groups else ""
    desk.write({"pyproject.toml": PYTHON % '"helper>=1"' + '[project.optional-dependencies]\nmore = ["helper[x]"]\n', "pdm.lock": f'[[package]]\nname = "helper"\nversion = "1.0"\n{metadata}', **environment(helper="1.0")})
    move, = desk("upgrade", "helper", answers=made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}))["steps"][0]["do"]
    assert (move["run"], move["then_install"]) == ([run], install)


@pytest.mark.parametrize("there,install", [({}, "uv sync --locked --inexact"), ({"redis": "5.0"}, "uv sync --locked --inexact --extra all --extra redis")])
def test_a_list_that_takes_in_others_is_in_use_with_them(desk, there, install):
    """The project itself is always installed, so `shop[redis]` in a list says nothing by itself."""
    lists = '[project.optional-dependencies]\nredis = ["redis>=5"]\nall = ["shop[redis]"]\n'
    desk.write({"pyproject.toml": PYTHON % '"helper>=1"' + lists, "uv.lock": uv_lock(helper="1.0", redis="5.0"), **environment(helper="1.0", shop="1.0", **there)})
    answers = made_for_python("helper", {"1.0": "2020-01-01", "1.5": "2026-01-01"}) | made_for_python("redis", {"5.0": "2020-01-01"})
    move, = desk("upgrade", "helper", answers=answers)["steps"][0]["do"]
    assert move["then_install"] == install


def test_uv_is_told_no_version_that_would_take_another_python_back(forge, desk):
    """Tried with uv 0.11: `--upgrade-package numpy==2.0.2` moves the versions for every Python there, or finds none for them."""
    asks = PYTHON.replace("3.11", "3.9") % "\"numpy>=1.24,<2; python_version < '3.10'\", \"numpy>=2; python_version >= '3.10'\""
    lock = "version = 1\n" + "".join(f'[[package]]\nname = "numpy"\nversion = "{version}"\nsource = {{ registry = "https://pypi.org/simple" }}\n' for version in ("1.26.4", "2.3.5"))
    desk.write({"pyproject.toml": asks, "uv.lock": lock})
    newer = forge.manager_commands.Beyond(["2.3.5", "2.1.0"], {})
    move, = forge.manager_commands.moves(forge.package_projects.read(desk.root), {("pypi", "numpy"): "2.0.2"}, {("pypi", "numpy"): newer})
    assert [edit["to"] for edit in move["edit"]] == [">=2.0.2,<2.1"] and move["run"] == ["uv lock --upgrade-package numpy"]
