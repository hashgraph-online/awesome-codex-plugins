"""Where settings about registries stand outside a project: above it, in the user's own files, beside npm and Python, on the machine.

Which of these files comes first differs from tool to tool and from release to release. So all of them are read, and none is ranked.
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import NamedTuple

from . import package_projects as _projects
from . import package_rows as _rows
from . import package_settings as _settings
from .package_settings import NPM_FILE, PIP_FILE, UNREAD, Reader, Setting

# Below the home folder, where version managers keep each Node and each Python. The `npm` that a shell finds may only be a small program that picks one.
NODES = (".nvm/versions/node/*", ".asdf/installs/nodejs/*", ".local/share/mise/installs/node/*", ".volta/tools/image/node/*", ".nodenv/versions/*", ".fnm/node-versions/*/installation",
         ".local/share/fnm/node-versions/*/installation", "Library/Application Support/fnm/node-versions/*/installation")
PYTHONS = (".pyenv/versions/*", ".asdf/installs/python/*", ".local/share/mise/installs/python/*")
Found = Iterator[tuple[Path, str, Reader]]  # A file, what a report calls it, and how it is read.


class Places(NamedTuple):
    """Where settings outside the project are looked for."""

    env: Mapping[str, str]
    home: Path
    machine: list[Path]


def places(env: Mapping[str, str] | None = None, home: Path | None = None, machine: list[Path] | None = None) -> Places:
    """This computer's places, or those that a caller names."""
    env = os.environ if env is None else env
    if machine is None and os.name == "nt":
        shared, own = Path(env.get("PROGRAMDATA", r"C:\ProgramData")), Path(env.get("APPDATA", ""))
        machine = [shared / "pip/pip.ini", shared / "uv/uv.toml", shared / "pdm/pdm/config.toml", own / "npm/etc/npmrc", own / "pip/pip.ini", own / "uv/uv.toml", own / "pypoetry/config.toml"]
    elif machine is None:
        machine = [Path(name) for name in ("/etc/npmrc", "/usr/etc/npmrc", "/usr/local/etc/npmrc", "/opt/homebrew/etc/npmrc", "/etc/yarnrc", "/etc/yarn/config", "/etc/pip.conf",
                                           "/Library/Application Support/pip/pip.conf", "/etc/uv/uv.toml", "/Library/Application Support/pdm/config.toml")]
        machine += [Path(folder) / name for folder in (env.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":") if folder for name in ("pip/pip.conf", "uv/uv.toml", "pdm/config.toml")]
    return Places(env, home or Path.home(), machine)


def _named(text: str, where: Places, root: Path) -> Path:
    """A path in a setting: `~/ci/npmrc`, or one that starts at the project's own folder."""
    return where.home / text[2:] if text.startswith(("~/", "~\\")) else root / text


def _beside(where: Places) -> Iterator[tuple[Path, Reader]]:
    """The files that belong to one Node or one Python: those that this shell finds or stands in, and those of the version managers."""
    env, home, windows = where.env, where.home, os.name == "nt"
    nodes = [Path(value) for name, value in env.items() if value and name.lower() in ("npm_config_prefix", "prefix")] + [path for pattern in NODES for path in home.glob(pattern)]
    pythons = [Path(env[name]) for name in ("VIRTUAL_ENV", "CONDA_PREFIX") if env.get(name)] + [path for pattern in PYTHONS for path in home.glob(pattern)]
    if npm := shutil.which("npm", path=env.get("PATH", "")):
        nodes += [] if windows else [Path(npm).parent.parent]
        yield (Path(npm).parent / "node_modules/npm/npmrc" if windows else Path(npm).resolve().parent.parent / "npmrc"), NPM_FILE  # What came with npm itself.
    for name in ("python3", "python", "pip3", "pip"):
        if found := shutil.which(name, path=env.get("PATH", "")):
            pythons += [path.parent if windows else path.parent.parent for path in (Path(found), Path(found).resolve())]
    yield from ((node / "etc/npmrc", NPM_FILE) for node in dict.fromkeys(nodes))
    yield from ((python / ("pip.ini" if windows else "pip.conf"), PIP_FILE) for python in dict.fromkeys(pythons))


def _outside(project: _projects.Project, where: Places) -> Found:
    env, home, root = where.env, where.home, project.root

    def shown(path: Path) -> str:
        return f"~/{path.relative_to(home).as_posix()}" if path.is_relative_to(home) else str(path)

    for folder in root.parents:  # pnpm and uv look for a workspace above a folder, yarn for its settings in all of them.
        yield from ((folder / name, shown(folder / name), kind) for name, kind in _settings.FILES.items())
    yield from ((home / name, f"~/{name}", kind) for name, kind in _settings.HOME.items())
    if base := env.get("XDG_CONFIG_HOME"):
        yield from ((Path(base) / name[8:], f"$XDG_CONFIG_HOME/{name[8:]}", kind) for name, kind in _settings.HOME.items() if name.startswith(".config/"))
    yield from ((_named(value, where, root), f"${name}", kind) for name, value in env.items() if value and (kind := _settings.NAMING.get(name.lower())))
    yield from ((path, shown(path), kind) for path, kind in _beside(where))
    yield from ((path, str(path), next((kind for ending, kind in _settings.MACHINE.items() if path.as_posix().endswith(ending)), PIP_FILE)) for path in where.machine)


def layers(project: _projects.Project, where: Places) -> list[list[Setting]]:
    """All settings that bear on a project: those of the environment, of its own files, and of everything outside of it."""
    near = [_settings.environment(where.env), _settings.of_the_project(project, where.env)]
    outside = [setting for path, shown, kind in dict.fromkeys(_outside(project, where)) for setting in _settings.read_file(path, shown, kind, where.env)]
    for setting in (setting for layer in (*near, outside[:]) for setting in layer if setting.key == _settings.ELSEWHERE):
        if setting.host == UNREAD:
            outside.append(Setting("npm", _settings.LOST, UNREAD, setting.where))
            continue
        path = _named(setting.host, where, project.root)
        outside += _settings.read_file(path, str(path), NPM_FILE, where.env)
    return [_whole_scope([*near, outside]) + near[0], near[1], outside]


def _whole_scope(found: list[list[Setting]]) -> list[Setting]:
    """npm's `scope=@acme`: that scope's registry then supplies every name that has none of its own, whatever `registry` says."""
    listed = [setting for layer in found for setting in layer if setting.ecosystem == "npm"]
    for whole in listed:
        if whole.key == _settings.ALL and whole.host == UNREAD:
            return [Setting("npm", _settings.LOST, UNREAD, whole.where)]
        if whole.key == _settings.ALL:
            scope = "@" + whole.host.removeprefix("@")
            return [setting._replace(key=_settings.DEFAULT) for setting in listed if setting.key == scope and setting.host not in _rows.PUBLIC["npm"]][:1]
    return []
