"""What settings files and variables of npm, pnpm, yarn, bun, pip, uv, Poetry, PDM and Pipenv say about the registries that these tools ask.

A file is read here, never through its tool: `yarn config` runs a file that the project names. One that cannot be read, or that this
process may not even look for, is LOST: whatever it could say is open.
"""

from __future__ import annotations

import configparser
import os
import posixpath
import re
import stat
import tomllib
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from ..core import storage as _storage
from . import package_files as _files
from . import package_locks as _locks
from . import package_projects as _projects
from . import package_rows as _rows
from . import package_yaml as _yaml
from . import python_manifests as _python

DEFAULT, EXTRA, NAMED, LOST = "", "extra", "named ", "lost"
MIRROR = "mirror"  # It takes PyPI's place, and the lockfile goes on to say that PyPI supplied everything.
ALL = "scope"  # npm's `scope`: names without a registry of their own go to that of this scope.
ELSEWHERE = "elsewhere"  # npm's `globalconfig` and `prefix`: where its settings for the whole machine stand.
UNREAD = "unread"
LARGEST = 1024 * 1024
NOBODY: frozenset[str] = frozenset()


class Setting(NamedTuple):
    """One line of a settings file, or of the environment."""

    ecosystem: str
    key: str  # DEFAULT, EXTRA, MIRROR, LOST, an npm scope such as `@acme`, or NAMED and the name of an index.
    host: str  # UNREAD where the address could not be read.
    where: str
    tools: frozenset[str] = NOBODY  # The package managers that go by this line whatever a farther file says.
    folder: str | None = None  # Of the project, where the line stands in one.
    place: str = ""  # A sign of the address, as in the rows of a lockfile.


class Line(NamedTuple):
    """The same as its file has it, with the address, which may hold a password."""

    ecosystem: str
    key: str
    address: object
    tools: frozenset[str] = NOBODY


Lines = Iterator[Line]
Reader = tuple[str, Callable[[str], Lines]]  # The ecosystem that is open where the file cannot be read, and what reads its text.


def filled(text: str, env: Mapping[str, str]) -> str | None:
    """A text with its variables filled in; None where one is not set."""
    missing = False

    def fill(match: re.Match[str]) -> str:
        nonlocal missing
        value = env.get(match[1]) or match[2]
        missing |= value is None
        return value or ""

    found = re.sub(r"\$\{(\w+)(?::?-([^}]*))?\??\}", fill, text)
    return None if missing or "$" in found else found


def _stands(address: object, env: Mapping[str, str]) -> tuple[str, str]:
    """The host of an address, with its variables filled in, and a sign of the place there; UNREAD where no host can be told. A password may well be such a variable."""
    said = re.sub(r"(?<=//)[^/?#\\@]*@", "", address.strip().strip("\"'")) if isinstance(address, str) else ""
    text = filled(said, env) or ""
    text = text if "//" in text else f"//{text}"
    try:
        host = urlsplit(text).hostname if "\\" not in text else None  # Every tool ends the host there, and Python does not.
        return (host, _rows.place(text)) if host else (UNREAD, _rows.mark(said))
    except ValueError:
        return UNREAD, _rows.mark(said)


# npm's own files. bun lets them overrule its bunfig.toml, and yarn 1 its .yarnrc, so a public registry in one of those two settles nothing.
NPMRC, PNPM, YARN = frozenset({"npm", "pnpm", "yarn 1", "bun", "rush"}), frozenset({"pnpm"}), frozenset({"yarn"})
UV, PDM = frozenset({"uv"}), frozenset({"pdm"})


def _npmrc(text: str, tools: frozenset[str] = NPMRC) -> Lines:
    for line in text.splitlines():
        key, equals, value = line.strip().partition("=")
        key = key.strip().strip("\"'")
        if not equals or key.startswith(("#", ";")):
            continue
        if key == "registry" or re.fullmatch(r"@[^:]+:registry", key):
            yield Line("npm", key.removesuffix("registry").rstrip(":"), value, tools)
        elif key in ("scope", "globalconfig", "prefix"):
            yield Line("npm", ALL if key == "scope" else ELSEWHERE, value.strip().strip("\"'") + "/etc/npmrc" * (key == "prefix"))


