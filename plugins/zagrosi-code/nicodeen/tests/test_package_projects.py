"""What a project asks for and holds is read from its own files, whichever package manager wrote them, and nothing of them runs."""

import json
import time

import pytest
from forge_test_helpers import SCRIPT
from package_fixtures import files_of
from runtime_support import load_runtime
from test_undo import git, write

WORD = "hunter" + "2pass"  # Joined here, so that no scanner takes this file for a leak.


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def project(forge, tmp_path):
    root = (tmp_path / "shop").resolve()
    root.mkdir()

    def read(files):
        write(root, files)
        return forge.package_projects.read(root)

    read.root = root
    return read


def asked(found):
    return sorted((row.name, row.range, row.kind, row.file) for row in found.wanted if not row.local)


NPM_ROWS = [
    ("@types/ms", "~0.7.31", "devDependencies", "package.json"),
    ("fsevents", "^2.3.0", "optionalDependencies", "packages/web/package.json"),
    ("is-number", ">=6", "peerDependencies", "packages/ui/package.json"),
    ("is-number", "^7.0.0", "dependencies", "packages/web/package.json"),
    ("is-odd", "^3.0.0", "dependencies", "packages/web/package.json"),
    ("left-pad", "1.1.3", "dependencies", "packages/web/package.json"),
]


@pytest.mark.parametrize("tool", ["npm", "npm1", "pnpm7", "pnpm8", "pnpm", "pnpm13", "yarn1", "berry", "bun"])
def test_a_workspace_gives_what_it_asks_for_and_what_is_installed(project, tool):
    found = project(files_of(tool))
    assert asked(found) == NPM_ROWS and not found.gaps
    installed = {(row.name, row.file.split("/")[-2] if "/" in row.file else ""): found.installed(row).version for row in found.wanted if not row.local}
    assert installed == {("@types/ms", ""): "0.7.34", ("fsevents", "web"): "2.3.3", ("is-number", "ui"): "7.0.0", ("is-number", "web"): "7.0.0",
                         ("is-odd", "web"): "3.0.1", ("left-pad", "web"): "1.1.3"}
    held = {(row.name, row.version) for row in found.held if not row.local}
    assert {("is-number", "6.0.0"), ("is-number", "7.0.0"), ("is-odd", "3.0.1"), ("left-pad", "1.1.3")} <= held
    assert not {name for name, _ in held} & {"@shop/ui", "@shop/web", "shop", "left"}
    assert [row.local for row in found.wanted if row.name == "@shop/ui"] == ["workspace"]


@pytest.mark.parametrize("tool,host", [("npm", "registry.npmjs.org"), ("yarn1", "registry.yarnpkg.com"), ("uv", "pypi.org")])
def test_a_lockfile_says_who_supplied_a_package(project, tool, host):
    found = project(files_of(tool))
    assert {row.origin for row in found.held if not row.local} == {host}


def test_a_uv_workspace(project):
    found = project(files_of("uv"))
    assert asked(found) == [
        ("idna", "", "dependencies", "packages/core/pyproject.toml"), ("iniconfig", "~=2.0", "optional-dependencies.fast", "pyproject.toml"),
        ("pluggy", "==1.5.0", "dependency-groups.test", "pyproject.toml"), ("requests", ">=2.31,<3", "dependencies", "pyproject.toml"),
        ("tomli", ">=2", "dependencies", "pyproject.toml"), ("typing-extensions", "", "dependency-groups.lint", "pyproject.toml")]
    by_name = {row.name: row for row in found.wanted}
    assert by_name["tomli"].marker == "python_version < '3.11'" and by_name["shop-core"].local == "workspace"
    assert found.installed(by_name["requests"]).version == "2.34.2" and found.installed(by_name["pluggy"]).version == "1.5.0"
    assert found.runtimes["pypi"] == {"pyproject.toml": ">=3.11", "packages/core/pyproject.toml": ">=3.11"}
    assert "pysocks" in {row.name for row in found.held}


def test_a_poetry_project(project):
    found = project(files_of("poetry"))
    assert asked(found) == [("idna", "<3.8", "dependencies", "pyproject.toml"), ("idna", "^3.8", "dependencies", "pyproject.toml"),
                            ("iniconfig", "~2.0", "dependencies", "pyproject.toml"), ("pluggy", "1.5.0", "group.test", "pyproject.toml"),
                            ("requests", "^2.31", "dependencies", "pyproject.toml")]
    assert {row.grammar for row in found.wanted} == {"poetry"}
    # Two versions of one package, each for another Python: the row whose range allows it gets it.
    held = {row.range: found.installed(row).version for row in found.wanted}
    assert held["<3.8"].startswith("3.7") and held["^3.8"].startswith("3.") and held["~2.0"] == "2.0.0"
    assert found.runtimes["pypi"] == {"pyproject.toml": "^3.11"}


