"""Show drafts for GitHub issues exactly as they would be sent, and send those the user approved, once. Nothing else here writes.

A draft's code is made from the place and the whole draft, so an approval holds for what was shown, and for one sending of it.
What stands on GitHub already is not sent again.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from itertools import count
import json
from pathlib import Path
import re
import time
from typing import Any
from urllib.parse import quote

from ..core import redaction as _redaction
from ..core import storage as _storage
from ..pull_requests import pull_requests as _pull_requests
from . import issue_command as _issue_command
from . import issue_leads as _issue_leads
from . import issue_privacy as _issue_privacy
from . import issue_reader as _issue_reader
from . import issue_shelf as _issue_shelf
from . import issue_text as _issue_text

MOST = 25  # Drafts at a time, so that a person can read them all.
PAUSE = 1.0  # Seconds GitHub asks for between two writes.
TITLE, BODY = 256, 65_536  # Characters GitHub takes.
SORTS = ("ADMIN", "MAINTAIN", "WRITE", "TRIAGE")  # Who may label, assign and close.
FIELDS = {"open": ({"title", "body"}, {"labels", "assignees"}), "comment": ({"issue", "body"}, set()), "label": ({"issue"}, {"add", "remove"}),
          "assign": ({"issue", "to"}, set()), "close": ({"issue", "as"}, {"of"})}
REASONS = ("completed", "not planned", "duplicate")
READERS = {"INTERNAL": "internal: everyone in its enterprise", "PRIVATE": "private: those who can open it"}
UNSEEN = "Look for what is not checked: the bare name of a private repository, and a secret that an address writes in codes, such as %73%6B for sk."
CODE = re.compile(r"```.*?(?:```|\Z)|~~~.*?(?:~~~|\Z)|`[^`\n]*`", re.DOTALL)
WHO = re.compile(r"(?<![a-z\d@])@[a-z\d][a-z\d-]{0,38}(?:/[\w-]+)?", re.IGNORECASE)
DRAFTS = """query Drafts($owner: String!, $name: String!) { repository(owner: $owner, name: $name) {
  issues(states: OPEN, first: 100, orderBy: {field: CREATED_AT, direction: DESC}) { nodes { number title url viewerDidAuthor } } LABELS } }"""


def run(args: argparse.Namespace) -> int:
    return _issue_command.answer(lambda: send(_storage.resolve_path(args.target_dir), args.repo, args.source, args.approve), _text)


def send(root: Path, repository: str | None, source: str, approved: list[str] | None) -> dict[str, Any]:
    place, about = _issue_reader.home(root, repository)
    name, reach = about["name"], about["reach"]
    drafts = [{key: value.replace("\r\n", "\n") if isinstance(value, str) else value for key, value in draft.items()} for draft in _issue_command.given(source, "drafts")]
    if not 0 < len(drafts) <= MOST:
        raise ValueError(f"Give 1 to {MOST} drafts at a time, so that a person can read them all; {source} holds {len(drafts)}.")
    if about["isArchived"]:
        raise ValueError(f"{name} is archived, so nothing can be sent there.")
    for other, there in _issue_reader.beside(root, place) if reach else ():
        if _issue_reader.wider(reach, there):
            raise ValueError(f"This checkout belongs to {other}, which " + ("this account cannot read" if there is None else f"is {_issue_reader.readable_by(there)}")
                             + f", and {name} is {_issue_reader.readable_by(reach)}. Nothing goes from here to there: the user can write it on GitHub.")
    desk = _Desk(root, place, about, drafts)
    rows = [desk.look(draft) for draft in drafts]
    readers = READERS.get(about["visibility"]) or ("public: anyone" if reach == _issue_reader.EVERYONE else f"public on {reach}: everyone who uses that server")
    report = {"success": True, "repository": name, "readers": readers, "sent": False, "drafts": rows}
    if any(row["problems"] for row in rows):
        return report | {"success": False, "error": "Nothing can be sent until these drafts are put right"}
    if approved is None:
        return report | ({"unchecked": UNSEEN, "next_action": "show the user all of this, and send the drafts they say yes to, by their codes",
                          "next_command": _issue_command.following(root, repository, "send", "--from", source, "--approve", "CODES")} if not all(row["already"] for row in rows) else {})
    if unknown := [code for code in approved if not any(code == row["code"] or code in row["before"] for row in rows)]:
        raise ValueError(f"No draft has the code {', '.join(unknown)}: what {source} says now is not what was shown. Nothing was sent. Leave out --approve, and show the user the drafts again.")
    return report | _deliver(place[0], about["nameWithOwner"], desk.shelf, [row for row in rows if row["code"] in approved])


def _deliver(host: str, name: str, shelf: _issue_shelf.Shelf, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Send these one at a time, and stop at the first that GitHub does not take. `sent` is None where nobody can tell."""
    sent = False
    for row in rows:
        row["approved"] = True
        if row["already"] or not _claimed(shelf, row):
            continue
        for method, path, body in row["writes"]:
            if sent:
                time.sleep(PAUSE)
            words = ("--input", "-") if body is not None else ()
            try:
                answer = json.loads(_pull_requests._gh(host, "api", "--method", method, f"repos/{name}/{path}", *words, prompt=json.dumps(body) if words else None))
            except ValueError as exc:
                if refused := isinstance(exc, _pull_requests.Refused):
                    shelf.change(lambda kept, code=row["code"]: kept["sent"].pop(code))
                    after = "The drafts after it were not sent: the same command goes on from there"
                else:
                    after = "It may have arrived all the same, so look on GitHub first. The same command goes on with the drafts after it"
                return {"success": False, "sent": sent or (False if refused else None), "error": f"{str(exc).rstrip('.')}. It was to {row['says']}. {after}"}
            sent = True
            row["url"] = answer.get("html_url") if isinstance(answer, dict) else row["at"]  # GitHub answers with all labels where one was changed.
            row["left_out"] += _left_out(answer, body or {})
        shelf.change(lambda kept, code=row["code"], url=row["url"]: kept["sent"].update({code: url}))
    return {"sent": sent}


