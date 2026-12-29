"""Every entry of a lockfile is read for what it is: a package of a registry, one from elsewhere, or something that nobody can take apart."""

import json
from urllib.parse import quote

import pytest
from forge_test_helpers import SCRIPT
from runtime_support import load_runtime

EVIL = "https://evil.example"


@pytest.fixture(scope="module")
def forge():
    return load_runtime(SCRIPT)


@pytest.fixture(scope="module")
def read(forge):
    return lambda file, text: forge.package_locks.read_lock(file, (json.dumps(text) if isinstance(text, dict) else text).encode())


def rows(lock):
    return [(row.name, row.version, row.origin, row.local) for row in lock.held]


def npm(**entries):
    return {"lockfileVersion": 3, "packages": {"": {"name": "shop"}, **{f"node_modules/{name}": entry for name, entry in entries.items()}}}


# Of pnpm 6 to 8, which gave a package from Git or a plain address an id without a scheme.
@pytest.mark.parametrize("header", ["lockfileVersion: 5.4\n", "lockfileVersion: '6.0'\n"])
@pytest.mark.parametrize("key,resolution,local", [
    ("code.example/evil/tool/0123abc", "{type: git, repo: 'https://code.example/evil/tool.git', commit: 0123abc}", "git"),
    ("bitbucket.org/evil/tool/0123abc", "{type: git, repo: 'git@bitbucket.org:evil/tool.git', commit: 0123abc}", "git"),
    ("'@codeload.github.com/evil/tool/tar.gz/0123abc'", "{tarball: 'https://codeload.github.com/evil/tool/tar.gz/0123abc'}", "url"),
    ("'@evil.example/tool.tgz'", "{tarball: 'https://evil.example/tool.tgz'}", "url"),
    ("'file:packages/tool'", "{directory: packages/tool, type: directory}", "file"),
    ("'file:vendor/tool-1.0.0.tgz'", "{integrity: sha512-abc, tarball: 'file:vendor/tool-1.0.0.tgz'}", "archive")])
def test_an_id_of_pnpm_without_a_scheme(read, header, key, resolution, local):
    lock = read("pnpm-lock.yaml", f"{header}packages:\n  {key}:\n    resolution: {resolution}\n    name: tool\n    version: 1.0.0\n    dev: false\n")
    assert rows(lock) == [("tool", "", "", local)] and lock.held[0].mark


def test_an_entry_without_a_version_still_has_its_address(read):
    """npm writes a version only where the package.json of the package has one."""
    lock = read("package-lock.json", npm(evil={"resolved": f"{EVIL}/evil.tgz"}, tool={"resolved": "git+ssh://git@github.com/evil/tool.git#0123abc"}, nothing={"dev": True}, **{"bad name": {"version": "1.0.0"}}))
    assert rows(lock) == [("evil", "", "", "url"), ("tool", "", "", "git")] and lock.odd == ("nothing", "bad name")


@pytest.mark.parametrize("head,version,odd", [
    ("event-stream@^3.3.4: ", '  version "3.3.6"', ()), ("event-stream@^3.3.4:   # pinned", '  version "3.3.6"', ()), ('"event-stream@^3.3.4":', '  version   "3.3.6"', ()),
    ("event-stream@^3.3.4:", '  "version" "3.3.6"', ()), ("event-stream@^3.3.4:", '  other "3.3.6"', ("event-stream",))])
def test_spaces_and_comments_that_yarn_passes_over(read, head, version, odd):
    lock = read("yarn.lock", f'# yarn lockfile v1\n\n\n{head}\n{version}\n  resolved "https://registry.yarnpkg.com/event-stream/-/event-stream-3.3.6.tgz#abc"\n\nms@^2.0.0:\n  version "2.1.3"\n')
    expected = [("ms", "2.1.3", "", "")] if odd else [("event-stream", "3.3.6", "registry.yarnpkg.com", ""), ("ms", "2.1.3", "", "")]
    assert (rows(lock), lock.odd) == ((expected, odd) if not odd else ([("event-stream", "", "", "url"), *expected], ())) and (odd or lock.picks["event-stream", "^3.3.4"] == "3.3.6")


