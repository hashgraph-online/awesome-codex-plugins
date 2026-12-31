"""`packages check --changed` tells when somebody else supplies a package than before, or another archive under the same version."""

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
from test_undo import git

SHOP = {"name": "shop", "license": "MIT", "engines": {"node": ">=20"}, "dependencies": {"@acme/ui": "^1.0.0"}}
PROJECT = PYTHON % '"helper>=1"'
SCOPE = {".npmrc": "@acme:registry=https://npm.acme.dev/\n"}
GITLAB = "https://gitlab.com/api/v4/projects/%s/packages/%s"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture
def step(forge, tmp_path, monkeypatch, capsys):
    return step_of(Desk(forge, tmp_path, monkeypatch, capsys))


def held(address, version="1.0.0", **rest):
    """A package-lock.json with `@acme/ui` from this address."""
    return {"package-lock.json": {"lockfileVersion": 3, "packages": {"": SHOP, "node_modules/@acme/ui": {"version": version, "resolved": address, **rest}}}}


def gitlab(project, version="1.0.0"):
    return held(f"{GITLAB % (project, 'npm')}/@acme/ui/-/@acme/ui-{version}.tgz", version)


def test_another_owner_behind_the_same_host(step):
    """Anybody can have a project there, and anybody a feed on Azure or a repository on Google's."""
    before = {"package.json": SHOP, **gitlab(7)}
    verdicts, text = said(step(before, gitlab(666)))
    assert list(verdicts) == ["npm:@acme/ui"] and "gitlab.com supplies it from another address now than before" in text
    verdicts, text = said(step(before, gitlab(666, "1.1.0")))
    assert "another address" in text
    assert "another address" not in said(step(before, gitlab(7, "1.1.0")))[1]
    here, there = (uv_lock(helper="1.0.3").replace("https://pypi.org/simple", GITLAB % (number, "pypi/simple")) for number in (7, 666))
    assert "gitlab.com supplies it from another address now than before" in said(step({"pyproject.toml": PROJECT, "uv.lock": here}, {"uv.lock": there}))[1]


PNPM = "lockfileVersion: '9.0'\nimporters:\n  .:\n    dependencies:\n      '@acme/ui':\n        specifier: ^1.0.0\n        version: 1.0.0\npackages:\n  '@acme/ui@1.0.0':\n    resolution: {integrity: sha512-a}\n"


def test_a_name_that_only_the_lockfile_before_called_private(forge, tmp_path, monkeypatch, capsys):
    """pnpm's lockfile names no registry, so moving to it loses the word that the name is no public one."""
    desk = Desk(forge, tmp_path, monkeypatch, capsys)
    before = {"package.json": SHOP, **held("https://npm.acme.dev/@acme/ui/-/ui-1.0.0.tgz")}
    row, = step_of(desk)(before, {"pnpm-lock.yaml": PNPM}, gone=("package-lock.json",))["packages"]
    assert row["verdict"] == "look first" and "@acme" not in desk.sent, row
    assert row["reasons"] == ["its lockfile does not say who supplies it now, and npm.acme.dev did before",
                              "it was not looked up, because npm.acme.dev supplied it (package-lock.json), as the base has it"]


NPMRC, INDEX = "registry=https://npm.acme.dev/\n", "https://pypi.acme.dev/simple"
BERRY = '__metadata:\n  version: 8\n\n"@acme/ui@npm:^1.0.0":\n  version: %s\n  resolution: "@acme/ui@npm:%s"\n'
UI, BILLING = {"package.json": SHOP, "pnpm-lock.yaml": PNPM}, {"requirements.txt": "helper==1.0.3\nacme-billing==1.4.0\n"}
UI_NOW, BILLING_NOW = {"pnpm-lock.yaml": PNPM.replace("version: 1.0.0", "version: 1.1.0").replace("ui@1.0.0", "ui@1.1.0")}, {"requirements.txt": "helper==1.0.3\nacme-billing==1.5.0\n"}


LIBRARY = "libs/billing/pyproject.toml"


@pytest.mark.parametrize("before,gone", [
    ({LIBRARY: '[project]\nname = "acme-billing"\n'}, LIBRARY), ({"docker/pip.conf": f"[global]\nindex-url = {INDEX}\n"}, "docker/pip.conf"),
    ({"shared/base.txt": f"--extra-index-url {INDEX}\n", "api/requirements.txt": f"-r ../shared/base.txt\n{BILLING['requirements.txt']}"}, "shared/base.txt")])