def _claimed(shelf: _issue_shelf.Shelf, row: dict[str, Any]) -> bool:
    """Take the code of a draft before it is sent, unless another run has. It stays taken, without a link, where nobody learns what became of it."""
    def take(kept: dict[str, Any]) -> None:
        if row["code"] in kept["sent"]:
            row["before"][row["code"]] = kept["sent"][row["code"]]
        else:
            kept["sent"][row["code"]] = ""

    shelf.change(take)
    return row["code"] not in row["before"]


def _left_out(answer: Any, body: dict[str, Any]) -> list[str]:
    """What GitHub took without a word and did not do, as it does for an account that may not."""
    labels = answer if isinstance(answer, list) else answer.get("labels", ())
    has = {"label": {label["name"].lower() for label in labels}, "assignee": {who["login"].lower() for who in (answer.get("assignees", ()) if isinstance(answer, dict) else ())}}
    return [f"{kind} {name}" for kind, names in (("label", body.get("labels", ())), ("assignee", body.get("assignees", ()))) for name in names if name.lower() not in has[kind]]


class _Desk:
    """Checks drafts against what stands on GitHub, asked for once."""

    def __init__(self, root: Path, place: _issue_reader.Place, about: dict[str, Any], drafts: list[dict[str, Any]]) -> None:
        self.place, self.about, self.sorts = place, about, about["viewerPermission"] in SORTS
        labels = list(dict.fromkeys(label for draft in drafts for key in ("labels", "add", "remove") for label in _names(draft.get(key))))
        found = _pull_requests._query(place, DRAFTS.replace("LABELS", " ".join(f"l{at}: label(name: {json.dumps(label)}) {{ name }}" for at, label in enumerate(labels))))
        self.titles = {_plain(issue["title"]): issue for issue in reversed(found["issues"]["nodes"])}
        self.labels = {label for at, label in enumerate(labels) if found[f"l{at}"]}
        numbers = list(dict.fromkeys(draft[key] for draft in drafts for key in ("issue", "of") if type(draft.get(key)) is int))
        self.issues = _issue_reader.several(place, "Issues", f"{_issue_reader.FACTS} databaseId comments(last: 20) {{ {_issue_reader.COMMENTS} }}", numbers)
        self.shelf = _issue_shelf.shelf(root, place)
        self.alike = _issue_leads.alike(self.shelf.load())
        self.sent = {code: url for shelf in _issue_shelf.everywhere(root, self.shelf.path.name) for code, url in shelf.load()["sent"].items()}
        self.gate = _issue_privacy.Gate(root, place, about)
        self.looked: list[dict[str, Any]] = []

    def look(self, draft: dict[str, Any]) -> dict[str, Any]:
        """A draft as it would be sent, with what stands in its way. Of one with a secret nothing is shown but the place."""
        row: dict[str, Any] = {"code": "", "says": f"{draft.get('do')}", "body": None, "writes": [], "problems": [], "notes": [], "already": None, "before": {}, "approved": False, "at": None,
                               "url": None, "left_out": []}
        self.looked.append(draft)
        if (first := self.looked.index(draft) + 1) < len(self.looked):
            return row | {"problems": [f"it is the same as draft {first}"]}
        if wrong := _shape(draft):
            return row | {"problems": [wrong]}
        said = {key: value if isinstance(value, str) else "\n".join("" if name in self.labels else name for name in _names(value)) for key, value in draft.items()}
        if secrets := [f"line {line} of its {key} holds what looks like a secret: write {_redaction.REDACTED} in its place" for key, text in said.items() if (line := _issue_privacy.secret(text))]:
            return row | {"says": "not shown, because of a secret", "problems": secrets}
        texts = {key: draft[key] for key in ("title", "body") if key in draft}
        row["problems"] = [f"its {key} {problem}" for key, text in texts.items() for problem in self.gate.unfit(text)]
        row["body"] = draft.get("body")
        if missing := [number for number in (draft.get("issue"), draft.get("of")) if number is not None and number not in self.issues]:
            row["problems"] += [f"there is no issue #{number}" for number in missing]
            return row
        row["problems"] += [f"{self.about['name']} has no label {label}" for label in _names([*draft.get("labels", ()), *draft.get("add", ())]) if label not in self.labels]
        row |= getattr(self, "_" + draft["do"])(draft, row["problems"])
        whole = "\n".join(texts.values())
        row["notes"] += [f"It notifies {', '.join(who)}."] if (who := list(dict.fromkeys(WHO.findall(_issue_leads.LINK.sub(" ", CODE.sub(" ", whole)))))) else []
        row["notes"] += [f"It may name a folder on somebody's computer: {found}."] if (found := _issue_privacy.folders(whole)) else []
        if row["problems"]:
            row["writes"] = []
        else:
            row["at"] = self.issues[draft["issue"]]["url"] if "issue" in draft else None
            for times in count():  # What was sent under a code needs another one to go out again.
                row["code"] = _issue_text.digest(json.dumps([self.place, self.about["visibility"], draft, times], sort_keys=True))[:10]
                if row["code"] not in self.sent:
                    break
                row["before"][row["code"]] = self.sent[row["code"]]
        return row

    # One method for each thing a draft can do: how to say it, what to write, and whether it stands there already.

    def _open(self, draft: dict[str, Any], problems: list[str]) -> dict[str, Any]:
        labels, people, there = _names(draft.get("labels")), _names(draft.get("assignees")), self.titles.get(_plain(draft["title"]))
        if there and not there["viewerDidAuthor"]:
            problems.append(f"#{there['number']} has this title already, by someone else: comment there, or say in the title what differs")
        if (labels or people) and not self.sorts:
            problems.append(f"this account cannot label or assign in {self.about['name']}: leave that out")
        says = f"open “{draft['title']}”" + (f", labelled {', '.join(labels)}" if labels else "") + (f", assigned to {', '.join(people)}" if people else "")
        body = {"title": draft["title"], "body": draft["body"]} | ({"labels": labels} if labels else {}) | ({"assignees": people} if people else {})
        return {"says": says, "writes": [("POST", "issues", body)], "already": there["url"] if there else None,
                "notes": [] if there else [f"It notifies those who watch {self.about['name']}.", *(f"It reads like {name}." for name in self.alike(draft["title"], draft["body"]))]}

    def _comment(self, draft: dict[str, Any], problems: list[str]) -> dict[str, Any]:
        issue = self.issues[draft["issue"]]
        there = next((said["url"] for said in issue["comments"]["nodes"] if said["viewerDidAuthor"] and _plain(said["body"]) == _plain(draft["body"])), None)
        return {"says": f"comment on {_named(issue)}", "writes": [("POST", f"issues/{issue['number']}/comments", {"body": draft["body"]})], "already": there, "notes": [_followed(issue)]}

    def _label(self, draft: dict[str, Any], problems: list[str]) -> dict[str, Any]:
        issue, has = self._sorted(draft, problems, "label"), {label["name"].lower() for label in self.issues[draft["issue"]]["labels"]["nodes"]}
        add, remove = _names(draft.get("add")), _names(draft.get("remove"))
        path, missing = f"issues/{issue['number']}/labels", [label for label in add if label.lower() not in has]
        says = " and ".join([*([f"add {', '.join(add)}"] if add else []), *([f"take off {', '.join(remove)}"] if remove else [])])
        writes = [*([("POST", path, {"labels": missing})] if missing else []), *(("DELETE", f"{path}/{quote(label, safe='')}", None) for label in remove if label.lower() in has)]
        return {"says": f"label {_named(issue)}: {says}", "writes": writes, "already": None if writes else issue["url"]}

    def _assign(self, draft: dict[str, Any], problems: list[str]) -> dict[str, Any]:
        issue, people = self._sorted(draft, problems, "assign"), _names(draft["to"])
        there = {name.lower() for name in people} <= {who["login"].lower() for who in issue["assignees"]["nodes"]}
        return {"says": f"assign {_named(issue)} to {', '.join(people)}", "writes": [("POST", f"issues/{issue['number']}/assignees", {"assignees": people})],
                "already": issue["url"] if there else None}

    def _close(self, draft: dict[str, Any], problems: list[str]) -> dict[str, Any]:
        issue, reason = self._sorted(draft, problems, "close"), draft["as"]
        body, how = {"state": "closed", "state_reason": reason.replace(" ", "_")}, f"as {reason}"
        if reason == "duplicate":
            other = self.issues[draft["of"]]
            body["duplicate_issue_id"], how = other["databaseId"], f"as a duplicate of {_named(other)}"
        return {"says": f"close {_named(issue)} {how}", "writes": [("PATCH", f"issues/{issue['number']}", body)], "already": issue["url"] if issue["state"] == "CLOSED" else None,
                "notes": [_followed(issue)]}

    def _sorted(self, draft: dict[str, Any], problems: list[str], what: str) -> dict[str, Any]:
        """The issue a draft is about, for what only those who sort issues, or its author when closing, may do."""
        issue = self.issues[draft["issue"]]
        if not (self.sorts or what == "close" and issue["viewerDidAuthor"]):
            problems.append(f"this account cannot {what} issues in {self.about['name']}")
        return issue


