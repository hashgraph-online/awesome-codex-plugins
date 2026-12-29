"""Tie a plan's requirements to the issues they come from, and tell what changed there since.

A requirement names its source in the brief, as the link of an issue or a comment. `keep` checks whose words those are and
saves their hash; `changes` compares them with GitHub. Once the brief follows such a change, the project's ledger, or the
plan's own contract check, says what has to be built again.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator
from contextlib import suppress
import copy
from pathlib import Path
import re
from typing import Any

from ..core import git_files as _git_files
from ..core import storage as _storage
from ..core import wording as _wording
from ..plan import artifacts as _artifacts
from ..project import brief as _brief
from ..project import projects as _projects
from ..pull_requests import pull_requests as _pull_requests
from . import issue_command as _issue_command
from . import issue_leads as _issue_leads
from . import issue_reader as _issue_reader
from . import issue_record as _issue_record
from . import issue_shelf as _issue_shelf
from . import issue_text as _issue_text

LINK = re.compile(r"https?://(?P<host>[\w.-]+)/(?P<name>[\w.-]+/[\w.-]+)/issues/(?P<number>\d+)(?:\?[^\s#)]*)?(?:#issuecomment-(?P<comment>\d+))?")
SHOWN = re.compile(r"\b(?:shown by|source:) `?((?!https?:)[^\s`]+:\d+)", re.IGNORECASE)  # A line of the project that shows what no one with a say asked for.
SETTLE = ("Tell the user what changed. Where it alters a requirement, alter that in the brief; a report alters one only when the user confirms it. "
          "Then tie the plan to its issues again")
NEWS = "None of this stops the build: tell the user of it in a line each"
CHANGES, NEWEST = 30, 10  # Rows shown of what stops a build, and of news.
TEXT, TEXTS = 1200, 18_000  # Characters shown of one text, and of all together: a host cuts an answer of more than 30,000.


def run(args: argparse.Namespace) -> int:
    folder, root = _storage.resolve_path(args.planning_dir), _storage.resolve_path(args.target_dir)
    if args.issues_action == "keep":
        confirmed = {req_id: words for ids, words in args.confirmed for req_id in re.split(r"[\s,]+", ids.strip())}
        return _issue_command.answer(lambda: keep(root, folder, confirmed), _keep_text)
    return _issue_command.answer(lambda: changes(root, folder), _changes_text)


# What GitHub holds now.

def _read(root: Path, name: str, number: int) -> dict[str, Any]:
    """An issue as the record holds it, with the whole text of every part."""
    place, about = _issue_reader.home(root, name)
    issue, parts = _issue_shelf.whole(root, place, about, number)
    title, mark = _issue_text.headline(issue["title"]), _mark(issue, issue["comment_count"])
    return {"name": f"{about['name']}#{number}", "place": name, "number": number, "url": issue["url"], "title": title, "ours": about["ours"], "reach": about["reach"], **mark,
            "whole": len(issue["comments"]) == issue["comment_count"], "parts": parts, "digest": _issue_text.says(title, mark["state"], parts)}


def _mark(issue: dict[str, Any], comments: int) -> dict[str, Any]:
    """What tells whether an issue moved: its time, which GitHub changes with every edit, and how many comments it has, as some may go. A pull request
    of another repository stays out: that may be private, and Git may carry the record."""
    around = _issue_reader.around(issue)
    return {"state": around["state"], "updated_at": issue["updatedAt"], "comments": comments, "pulls": [pull for pull in around["pulls"] if pull["name"].startswith("#")]}


def _key(issue: dict[str, Any]) -> str:
    """An issue under the name that the brief's links give it, which holds when its repository gets another."""
    return f"{issue['place']}#{issue['number']}"


# Tying a plan to its issues.

