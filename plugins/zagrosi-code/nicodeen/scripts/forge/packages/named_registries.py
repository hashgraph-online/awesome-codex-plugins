"""Registries of their own that commands, images, workflows and the settings of other tools name, beside the files that package managers read.

Nobody can tell which install goes by such a line, so it decides nothing. A name that nothing proves to be public is only not asked for
in public until the user calls it that. A word that only package managers use counts by itself, since a login, a secret or somebody's own
environment may fill the address in. One that others use too needs an address or a variable behind it.
"""

from __future__ import annotations

import fnmatch
import os
import posixpath
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import NamedTuple

from ..changes import provenance as _provenance
from ..core import storage as _storage
from . import command_lines as _lines
from . import package_files as _files
from . import package_locks as _locks
from . import package_projects as _projects
from . import package_rows as _rows
from . import package_settings as _settings

_SCOPE = r"(?:(?P<scope{}>@[\w.-]+):)?"
# Words that nothing but a package manager reads, and what Git looks for to find the files that may hold one.
_NPM = "|".join((rf"(?:p?npm|bun)_config_{_SCOPE.format(1)}registry", r"yarn_(?:npm_)?registry(?:_server)?", "npmRegistryServer", r"npmAuthenticate@\d*",
                 r"type[\"']?:[ \t]*[\"']?npm-registry", r"(?<![\w.-])(?P<scope2>@[\w.-]+):registry", r"jf[ \t]+(?:rt[ \t]+)?(?:npm|pnpm|yarn)(?:-?c(?:onfig)?)?",
                 r"artifacts[ \t]+print-settings[ \t]+npm", r"customRegistry[\"']?:[ \t]*[\"']?useFeed"))
_PYPI = "|".join((r"pip_(?:extra_)?index_url", r"uv_(?:(?:extra_)?index_url|default_index)", "pipenv_pypi_mirror", "poetry_pypi_mirror_url", "pdm_pypi_url", r"--(?:extra-)?index-url",
                  "--default-index", "extra-index-urls?", r"pipAuthenticate@\d*", r"type[\"']?:[ \t]*[\"']?python-index", r"pypi\.(?:[\w-]+\.)?url",
                  r"jf[ \t]+(?:rt[ \t]+)?(?:pip(?:-?c(?:onfig)?)?|pipec|pipenv(?:-config)?|poc|poetry(?:-config)?|uv)", r"artifacts[ \t]+print-settings[ \t]+python",
                  r"poetry[ \t]+source[ \t]+add(?![^\n]{0,500}[ \t]pypi\b)(?:(?:[ \t]+-\S+(?:[ \t]+(?:default|primary|secondary|supplemental|explicit))?)*[ \t]+[\w.-]+(?=[ \t]+[\"']?\w+://))?"))
ALONE = re.compile(rf"(?i)(?<![a-z0-9])(?:(?P<npm>{_NPM})|(?P<pypi>{_PYPI})|codeartifact[ \t]+(?:login|get-authorization-token)(?:[^\n]{0,500}?--tool[ =]+(?P<tool>npm|pip|twine))?)(?![a-z0-9])")
WORDS = ("config_registry", "yarn_registry", "npm_registry", ":registry", "npmRegistryServer", "Authenticate@", "npm-registry", "index_url", "index-url", "default_index", "default-index",
         "pypi_mirror", "pypi_url", "pypi.url", "pdm config", "python-index", "source add", "codeartifact", "jf ", "print-settings", "useFeed")
