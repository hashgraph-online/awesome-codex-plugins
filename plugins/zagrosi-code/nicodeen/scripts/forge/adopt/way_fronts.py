"""Find what stands in front of all pages of an app, as its settings or its router say, and mark the ways in behind it."""

from __future__ import annotations

from collections.abc import Callable
import re
from typing import NamedTuple

from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from .way import Project, Way, some


class Front(NamedTuple):
    """Where an app says what stands in front of its pages."""
    files: re.Pattern[str]
    says: Callable[[str], bool]  # Whether a file does,
    holds: Callable[[str], bool]  # and whether it also does without an answer from the environment.
    how: str
    needs: Callable[[str], bool] | None  # What another file has to say for that: settings of a bundler reach only the pages whose router takes them.


# An address of "/" or "./" and one of another server say nothing, and `import.meta.env.BASE_URL` what Vite's own settings say, `process.env.BASE_URL` what those of Vue's tools do.
_Q = r"[\"'`]"
_BUILT = r"(?:import\.meta|process)\.env\.BASE_URL\b(?!\s*\+)"
_SAYS = rf"(?![\s{{]*(?:{_BUILT}|(?:{_Q}(?:\.?/)?{_Q}|false\b|null\b|undefined\b)\s*(?![\s+.?|&\[])|[^,\n{{}}]{{0,200}}https?:))"
_HOLDS = rf"{_SAYS}(?!(?=[^,\n]*\benv\b)(?![^,\n]*{_Q}/[\w$]))"  # `process.env.BASE_PATH || ""` puts nothing there where that is not set.
_SHORT = r"[,}](?![^{}\n]{0,200}\}?\s*(?:from\b|=))"  # `{ basePath, … }`, and not `import { basename, join } from "path"`
_OWN = r"(?<![\w$.])"  # A key, and not what an object has under it: `if (config.basePath) { env.BASE = config.basePath }`
_OPTIONS = r"\s*,\s*\{(?:[^{}]{0,200}\{[^{}]{0,200}\}){0,3}[^{}]{0,200}"
_TAKES = rf"\b(?:createWeb\w*History\s*\(|base(?:name|path)?\s*[=:])[\s{{]*{_BUILT}"
_WHOLE = r"(?:\bdefine\w*Config\s*\(|\bexport\s+default|=|(?<![\w$.])\$\w+\s*:)(?=\s*\{)"  # The settings themselves, and not what they give to a plugin.
_KEY = re.compile(r"([\"'])([\w$]+)\1(?=\s*:)")  # `"app": {`


def _fits(pattern: str, *words: str) -> Callable[[str], bool]:
    """Whether a text holds what a pattern says. Where one of some words has to stand in it for that, most files are passed over without the pattern."""
    search = re.compile(pattern, re.MULTILINE).search
    return lambda text: (not words or any(word in text for word in words)) and bool(search(text))


def _sets(key: str, holder: str, says: str) -> Callable[[str], bool]:
    """Whether settings give a key another value than the root in the object behind a name itself, and not in one that this holds: `app: { head: { … }, baseURL: "/shop" }`.
    An object that can't be read, `app: live ? { … } : {}`, counts where the file has such a key."""
    held, named, value = re.compile(rf"{holder}\s*"), re.compile(rf"\b{key}\b"), re.compile(says)

    def found(text: str) -> bool:
        if not named.search(text):
            return False
        code = _scanned_code.Code(_KEY.sub(r" \2 ", text), ".ts")
        read = [code.setting(match.end(), key) if code.bare.startswith("{", match.end()) else (None, False) for match in held.finditer(code.bare)]
        return any(value.match(text, place[0]) if place else not sure for place, sure in read)
    return found


