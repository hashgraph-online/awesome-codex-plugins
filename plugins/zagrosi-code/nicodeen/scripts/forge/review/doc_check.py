"""Hold what a document says about a project against the project.

Paths, line references, links, commands and names that an explanation, a README or an agent's instruction file gives are
looked up in the files as they are now. It proves that a reference exists, never that the sentence around it is right.
What may well mean something outside this project is told apart from what is broken, or not told at all.
"""

from __future__ import annotations

import argparse
from bisect import bisect_right
import builtins
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property
import html
from itertools import accumulate
import json
from operator import itemgetter
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from typing import Any
import unicodedata
from urllib.parse import unquote

from ..changes import integrity as _integrity
from ..changes import leftover_files as _leftover_files
from ..changes import leftovers as _leftovers
from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..plan import evidence as _evidence

SHOWN = 80
MAX_LINE = 10_000  # Characters past which a line is data, such as an embedded picture, and no prose.
SOURCE_CHARS = 64 * 1024 * 1024
NEAR = 3  # Lines around a citation in which the name beside it must stand.
# What hosts read of an agent's instructions: Codex stops at 32 KiB in all, and Claude Code advises 200 lines a file.
READ_BYTES = 32 * 1024
READ_LINES = 200
RETIRED_SKILL = re.compile(r"(?<![\w./$])([$/])nicodeen:usertest(?![\w:/-])")
INSTRUCTIONS = re.compile(r"(?:^|/)(?:CLAUDE(?:\.local)?|AGENTS(?:\.override)?|GEMINI)\.md$|^\.cursorrules$|^\.windsurfrules$"
                          r"|^\.cursor/rules/.+\.mdc?$|^\.github/(?:copilot-instructions\.md|instructions/.+\.md)$|(?:^|/)\.claude/rules/.+\.md$")
LOCAL = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "AGENTS.override.md", ".claude/CLAUDE.md", ".claude/rules/**/*.md")
# History names files that are gone on purpose.
HISTORY = re.compile(r"(?:^|/)(?:CHANGELOG|CHANGES|HISTORY|NEWS|releases?|release[-_]notes)\b[^/]*$|(?:^|/)(?:adrs?|decisions|rfcs?|archive|"
                     r"changelogs?|postmortems?|node_modules|vendor)/", re.IGNORECASE)
GUIDES = re.compile(r"^(?:README|CONTRIBUTING|DEVELOPMENT|ARCHITECTURE)[^/]*\.(?:md|mdx)$|^docs?\d*/.+\.mdx?$|(?:^|/)README\.md$", re.IGNORECASE)

FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w+-]*)")
SHELLS = frozenset({"bash", "sh", "shell", "zsh", "console", "terminal", "shellsession"})
INLINE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
CODE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
_TITLE = r"(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^()\n]*\)))?"
# Where links lead, whatever their words are: a link or a picture, what a name for links stands for, and the same in HTML.
LINK = re.compile(rf"\]\(\s*(?:<([^<>\n]*)>|((?:[^()\s<>]|\([^()\s]*\))+)){_TITLE}\s*\)")
DEFINED = re.compile(rf"^ {{0,3}}\[(?!\^)[^\[\]\n]+\]:[ \t]*(?:<([^<>\n]*)>|([^\s<>]+)){_TITLE}[ \t]*$", re.MULTILINE)
SOURCED = re.compile(r"<(?:a|img|source|video|audio)\b[^<>]*?\s(?:href|src)\s*=\s*(?:\"([^\"\n]*)\"|'([^'\n]*)')", re.IGNORECASE)
CITED = re.compile(r"(?<![\w/.@:-])(?P<path>(?:[\w@.()\[\]-]+/)*[\w@.\[\]-]*[\w\]]\.[A-Za-z]\w{0,9}|(?:[\w@.-]+/)*(?:Makefile|Dockerfile|justfile))"
                   r":(?P<first>\d+)(?:[-\u2013](?P<last>\d+))?(?![\w:.]*\d)")
