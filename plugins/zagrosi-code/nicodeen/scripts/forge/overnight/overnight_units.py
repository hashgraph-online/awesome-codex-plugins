"""Choose what a run builds next, notice when that goes nowhere, and leave the user a question instead of trying on."""
from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import suppress
from datetime import datetime
from pathlib import Path
import re
from typing import Any, NamedTuple

from ..checks import compatibility as _compatibility
from ..checks import mutable_inputs as _mutable_inputs
from ..checks import red_runs as _red_runs
from ..checks import verification as _verification
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from ..implement import state as _state
from ..plan import ownership as _ownership
from ..project import ledger as _ledger
from ..project import projects as _projects
from ..project import questions as _questions
from ..project import unit_evidence as _unit_evidence

RULED = ("blocked", "disputed")
TOLD = 12  # Of a failed check's lines, the last ones that tell whether it failed the same way before.
SUITE = "integration"  # What the receipts call a unit's whole suite, which runs once every section is recorded.
AGAIN = {"answer": "Try again with a fresh session.", "changes": "It starts from the last commit and knows what failed."}
TELLS = re.compile(r"fail|error|assert|expected|not ok|[✖✗✘×●]", re.I)  # In what a check printed: a line that names a failure.
# What differs there between two runs that fail alike: times, line numbers and addresses, and Node's two ways to name an error.
VARIES = re.compile(r"(?<!\w)(?:0x[0-9a-f]+|[\d.,:]*\d)| \[Error\]")


class Step(NamedTuple):
    """What the ledger says comes next: a unit's step, one of the project itself, or that nothing is left to do."""
    unit: str | None
    action: str
    done: str | None = None  # `complete`, or `waiting` when every unit left needs an answer.


class Standing(NamedTuple):
    """How far a unit is, or the project where the step is its own."""
    state: str
    recorded: list[str]
    left: dict[str, str]  # Each section that is not recorded, and how it stands.
    asked: list[str]
    mark: str  # The same whenever the ledger counts exactly this much.
    begun: Any = None  # What there is to show for what the ledger does not count yet: how many steps each section took, by a plan's log.


def choose(project: Path) -> Step:
    """The ledger's own next step, so that a run and a person who asks `status` go on in the same place."""
    found = _ledger.project_ledger(project)
    action = found["next_action"]
    for start, done in (("project complete", "complete"), ("ask the user: ", "waiting")):
        if action.startswith(start):
            return Step(None, action, done)
    if any(row["state"] == "waiting" and action.endswith(row["adopt_command"]) for row in found["ledger"]["units"]):
        return Step(None, action, "complete")  # Existing code is taken over together with the user.
    named = {match.start(): row["unit"] for row in found["ledger"]["units"] if not action.startswith("repair the project")
             and (match := re.search(rf"(?<![\w-]){re.escape(row['unit'])}(?![\w-])", action))}
    return Step(named[min(named)] if named else None, action)


def _read(project: Path, name: str) -> _unit_evidence.Unit:
    return _unit_evidence.read_unit(project / name, name in _projects.read_manifest(project, []).ownership.adopted)


def standing(project: Path, name: str | None) -> Standing:
    questions = _questions.load(project)
    if name is None:
        return Standing("project", [], {}, sorted(questions), _mutable_inputs.digest([choose(project).action]))
    unit = _read(project, name)
    asked = sorted(key for key, question in questions.items() if name in _questions.units(question["blocks"]))
    built, begun = _begun(project / name, unit.state)
    counted = [unit.state, unit.finished, {section: [entry["status"], entry["state"]] for section, entry in unit.sections.items()},
               [key for key in asked if questions[key]["state"] == "open"], built]
    return Standing("done" if unit.finished else unit.state,
                    [section for section, entry in unit.sections.items() if entry["status"] == "recorded"],
                    {section: entry["status"] for section, entry in unit.sections.items() if entry["status"] != "recorded"},
                    asked, _mutable_inputs.digest(counted), begun)


def whole(project: Path) -> str:
    """The same whenever every unit stands exactly here."""
    return _mutable_inputs.digest([standing(project, unit).mark for unit in _projects.read_manifest(project, []).splits])


