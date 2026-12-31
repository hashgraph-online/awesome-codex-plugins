"""Which versions a range allows, read as npm, pip and Poetry read it: the one place that understands version ranges.

An ecosystem is `npm`, `pypi` (PEP 440, which uv, PDM and requirements files write too) or `poetry` (PEP 440 with `^`, `~` and
`||`). `allows` answers True, False or None: None means that the text is no range or no version, so "cannot tell" never reads as
"no". `tests/fixtures/packages/ranges.json` holds what the real tools answer.
"""

from __future__ import annotations

import functools
import operator
import re
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass, field, replace
from typing import Any, NamedTuple

# Longer text is no version or range that a person wrote, and a limit keeps every pattern below quick.
LONGEST = 2_000
COMPARE: dict[str, Callable[[Any, Any], bool]] = {
    "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "=": operator.eq}
NUMBER = r"(?:0|[1-9][0-9]*)"
NPM_LABEL = rf"(?:{NUMBER}|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)"
NPM_SUFFIX = rf"(?:-({NPM_LABEL}(?:\.{NPM_LABEL})*))?(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?"
NPM_VERSION = re.compile(rf"v?({NUMBER})\.({NUMBER})\.({NUMBER}){NPM_SUFFIX}")
NPM_PART = rf"({NUMBER}|[xX*])"
NPM_COMPARATOR = re.compile(rf"(\^|~>?|[<>]=?|=?)v?{NPM_PART}(?:\.{NPM_PART}(?:\.{NPM_PART}{NPM_SUFFIX})?)?")
NPM_SPACED = re.compile(r"(\^|~>?|[<>]=?|=)\s+")
PYTHON_VERSION = re.compile(
    r"v?(?:([0-9]+)!)?([0-9]+(?:\.[0-9]+)*)(?:[-_.]?(alpha|beta|preview|pre|rc|a|b|c)[-_.]?([0-9]+)?)?"
    r"(?:-([0-9]+)|[-_.]?(post|rev|r)[-_.]?([0-9]+)?)?(?:[-_.]?(dev)[-_.]?([0-9]+)?)?(?:\+([a-z0-9]+(?:[-_.][a-z0-9]+)*))?", re.I)
PYTHON_LABELS = {"alpha": "a", "beta": "b", "c": "rc", "pre": "rc", "preview": "rc"}
NUMBERED = re.compile(r"[^-]*-[a-zA-Z]+[.-]?[0-9]+(?:\+.*)?")  # `5.0.0-beta.25`, and no snapshot that is named after a commit or a day.
PYTHON_CLAUSE = re.compile(r"(===|~=|==|!=|<=|>=|<|>)\s*(\S+)")
POETRY_CLAUSE = re.compile(r"(\^|~=|~|===|==|!=|<=|>=|<|>|=)?(\S+)")
POETRY_SPACED = re.compile(r"(\^|~=|~|===|==|!=|<=|>=|<|>|=)\s+")


@dataclass(frozen=True, order=True, slots=True)
class Version:
    """One version, compared by `key` and then by `tail`, npm's build or Python's local label. So 2.0 and 2.0.0 are the same one on PyPI."""

    key: tuple
    release: tuple[int, ...] = field(compare=False)
    early: bool = field(default=False, compare=False)
    post: bool = field(default=False, compare=False)
    epoch: int = field(default=0, compare=False)
    tail: tuple = ()
    text: str = field(default="", compare=False)


class Clause(NamedTuple):
    """One comparison of a range; `prefix` is Python's `==1.2.*`."""

    sign: str
    bound: Version
    prefix: bool = False


def _labels(text: str | None) -> tuple:
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in re.split(r"[-_.]", text)) if text else ()


def _npm(release: tuple[int, ...], label: str | None = None, build: str | None = None, text: str = "") -> Version:
    early = tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in label.split(".")) if label else ()
    return Version((*release, (0, *early) if label else (1,)), release, bool(label), tail=_labels(build), text=text)