BREAK = re.compile(rf"\. |; |\| |{CITED.pattern.replace('?P<path>', '').replace('?P<first>', '').replace('?P<last>', '')}")
FILE = re.compile(r"^(?:\.{1,2}/)?(?:[\w@.()\[\]-]+/)*[\w@.\[\]-]*[\w\]]\.[A-Za-z]\w{0,9}$")
FOLDER = re.compile(r"^(?:\.{1,2}/)?(?:[\w@.()\[\]-]+/)+$")
# Endings of files that hold no code; a dotted name with any other is as likely a host.
DATA = frozenset({".md", ".mdx", ".json", ".jsonc", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".css", ".scss", ".less", ".html", ".sql", ".txt", ".xml", ".tf", ".proto", ".graphql"})
HOST = re.compile(r"^(?:[\w-]+\.)+(?:com|org|net|io|dev|ai|app|sh|co|me|so|page|site)(?:/|$)", re.IGNORECASE)
NAME = re.compile(r"^(?:[A-Za-z_$][\w$]*(?:\.|::|#))*(?P<name>[A-Za-z_$][\w$]*)(?P<call>\(\))?$")
# Names that can only be code, in lower or mixed case: a page may name any environment variable its reader sets.
TELLING = re.compile(r"[a-z]\d*[A-Z]|[a-z]_[a-z]")
# What the languages and browsers bring along, which no project defines.
PLATFORM = re.compile(rf"^(?:(?:{'|'.join(sorted(sys.stdlib_module_names))}|console|JSON|Math|Object|Array|Promise|Number|String|Symbol|Reflect|Intl|Date|RegExp|Map|Set|window|"
                      r"document|navigator|location|history|(?:local|session)Storage|process|Buffer|globalThis|performance|fmt|strings|strconv|errors|context|System|java|std)(?:\.|::).+|"
                      rf"(?:{'|'.join(name for name in dir(builtins) if name[0] != '_')}|fetch|require|(?:set|clear)(?:Timeout|Interval|Immediate)|(?:request|cancel)(?:AnimationFrame|IdleCallback)|"
                      r"queueMicrotask|structuredClone|parse(?:Int|Float)|is(?:NaN|Finite)|(?:en|de)codeURI(?:Component)?|(?:add|remove)EventListener|(?:local|session)Storage|"
                      r"querySelector(?:All)?|getElementById)(?:\(\))?)$")
MADE_UP = re.compile(r"[<>{}$*|\u2026]|\.\.\.|(?:^|/)(?:path|some|your|my|example|foo|bar|name|file)(?:[/_.-]|$)|XXX|NNN|YYYY|X\.Y|\d\.x\b"
                     r"|(?-i:(?:^|[\s/])[A-Z_]{3,}/)|\s(?:foo|bar)\b", re.IGNORECASE)
# What is written like a path and is none: a product, the start of a branch's name, a type of content, or what an install or a build puts there.
NO_PATH = re.compile(r"^(?-i:[A-Z]\w*)\.js$|^(?:[\w-]+/)?(?:node|next|vue|nuxt|express|three|d3|p5|chart|discord|react)\.js$"
                     r"|^(?:feat(?:ure)?|(?:bug|hot)?fix|release|chore|docs|refactor|tests?|ci|build|perf|style|wip|user|claude|codex)e?s?/$"
                     r"|^(?:application|audio|font|image|message|model|multipart|text|video)/[\w.+-]+$"
                     r"|(?:^|/)(?:node_modules|\.?venv|site-packages|__pycache__|\.git|dist|coverage|target/(?:debug|release))/", re.IGNORECASE)
# Pages of the project's host that a relative link reaches from a rendered file.
HOSTED = re.compile(r"^(?:\.\./)+(?:$|(?:issues|pulls?|discussions|releases|wiki|actions|security|compare|commits?|tree|blob|projects|labels|milestones)\b)")
# What a link on the page may go to: a heading, underlined, in HTML or marked, and whatever an attribute or a label names.
HEADING = re.compile(r"^[ \t]*(?:(?:[>*+-]|\d+[.)])[ \t]+)*#{1,6}[ \t]*([^\n]*?)[ \t]*#*[ \t]*$|^([^\n]+)\n {0,3}(?:=+|-+)[ \t]*$"
                     r"|<h[1-6]\b[^<>]*>((?:[^<]|<(?!/?h[1-6]\b))*)</h[1-6]>", re.MULTILINE | re.IGNORECASE)
ANCHOR = re.compile(r"\b(?:id|name|title|label|path|query|body|header)\s*=\s*(?:\"([^\"\n]*)\"|'([^'\n]*)'|([^\s\"'<>=`{]+))|\{:?\s*#([\w.:-]+)"
                    r"|^\((\S+)\)=[ \t]*$|^\[\[?#?([\w.:-]+)\]\]?[ \t]*$", re.MULTILINE | re.IGNORECASE)
# A page that is put together from others, whose headings are not in it.
ASSEMBLED = re.compile(r"^[ \t]*import\s.+\sfrom\s+[\"']|\{%-?\s*(?:include|render|import)|\{\{[<%]?\s*(?:include|readfile|partial|snippet)|^[ \t]*--8<--|<Snippet\b"
                       r"|<!--\s*@?include|^[ \t]*\{!.*!\}|^[ \t]*!?@?include\b|\{\{#include", re.MULTILINE)
# Anchors that a site or a browser adds itself.
GIVEN = re.compile(r"^(?:top|readme|start-of-content|fn(?:ref)?[-:]?\w*|:~:.*|[!/].*|js-repo.*|repo-content.*)$", re.IGNORECASE)
SCRIPT = re.compile(r"^(?:npm|pnpm|yarn|bun)\s+(?P<options>(?:(?:-\w|--[\w-]+)(?:[= ][^\s-]\S*)?\s+)*)(?P<run>run(?:-script)?\s+)?(?P<name>[\w:.-]+)")
# Names that stand for a script and for no program that a package brings.
USUAL = re.compile(r"^(?:build|dev|start|test|lint|format|deploy|watch|serve|preview|release|type-?check|check|clean)$|:")
RUNNERS = re.compile(r"^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|zsh|ruby|php|tsx|ts-node|deno run|uv run(?: python)?|bun)\s+"
                     r"(?:-(?![mce]\b)[\w-]+\s+)*(?P<path>[\w.@][\w./@-]*\.\w+)(?=\s|$)")