def _begun(unit_dir: Path, state: str) -> tuple[Any, Any]:
    """What a Direct or state-first build has done by its own record, which the ledger does not break down; and what any
    unit has begun: a plan's documents before it is admitted, tests that fail so far, or steps of a section."""
    if state == "untracked":
        saved = _storage.load_json(unit_dir / _policy.STATUS_FILE)
        final = saved.get("final") or {}
        return ([{name: row.get("state") for name, row in (saved.get("sections") or {}).items()}, final.get("outcome"),
                 bool(saved.get("review"))], len(saved.get("reds") or ()))
    if state in ("missing", "unplanned", "planning"):
        return None, sorted(path.relative_to(unit_dir).as_posix() for path in unit_dir.rglob("*.md"))
    try:
        return None, _steps(unit_dir)
    except (OSError, ValueError):  # The ledger says so in the unit's state.
        return None, None


def _steps(unit_dir: Path) -> dict[str, int]:
    """How many steps each section has taken, by the plan's log."""
    return Counter(event["section"] for event in _compatibility.progress_events(unit_dir)
                   if isinstance(event, dict) and isinstance(event.get("section"), str))


def tried(standing: Standing) -> list[str]:
    """The sections a session can still work on, or the unit's whole suite once none is left."""
    if standing.left:
        return [name for name, status in standing.left.items() if status not in (*RULED, _questions.WAITING)]
    return [] if standing.state == "done" else [SUITE]


def done(project: Path, unit: str) -> bool:
    found = _read(project, unit)
    return found.finished or found.state == "done"


def hashed(root: Path, project: Path, after: float = 0) -> Iterator[tuple[str, str | None]]:
    """What the sections of a project were recorded with, or those whose check passed after a time: each file or folder, as the
    checkout names it, and its hash."""
    with suppress(OSError, ValueError):  # Nothing that cannot be read proves anything.
        for unit in _projects.read_manifest(project, []).splits:
            with suppress(OSError, ValueError):
                for record in _state.load_implementation_state(project / unit)["completed_sections"].values():
                    if after and _checked(record) < after:
                        continue
                    target = Path((record.get("input_snapshot") or {}).get("target_dir") or root)
                    for path, saved in _mutable_inputs.hashed_code(record).items() if target.is_relative_to(root) else ():
                        yield (target / path).relative_to(root).as_posix(), saved


def unchanged(root: Path, recorded: Iterable[tuple[str, str | None]], names: Collection[str]) -> set[str]:
    """Which of these files of the checkout still are what was recorded, themselves or as part of a folder."""
    same = set()
    for path, saved in recorded:
        if any(_within(name, path) for name in names):
            with suppress(OSError, ValueError):  # Nor does a link that leads out of here.
                if _mutable_inputs.code_observations(root, [path])[path] == saved:
                    same.add(path)
    return {name for name in names if any(_within(name, path) for path in same)}


def proven(root: Path, project: Path, names: Collection[str], after: float = 0) -> set[str]:
    """Which of these files some section of the project was recorded with as they are now, or one that was checked after a time."""
    return unchanged(root, hashed(root, project, after), names)


def checks(project: Path, unit: str | None) -> tuple[dict[str, float], float]:
    """When the check of each section that a unit has recorded had passed, and when the last of that was written down. Nothing had
    changed in between: a record is refused then."""
    if unit is None:
        return {}, 0
    with suppress(OSError, ValueError, AttributeError, TypeError):  # Nothing that cannot be read tells anything.
        path = project / unit / _policy.STATUS_FILE
        if path.is_file():
            rows = _storage.load_json(path).get("sections") or {}
        else:
            path = _state.implementation_state_path(project / unit)
            rows = _state.load_implementation_state(project / unit)["completed_sections"]
        if closed := {name: row for name, row in rows.items() if row.get("completed_at")}:
            # A state-first build writes to the same file later on, too. Its own words leave out what is less than a second.
            written = min(path.stat().st_mtime, max(map(_written, closed.values())) + 1)
            return {name: _checked(row) for name, row in closed.items()}, written
    return {}, 0


def _written(record: Mapping[str, Any]) -> float:
    """When a section was recorded. A state-first build says that from before its check ran; one of a section that was begun again
    since says nothing of it."""
    check = record.get("check") if record.get("state") == "done" else None
    return max(_moment(record["completed_at"]), _moment(check.get("at") if isinstance(check, dict) else None))


def _checked(record: Mapping[str, Any]) -> float:
    """When the check that a section was recorded with had passed; 0 where its record does not say."""
    result = record.get("verification_result")
    return _moment((result.get("finished_at") if isinstance(result, dict) else None) or record.get("completed_at"))


def _moment(said: Any) -> float:
    return datetime.fromisoformat(str(said)).timestamp() if said else 0