def test_requirements_files(project):
    found = project({
        "requirements.txt": "-r requirements/base.txt\n--extra-index-url https://user:" + WORD + "@pypi.acme.dev/simple\n"
                            "Django[argon2]>=4.2,<5 ; python_version >= '3.8'  # the framework\n"
                            "requests==2.31.0 \\\n    --hash=sha256:" + "a" * 64 + " \\\n    --hash=sha256:" + "b" * 64 + "\n"
                            "-e .\n./vendor/thing\ngit+https://" + WORD + "@github.com/acme/tool.git#egg=tool\nmine @ https://x.dev/mine.whl\n",
        "requirements/base.txt": "attrs\n", "requirements-dev.in": "pytest>=8\n",
    })
    assert asked(found) == [("attrs", "", "requirements", "requirements/base.txt"), ("django", ">=4.2,<5", "requirements", "requirements.txt"),
                            ("pytest", ">=8", "requirements", "requirements-dev.in"), ("requests", "==2.31.0", "requirements", "requirements.txt")]
    rows = {row.name: row for row in found.wanted}
    assert rows["django"].marker == "python_version >= '3.8'" and rows["mine"].local == "url"
    assert found.installed(rows["requests"]).version == "2.31.0" and found.installed(rows["django"]) is None
    assert WORD not in repr(found)


def test_other_python_files(project):
    found = project({
        "pyproject.toml": '[project]\nname = "a"\nversion = "1"\n[build-system]\nrequires = ["hatchling>=1.20"]\n[tool.uv]\ndev-dependencies = ["ruff"]\n'
                          'constraint-dependencies = ["numpy<2"]\n[tool.pdm.dev-dependencies]\ntest = ["pytest"]\n',
        "setup.cfg": "[options]\ninstall_requires =\n    attrs>=20\n    six\n[options.extras_require]\nfast = orjson>=3\n",
        "setup.py": "from setuptools import setup\nsetup(install_requires=['evil'])\n",
        "Pipfile": '[packages]\nflask = "*"\nmine = {version = ">=1", index = "acme"}\n[dev-packages]\nblack = "==24.1.0"\n',
        "Pipfile.lock": json.dumps({"_meta": {"sources": [{"name": "pypi", "url": "https://pypi.org/simple"}, {"name": "acme", "url": "https://pypi.acme.dev/simple"}]},
                                    "default": {"flask": {"version": "==3.0.0", "index": "pypi"}, "mine": {"version": "==1.2", "index": "acme"}}, "develop": {"black": {"version": "==24.1.0"}}}),
    })
    assert asked(found) == [
        ("attrs", ">=20", "install_requires", "setup.cfg"), ("black", "==24.1.0", "dev-packages", "Pipfile"), ("flask", "", "packages", "Pipfile"),
        ("hatchling", ">=1.20", "build-system", "pyproject.toml"), ("mine", ">=1", "packages", "Pipfile"), ("numpy", "<2", "constraint-dependencies", "pyproject.toml"),
        ("orjson", ">=3", "extras_require.fast", "setup.cfg"), ("pytest", "", "dev-dependencies.test", "pyproject.toml"), ("ruff", "", "dev-dependencies", "pyproject.toml"),
        ("six", "", "install_requires", "setup.cfg")]
    assert {(row.name, row.version, row.origin) for row in found.held} == {("flask", "3.0.0", "pypi.org"), ("mine", "1.2", "pypi.acme.dev"), ("black", "24.1.0", "pypi.org")}
    assert [gap for gap in found.gaps if "setup.py" in gap] and "evil" not in repr(found)


@pytest.mark.parametrize("text,counts", [
    ("from setuptools import setup\nsetup(\n    name='other',\n    install_requires=['evil'],\n)\n", True), ("import setuptools\nif __name__ == '__main__':\n    setuptools.setup(name='other', install_requires=DEPS)\n", True),
    ("raise SystemExit(setup (name='other', install_requires=DEPS))\n", True), ("from setuptools import setup as make\nmake(name='other', install_requires=DEPS)\n", True),
    ("class Setup:\n    install_requires: list\n    # what a call to setup() was given\n    def read(self, name='other'): ...\n", False),
    ("def setup(app, name='other'):\n    app.add_config_value('install_requires', None, '')\n", False), ("async def setup(bot):\n    bot.add_cog(Cog(name='other', extras_require={}))\n", False)])
def test_a_module_that_is_only_called_setup(project, text, counts):
    """PDM, Sphinx extensions and bots have a setup.py that sets up something else than a package."""
    found = project({"src/shop/models/setup.py": text})
    assert bool([gap for gap in found.gaps if "names its packages in code" in gap]) == counts == (("pypi", "other") in found.names)