def test_a_name_that_the_rest_of_the_repository_gave_away(forge, tmp_path, monkeypatch, capsys, before, gone):
    """The same for somebody who stands in a part of it."""
    desk = Desk(forge, tmp_path, monkeypatch, capsys)
    was, now = ({f"api/{file}": text for file, text in files.items()} for files in (BILLING, BILLING_NOW))
    report = step_of(desk)({**was, **before}, now, gone=(gone,), folder="api", answers=made_for_python("helper", KEPT))
    assert said(report)[0] == {"pypi:acme-billing": "not checked"} and "acme-billing" not in desk.sent and gone in said(report)[1]


@pytest.mark.parametrize("before,after,gone,name", [
    ({**UI, ".npmrc": f"@acme:{NPMRC}"}, UI_NOW, ".npmrc", "npm:@acme/ui"), ({**UI, ".npmrc": NPMRC}, UI_NOW, ".npmrc", "npm:@acme/ui"),
    ({**UI, ".npmrc": NPMRC}, {**UI_NOW, ".npmrc": "registry=https://registry.npmjs.org/\n"}, "", "npm:@acme/ui"),
    ({"package.json": SHOP, "yarn.lock": BERRY % ("1.0.0", "1.0.0"), ".yarnrc.yml": 'npmScopes:\n  acme:\n    npmRegistryServer: "https://npm.acme.dev"\n'},
     {"yarn.lock": BERRY % ("1.1.0", "1.1.0"), ".yarnrc.yml": "nodeLinker: node-modules\n"}, "", "npm:@acme/ui"),
    ({**BILLING, "pip.conf": f"[global]\nindex-url = {INDEX}\n"}, BILLING_NOW, "pip.conf", "pypi:acme-billing"),
    ({"requirements.txt": f"--extra-index-url {INDEX}\n{BILLING['requirements.txt']}"}, BILLING_NOW, "", "pypi:acme-billing"),
    ({"requirements.txt": "-r deps.txt\n", "deps.txt": f"--extra-index-url {INDEX}\n{BILLING['requirements.txt']}"}, {"deps.txt": BILLING_NOW["requirements.txt"]}, "", "pypi:acme-billing"),
    ({"libs/billing/pyproject.toml": '[project]\nname = "acme-billing"\n', "api/requirements.txt": "-e ../libs/billing\n"}, {"api/requirements.txt": "acme-billing==1.5.0\n"}, "libs/billing/pyproject.toml", "pypi:acme-billing"),
    ({"package.json": {"workspaces": ["packages/*"], **SHOP}, "packages/ui/package.json": {"name": "@acme/ui", "version": "1.0.0"}}, {"package.json": SHOP, "pnpm-lock.yaml": PNPM}, "packages/ui/package.json", "npm:@acme/ui"),
    ({**BILLING, "Dockerfile": f"ENV PIP_EXTRA_INDEX_URL={INDEX}\n"}, BILLING_NOW, "Dockerfile", "pypi:acme-billing")])
def test_a_name_that_the_project_gave_away_is_not_asked_for_yet(forge, tmp_path, monkeypatch, capsys, before, after, gone, name):
    """Somebody has to publish it first, and until then the public registry learns a name that is not there."""
    desk = Desk(forge, tmp_path, monkeypatch, capsys)
    verdicts, text = said(step_of(desk)(before, after, gone=filter(None, (gone,)), answers=made_for_python("helper", KEPT)))
    assert verdicts[name] == "not checked" and name.partition(":")[2] not in desk.sent and "as the base has it" in text
    answers = made("@acme/ui", {"1.0.0": "2020-01-01"}) | made_for_python("acme-billing", {"1.5.0": "2020-01-01"})
    assert desk("check", name, "--public", "--changed", "--base", "HEAD", answers=answers)["packages"][0]["verdict"] != "not checked"


