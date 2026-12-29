"""How long a project waits with new releases, as the files of its package managers say, so that nobody plans to move to one that an install refuses.

What a user set for themselves outside the project is not read. An install then stops with the word of the package manager.
"""

from __future__ import annotations

import datetime
import fnmatch
import posixpath
import re
from collections.abc import Collection, Iterator
from typing import Any, NamedTuple

from . import package_files as _files
from . import package_rows as _rows
from . import version_ranges as _ranges

Span = datetime.timedelta | datetime.datetime | None  # How old a release has to be, the moment after which none counts, or no waiting at all.
SECONDS = {"ms": 0.001, "s": 1, "sec": 1, "second": 1, "m": 60, "min": 60, "minute": 60, "h": 3600, "hr": 3600, "hour": 3600, "d": 86400, "day": 86400, "w": 604800, "wk": 604800, "week": 604800}
# For each file the ecosystem, the path to the setting, the unit of a number that names none, and the path to the packages that it does not hold for.
PLACES = {
    "pnpm-workspace.yaml": [("npm", "minimumReleaseAge", "m", "minimumReleaseAgeExclude")], ".yarnrc.yml": [("npm", "npmMinimalAgeGate", "m", "npmPreapprovedPackages")],
    ".npmrc": [("npm", "min-release-age", "d", "min-release-age-exclude"), ("npm", "before", "", "min-release-age-exclude"), ("npm", "minimum-release-age", "m", "minimum-release-age-exclude")],
    "bunfig.toml": [("npm", "install.minimumReleaseAge", "s", "install.minimumReleaseAgeExcludes")], "uv.toml": [("pypi", "exclude-newer", "", "exclude-newer-package")],
    "pyproject.toml": [("pypi", "tool.uv.exclude-newer", "", "tool.uv.exclude-newer-package"), ("pypi", "tool.pdm.resolution.exclude-newer", "", "tool.pdm.resolution.exclude-newer-override")],
    "pdm.toml": [("pypi", "strategy.exclude-newer", "", "")], "poetry.toml": [("pypi", "solver.min-release-age", "d", "solver.min-release-age-exclude")]}
LONGEST = datetime.timedelta(days=36500)  # A hundred years, which no release is older than. Python counts no further back than the year 1.
BELOW = {".yarnrc.yml", "uv.toml", "pyproject.toml"}  # Those that an install in a folder below goes by too.


class Wait(NamedTuple):
    """One such setting."""

    ecosystem: str
    file: str
    key: str
    span: Span
    but: tuple[tuple[str, Span], ...]  # What holds instead for some packages, by a name or a pattern, which may go on with the versions that are meant.


def _span(value: object, unit: str) -> Span:
    """What one value says; ValueError where nobody understands it."""
    text = str(value).strip().lower()
    if text in ("", "0", "false", "none", "null"):
        return None
    if iso := re.fullmatch(r"p((?:\d+[wd])*)(?:t((?:\d+[hms])+))?", text):
        text = "".join(filter(None, iso.groups()))
    text += unit if re.fullmatch(r"[\d.]+", text) else ""
    parts = [(float(count), SECONDS.get(word) or SECONDS.get(word.removesuffix("s"))) for count, word in re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+)", text)]
    try:
        if parts and all(seconds for _, seconds in parts) and not re.sub(r"\d+(?:\.\d+)?\s*[a-z]+|[\s,]", "", text):
            return datetime.timedelta(seconds=sum(count * (seconds or 0) for count, seconds in parts))
        moment = datetime.datetime.fromisoformat(text.upper())
    except OverflowError as exc:
        raise ValueError("is no time") from exc
    return moment if moment.tzinfo else moment.replace(tzinfo=datetime.UTC)


def _npmrc(text: str) -> dict[str, Any]:
    """The lines of an .npmrc as a map; `name[]` adds to a list."""
    found: dict[str, Any] = {}
    for line in text.splitlines():
        key, _, value = (part.strip().strip("\"'") for part in re.split(r"(?:^|\s)[;#]", line)[0].partition("="))
        if key.endswith("[]"):
            found.setdefault(key[:-2], []).append(value)
        else:
            found[key] = value
    return found


def _at(data: object, path: str) -> object:
    for key in path.split("."):
        data = data.get(key) if isinstance(data, dict) else None
    return data


def read(file: str, text: str) -> Iterator[tuple[str, Wait | None]]:
    """The settings of one file by their names; None for one that nobody understands."""
    name = posixpath.basename(file)
    data = _npmrc(text) if name == ".npmrc" else _files.parsed(file, text)
    for ecosystem, path, unit, others in PLACES[name]:
        key, value, spared = path.rpartition(".")[2], _at(data, path), _at(data, others)
        try:
            span = None if value is None else _span(value, unit)
            but = ([(name, _span(item, unit)) for name, item in spared.items()] if isinstance(spared, dict)
                   else [(str(item), None) for item in (spared if isinstance(spared, list) else filter(None, [spared]))])
        except ValueError:
            yield key, None
            continue
        if span or any(other for _, other in but):
            yield key, Wait(ecosystem, file, key, span, tuple(but))


def _meant(pattern: str, ecosystem: str, name: str, number: str) -> bool:
    """Whether a line such as `@acme/*`, `webpack@5.102.1` or `some_package` means a version of a package."""
    at = pattern.rfind("@")
    bare, versions = (pattern[:at], pattern[at + 1:].removeprefix("npm:")) if at > 0 else (pattern, "")
    return fnmatch.fnmatchcase(name, _rows.python_name(bare) if ecosystem == "pypi" else bare) and (not versions or _ranges.allows("npm", versions, number) is True)


def refuses(waits: Collection[Wait], package: tuple[str, str], number: str, at: str, now: datetime.datetime, folders: Collection[str]) -> str:
    """Why an install in one of these folders passes over a version that came out at that moment; nothing where it does not."""
    ecosystem, name = package
    for wait in waits:
        place = posixpath.dirname(wait.file)
        if wait.ecosystem != ecosystem or not any(place in (_files.above(folder) if posixpath.basename(wait.file) in BELOW else (folder,)) for folder in folders):
            continue
        span = next((span for pattern, span in wait.but if _meant(pattern, ecosystem, name, number)), wait.span)
        newest = now - min(span, LONGEST) if isinstance(span, datetime.timedelta) else span
        if newest and datetime.datetime.fromisoformat(at) > newest:
            return f"it came out on {at[:16].replace('T', ' ')} UTC, and {wait.key} in {wait.file} takes nothing newer than {newest.astimezone(datetime.UTC).strftime('%Y-%m-%d %H:%M')} UTC"
    return ""