def test_node_itself_is_no_package(project):
    """pnpm fetches the Node, Deno or Bun that a project names this way from those who make it."""
    found = project({"package.json": json.dumps({"devDependencies": {"node": "runtime:^24.0.0", "bun": "runtime:1.5.0", "helper": "^1.0.0"}, "dependencies": {"deno": "^2.0.0"}})})
    assert {(row.name, row.range) for row in found.wanted} == {("helper", "^1.0.0"), ("deno", "^2.0.0")}


@pytest.mark.parametrize("spec,row", [
    ("^1.2", ("thing", "^1.2", "")), ("", ("thing", "*", "")), ("latest", ("thing", "latest", "")), ("npm:other@^2", ("other", "^2", "")),
    ("npm:@acme/other", ("@acme/other", "*", "")), ("npm:^3", ("thing", "^3", "")), ("workspace:^", ("thing", "workspace:^", "workspace")),
    ("file:../thing", ("thing", "", "file")), ("link:../thing", ("thing", "", "file")), ("../thing", ("thing", "", "file")), ("~/thing", ("thing", "", "file")),
    ("acme/thing#main", ("thing", "", "git")), ("github:acme/thing", ("thing", "", "git")), ("git+ssh://git@github.com/acme/thing.git", ("thing", "", "git")),
    ("git@github.com:acme/thing.git", ("thing", "", "git")), ("https://x.dev/thing.tgz", ("thing", "", "url")), ("jsr:^1", ("thing", "", "another registry")),
    ("work:@acme/thing@^1", ("thing", "", "another registry")), ("patch:thing@npm%3A1.3.0#~/.yarn/patches/thing.patch", ("thing", "1.3.0", "")),
    ("catalog:", ("thing", "", "catalog")), ("^", ("thing", "", "unreadable"))])
def test_every_kind_of_npm_entry(project, spec, row):
    found = project({"package.json": json.dumps({"dependencies": {"thing": spec}})})
    assert [(item.name, item.range, item.local) for item in found.wanted] == [row]


@pytest.mark.parametrize("files", [
    {"pnpm-workspace.yaml": "packages: ['apps/*']\ncatalog:\n  react: ^19.0.0\ncatalogs:\n  old:\n    react: ^18.2.0\n"},
    {"package.json": json.dumps({"workspaces": {"packages": ["apps/*"], "catalog": {"react": "^19.0.0"}, "catalogs": {"old": {"react": "^18.2.0"}}}})},
    {".yarnrc.yml": "catalog:\n  react: ^19.0.0\ncatalogs:\n  old:\n    react: ^18.2.0\n"}])
def test_a_version_kept_in_a_catalog(project, files):
    found = project({"package.json": "{}", "apps/a/package.json": '{"dependencies": {"react": "catalog:"}}', "apps/b/package.json": '{"dependencies": {"react": "catalog:old"}}', **files})
    assert asked(found) == [("react", "^18.2.0", "dependencies", "apps/b/package.json"), ("react", "^19.0.0", "dependencies", "apps/a/package.json")]


def test_a_row_knows_what_pins_or_softens_it(project):
    found = project({"package.json": json.dumps({
        "dependencies": {"a": "1"}, "overrides": {"b": "2.0.1", "c": {"d": "1"}}, "pnpm": {"overrides": {"e@<2": "2"}}, "resolutions": {"**/f": "3"},
        "peerDependencies": {"g": "4"}, "peerDependenciesMeta": {"g": {"optional": True}}})})
    assert asked(found) == [("a", "1", "dependencies", "package.json"), ("b", "2.0.1", "overrides", "package.json"), ("d", "1", "nested overrides", "package.json"),
                            ("e", "2", "pnpm.overrides", "package.json"), ("f", "3", "resolutions", "package.json"), ("g", "4", "peerDependencies", "package.json")]


def test_an_override_knows_what_it_replaces(project):
    found = project({"package.json": json.dumps({"resolutions": {"@a/b": "1", "**/@a/c": "1", "x/@a/d": "1", "y@npm:^2": "2.1"}, "overrides": {"z": {".": "3", "w": "4"}, "$t": "$t", "k": "$k"}}),
                     "pnpm-workspace.yaml": "catalogs:\n  old:\n    v: ^5\noverrides:\n  v@<5: catalog:old\n  '@a/e@1>u': '6'\n  gone: '-'\n"})
    assert {(row.name, row.range, row.kind, row.only, row.catalog, row.listed) for row in found.wanted} == {
        ("@a/b", "1", "resolutions", "", "", ""), ("@a/c", "1", "resolutions", "", "", ""), ("@a/d", "1", "nested resolutions", "", "", ""), ("y", "2.1", "resolutions", "^2", "", ""),
        ("z", "3", "overrides", "", "", ""), ("w", "4", "nested overrides", "", "", ""), ("v", "^5", "overrides", "<5", "pnpm-workspace.yaml", "old"),
        ("u", "6", "nested overrides", "", "", "")}


