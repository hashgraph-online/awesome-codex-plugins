"""One page for the user: what is built and how well proven, what waits for them, and what was decided for them."""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Collection, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from ..changes import provenance as _provenance
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from ..guard import guardrails as _guardrails
from ..guard.guard_context import Context
from ..guard.shell_words import GuardError
from ..implement import state as _implement_state
from ..project import answers as _answers
from ..project import ledger as _ledger
from ..project import question_commands as _question_commands
from ..project import questions as _questions
from . import overnight_branch as _branch
from . import overnight_commits as _overnight_commits
from . import overnight_copies as _copies
from . import overnight_start as _overnight_start
from . import overnight_state as _state
from . import overnight_tree as _tree
from . import unattended as _unattended
from .overnight_guard import Night

PROOFS = {"proven": "a test failed before the change and passes now", "checked": "its check ran and passed",
          "claimed": "the agent says so, and no check showed it"}
UNREAD = "its records cannot be read"
NOT_BUILT = {"changed": "to build again: you changed it", "failing": "its check fails now", "blocked": "blocked", "in-progress": "begun",
             "stale": "to check again: its files changed since", "uncovered": "no section builds it",
             "invalid": "to record again: its plan changed", "unreadable": UNREAD}
UNITS = {"missing": "not started", "unplanned": "not started", "planning": "being planned", "finishing": "last checks open",
         "unreadable": UNREAD}
ENDED = {"complete": "nothing was left to build", "waiting": "everything left waits for your answer"}  # Else in the run's own words.
OUTSIDE = ("account", "error", "failed", "moved")  # What ended a run, where another start alone would end the same way.
ROWS = 8  # In each part of the text, so that all of it stays one page; the JSON has every row.


def _proof(project: Path, row: Mapping[str, Any], finished: bool) -> str | None:
    """How well a requirement is proven, by the weakest of the sections that build it; None while it is not built."""
    if row["state"] == "untracked":  # A Direct or state-first unit: its suite covers it as a whole.
        return "checked" if finished else None
    if row["state"] not in ("verified", "unchecked"):
        return None
    records = _implement_state.load_implementation_state(project / row["unit"])["completed_sections"]
    found = []
    for entry in row["sections"]:
        record = records.get(entry["section"]) or {}
        captured = (record.get("verification_result") or {}).get("source") == "captured"
        found.append("proven" if captured and record.get("red_run") else "checked" if captured else "claimed")
    return max(found, key=list(PROOFS).index, default=None)


def _units(project: Path, ledger: Mapping[str, Any]) -> list[dict[str, Any]]:
    found = []
    for unit in ledger["units"]:
        if unit.get("adopted"):  # It was there before; `adopt check` says how it stands.
            continue
        rows = [row for row in ledger["requirements"] if row["unit"] == unit["unit"]]
        finished = unit["state"] == "done" or bool(unit.get("finished"))
        sections = {entry["section"]: entry["status"] for row in rows for entry in row["sections"]}
        found.append({"unit": unit["unit"], "state": unit["state"], "finished": finished, "waits_for": unit.get("waits_for", []),
                      "sections": len(sections), "recorded": sum(status == "recorded" for status in sections.values()),
                      "requirements": [{"id": row["id"], "state": row["state"], "proof": _proof(project, row, finished)} for row in rows]})
    return found


def _decided(project: Path, state: Mapping[str, Any] | None, settled: Collection[str]) -> list[dict[str, Any]]:
    """What the agent decided by itself: during the run, or all of it where there was none. What the user has `settled` in
    the meantime is their own decision."""
    ours = {*_state.ours(project, state)} if state else set()
    return [{"id": row["ID"], "unit": name.partition("/")[0], "requirements": row["REQ"], "decision": row["Decision"],
             "reversibility": row["Reversibility"], "decided_by": row["Decided by"], "why": row["Rationale"]}
            for name, row in _state.decided(project).items()
            if (name in ours if state else row["Decided by"] == "default") and _answers.about_decision(*name.split("/")) not in settled]