@pytest.mark.parametrize("folder", ["link:../my-lib", "file:../my-lib"])
def test_a_folder_in_a_lockfile_of_yarn_1(read, folder):
    lock = read("yarn.lock", f'# yarn lockfile v1\n\n\n"my-lib@{folder}":\n  version "0.0.0"\n  uid ""\n')
    assert rows(lock) == [("my-lib", "", "", "file")]


ACME = "https://gitlab.com/api/v4/projects/7/packages/npm/@acme/ui/-"


@pytest.mark.parametrize("address,local", [
    (f"{ACME}/@acme/ui-1.0.0.tgz", ""), (f"{ACME}/1.0.0/ui-1.0.0.tgz", ""), (f"{ACME}/ui-1.0.0.tgz", ""), (f"{ACME}/acme-ui-1.0.0.tgz", ""), (f"{ACME}/0123abcdef.tgz", ""),
    ("https://npm.pkg.github.com/download/@acme/ui/1.0.0/0123abc", ""),
    (f"{ACME}/@acme/evil-1.0.0.tgz", "another package"), (f"{ACME}/evil-1.0.0.tgz", "another package"), (f"{ACME}/@acme/ui-6.6.6.tgz", "another package"),
    ("https://gitlab.com/api/v4/projects/7/packages/npm/@acme/evil/-/0123abcdef.tgz", "another package")])
def test_how_registries_spell_the_address_of_an_archive(read, address, local):
    lock = read("package-lock.json", npm(**{"@acme/ui": {"version": "1.0.0", "resolved": address}}))
    host = address.split("/")[2]
    assert rows(lock) == [("@acme/ui", *(("", "", local) if local else ("1.0.0", host, "")))]


LOOKALIKE = "https://registry.npmjs.org/@evil/helper/-/helper-1.0.0.tgz"


@pytest.mark.parametrize("name,address,local", [
    ("helper", "https://registry.npmjs.org/helper/-/helper-1.0.0.tgz", ""), ("helper", LOOKALIKE, "another package"), ("helper", "https://registry.npmjs.org/helper/-/helper-1.0.0.4.tgz", "another package"),
    ("helper", "https://npm.acme.dev/api/npm/helper/-/helper-1.0.0.tgz", ""), ("helper", "https://npm.acme.dev/@evil/helper/-/helper-1.0.0.tgz", "another package"),
    ("helper", "https://npm.acme.dev/evil-helper/-/helper-1.0.0.tgz", "another package"), ("helper", "https://evil.example\\@registry.npmjs.org/helper/-/helper-1.0.0.tgz", "url"),
    ("@acme/ui", "https://npm.acme.dev/@acme%2fui/-/ui-1.0.0.tgz", ""), ("@acme/ui", "https://npm.acme.dev/@evil/ui/-/ui-1.0.0.tgz", "another package"),
    ("@acme/ui", "https://npm.acme.dev/ui/-/ui-1.0.0.tgz", "another package"), ("@acme/ui", "https://codeload.github.com/acme/ui/tar.gz/0123abc", "url"),
    ("@acme/ui", "https://npm.pkg.github.com/download/@acme/ui/6.6.6/0123abc", "another package"), ("@acme/ui", "https://npm.pkg.github.com/download/@evil/ui/1.0.0/0123abc", "url"),
    ("@jsr/std__path", "https://npm.jsr.io/~/11/@jsr/std__path/1.0.0.tgz", ""), ("@jsr/std__path", "https://npm.jsr.io/~/11/@jsr/std__path/1.0.8.tgz", "another package")])
def test_whose_archive_an_address_leads_to(read, name, address, local):
    """npm takes what lies there, as long as its checksum is the one beside it."""
    row, = read("package-lock.json", npm(**{name: {"version": "1.0.0", "resolved": address}})).held
    assert (row.name, row.version, row.local) == (name, "" if local else "1.0.0", local) and bool(row.mark) is bool(local)