def keep(root: Path, folder: Path, confirmed: dict[str, str]) -> dict[str, Any]:
    folder = _issue_record.holder(folder) or folder
    source = _brief_file(folder)
    requirements = _requirements(_storage.read_text(source))
    if unknown := sorted(confirmed.keys() - requirements.keys()):
        raise ValueError(f"{source.name} has no requirement {', '.join(unknown)}.")
    links, elsewhere = {}, []
    for req_id, said in requirements.items():
        found = list(LINK.finditer(said))
        links[req_id] = [link for link in found if _pull_requests.signed_in(_pull_requests.server_name(link["host"]))]
        elsewhere += [link[0] for link in found if link not in links[req_id]]
    wanted = dict.fromkeys(_target(link) for found in links.values() for link in found)
    if not wanted:
        raise ValueError(f"No requirement in {source.name} names an issue that `gh` can look up: put the link of the issue or comment it comes from into each one's text."
                         + (f" If none comes from an issue any more, delete {folder / _issue_record.RECORD}." if _storage.has_record(folder / _issue_record.RECORD) else ""))
    issues = {target: _read(root, *target) for target in wanted}
    before = _issue_record.load(folder) if _storage.has_record(folder / _issue_record.RECORD) else None
    _all_seen(root, before, list(issues.values()))
    into, rows, open_questions = _pulls_into(root), {}, []
    for req_id, said in requirements.items():
        told, missing = _named(links[req_id], issues)
        place, wording = SHOWN.search(said), _issue_text.digest(said)
        shown = {"at": place[1], "says": _issue_leads.in_project(root, into["trunk"], place[1])} if place else None
        words = confirmed.get(req_id) or _still(before, req_id, wording)
        rows[req_id] = {"parts": [part["url"] for part in told], "confirmed": words, "shown_by": shown, "wording": wording}
        unread = not all(issues[_target(link)]["whole"] for link in links[req_id])
        if missing and not (words and unread):  # The user's word settles what is too old to be read.
            open_questions.append(f"{req_id} names a comment that is not there{', or is older than those that are read' if unread else ''}: {', '.join(missing)}")
        elif shown and not shown["says"]:
            open_questions.append(f"{req_id} names {shown['at']}, which is no line of the default branch")
        elif not (words or shown or any(part["counts"] for part in told)):
            open_questions.append(f"{req_id} rests only on a report, by " + ", ".join(dict.fromkeys(f"{part['by']} ({part['standing']})" for part in told)) if told
                                  else f"{req_id} names no issue or comment that `gh` can look up")
    if open_questions:
        raise ValueError("; ".join(open_questions) + ". Ask the user in one message which of these they want, take out the others, and pass their words with "
                         "--confirmed REQ \"WORDS\".")
    for reach in dict.fromkeys(issue["reach"] for issue in issues.values()):
        _issue_shelf.stay_private([issue["name"] for issue in issues.values() if issue["reach"] == reach], reach, folder, source, folder / _issue_record.RECORD)
    used, checkout = {url for row in rows.values() for url in row["parts"]}, _git_files.checkout(root)
    record = {"version": 1, "target": None if checkout == _git_files.checkout(folder) else str(checkout or root), "requirements": rows, "changed": None,
              "issues": [issue | {"closes": _closing(issue, into), "quiet": _issue_reader.wider(into["reach"], issue["reach"]), "parts": _kept(issue["parts"], used)} for issue in issues.values()]}
    _issue_record.save(folder, record, before)
    return {"success": True, "record": str(folder / _issue_record.RECORD), "requirements": rows, "elsewhere": list(dict.fromkeys(elsewhere)),
            "issues": [{key: issue[key] for key in ("name", "url", "title", "state", "reach", "quiet", "closes", "pulls")} for issue in record["issues"]]}


def _brief_file(folder: Path) -> Path:
    found = _projects.requirement_source(folder) or _artifacts.requirement_source_spec(folder) or folder / "spec.md"
    if not found.is_file():
        raise ValueError(f"{folder} holds no brief: write it there as spec.md, with the link of the issue or comment behind each requirement.")
    return found


def _requirements(text: str) -> dict[str, str]:
    """What the brief says of each requirement, with the links it names."""
    said: dict[str, list[str]] = {}
    for passage in _brief.passages(text):
        for req_id in sorted(passage.ids):
            said.setdefault(req_id, []).append(f"{passage.under} {passage.text}")
    return {req_id: "\n".join(rows) for req_id, rows in said.items()}


def _target(link: re.Match[str]) -> tuple[str, int]:
    return f"{_pull_requests.server_name(link['host'])}/{link['name']}".lower(), int(link["number"])