def _shape(draft: dict[str, Any]) -> str | None:
    """What is wrong with a draft before GitHub is looked at."""
    if not isinstance(do := draft.get("do"), str) or do not in FIELDS:
        return "its `do` must be open, comment, label, assign or close"
    needs, may = FIELDS[do]
    needs = needs | ({"of"} if draft.get("as") == "duplicate" else set())
    if wrong := (needs - draft.keys()) | (draft.keys() - needs - may - {"do"}):
        return f"{do} takes {', '.join(sorted(needs | may))}; missing or unknown: {', '.join(sorted(wrong))}"
    for key, most in (("title", TITLE), ("body", BODY)):
        if key in draft and not (isinstance(draft[key], str) and draft[key].strip() and len(draft[key]) <= most):
            return f"its {key} must be text of 1 to {most:,} characters"
    if len(draft.get("title", "").splitlines()) > 1:
        return "its title must be one line"
    if any(type(draft.get(key, 1)) is not int for key in ("issue", "of")):
        return "it takes the number of an issue"
    lists = [draft[key] for key in ("labels", "assignees", "add", "remove", "to") if key in draft]
    if any(names != [] and not _names(names) for names in lists) or do in ("label", "assign") and not any(lists):
        return "labels and people are lists of names"
    return "its `as` must be completed, not planned or duplicate" if do == "close" and draft["as"] not in REASONS else None