def test_files_that_stand_for_other_projects_are_left_out(project):
    found = project({"package.json": '{"dependencies": {"a": "1"}}', "tests/fixtures/app/package.json": '{"dependencies": {"b": "1"}}',
                     "examples/next/package.json": '{"dependencies": {"c": "1"}}', "node_modules/d/package.json": '{"dependencies": {"e": "1"}}',
                     "services/api/requirements.txt": "flask\n", "docs/requirements.txt": "sphinx\n"})
    assert [row[0] for row in asked(found)] == ["a", "flask", "sphinx"]
    assert any("2 manifests" in gap and "examples" in gap for gap in found.gaps)


def test_the_nearest_lockfile_counts(project):
    found = project({"package.json": '{"dependencies": {"a": "1"}}', "package-lock.json": lock_of(a="1.0.0"),
                     "site/package.json": '{"dependencies": {"a": "2"}}', "site/package-lock.json": lock_of(a="2.0.0")})
    assert {row.file: found.installed(row).version for row in found.wanted} == {"package.json": "1.0.0", "site/package.json": "2.0.0"}


def lock_of(host="registry.npmjs.org", **packages):
    return json.dumps({"lockfileVersion": 3, "packages": {"": {}, **{
        f"node_modules/{name}": {"version": version, "resolved": f"https://{host}/{name}/-/{name}-{version}.tgz"} for name, version in packages.items()}}})


def test_two_lockfiles_in_one_folder(project):
    files = {"package.json": json.dumps({"packageManager": "npm@11.0.0", "dependencies": {"a": "1"}}), "package-lock.json": lock_of(a="1.0.0"),
             "yarn.lock": '# yarn lockfile v1\n\n\na@1:\n  version "1.0.1"\n'}
    found = project(files)
    assert found.installed(found.wanted[0]).version == "1.0.0" and any("yarn.lock" in gap and "package-lock.json" in gap for gap in found.gaps)


@pytest.mark.parametrize("name,text", [
    ("package.json", "{"), ("package.json", "[]"), ("package-lock.json", '{"packages": {"node_modules/a": 1}'), ("pyproject.toml", "[project"), ("pnpm-lock.yaml", "a: [1\n"),
    ("pnpm-lock.yaml", "a:\n\t- b\n"), ("bun.lock", "{"), ("yarn.lock", "\0"), ("uv.lock", "x"), ("package.json", "[" * 100_000), ("pnpm-lock.yaml", "{" * 100_000),
    ("pnpm-lock.yaml", "".join(" " * depth + "a:\n" for depth in range(3_000))), ("bun.lockb", "binary"),
    ("yarn.lock", "# yarn lockfile v1\n" + "<" * 7 + ' HEAD\nms@2:\n  version "2.0.0"\n')])
def test_a_file_that_cannot_be_read_is_a_gap(project, name, text):
    found = project({"requirements.txt": "attrs\n", name: text})
    assert [row[0] for row in asked(found)] == ["attrs"] and any(name in gap for gap in found.gaps)


def test_odd_values_in_good_files_break_nothing(project):
    found = project({
        "package.json": json.dumps({"name": 5, "workspaces": "x", "dependencies": {"a": 1, "b": None, "c": {"d": "1"}, "../../etc": "1", "ok": "1"}, "devDependencies": ["x"], "engines": "node"}),
        "package-lock.json": json.dumps({"packages": {"node_modules/ok": 3, "node_modules/x": {"version": 4}, "node_modules/y": {"version": "1.0.0", "resolved": 7}}}),
        "pyproject.toml": 'project = 3\ntool = "x"\n[dependency-groups]\na = [{include-group = "a"}, 4]\n',
        "uv.lock": 'package = [1, {name = "z"}, {name = "k", version = "1"}]\n'})
    assert [row[0] for row in asked(found)] == ["ok"]
    assert {(row.name, row.version) for row in found.held} == {("y", "1.0.0"), ("k", "1")}


LEGACY = {"frontend/package.json": {"workspaces": ["packages/*"], "devDependencies": {"typescript": "^5.6.0"}}, "frontend/packages/legacy/package.json": {"name": "legacy", "devDependencies": {"typescript": "^4.9.0"}}}
OWN_VERSION = {
    "package-lock.json": json.dumps({"lockfileVersion": 3, "packages": {"": {}, "node_modules/typescript": {"version": "5.6.3"}, "packages/legacy/node_modules/typescript": {"version": "4.9.5"}}}),
    "pnpm-lock.yaml": "lockfileVersion: '9.0'\nimporters:\n  .:\n    devDependencies:\n      typescript:\n        specifier: ^5.6.0\n        version: 5.6.3\n  packages/legacy:\n    devDependencies:\n"
                      "      typescript:\n        specifier: ^4.9.0\n        version: 4.9.5\npackages:\n  typescript@4.9.5:\n    resolution: {integrity: x}\n  typescript@5.6.3:\n    resolution: {integrity: y}\n",
    "bun.lock": json.dumps({"lockfileVersion": 1, "workspaces": {"": {}, "packages/legacy": {"name": "legacy"}},
                            "packages": {"legacy": ["legacy@workspace:packages/legacy"], "typescript": ["typescript@5.6.3", "", {}, "x"], "legacy/typescript": ["typescript@4.9.5", "", {}, "y"]}}),
    "yarn.lock": '# yarn lockfile v1\n\n\ntypescript@^4.9.0:\n  version "4.9.5"\n\ntypescript@^5.6.0:\n  version "5.6.3"\n'}