def test_the_registry_of_an_example_is_none_that_the_project_took_from(step):
    """yarn 1 writes its own mirror of the public registry beside each package, and pnpm nothing."""
    yarn = '# yarn lockfile v1\n\n\nhelper@^1.0.0:\n  version "1.0.0"\n  resolved "https://registry.yarnpkg.com/helper/-/helper-1.0.0.tgz#x"\n'
    shop = {**SHOP, "dependencies": {"helper": "^1.0.0"}}
    before = {"package.json": shop, "yarn.lock": yarn, "examples/cn/package.json": {"name": "cn"}, "examples/cn/.npmrc": "registry=https://registry.example.cn\n"}
    report = step(before, {"pnpm-lock.yaml": PNPM.replace("@acme/ui", "helper")}, gone=("yarn.lock",))
    assert report["success"] and report["packages"] == [], report


@pytest.mark.parametrize("before,after", [
    ({"package.json": SHOP, ".npmrc": f"registry={GITLAB % (7, 'npm/')}\n"}, {".npmrc": f"registry={GITLAB % (666, 'npm/')}\n"}),
    ({"requirements.txt": f"--extra-index-url {GITLAB % (7, 'pypi/simple')}\nhelper==1.0.3\n"}, {"requirements.txt": f"--extra-index-url {GITLAB % (666, 'pypi/simple')}\nhelper==1.0.3\n"})])
def test_another_owner_in_the_settings(step, before, after):
    report = step(before, after)
    assert not report["success"] and "names another address at gitlab.com as a source of packages now" in said(report)[1]


def test_the_spelling_of_a_registry_is_no_news(step):
    before = {"package.json": SHOP, ".npmrc": "registry=https://npm.acme.dev\n", **held("https://npm.acme.dev/@acme/ui/-/ui-1.0.0.tgz")}
    report = step(before, {".npmrc": "registry=https://npm.acme.dev:443/\n", **held("https://npm.acme.dev:443/@acme/ui/-/ui-1.0.0.tgz")})
    assert report["success"] and report["packages"] == report["gaps"] == []


def test_the_files_of_a_private_index_from_another_host(step):
    """uv takes each file from the address beside it, whatever index the entry names."""
    lock = uv_lock(helper="1.0.3").replace("https://pypi.org/simple", "https://pypi.acme.dev/simple").replace(
        'dev/simple" }\n', 'dev/simple" }\nwheels = [{ url = "https://files.acme.dev/helper-1.0.3-py3-none-any.whl", hash = "sha256:a" }]\n', 1)
    before = {"pyproject.toml": PROJECT, "uv.lock": lock}
    assert "its files come from evil.example now" in said(step(before, {"uv.lock": lock.replace("files.acme.dev", "evil.example")}))[1]
    assert "files come from" not in said(step(before, {"uv.lock": lock.replace("1.0.3", "1.0.4")}))[1]


@pytest.mark.parametrize("index,registry,told", [
    ("", "evil.example", "evil.example supplies it now, and no file named that registry before"), ("", "pypi.org", ""), ("--index-url https://pypi.acme.dev/simple\n", "pypi.acme.dev", ""),
    ("--index-url https://pypi.acme.dev/simple\n", "pypi.org", "pypi.org supplies it now, and no file named that registry before")])
def test_a_new_lockfile_after_a_list_of_pins(step, index, registry, told):
    """Those never say who supplied them."""
    lock = uv_lock(helper="1.0.3").replace("pypi.org", registry)
    report = step({"pyproject.toml": PROJECT, "requirements.txt": f"{index}helper==1.0.3\n"}, {"uv.lock": lock}, answers=made_for_python("helper", KEPT), gone=["requirements.txt"])
    verdicts, text = said(report)
    assert list(verdicts) == ["pypi:helper"] * bool(told) and told in text and report["success"] is (not told and not index)


PNPM = "lockfileVersion: '9.0'\nimporters:\n  .:\n    dependencies:\n      '@acme/ui':\n        specifier: ^1.0.0\n        version: 1.0.0\npackages:\n  '@acme/ui@1.0.0':\n    resolution: {integrity: sha512-a}\nsnapshots:\n  '@acme/ui@1.0.0': {}\n"


def test_the_registry_of_a_scope_is_the_usual_one_for_its_names(step):
    """pnpm, yarn 4 and bun leave its address out, and npm and yarn 1 write it down."""
    before = {"package.json": SHOP, **SCOPE, **held("https://npm.acme.dev/@acme/ui/-/ui-1.0.0.tgz")}
    report = step(before, {"pnpm-lock.yaml": PNPM}, gone=["package-lock.json"])
    assert report["success"] and report["packages"] == report["gaps"] == []
    report = step(before, {"pnpm-lock.yaml": PNPM}, gone=["package-lock.json", ".npmrc"])
    assert not report["success"] and ".npmrc no longer names npm.acme.dev as a source of @acme packages" in said(report)[1]


