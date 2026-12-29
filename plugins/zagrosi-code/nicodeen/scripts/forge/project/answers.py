"""Take the user's answer to where the build reads it, so that only what it changes is built again."""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
import re
from typing import Any

from ..checks import compatibility as _compatibility
from ..checks import mutable_inputs as _mutable_inputs
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from ..implement import state_first as _state_first
from ..overnight import overnight_branch as _branch
from ..overnight import unattended as _unattended
from ..plan import artifacts as _artifacts
from ..plan import context as _context
from ..plan import decisions as _decisions
from ..plan import sections as _sections
from ..plan import validation as _validation
from . import answer_words as _answer_words
from . import brief as _brief
from . import projects as _projects
from . import question_commands as _question_commands
from . import questions as _questions
from . import unit_evidence as _unit_evidence

HEADING = "## Answers"  # In the brief and in a section, over every line that came from an answer.
SAID = re.compile(r"\(([a-z0-9-]+), answered \d{4}-\d\d-\d\d\)\s*$")  # What such a line ends with.
CHOSEN = ("choice", "decision")  # The kinds whose answer belongs to a requirement; what others say goes to the next session.


def _replaced(text: str, line: str) -> str | None:
    """The text with this answer in place of an earlier one to the same question, if it has one."""
    rows, names = text.split("\n"), SAID.findall(line)
    earlier = next((index for index, row in enumerate(rows) if SAID.findall(row) == names), None)
    return None if earlier is None else "\n".join([*rows[:earlier], line, *rows[earlier + 1:]])


def _inserted(text: str, line: str, at: int | None) -> str:
    """The text with an answer as a block of its own before line `at`, counted from one, or at the end."""
    rows = text.split("\n")
    index = len(rows) if at is None else at - 1
    while index and not rows[index - 1].strip():
        index -= 1
    above = [] if index and SAID.search(rows[index - 1]) else [""] if index else []
    return "\n".join([*rows[:index], *above, line, *(rows[index:] or [""])])


def _under_heading(text: str, line: str) -> str:
    if (again := _replaced(text, line)) is not None:
        return again
    rows = text.split("\n")
    if HEADING not in rows:
        return _inserted(f"{text.rstrip()}\n\n{HEADING}\n", line, None)
    later = range(rows.index(HEADING) + 1, len(rows))
    return _inserted(text, line, next((index + 1 for index in later if _markdown_layout.atx_heading(rows[index])), None))


def _in_spec(text: str, line: str, ids: Collection[str]) -> str:
    """Beside what the spec says about these requirements: at the end of the first part that names one and gives the line
    no other. A heading of its own would be news to every section."""
    if (again := _replaced(text, line)) is not None:
        return again
    blocks = _context.context_blocks(text)
    heads = [start for start, body, _ in blocks if _markdown_layout.atx_heading(body.split("\n")[0])]
    ends = [next((head for head in heads if head > start), None) for start, _, named in blocks if named.intersection(ids)]
    placed = [_inserted(text, line, end) for end in dict.fromkeys([*ends, None])]
    return next((told for told in placed if (line, frozenset(ids)) in _blocks(told)), placed[0])


def _stated(text: str) -> Counter[tuple[str, frozenset[str]]]:
    return Counter((f"{passage.under}\n{passage.text}", passage.ids) for passage in _brief.passages(text))


def _blocks(text: str) -> Counter[tuple[str, frozenset[str]]]:
    return Counter((body, frozenset(ids)) for _, body, ids in _context.context_blocks(text))


def _edited(path: Path, line: str, ids: Collection[str], put: Callable[[str], str],
            parts: Callable[[str], Counter[tuple[str, frozenset[str]]]]) -> bytes:
    """The file with the answer, once every other part of it still reads as before: what a line means depends on what
    it stands under, and an open list, table or code block would take it in."""
    raw = path.read_bytes().decode("utf-8")
    windows = "\r\n" in raw and raw.count("\r\n") == raw.count("\n")
    text = raw.replace("\r\n", "\n") if windows else raw
    after = put(text)
    old, new = parts(text), parts(after)
    added, gone = new - old, old - new
    if (any(not SAID.search(said) for said, _ in gone) or added.total() > 1
            or any(not named >= set(ids) or not SAID.search(said) for said, named in added)):
        raise ValueError(f"In {path} the answer would change how something else reads. Add this line where it belongs, then answer "
                         f"again: {line}")
    return (after.replace("\n", "\r\n") if windows else after).encode("utf-8")


@contextmanager
def _all_or_nothing(paths: Iterable[Path]) -> Iterator[None]:
    before = {path: path.read_bytes() if path.is_file() else None for path in paths}
    try:
        yield
    except BaseException:
        for path, content in before.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                _storage.write_bytes(path, content)
        raise