def _python(match: re.Match[str]) -> Version:
    epoch, release, label, number, post_only, post, post_number, dev, dev_number, local = match.groups()
    numbers = tuple(map(int, release.split(".")))
    significant = numbers
    while significant and not significant[-1]:
        significant = significant[:-1]
    has_post = bool(post or post_only)
    letter = PYTHON_LABELS.get(label.lower(), label.lower()) if label else ""
    # A version with only a dev label comes before its pre-releases, any other without a pre-release label after them.
    early = (1, letter, int(number or 0)) if label else (0,) if dev and not has_post else (2,)
    after = (1, int(post_only or post_number or 0)) if has_post else (0,)
    key = (int(epoch or 0), significant, early, after, (0, int(dev_number or 0)) if dev else (1,))
    tail = tuple((1, int(part), "") if part.isdigit() else (0, 0, part.lower()) for part in re.split(r"[-_.]", local)) if local else ()
    return Version(key, numbers, bool(label or dev), has_post, int(epoch or 0), tail, match[0])


@functools.lru_cache(maxsize=16_384)
def parse(ecosystem: str, text: str) -> Version | None:
    """The version that a text names, or None when it names none."""
    text = text.strip()
    if len(text) > LONGEST:
        return None
    if ecosystem == "npm":
        match = NPM_VERSION.fullmatch(text)
        return _npm(tuple(map(int, match.groups()[:3])), match[4], match[5], text) if match else None
    match = PYTHON_VERSION.fullmatch(text)
    return _python(match) if match else None


def _raised(numbers: tuple[int, ...], index: int) -> tuple[int, ...]:
    """The first release after all those that start with the same numbers up to `index`."""
    return (*numbers[:index], numbers[index] + 1, *(0 for _ in numbers[index + 1:]))


def _caret(numbers: tuple[int, ...]) -> int:
    """The number that `^` holds still: the first that is not zero, or else the last one written."""
    return next((index for index, number in enumerate(numbers) if number), len(numbers) - 1)


def _npm_clauses(sign: str, parts: Iterable[str | None], label: str | None) -> list[Clause]:
    """Spell `^`, `~`, `x` and short versions out as the comparisons that npm makes of them."""
    given: tuple[int, ...] = ()
    for part in parts:
        if part is None or part in "xX*":
            break
        given += (int(part),)
    if not given:
        return [Clause("<", _npm((0, 0, 0), "0"))] if sign in ("<", ">") else []
    full, floor = len(given) == 3, (*given, 0, 0)[:3]

    def below(index: int) -> Clause:
        return Clause("<", _npm(_raised(floor, index), "0"))

    start = Clause(">=", _npm(floor, label if full else None))
    if sign == "^":
        return [start, below(_caret(given))]
    if sign in ("~", "~>"):
        return [start, below(min(1, len(given) - 1))]
    if full:
        return [Clause(sign or "=", _npm(floor, label))]
    last = len(given) - 1
    if sign in ("", "="):
        return [start, below(last)]
    return {">=": [start], ">": [Clause(">=", _npm(_raised(floor, last)))], "<=": [below(last)], "<": [Clause("<", _npm(floor, "0"))]}[sign]


def _npm_range(text: str) -> list[list[Clause]] | None:
    groups = []
    for option in text.split("||"):
        ends = re.split(r"\s+-\s+", option.strip())
        words = ends if len(ends) == 2 else NPM_SPACED.sub(r"\1", option).split()
        found = [match for word in words if (match := NPM_COMPARATOR.fullmatch(word))]
        if len(ends) > 2 or len(found) < len(words) or len(ends) == 2 and any(match[1] for match in found):
            return None
        if any(re.search(r"[xX*]\.[0-9]", word) for word in words):  # `1.x.3`: npm stopped reading it, and no one can say what it means.
            return None
        signs = (">=", "<=") if len(ends) == 2 else (match[1] for match in found)
        groups.append([clause for sign, match in zip(signs, found) for clause in _npm_clauses(sign, match.groups()[1:4], match[5])])
    # Beside an option that allows everything npm forgets the others, and with them the pre-releases that they name.
    start = _npm((0, 0, 0)).key
    return [[]] if any(all(sign == ">=" and bound.key == start for sign, bound, _ in group) for group in groups) else groups