# What writes a makefile that is not here, and what gives one targets that no rule spells out.
MAKES = re.compile(r"(?:^|/)(?:CMakeLists\.txt|[Cc]onfigure(?:\.\w+)?|Makefile\.(?:in|am|PL)|meson\.build|extconf\.rb|premake\d?\.lua|[^/]+\.(?:pro|gyp|cmake))$")
OPEN_ENDED = re.compile(r"^\.DEFAULT\b|^[^\s#:=]*[%$][^\n:=]*:(?!=)|\$\((?:eval|call)\b|^-?s?include\s+(?P<files>.+)$", re.MULTILINE)
# A test runner's words, and an option whose value is no file it runs.
TESTS = re.compile(r"^(?:(?:python3?\s+-m|(?:uv|poetry) run(?:\s+python3?\s+-m)?|npx|bunx)\s+)?(?:pytest|vitest|jest|mocha)(?P<rest>\s.*)")
VALUED = re.compile(r"--[\w-]+$|-[ckmopt]$")
HOOKS = (("--check", re.compile(r"\b(?:run|pass\w*|ensure|make sure|green)\b.*\b(?:tests?|lint\w*|type-?check\w*|build)\b.*\b(?:before|after|when|until)\b"
                                r"|\bbefore (?:finishing|you finish|you stop|saying|you say|completing|declaring)\b.*\b(?:tests?|lint|type-?check|build)\b", re.I)),
         ("--guardrails", re.compile(r"\b(?:never|do not|don'?t|must not)\b.*(?:\bforce[- ]push|\bpush (?:directly )?to (?:main|master)\b|\brm -rf\b|"
                                     r"\bdelete files?\b|\.env\b|\bsecrets?\b|\bcredentials?\b)", re.I)))


def kept_local(root: Path) -> set[str]:
    """Instructions where agents look for them. Many people keep their own out of Git, and agents read them all the same."""
    return {path.relative_to(root).as_posix() for pattern in LOCAL for path in root.glob(pattern) if path.is_file()}