def _pnpmrc(text: str) -> Lines:
    return _npmrc(text, PNPM)


def _yarnrc(text: str) -> Lines:
    for match in re.finditer(r'(?m)^\s*"?((?:@[^:"\s]+:)?registry)"?\s+(.+)$', text):
        yield Line("npm", match[1].removesuffix("registry").rstrip(":"), match[2])


def _yarnrc_yml(text: str) -> Lines:
    data = _yaml.load(text)
    if "npmRegistryServer" in data:
        yield Line("npm", DEFAULT, data["npmRegistryServer"], YARN)
    for scope, entry in (data.get("npmScopes") or {}).items():
        if isinstance(entry, dict) and "npmRegistryServer" in entry:
            yield Line("npm", "@" + scope.removeprefix("@"), entry["npmRegistryServer"], YARN)


def _pnpm(text: str) -> Lines:
    data = _yaml.load(text)
    if "registry" in data:
        yield Line("npm", DEFAULT, data["registry"], PNPM)
    if "npmrcAuthFile" in data:
        yield Line("npm", ELSEWHERE, data["npmrcAuthFile"])
    for key, value in (data.get("registries") or {}).items():
        if not isinstance(value, dict):
            yield Line("npm", DEFAULT if key == "default" else key, value, PNPM)
            continue
        scopes = value.get("scopes") or []
        for scope in scopes if isinstance(scopes, list) else [scopes]:
            yield Line("npm", DEFAULT if scope == "@" else "@" + str(scope).removeprefix("@"), key, PNPM)
        for name in value.get("packages") or []:
            yield Line("npm", str(name).partition("/")[0] if str(name).startswith("@") else DEFAULT, key)


def _bunfig(text: str) -> Lines:
    install = tomllib.loads(text).get("install") or {}
    entries = [(DEFAULT, install["registry"])] if "registry" in install else []
    for key, value in [*entries, *(("@" + scope.removeprefix("@"), entry) for scope, entry in (install.get("scopes") or {}).items())]:
        yield Line("npm", key, value.get("url") if isinstance(value, dict) else value)


def _pip(text: str) -> Lines:
    parser = configparser.RawConfigParser(strict=False)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise ValueError(type(exc).__name__) from None
    for section in parser.sections():
        for key, value in parser.items(section):
            yield from _pip_setting(key, value)


def _pip_setting(key: str, value: str) -> Lines:
    key = key.lower().replace("_", "-")
    if key in ("index-url", "pypi-url"):
        yield Line("pypi", DEFAULT, value)
    elif key in ("extra-index-url", "find-links"):
        for address in value.split():
            yield Line("pypi", EXTRA, address)
    elif key == "no-index" and value.strip().lower() not in ("0", "false", "no", "off"):
        yield Line("pypi", DEFAULT, None)


def _uv(table: dict[str, Any], tools: frozenset[str] = UV) -> Lines:
    if table.get("no-index") is True:
        yield Line("pypi", DEFAULT, None)
    for index in table.get("index") or []:
        if index.get("name"):
            yield Line("pypi", NAMED + index["name"], index.get("url"))
        if index.get("explicit") is not True:
            yield Line("pypi", DEFAULT if index.get("default") is True else EXTRA, index.get("url"), tools)
    if "index-url" in table:
        yield Line("pypi", DEFAULT, table["index-url"], tools)
    for address in [*(table.get("extra-index-url") or []), *(table.get("find-links") or [])]:
        yield Line("pypi", EXTRA, address)
    if "pip" in table:  # For `uv pip` alone.
        yield from _uv(table["pip"], NOBODY)


def _sources(listed: object) -> Iterator[tuple[str, object, str]]:
    """The name, the address and the priority of each source of Poetry's, PDM's or Pipenv's. PyPI needs no address."""
    for source in listed if isinstance(listed, list) else ():
        if isinstance(source, dict):
            name = source.get("name", "")
            yield name, source.get("url", "https://pypi.org/simple" if name.lower() == "pypi" else None), source.get("priority", "primary")