def _python_clauses(sign: str, text: str) -> list[Clause] | None:
    if sign == "===":
        return [Clause(sign, Version((), (), text=text.lower()))]
    prefix = text.endswith(".*")
    match = PYTHON_VERSION.fullmatch(text[:-2] if prefix else text)
    bound = _python(match) if match else None
    plain = bool(match) and not any(match.groups()[2:])
    if bound is None or (prefix and not plain) or ((prefix or bound.tail) and sign not in ("==", "!=")):
        return None
    if sign != "~=":
        return [Clause(sign, bound, prefix)]
    if len(bound.release) < 2:
        return None
    return [Clause(">=", bound), Clause("==", replace(bound, release=bound.release[:-1]), True)]


def _pypi_range(text: str) -> list[list[Clause]] | None:
    group: list[Clause] = []
    for part in filter(None, map(str.strip, text.split(","))):
        match = PYTHON_CLAUSE.fullmatch(part)
        clauses = _python_clauses(match[1], match[2]) if match else None
        if clauses is None:
            return None
        group += clauses
    return [group]


def _poetry_range(text: str) -> list[list[Clause]] | None:
    groups = []
    for option in re.split(r"\|\|?", text):
        group: list[Clause] = []
        for word in filter(None, re.split(r"[,\s]+", POETRY_SPACED.sub(r"\1", option.strip()))):
            if word == "*":
                continue
            match = POETRY_CLAUSE.fullmatch(word)
            sign = match[1] if match else None
            clauses = _python_clauses({"^": ">=", "~": ">=", "=": "=="}.get(sign or "=", sign or "=="), match[2]) if match else None
            if clauses is None:
                return None
            if sign in ("^", "~"):
                numbers = clauses[0].bound.release
                numbers = _raised(numbers, _caret(numbers) if sign == "^" else min(1, len(numbers) - 1))
                clauses += _python_clauses("<", f"{clauses[0].bound.epoch}!{'.'.join(map(str, numbers))}") or []
            group += clauses
        groups.append(group)
    return groups


READERS = {"npm": _npm_range, "pypi": _pypi_range, "poetry": _poetry_range}


@functools.lru_cache(maxsize=4_096)
def _range(ecosystem: str, text: str) -> list[list[Clause]] | None:
    return READERS[ecosystem](text.strip()) if len(text) <= LONGEST else None


def _python_holds(clause: Clause, version: Version) -> bool:
    sign, bound, prefix = clause
    if sign == "===":
        return version.text.lower() == bound.text
    if sign in ("==", "!="):
        if prefix:
            width = len(bound.release)
            same = version.epoch == bound.epoch and (*version.release, *(0 for _ in range(width)))[:width] == bound.release
        else:
            same = version.key == bound.key and (not bound.tail or version.tail == bound.tail)
        return same is (sign == "==")
    # `<2.0` leaves out the pre-releases of 2.0, and `>2.0` its post-releases.
    if version.key[:2] == bound.key[:2] and not (bound.early or bound.post) and (version.early if sign == "<" else version.post and sign == ">"):
        return False
    return COMPARE[sign](version.key, bound.key)


def _npm_holds(group: list[Clause], version: Version) -> bool:
    if not all(COMPARE[clause.sign](version.key, clause.bound.key) for clause in group):
        return False
    # npm takes a pre-release only where the range names one of the same version.
    return not version.early or any(clause.bound.early and clause.bound.release == version.release for clause in group)


def allows(ecosystem: str, text: str, version: str) -> bool | None:
    """Whether a range allows a version; None when either cannot be read."""
    groups, parsed = _range(ecosystem, text), parse(ecosystem, version)
    if groups is None or parsed is None:
        return None
    if ecosystem == "npm":
        return any(_npm_holds(group, parsed) for group in groups)
    return any(all(_python_holds(clause, parsed) for clause in group) for group in groups)


def suits(ecosystem: str, ranges: Iterable[str], version: str) -> bool:
    """Whether a package that asks for another one in any of these ranges works with this version of it; one that cannot be read holds nobody back.

    A pre-release counts as the version that it leads to as well: somebody chose it, and the tools differ about what then still fits.
    """
    parsed = parse(ecosystem, version)
    whole = f"{parsed.epoch}!" * bool(parsed.epoch) + ".".join(map(str, parsed.release)) if parsed and parsed.early else version
    return any(allows(ecosystem, text, each) is not False for text in ranges for each in (version, whole))