class Project:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.files = {path.as_posix() for path in _evidence.evidence_files(root)}
        self.files.update(kept_local(root))
        self.folders: set[str] = set()
        self.ends: dict[str, list[str]] = {}
        for name in sorted(self.files):
            self.ends.setdefault(name.rsplit("/", 1)[-1], []).append(name)
            while "/" in name and (name := name.rsplit("/", 1)[0]) not in self.folders:
                self.folders.add(name)
        self.folder_ends: dict[str, list[str]] = {}
        for name in sorted(self.folders):
            self.folder_ends.setdefault(name.rsplit("/", 1)[-1], []).append(name)
        self.suffixes = {PurePosixPath(name).suffix.lower() for name in self.ends}
        remote = _provenance.git(root, "config", "--get", "remote.origin.url", check=False) or ""
        self.names = {root.name.lower(), re.split(r"[/:]", remote.strip().lower().removesuffix(".git"))[-1]} - {""}
        self.gaps: list[str] = []
        self._source: str | None = None
        self._names: set[str] = set()
        self._texts: dict[str, str | None] = {}
        self._anchors: dict[str, set[str] | None] = {}

    def has(self, path: str) -> bool:
        """Whether this exact path is here, or in a folder that the listing of files leaves out, such as a `build` that Git holds."""
        if path in self.files or path in self.folders or path == ".":
            return True
        try:
            place = self.root / path
            return place.name in os.listdir(place.parent)
        except (OSError, ValueError):
            return False

    def find(self, name: str, bases: list[str]) -> str | None:
        """The file or folder a document means: from its own folder, the top, or by the end of its path."""
        name = name.rstrip("/")
        for base in bases:
            if self.has(path := posixpath.normpath(posixpath.join(base, name))):
                return path
        name = posixpath.normpath(name)
        last = name.rsplit("/", 1)[-1]
        return None if name.startswith("../") else next(
            (path for path in (*self.ends.get(last, ()), *self.folder_ends.get(last, ())) if path == name or path.endswith("/" + name)), None)

    def elsewhere(self, name: str) -> str | None:
        """Where the one file is that a stale path most likely means."""
        name = re.sub(r"^(?:\.{1,2}/)+", "", name).rstrip("/")
        same = self.ends.get(name.rsplit("/", 1)[-1], [])
        return name if name in same else same[0] if len(same) == 1 else None

    def text(self, path: str) -> str | None:
        """A file's text, or None where it lies outside the project or can't be read."""
        if path not in self._texts:
            try:
                self._texts[path] = None if path.startswith("..") else (self.root / path).read_bytes().decode("utf-8", "replace")
            except OSError as exc:
                self._texts[path] = None
                self.gaps.append(f"{path}: {exc.strerror or 'it cannot be read'}.")
        return self._texts[path]

    def anchors(self, path: str, text: str) -> set[str] | None:
        if path not in self._anchors:
            self._anchors[path] = _anchors(text)
        return self._anchors[path]

    def source(self) -> str:
        """Everything here but prose, as far as it can be read."""
        if self._source is None:
            texts, size = [], 0
            for path in sorted(self.files):
                if PurePosixPath(path).suffix.lower() in (".md", ".mdx", ".rst", ".lock"):
                    continue
                texts.append(_evidence.optional_text(self.root / path))
                if (size := size + len(texts[-1])) > SOURCE_CHARS:
                    self.gaps.append("The project is too large to look up names and generated files.")
                    texts = []
                    break
            self._source = "\n".join(texts)
            self._names = set(re.findall(r"[A-Za-z_$][\w$]*", self._source))
        return self._source

    def knows(self, name: str) -> bool:
        return not self.source() or name in self._names

    def makes(self, name: str) -> bool:
        """Whether the code names this file or folder itself, so it may only exist while the program runs."""
        last, source = name.rstrip("/").rsplit("/", 1)[-1], self.source()
        at = source.find(last)
        while at >= 0 and re.search(r"[\w-]", source[max(0, at - 1):at] + source[at + len(last):at + len(last) + 1]):
            at = source.find(last, at + 1)
        return not source or at >= 0

    @cached_property
    def scripts(self) -> set[str]:
        """The names of the scripts in every package.json."""
        found: set[str] = set()
        for path in self.ends.get("package.json", []):
            try:
                scripts = json.loads(self.text(path) or "{}").get("scripts")
            except (ValueError, AttributeError, RecursionError):
                continue
            found.update(scripts if isinstance(scripts, dict) else ())
        return found

    @cached_property
    def packages(self) -> set[str]:
        """What the manifests name as packages, whose files a page may name."""
        return {package for paths in self.ends.values() for path in paths for package in _leftover_files.dependencies(path, self.text(path) or "")}

    @cached_property
    def recipes(self) -> dict[str, list[str]]:
        kinds = {"make": r"(?:GNU)?[Mm]akefile|.*\.mk", "just": r"\.?[Jj]ustfile|.*\.just"}
        return {tool: [self.text(path) or "" for name, paths in self.ends.items() if re.fullmatch(pattern, name) for path in paths]
                for tool, pattern in kinds.items()}

    def may_have_target(self, tool: str, name: str) -> bool:
        """Whether a makefile or justfile has this target, or might get it from a rule that does not spell it out."""
        spelled = re.compile(rf"^@?(?:[\w./%-]+\s+)*{re.escape(name)}(?:\s+[\w./%$()-]+)*(?:\s+[^:\n]*)?:(?!=)|^alias\s+{re.escape(name)}\s*:=", re.MULTILINE)
        if any(spelled.search(text) for text in self.recipes[tool]):
            return True
        if tool == "just":
            return any(re.search(r"^(?:mod|import)\b", text, re.MULTILINE) for text in self.recipes[tool])
        return self.find(name, [""]) is not None or any(MAKES.search(path) for path in self.files) or any(
            not match["files"] or any(PurePosixPath(file).name not in self.ends for file in match["files"].split())
            for text in self.recipes[tool] for match in OPEN_ENDED.finditer(text))


@dataclass
class Report:
    page: str
    checked: Counter[str] = field(default_factory=Counter)
    findings: list[dict[str, Any]] = field(default_factory=list)
    told: set[tuple[str, int, str]] = field(default_factory=set)

    def add(self, kind: str, line: int, text: str, hint: str | None = None, path: str | None = None) -> None:
        """One finding; `path` names a file that Git may ignore, which then explains why it is not here."""
        if (kind, line, text) not in self.told:
            self.told.add((kind, line, text))
            self.findings.append({"kind": kind, "page": self.page, "line": line, "text": _wording.brief(text, 200), "path": path} | ({"hint": hint} if hint else {}))


def _plain(name: str) -> str:
    """The letters and digits of a heading or an anchor, which every site's way to turn one into the other keeps."""
    return "".join(char for char in unicodedata.normalize("NFKD", unicodedata.normalize("NFKD", name).lower()) if char.isalnum())


def _anchors(text: str) -> set[str] | None:
    """What a link to this page may name, as `_plain` compares it, or None when that can't be told. Sites differ in how they make an anchor
    from a heading, so each likely way counts."""
    if any(len(line) > MAX_LINE for line in _integrity._lines(text)) or ASSEMBLED.search("\n".join(line for _, line, language in _units(text) if not language)):
        return None
    made = {name for match in ANCHOR.finditer(text) for name in match.groups() if name}
    for match in HEADING.finditer(text):
        words = html.unescape(re.sub(r"\{[^{}]*\}\s*$", "", next(filter(None, match.groups()), "")))
        for pictures in ("", r"\1"):
            told = re.sub(r"\[([^\[\]]*)\](?:\([^()\s]*(?:\([^()]*\)[^()\s]*)*\)|\[[^\[\]]*\])", r"\1", re.sub(r"!\[([^\[\]]*)\]\([^()]*\)", pictures, words))
            made |= {told, bare := re.sub(r"</?[A-Za-z][^<>]*>", "", told), re.sub(r":[\w+-]+:", "", bare)}
    return {_plain(name) for name in made}