def unbuilt(project: Path, unit: str, at: Standing, names: Collection[str]) -> set[str]:
    """Which of these files only sections that are not recorded yet plan. A state-first build has no such plans."""
    built, planned = ([path for name in sections if (plan := project / unit / "sections" / f"{name}.md").is_file()
                       for path in _ownership.extract_section_owned_paths(_storage.read_text(plan))]
                      for sections in (at.recorded, at.left))
    return {name for name in names if any(_within(name, path) for path in planned) and not any(_within(name, path) for path in built)}


def _within(name: str, folder: str) -> bool:
    return folder in (".", name) or name.startswith(f"{folder}/")


def _receipts(unit_dir: Path, sections: Collection[str]) -> dict[str, list[dict[str, Any]]]:
    """Each section's captured checks that say something about the code, oldest first."""
    return {name: [receipt for receipt in _red_runs._receipts(unit_dir, name)
                   if receipt.get("outcome") == "passed" or _verification.no_verdict(receipt) is None] for name in sections}


def _command(receipt: dict[str, Any]) -> str:
    return _wording.pretty_command(receipt["command"])


def _ended(receipt: dict[str, Any]) -> str:
    return str(receipt.get("finished_at") or receipt.get("completed_at") or "")


def failing(unit_dir: Path, sections: Collection[str]) -> dict[str, dict[str, str]]:
    """The check that each of these sections last ended with, where it failed. `said` is the line of it that says most to a
    person: the last that names a failure, else the last one. `mark` is the same when it fails the same way again: as many
    tests, by the same lines in whatever order."""
    found = {}
    for name, receipts in _receipts(unit_dir, sections).items():
        if receipts and (last := receipts[-1])["outcome"] != "passed":
            lines = [line for stream in ("stdout", "stderr") for line in _whole_lines(last, stream)]
            telling = [line for line in lines if TELLS.search(line)] or lines[-1:]
            alike = [(last.get("tests") or {}).get("failed"), sorted({VARIES.sub("", line) for line in telling[-TOLD:]})]
            found[name] = {"command": _command(last), "said": (telling or ["it printed nothing"])[-1][:300], "at": _ended(last),
                           "mark": _mutable_inputs.digest([_command(last), *alike])}
    return found


def _whole_lines(receipt: Mapping[str, Any], stream: str) -> list[str]:
    """What a check printed last, without the line that its receipt cut in two."""
    lines = (receipt.get(f"{stream}_tail") or "").splitlines()[1 if receipt.get(f"{stream}_truncated") else 0:]
    return [line.strip() for line in lines if line.strip()]


def flipping(unit_dir: Path, sections: Collection[str], since: str) -> dict[str, str]:
    """The checks that failed since then though they had passed on the very same source, by section. The other way
    round says less: installing what a check needed changes no source."""
    found = {}
    for name, receipts in _receipts(unit_dir, sections).items():
        passed = set()
        for receipt in receipts:
            run = (_command(receipt), receipt["snapshot"]["source_digest"])
            if receipt["outcome"] == "passed":
                passed.add(run)
            elif run in passed and _ended(receipt) >= since:
                found[name] = run[0]
    return found


def verdict(unit_dir: Path, entry: Mapping[str, Any], rounds: Sequence[Mapping[str, Any]], before: Standing,
            after: Standing) -> dict[str, Any]:
    """What a unit's own records say about a session: the checks that fail now, those that passed and then failed on the same
    files, and whether it got anywhere; and why the next session would get no further. `rounds` are those before."""
    earlier, trying = [old for old in rounds if old["unit"] == entry["unit"] and "now" in old], tried(after)
    fails = {name: failed for name, failed in failing(unit_dir, trying).items() if failed["at"] >= entry["started_at"]}
    flips = flipping(unit_dir, [*after.recorded, *after.left, SUITE], entry["started_at"])
    seen, here = {entry["was"]}, entry["was"]
    for old in reversed(earlier):
        if old["now"] != here:  # Something else changed the unit in between, such as the user's answer.
            break
        seen.add(here := old["was"])
    moved = bool(entry["ruled"]) or after.mark not in seen
    judged: Mapping[str, Any] = next((old for old in reversed(earlier) if "moved" in old), {"moved": True, "failing": {}})
    again = sum(old["whole"] == entry["whole"] and old.get("moved", False) for old in rounds)
    if flipped := next((flips[name] for name in trying if name in flips), None):
        why = f"`{flipped}` passed and then failed on the very same files."
    elif same := next((failed for name, failed in fails.items() if judged["failing"].get(name, {}).get("mark") == failed["mark"]), None):
        why = f"`{same['command']}` failed the same way in two sessions in a row: “{same['said']}”."
    elif not moved and (not judged["moved"] or entry["how"] == "finished" and after.begun == before.begun):
        why = f"{'a whole session' if judged['moved'] else 'two sessions in a row'} brought it no further. " + next(
            (f"`{failed['command']}` fails: “{failed['said']}”." for failed in fails.values()), _said(entry))
    elif again > 1:
        why = f"the project was in the same place {again + 1} times: what is built here undoes something else, and the other way round."
    else:
        why = None
    return {"failing": fails, "flips": flips, "moved": moved, "stuck": why}