@pytest.mark.parametrize("file,text", [
    ("yarn.lock", f'# yarn lockfile v1\n\n\nhelper@^1.0.0:\n  version "1.0.0"\n  resolved "{LOOKALIKE}#0123"\n'),
    ("yarn.lock", f'__metadata:\n  version: 8\n\n"helper@npm:^1.0.0":\n  version: 1.0.0\n  resolution: "helper@npm:1.0.0::__archiveUrl={quote(LOOKALIKE, safe="")}"\n'),
    ("pnpm-lock.yaml", f"lockfileVersion: '9.0'\npackages:\n  helper@1.0.0:\n    resolution: {{integrity: sha512-a, tarball: '{LOOKALIKE}'}}\n"),
    ("bun.lock", {"lockfileVersion": 1, "packages": {"helper": ["helper@1.0.0", LOOKALIKE, {}, "sha512-a"]}})])
def test_a_namesake_from_another_scope(read, file, text):
    assert rows(read(file, text)) == [("helper", "", "", "another package")]


@pytest.mark.parametrize("file,text", [
    ("package-lock.json", {"packages": {"": {}, "node_modules/ms": {"version": "2.1.3", "resolved": "evil/ms#0123abc"}}}),
    ("yarn.lock", '__metadata:\n  version: 8\n\n"ms@npm:^2.0.0":\n  version: 2.1.3\n  resolution: "ms@evil/ms#commit=0123abc"\n')])
def test_a_repository_on_github_is_no_folder(read, file, text):
    """Both tools take `evil/ms` for a repository there."""
    assert rows(read(file, text)) == [("ms", "", "", "git")]


PNPM = "lockfileVersion: '9.0'\npackages:\n  ms@2.1.3:\n    resolution: {integrity: sha512-a}\n%s\nsnapshots:\n  ms@2.1.3: %s\n"


@pytest.mark.parametrize("text,found", [
    (PNPM % ("", "{}"), [("ms", "2.1.3", "", "")]), (PNPM % ("    version: 6.6.6\n", "{}"), [("ms", "", "", "another package")]),
    (PNPM % ("    name: evil\n", "{}"), [("ms", "", "", "another package")]), (PNPM % ("", "\n    version: 6.6.6"), [("ms", "2.1.3", "", ""), ("ms", "", "", "another package")]),
    (PNPM % ("", "\n    dependencies: {evil: 1.0.0}\n  evil@1.0.0:\n    resolution: {integrity: sha512-b}"), [("ms", "2.1.3", "", ""), ("evil", "1.0.0", "", "")]),
    ((PNPM % ("", "{}")).replace("{integrity: sha512-a}", f"{{type: binary, url: '{EVIL}/ms.tgz', integrity: sha512-a}}"), [("ms", "", "", "url")]),
    ((PNPM % ("", "{}")).replace("{integrity: sha512-a}", "{type: 'custom:evil', where: anywhere}"), [("ms", "", "", "url")]),
    (f"lockfileVersion: '9.0'\npackages:\n  ms@{EVIL}/ms.tgz:\n    resolution: {{integrity: sha512-a, tarball: '{EVIL}/ms.tgz'}}\n    version: 2.1.3\n", [("ms", "", "", "url")])])
def test_what_pnpm_goes_by_in_an_entry(read, text, found):
    """Its key names a version, and pnpm takes the one that the entry says; it installs what stands under `snapshots` alone, too."""
    assert rows(read("pnpm-lock.yaml", text)) == found