@pytest.mark.parametrize("lockfile", OWN_VERSION)
def test_a_member_of_a_workspace_below_has_its_own_version(project, lockfile):
    found = project({**{name: json.dumps(body) for name, body in LEGACY.items()}, f"frontend/{lockfile}": OWN_VERSION[lockfile]})
    assert {row.file: found.installed(row).version for row in found.wanted} == {"frontend/package.json": "5.6.3", "frontend/packages/legacy/package.json": "4.9.5"}


def test_a_lockfile_with_the_line_ends_of_windows(project):
    files = files_of("yarn1")
    expected = project(files).held
    project.root.joinpath("yarn.lock").write_bytes(files["yarn.lock"].replace("\n", "\r\n").encode())
    assert project({}).held == expected and expected


@pytest.mark.parametrize("name", ["yarn.lock", "package.json", ".nvmrc", "requirements.txt"])
def test_files_that_powershell_wrote(project, name):
    """`>` writes UTF-16 in the PowerShell that comes with Windows."""
    texts = {"package.json": json.dumps({"dependencies": {"a": "1"}}), "yarn.lock": '# yarn lockfile v1\n\n\na@1:\n  version "1.0.1"\n', ".nvmrc": "v22.1.0\n", "requirements.txt": "attrs>=20\n"}
    project(texts)
    project.root.joinpath(name).write_bytes(texts[name].encode("utf-16"))
    found = project({})
    assert not found.gaps and [row[0] for row in asked(found)] == ["a", "attrs"] and found.installed(found.wanted[0]).version == "1.0.1" and found.runtimes["npm"] == {".nvmrc": "22.1.0"}


def test_a_runtime_file_that_cannot_be_read_is_a_gap(project):
    project({"package.json": '{"dependencies": {"a": "1"}}'})
    project.root.joinpath(".nvmrc").write_bytes(b"\xc3\x28\n")
    found = project({})
    assert any(gap.startswith(".nvmrc was not read") for gap in found.gaps) and [row[0] for row in asked(found)] == ["a"]


@pytest.mark.parametrize("files,names", [
    ({"requirements/base.txt": "django>=4.2\n", "requirements/production.txt": "-r base.txt\ngunicorn\n"}, ["django", "gunicorn"]),
    ({"dev-requirements.txt": "pytest\n", "requirements_test.in": "tox\n"}, ["pytest", "tox"]),
    ({"pyproject.toml": '[tool.hatch.envs.test]\ndependencies = ["coverage>=7"]\nextra-dependencies = ["mock"]\n'}, ["coverage", "mock"]),
    ({"Pipfile": '[docs]\nsphinx = "*"\n'}, ["sphinx"]), ({"requirements/extras/redis.txt": "redis>=5\n"}, ["redis"]), ({"requirements/static/ci/py3.11/linux.in": "salt\n"}, ["salt"]),
    ({"pyproject.toml": '[tool.rye]\ndev-dependencies = ["mypy"]\n'}, ["mypy"]), ({"package.yaml": "dependencies:\n  helper: ^1.0.0\n"}, ["helper"]),
    ({"package.json5": '{"dependencies": {"helper": "^1.0.0"}} // ours\n'}, ["helper"]), ({"setup.cfg": "[options]\nsetup_requires = wheel; cython\ntests_require =\n  nose  # old\n"}, ["cython", "nose", "wheel"]),
    ({"package.json": '{"pnpm": {"configDependencies": {"hooks": "1.0.0+sha512-abc"}}}'}, ["hooks"]), ({"pyproject.toml": '[tool.pdm.resolution.overrides]\nurllib3 = "2.2.3"\n'}, ["urllib3"]),
    ({"pyproject.toml": '[tool.poetry.requires-plugins]\npoetry-plugin-export = ">=1.8"\n[tool.pdm]\nplugins = ["pdm-bump"]\n'}, ["pdm-bump", "poetry-plugin-export"]),
    ({"pyproject.toml": '[tool.setuptools.dynamic]\ndependencies = { file = "deps/base.txt" }\noptional-dependencies.x = { file = ["deps/x.txt"] }\n', "deps/base.txt": "django\n", "deps/x.txt": "redis\n"}, ["django", "redis"])])