def _poetry_sources(listed: object) -> Lines:
    """A `primary` source, which is what one without a priority is, takes PyPI's place, unless PyPI is listed as well."""
    sources = [(name, address, priority, _stands(address, {})[0] in _rows.PUBLIC["pypi"]) for name, address, priority in _sources(listed)]
    listed_too = any(public and priority != "explicit" for _, _, priority, public in sources)
    for name, address, priority, public in sources:
        yield Line("pypi", NAMED + name, address)
        if priority != "explicit" and not public:
            yield Line("pypi", DEFAULT if priority in ("primary", "default") and not listed_too else EXTRA, address)


def _pdm_sources(listed: object, first: str = "pypi", tools: frozenset[str] = PDM) -> Lines:
    """Only the source that has the name of the `first` takes PyPI's place."""
    for name, address, _ in _sources(listed):
        yield Line("pypi", NAMED + name, address)
        yield Line("pypi", DEFAULT if name == first else EXTRA, address, tools)


def _pdm(text: str) -> Lines:
    """PDM's own settings: `[pypi] url` stands for PyPI, and a table inside it is one more index."""
    table = tomllib.loads(text).get("pypi") or {}
    if "url" in table:
        yield Line("pypi", DEFAULT, table["url"], PDM)
    for name, index in table.items():
        if isinstance(index, dict):
            yield Line("pypi", DEFAULT if name == "pypi" else EXTRA, index.get("url"), PDM)


def _poetry(text: str) -> Lines:
    """The one setting of Poetry's that names an index, of a plugin that puts a mirror in PyPI's place."""
    mirror = ((tomllib.loads(text).get("plugins") or {}).get("pypi_mirror") or {}).get("url")
    if mirror:
        yield Line("pypi", MIRROR, mirror)


def _pyproject(text: str) -> Lines:
    tool = tomllib.loads(text).get("tool") or {}
    yield from _uv(tool.get("uv") or {})
    yield from _poetry_sources((tool.get("poetry") or {}).get("source"))
    yield from _pdm_sources((tool.get("pdm") or {}).get("source"))
    yield from _pdm_sources((tool.get("rye") or {}).get("sources"), "default", NOBODY)
    yield from _hatch(tool.get("hatch") or {})


def _hatch(table: dict[str, Any]) -> Lines:
    """The variables that Hatch sets in its environments, for whichever tool installs there."""
    for environment_of_hatch in (table.get("envs") or {}).values():
        for name, value in (environment_of_hatch.get("env-vars") or {}).items():
            yield from (line._replace(tools=NOBODY) for line in _variable(name, value))


def _hatch_toml(text: str) -> Lines:
    yield from _hatch(tomllib.loads(text))


def _requirements(text: str) -> Lines:
    """The lines with options, and the command in the first lines with which pip-compile wrote the file: it may leave the index out below."""
    written = [found for line in re.findall(r"(?m)^#.*", text) for found in re.findall(r"\s--((?:extra-)?index-url|find-links)[= ](\S+)", line)]
    for key, value in [*_python.requirements("", text).settings, *written]:
        yield from _pip_setting(key, value)


def _uv_toml(text: str) -> Lines:
    yield from _uv(tomllib.loads(text))


def _pipfile(text: str) -> Lines:
    """Pipenv takes everything from the first source, unless a package names another one."""
    for index, (name, address, _) in enumerate(_sources(tomllib.loads(text).get("source"))):
        yield Line("pypi", NAMED + name, address)
        yield Line("pypi", EXTRA if index else DEFAULT, address)


NPM_FILE, PNPM_RC, PNPM_FILE, YARN_1, YARN_FILE, BUN_FILE = (("npm", reader) for reader in (_npmrc, _pnpmrc, _pnpm, _yarnrc, _yarnrc_yml, _bunfig))
PIP_FILE, UV_FILE, PDM_FILE, POETRY_FILE = (("pypi", reader) for reader in (_pip, _uv_toml, _pdm, _poetry))
# In a folder of the project or in one above it.
FILES: dict[str, Reader] = {
    ".npmrc": NPM_FILE, ".yarnrc": YARN_1, ".yarnrc.yml": YARN_FILE, "pnpm-workspace.yaml": PNPM_FILE, "bunfig.toml": BUN_FILE, ".bunfig.toml": BUN_FILE,
    **{f"{folder}{name}": PIP_FILE for folder in ("", ".venv/", "venv/") for name in ("pip.conf", "pip.ini")},
    "uv.toml": UV_FILE, "pdm.toml": PDM_FILE, "poetry.toml": POETRY_FILE, "pyproject.toml": ("pypi", _pyproject), "Pipfile": ("pypi", _pipfile),
    "hatch.toml": ("pypi", _hatch_toml)}
