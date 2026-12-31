"""Sort listed issues into six piles, each verdict with what shows it, and hand over those that are ready to build.

The verdicts are the agent's. What a fact can show is checked here: whose words a requirement rests on, that a commit is on
the default branch, that nobody else works on an issue. An issue that says something else later has to be sorted again.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from pathlib import Path
import re
from typing import Any

from ..changes import provenance as _provenance
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..core import wording as _wording
from . import issue_command as _issue_command
from . import issue_leads as _issue_leads
from . import issue_list as _issue_list
from . import issue_reader as _issue_reader
from . import issue_shelf as _issue_shelf
from . import issue_text as _issue_text

PILES = {"ready": "Ready to build", "ask": "Needs an answer first", "same": "The same as another", "done": "Already done", "large": "Too large for one piece of work",
         "person": "Not work for an agent"}
SAYS = {"ready": ("goal", "done_when"), "ask": ("question", "whom"), "same": ("as",), "done": ("shown_by",), "large": ("split",), "person": ("why",)}
MAY = {"ready": {"after"}}  # What a verdict may say besides: the issues to build first.
USER = "user:"  # What a source starts with that is the user's own word.
UNLISTED = "Nothing is listed yet: run `issues list` first."


def run(args: argparse.Namespace) -> int:
    root = _storage.resolve_path(args.target_dir)
    if args.issues_action == "sort":
        return _issue_command.answer(lambda: sort(root, args.repo, args.source), lambda report: _part_text(report) if args.source and report["unsorted"] else _sort_text(report))
    return _issue_command.answer(lambda: ready(root, args.repo, _storage.resolve_path(args.out) if args.out else None), _ready_text)


# Verdicts.

def sort(root: Path, repository: str | None, source: str | None) -> dict[str, Any]:
    place, about = _issue_reader.home(root, repository)
    shelf = _issue_shelf.shelf(root, place)
    if not (kept := shelf.load())["most"]:
        raise ValueError(UNLISTED)
    refused: list[dict[str, Any]] = []
    if source:
        held, refused = _Judge(root, place, about, kept).judge(_issue_command.given(source, "verdicts"))

        def put(now: dict[str, Any]) -> None:
            now["verdicts"] = [*(old for old in now["verdicts"] if old["issue"] not in held), *(new for new in held.values() if str(new["issue"]) in now["issues"])]

        kept = shelf.change(put)
    piles: dict[str, list[dict[str, Any]]] = {pile: [] for pile in PILES}
    for verdict in kept["verdicts"]:
        issue = kept["issues"][str(verdict["issue"])]
        if verdict["issue"] in kept["numbers"]:
            piles[verdict["pile"]].append({key: value for key, value in verdict.items() if key not in ("said", "comments", "older")} | {
                "title": issue["title"], "url": issue["url"], "by": issue["parts"][0]["by"], "after": _first(kept, verdict)})
    report = {"success": not refused, "note": _issue_text.NOTE, "repository": about["name"], "scope": _issue_list.scope(len(kept["numbers"]), kept["open"], kept["labels"]),
              "links": f"https://{'/'.join(place)}/issues/NUMBER", "sorted": sum(map(len, piles.values())), "unsorted": _issue_list.waiting(kept), "refused": refused, "piles": piles}
    return report | ({"next_action": "sort the others", "next_command": _issue_list.again(root, repository, kept)} if report["unsorted"] else {})


class _Judge:
    """Checks a verdict against what was read of the issue, and against this checkout."""

    def __init__(self, root: Path, place: _issue_reader.Place, about: dict[str, Any], kept: dict[str, Any]) -> None:
        self.root, self.place, self.about, self.kept, self.issues = root, place, about, kept, kept["issues"]

    def judge(self, verdicts: list[dict[str, Any]]) -> tuple[dict[int, dict[str, Any]], list[dict[str, Any]]]:
        """The verdicts that hold, by issue, and why the others do not."""
        known, held, refused = {old["issue"]: old for old in self.kept["verdicts"]}, {}, []
        for verdict in verdicts:
            number = verdict.get("issue")
            try:
                known[number] = held[number] = self.check(verdict, {other: old for other, old in known.items() if other != number})
            except ValueError as exc:
                refused.append({"issue": number, "why": str(exc)})
        return held, refused

    def check(self, verdict: dict[str, Any], others: dict[int, dict[str, Any]]) -> dict[str, Any]:
        number, pile = verdict.get("issue"), verdict.get("pile")
        if not isinstance(number, int) or (issue := self.issues.get(str(number))) is None:
            raise ValueError("it is not on the list: `issues list` first")
        if not isinstance(pile, str) or pile not in PILES:
            raise ValueError("its pile must be ready, ask, same, done, large or person")
        if wrong := verdict.keys() - MAY.get(pile, set()) ^ {"issue", "pile", *SAYS[pile]}:
            raise ValueError(f"{pile} takes {' and '.join(SAYS[pile])}; missing or unknown: {', '.join(sorted(wrong))}")
        checks: dict[str, Callable[[], dict[str, Any]]] = {
            "ready": lambda: self._ready(verdict, issue), "ask": lambda: self._ask(verdict), "same": lambda: self._same(verdict, others), "done": lambda: self._done(verdict),
            "large": lambda: self._large(verdict), "person": lambda: {"why": _line(verdict["why"], "why")}}
        return verdict | checks[pile]() | {"said": _issue_list.said(issue), "comments": issue["comments"]}

    def _ready(self, verdict: dict[str, Any], issue: dict[str, Any]) -> dict[str, Any]:
        _line(verdict["goal"], "goal")
        if busy := taken(issue):
            raise ValueError(f"{busy}, so somebody is on it: sort it as person")
        after = verdict.get("after", [])
        if not isinstance(after, list) or not all(type(first) is int and first != issue["number"] and str(first) in self.issues for first in after):
            raise ValueError("after takes the numbers of other listed issues, those to build first")
        items = verdict["done_when"]
        if not isinstance(items, list) or not items or not all(isinstance(item, dict) and item.keys() == {"text", "from"} for item in items):
            raise ValueError("done_when must be a list of what shows that it is done, each with its text and where that comes from")
        older: dict[str, str] = {}
        return {"done_when": [{"text": _line(item["text"], "text"), "from": self._source(_line(item["from"], "from"), issue, older)} for item in items], "older": older}

    def _source(self, source: str, issue: dict[str, Any], older: dict[str, str]) -> str:
        """A requirement rests on words that count, on the user's, or on a place in the project that shows it. `older` gets the mark of a comment that
        the list does not hold."""
        if source.startswith("#"):  # A comment, as the list names it.
            source = issue["url"] + source
        if source.startswith(issue["url"]):
            part = next((part for part in issue["parts"] if part["url"] == source), None)
            if part is None:  # Only the newest comments are kept.
                part = next((part for part in _issue_shelf.whole(self.root, self.place, self.about, issue["number"])[1] if part["url"] == source), None)
                if part:
                    older[source] = part["sha256"]
            if part is None:
                raise ValueError(f"there is no such comment: {source}")
            if not part["counts"]:
                raise ValueError(f"{source} is a report, by {part['by']} ({part['standing']}). Name the place in the project that shows it, as path:line, or ask the user "
                                 f"and give their answer as `{USER} WORDS`")
        elif not (source.startswith(USER) and source.removeprefix(USER).strip() or _issue_leads.in_project(self.root, self.about["trunk"], source)):
            raise ValueError(f"{source} is no link of this issue or its comments, no line of the default branch as path:line, and no `{USER} WORDS`")
        return source

    def _ask(self, verdict: dict[str, Any]) -> dict[str, Any]:
        question = _line(verdict["question"], "question")
        marks = len(_issue_leads.QUESTION.findall(question))
        if marks > 1 or not marks and question.isascii():  # Some scripts have no sign for a question.
            raise ValueError("ask takes one question, the one whose answer is needed first")
        return {"whom": _line(verdict["whom"], "whom")}

    def _same(self, verdict: dict[str, Any], others: dict[int, dict[str, Any]]) -> dict[str, Any]:
        number, other = verdict["issue"], verdict["as"]
        if not isinstance(other, int) or other == number:
            raise ValueError("it cannot be the same as itself: `as` takes the number of another issue")
        if str(other) not in self.issues and other not in _issue_reader.several(self.place, "Marks", "number", [other]):
            raise ValueError(f"there is no issue #{other}")
        while (next_one := others.get(other, {})).get("pile") == "same":
            if (other := next_one["as"]) == number:
                raise ValueError(f"#{verdict['as']} is sorted as the same as this one, so this comes back to it: keep one of them")
        return {}

    def _done(self, verdict: dict[str, Any]) -> dict[str, Any]:
        shown, trunk = _line(verdict["shown_by"], "shown_by"), self.about["trunk"]
        if trunk is None:
            raise ValueError("this folder knows no default branch that could show it")
        if re.fullmatch(r"[0-9a-f]{7,64}", shown):
            commit = _provenance.commit_id(self.root, shown)
            if commit is None or not _provenance.is_ancestor(self.root, commit, trunk):
                raise ValueError(f"{shown} is no commit on the default branch")
            return {"subject": _issue_text.headline(_provenance.git(self.root, "log", "-1", "--format=%s", commit) or "", 160)}  # So that anyone sees whether it fits.
        path, _, test = shown.partition("::")
        body = _issue_leads.on_trunk(self.root, trunk, path)
        if body is None or not _recognize_tests.is_test_path(path):
            raise ValueError(f"{path} is no commit and no test on the default branch")
        if test and not re.search(rf"(?<!\w){re.escape(test.rpartition('::')[2].partition('[')[0])}(?!\w)", body):
            raise ValueError(f"{path} holds no {test}")
        return {}

    def _large(self, verdict: dict[str, Any]) -> dict[str, Any]:
        split = verdict["split"]
        if not isinstance(split, list) or len(split) < 2:
            raise ValueError("split must name at least two pieces")
        return {"split": [_line(piece, "split") for piece in split]}


def _line(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) > 1:
        raise ValueError(f"{name} must be one line of text")
    return value


def _first(kept: dict[str, Any], verdict: dict[str, Any]) -> list[str]:
    """The open issues to build before this one: those that GitHub says block it, and those the verdict names."""
    issues = kept["issues"]
    named = (f"#{number}" for number in verdict.get("after", ()) if issues.get(str(number), {"state": "gone"})["state"] == "open")
    return list(dict.fromkeys([*issues[str(verdict["issue"])]["blocked_by"], *named]))


def taken(issue: dict[str, Any]) -> str | None:
    """Who else is on it already. A merged pull request is not: the issue is still open, or open again."""
    if pull := next((pull for pull in issue["pulls"] if pull["state"] != "merged"), None):
        return f"{_issue_reader.closes(pull)} it"
    return f"it is assigned to {', '.join(issue['taken_by'])}" if issue["taken_by"] else None


# What is ready now.

def ready(root: Path, repository: str | None, brief: Path | None) -> dict[str, Any]:
    if brief and brief.exists():
        raise ValueError(f"{brief} already exists. Name a new file.")
    place, about = _issue_reader.home(root, repository)
    if brief:
        _issue_shelf.stay_private([about["name"]], about["reach"], brief.parent, brief)
    if not (kept := _issue_shelf.shelf(root, place).load())["most"]:
        raise ValueError(UNLISTED)
    verdicts = {verdict["issue"]: verdict for verdict in kept["verdicts"] if verdict["pile"] == "ready" and verdict["issue"] in kept["numbers"]}
    numbers = dict.fromkeys(number for verdict in verdicts.values() for number in (verdict["issue"], *verdict.get("after", ())))
    found = _issue_reader.several(place, "Marks", _issue_list.LIGHT, list(numbers))
    kept, _ = _issue_list.refresh(root, place, about, list(found.values()), gone=numbers.keys() - found.keys())
    still = {verdict["issue"] for verdict in kept["verdicts"]}
    dropped = {}
    for number in verdicts:
        issue = kept["issues"].get(str(number))
        if why := ("it is gone from GitHub" if issue is None else f"it is {issue['state']}" if issue["state"] != "open" else
                   "it changed since it was sorted" if number not in still else taken(issue)):
            dropped[number] = why
    rows = _ordered({number: _first(kept, verdict) for number, verdict in verdicts.items() if number not in dropped}, dropped)
    report = {"success": True, "repository": about["name"], "ready": [
        {"issue": number, "name": kept["issues"][str(number)]["name"], "url": kept["issues"][str(number)]["url"], "goal": verdicts[number]["goal"], "after": after,
         "done_when": [{"id": f"REQ-{number}-{at}", **item} for at, item in enumerate(verdicts[number]["done_when"], 1)]} for number, after in rows.items()],
        "dropped": [{"issue": number, "why": why} for number, why in dropped.items()]}
    if brief and rows:
        brief.parent.mkdir(parents=True, exist_ok=True)
        with brief.open("x", encoding="utf-8") as file:
            file.write(_brief(report))
        said = [word for row in report["ready"] for item in row["done_when"] if item["from"].startswith(USER)
                for word in ("--confirmed", item["id"], item["from"].removeprefix(USER).strip())]
        report |= {"brief": str(brief), "next_action": "read each of these issues, make this brief a project with one unit for each, and tie it to its issues",
                   "next_command": _issue_command.following(root, None, "keep", "--planning-dir", str(brief.parent), *said)}
    return report


def _ordered(first: dict[int, list[str]], dropped: dict[int, str]) -> dict[int, list[int]]:
    """These issues with those each waits for, which come first. One that waits for an issue that is not here is dropped."""
    names = {f"#{number}": number for number in first}
    left, rows = dict(first), {}
    while (free := next((number for number, waits in left.items() if all(names.get(name) in rows for name in waits)), None)) is not None:
        rows[free] = [names[name] for name in left.pop(free)]
    for number, waits in left.items():
        missing = [name for name in waits if names.get(name) not in rows]
        dropped[number] = f"it waits for {', '.join(missing)}, which {'is' if len(missing) == 1 else 'are'} open and not ready"
    return rows


def _brief(report: dict[str, Any]) -> str:
    lines = [f"# Issues of {report['repository']} that are ready to build", "",
             "Each part is one issue and one unit of work, with a pull request of its own that closes it. Build them in this order."]
    for row in report["ready"]:
        lines += ["", f"## Issue {row['issue']}: {row['goal']}"]
        lines += ["", f"After: {', '.join(f'issue {number}' for number in row['after'])}."] if row["after"] else []
        for item in row["done_when"]:
            text, source = item["text"].rstrip("."), item["from"]
            shown = "" if source.startswith(row["url"]) else ", as the user confirmed" if source.startswith(USER) else f", shown by {source}"
            lines += ["", f"### {item['id']}", "", f"Done when {text}. Source: {source if source.startswith(row['url']) else row['url']}{shown}"]
    return "\n".join(lines) + "\n"


# What a person reads.

def _part_text(report: dict[str, Any]) -> Iterator[str]:
    """What one batch of many needs: the piles come with the last."""
    yield from _refused(report)
    yield (f"{report['repository']}: {report['sorted']} sorted, {len(report['unsorted'])} to go. "
           + " ".join(f"{title}: {len(report['piles'][pile])}." for pile, title in PILES.items() if report["piles"][pile]))
    yield f"Next, {report['next_action']}: {report['next_command']}"


def _refused(report: dict[str, Any]) -> Iterator[str]:
    yield from (f"Not kept, #{row['issue']}: {row['why']}." for row in report["refused"])


def _sort_text(report: dict[str, Any]) -> Iterator[str]:
    yield from _refused(report)
    yield f"{report['repository']}: {report['sorted']} sorted; the list holds {report['scope']}. Each is at {report['links']}."
    if report["sorted"]:
        yield report["note"]
    for pile, title in PILES.items():
        rows = report["piles"][pile]
        if not rows:
            continue
        yield ""
        yield f"{title} ({len(rows)})"
        for row in rows:
            yield f"  #{row['issue']} “{_wording.brief(row['title'], 100)}”{_verdict(row)}"
            for item in row.get("done_when", ()):
                yield f"      done when {item['text']} ({item['from']})"
            for at, piece in enumerate(row.get("split", ()), 1):
                yield f"      {at}. {piece}"
    if report["unsorted"]:
        yield ""
        yield f"Not sorted yet: {_wording.some([f'#{number}' for number in report['unsorted']], 20)}. To go on: {report['next_command']}"


def _verdict(row: dict[str, Any]) -> str:
    match row["pile"]:
        case "ready":
            return f": {row['goal']}" + (f" (after {', '.join(row['after'])})" if row["after"] else "")
        case "ask":
            return f", to ask {row['whom']}: {row['question']}"
        case "same":
            return f" is the same as #{row['as']}"
        case "done":
            return f" is shown by {row['shown_by']}" + (f" “{row['subject']}”" if "subject" in row else "")
        case "person":
            return f": {row['why']}"
    return ""


def _ready_text(report: dict[str, Any]) -> Iterator[str]:
    yield f"{report['repository']}: {_wording.plural(len(report['ready']), 'issue')} ready to build now."
    for row in report["ready"]:
        yield f"  #{row['issue']} {row['goal']}" + (f" (after {', '.join(f'#{number}' for number in row['after'])})" if row["after"] else "") + f" {row['url']}"
        yield from (f"      {item['id']}: {item['text']} ({item['from']})" for item in row["done_when"])
    yield from (f"  Not #{row['issue']}: {row['why']}." for row in report["dropped"])
    if "brief" in report:
        yield f"Written to {report['brief']}. Next, {report['next_action']}: {report['next_command']}"