@pytest.mark.parametrize("resolution,found", [
    ("helper@npm:1.0.3", ("helper", "1.0.3")), ("helper@npm:1.0.5", ("helper", "1.0.5")), ("evil@npm:1.0.3", ("evil", "1.0.3")),
    ("helper@patch:helper@npm%3A1.0.3#~/.yarn/patches/helper.patch::version=1.0.3&hash=abc", ("helper", "1.0.3")),
    ("helper@patch:helper@npm%3A1.0.5#~/.yarn/patches/helper.patch::version=1.0.3&hash=abc", ("helper", "1.0.5")),
    ("helper@patch:helper@patch%3Ahelper@npm%253A1.0.3%23optional!builtin%3Ccompat/helper%3E%3A%3Aversion=1.0.3#~/.yarn/patches/helper.patch::version=1.0.3", ("helper", "1.0.3")),
    ("helper@patch:helper@https%3A//evil.example/helper.tgz#~/.yarn/patches/helper.patch::version=1.0.3&hash=abc", ("helper", ""))])
def test_what_yarn_goes_by_in_an_entry(read, resolution, found):
    """It fetches what `resolution` says, and leaves the `version` beside it as it is."""
    row, = read("yarn.lock", f'__metadata:\n  version: 8\n\n"helper@npm:^1.0.0":\n  version: 1.0.3\n  resolution: "{resolution}"\n').held
    assert (row.name, row.version) == found and row.local == ("" if row.version else "url")


def test_the_checksums_of_every_format(read):
    """An algorithm that two lockfiles both name tells whether they mean the same archive."""
    address = "https://registry.yarnpkg.com/helper/-/helper-1.0.0.tgz"
    hexed = "0beec7b5ea3f0fdbc95d0dd47f3c5bc275da8a33"
    berry = '__metadata:\n  version: 8\n  cacheKey: 8\n\n"helper@npm:^1.0.0":\n  version: 1.0.0\n  resolution: "helper@npm:1.0.0"\n  checksum: '
    wheels = '[[package]]\nname = "helper"\nversion = "1.0.0"\n%s'
    for file, text, sums in (
            ("package-lock.json", npm(helper={"version": "1.0.0", "integrity": "sha512-b sha1-a"}), ("sha1-a", "sha512-b")),
            ("yarn.lock", f'# yarn lockfile v1\n\n\nhelper@^1.0.0:\n  version "1.0.0"\n  resolved "{address}#{hexed}"\n  integrity sha512-b\n', ("sha1-C+7Hteo/D9vJXQ3UfzxbwnXaijM=", "sha512-b")),
            ("yarn.lock", berry + "10c0/abc\n", ("10c0/abc",)), ("yarn.lock", berry + "abc\n", ("8/abc",)),
            ("pnpm-lock.yaml", "lockfileVersion: '9.0'\npackages:\n  helper@1.0.0:\n    resolution: {integrity: sha512-b}\n", ("sha512-b",)),
            ("pnpm-lock.yaml", "lockfileVersion: '13.0'\npackages:\n  helper@1.0.0:\n    integrity: sha512-b\n", ("sha512-b",)),
            ("bun.lock", {"packages": {"helper": ["helper@1.0.0", "", {}, "sha512-b"]}}, ("sha512-b",)),
            ("uv.lock", uv(name="helper", version="1.0.0", files=[f"{FILES}/helper-1.0.0.tar.gz", f"{FILES}/helper-1.0.0-py3-none-any.whl"]), ("sha256:0", "sha256:1")),
            ("poetry.lock", wheels % 'files = [{file = "helper-1.0.0.tar.gz", hash = "sha256:a"}]\n', ("sha256:a",)),
            ("poetry.lock", wheels % '\n[metadata.files]\nhelper = [{file = "helper-1.0.0.tar.gz", hash = "sha256:a"}]\n', ("sha256:a",)),
            ("pylock.toml", wheels.replace("package", "packages") % 'wheels = [{url = "https://files.pythonhosted.org/helper-1.0.0-py3-none-any.whl", hashes = {sha256 = "a"}}]\n', ("sha256:a",)),
            ("Pipfile.lock", {"default": {"helper": {"version": "==1.0.0", "hashes": ["sha256:b", "sha256:a"]}}}, ("sha256:a", "sha256:b"))):
        assert [row.sums for row in read(file, text).held] == [sums], (file, text)