def _assumed(project: Path, questions: list[dict[str, Any]], units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The questions the build went on without an answer to, and what another answer would build again."""
    owner = {row["id"]: unit["unit"] for unit in units for row in unit["requirements"]}
    return [{**question, "would_build_again": [name for unit in dict.fromkeys(filter(None, map(owner.get, question["requirements"])))
                                               for name in _answers.would_build_again(project, unit, question)]}
            for question in questions if question["state"] == "assumed"]


def _now(root: Path, folder: Path, state: Mapping[str, Any]) -> dict[str, Any]:
    """Where the run is: going on, waiting for the plan's usage, over, or cut off together with its computer."""
    rounds, ended = state["rounds"], state["ended"]
    facts = {"branch": state["asked"]["branch"], "host": state["asked"]["host"], "started_at": state["started_at"],
             "sessions": len(rounds), "commits": _commits(root, state)}
    if ended:
        return {"state": "over", **facts, "ended_at": ended["at"], "how": ended["how"], "said": ended["said"]}
    if not _unattended.running(root):
        over = _state.over(folder, state)
        return {"state": "cut off", **facts, "session_still_works": over is None, "until": over}
    if state["waiting"]:
        return {"state": "waiting", **facts, "until": state["waiting"]["until"], "why": state["waiting"]["why"]}
    here = rounds[-1] if rounds and "ended_at" not in rounds[-1] else None
    return {"state": "going on", **facts, **({"unit": here["unit"], "since": here["started_at"]} if here else {})}


def _span(state: Mapping[str, Any]) -> str:
    """The commits of the run, without what anyone added since it ended."""
    first, last = state["from"], state["to"] if state["ended"] else None
    return (f"{first[:12]}.." if first else "") + (last[:12] if last else state["asked"]["branch"])


def _commits(root: Path, state: Mapping[str, Any]) -> int:
    return int(_provenance.git(root, "rev-list", "--count", _span(state), "--", check=False) or 0)


def _cost(state: Mapping[str, Any]) -> dict[str, Any]:
    rounds, tells = state["rounds"], state["asked"]["host"] == "claude"
    return {"sessions": len(rounds), "tokens": sum(entry.get("tokens") or 0 for entry in rounds),
            "dollars": round(sum(entry.get("dollars") or 0 for entry in rounds), 2) if tells else None,
            "silent": sum(entry["dollars"] is None for entry in rounds if "ended_at" in entry) if tells else 0,
            "paid_credits": sum(bool(entry.get("extra")) for entry in rounds),
            "not_counted_yet": sum("ended_at" not in entry for entry in rounds), "billed_to": state["billed_to"]}


def _refused(root: Path, folder: Path, state: Mapping[str, Any]) -> dict[str, int]:
    """What sessions tried that the user did not approve, and how often. A command that was refused only for the way it was
    written is not among them: allowing it would change nothing."""
    path, found = folder / _unattended.APPROVED, Counter()
    for tool, about in (denied for entry in state["rounds"] for denied in entry.get("denied", ())):
        if tool == "Bash" and state["asked"]["host"] == "claude":
            try:
                found.update(_beyond(root, about, _storage.load_json(path)))
                continue
            except (OSError, ValueError):  # What was approved is gone, so nobody can tell the two apart.
                pass
        found[" ".join((about if tool == "Bash" else f"{tool} {about}").split())[:200]] += 1
    return dict(found)


def _beyond(root: Path, text: str, approved: Mapping[str, Any]) -> list[str]:
    """What in a refused command the run was not approved for, or what the guard never lets anyone run: nothing where only the
    way it was written was refused."""
    event, whole = {"tool_name": "Bash", "tool_input": {"command": text}, "cwd": str(root)}, " ".join(text.split())[:200]
    try:
        call = Context(event, root, "claude")
        found = dict.fromkeys(beyond.what or whole for beyond in Night(call, approved).beyond())
        return [*found] or ([whole] if _guardrails._findings(call) else [])
    except GuardError:  # Shell that the guard cannot follow, whatever it runs.
        return []


def _given(folder: Path, project: Path) -> dict[str, str]:
    """What the user answered that the run has yet to take in."""
    told = map(_storage.load_json, _storage.entries(folder / _unattended.ANSWERS, "*.json"))
    return {answer["question"]["name"]: answer["text"] for answer in told if Path(answer["root"]) == project}


def _refused_answers(last: Mapping[str, Any], project: Path, questions: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The answers that found no place, but for those that the user has given in another way since."""
    return [row for row in last["refused_answers"] if Path(row["root"]) == project
            and ((questions.get(row["name"]) or {}).get("answer") or {}).get("at", "") < row["at"]]


def _set_aside(root: Path, by_unit: Mapping[str, list[dict[str, Any]]], units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What units that are not done could still go on from."""
    done = {unit["unit"] for unit in units if unit["finished"]}
    return [{"unit": unit, "state": aside["state"], "files": back["files"], "bring_back": back["command"],
             "changed_since": back["since"], "look": back["look"]}
            for unit, asides in by_unit.items() if unit not in done for aside, back in _tree.ways_back(root, asides)]


def report(root: Path, project: Path) -> dict[str, Any]:
    folder, name = _unattended.folder(root), project.relative_to(root).as_posix()
    last = _unattended.load(folder)
    state = last if last and last["asked"]["project"] == name else None  # The last run may have built another project.
    found, questions, given = _ledger.project_ledger(project), _questions.load(project), _given(folder, project)
    units, rounds = _units(project, found["ledger"]), state["rounds"] if state else []
    refusal, never = (state["git_refused"], _state.unsaved(state)) if state else (None, [])
    uncommitted = _tree.dirty(root, None if refusal else project, never) if state else []  # Git refused the project's records, too.
    yours = _state.of_the_user(root, folder, state, uncommitted) if state and not _unattended.running(root) else []
    uncommitted = [name for name in uncommitted if name not in yours]
    # One that was cut off right after a commit of its own had no time to name what is in that.
    unproven = [*last["unproven"], *([] if last["ended"] else _overnight_commits.owed(
        root, last["owed"], _state.over(folder, last)))] if last else []
    payload = {"success": True, "project": str(project), "run": _now(root, folder, state) if state else None,
               "elsewhere": away._asdict() if state and (away := _branch.away(root, state, also_held=not state["ended"])) else None,
               "also_built_in": str(other) if (other := _unattended.built_elsewhere(root, project)) else None,
               "complete": found["next_action"].startswith("project complete") and not uncommitted and not given,
               "waits_for_you": [question for name, question in questions.items() if question["state"] == "open" and name not in given],
               "answered": given, "units": units,
               "assumed": _assumed(project, [question for name, question in questions.items() if name not in given], units),
               "decided": _decided(project, state, {*given, *(name for name, row in questions.items() if row["state"] == "answered")}),
               "refused": _refused(root, folder, state) if state else {},
               "put_back": [text for entry in rounds for text in entry.get("put_back", ())],
               "not_taken_in": _refused_answers(last, project, questions) if last else [],
               "not_in_git": _copies.changed(root, Path(state["unsaved"]["folder"]), state["unsaved"]["taken"]) if state else [],
               "not_copied": state["unsaved"]["left"] if state and rounds else [],
               "not_ignored": _tree.exposed(root, never),
               "set_aside": _set_aside(root, last["aside"].get(name, {}), units) if last else [],
               "unproven_commits": [{"unit": unit, **left} for (place, unit), left in _overnight_commits.unproven(
                   root, unproven, project).items() if place == name],
               "flaky": sorted({text for entry in rounds for text in entry.get("flips", {}).values()}),
               "uncommitted": uncommitted, "yours": yours, "git_refused": refusal if uncommitted else None,
               "cost": _cost(state) if state else None, "answer_with": _question_commands.how_to_answer(project)}
    return {**payload, **_next(project, state, payload, found)}


def _next(project: Path, state: Mapping[str, Any] | None, payload: Mapping[str, Any], found: Mapping[str, Any]) -> dict[str, Any]:
    run, waits, action = payload["run"] or {}, payload["waits_for_you"], found["next_action"]
    if run.get("state") in ("going on", "waiting"):
        return {"next_action": "leave it to work, or end it", "next_command": _wording.shell_command(
            command("overnight", "stop", "--path", str(project)))}
    if (away := payload["elsewhere"]) and not away["gone"]:
        return {"next_action": f"go to {away['branch']}, then ask again", "next_command": away["command"]}
    if payload["complete"]:
        return {"next_action": "read what changed, then merge it", "next_command": f"git log --stat {_span(state) if state else 'HEAD'}"}
    if action.startswith("project complete") and payload["uncommitted"]:
        return {"next_action": "commit what is left, then read what changed and merge it", "next_command": "git status"}
    if state is None and waits:
        rest = "" if action.startswith("ask the user") else f"; the rest can go on without that: {action}"
        return {"next_action": f"answer what waits for you{rest}", "next_command": payload["answer_with"]}
    if state is None:
        return {"next_action": action, "next_command": found.get("next_command")}
    said = ("commit your own changes first, then let it go on" if payload["yours"] else
            "start it again, and it goes on where it was" if run["state"] == "cut off" else
            "answer what waits for you, then let it go on" if waits else
            "settle what ended it, then let it go on" if run["how"] in OUTSIDE else
            f"{action}, then let it go on" if run["said"] == action else "let it go on")  # A step that is the user's own.
    return {"next_action": said, "next_command": _wording.shell_command(state["command"])}


# As text.

def _part(title: str, lines: list[str], most: int = ROWS) -> list[str]:
    more = [f"  … and {len(lines) - most} more, in the same command without --pretty"] if len(lines) > most else []
    return ["", title, *(f"  {line}" for line in lines[:most]), *more] if lines else []


def _headline(payload: Mapping[str, Any]) -> str:
    units, waits = payload["units"], payload["waits_for_you"]
    if (away := payload["elsewhere"]) and not away["gone"]:
        return f"What the last run built is on {away['branch']}, and this checkout is on another branch."
    built = sum(unit["finished"] for unit in units)
    if payload["complete"]:
        said = "Everything is built"
    elif built < len(units):
        said = f"{built} of {_wording.plural(len(units), 'unit')} built"
    else:
        said = "Every unit is built, but not all of it is committed" if payload["uncommitted"] else "Every unit is built, but more is to do"
    if waits:
        said += f", {_wording.plural(len(waits), 'question')} for you"
    return f"{said}."


def _run_line(run: Mapping[str, Any]) -> str:
    start = datetime.fromisoformat(run["started_at"])
    end = (datetime.fromisoformat(run["ended_at"]) if run["state"] == "over" else
           datetime.fromtimestamp(run["until"]).astimezone() if run["state"] == "cut off" and run["until"] else datetime.now().astimezone())
    minutes = max(1, round((end - start).total_seconds() / 60))
    lasted = f"{minutes // 60} h {minutes % 60:02} min" if minutes >= 60 else f"{minutes} min"
    did = f"{_wording.plural(run['sessions'], 'session')}, {_wording.plural(run['commits'], 'commit')} on {run['branch']}, {lasted}"
    if run["state"] == "over":
        return f"The run ended at {_wording.when(end)}: {ENDED.get(run['how'], run['said'])}. {did[0].upper()}{did[1:]}."
    if run["state"] == "cut off":
        rest = ("its last session still works by itself" if run["session_still_works"] else "the computer or someone ended it")
        return f"The run was cut off: {rest}. So far: {did}. Start it again, and it goes on where it was."
    if run["state"] == "waiting":
        return f"The run waits until {_wording.when(datetime.fromtimestamp(run['until']))}: {run['why']}. So far: {did}."
    if "since" not in run:
        return f"The run is going on, between two sessions. So far: {did}."
    since = _wording.when(datetime.fromisoformat(run["since"]))
    return f"The run is going on, with {run['unit'] or 'the project'} since {since}. So far: {did}."


def _unit_line(unit: Mapping[str, Any]) -> str:
    rows, sections = unit["requirements"], unit["sections"]
    if unit["finished"] or any(row["proof"] for row in rows):
        said = ", ".join(f"{row['id']} {row['proof'] or NOT_BUILT.get(row['state'], 'not built yet')}" for row in rows) or "done"
        said += f"; {UNITS['finishing']}" if unit["state"] == "finishing" else ""
    else:
        said = UNITS.get(unit["state"], f"{unit['recorded']} of {_wording.plural(sections, 'section')} built" if sections else "begun")
    return f"{unit['unit']}: {said}" + (f"; waits for {', '.join(unit['waits_for'])}" if unit["waits_for"] else "")


def _text(payload: dict[str, Any]) -> list[str]:
    if not payload["success"]:
        return [f"Error: {payload['error']}"]
    lines = [_headline(payload), *([_run_line(payload["run"])] if payload["run"] else []),
             *([f"A run is building it now in {payload['also_built_in']}: ask there."] if payload["also_built_in"] else [])]
    if away := payload["elsewhere"]:
        if not away["gone"]:
            return [*lines, "", f"Next: {payload['next_action']}.", f"  {payload['next_command']}"]
        lines.append(f"Its branch {away['branch']} was deleted. This brings it back, with all it built: {away['command']}")
    if waits := payload["waits_for_you"]:
        lines += ["", "Waits for you", *(f"  {line}" for question in waits[:ROWS] for line in _question_commands.shown(question))]
        lines += [f"  … and {len(waits) - ROWS} more: `question list` shows all"] if len(waits) > ROWS else []
        such = next((f"{question['name']} b" for question in waits if len(question["options"]) > 1), f"{waits[0]['name']}: your words")
        lines += [f"  Answer in the chat, such as “{such}”, or run:", f"    {payload['answer_with']}"]
    lines += _part("Answered. The next session goes by it", [f"{name}: “{text}”" for name, text in payload["answered"].items()])
    lines += _part("Built", [_unit_line(unit) for unit in payload["units"]], 2 * ROWS)
    used = {row["proof"] for unit in payload["units"] for row in unit["requirements"]}
    lines += [f"  {proof.capitalize()}: {meaning}." for proof, meaning in PROOFS.items() if proof in used]
    assumed = [f"{question['name']}: “{question['options'][0]['answer']}” until you say otherwise. Another answer builds again: "
               f"{', '.join(question['would_build_again']) or 'nothing'}." for question in payload["assumed"]]
    decided = [f"{row['id']} in {row['unit']}: {row['decision']} ({row['reversibility']}). {row['why']}"
               + (" Logged as yours, though a session wrote it." if row["decided_by"] == "user" else "") for row in payload["decided"]]
    if assumed or decided:
        lines += [*_part("Decided for you", [*assumed, *decided]),
                  "  Change one the way you answer: its name or DEC-* id, then what you want instead."]
    refused = [f"`{text}`" + (f", {times} times" if times > 1 else "") for text, times in payload["refused"].items()]
    lines += _part("Refused, since you had not agreed to it. Start the next run with --allow for what it may do", refused)
    lines += _part("Put back, since only you change it", payload["put_back"])
    lines += _part("Changed since the run began, and not in Git. The copy is from before",
                   [f"{row['path']} {row['how']}: {row['copy']}" for row in payload["not_in_git"]])
    lines += _part("Not in Git and not copied, so look yourself whether they are as they were", payload["not_copied"])
    lines += _part("Ignored by Git before the run and not now, so nothing here commits them. Say in .gitignore what stays out",
                   [name + (": a session committed it" if known else "") for name, known in payload["not_ignored"].items()])
    lines += _part("Your answer could not be taken in", [f"{row['name']}: {row['error']}" for row in payload["not_taken_in"]])
    lines += _part("Set aside, unfinished. The unit's next session hears of it", [line for row in payload["set_aside"] for line in (
        *([f"{_wording.plural(len(row['files']) - len(row['changed_since']), 'file')} of {row['unit']}: {row['bring_back']}"]
          if row["bring_back"] else []),
        *([f"{_wording.some(row['changed_since'])} of {row['unit']}, changed since: {row['look']}"] if row["look"] else []),
        *([] if row["bring_back"] or row["look"] else [f"{_wording.some(row['files'])} of {row['unit']}, which `undo` no longer has"]))])
    lines += _part("On this branch, though nothing proves it. The unit's next session hears of it", [
        f"{row['unit'] or 'A session on the project itself'}: {_overnight_commits.listed(row['commits'])}. "
        + (f"To take it back, and then commit: {row['take_back']}" if row["take_back"] else f"To see it: {row['look']}")
        for row in payload["unproven_commits"]])
    if refusal := payload["git_refused"]:
        lines += _part("Git refused to commit the last work", [refusal[:300]])
    lines += _part("Not committed yet; the next session goes on from it", payload["uncommitted"])
    lines += _part("Your own changes, as far as anyone can tell. Commit them before the next run", payload["yours"])
    lines += _part("Checks that passed and then failed on the same files", [f"`{text}`" for text in payload["flaky"]])
    if cost := payload["cost"]:
        lines += _part("Cost", [_cost_line(cost)])
    return [*lines, "", f"Next: {payload['next_action']}.", *([f"  {payload['next_command']}"] if payload["next_command"] else [])]


def _cost_line(cost: Mapping[str, Any]) -> str:
    if not (counted := cost["sessions"] - cost["not_counted_yet"]):
        return "The first session is not counted yet."
    said = f"{_wording.plural(counted, 'session')}, {cost['tokens']:,} tokens"
    if cost["dollars"] is not None:
        said += f", {cost['dollars']:.2f} dollars at list price" + (
            f", billed to {cost['billed_to']}" if cost["billed_to"] else
            f", {_wording.plural(cost['paid_credits'], 'session')} of it partly on paid usage credits" if cost["paid_credits"] else
            ", which your plan does not charge")
    if cost["silent"]:
        said += f". {_wording.plural(cost['silent'], 'session')} ended too early to say what it cost"
    return f"{said}." + (" The latest one is not counted yet." if cost["not_counted_yet"] else "")


def run(args: argparse.Namespace) -> int:
    try:
        payload = report(*_overnight_start.place(args.path))
    except (OSError, ValueError) as exc:
        payload = {"success": False, "error": str(exc)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=_text)