# In the home folder. Those below `.config` also stand in $XDG_CONFIG_HOME.
HOME: dict[str, Reader] = {
    ".npmrc": NPM_FILE, ".config/.npmrc": NPM_FILE, ".yarnrc": YARN_1, ".yarnrc.yml": YARN_FILE, ".yarn/config": YARN_1, ".config/yarn/config": YARN_1,
    ".bunfig.toml": BUN_FILE, ".config/.bunfig.toml": BUN_FILE,
    **{f"{folder}/{name}": reader for folder in (".config/pnpm", "Library/Preferences/pnpm", "AppData/Local/pnpm/config")
       for name, reader in (("rc", PNPM_RC), ("auth.ini", PNPM_RC), ("config.yaml", PNPM_FILE))},
    ".pip/pip.conf": PIP_FILE, ".config/pip/pip.conf": PIP_FILE, "Library/Application Support/pip/pip.conf": PIP_FILE, "pip/pip.ini": PIP_FILE, ".config/uv/uv.toml": UV_FILE,
    ".config/pdm/config.toml": PDM_FILE, "Library/Application Support/pdm/config.toml": PDM_FILE, "AppData/Local/pdm/pdm/config.toml": PDM_FILE,
    ".config/pypoetry/config.toml": POETRY_FILE, "Library/Application Support/pypoetry/config.toml": POETRY_FILE}
# Variables that name such a file.
NAMING: dict[str, Reader] = {
    **{f"{tool}_config_{name}": NPM_FILE for tool in ("npm", "pnpm") for name in ("userconfig", "globalconfig", "npmrc_auth_file")},
    "pip_config_file": PIP_FILE, "uv_config_file": UV_FILE, "pdm_config_file": PDM_FILE}
# For everybody on this machine, by how these files are called.
MACHINE = {"npmrc": NPM_FILE, "yarnrc": YARN_1, "yarn/config": YARN_1, "uv.toml": UV_FILE, "pdm/config.toml": PDM_FILE, "pypoetry/config.toml": POETRY_FILE, "pip.conf": PIP_FILE, "pip.ini": PIP_FILE}
# Variables that hold an address, or several.
VARIABLES = {
    "bun_config_registry": ("npm", DEFAULT, frozenset({"bun"})), "yarn_npm_registry_server": ("npm", DEFAULT, YARN), "yarn_registry": ("npm", DEFAULT, NOBODY),
    "uv_index_url": ("pypi", DEFAULT, UV), "uv_default_index": ("pypi", DEFAULT, UV), "uv_extra_index_url": ("pypi", EXTRA, UV), "uv_index": ("pypi", EXTRA, UV),
    "uv_find_links": ("pypi", EXTRA, UV), "pdm_pypi_url": ("pypi", DEFAULT, PDM), "pipenv_pypi_mirror": ("pypi", MIRROR, NOBODY),
    "poetry_pypi_mirror_url": ("pypi", MIRROR, NOBODY), "poetry_plugins_pypi_mirror_url": ("pypi", MIRROR, NOBODY)}


def _variable(variable: str, value: object) -> Lines:
    """What a variable such as `npm_config_registry` or `UV_DEFAULT_INDEX` says. pnpm 11 no longer reads npm's, and older ones not its own."""
    name = variable.lower()
    if not value or not isinstance(value, str):
        return
    if match := re.fullmatch(r"(p?)npm_config_((?:@.+:)?registry|scope)", name):
        yield Line("npm", ALL if match[2] == "scope" else match[2].removesuffix("registry").rstrip(":"), value, NOBODY if match[1] else NPMRC - PNPM)
    elif name in VARIABLES:
        ecosystem, key, tools = VARIABLES[name]
        for address in value.split():
            yield Line(ecosystem, key, re.sub(r"^[\w-]+=(?=\w+:)", "", address), tools)
    elif name.startswith("pip_"):
        yield from _pip_setting(name[4:], value)
    elif name == "uv_no_index" and value.lower() not in ("0", "false"):
        yield Line("pypi", DEFAULT, None)