def _rows(says: str) -> tuple[tuple[str, Callable[[str], bool], str, str], ...]:
    return (
        *((rf"(?:^|/)(?:{names})\.config\.[cm]?[jt]s$", _fits(rf"(?<!\$\{{){_OWN}{key}(?:{_Q}(?=\s*:))?\s*(?:{_SHORT}|:{says})"), f"read {key}", needs) for names, key, needs in (
            ("next", "basePath", ""), ("vite|react-router|remix", "basename", ""), ("vite", "base", _TAKES), ("vue", "publicPath", _TAKES))),
        *((rf"(?:^|/){name}\.config\.[cm]?[jt]s$", _sets(key, holder, says), f"read {key}", "") for name, key, holder in (
            ("nuxt", "baseURL", r"(?<![\w$.])app\s*[:=](?![=>])"), ("nuxt", "base", r"(?<![\w$.])router\s*[:=](?![=>])"), ("app", "baseURL", r"(?<![\w$.])server\s*[:=](?![=>])"),
            ("svelte", "base", r"(?<![\w$.])paths\s*[:=](?![=>])"), ("astro", "base", _WHOLE), ("nitro", "baseURL", _WHOLE))),
        (r"\.[cm]?[jt]sx?$", _fits(
            rf"<\w*Router\b[^<>]{{0,300}}\bbase(?:name|path)?\s*={says}|\bAPP_BASE_HREF\s*,\s*use(?:Value|Factory)\s*:(?![^;]{{0,200}}\bgetBaseHref){says}|\bcreateWeb\w*History\s*\((?!\s*\)){says}"
            rf"|(?:\bcreate\w*Router\s*\([^()\[\]{{}}]{{0,200}}|[\])]){_OPTIONS}{_OWN}basename{_Q}?\s*(?:{_SHORT}|:{says})"
            rf"|\b(?:createRouter|new\s+(?:Vue)?Router)\s*\(\s*\{{[^{{}}]{{0,300}}\bbase(?:path)?{_Q}?\s*:{says}", "basename", "createWeb", "Router", "APP_BASE_HREF"), "read what the router is given", ""))


FRONTS = tuple(Front(re.compile(files), says, holds, how, _fits(needs, "BASE_URL") if needs else None) for (files, says, how, needs), (_, holds, *_) in zip(_rows(_SAYS), _rows(_HOLDS)))


def fronts(project: Project, ways: list[Way]) -> tuple[list[Way], list[str]]:
    """These ways in, with a mark on those behind an address that stands in front of their app, and the lines that name where to read it."""
    sources, modules, lines = project.sources, project.sources.modules, []
    for front in FRONTS:
        settings = "config" in front.files.pattern
        files = [name for name in sources.code if front.files.search(name) and not project.aside(name)]
        told: dict[str, list[str]] = {}  # The files that say it, and those whose app that is: settings can take theirs from another file.
        for name in files:
            for one in [name] if not settings or front.says(project.text(name)) else dict.fromkeys([*modules.taken(name), *modules.required(name)]):
                if front.says(sources.code[one]) and front.says(project.text(one)):  # And not only in a comment.
                    told.setdefault(one, []).append(name)
        if not told or front.needs and not any(front.needs(text) for text in sources.code.values()):
            continue
        lines.append(f"Addresses that all pages have in front are not in this list: {front.how} in {some(list(told))}.")
        folders = {name.rpartition("/")[0] for name in (files if settings else project.manifests) if settings or name.endswith("package.json")}
        behind = {way: _home(way.file, folders) for way in ways if way.kind == "page" or settings and not front.needs and _is_placed(project, way)}
        apps = {_home(name, folders) for one, names in told.items() if front.holds(project.text(one)) for name in names}
        if apps and not apps.intersection(behind.values()):
            apps = {None}  # The settings stand beside the app.
        ways = [way._replace(unsure=True) if way in behind and behind[way] in apps else way for way in ways]
    return ways, lines


def _home(file: str, folders: set[str]) -> str | None:
    """The nearest of some folders around a file."""
    return max((folder for folder in folders if not folder or file.startswith(f"{folder}/")), key=len, default=None)


def _is_placed(project: Project, way: Way) -> bool:
    """Whether a framework gives a route its address by the place of its file, or by the list in its settings."""
    return way.kind in ("route", "webhook") and (way.file in project.sources.listed or any(place not in _route_files.HOSTS for place, _, _ in _route_files.placed(way.file, project.sources.settings)))