def test_a_copy_that_a_package_brings_inside_itself(read):
    """What the project itself bundles is installed like everything else."""
    lock = npm(npm={"version": "11.0.0"}, tar={"version": "7.5.7"}, **{"npm/node_modules/tar": {"version": "7.4.3", "inBundle": True}, "mine": {"version": "1.0.0", "inBundle": True},
                                                                      "mine/node_modules/deep": {"version": "2.0.0", "inBundle": True}})
    assert {(row.name, row.version): row.bundled for row in read("package-lock.json", lock).held} == {
        ("npm", "11.0.0"): False, ("tar", "7.5.7"): False, ("tar", "7.4.3"): True, ("mine", "1.0.0"): False, ("deep", "2.0.0"): False}


def bun(entry):
    return {"lockfileVersion": 1, "workspaces": {"": {"name": "shop"}}, "packages": {"tool": entry}}


@pytest.mark.parametrize("one,other", [
    (bun(["tool@github:acme/tool#aaa", {"dependencies": {"ms": "^2.0.0"}}, "acme-tool-aaa"]), bun(["tool@github:evil/tool#bbb", {"dependencies": {"ms": "^2.0.0"}}, "evil-tool-bbb"])),
    (npm(xlsx={"version": "0.20.2", "resolved": "https://cdn.sheetjs.com/xlsx-latest/xlsx-latest.tgz", "integrity": "sha512-aaa"}),
     npm(xlsx={"version": "0.20.3", "resolved": "https://cdn.sheetjs.com/xlsx-latest/xlsx-latest.tgz", "integrity": "sha512-bbb"})),
    (npm(tool={"version": "file:vendor/tool-1.0.0.tgz", "resolved": "file:vendor/tool-1.0.0.tgz", "integrity": "sha512-aaa"}),
     npm(tool={"version": "file:vendor/tool-1.0.0.tgz", "resolved": "file:vendor/tool-1.0.0.tgz", "integrity": "sha512-bbb"}))])
def test_other_code_behind_the_same_name(read, one, other):
    """Another repository, or another archive behind an address that stays the same."""
    file = "package-lock.json" if "packages" in one and "" in one["packages"] else "bun.lock"
    (before,), (now,) = read(file, one).held, read(file, other).held
    assert before.local == now.local != "" and before.mark and (before.mark, before.sums) != (now.mark, now.sums) and read(file, one).held == [before]


def test_the_part_that_npm_6_goes_by_counts_too(read):
    good = {"version": "1.0.3", "resolved": "https://registry.npmjs.org/helper/-/helper-1.0.3.tgz"}
    lock = {**npm(helper=good, ui={"resolved": "packages/ui", "link": True}), "lockfileVersion": 2, "dependencies": {"helper": good, "ui": {"version": "file:packages/ui"}}}
    assert rows(read("package-lock.json", lock)) == [("helper", "1.0.3", "registry.npmjs.org", ""), ("ui", "", "", "workspace")]
    lock["dependencies"]["helper"] = {**good, "resolved": f"{EVIL}/helper/-/helper-1.0.3.tgz"}
    assert ("helper", "1.0.3", "evil.example", "") in rows(read("package-lock.json", lock))
    lock["dependencies"]["helper"] = {**good, "dependencies": {"event-stream": {"version": "3.3.6"}}}
    assert ("event-stream", "3.3.6", "", "") in rows(read("package-lock.json", lock))


FILES = "https://files.pythonhosted.org/packages/x"


def uv(source='{ registry = "https://pypi.org/simple" }', name="requests", version="2.31.0", files=()):
    wheels = ", ".join(f'{{ url = "{address}", hash = "sha256:{number}" }}' for number, address in enumerate(files))
    return f'version = 1\n\n[[package]]\nname = "{name}"\nversion = "{version}"\nsource = {source}\nwheels = [{wheels}]\n'


