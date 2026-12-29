"""Well-known package names, and the ones that a slip of the keyboard, or somebody waiting for it, could put in their place."""

from __future__ import annotations

import functools
import re
from typing import NamedTuple

from . import known_npm_packages, known_npm_scopes, known_python_packages

# What people add to a name, or leave out, when they do not remember it: `python-jwt` for `pyjwt`, `docx` for `python-docx`.
AFFIXES = {"npm": re.compile(r"^(?:nodejs|node|js)[-_.]?(?=...)|(?<=...)[-_.]?(?:nodejs|node|js)$"),
           "pypi": re.compile(r"^(?:python3?|py)[-_.]?(?=...)|(?<=...)[-_.]?(?:python3?|py)$")}
SHORTEST = 5  # Letters that the longer of two names needs: among shorter ones, one letter tells too many real packages apart.


class Known(NamedTuple):
    names: frozenset[str]
    scoped: frozenset[str]
    scopes: frozenset[str]
    joined: dict[str, str]  # Without separators, to the name.
    bare: dict[str, str]  # Without separators and affixes, to the name.


def _joined(name: str) -> str:
    return re.sub(r"[-_.]", "", name.lower())


def _bare(ecosystem: str, name: str) -> str:
    return _joined(AFFIXES[ecosystem].sub("", name.lower()))


@functools.lru_cache(maxsize=2)
def _known(ecosystem: str) -> Known:
    listed = (known_npm_packages if ecosystem == "npm" else known_python_packages).NAMES.split()
    scopes, scoped, scope = known_npm_scopes.SCOPES.split() if ecosystem == "npm" else (), set(), ""
    for word in known_npm_scopes.SCOPED.split() if ecosystem == "npm" else ():
        if word.startswith("@"):
            scope = word
        else:
            scoped.add(f"{scope}/{word}")
    joined: dict[str, str] = {}
    bare: dict[str, str] = {}
    for name in listed:  # The most downloaded one comes first, and of several that look alike it is the one that counts.
        joined.setdefault(_joined(name), name)
        bare.setdefault(_bare(ecosystem, name), name)
    return Known(frozenset(listed), frozenset(scoped), frozenset(scopes), joined, bare)


def listed(ecosystem: str, name: str) -> bool:
    """Whether a name itself is among the most downloaded, and so no secret. Beside the packages that all know, a scope may hold private ones."""
    lists = _known(ecosystem)
    return name in lists.names or name in lists.scoped


def known(ecosystem: str, name: str) -> bool:
    """Whether a name is among the most downloaded, or in a scope whose owner publishes several of those."""
    lists = _known(ecosystem)
    return name in lists.names or name.startswith("@") and name[1:].partition("/")[0] in lists.scopes


def _one_slip(one: str, other: str) -> bool:
    """Whether one letter more, less or changed, or two swapped neighbours, are all that differs."""
    if len(one) > len(other):
        one, other = other, one
    if len(other) - len(one) > 1 or len(other) < SHORTEST:
        return False
    at = next((index for index, letter in enumerate(one) if letter != other[index]), len(one))
    if len(one) < len(other):
        return one[at:] == other[at + 1:]
    return one[at + 1:] == other[at + 1:] or one[at:at + 2] == other[at:at + 2][::-1] and one[at + 2:] == other[at + 2:]


def lookalike(ecosystem: str, name: str) -> tuple[str, str] | None:
    """The well-known name that this one could be taken for, and what tells the two apart; None for a well-known name."""
    lists = _known(ecosystem)
    if known(ecosystem, name):
        return None
    if name.startswith("@"):
        scope = name[1:].partition("/")[0]
        close = next((other for other in sorted(lists.scopes) if _one_slip(scope, other)), None)
        return (f"@{close}/{name.partition('/')[2]}", "one letter of its scope") if close else None
    joined, bare = _joined(name), _bare(ecosystem, name)
    if joined in lists.joined:
        return lists.joined[joined], "a separator or a capital"
    if len(bare) > 2 and bare in lists.bare:
        return lists.bare[bare], "an added or missing `python` or `py`" if ecosystem == "pypi" else "an added or missing `js` or `node`"
    close = next((other for other in lists.joined if _one_slip(joined, other)), None)
    return (lists.joined[close], "one letter") if close else None
