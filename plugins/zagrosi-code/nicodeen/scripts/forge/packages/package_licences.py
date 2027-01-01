"""What the licence that a package states asks of those who use it: nothing, a duty to publish, or that somebody reads it."""

from __future__ import annotations

import re
from collections.abc import Collection

from . import package_facts as _facts

SHARED_ALIKE = re.compile(r"\bA?GPL|GNU (?:Affero )?General Public", re.IGNORECASE)
RESTRICTED = re.compile(r"\b(?:BUSL|BSL[- ]1\.1|SSPL|Elastic[- ]|PolyForm|CC-BY-NC|Commons.Clause|Business Source|Proprietary|Commercial)", re.IGNORECASE)
# A text names open licences where it holds one of OPEN and no word but these. Any other text is none that this file can weigh, and is quoted.
OPEN = frozenset("""afl agpl apache artistic blueoak boost bsd bsl cc cddl cnri curl ecl eclipse epl eupl expat gnu gpl hpnd isc iscl lgpl libpng mit mozilla mpl mulanpsl ncsa ofl openssl
    perl postgresql psf python ruby tcl unicode unlicense upl w3c wtfpl x11 zlib zope zpl""".split())
FILLING = frozenset("""a academic affero and attribution blue by c clause clear cmu common community compatible creative dedication development dfs disclaimer distribution domain educational
    european exception font foundation free freebsd gcc general historical illinois later lbnl lesser library licence license licensed llvm model modern modified mulan netbsd new no notice oak of
    only open or org osi patent permission permissive public revised rfn sa sell sil simplified software source the union universal university unported v variant version with x zero""".split())
FREE, SHARED, STRANGE, LIMITED = range(4)  # From nothing to look at to the most.
FAMILIES = {"agpl": "agpl|affero", "lgpl": "lgpl|lesser", "gpl": "gpl|general public", "mpl": "mpl|mozilla", "apache": "apache", "bsd": "bsd", "mit": r"\bmit\b", "isc": r"\bisc\b",
            "psf": "psf|python software"}


def plain(text: str) -> bool:
    """Whether a text is made of nothing but the names of open licences."""
    words = set(re.findall(r"x11|w3c|[a-z]+", re.sub(r"v\d", " ", text.lower())))  # `GPLv3+` is the GPL.
    return bool(words & OPEN or {"public", "domain"} <= words) and words <= OPEN | FILLING and re.fullmatch(r"[A-Za-z0-9 ().,+/&-]*", text) is not None


def _parts(text: str, word: str) -> list[str]:
    """What stands between the ANDs or the ORs of a text that no bracket holds."""
    parts, depth = [""], 0
    for piece in re.split(rf"(\s{word}\s|[()])", text):
        depth += (piece == "(") - (piece == ")")
        if depth or piece.strip() != word:
            parts[-1] += piece
        else:
            parts.append("")
    return parts


def _weight(text: str) -> int:
    """How much has to be looked at: in `(MIT OR BUSL-1.1) AND GPL-3.0-only` the better one of the first two, and the third in any case."""
    for word, counts in (("OR", min), ("AND", max)):
        if len(parts := _parts(text, word)) > 1:
            return counts(map(_weight, parts))
    text = text.strip()
    if text.startswith("(") and text.endswith(")"):
        return _weight(text[1:-1])
    if RESTRICTED.search(text):
        return LIMITED
    if not plain(text):
        return STRANGE
    return SHARED if SHARED_ALIKE.search(text) and "exception" not in text.lower() else FREE


def same(one: str, other: str) -> bool:
    """Whether two texts name the same licences: PyPI says `BSD License` of an old version and `BSD-3-Clause` of a new one."""
    def families(text: str) -> set[str]:
        return {next((name for name, pattern in FAMILIES.items() if re.search(pattern, part, re.IGNORECASE)), part.strip().lower()) for part in re.split(r"\s(?:OR|AND)\s|[()]", text) if part.strip()}
    return families(one) == families(other)


def against(text: str, ours: Collection[str] = ()) -> str:
    """Why somebody should look at a licence before a project under those in `ours` takes the package in; nothing where no reason is known."""
    if text.upper() in ("", "NONE", "UNKNOWN", "N/A"):
        return "it states no licence"
    if text.upper() == "UNLICENSED":
        return "its publisher allows nobody to use it (UNLICENSED)"
    if text.upper().startswith("SEE LICENSE"):
        return "its licence is one of its own: read it"
    why = {LIMITED: "limits what it may be used for", STRANGE: "is none of the open ones that are known here: read it",
           SHARED: "" if any(map(SHARED_ALIKE.search, ours)) else "can oblige you to publish your own code"}.get(_weight(text))
    return f"its licence, {_facts.quoted(text)}, {why}" if why else ""