def _leads_to(anchor: str, anchors: set[str]) -> bool:
    name = re.sub(r"^(?:user-content|markdown-header)-", "", anchor)
    # A heading that comes twice gets a number, which sites count and write in ways of their own.
    return bool(GIVEN.match(name)) or not (plain := _plain(name)) or plain in anchors or _plain(re.sub(r"[-_]?\d+$", "", name)) in anchors


def _link(report: Report, project: Project, text: str, target: str, number: int, bases: list[str]) -> None:
    if re.match(r"[a-z][\w+.-]*:|//|/|\{", target, re.IGNORECASE) or MADE_UP.search(target) or HOSTED.match(target):
        return
    path, _, anchor = unquote(target).partition("#")
    if cited := re.fullmatch(r"(.+?):(\d+)(?:-(\d+))?", path):
        _cite(report, project, cited[1], int(cited[2]), int(cited[3] or cited[2]), number, "", bases)
        return
    path = path.split("?", 1)[0]
    if not path and not anchor:
        return
    report.checked["links"] += 1
    place = report.page
    if path:
        # A link is followed from the page, so a match elsewhere does not help the reader.
        place = posixpath.normpath(posixpath.join(bases[0], path))
        stem = place.removesuffix(".html")
        found = next((name for name in (place, stem + ".md", stem + ".mdx") if project.has(name)), None)
        if found is None:
            # A site follows a link without an ending by its own addresses, which need not be those of the files.
            if "." in path.rsplit("/", 1)[-1] or not {stem.rsplit("/", 1)[-1] + ending for ending in (".md", ".mdx")} & project.ends.keys():
                report.add("broken-link", number, target, project.elsewhere(path), place)
            return
        place, page = found, project.text(found) if found in project.files and found.endswith((".md", ".mdx")) else None
    else:
        page = text
    if anchor and page is not None and not re.fullmatch(r"L\d+(?:C\d+)?(?:-L?\d+(?:C\d+)?)?", anchor):
        anchors = project.anchors(place, page)
        if anchors is not None and not _leads_to(anchor, anchors):
            report.add("broken-link", number, target, "no such heading")


def _cite(report: Report, project: Project, path: str, first: int, last: int, number: int, beside: str, bases: list[str]) -> None:
    shown = f"{path}:{first}" + (f"-{last}" if last != first else "")
    if (found := project.find(path, bases)) is None:
        # Without a folder or an ending that files have, it is as likely a host and its port.
        if "/" in path or (suffix := PurePosixPath(path).suffix.lower()) in _integrity.CODE_SUFFIXES or not suffix or suffix in DATA:
            report.checked["line references"] += 1
            report.add("no-such-file", number, shown, project.elsewhere(path), path)
        return
    if (text := project.text(found)) is None:
        return
    report.checked["line references"] += 1
    lines = _integrity._lines(text)
    if not 1 <= first <= last <= len(lines):
        report.add("no-such-line", number, shown, f"{found} has {len(lines)} lines")
        return
    if not any(line.strip() for line in lines[first - 1:last]):
        report.add("empty-line", number, shown)
        return
    # A name quoted right beside the reference should stand at that place.
    names = {match["name"]: bool(TELLING.search(quoted) or match["call"]) for quoted in INLINE.findall(beside) if (match := NAME.match(quoted))}
    window = "\n".join(lines[max(0, first - 1 - NEAR):last + NEAR])
    if any(re.search(rf"\b{re.escape(name)}\b", window) for name in names):
        return
    for name in (name for name, telling in names.items() if telling):
        if places := [str(at) for at, line in enumerate(lines, 1) if re.search(rf"\b{re.escape(name)}\b", line)]:
            report.add("moved-line", number, f"{shown} beside `{name}`", f"it is at line {_wording.some(places, 4)}")
            return