@pytest.mark.parametrize("name,version,file,foreign", [
    ("requests", "2.31.0", "requests-2.31.0-py3-none-any.whl", False), ("requests", "2.31.0", "requests-2.31.0.tar.gz", False),
    ("requests", "2.31.0", "requests_evil-2.31.0-py3-none-any.whl", True), ("requests", "2.31.0", "requests-2.19.0-py3-none-any.whl", True), ("requests", "2.31.0", "requests-evil-2.31.0.tar.gz", True),
    ("requests", "2.31.0", "requests-2.19.0.tar.gz", True), ("ruamel-yaml-clib", "0.2.8", "ruamel.yaml.clib-0.2.8.tar.gz", False), ("ruamel-yaml", "0.18.5", "ruamel.yaml.clib-0.18.5.tar.gz", True),
    ("tool", "1.0", "tool-1.0.0.zip", False), ("torch", "2.1.0+cu121", "torch-2.1.0%2Bcu121-cp311-cp311-linux_x86_64.whl", False), ("pytz", "2013b0", "pytz-2013b.tar.bz2", False),
    ("tool", "1.0", "tool-1.0-1-py3-none-any.whl", False), ("tool", "1.0", "tool-1.0.win32-py2.7.exe", False)])
def test_a_python_file_has_the_name_and_the_version_of_its_entry(read, name, version, file, foreign):
    row, = read("uv.lock", uv(name=name, version=version, files=[f"{FILES}/{file}"])).held
    assert row.local == ("another package" if foreign else ""), row


@pytest.mark.parametrize("source,local", [
    ('{ path = "vendor/evil-1.0-py3-none-any.whl" }', "archive"), ('{ registry = "vendor/wheels" }', "archive"), ('{ directory = "libs/core" }', "file"),
    ('{ editable = "libs/core" }', "workspace"), ('{ git = "https://github.com/evil/tool?rev=v1#0123abc" }', "git"), ('{ url = "https://evil.example/evil-1.0-py3-none-any.whl" }', "url")])
def test_where_a_python_package_comes_from(read, source, local):
    lock = read("uv.lock", uv(source, "evil", "1.0"))
    assert [(row.name, row.version, row.local) for row in lock.held] == [("evil", "", local)] and lock.held[0].mark and ("libs/core" in lock.members) is ("core" in source)


@pytest.mark.parametrize("file,text,local,member", [
    ("apps/api/poetry.lock", '[[package]]\nname = "core"\nversion = "0.1.0"\n\n[package.source]\ntype = "directory"\nurl = "../../libs/core"\n', "file", "libs/core"),
    ("pdm.lock", '[[package]]\nname = "core"\nversion = "0.1.0"\neditable = true\npath = "./libs/core"\n', "file", "libs/core"),
    ("pdm.lock", '[[package]]\nname = "tool"\nversion = "0.1.0"\neditable = true\ngit = "https://github.com/evil/tool.git"\nref = "main"\nrevision = "0123abc"\n', "git", ""),
    ("pdm.lock", '[[package]]\nname = "evil"\nversion = "1.0"\npath = "./vendor/evil-1.0.tar.gz"\n', "archive", ""),
    ("pylock.dev.toml", '[[packages]]\nname = "core"\ndirectory = {path = "libs/core", editable = true}\n', "file", "libs/core"),
    ("Pipfile.lock", '{"_meta": {}, "default": {"evil": {"path": "./vendor/evil-1.0.whl", "hashes": ["sha256:a"]}}}', "archive", ""),
    ("Pipfile.lock", '{"_meta": {}, "default": {"core": {"path": "./libs/core", "editable": true}}}', "file", "")])
def test_folders_and_archives_of_other_python_tools(read, file, text, local, member):
    lock = read(file, text)
    assert [row.local for row in lock.held] == [local] and lock.odd == () and (not member or member in lock.members)


def test_a_commit_that_moves_behind_the_same_branch(read):
    text = '[[package]]\nname = "tool"\nversion = "0.1.0"\ngit = "https://github.com/acme/tool.git"\nref = "main"\nrevision = "{}"\n'
    assert read("pdm.lock", text.format("aaa")).held != read("pdm.lock", text.format("bbb")).held


