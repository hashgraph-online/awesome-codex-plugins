"""Find stray files, such as notes, backups and scratch scripts, and the packages a change adds, noting which nothing names."""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import Any

from . import change_snapshot as _change_snapshot
from .changed_file import Changed, Finding, split_lines
from .copied_code import telling_lines

KNOWN_NOTES = frozenset("readme changelog changes contributing license licence notice security support code_of_conduct agents claude gemini "
                        "governance maintainers authors history news todo roadmap architecture design install installation upgrading "
                        "migration skill index requirements".split())
NOTE = re.compile(r"(?:^|[_\- ])(?:summary|report|notes?|implementation|changes|walkthrough|findings|analysis|progress|status|checklist|"
                  r"completed?|verification|results|refactor(?:ing)?|fix(?:es)?|plan|quick_?start|before_?after|testing)(?:$|[_\- ])", re.IGNORECASE)
JUNK = re.compile(r"\.(?:bak|(?<!Cargo\.toml\.)orig|rej|tmp|temp|swp|log|pid)$|~$|(?:^|/)(?:\.DS_Store|Thumbs\.db|nohup\.out|Untitled[^/]*)$| copy(?: \d+)?\.\w+$",
                  re.IGNORECASE)
# The words in `plain` also name real variants of a file, so there the two must share lines.
VERSIONED = re.compile(r"^(?P<stem>.+?)[-_. ](?:old|new|backup|bak|copy|final|fixed|improved|enhanced|refactored|updated|optimi[sz]ed|"
                       r"(?P<plain>simple|simplified|clean|v\d+|\d))(?P<suffix>(?:\.\w+)+)$", re.IGNORECASE)
SCRATCH = re.compile(r"^(?:debug|tmp|temp|scratch|try|check|verify|repro|quick)[-_]\w[\w-]*\.(?:py|js|mjs|cjs|ts|sh|rb|php|go)$", re.IGNORECASE)
LOOSE_TEST = re.compile(r"^test[-_][\w-]+\.(?:py|js|mjs|cjs|ts|sh)$", re.IGNORECASE)
MEDIA = re.compile(r"\.(?:png|jpe?g|gif|webp|mp4|mov|webm)$", re.IGNORECASE)

PACKAGES = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies", "require", "require-dev")


def stray_files(files: list[Changed], project: _change_snapshot.Look) -> Iterator[Finding]:
    folders = {name.split("/", 1)[0].lower() for name in project.names if "/" in name}
    for file in files:
        if file.status != "A" or file.unread == "generated":
            continue
        path = PurePosixPath(file.path)
        stem, root = path.stem, len(path.parts) == 1
        versioned = VERSIONED.match(path.name)
        sibling = versioned and path.with_name(versioned["stem"] + versioned["suffix"]).as_posix()
        shouted = stem.upper() == stem and re.search(r"[A-Z]", stem) and "_" in stem
        if JUNK.search(file.path):
            yield Finding("stray-file", file.path, None, "looks temporary")
        elif sibling and sibling in project.names and (not versioned["plain"] or _shares(project.texts, file.path, sibling)):
            yield Finding("stray-file", file.path, None, f"stands beside {sibling}")
        elif (path.suffix.lower() in (".md", ".txt") and stem.lower() not in KNOWN_NOTES
              and NOTE.search(stem) and (root or shouted)):
            yield Finding("stray-file", file.path, None, "notes about the work")
        elif root and (SCRATCH.match(path.name) and not file.test or LOOSE_TEST.match(path.name) and folders & {"test", "tests", "spec"}):
            yield Finding("stray-file", file.path, None, "a one-off script in the project's top folder")
        elif root and MEDIA.search(path.name):
            yield Finding("stray-file", file.path, None, "a picture or recording in the project's top folder")


def _shares(texts: dict[str, bytes], one: str, other: str) -> bool:
    """Whether half the lines of the shorter file, as far as they say something, stand in the other."""
    first, second = ({text for _, text in telling_lines(split_lines(texts.get(name, b"")), PurePosixPath(name).suffix.lower())} for name in (one, other))
    return len(first & second) * 2 >= min(len(first), len(second)) > 0


def _toml_names(text: str, *tables: str) -> set[str]:
    try:
        document = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, RecursionError):
        return set()
    names: set[str] = set()
    for table in tables:
        found: Any = document
        for part in table.split("."):
            found = found.get(part) if isinstance(found, dict) else None
        if isinstance(found, dict) and all(isinstance(value, list) for value in found.values()):
            found = [item for value in found.values() for item in value]
        names.update(map(str, found if isinstance(found, (dict, list)) else ()))
    return {match[0] for name in names if (match := re.match(r"[\w.@/-]+", name))} - {"python"}


def _object(data: bytes) -> dict[str, Any]:
    try:
        found = json.loads(data)
    except (ValueError, RecursionError):
        return {}
    return found if isinstance(found, dict) else {}


def dependencies(path: str, text: str) -> set[str]:
    """The packages a manifest names itself, without versions."""
    name = PurePosixPath(path).name
    if name in ("package.json", "composer.json"):
        document = _object(text.encode())
        return {key for table in PACKAGES if isinstance(document.get(table), dict) for key in document[table]}
    if name == "pyproject.toml":
        return _toml_names(text, "project.dependencies", "project.optional-dependencies", "dependency-groups", "tool.poetry.dependencies",
                           "tool.poetry.group.dev.dependencies")
    if name == "Cargo.toml":
        return _toml_names(text, "dependencies", "dev-dependencies", "build-dependencies", "workspace.dependencies")
    pattern = {"go.mod": r"^\s*(?:require\s+)?([\w.-]+\.[\w-]+/[\w./-]+)\s+v\d", "Gemfile": r"^\s*gem\s+[\"']([\w-]+)"}.get(
        name, r"^([A-Za-z][\w.-]*)" if re.fullmatch(r"requirements[\w.-]*\.(?:txt|in)", name) else None)
    return set(re.findall(pattern, text, re.MULTILINE)) if pattern else set()


def _mentioned(name: str, texts: dict[str, bytes]) -> bool:
    """Whether anything but a list of packages names this one, such as an import, a setting or a script."""
    for path, data in texts.items():
        if name.encode() in data and not path.endswith(("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock")):
            if PurePosixPath(path).name != "package.json" or name in json.dumps({key: value for key, value in _object(data).items() if key not in PACKAGES}):
                return True
    return False


def new_packages(files: list[Changed], texts: dict[str, bytes]) -> Iterator[Finding]:
    for file in files:
        now = "\n".join(file.lines)
        new = dependencies(file.path, now) - dependencies(file.path, file.before) if file.status != "D" else set()
        for name in sorted(new) if file.before or len(new) <= 5 else ():
            line = next((number for number in file.added if name in file.line(number)), None)
            # In JavaScript a package is imported by its own name, and only its types come in unnamed.
            idle = file.path.endswith("package.json") and not name.startswith("@types/") and not _mentioned(name, texts)
            yield Finding("dependency", file.path, line, f"{name}, which no other file here names" if idle else name)