def test_a_private_name_that_the_public_registry_supplies_now(step):
    """Whoever registers the name there would have it installed here."""
    before = {"package.json": SHOP, **SCOPE, **held("https://npm.acme.dev/@acme/ui/-/ui-1.0.0.tgz")}
    verdicts, text = said(step(before, held("https://registry.npmjs.org/@acme/ui/-/ui-1.0.0.tgz")))
    assert list(verdicts) == ["npm:@acme/ui"] and "registry.npmjs.org supplies it now, and npm.acme.dev did before" in text


@pytest.mark.parametrize("had,has,told", [
    ({"integrity": "sha512-a"}, {"integrity": "sha512-b"}, True), ({"integrity": "sha1-a"}, {"integrity": "sha512-b"}, False), ({}, {"integrity": "sha512-b"}, False),
    ({"integrity": "sha1-a sha512-b"}, {"integrity": "sha512-b"}, False)])
def test_another_archive_of_the_same_version(step, had, has, told):
    address = "https://npm.acme.dev/@acme/ui/-/ui-1.0.0.tgz"
    report = step({"package.json": SHOP, **SCOPE, **held(address, **had)}, held(address, **has))
    assert report["success"] is not told and ("its lockfile expects another archive of 1.0.0 than before" in said(report)[1]) is told


def wheels(*files, host="files.pythonhosted.org", index="https://pypi.org/simple"):
    rows = ", ".join(f'{{ url = "https://{host}/packages/x/helper-1.0.3-{tag}.whl", hash = "sha256:{tag}", upload-time = "{at}T10:00:00Z" }}' for tag, at in files)
    return uv_lock(helper="1.0.3").replace('" }\n', f'" }}\nwheels = [{rows}]\n', 1).replace("https://pypi.org/simple", index, 1)


ONE, TWO = ("py3-none-any", "2020-02-03"), ("cp312-cp312-linux_x86_64", "2026-12-24")


def test_a_file_that_was_added_to_a_version_that_the_project_has(step):
    """Whoever holds the publisher's token can add one to an old release, and pip prefers a wheel for its own system."""
    answers = made_for_python("helper", KEPT)
    before = {"pyproject.toml": PROJECT, "uv.lock": wheels(ONE)}
    report = step(before, {"uv.lock": wheels(ONE, TWO)}, answers=answers)
    assert report["success"] and report["packages"] == [] and report["not_shown"] == 1 and "pypi helper" in step.desk.asked
    answers["pypi helper"]["releases"]["1.0.3"].append({"packagetype": "bdist_wheel", "filename": "helper-1.0.3-cp312-cp312-linux_x86_64.whl", "upload_time_iso_8601": "2026-12-24T08:00:00Z", "yanked": False})
    verdicts, text = said(step(before, {"uv.lock": wheels(ONE, TWO)}, "--fresh", answers=answers))
    assert verdicts == {"pypi:helper": "look first"} and "a file was added to 1.0.3" in text


@pytest.mark.parametrize("files", [[ONE], [(ONE[0], "2020-02-04"), TWO]])
def test_fewer_files_or_other_dates_are_no_news(step, files):
    report = step({"pyproject.toml": PROJECT, "uv.lock": wheels(TWO, ONE)}, {"uv.lock": wheels(*files)})
    assert report["success"] and step.desk.asked == []


def test_a_file_that_was_added_on_a_private_index(step):
    private = {"index": "https://pypi.acme.dev/simple", "host": "pypi.acme.dev"}
    verdicts, text = said(step({"pyproject.toml": PROJECT, "uv.lock": wheels(ONE, **private)}, {"uv.lock": wheels(ONE, TWO, **private)}))
    assert verdicts == {"pypi:helper": "not checked"} and "its lockfile lists files of 1.0.3 that it did not list before" in text and step.desk.asked == []