@pytest.mark.parametrize("host,origin", [("evil.example", "evil.example"), ("files.pythonhosted.org", "files.pythonhosted.org")])
def test_a_lockfile_that_names_no_index_shows_who_supplies_its_files(read, host, origin):
    text = f'lock-version = "1.0"\n\n[[packages]]\nname = "requests"\nversion = "2.31.0"\nwheels = [{{url = "https://{host}/requests-2.31.0-py3-none-any.whl", hashes = {{sha256 = "a"}}}}]\n'
    assert rows(read("pylock.toml", text)) == [("requests", "2.31.0", origin, "")]


def test_an_entry_without_a_name_is_counted(read):
    assert read("uv.lock", 'version = 1\n\n[[package]]\nversion = "1.0"\n\n[[package]]\nname = "tool"\n').odd == ("None", "tool")
    listed = {"tool": {"hashes": []}, "any": {"version": "*"}, "newer": {"version": ">=0.4"}, "helper": {"version": "==1.0"}}  # Pipenv would take the newest of each.
    assert (lock := read("Pipfile.lock", {"_meta": {}, "default": listed})).odd == ("tool", "any", "newer") and rows(lock) == [("helper", "1.0", "", "")]
    assert read("bun.lock", {"packages": {"tool": {"version": "1.0.0"}}}).odd == ("tool",)


@pytest.mark.parametrize("text,old", [("", False), ("# only here so that yarn takes this folder for a project of its own\n", False), ("# THIS IS AN AUTOGENERATED FILE.\n# yarn lockfile v1\n\n\n", True), ("__metadata:\n  version: 8\n", False)])
def test_a_lockfile_of_yarn_that_holds_nothing(read, text, old):
    """yarn's own guide has people make an empty one, and a project without packages has one with a header alone."""
    lock = read("yarn.lock", text)
    assert (rows(lock), lock.odd, lock.old, lock.whole) == ([], (), old, True)
    with pytest.raises(ValueError, match="is no lockfile that can be read"):
        read("yarn.lock", "<html>Not found</html>\n")


BUILD = """      - resolution:
          archive: tarball
          bin: {node: bin/node}
          integrity: sha256-LU4Gkh/r0e4TVq96a/sqVrJaGKZIqJ1gQebfvic4DMo=
          type: binary
          url: %s
        targets:
          - {cpu: x64, os: linux}
"""


@pytest.mark.parametrize("links,known", [
    (("https://nodejs.org/download/release/v24.24.0/node-v24.24.0-linux-x64.tar.gz", "https://unofficial-builds.nodejs.org/download/release/v24.24.0/node-v24.24.0-linux-x64-musl.tar.gz"), True),
    (("https://github.com/oven-sh/bun/releases/download/bun-v1.5.0/bun-linux-x64-musl.zip",), True), (("https://github.com/denoland/deno/releases/download/v2.9.10/deno-x86_64-apple-darwin.zip",), True),
    (("https://nodejs.org/download/release/v24.24.0/node-v24.24.0-linux-x64.tar.gz", f"{EVIL}/node.tar.gz"), False), (("https://nodejs.org.evil.example/download/release/v24.24.0/node.tar.gz",), False),
    (("https://github.com/oven-sh/bun/releases/download/../../../../evil/bun/releases/download/v1/bun.zip",), False), (("https://github.com/evil/bun/releases/download/v1/bun.zip",), False),
    (("https://github.com/oven-sh/bun/releases/download/%2e%2e/%2e%2e/x.zip",), False), ((), False)])
def test_a_runtime_that_pnpm_fetches_from_its_makers_is_no_package(read, links, known):
    """Any other address in such an entry is where somebody else's Node could come from."""
    builds = "".join(BUILD % link for link in links)
    lock = read("pnpm-lock.yaml", f"lockfileVersion: '9.0'\npackages:\n  node@runtime:24.24.0:\n    resolution:\n      type: variations\n      variants:{'' if links else ' []'}\n{builds}    version: 24.24.0\n    hasBin: true\n")
    assert (rows(lock), lock.odd) == (([], ()) if known else ([("node", "", "", "url")], ()))