def _said(entry: Mapping[str, Any]) -> str:
    """What a session that got nowhere said last, or the error it ended with."""
    words = _wording.printable_text(" ".join((entry["error"] or entry["said"]).split()))
    return f"It said: “{words[:299] + '…' if len(words) > 300 else words}”" if words else "It said nothing."


def _named(known: Mapping[str, Mapping[str, Any]], name: str, kind: str) -> str:
    """What a question of the run itself is called: a session can have given one of its own that name."""
    while (known.get(name) or {"kind": kind})["kind"] != kind:
        name += "-run"
    return name


def _ask(project: Path, name: str, kind: str, text: str, held: str, options: list[dict[str, str]], by: str | None) -> str:
    known = _questions.load(project)
    name = _named(known, name, kind)
    if by is None or known.get(name, {}).get("asked_by") != by:
        _questions.save(project, {"name": name, "kind": kind, "topic": kind, "question": text, "options": options, "requirements": [],
                                  "blocks": [held], "state": "open", "asked_at": _storage.now_iso(), "asked_by": by, "answer": None})
    return name


def park(project: Path, unit: str, why: str, by: str) -> str:
    """Hold back a unit that got nowhere until the user says how to go on. Returns the question's name. `by` names the session
    that shows it: a run that was killed right after it asked comes back to that one, and what the user answered since stands."""
    return _ask(project, f"{unit.lower()}-stuck", "stuck", f"{unit} got stuck: {why} How should it go on?", unit, [AGAIN], by)


def another_try(project: Path, rounds: Sequence[Mapping[str, Any]]) -> list[str]:
    """Take back the question about each unit that got stuck on a check, where sessions on other units got somewhere since:
    it may pass now. One that a run got stuck on twice stays with the user. Returns the units."""
    found = []
    for name, question in _questions.load(project).items():
        if question["kind"] == "stuck" and question["state"] == "open":
            [unit] = question["blocks"]
            stuck = [index for index, old in enumerate(rounds, 1) if old["unit"] == unit and "parked" in old]
            helped = any(old["unit"] != unit and old.get("moved") for old in rounds[stuck[-1] if stuck else 0:])
            if helped and len(stuck) < 2:
                with suppress(OSError, ValueError):  # Its own records; the other units go on.
                    if failing(project / unit, [*standing(project, unit).left, SUITE]):
                        (project / _questions.FOLDER / f"{name}.json").unlink()
                        found.append(unit)
    return found


def rulings(project: Path, unit: str, before: Standing | None = None, by: str | None = None) -> list[str]:
    """Ask about each section that ended blocked or disputed, unless the user was asked about that already. One that has ended
    the same way again, by steps that it had not taken `before` the last session, could not go on with their answer: no clock
    tells that, since it can be set back. `by` is as in `park`."""
    unit_dir, asked, known = project / unit, [], _questions.load(project)
    ended = [name for name, entry in _unit_evidence.read_unit(unit_dir).sections.items() if entry["status"] in RULED]
    steps, had = _steps(unit_dir) if ended else {}, before.begun if before and isinstance(before.begun, dict) else {}
    for section, found in _state.unproven_sections(unit_dir, ended).items():
        name = _named(known, f"{unit}-{section.removeprefix('section-')}".lower(), "ruling")
        text = f"{unit}'s {section} is {found['outcome']}: {found['reason']} How should it go on?"
        again, question = before is not None and steps[section] > had.get(section, 0), known.get(name)
        if (not question or question["question"] != text or question["state"] == "answered" and again
                or by and question.get("asked_by") == by):
            asked.append(_ask(project, name, "ruling", text, f"{unit}/{section}", [], by))
    return asked