def _setting(line: Line, env: Mapping[str, str], where: str, folder: str | None = None) -> Setting:
    """One line, with the variables in it filled in. A scope whose name hangs on a variable that is not set could be any."""
    key = filled(line.key, env) if line.key.startswith("@") else line.key
    if key is None or not isinstance(key, str):
        return Setting(line.ecosystem, LOST, UNREAD, where)
    host, place = (filled(str(line.address), env) or UNREAD, "") if key in (ALL, ELSEWHERE) else _stands(line.address, env)
    return Setting(line.ecosystem, key, host, where, line.tools, folder, place)


def _said(data: bytes, shown: str, kind: Reader, env: Mapping[str, str], folder: str | None) -> list[Setting]:
    ecosystem, reader = kind
    try:
        return [_setting(line, env, shown, folder) for line in reader(_locks.decoded(data))]
    except (ValueError, AttributeError, TypeError, RecursionError):
        return [Setting(ecosystem, LOST, UNREAD, shown, folder=folder)]


def read_file(path: Path, shown: str, kind: Reader, env: Mapping[str, str], folder: str | None = None) -> list[Setting]:
    """The settings of one file, none where no file is. `folder` is that of the project which it stands in, or None outside of one."""
    try:
        if str(path) == os.devnull or not os.path.lexists(_storage.looked_up(path)):
            return []
        if folder is None:  # Many keep their own settings behind a link; inside a project a link could lead anywhere.
            about = path.stat()
            if not (stat.S_ISREG(about.st_mode) or stat.S_ISDIR(about.st_mode)) or about.st_size > LARGEST:
                raise ValueError("is no file, or too large")
            data = path.read_bytes()
        else:
            data = _storage.read_no_follow(str(path), LARGEST)
    except (FileNotFoundError, IsADirectoryError):
        return []  # A link that leads nowhere, or a folder of that name: the tools pass over both.
    except (OSError, ValueError):
        return [Setting(kind[0], LOST, UNREAD, shown, folder=folder)]
    return _said(data, shown, kind, env, folder)


def reader(file: str) -> Reader | None:
    """What reads a file, by its name alone."""
    name = posixpath.basename(file)
    return FILES.get(name) or (("pypi", _requirements) if name not in _files.MANIFESTS and _files.manifest(file) else None)


def of_file(project: _projects.Project, file: str, env: Mapping[str, str] | None = None, kind: Reader | None = None) -> list[Setting]:
    """What one file says about registries, as the project or its commit has it. Without `env`, no variable is filled in; nothing where there is no such file."""
    kind = kind or (("pypi", _requirements) if file in project.requirements else FILES.get(posixpath.basename(file)))
    if kind is None:
        return []
    try:
        data = project.data(file, LARGEST)
    except (OSError, ValueError):
        lost = not project.commit and _files.there(project.root / file)
        return [Setting(kind[0], LOST, UNREAD, file)] if lost else []
    return _said(data, file, kind, env or {}, posixpath.dirname(file))


def environment(env: Mapping[str, str]) -> list[Setting]:
    """What the variables of this shell say."""
    return [_setting(line, env, variable) for variable, value in env.items() for line in _variable(variable, value)]


def of_the_project(project: _projects.Project, env: Mapping[str, str]) -> list[Setting]:
    """What the files of the project say, each line with the folder that it stands in. A file that Git does not know is the same for every commit."""
    def lines(file: str, kind: Reader) -> list[Setting]:
        if project.commit and (file in names or file in project.changed):
            return of_file(project, file, env) if file in names else []
        return read_file(project.root / file, file, kind, env, posixpath.dirname(file))

    found, names = [], {*project.files.names, *project.requirements}
    others = {posixpath.dirname(file) for file in project.files.names if posixpath.basename(file) in FILES and not _files.of_others(file)}  # Such as one beside a Dockerfile.
    for folder in sorted({above for inside in project.folders for above in _projects.above(inside)} | others):
        for name, kind in FILES.items():
            found += lines(posixpath.join(folder, name), kind)
    for file in project.requirements:
        found += lines(file, ("pypi", _requirements))
    found += [Setting("pypi", EXTRA, UNREAD, file) for file in project.remote]
    return found + [Setting(ecosystem, LOST, UNREAD, file) for ecosystem, file in project.lost]