def test_layouts_that_are_easily_missed(project, files, names):
    assert [row[0] for row in asked(project(files))] == names


def test_a_folder_named_build_counts_where_git_tracks_a_lockfile_in_it(project):
    """Sources stand there in some projects. What a build left behind does not count."""
    write(project.root, {"build/package.json": '{"dependencies": {"gulp": "1"}}', "build/package-lock.json": lock_of(gulp="1.0.0"), "dist/package.json": '{"dependencies": {"copied": "1"}}',
                         "package.json": '{"dependencies": {"a": "1"}}'})
    git(project.root, "init", "-q")
    git(project.root, "add", "build", "package.json")
    assert [row[0] for row in asked(project({}))] == ["a", "gulp"]


def test_a_lockfile_of_rush_stands_far_from_the_manifests(project):
    found = project({"apps/a/package.json": '{"dependencies": {"a": "^1.0.0"}}', "common/config/rush/pnpm-lock.yaml":
                     "lockfileVersion: '9.0'\nimporters:\n  ../../apps/a:\n    dependencies:\n      a:\n        specifier: ^1.0.0\n        version: 1.0.2\npackages:\n  a@1.0.2:\n    resolution: {integrity: x}\n"})
    assert [(row.name, row.version) for row in found.held] == [("a", "1.0.2")] and found.installed(found.wanted[0]).version == "1.0.2"


def test_the_categories_of_pipenv(project):
    found = project({"Pipfile": '[docs]\nsphinx = "*"\n', "Pipfile.lock": json.dumps({"_meta": {}, "default": {}, "docs": {"sphinx": {"version": "==8.0.0"}}})})
    assert found.installed(found.wanted[0]).version == "8.0.0"


@pytest.mark.parametrize("lock", [{"_meta": {"sources": [{"name": ["pypi"], "url": "https://pypi.org/simple"}]}, "default": {"a": {"version": "==1.0"}}},
                                  {"_meta": {}, "default": {"a": {"version": "==1.0", "index": ["pypi"]}}}])
def test_a_lockfile_with_parts_of_the_wrong_kind_was_not_read(project, lock):
    found = project({"Pipfile": '[packages]\na = "*"\n', "Pipfile.lock": json.dumps(lock)})
    assert not found.held and [gap for gap in found.gaps if gap.startswith("Pipfile.lock was not read")]


@pytest.mark.parametrize("text", ["lockfileVersion: '9.0'\npackages:\n  7zip-bin@5.2.0:\n    resolution: {integrity: x}\n", "lockfileVersion: '6.0'\npackages:\n  /7zip-bin@5.2.0:\n    resolution: {integrity: x}\n",
                                  "lockfileVersion: 5.4\npackages:\n  /7zip-bin/5.2.0:\n    resolution: {integrity: x}\n"])
def test_a_name_that_starts_with_a_digit(forge, text):
    assert [(row.name, row.version) for row in forge.package_locks.read_lock("pnpm-lock.yaml", text.encode()).held] == [("7zip-bin", "5.2.0")]


def test_what_a_package_brings_inside_itself_has_a_version(project):
    found = project({"package.json": '{"dependencies": {"a": "1"}, "bundleDependencies": ["a"]}', "package-lock.json": json.dumps({"lockfileVersion": 3, "packages": {
        "": {}, "node_modules/a": {"version": "1.0.0", "inBundle": True}, "node_modules/b/node_modules/c": {"version": "3.3.6", "inBundle": True}}})})
    assert {(row.name, row.version, row.local) for row in found.held} == {("a", "1.0.0", ""), ("c", "3.3.6", "")} and found.installed(found.wanted[0]).version == "1.0.0"


@pytest.mark.parametrize("spec,local", [("file:vendor/evil-1.0.0.tgz", "archive"), ("./evil.tgz", "archive"), ("file:vendor/evil", "file"), ("link:../evil", "file")])
def test_an_archive_is_no_folder_of_the_project(project, spec, local):
    assert [row.local for row in project({"package.json": json.dumps({"dependencies": {"evil": spec}})}).wanted] == [local]


def test_a_git_address_in_a_berry_lockfile(project):
    found = project({"yarn.lock": '__metadata:\n  version: 8\n\n"tool@ssh://git@github.com/acme/tool.git#commit=abc":\n  version: 1.0.0\n  resolution: "tool@ssh://git@github.com/acme/tool.git#commit=abc"\n'})
    assert [(row.name, row.local) for row in found.held] == [("tool", "git")]


def test_the_root_of_a_uv_workspace_says_where_a_package_comes_from(project):
    found = project({"pyproject.toml": '[tool.uv.workspace]\nmembers = ["packages/*"]\n[tool.uv.sources]\nmylib = { git = "https://github.com/acme/mylib" }\nours = { index = "acme" }\n',
                     "packages/core/pyproject.toml": '[project]\nname = "core"\ndependencies = ["mylib", "ours", "attrs"]\n'})
    rows = {row.name: row for row in found.wanted}
    assert rows["mylib"].local == "git" and found.source_of(rows["ours"]) == {"index": "acme"} and not found.source_of(rows["attrs"])