def test_a_file_that_was_added_to_a_list_with_checksums(step):
    line = "helper==1.0.3 \\\n    --hash=sha256:aaaa%s\n"
    answers = made_for_python("helper", KEPT)
    step({"requirements.txt": line % ""}, {"requirements.txt": line % " \\\n    --hash=sha256:bbbb"}, answers=answers)
    assert "pypi helper" in step.desk.asked
    step({"requirements.txt": line % " \\\n    --hash=sha256:bbbb"}, {"requirements.txt": line % ""}, answers=answers)
    assert step.desk.asked == []


TARBALL = "https://codeload.github.com/acme/tool/tar.gz/0123abc"
FROM_GITHUB = f"lockfileVersion: '9.0'\nimporters:\n  .:\n    dependencies:\n      tool:\n        specifier: github:acme/tool\n        version: {TARBALL}\npackages:\n  tool@{TARBALL}:\n    resolution: {{%star" \
              f"ball: '{TARBALL}'}}\n    version: 1.0.0\nsnapshots:\n  tool@{TARBALL}: {{}}\n"


def test_a_checksum_that_a_newer_tool_writes_is_no_other_address(step):
    before = {"package.json": {**SHOP, "dependencies": {"tool": "github:acme/tool"}}, "pnpm-lock.yaml": FROM_GITHUB % ""}
    report = step(before, {"pnpm-lock.yaml": FROM_GITHUB % "gitHosted: true, integrity: sha512-a, "})
    assert report["success"] and report["packages"] == []
    verdicts, text = said(step({"pnpm-lock.yaml": FROM_GITHUB % "integrity: sha512-a, "}, {"pnpm-lock.yaml": FROM_GITHUB % "integrity: sha512-b, "}))
    assert verdicts == {"npm:tool": "look first"} and "its content is another one than before, at the same address" in text and "another address" not in text


def test_a_lockfile_of_another_tool_with_the_same_archives(step):
    """Each tool writes the checksums that it can use."""
    manifest = {**SHOP, "dependencies": {"helper": "^1.0.0"}}
    npm = npm_lock(manifest, {"helper": "1.0.3"})
    npm["packages"]["node_modules/helper"]["integrity"] = "sha512-a"
    berry = '__metadata:\n  version: 8\n  cacheKey: 10c0\n\n"helper@npm:^1.0.0":\n  version: 1.0.3\n  resolution: "helper@npm:1.0.3"\n  checksum: 10c0/%s\n  languageName: node\n  linkType: hard\n'
    before = {"package.json": manifest, "package-lock.json": npm}
    assert step(before, {"yarn.lock": berry % "abc"}, gone=["package-lock.json"])["success"]
    report = step({"yarn.lock": berry % "abc"}, {"yarn.lock": berry % "def"}, answers=made())
    assert not report["success"] and "expects another archive of 1.0.3" in said(report)[1]


REGISTRIES = {
    "npm": ({"package.json": {"name": "a"}, ".npmrc": "registry=https://npm.acme.dev/\n"}, {"package.json": {"name": "a"}, ".npmrc": "registry=https://npm.other.dev/\n"}, "npm.other.dev"),
    "uv": ({"pyproject.toml": PYTHON % "" + '[[tool.uv.index]]\nname = "own"\nurl = "https://pypi.acme.dev/simple"\n'},
           {"pyproject.toml": PYTHON % "" + '[[tool.uv.index]]\nname = "own"\nurl = "https://pypi.other.dev/simple"\n'}, "pypi.other.dev")}


@pytest.mark.parametrize("tool", REGISTRIES)
def test_a_folder_with_a_registry_that_the_project_has_long_had(step, tool):
    """Another name for the folder, a copy of it and its end say nothing new about who supplies packages. Another host does, also in a new folder."""
    files, others, host = REGISTRIES[tool]
    step({f"services/a/{name}": text for name, text in files.items()}, {})
    git(step.desk.root, "mv", "services/a", "services/b")
    assert said(step.desk("check", "--changed", "--base", "HEAD")) == ({}, "")
    assert said(step({}, {f"services/c/{name}": text for name, text in files.items()})) == ({}, "")
    assert said(step({}, {}, gone=[f"services/c/{name}" for name in files])) == ({}, "")
    report = step({}, {f"services/d/{name}": text for name, text in others.items()})
    assert host in said(report)[1] and "services/d/" in said(report)[1] and not report["success"]
    report = step({}, {f"services/b/{name}": text for name, text in others.items()})
    assert f"names {host} as " in said(report)[1] and not report["success"]