def _command(report: Report, project: Project, command: str, number: int, bases: list[str]) -> None:
    """Look up what a line of shell runs. `bases` are the folders it may mean, the one it is in first; none once it left the project."""
    command = re.sub(r"^\s*(?:\$|>|#)\s+", "", command).strip()
    for part in re.split(r"\s*(?:&&|\|\||;|\|)\s*", command) if bases else ():
        part = re.sub(r"^(?:\w+=\S+\s+|sudo\s+|time\s+)+", "", part)
        if moved := re.match(r"(?:cd|pushd)\s+[\"']?([^\s\"']+)[\"']?$", part):
            if place := project.find(moved[1], bases) if not moved[1].startswith(("/", "~", "$")) else None:
                bases.insert(0, place.removeprefix("."))
            elif moved[1].rstrip("/").lower() not in project.names:
                bases.clear()
                return
        elif re.match(r"(?:cmake|meson|qmake|autoreconf|\./(?:configure|autogen\S*|bootstrap\S*))(?:\s|$)", part):
            bases.clear()  # It writes the makefile that the next commands use.
            return
        elif MADE_UP.search(part.split(" -- ", 1)[0]):
            continue
        elif match := SCRIPT.match(part):
            name, tool = match["name"], part.split()[0]
            needs = (tool in ("npm", "pnpm") or USUAL.search(name)) if match["run"] else name in ("test", "start") if tool == "npm" else ":" in name
            if needs and any(posixpath.join(base, "package.json") in project.files for base in bases):
                report.checked["commands"] += 1
                if name not in project.scripts and not FILE.match(name):
                    # A project without scripts may well tell its readers what to run in theirs.
                    report.add("no-such-command" if project.scripts else "no-such-name", number, part, f"no package.json has a script {name}")
        elif match := re.match(r"(make|just)\s+(?:-\S+\s+)*([\w./-]+)$", part):
            report.checked["commands"] += 1
            if not project.may_have_target(match[1], match[2]):
                report.add("no-such-command", number, part, f"no {match[1]}file here has {match[2]}")
        elif match := RUNNERS.match(part) or re.match(r"(?P<path>\./[\w./@-]+)", part):
            _run(report, project, part, match["path"], number, bases)
        elif match := TESTS.match(part):
            words = match["rest"].split()
            for before, word in zip(["", *words], words):
                path = word.split("::")[0]
                if not VALUED.match(before) and (FILE.match(path) or FOLDER.match(path)):
                    _run(report, project, part, path, number, bases)


def _run(report: Report, project: Project, command: str, path: str, number: int, bases: list[str]) -> None:
    """Look up a file that a command runs."""
    if NO_PATH.search(path) or path.startswith("./") and any(MAKES.search(name) for name in project.ends) and "." not in path[2:]:
        return
    report.checked["commands"] += 1
    if project.find(path, bases) is None and not project.makes(path):
        # A bare name may be the reader's own file, or a program that an earlier command built.
        sure = "/" in path.removeprefix("./") or path in ("./gradlew", "./mvnw")
        report.add("no-such-command" if sure else "no-such-name", number, command, project.elsewhere(path), path)


def _quoted(report: Report, project: Project, quoted: str, number: int, bases: list[str], own: set[str]) -> None:
    quoted = quoted.strip()
    if MADE_UP.search(quoted) or HOST.match(quoted) or quoted.startswith(("~", "/", "-", "@", "http")):
        return
    if re.match(r"(?:npm|pnpm|yarn|bunx?|make|just|python3?|node|bash|sh|(?:uv|poetry) run|npx|pytest|vitest|jest|mocha)\s|\./", quoted):
        _command(report, project, quoted, number, list(bases))
    elif CITED.fullmatch(quoted):
        return  # Read from the line as a whole.
    elif FOLDER.match(quoted) or (FILE.match(quoted) and ("/" in quoted or PurePosixPath(quoted).suffix.lower() in project.suffixes)):
        found, suffix = project.find(quoted, bases), PurePosixPath(quoted).suffix.lower()
        if found is None and (NO_PATH.search(quoted) or quoted.split("/", 1)[0] in project.packages
                              or PLATFORM.match(quoted) and suffix not in _integrity.CODE_SUFFIXES | DATA):
            return
        report.checked["paths"] += 1
        if found is None and not project.makes(quoted):
            # A file named without a folder may be one of the reader's own.
            report.add("no-such-file" if "/" in quoted else "no-such-name", number, quoted, project.elsewhere(quoted), quoted)
    elif (match := NAME.match(quoted)) and (TELLING.search(quoted) or match["call"]) and "." not in quoted[1:] and not PLATFORM.match(quoted):
        report.checked["names"] += 1
        if not project.knows(match["name"]) and quoted not in own:
            report.add("no-such-name", number, quoted)


def _units(text: str) -> Iterator[tuple[int, str, str]]:
    """Each line with its number and the language of the code block it is in; `` outside one. A line too long to be prose comes empty."""
    fence = language = ""
    blank, listed, indented = True, False, False
    for number, line in enumerate(_integrity._lines(text), 1):
        line = line.removesuffix("\r") if len(line) <= MAX_LINE else ""
        if line.strip():
            # Four spaces make code of a line after a blank one, except in a list, whose paragraphs stand as far in.
            listed = not indented and bool(re.match(r"\s*(?:[-*+]|\d+[.)])\s", line)) or listed and (line[0].isspace() or not blank)
            indented = line.startswith(("    ", "\t")) and not listed and (blank or indented)
        blank = not line.strip()
        match = FENCE.match(line) if fence or not indented else None
        if fence:
            if match and match[1].startswith(fence) and not match[2]:
                fence = ""
            else:
                yield number, line, language or "text"
        elif match:
            fence, language = match[1], match[2].lower()
        else:
            yield number, line, "text" if indented else ""