def _settle(root: Path, ids: list[str], ruling: str | None) -> None:
    """Take the new wording of these requirements for settled, as `project-settle` does."""
    manifest = _projects.read_manifest(root, [])
    if compared := _brief.compare(root, manifest):
        codes = [change.code for change in compared.changes if change.id in ids and not change.respecified]
        if codes:
            _brief.settle(root, manifest, codes, ruling, [])


def _built(plan: Path, ids: Collection[str], files: Collection[Path]) -> list[str]:
    """What was begun by what these files said before: the sections of these requirements where the spec changes, and a
    section that changes with those that build on it. A Direct or state-first plan has no section files: all of it."""
    unit = _unit_evidence.read_unit(plan)
    if unit.state == "untracked":
        return [plan.name]
    sections = {path.stem for path in files if path.parent == plan / "sections"}
    if len(sections) < len(files):
        sections |= {name for name, covered in unit.covers.items() if covered.intersection(ids) or not ids}
    needs = _sections.dependency_graph(plan) if sections else {}
    while more := {name for name in unit.sections if name not in sections and sections.intersection(needs.get(name, ()))}:
        sections |= more
    begun = {event.get("section") for event in _compatibility.progress_events(plan)} if sections else set()
    return [f"{plan.name}/{name}" for name, entry in unit.sections.items()
            if name in sections and entry["status"] != _questions.WAITING and (name in begun or entry["status"] == "recorded")]


def _told(plan: Path, unit: str | None, spec: Path | None, question: dict[str, Any], confirmed: bool) -> list[Path]:
    """The files of a plan that take the answer: those that hold an earlier one, else the sections that the question names,
    since no other one needs another proof, else the spec. None where the plan was made for this answer."""
    sections = plan / "sections"
    every = [path for path in (spec, *_storage.entries(sections, "*.md")) if path]
    if earlier := [path for path in every if any(question["name"] in SAID.findall(row) for row in _storage.read_text(path).split("\n"))]:
        return earlier
    if confirmed:
        return []
    named = [sections / f"{name.rpartition('/')[2]}.md" for name in question["blocks"] if unit is None or name.partition("/")[0] == unit]
    return named if named and all(path.is_file() for path in named) else [spec] if spec else []


def _files(root: Path, unit: str, question: dict[str, Any], confirmed: bool = False) -> list[Path]:
    """The files of a project's unit that take the answer."""
    spec = root / unit / "spec.md"
    return _told(root / unit, unit, spec if _storage.has_record(spec) else None, question, confirmed)


def would_build_again(root: Path, unit: str, question: dict[str, Any]) -> list[str]:
    """What another answer than the assumed one builds again in a unit of a project."""
    files = _files(root, unit, question)
    return _built(root / unit, question["requirements"], files) if files else []


def _statement(question: dict[str, Any], text: str) -> str:
    """The answer as it can stand in the brief, where nobody sees the question."""
    if any(option["answer"] == text for option in question["options"]):
        return text
    asked = f"On “{question['question'].partition(': ')[2]}”:" if question["kind"] == "decision" else question["question"]
    return f"{asked} {text}"


