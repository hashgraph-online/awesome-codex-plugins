"""Which extras, groups and categories of a Python project a command has to name, since its tool passes over them otherwise."""

from __future__ import annotations

import posixpath
import shlex
from collections import defaultdict
from collections.abc import Collection, Iterator
from typing import Any

from . import installed_copies as _copies
from . import package_files as _files
from . import package_projects as _projects
from . import package_rows as _rows

EXTRAS, GROUPS = "optional-dependencies", "dependency-groups"
# How a list is named to these tools, by the start of its name in the manifest.
OPTIONS = {
    "uv": {EXTRAS: " --extra {}", GROUPS: " --group {}"},
    "poetry": {EXTRAS: " --extras {}", GROUPS: " --with {}", "group": " --with {}"},
    "pdm": {EXTRAS: " -G {}", GROUPS: " -G {}", "dev-dependencies": " -G {}"},
}
LONGEST = 4 * 1024 * 1024


def listed(row: _rows.Wanted) -> str:
    """The list that a package stands in: its table, or the extra of Poetry's that brings an optional package in."""
    return f"{EXTRAS}.{row.extra}" if row.extra else row.kind


def option(tool: str, name: str) -> str:
    """What a command has to be told about one list, such as ` --extra test` for `optional-dependencies.test`."""
    if tool == "pipenv":
        return {"": "", "packages": "", "dev-packages": " --dev"}.get(name, f" --categories {shlex.quote(name)}")
    known, _, title = name.partition(".")
    return OPTIONS.get(tool.partition(" ")[0], {}).get(known, "").format(shlex.quote(title))


def _locked(lock: _rows.Lock, name: str) -> bool:
    """Whether a lockfile was written for a list. PDM leaves some out, says which ones it has, and stops at the name of any other."""
    title = name.partition(".")[2] or "default"
    return not lock.lists or title in lock.lists or _rows.python_name(title) in lock.lists


def for_row(row: _rows.Wanted, lock: _rows.Lock | None, tool: str) -> str:
    """The option that a command needs to find a package in its list."""
    return option(tool, name) if (name := listed(row)) and (lock is None or _locked(lock, name)) else ""


def _in_use(project: _projects.Project, lock: _rows.Lock) -> list[_rows.Wanted]:
    """The entries of those lists of which the virtual environment holds every package, as far as each is for every system."""
    lists: dict[str, list[_rows.Wanted]] = defaultdict(list)
    for row in project.wanted:
        if row.ecosystem == lock.ecosystem and row.kind not in _rows.PINS and not row.marker and project.lock_of(row) is lock and _locked(lock, listed(row)):
            lists[_title(listed(row))].append(row)
    here = _copies.of_python(project.root, [lock.file])
    # A list may take in others: `all = ["shop[redis]"]`. The project itself is always installed, so what counts is whether they are in use.
    used = {name: {_title(f"{EXTRAS}.{extra}") for row in rows if row.local == "workspace" for extra in row.extras} & lists.keys()
            for name, rows in lists.items() if all(row.local == "workspace" or row.name in here for row in rows)}
    while unused := [name for name, others in used.items() if not others <= used.keys()]:
        used = {name: others for name, others in used.items() if name not in unused}
    return [row for name in used for row in lists[name]]


def _title(name: str) -> str:
    """The name of a list in one spelling."""
    kind, _, title = name.partition(".")
    return f"{kind}.{_rows.python_name(title)}"


def _apart(project: _projects.Project, lock: _rows.Lock) -> Iterator[set[str]]:
    """The lists that uv never installs beside each other, such as builds of one package for different graphics cards."""
    file = posixpath.join(posixpath.dirname(lock.file), "pyproject.toml")
    try:
        data: Any = _files.parsed(file, project.data(file, LONGEST).decode())
    except (OSError, ValueError):  # Whoever reads the manifests names it.
        return
    for key in ("tool", "uv", "conflicts"):
        data = data.get(key) if isinstance(data, dict) else None
    for entries in data if isinstance(data, list) else ():
        yield {f"{kind}.{entry[key]}" for entry in entries if isinstance(entry, dict) for key, kind in (("extra", EXTRAS), ("group", GROUPS)) if isinstance(entry.get(key), str)}


def for_install(project: _projects.Project, lock: _rows.Lock, tool: str, moved: Collection[_rows.Wanted]) -> tuple[str, str]:
    """The options of an install that puts what moved on the disk, with the lists in use there, and what somebody has to choose first."""
    rows = [*moved, *_in_use(project, lock)]
    names, note = {name for row in rows if _locked(lock, name := listed(row))}, ""
    if tool == "pipenv":
        own = sorted(names - {"packages"})
        return (f" --categories {shlex.quote(' '.join(['packages', *own]))}" if set(own) - {"dev-packages"} else "".join(option(tool, name) for name in own)), note
    for apart in _apart(project, lock) if tool == "uv" else ():
        if len(both := sorted(names & apart)) > 1:
            names -= apart
            note = f"uv installs only one of {', '.join(both)} at a time: name the one in use here to the install"
    options = "".join(dict.fromkeys(option(tool, name) for name in sorted(names)))
    folder = posixpath.dirname(lock.file)
    if tool == "uv" and (any(posixpath.dirname(row.file) != folder for row in rows) or not moved and len(lock.members) > 1):
        options = " --all-packages" + options  # Without it uv installs what the project at the root of a workspace needs, and no more.
    return options, note