def uncommented(text: str) -> str:
    """The page without its comments, on the same lines, nor the table of thanks that a bot keeps, whose links lead nowhere by design."""
    kept, at = [], 0
    while (start := text.find("<!--", at)) >= 0:
        close = "ALL-CONTRIBUTORS-LIST:END -->" if text.startswith("<!-- ALL-CONTRIBUTORS-LIST:START", start) else "-->"
        if (end := text.find(close, start + 4)) < 0:
            break
        kept += [text[at:start], "\n" * text.count("\n", start, end)]
        at = end + len(close)
    return "".join(kept) + text[at:]


def _targets(lines: dict[int, str]) -> Iterator[tuple[int, str]]:
    """Where the links of a page's prose lead, with their lines. The words of a link may run over two."""
    if not lines:
        return
    prose = [CODE.sub(lambda match: " " * len(match[0]), lines.get(number, "")) for number in range(1, max(lines) + 1)]
    starts = list(accumulate((len(line) + 1 for line in prose), initial=0))
    text = "\n".join(prose)
    for match in sorted((match for pattern in (LINK, DEFINED, SOURCED) for match in pattern.finditer(text)), key=re.Match.start):
        group = 1 if match[1] is not None else 2
        yield bisect_right(starts, match.start(group)), match[group].strip()


def check_page(project: Project, page: str, text: str) -> Report:
    report = Report(page)
    if long := sum(len(line) > MAX_LINE for line in _integrity._lines(text)):
        project.gaps.append(f"{page}: {_wording.plural(long, 'line')} of more than {MAX_LINE:,} characters.")
    folder = posixpath.dirname(page) if page in project.files else ""
    bases, shell = [folder, ""], [folder, ""]
    lines, previous = {}, ""
    instructions = INSTRUCTIONS.search(page.replace("\\", "/"))
    for number, line, language in _units(uncommented(text)):
        if instructions:
            for match in RETIRED_SKILL.finditer(line):
                report.checked["commands"] += 1
                report.add("retired-skill", number, match[0], f"use {match[1]}nicodeen:user-testing")
        if language and not previous:
            shell = [folder, ""]
        previous = language
        if language in SHELLS:
            _command(report, project, line, number, shell)
        elif not language:
            lines[number] = line
    for number, target in _targets(lines):
        _link(report, project, text, target, number, bases)
    own = {quoted for line in lines.values() if re.match(r"\s*#", line) for quoted in INLINE.findall(line)}
    for number, line in lines.items():
        plain = LINK.sub("]", DEFINED.sub("", line))
        before = 0
        for match in CITED.finditer(plain) if re.search(r"[\w\]]:\d", plain) else ():
            if not HOST.match(match["path"]) and not MADE_UP.search(match["path"]):
                start = max(before, *(plain.rfind(mark, 0, match.start()) for mark in (". ", "; ", "| ")))
                after = ends.start() if (ends := BREAK.search(plain, match.end())) else len(plain)
                _cite(report, project, match["path"], int(match["first"]), int(match["last"] or match["first"]), number, plain[start:after], bases)
            before = match.end()
        for quoted in INLINE.findall(plain):
            _quoted(report, project, quoted, number, bases, own)
    return report


def _instructions(project: Project, page: str, text: str, report: Report) -> dict[str, Any]:
    """What an agent's instruction file costs, which rules a hook could hold, and imports that lead nowhere."""
    lines = _integrity._lines(text)
    for number, line, language in _units(text):
        for name in re.findall(r"(?:^|\s)@((?:\.{0,2}/|~/)?[\w./-]+\.\w+)", re.sub(r"`[^`]*`", "", line)) if not language else ():
            if name.startswith(("~", "/")):
                continue
            report.checked["imports"] += 1
            if not project.has(posixpath.normpath(posixpath.join(posixpath.dirname(page), name))):
                report.add("broken-import", number, "@" + name, project.elsewhere(name))
    hooks = [{"line": number, "text": _wording.brief(line, 200), "option": option} for number, line, language in _units(text) if not language
             for option, pattern in HOOKS if pattern.search(line)]
    return {"page": page, "lines": len(lines), "bytes": len(text.encode()), "long": len(lines) > READ_LINES, "could_be_hooks": hooks}


def _for_codex(instructions: list[dict[str, Any]]) -> int:
    """The most bytes of AGENTS.md files that Codex would read in one folder: that folder's own and those above it."""
    sizes = {posixpath.dirname(item["page"]): item["bytes"] for item in sorted(instructions, key=lambda item: "override" in item["page"])
             if re.search(r"(?:^|/)AGENTS(?:\.override)?\.md$", item["page"])}  # An override takes the place of the file beside it.
    return max((sum(size for above, size in sizes.items() if not above or f"{folder}/".startswith(above + "/")) for folder in sizes), default=0)