READ_BY_PEOPLE = ("*.md", "*.mdx", "*.rst", "*.adoc", "*.txt", "*.html", "*.htm", "*.svg", "*.lock")
PROGRAM = re.compile(r"\.(?:[cm]?[jt]sx?|vue|svelte|pyi?|ipynb|rb|go|rs|java|kt|php|cs|c|cc|cpp|h|swift)$")  # Code may only speak of such words, so an address has to stand there.
# Words of everyday use, the files in which they count, and what Git looks for there.
_VALUE = r"(?P<value>(?:\$\{\{[^}]*\}\}|\$\(\w+\)|[^\s\"'`,\])])+)"
_BEFORE = r"[\s\"'`,:=\[(\\]+(?:[\w.-]+=(?=\w+://))?"  # Quotes inside JSON have a backslash before them.
_NPM_TOO = "|".join(("registry-url", rf"--{_SCOPE.format(1)}registry", r"(?P<bare>(?-i:(?<![\w.:-])registry(?=[ \t]*=)))"))
_PYPI_TOO = "|".join((r"index[-_]urls?", "uv_index", "--index", r"find[-_]links", r"pypi[-_](?:url|mirror(?:_url)?)"))
VALUED = re.compile(rf"(?i)(?:(?P<npm>{_NPM_TOO})|(?:{_PYPI_TOO}))\b{_BEFORE}{_VALUE}")
# A command of a package manager with all that it is told, and what names a registry there but means something else to other programs: `set registry URL`, `-i URL` and `-f URL`.
COMMAND = re.compile(r"""(?i)(?<![\w.-])(?:(npm|pnpm|yarn|bun|config)|pip(?:env|x|-\w+|[\d.]+)?|uvx?|easy_install)\b((?:[^\n;&|"']|"[^"\n]*"|'[^'\n]*'|["'])*)""")
SET, SHORT = re.compile(rf"(?i)(?<![\w.:@/-])registry{_BEFORE}{_VALUE}"), re.compile(rf"""(?<=[ \t])-[if][ \t"'=\\]*{_VALUE}""")
MORE = re.compile(rf"(?:[\s\"'`,\\-]+|[ \t]+(?![A-Z\d_]+=)[\w.-]+=)(?=\w+://){_VALUE}")  # Another address right behind one, as in a list; uv puts a name before it.
VALUE, NEXT = re.compile(_BEFORE + _VALUE), re.compile(rf"[\s\"'-]*(?:(?:value|url)[\"']?[ \t]*[:=][\s\"']*)?(?=\w+://){_VALUE}")
FILES = ("*.yml", "*.yaml", "*.sh", "*.bash", "*.zsh", "*.ps1", "*.cmd", "*.bat", "*.mk", "*.toml", "*.cfg", "*.ini", "*.conf", "*npmrc*", "*pip.conf*", "*.env*", "*.husky/*", "*Dockerfile*",
         "*Containerfile*", "*Makefile*", "*ustfile", "*Procfile", "*Jenkinsfile", "*devcontainer.json", "*package.json", "*renovate*", "bin/*", "*/bin/*", "scripts/*", "*/scripts/*")
SOUGHT = ("registry", "index-url", "index_url", "uv_index", "--index", "find-links", "find_links", "pypi-", "pypi_", "pip", "uv", "easy_install")
HINTS = ("registry", "index", "links", "pip", "pypi", "source add", "codeartifact", "authenticate@", "jf ", "print-settings", "usefeed")  # One of these stands in every line that counts.
WRITTEN = 5000  # The length of the longest line that somebody may have written.
SEARCHED = re.compile("|".join(fnmatch.translate(name.lower()) for name in FILES))
VARIABLE = re.compile(r"\$\{?(?:env:)?(\w+)\}?|\$\((\w+)\)|%(\w+)%")
OF_NPM = re.compile(r"(?i)npm|yarn|\bbun\b")
# This computer, and names that belong to nobody (RFC 2606 and 6761).
NOWHERE = re.compile(r"localhost|127\.[\d.]+|0\.0\.0\.0|::1|host\.docker\.internal|(?:.*\.)?(?:localhost|test|invalid|example|example\.(?:com|net|org))")


class Named(NamedTuple):
    """A registry, and the file that names it."""

    ecosystem: str
    scope: str  # The one that it is named for; `@` where it has only names with a scope, and nothing where it may have all.
    host: str  # UNREAD where the address is not in the file.
    file: str


def _stands(value: str, text: str) -> str:
    """The host that a value leads to, also by a variable that the same file sets; UNREAD where something else fills it in, and nothing for a folder or a plain word."""
    if "//" in value:
        host = _rows.supplier("https:" + re.sub(r"(?<=//)[^/?#\\]*@", "", value[value.index("//"):]))[0]
        return host if re.fullmatch(r"[\w.:-]+", host) else _settings.UNREAD
    if variable := VARIABLE.fullmatch(value):
        name = next(filter(None, variable.groups()))
        if found := re.search(rf"(?<!\w){name}[\"']?[ \t]*(?:[:=][ \t]*|[ \t])[\"']?(\S*//[^\s\"']+)", text):
            return _stands(found[1], "")
    return _settings.UNREAD if value.startswith("${{") or VARIABLE.search(value) else ""


def _may(file: str) -> bool:
    """Whether a file may hold such a line: no text for people, no lockfile, nothing of examples, tests and other languages, and none of the settings that are read as what they are."""
    name = posixpath.basename(file)
    return not (any(fnmatch.fnmatch(name.lower(), ending) for ending in READ_BY_PEOPLE) or _files.lockfile(file) or _files.of_others(file) or _files.other(file)
                or {".cargo", "node_modules"} & set(file.split("/")) or name in _settings.FILES and name != "pyproject.toml")


def _in_text(file: str, text: str) -> Iterator[Named]:
    """What the lines of one file name, public registries included."""
    program = PROGRAM.search(file) is not None and posixpath.basename(file) not in _files.BESIDE
    everyday = not program and SEARCHED.match(file.lower()) is not None
    text = "\n".join(line for line in text.splitlines() if len(line) <= WRITTEN and not line.lstrip().startswith(("#", ";", "//")))
    yield from _in_lines(file, text, program, everyday)
    if everyday and (plain := _lines.plain(text, file.endswith((".yml", ".yaml"))).replace(_lines.JOINED, " ")) != text:
        yield from _in_lines(file, plain, program, everyday)  # Once more with each command on one line.