def _named(links: list[re.Match[str]], issues: dict[tuple[str, int], dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """The parts these links lead to, and the links that lead nowhere."""
    told, missing = {}, []
    for link in links:
        body, *comments = issues[_target(link)]["parts"]
        part = next((part for part in comments if part["url"].endswith(f"#issuecomment-{link['comment']}")), None) if link["comment"] else body
        if part:
            told[part["url"]] = part
        else:
            missing.append(link[0])
    return list(told.values()), missing


def _kept(parts: list[dict[str, Any]], used: set[str]) -> list[dict[str, Any]]:
    """What is saved of each part: whose it is and its hash, and its words only where a requirement rests on them."""
    return [{key: part[key] for key in ("url", "by", "standing", "counts", "at", "sha256", "folded", *(("text",) if part["url"] in used else ()))} for part in parts]


def _still(before: dict[str, Any] | None, req_id: str, wording: str) -> str | None:
    """What the user said earlier of this requirement, while it is worded as it was then."""
    row = before["requirements"].get(req_id) if before else None
    return row["confirmed"] if row and row["wording"] == wording else None


def _all_seen(root: Path, before: dict[str, Any] | None, issues: list[dict[str, Any]]) -> None:
    """Tie a plan to no words that nobody was told of: what an issue says must be what the record or `changes` had of it, or else what `issues read` showed."""
    told = (before["changed"] or {"digests": {}})["digests"] if before else {}
    seen = {_key(issue): (issue["digest"], told.get(_key(issue))) for issue in before["issues"]} if before else {}
    if changed := [issue["name"] for issue in issues if _key(issue) in seen and issue["digest"] not in seen[_key(issue)]]:
        raise ValueError(f"{', '.join(changed)} changed and nobody has seen how: run `issues changes` first.")
    if unread := [issue["url"] for issue in issues if _key(issue) not in seen and _issue_shelf.unread(root, _pull_requests.repositories(root, issue["place"])[0], issue)]:
        raise ValueError(f"Not read here as {'it is' if len(unread) == 1 else 'they are'} now: {', '.join(unread)}. `issues read LINK` shows what an issue says, which the brief may "
                         "have to follow.")


# What may be said where.

def _pulls_into(root: Path) -> dict[str, Any]:
    """Where a pull request from here goes: the repository, whom it reaches, and its default branch as it was fetched last."""
    into = {"place": "", "reach": None, "trunk": _git_files.first_ref(root, _git_files.DEFAULT_REFS)}
    with suppress(ValueError):  # No remote leads to a server, or this account cannot read what is there, as where that is not GitHub.
        place = _pull_requests.repositories(root, None)[0]
        into["place"] = "/".join(place).lower()
        about = _issue_reader.look(root, place)
        into |= {"reach": about["reach"], "trunk": about["trunk"]}
    return into


def _closing(issue: dict[str, Any], into: dict[str, Any]) -> str | None:
    """The line that has a pull request close the issue; None where no line does, or where not all who read it may know of the issue."""
    if issue["place"] == into["place"]:
        return f"Closes #{issue['number']}"
    servers = {place.partition("/")[0] for place in (issue["place"], into["place"]) if place}
    return None if len(servers) > 1 or _issue_reader.wider(into["reach"], issue["reach"]) else f"Closes {_issue_reader.short(issue['url'], '')}"


# Telling what changed since.

def changes(root: Path, folder: Path) -> dict[str, Any]:
    if (held := _issue_record.holder(folder)) is None:
        raise ValueError(f"The plan in {folder} is not tied to an issue: `issues keep` does that.")
    was = _issue_record.load(held)
    record = copy.deepcopy(was)
    used = {url for row in record["requirements"].values() for url in row["parts"]}
    rows, news, digests = [], [], {}
    for name in dict.fromkeys(issue["place"] for issue in record["issues"]):
        issues = [issue for issue in record["issues"] if issue["place"] == name]
        place, about = _issue_reader.home(root, name)
        if issues[0]["ours"] and not about["ours"]:
            raise ValueError(f"This plan was tied to {about['name']} in a checkout that comes from that owner. {root} does not, so nothing here says whose word counts: "
                             "pass the checkout that does as --target-dir" + (f", which was {was['target']}." if was["target"] else "."))
        _issue_shelf.stay_private([issue["name"] for issue in issues], about["reach"], held, held / _issue_record.RECORD)
        kept = _issue_shelf.shelf(root, place).load()
        marks = _issue_reader.several(place, "Marks", f"{_issue_reader.MOVES} comments {{ totalCount }}", [issue["number"] for issue in issues])
        for issue in issues:
            if issue["number"] not in marks:
                rows.append({"issue": issue["name"], "what": "is gone from GitHub, deleted or moved: what the user still wants of it has them as its source now", "url": issue["url"],
                             "requirements": _resting(record, issue["parts"])})
                continue
            now = _mark(marks[issue["number"]], marks[issue["number"]]["comments"]["totalCount"])
            found = list(_surroundings(issue, now, _issue_reader.pulls(marks[issue["number"]])))
            mark, known = [now["updated_at"], now["comments"]], kept["read"].get(str(issue["number"]))
            # A label moves an issue, and folding a comment may not: where it was read as it is now, that says whether its words changed.
            if known[2] != issue["digest"] if known and known[:2] == mark else mark != [issue["updated_at"], issue["comments"]]:
                read = _under(issue, _read(root, name, issue["number"]))
                digests[_key(issue)] = read["digest"]
                found += _compared(record, issue, read, kept)
                if read["digest"] != issue["digest"] and not any(map(_matters, found)):  # News is told once.
                    issue |= read | {"parts": _kept(read["parts"], used)}
            if any(map(_matters, found)):
                rows += found
            else:
                news += found
    more = max(0, len(rows) - CHANGES) + max(0, len(news) - NEWEST)
    rows, news = sorted(rows, key=lambda row: not _matters(row))[:CHANGES], news[:NEWEST]
    record["changed"] = {"digests": digests, "says": [_issue_text.NOTE, *map(_says, rows)]} if rows else None
    _issue_record.save(held, record, was)
    return {"success": True, "changed": bool(rows), "issues": [issue["name"] for issue in record["issues"]], "changes": rows, "news": news, "more": more,
            "cut": _fit([*rows, *news]), **({"next_action": SETTLE, "next_command": _issue_command.following(root, None, "keep", "--planning-dir", str(held))} if rows else {"next_action": NEWS} if news else {})}


def _matters(row: dict[str, Any]) -> bool:
    """Whether the user has to settle it before more is built: whatever a requirement rests on, and all that someone with a say wrote or did. What
    alters no word of theirs has None as its `counts`."""
    return bool(row["requirements"]) or row.get("counts", True)


def _resting(record: dict[str, Any], parts: Iterable[dict[str, Any]]) -> list[str]:
    """The requirements that rest on any of these parts."""
    urls = {part["url"] for part in parts}
    return [req_id for req_id, row in record["requirements"].items() if urls.intersection(row["parts"])]


def _surroundings(issue: dict[str, Any], now: dict[str, Any], pulls: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    built = now["state"] == "closed as completed" and any(pull["own"] and pull["state"] == "merged" for pull in pulls)
    if now["state"] != issue["state"] and not built:  # The user's own merge closed it, which is no news.
        yield {"issue": issue["name"], "what": f"is {now['state']} now; it was {issue['state']}", "url": issue["url"], "requirements": []}
    known = {(pull["name"], pull["state"]) for pull in issue["pulls"]}
    for pull in now["pulls"]:
        if (pull["name"], pull["state"]) not in known and not pull["own"]:
            yield {"issue": issue["name"], "what": "has a pull request that " + ("closed" if pull["state"] == "merged" else "would close") + f" it, {pull['name']} ({pull['state']})",
                   "url": pull["url"], "requirements": []}


def _under(issue: dict[str, Any], read: dict[str, Any]) -> dict[str, Any]:
    """What was read, under the links that the record has: GitHub follows a repository's old name, and answers with the new one."""
    return read | {"name": issue["name"], "url": issue["url"], "parts": [part | {"url": part["url"].replace(read["url"], issue["url"], 1)} for part in read["parts"]]}


def _compared(record: dict[str, Any], issue: dict[str, Any], read: dict[str, Any], shelf: _issue_shelf.Kept) -> Iterator[dict[str, Any]]:
    """What an issue says now that the record does not have, and the other way round."""
    kept, now = ({part["url"]: part for part in found["parts"]} for found in (issue, read))
    if read["title"] != issue["title"]:
        yield {"issue": issue["name"], "what": f"is called “{read['title']}” now; it was “{issue['title']}”", "url": issue["url"],
               "counts": read["parts"][0]["counts"], "requirements": _resting(record, read["parts"][:1])}
    oldest = "" if read["whole"] else next((part["at"] for part in read["parts"][1:]), "~")
    for url, part in kept.items():
        rests = _resting(record, [part])
        if url not in now and part["at"] >= oldest:
            yield {"issue": issue["name"], "what": f"lost a comment by {part['by']}", "url": url, "standing": part["standing"], "counts": part["counts"], "was": part.get("text"),
                   "requirements": rests}
        elif url not in now and rests:  # It is only beyond what is read, so nothing says that it changed.
            yield {"issue": issue["name"], "what": f"has so many newer comments that the one by {part['by']} behind {', '.join(rests)} is not read any more: "
                   "nobody can tell whether it changed", "url": url, "counts": None, "requirements": []}
    for url, part in now.items():
        was, counts = kept.get(url), part["counts"] or bool(part["edited"] and part["edited"]["counts"])
        row = {"issue": issue["name"], "url": url, "by": part["by"], "standing": part["standing"], "counts": counts, "requirements": _resting(record, [part])}
        if was is None:
            if not part["folded"] and not _issue_shelf.sent(shelf, part):
                yield row | {"what": f"has a new comment by {part['by']}", "now": part["text"]}
        elif part["folded"] != was["folded"]:
            yield row | {"what": f"has a comment by {part['by']} that " + (f"was folded as {part['folded']}" if part["folded"] else "is no longer folded"),
                         "standing": (was if part["folded"] else part)["standing"], "counts": was["counts"] or part["counts"], "now": part["text"]}
        elif part["sha256"] != was["sha256"] and not part["folded"]:
            what = f"has an edited {'text' if url == issue['url'] else 'comment'} by {part['by']}"
            if was.get("text") == part["text"]:
                yield row | {"what": f"{what}, which reads as before: only its spacing or a hidden comment changed", "counts": None, "requirements": []}
                continue
            before, after = _brief.excerpt([["", was["text"]]], [["", part["text"]]]) if "text" in was else (None, part["text"])
            yield row | {"what": what, "was": before, "now": after}


def _fit(rows: list[dict[str, Any]]) -> bool:
    """Cut these texts so that all of them are read; whether that cut any."""
    texts = [(row, when) for row in rows for when in ("was", "now") if row.get(when)]
    room, cut = max(160, min(TEXT, TEXTS // (len(texts) or 1))), False
    for row, when in texts:
        cut |= len(row[when]) > room
        row[when] = _wording.brief(row[when], room)
    return cut


# What a person reads.

def _says(row: dict[str, Any]) -> str:
    ids = row["requirements"]
    return (f"{row['issue']} {row['what']}" + (f" ({row['standing']})" if "standing" in row else "") + (", a report" if row.get("counts") is False else "")
            + (f"; {', '.join(ids)} rest{'s' if len(ids) == 1 else ''} on it" if ids else ""))


def _keep_text(report: dict[str, Any]) -> Iterator[str]:
    for issue in report["issues"]:
        yield f"{issue['name']} “{issue['title']}” ({issue['state']}, {_issue_reader.readable_by(issue['reach'])})"
        yield (f"  For the pull request, on a line of its own; it closes the issue once merged into the default branch: {issue['closes']}" if issue["closes"] else
               "  Not all who will read the pull request can read this: name it and repeat what it says in no commit, branch, test or pull request, and close it by hand." if issue["quiet"] else
               "  It is on another server than the pull request will be, so close it by hand.")
        yield from (f"  Careful: {_issue_reader.closes(pull)} it already: {pull['url']}" for pull in issue["pulls"])
    for req_id, row in report["requirements"].items():
        shown = row["shown_by"]
        yield (f"{req_id}: {', '.join(row['parts']) or 'no issue'}" + (f", shown by {shown['at']} “{_issue_text.headline(shown['says'], 160)}”" if shown else "")
               + (f", confirmed: {row['confirmed']}" if row["confirmed"] else ""))
    if report["elsewhere"]:
        yield f"Not looked up, because `gh` has no sign-in there, so no change of these will be told: {', '.join(report['elsewhere'])}"
    yield f"Saved in {report['record']}"


def _changes_text(report: dict[str, Any]) -> Iterator[str]:
    rows, news = report["changes"], report["news"]
    if not rows:
        yield f"Nothing {'stops the plan' if news else 'changed'} in {', '.join(report['issues'])}."
    if rows or news:
        yield _issue_text.NOTE
    for row in rows:
        yield from _row_text(row)
    if rows:
        yield f"{report['next_action']}: {report['next_command']}"
    if news:
        yield f"{NEWS}:"
    for row in news:
        yield from _row_text(row)
    if report["more"] or report["cut"]:
        yield (f"{report['more']} more are not shown. " if report["more"] else "") + "`issues read NUMBER --full` shows an issue whole."


def _row_text(row: dict[str, Any]) -> Iterator[str]:
    yield f"{_says(row)}: {row['url']}"
    for when in ("was", "now"):
        if row.get(when):
            yield f"  {when}:"
            yield from _issue_text.quote(row[when], "  ")