def _twice(texts: dict[str, str]) -> list[dict[str, Any]]:
    """Rules that stand in more than one instruction file, where one can go stale without the other."""
    seen: dict[str, tuple[str, int]] = {}
    found = []
    for page, text in texts.items():
        for number, line, language in _units(text):
            rule = " ".join(re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", line).split())
            if language or len(rule) < 40 or rule.startswith(("#", "|")):
                continue
            if (first := seen.setdefault(rule.lower(), (page, number)))[0] != page:
                found.append({"page": page, "line": number, "text": _wording.brief(rule, 200), "also": f"{first[0]}:{first[1]}"})
    return found


def ignored(root: Path, names: list[str]) -> set[str]:
    """Paths the project ignores, which only exist after a build or on one machine."""
    if not names or _provenance.git(root, "rev-parse", "--git-dir", check=False) is None:
        return set()
    out = _provenance.git_bytes(root, "check-ignore", "-z", "--stdin", "--no-index", data="\0".join(names).encode(), check=False)
    return set((out or b"").decode("utf-8", "replace").split("\0"))


def check(root: Path, pages: list[Path]) -> dict[str, Any]:
    project = Project(root)
    if not pages:
        named = [root / name for name in sorted(project.files) if (INSTRUCTIONS.search(name) or GUIDES.search(name)) and not HISTORY.search(name)]
        # One file under two names, such as CLAUDE.md linked to AGENTS.md, is read once.
        pages = sorted({path.resolve(): path for path in sorted(named, key=lambda path: not path.is_symlink())}.values())
    texts: dict[str, str] = {}
    for path in pages:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        texts[path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)] = text
    checked: Counter[str] = Counter()
    findings: list[dict[str, Any]] = []
    instructions = []
    for page, text in texts.items():
        report = check_page(project, page, text)
        if INSTRUCTIONS.search(page):
            instructions.append(_instructions(project, page, text, report))
        checked.update(report.checked)
        findings += sorted(report.findings, key=itemgetter("line"))
    gone = ignored(root, sorted({item["path"] for item in findings if item["path"]}))
    findings = [item for item in findings if item.pop("path") not in gone]
    kept = _leftovers.fair(findings, SHOWN, itemgetter("kind"))
    twice = _twice({page: texts[page] for page in texts if INSTRUCTIONS.search(page)})
    return {"success": True, "pages": list(texts), "checked": dict(checked), "findings": kept, "counts": dict(Counter(item["kind"] for item in findings)),
            "more": len(findings) - len(kept), "instructions": instructions, "said_twice": twice[:20], "more_said_twice": max(0, len(twice) - 20),
            "for_codex": (size := _for_codex(instructions)), "too_much_for_codex": size > READ_BYTES, "gaps": _leftovers.few(project.gaps, 10)}


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        return [report["error"]]
    if not report["pages"]:
        return ["No README, guide or instruction file was found here, so nothing was read. Name the pages to check."]
    checked = ", ".join(_wording.plural(count, what.removesuffix("s")) for what, count in report["checked"].items()) or "nothing"
    lines = [f"{_wording.plural(len(report['pages']), 'page')}, looked up {checked}."]
    page = None
    for item in (item for item in report["findings"] if item["kind"] != "no-such-name"):
        if item["page"] != page:
            page = item["page"]
            lines += ["", page]
        lines.append(f"  {item['line']}: [{item['kind']}] {item['text']}" + (f" ({item['hint']})" if item.get("hint") else ""))
    names = [item for item in report["findings"] if item["kind"] == "no-such-name"]
    if not report["checked"]:
        lines.append("Nothing on these pages could be looked up here, so this says nothing about them.")
    elif page is None and set(report["checked"]) - {"names"}:
        lines.append(("Apart from the names below, every" if names else "Every") + " path, link, line and command leads somewhere.")
    if names:
        lines += ["", "Names the code never uses, which is fine when they belong to another program",
                  *(f"  {item['page']}:{item['line']}: {item['text']}" for item in names)]
    shown = Counter(item["kind"] for item in report["findings"])
    if report["more"]:
        lines.append(f"{report['more']} more not shown: " + ", ".join(f"{count - shown[kind]} {kind}" for kind, count in report["counts"].items() if count > shown[kind]) + ".")
    for item in report["instructions"]:
        lines += ["", f"{item['page']}: {_wording.plural(item['lines'], 'line')}" + (f", over the {READ_LINES} that agents follow well" if item["long"] else ""),
                  *(f"  {rule['line']}: a hook can hold this ({rule['option']}): {rule['text']}" for rule in item["could_be_hooks"])]
    if report["too_much_for_codex"]:
        lines.append(f"Codex reads {READ_BYTES // 1024} KiB of AGENTS.md files and leaves out the rest: here they come to {report['for_codex'] / 1024:.0f} KiB.")
    lines += [f"  {item['page']}:{item['line']} repeats {item['also']}" for item in report["said_twice"]]
    lines += [f"  {report['more_said_twice']} more repeat another file."] if report["more_said_twice"] else []
    return lines + [f"Not covered: {gap}" for gap in report["gaps"]]


def run(args: argparse.Namespace) -> int:
    try:
        root = _storage.listed(_storage.resolve_path(args.target_dir))
        pages = [_storage.resolve_path(name) for name in args.files]
        report = check(root, pages)
    except (OSError, ValueError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(_wording.shown(report), 0 if report["success"] else 1, text=_text)
