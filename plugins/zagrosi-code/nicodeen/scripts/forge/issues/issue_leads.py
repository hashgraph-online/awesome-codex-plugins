"""Leads for sorting issues, from what is at hand: others that read alike, commits that name one, a question nobody answered."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
import math
from pathlib import Path
import re
from typing import Any

from ..changes import provenance as _provenance
from ..core import wording as _wording

WORD = re.compile(r"[^\W_]{3,}")
LINK = re.compile(r"https?://\S+")
# Where a question ends, in any script that marks it, but not a link's `?page=2`.
QUESTION = re.compile("(?<![?])[?]++(?!\\w)|[\uff1f\u061f\u037e\u055e\u1367]+", re.ASCII)
COMMON = frozenset("""all also and any are but can does doing for from get gets had has have how into its just not now off one only our out should some
  than that the their them then there these they this use used using was were what when where which while will with without would you your""".split())
BOX = re.compile(r"^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+\[([ xX])\]\s", re.MULTILINE)
NAMED = 3  # Words two issues must share before one is a lead to the other.
ALIKE = 0.25  # And what those must weigh, of all that the longer one says: a word that few issues use weighs most.
FORM = 3  # Issues that share a line before it counts as their form's.


def on_trunk(root: Path, trunk: str, path: str) -> str | None:
    """What a file says on the default branch. A folder is no file."""
    return _provenance.git(root, "cat-file", "blob", f"{trunk}:{path}", check=False)


def in_project(root: Path, trunk: str | None, where: str) -> str:
    """What `path:line` says on the default branch; nothing where that is no line or an empty one."""
    path, _, line = where.rpartition(":")
    if not trunk or not path or not line.isdecimal():
        return ""
    return "".join((on_trunk(root, trunk, path) or "").splitlines()[int(line) - 1:int(line)]).strip()


def behind(root: Path, about: dict[str, Any]) -> str | None:
    """That this checkout may not know what is done by now."""
    branch, trunk = about["defaultBranchRef"], about["trunk"]
    if branch is None or not about["here"] or trunk and (newest := _provenance.commit_id(root, branch["target"]["oid"])) and _provenance.is_ancestor(root, newest, trunk):
        return None
    how = f"run `git fetch {about['remote']}`" if about["remote"] else f"have {about['name']} added as a remote and fetched"
    return f"The {branch['name']} here is older than GitHub's: {how} before you call anything done or missing."


def leads(root: Path, about: dict[str, Any], kept: dict[str, Any], issues: list[dict[str, Any]]) -> dict[int, list[str]]:
    find, commits = alike(kept), _commits(root, about, issues)
    return {issue["number"]: [*(f"reads like {name}" for name in find(issue["title"], issue["parts"][0]["text"], issue["number"])),
                              *commits.get(issue["number"], ()), *_waiting(issue), *_steps(issue)] for issue in issues}


def boxes(body: str) -> list[int]:
    """The ticked boxes of a checklist, and all of them."""
    found = BOX.findall(body)
    return [sum(mark != " " for mark in found), len(found)]


def alike(kept: dict[str, Any]) -> Callable[..., list[str]]:
    """What finds the two listed or lately closed issues that a text reads like most."""
    rows = [(issue["number"], "open", issue["title"], issue["parts"][0]["text"]) for issue in kept["issues"].values() if issue["number"] in kept["numbers"]]
    rows += [(issue["number"], issue["state"], issue["title"], issue["text"]) for issue in kept["closed"]]
    form = Counter(line for *_, text in rows for line in {line.strip() for line in text.splitlines()})

    def words(title: str, text: str) -> set[str]:
        own = " ".join(line for line in text.splitlines() if form[line.strip()] < FORM)[:400]
        return {word.lower() for word in WORD.findall(LINK.sub(" ", f"{title} {own}"))} - COMMON

    others = [(number, f"#{number} ({state})", words(title, text)) for number, state, title, text in rows]
    count = Counter(word for *_, said in others for word in said)

    def weigh(said: set[str]) -> float:
        return sum(math.log((len(others) + 1) / count[word]) if word in count else 0 for word in said)

    def find(title: str, text: str, own_number: int | None = None) -> list[str]:
        own, found = words(title, text), []
        for number, name, said in others:
            shared = own & said
            if number != own_number and len(shared) >= NAMED:
                found.append((weigh(shared) / max(weigh(own), weigh(said)), name))
        return [name for score, name in sorted(found, reverse=True)[:2] if score >= ALIKE]

    return find


def _commits(root: Path, about: dict[str, Any], issues: list[dict[str, Any]]) -> dict[int, list[str]]:
    """The newest commit on the default branch that names each issue."""
    if not issues or (branch := about["trunk"]) is None:
        return {}
    own = r"(?<![\w/#])#(\d+)\b|" if about["here"] else ""  # A bare number is one of this repository's own.
    pattern = re.compile(rf"{own}\b(?i:{re.escape(about['nameWithOwner'])})(?:#|/issues/)(\d+)\b", re.ASCII)
    log = _provenance.git(root, "log", branch, f"--since={min(issue['created_at'] for issue in issues)}", "-E", "--grep=(#|/issues/)[0-9]+",
                          "--format=%h%x1f%s%x1f%b%x1e", check=False) or ""
    label = (_provenance.git(root, "rev-parse", "--abbrev-ref", branch, check=False) or "").strip() or about["defaultBranchRef"]["name"]
    found: dict[int, list[str]] = {}
    for row in log.split("\x1e"):
        commit, _, said = row.strip().partition("\x1f")
        for match in pattern.finditer(said):
            found.setdefault(int(match[match.lastindex]), [f"commit {commit} on {label} names it: {_wording.brief(said.partition(chr(31))[0], 160)}"])
    return found


def _waiting(issue: dict[str, Any]) -> list[str]:
    author, last = issue["parts"][0]["by"], issue["parts"][-1]
    return [f"{last['by']} asked something there on {last['at'][:10]}, and {author} has not answered"] if last["counts"] and last["by"] != author and QUESTION.search(last["text"]) else []


def _steps(issue: dict[str, Any]) -> list[str]:
    ticked, every = issue["boxes"]
    return [f"{ticked} of {every} boxes ticked"] if every else []