def _in_lines(file: str, text: str, program: bool, everyday: bool) -> Iterator[Named]:
    for npm, words in COMMAND.findall(text) if everyday else ():
        found = SHORT.finditer(words) if not npm else SET.finditer(words) if re.search(r"(?i)\bset\b", words) else ()
        yield from (Named("npm" if npm else "pypi", "", host, file) for match in found if (host := _stands(match["value"], text)))
    ends = 0
    for line in text.split("\n"):
        begins, ends = ends, ends + len(line) + 1
        lowered = line.lower()
        if not any(hint in lowered for hint in HINTS):
            continue
        for match in ALONE.finditer(line):
            value, behind = VALUE.match(line, match.end()), line[match.end():].strip(" \t\"'`,:=[({|>\\-")
            after = NEXT.match(text, ends) if not behind else None
            host = _stands(value["value"], text) if value else _stands(after["value"], text) if after else ""
            if host not in ("", _settings.UNREAD) or not program and match["tool"] != "twine":
                kinds = ["npm"] if match["npm"] or match["tool"] == "npm" else ["pypi"] if match["pypi"] or match["tool"] else ["npm", "pypi"]
                hosts = [host or _settings.UNREAD, *_behind(match, after.end() if after else begins + value.end() if value else ends, text)]
                yield from (Named(kind, match["scope1"] or match["scope2"] or "", host, file) for kind in kinds for host in hosts)
        for match in VALUED.finditer(line) if everyday else ():
            host = _stands(match["value"], text)
            if host and not (match["bare"] and host == _settings.UNREAD and not OF_NPM.search(f"{file} {line}")):  # Docker has registries too.
                yield from (Named("npm" if match["npm"] else "pypi", match["scope1"] or "", host, file) for host in (host, *_behind(match, begins + match.end(), text)))


def _behind(match: re.Match[str], end: int, text: str) -> Iterator[str]:
    """The hosts of the addresses that follow the first one in a list. An option takes a single one."""
    while not match[0].startswith("--") and (more := MORE.match(text, end)):
        end = more.end()
        yield _stands(more["value"], text)


def holding(top: Path, commit: str, words: Iterable[str], *paths: str) -> set[str] | None:
    """The files in which Git finds one of some words, on the disk or in a commit, or nothing at all where it knows no files."""
    try:
        found = _provenance.git_bytes(top, "grep", "-l", "-z", "-I", "-i", "-F", "--no-color", "-f", "-", commit or "--untracked", "--", *paths, data=os.fsencode("\n".join(words)))
    except ValueError as exc:
        return set() if str(exc) == "git grep failed." else None  # Without a reason: it found nothing.
    return {os.fsdecode(name).removeprefix(f"{commit}:") for name in (found or b"").split(b"\0") if name}


def _searched(top: Path, commit: str) -> list[str]:
    """The files of a repository with such a word in them, or without Git all those that may have one."""
    alone = holding(top, commit, WORDS, ".", *(f":(exclude,icase){name}" for name in READ_BY_PEOPLE))
    valued = holding(top, commit, SOUGHT, *(f":(icase){name}" for name in FILES))
    return sorted(filter(_may, _files.walked(top, []) if alone is None or valued is None else alone | valued))


def _environments(project: _projects.Project, top: Path) -> Iterator[str]:
    """The `.env` files beside the project's manifests, which Git often ignores because a password stands in them."""
    for folder in sorted(project.folders):
        try:
            yield from (path.relative_to(top).as_posix() for path in _storage.entries(project.root.resolve() / folder, ".env*"))
        except OSError:
            continue  # What the project's own files say about a closed folder is told already.


def _every(project: _projects.Project) -> Iterator[Named]:
    whole, rest = project.rest
    top = whole.root
    for file in rest:
        kind = _settings.reader(file)
        for line in _settings.of_file(whole, file, kind=kind) if kind and not _files.of_others(file) else ():
            if line.key.startswith("@") or line.key in (_settings.DEFAULT, _settings.EXTRA, _settings.MIRROR, _settings.LOST):
                yield Named(line.ecosystem, line.key if line.key.startswith("@") else "", line.host, file)
    for file in dict.fromkeys((*_searched(top, project.commit), *(() if project.commit else _environments(project, top)))):
        try:
            data = _provenance.git_bytes(top, "cat-file", "blob", f"{project.commit}:{file}") if project.commit else _storage.read_no_follow(str(top / file), _settings.LARGEST)
            yield from _in_text(file, _locks.decoded(data or b""))
        except (OSError, ValueError):
            continue  # A link, or too large for a file that somebody wrote.


def read(project: _projects.Project) -> list[Named]:
    """The registries that a repository names beside the settings of the project's own installs, without the public ones and those of a test on the same computer. Files are named from its top."""
    found = dict.fromkeys(row for row in _every(project) if row.host and row.host not in _rows.PUBLIC[row.ecosystem] and not NOWHERE.fullmatch(row.host))
    return [row._replace(scope="@") if row.host == "npm.pkg.github.com" and not row.scope else row for row in found]