class _Answer:
    """One answer on its way into the files of a project or a plan."""

    def __init__(self, question: dict[str, Any], text: str):
        self.question, self.text, self.at = question, text, _storage.now_iso()
        self.confirmed = question["state"] == "assumed" and any(option["answer"] == text for option in question["options"][:1])

    def line(self, ids: Collection[str]) -> str:
        named = f"{', '.join(ids)}: " if ids else ""
        return f"- {named}{_statement(self.question, self.text)} ({self.question['name']}, answered {self.at[:10]})"

    def save(self, root: Path) -> None:
        """Settle the question. It comes last: until then, the same answer can be given again."""
        _questions.save(root, {**self.question, "state": "answered", "answer": {"text": self.text, "at": self.at}})

    def apart(self, wording: dict[str, Any]) -> dict[str, Any]:
        """A wording of the brief without the answers to this question: one that was cut off half-way can be there already."""
        return {**wording, "requirements": {
            name: {**row, "wording": [said for said in row["wording"] if self.question["name"] not in SAID.findall(said[1])]}
            for name, row in wording["requirements"].items()}}

    def edits(self, plan: Path, files: Iterable[Path], ids: list[str]) -> dict[Path, bytes]:
        """These files of a plan with the answer. A section's names no requirement, which it may not cover."""
        said, bare = self.line(ids), self.line([])
        return {path: _edited(path, bare, [], lambda text: _under_heading(text, bare), _stated) if path.parent == plan / "sections" else
                _edited(path, said, ids, lambda text: _in_spec(text, said, ids), _blocks) for path in files}

    def into_project(self, root: Path) -> list[str]:
        """Write the answer to the brief and to the units that own its requirements, and settle that change. Returns
        what has to be built again."""
        manifest, ids = _projects.read_manifest(root, []), self.question["requirements"]
        if manifest.source is None:
            raise ValueError(f"The project's brief is gone: name it as `source` in {root / 'project-manifest.md'}.")
        owned = {unit: mine for unit, names in manifest.ownership.requirements.items() if (mine := [name for name in ids if name in names])}
        planned = {unit: _unit_evidence.read_unit(root / unit).state not in ("missing", "unplanned") for unit in owned}
        edits = {manifest.source: _edited(manifest.source, self.line(ids), ids, lambda text: _under_heading(text, self.line(ids)), _stated)}
        again, told = [], set()  # The units whose spec has the answer.
        for unit, mine in owned.items():
            files = _files(root, unit, self.question, self.confirmed and planned[unit])
            edits |= self.edits(root / unit, files, mine)
            told |= {unit} if root / unit / "spec.md" in files else set()
            again += _built(root / unit, mine, files) if files else []
        with _all_or_nothing([*edits, root / _brief.RECORD]):
            if (compared := _brief.compare(root, manifest)) is None and any(planned.values()):
                _brief.keep(root, manifest)  # Without the wording from before, nothing shows that a unit has to follow.
                compared = _brief.compare(root, manifest)
            changing = set(_brief.differences(self.apart(compared.saved), self.apart(compared.now))[0]) if compared else set()
            for path, content in edits.items():
                _storage.write_bytes(path, content)
            for unit, mine in owned.items():
                # A requirement whose wording the user changed as well stays open: its spec has yet to say that.
                open_ids = [name for name in mine if name not in changing]
                if open_ids and (planned[unit] or unit in told):
                    news = unit in told and compared and _brief._spec(root / unit) != compared.saved["specs"].get(unit)
                    _settle(root, open_ids, None if news else f"{self.text} ({self.question['name']})")
            self.save(root)
        return again

    def into_plan(self, plan: Path) -> list[str]:
        """A plan on its own has no brief but its spec, and a Direct record only its notes, which `status` shows."""
        spec, ids = _artifacts.requirement_source_spec(plan), self.question["requirements"]
        files = _told(plan, None, spec, self.question, self.confirmed)
        noted = spec is None and not files and _state_first.record_mode(plan) is not None
        edits = self.edits(plan, files, ids)
        again = [name.removeprefix(f"{plan.name}/") for name in _built(plan, ids, files)] if files else []
        with _all_or_nothing([*edits, *([plan / _state_first.NOTES] if noted else [])]):
            if noted:
                _state_first.append_note(plan, "question", "answered", self.line(ids))
                again = [] if self.confirmed or self.question["state"] == "open" else [plan.name]
            for path, content in edits.items():
                _storage.write_bytes(path, content)
            self.save(plan)
        return again


def take(root: Path, question: dict[str, Any], text: str) -> list[str]:
    """Take an answer in. Returns what has to be built again."""
    said, project = _Answer(question, text), _questions.Place(root).project
    if question["kind"] in CHOSEN and (question["requirements"] or not project):
        return said.into_project(root) if project else said.into_plan(root)
    said.save(root)
    return []


def _given(before: dict[str, Any], question: dict[str, Any], text: str) -> bool:
    """Whether this is the user's answer already. Taken in again, it could pass for another one than it was."""
    return before == question and question["state"] == "answered" and question["answer"]["text"] == text


def take_in(told: dict[str, Any]) -> list[str]:
    """Take in an answer that waited for a session to end. That may have added to the question since, and a run that was
    cut off can have taken it in before."""
    root, asked = Path(told["root"]), told["question"]
    before = _questions.load(root).get(asked["name"]) or asked
    question = _about(_questions.Place(root), before, asked["requirements"])
    return [] if _given(before, question, told["text"]) else take(root, question, told["text"])


def about_decision(unit: str | None, name: str) -> str:
    """The name of the question that keeps what the user said about a decision of the agent's own."""
    return "-".join(filter(None, (unit, name.lower())))