def _names(value: Any) -> list[str]:
    """A list of names as given; nothing where it is no such list."""
    return list(dict.fromkeys(value)) if isinstance(value, list) and all(isinstance(name, str) and name.strip() for name in value) else []


def _named(issue: dict[str, Any]) -> str:
    return f"#{issue['number']} “{_issue_text.headline(issue['title'], 100)}”"


def _followed(issue: dict[str, Any]) -> str:
    """Who hears of it."""
    opened = None if issue["viewerDidAuthor"] else _issue_reader.login(issue["author"])
    return f"It notifies those who follow #{issue['number']}" + (f", such as {opened}, who opened it." if opened else ".")


def _plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def _text(report: dict[str, Any]) -> Iterator[str]:
    yield f"{report['repository']} is {report['readers']} can read what is sent there." + (" Nothing has been sent." if report["sent"] is False else "")
    for number, row in enumerate(report["drafts"], 1):
        yield ""
        yield f"{number}. [{row['code'] or 'not ready'}] {row['says']}"
        yield from (f"   Put right: {problem}" for problem in row["problems"])
        yield from (f"   {note}" for note in row["notes"])
        yield from _issue_text.quote(row["body"] or "", "   ")
        if row["already"]:
            yield f"   Already there: {row['already']}"
        elif row["url"]:
            yield f"   Sent: {row['url']}" + (f". GitHub left out: {', '.join(row['left_out'])}" if row["left_out"] else "")
        elif row["before"]:
            url = list(row["before"].values())[-1]
            yield (f"   Sent before: {url}. " if url else "   Sent before, but GitHub's answer never came: look there first. ") + "It goes out again only with a new yes."
    yield ""
    if "error" in report:
        yield f"{report['error']}."
    elif "next_command" in report:
        yield report["unchecked"]
        yield f"Next, {report['next_action']}: {report['next_command']}"