def test_overrides_and_configuration_of_a_pnpm_workspace(project):
    found = project({"package.json": '{"dependencies": {"vite": "^6.0.0"}}', "pnpm-workspace.yaml": "overrides:\n  vite: npm:rolldown-vite@7\nconfigDependencies:\n  plugin: 1.2.0+sha512-abc\n"})
    assert {(row.name, row.alias, row.range, row.kind) for row in found.wanted} == {
        ("vite", "", "^6.0.0", "dependencies"), ("rolldown-vite", "vite", "7", "overrides"), ("plugin", "", "1.2.0", "configDependencies")}


def test_a_pin_in_the_source_of_compiled_requirements(project):
    found = project({"requirements.in": "django>=4.2\ncelery==5.3.6\n", "requirements.txt": "#\n# This file is autogenerated by pip-compile\n#\ncelery==5.3.6\n    # via -r requirements.in\ndjango==4.2.0\n"})
    assert {row.name: found.installed(row).version for row in found.wanted} == {"django": "4.2.0", "celery": "5.3.6"} and {row.file for row in found.wanted} == {"requirements.in"}


def test_the_lockfile_of_a_workspace_answers_for_its_members(project):
    """An older one that somebody left in a member is what no install looks at. pnpm alone lets members keep their own."""
    shop, core = {"name": "shop", "workspaces": ["packages/*"]}, {"name": "core", "dependencies": {"a": "^1.5.0"}}
    files = {"package.json": json.dumps(shop), "package-lock.json": lock_of(a="1.5.0"), "packages/core/package.json": json.dumps(core), "packages/core/package-lock.json": lock_of(a="1.2.0")}
    found = project(files)
    assert {row.file: found.installed(row).version for row in found.wanted if row.name == "a"} == {"packages/core/package.json": "1.5.0"}
    files["package.json"] = json.dumps({"name": "shop"})
    found = project({**files, "lerna.json": '{"packages": ["packages/*"]}'})  # Lerna says what it releases, and npm knows nothing of that.
    assert {row.file: found.installed(row).version for row in found.wanted if row.name == "a"} == {"packages/core/package.json": "1.2.0"}


def test_the_lockfile_of_a_uv_workspace_answers_for_its_members(project):
    row = '[[package]]\nname = "a"\nversion = "%s"\nsource = { registry = "https://pypi.org/simple" }\n'
    member = '[project]\nname = "core"\nversion = "1"\ndependencies = ["a>=1"]\n'
    found = project({"pyproject.toml": '[tool.uv.workspace]\nmembers = ["core"]\n', "uv.lock": row % "1.5", "core/pyproject.toml": member, "core/uv.lock": row % "1.2"})
    assert [found.installed(asked).version for asked in found.wanted if asked.name == "a"] == ["1.5"]


def test_the_source_of_a_compiled_list_holds_nothing_itself(project):
    head = "#\n# This file is autogenerated by pip-compile\n#\n"
    files = {"requirements/prod.in": "celery==5.3.6\n", "requirements/prod.txt": f"{head}celery==5.3.6\n    # via -r requirements/prod.in\n", "requirements-tools.in": "black==24.1.0\n"}
    assert {lock.file for lock in project(files).locks} == {"requirements/prod.txt", "requirements-tools.in"}  # Nobody compiled the last one, so it is what somebody installs.


@pytest.mark.parametrize("text", ['[tool.poetry]\nname = "shop"\nlicense = "GPL-3.0-or-later"\n', '[project]\nname = "shop"\nlicense = { text = "GPL-3.0-or-later" }\n',
                                  '[project]\nname = "shop"\nlicense = "GPL-3.0-or-later"\n'])
def test_the_name_and_the_licence_of_a_python_project(project, text):
    found = project({"pyproject.toml": text})
    assert found.licences == ["GPL-3.0-or-later"] and ("pypi", "shop") in found.names


def test_a_shrinkwrap_counts_before_a_package_lock(project):
    found = project({"package.json": '{"dependencies": {"a": "1"}}', "package-lock.json": lock_of(a="1.0.0"), "npm-shrinkwrap.json": lock_of(a="1.0.9")})
    assert found.installed(found.wanted[0]).version == "1.0.9" and any(gap.startswith("npm-shrinkwrap.json counts for its folder") for gap in found.gaps)


@pytest.mark.parametrize("marker,python,needed", [
    ('python_version < "3.11"', ">=3.11", False), ('python_version<"3.11"', ">=3.10", True), ("python_full_version < '3.11.4'", ">=3.11", True), ('python_version <= "3.10"', "^3.11", False),
    ('python_version < "3.11" or extra == "x"', ">=3.11", True), ('sys_platform == "win32"', ">=3.11", True), ('python_version >= "3.9"', ">=3.11", True), ('python_version < "3.11"', "", True)])