def _decision(here: _questions.Place, name: str) -> dict[str, Any]:
    """A decision the agent took by itself, as the question it did not ask."""
    units = [here.unit] if here.unit or not here.project else _projects.read_manifest(here.root, []).splits
    found = [(unit, logged[name][0]) for unit in units
             if name in (logged := _decisions.logged_rows(_validation.decision_records(here.plan(unit))))]
    if len(found) != 1:
        where = " and ".join(str(here.plan(unit)) for unit, _ in found)
        raise ValueError(f"{where} each have a {name}: name the one you mean with --path." if found else
                         f"No decision log of {here.root} has a {name}.")
    (unit, row), = found
    return {"name": about_decision(unit, name), "kind": "decision", "topic": "decided for you",
            "question": f"{name}: {row['Decision']}", "options": [{"answer": row["Decision"], "changes": ""}],
            "requirements": _markdown.requirement_ids(row["REQ"]),
            "blocks": [unit or _questions.WHOLE], "state": "assumed", "asked_at": _storage.now_iso(), "answer": None}


def _about(here: _questions.Place, question: dict[str, Any], given: list[str]) -> dict[str, Any]:
    """The question with the requirements its answer belongs to, without which the build would never read it."""
    known = _question_commands.requirements(here)
    if unknown := [name for name in given if name not in known]:
        raise ValueError(f"--requirement {', '.join(unknown)}: {here.root} has no such requirement to build.")
    ids = list(dict.fromkeys([*(name for name in question["requirements"] if name in known), *given]))
    if question["kind"] in CHOSEN and known and not ids:
        held = _questions.units(question["blocks"])
        near = [name for name, unit in known.items() if unit is None or unit in held] or list(known)
        raise ValueError(f"{question['name']} names no requirement to build, so the brief has no place for its answer. Add --requirement with the "
                         f"one it is about: {_wording.some(near, 12)}.")
    return {**question, "requirements": ids}


def answer(args: argparse.Namespace) -> dict[str, Any]:
    here = _branch.project(args.path, args.name, "answer again")
    with _unattended.alone(here.root, here.folder.parent) as place:
        asked = _questions.load(here.root)
        if _decisions.DECISION_ID_RE.fullmatch(args.name.upper()):
            question = _decision(here, args.name.upper())
            question = asked.get(question["name"], question)
        elif not (question := asked.get(args.name)):
            raise ValueError(f"There is no question {args.name}. Those here: {', '.join(asked) or 'none'}."
                             + _branch.hint(here.root, "answer again"))
        before, text, question = question, _answer_words.chosen(question, args.answer), _about(here, question, args.requirement)
        if SAID.search(text):
            raise ValueError("Answer in your own words, without the note that ends an answer in the brief.")
        if unknown := [name for name in _markdown.requirement_ids(text) if name not in _question_commands.requirements(here)]:
            raise ValueError(f"{here.root} has no {', '.join(unknown)} to build, and the brief would ask for it: say it without that name.")
        # Two projects here can each have a question of this name.
        later = place / _unattended.ANSWERS / f"{question['name']}-{_mutable_inputs.digest(str(here.root))[:8]}.json"
        done = {"answered": question["name"], "answer": text, "path": str(here.root)}
        known = _given(before, question, text)
        if not known and _unattended.at_work(here.root):
            _storage.write_json(later, {"root": str(here.root), "question": question, "text": text})
            return {**done, "next_action": "the run takes it in after its current session" + (
                "" if _unattended.running(here.root) else ", once you start it again: it was cut off")}
        later.unlink(missing_ok=True)  # Another answer, which no run has taken in yet.
        if known:
            return {**done, "again": [], "next_action": "nothing: that was your answer already"}
        again = take(here.root, question, text)
    missed = [str(other) for other in _unattended.elsewhere(here.root)]
    return {**done, "again": again, "next_action": _next(question, again),
            **({"also": [_wording.shell_command(command(
                "question", "answer", args.name, *args.answer, *(part for name in args.requirement for part in ("--requirement", name)),
                "--path", other)) for other in missed]} if missed else {})}


def _next(question: dict[str, Any], again: list[str]) -> str:
    if again:
        return f"build again what follows from it: {', '.join(again)}"
    if question["kind"] not in CHOSEN:
        return f"go on with {', '.join(question['blocks'])} by that answer"
    return "go on building: nothing built has to change"


def _text(payload: dict[str, Any]) -> list[str]:
    if not payload["success"]:
        return [f"Error: {payload['error']}"]
    lines = [f"{payload['answered']}: {payload['answer']}", f"Saved in {payload['path']}. Next: {payload['next_action']}."]
    return [*lines, *(["A run is going on in another checkout, which does not see this. Answer there, too:",
                       *(f"  {line}" for line in payload["also"])] if "also" in payload else [])]


def run(args: argparse.Namespace) -> int:
    try:
        payload = {"success": True, **answer(args)}
    except (OSError, ValueError) as exc:
        payload = {"success": False, "error": str(exc)}
    return _output.print_json(payload, 0 if payload["success"] else 1, text=_text)
