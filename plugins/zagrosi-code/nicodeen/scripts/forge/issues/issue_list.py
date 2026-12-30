"""List a repository's open issues, reading again only those that moved, and keep what they say for sorting."""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator
import json
from pathlib import Path
from typing import Any

from ..core import storage as _storage
from ..core import wording as _wording
from . import issue_command as _issue_command
from . import issue_leads as _issue_leads
from . import issue_reader as _issue_reader
from . import issue_shelf as _issue_shelf
from . import issue_text as _issue_text
from .issues_cli import MOST

BATCH = 25  # Issues read in one query, each with its newest comments.
NEWEST = 5  # Comments read of each.
BODY, COUNTS, REPORT = 1200, 600, 250  # Characters kept of an issue's text, of a comment whose author can write, and of any other.
SHOWN = 25_000  # Characters of issues that one call shows: a host cuts an answer of more than 30,000.
LIGHT = f"{_issue_reader.MOVES} comments {{ totalCount }}"
NUMBERS = f"""query Numbers($owner: String!, $name: String!, $after: String) {{ repository(owner: $owner, name: $name) {{
  issues(states: OPEN, first: 100, after: $after, orderBy: {{field: UPDATED_AT, direction: DESC}} LABELLED) {{
  totalCount pageInfo {{ hasNextPage endCursor }} nodes {{ {LIGHT} }} }} }} }}"""
CLOSED = """query Closed($owner: String!, $name: String!, $size: Int!) { repository(owner: $owner, name: $name) {
  issues(states: CLOSED, first: $size, orderBy: {field: UPDATED_AT, direction: DESC}) { nodes { number title body state stateReason } } } }"""


def run(args: argparse.Namespace) -> int:
    return _issue_command.answer(lambda: listed(_storage.resolve_path(args.target_dir), args.repo, args.label, args.most), _text)


def refresh(root: Path, place: _issue_reader.Place, about: dict[str, Any], rows: list[dict[str, Any]], gone: Iterable[int] = (), **facts: Any) -> tuple[dict[str, Any], int]:
    """Read those of these issues that moved, and keep what they say. What stands around one is taken as it is now, and a verdict falls
    once its issue says something else, or is `gone` from GitHub."""
    shelf = _issue_shelf.shelf(root, place)
    before = shelf.load()
    older = {verdict["issue"]: verdict["older"] for verdict in before["verdicts"] if verdict.get("older")}
    moved = [row["number"] for row in rows if before["issues"].get(str(row["number"]), {}).get("mark") != _mark(row, about)]
    for start in range(0, len(moved), BATCH):  # Each batch is kept at once, so that a run that GitHub stops goes on from there.
        read = _read(place, about, moved[start:start + BATCH])
        fallen = [number for number in read if number in older and older[number].items() - {
            part["url"]: part["sha256"] for part in _issue_shelf.whole(root, place, about, number)[1] if part["counts"]}.items()]

        def keep(kept: dict[str, Any], read: dict[int, dict[str, Any]] = read, fallen: list[int] = fallen) -> None:
            kept["issues"] |= {str(number): issue for number, issue in read.items()}
            kept["verdicts"] = [verdict for verdict in kept["verdicts"] if verdict["issue"] not in fallen]
            for number, issue in read.items():
                _issue_shelf.hold_back(kept, about, number, issue["title"], issue["parts"])

        shelf.change(keep)
    closed = _issue_reader.fitting(place, CLOSED, 100)["issues"]["nodes"] if moved else None

    def put(kept: dict[str, Any]) -> None:
        kept |= facts
        if facts and not kept["labels"] and len(kept["numbers"]) >= kept["open"]:  # All that are open are listed: any other was closed.
            kept["issues"] = {str(number): kept["issues"][str(number)] for number in kept["numbers"] if str(number) in kept["issues"]}
        for row in rows:
            if issue := kept["issues"].get(str(row["number"])):
                issue |= _issue_reader.around(row)
        if closed is not None:
            kept["closed"] = [{"number": row["number"], "title": _issue_text.headline(row["title"]), "text": _wording.shown(row["body"][:BODY]), "state": _issue_reader.state(row)} for row in closed]
        for issue in kept["closed"]:
            _issue_shelf.hold_back(kept, about, issue["number"], issue["title"], [{"text": issue["text"], "hidden": []}])
        for number in gone:
            kept["issues"].pop(str(number), None)
        kept["verdicts"] = [verdict for verdict in kept["verdicts"] if str(verdict["issue"]) in kept["issues"] and _holds(verdict, kept["issues"][str(verdict["issue"])])]

    return shelf.change(put), len(moved)


def _mark(row: dict[str, Any], about: dict[str, Any]) -> list[Any]:
    return [row["updatedAt"], row["comments"]["totalCount"], about["ours"]]  # The last decides who has a say.


def _read(place: _issue_reader.Place, about: dict[str, Any], numbers: list[int]) -> dict[int, dict[str, Any]]:
    found = _issue_reader.several(place, "Issues", f"{_issue_reader.FACTS} comments(last: {NEWEST}) {{ {_issue_reader.COMMENTS} }}", numbers)
    may_write = _issue_reader.writers(place, about, [said for issue in found.values() for said in (issue, *issue["comments"]["nodes"])])
    rows = {}
    for number, issue in found.items():
        body, *comments = _issue_text.parts(issue | {"comments": issue["comments"]["nodes"]}, may_write)
        rows[number] = {
            "number": number, "name": f"{about['name']}#{number}", "title": _issue_text.headline(issue["title"]), "url": issue["url"], "mark": _mark(issue, about),
            "created_at": issue["createdAt"], "comments": issue["comments"]["totalCount"], "reactions": issue["reactions"]["totalCount"],
            "labels": [_wording.brief(label["name"], 60) for label in issue["labels"]["nodes"]], "boxes": _issue_leads.boxes(issue["body"]), **_issue_reader.around(issue),
            "parts": [_issue_text.cut(body, BODY), *(_issue_text.cut(comment, COUNTS if comment["counts"] else REPORT) for comment in comments)]}
    return rows