def readable(ecosystem: str, text: str) -> bool:
    """Whether a text is a range at all, and no tag, address or path."""
    return _range(ecosystem, text) is not None


def early(ecosystem: str, version: str, has: str = "") -> bool:
    """Whether a version is a pre-release, and none that goes on from `has`, a pre-release of the same release that somebody chose."""
    parsed, chosen = parse(ecosystem, version), parse(ecosystem, has) if has else None
    if parsed is None or not parsed.early:
        return False
    along = chosen is not None and chosen.early and chosen.release == parsed.release
    return not along or ecosystem == "npm" and not (NUMBERED.fullmatch(version) and NUMBERED.fullmatch(has))


def newest_first(ecosystem: str, versions: Iterable[str]) -> list[str]:
    """The versions in order, without what is no version."""
    known = [(parsed, text) for text in versions if (parsed := parse(ecosystem, text))]
    return [text for _, text in sorted(known, reverse=True)]


def spelled(ecosystem: str, version: str, versions: Collection[str]) -> str:
    """The same version as a registry writes it, since pip takes `3.0` for PyPI's 3.0.0; the text itself where it has none like it."""
    at = None if version in versions else parse(ecosystem, version)
    return next((text for text in versions if at and parse(ecosystem, text) == at), version)


def public(version: str) -> str:
    """A version without the label of a build that somebody made for themselves: 2.1.0 of `2.1.0+cu121`. No public registry has those."""
    return version.partition("+")[0]


def pick(ecosystem: str, wanted: str, versions: Iterable[str], *, latest: str | None = None,
         avoid: Iterable[str] = (), unfit: Iterable[str] = ()) -> str | None:
    """The version an install takes for a range.

    `avoid` holds deprecated or yanked versions and `unfit` those that need another Node or Python. npm prefers the version
    marked latest and takes an avoided or unfit one only when nothing else fits. pip refuses the unfit, takes a yanked one only
    where the range names it, and a pre-release only where the range names one or nothing else fits.
    """
    avoid, unfit, versions = set(avoid), set(unfit), list(versions)
    fitting = [version for version in newest_first(ecosystem, versions) if allows(ecosystem, wanted, version)]
    if ecosystem == "npm":
        if latest in versions and latest not in avoid | unfit and (latest in fitting or wanted.strip() in ("", "*")):
            return latest
        return min(fitting, key=lambda version: (version in avoid | unfit, version in unfit, version in avoid), default=None)
    clauses = [clause for group in _range(ecosystem, wanted) or [] for clause in group]
    named = any(clause.sign == "===" or clause.sign == "==" and not clause.prefix for clause in clauses)
    usable = [version for version in fitting if version not in unfit and (named or version not in avoid)]
    if any(clause.bound.early and clause.sign != "!=" for clause in clauses):
        return next(iter(usable), None)
    return next((version for version in usable if not early(ecosystem, version)), next(iter(usable), None))


def line(ecosystem: str, version: str) -> str:
    """The run of versions that promise not to break each other: `15`, but `0.21` below 1.0 and `0.0.7` below 0.1.

    A year as the first number says nothing about breaking, so all such versions stand on one line.
    """
    parsed = parse(ecosystem, version)
    if parsed is None:
        return version
    numbers = parsed.release
    if ecosystem != "npm" and 2000 <= numbers[0] < 2100:
        return "20xx"
    return (f"{parsed.epoch}!" if parsed.epoch else "") + ".".join(map(str, numbers[:_caret(numbers[:3]) + 1]))


def lowest(ecosystem: str, text: str) -> str | None:
    """The lowest version that a range allows; None when it cannot be told."""
    candidates = {"0.0.0" if ecosystem == "npm" else "0"}
    for clause in (clause for group in _range(ecosystem, text) or [] for clause in group):
        numbers = clause.bound.release
        if numbers:
            # Where the bound itself is left out, the next version up may be the lowest.
            after = (*numbers, 1) if clause.sign == ">" and ecosystem != "npm" else _raised(numbers, len(numbers) - 1)
            candidates |= {".".join(map(str, release)) for release in (numbers, after)}
    allowed = newest_first(ecosystem, (version for version in candidates if allows(ecosystem, text, version)))
    return allowed[-1] if allowed else None