def test_what_no_supported_python_takes_in(project, marker, python, needed):
    found = project({"pyproject.toml": f"[project]\nname = 'a'\nrequires-python = '{python}'\ndependencies = ['''tomli; {marker}''']\n"})
    assert found.needed(found.wanted[0]) == needed


def test_links_and_folders_outside_the_project_are_not_followed(project, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("secretthing\n")
    write(project.root, {"requirements.txt": f"-r ../outside.txt\n-r {outside.as_posix()}\nattrs\n"})
    assert [row[0] for row in asked(project({}))] == ["attrs"]


def test_a_line_that_somebody_made_up_takes_no_time(forge):
    import time
    started = time.monotonic()
    for middle in (" ", "\t", "[", "-", ".", "("):
        forge.python_manifests.requirement("a" + middle * 1_900 + "@@", "", "")
    assert time.monotonic() - started < 4
    found = forge.python_manifests.requirement('a  [x, y]   >=1 ,  <2  ;   python_version  <  "4"', "", "")
    assert (found.name, found.range, found.marker) == ("a", ">=1 , <2", 'python_version < "4"')


def test_a_large_lockfile_is_read_quickly(forge):
    import time
    entry = "  'pkg{0}@1.0.{0}(react@19.0.0)':\n    resolution: {{integrity: sha512-{0}==}}\n    engines: {{node: '>=18'}}\n    peerDependencies:\n      react: ^18 || ^19\n\n"
    text = "lockfileVersion: '9.0'\n\nimporters:\n\n  .: {}\n\npackages:\n\n" + "".join(entry.format(number) for number in range(6_000))
    started = time.monotonic()
    lock = forge.package_locks.read_lock("pnpm-lock.yaml", text.encode())
    assert len(lock.held) == 6_000 and time.monotonic() - started < 8


@pytest.mark.parametrize("header", ["# This file was autogenerated by uv via the following command:\n#    uv export --no-hashes -o requirements.txt\n", "# This file is @generated by PDM.\n# Please do not edit it manually.\n\n",
                                    "# generated by rye\n# use `rye lock` or `rye sync` to update this lockfile\n", ""])
def test_a_copy_of_a_lockfile_asks_for_nothing(project, header):
    """What a tool exported holds every package that came along, and an edit of it would be lost."""
    held = '[[package]]\nname = "helper"\nversion = "1.0.3"\nsource = { registry = "https://pypi.org/simple" }\n\n[[package]]\nname = "deep"\nversion = "2.0.0"\nsource = { registry = "https://pypi.org/simple" }\n'
    lockfile = "pdm.lock" if "PDM" in header else "uv.lock"
    found = project({"pyproject.toml": '[project]\nname = "shop"\ndependencies = ["helper"]\n', lockfile: held if lockfile == "uv.lock" else held.replace("source = ", "x = "), "requirements.txt": f"{header}helper==1.0.3\ndeep==2.0.0\n"})
    assert [(row.name, row.file) for row in found.wanted] == [("helper", "pyproject.toml")]


@pytest.mark.parametrize("files", [{"requirements.txt": "." + " " * 400_000 + "x\n"}, {"requirements.txt": "./" + "[" * 400_000 + "\n"}, {"requirements.txt": "tool" + "[" * 400_000 + "\n"},
                                   {"package.json": '{"workspaces": ["packages/' + "*a" * 60 + 'b"]}', f"packages/{'a' * 100}/package.json": "{}"},
                                   {"package.json": '{"workspaces": ["' + "**/" * 60 + 'x"]}', f"{'a/' * 25}package.json": "{}"}, {"package.json": '{"workspaces": ["' + "{a,b}" * 60 + '"]}', "a/package.json": "{}"},
                                   {"pyproject.toml": '[project]\ndependencies = ["tool' + " " * 400_000 + 'x"]\n'}])
def test_a_made_up_file_takes_no_time(project, files):
    """A pattern or a line that nobody would write must not hold the command for hours."""
    begun = time.monotonic()
    project(files)
    assert time.monotonic() - begun < 5


def test_the_folders_that_a_workspace_takes_in(forge):
    takes = forge.workspace_folders.members(["packages/*", "{apps,libs}/**", "!apps/old", "./tools/", "@*/x-?"])
    assert [folder for folder in ("packages/a", "packages/a/b", "packages", "apps", "apps/a", "apps/a/b", "libs/x", "apps/old", "tools", "@acme/x-1", "@acme/x-10", "other") if takes(folder)] == [
        "packages/a", "apps", "apps/a", "apps/a/b", "libs/x", "tools", "@acme/x-1"]