def said(issue: dict[str, Any]) -> list[str]:
    """What an issue said when it was read: a mark of its title and text, and one of each newest comment."""
    first, *comments = issue["parts"]
    return [_issue_text.digest(issue["title"] + first["sha256"]), *(part["sha256"] + (part["folded"] or "") for part in comments)]


def _holds(verdict: dict[str, Any], issue: dict[str, Any]) -> bool:
    """Whether an issue still says what it said when it was sorted. The question it was sorted with, once asked there, changes nothing."""
    last = issue["parts"][-1]
    asked = issue["comments"] == verdict["comments"] + 1 and said(issue)[0] == verdict["said"][0] and last["standing"] == "you"
    return said(issue) == verdict["said"] or asked and verdict.get("question", "\0") in last["text"]


# Listing.

def listed(root: Path, repository: str | None, labels: list[str], most: int) -> dict[str, Any]:
    if most < 1:
        raise ValueError("--max takes a number above 0.")
    place, about = _issue_reader.home(root, repository)
    query = NUMBERS.replace("LABELLED", f", labels: {json.dumps(labels)}" if labels else "")
    rows: list[dict[str, Any]] = []
    page = {"pageInfo": {"hasNextPage": True}, "totalCount": 0}
    while page["pageInfo"]["hasNextPage"] and len(rows) < most:
        page = _issue_reader.ask(place, query, **({"after": page["pageInfo"]["endCursor"]} if rows else {}))["issues"]
        rows += page["nodes"]
    rows = list({row["number"]: row for row in rows}.values())[:most]  # One that moves between two pages comes twice.
    kept, read = refresh(root, place, about, rows,
                         numbers=[row["number"] for row in rows], open=page["totalCount"], labels=labels, most=most)
    unsorted = waiting(kept)
    shown, left = [], SHOWN
    for number in unsorted:
        issue = kept["issues"][str(number)]
        left -= 300 + sum(len(line) + 1 for line in _told(issue))  # Its leads come on top.
        if shown and left < 0:
            break
        shown.append(issue)
    leads = _issue_leads.leads(root, about, kept, shown)
    command = _issue_command.following(root, repository, "sort", *(("--from", "VERDICTS.json") if shown else ()), "--pretty")
    after = {"next_action": "sort these, then list again" if shown else "show the user the piles", "next_command": command} if rows else {}
    return {"success": True, "note": _issue_text.NOTE, "repository": about["name"], "ours": about["ours"], "readable": _issue_reader.readable_by(about["reach"]), "open": page["totalCount"],
            "listed": len(rows), "labels": labels, "read": read, "unsorted": len(unsorted), "issues": [issue | {"leads": leads[issue["number"]]} for issue in shown],
            "behind": _issue_leads.behind(root, about), **after}


def again(root: Path, repository: str | None, kept: dict[str, Any]) -> str:
    """The command that lists the same issues once more."""
    words = [*(word for label in kept["labels"] for word in ("--label", label)), *(("--max", str(kept["most"])) if kept["most"] != MOST else ())]
    return _issue_command.following(root, repository, "list", *words, "--pretty")


def waiting(kept: dict[str, Any]) -> list[int]:
    """The listed issues without a verdict."""
    done = {verdict["issue"] for verdict in kept["verdicts"]}
    return [number for number in kept["numbers"] if number not in done and str(number) in kept["issues"]]


def scope(listed_: int, open_: int, labels: list[str]) -> str:
    """How many of how many, so that a cap never goes unsaid."""
    said = f"{listed_:,} of {open_:,} open issues" + (f" labelled {' or '.join(labels)}" if labels else "")
    return said + (f", those updated last (--max {open_} lists all)" if listed_ < open_ else "")


def _text(report: dict[str, Any]) -> Iterator[str]:
    yield (f"{report['repository']}: {scope(report['listed'], report['open'], report['labels'])}. " + (f"{report['read']} read now" if report["read"] else "None moved")
           + (", the others are as they were" if 0 < report["read"] < report["listed"] else "") + f". {report['unsorted']} to sort" + (f", {len(report['issues'])} of them here." if report["issues"] else "."))
    if report["behind"]:
        yield report["behind"]
    if report["issues"]:
        yield report["note"]
        yield "Where somebody is assigned, a pull request would close it or another issue blocks it, an issue says so."
    for issue in report["issues"]:
        yield from _told(issue)
    if "next_command" in report:
        yield ""
        yield f"Next, {report['next_action']}: {report['next_command']}"


def _told(issue: dict[str, Any]) -> Iterator[str]:
    """An issue as the list shows it. A comment goes by the end of its link, and what only hides in the text is named where it calls for care."""
    yield ""
    yield f"{issue['name']} “{issue['title']}” ({_wording.plural(issue['comments'], 'comment')}, {_wording.plural(issue['reactions'], 'reaction')}) {issue['url']}"
    yield from (f"  {said}" for said in (_issue_text.facts(issue), *issue.get("leads", ())) if said)
    for number, part in enumerate(issue["parts"], 1):
        yield from _issue_text.told(part | {"url": part["url"].removeprefix(issue["url"]), "hidden": [], "more_hidden": 0}, number)
