"""Keep the questions only the user can answer beside the work they are about, and hold back what depends on them.

Each question is a file of its own that travels with the project in Git, so an answer reaches every checkout and two
branches that ask at once do not collide. Everything that no open question names goes on.
"""
from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

from ..core import plan_blocks as _plan_blocks
from ..core import policy as _policy
from ..core import storage as _storage

FOLDER = ".zagrosi-project/questions"
WAITING = "waiting"  # How a section held back by an open question shows among the blocked ones.
WHOLE = "."  # What a question about a plan on its own holds back when it names no section.
STATES = {"open": ("open",), "assumed": ("assumed", "open"), "answered": ("answered",)}  # What each may be once asked again.
FIELDS = {"name": str, "kind": str, "topic": str, "question": str, "options": list, "requirements": list, "blocks": list}


class Place(NamedTuple):
    """Where the questions about a plan or a project are kept: the project's folder, or that of a plan on its own."""
    root: Path
    unit: str | None = None  # The project's unit the path led to.

    @property
    def folder(self) -> Path:
        return self.root / FOLDER

    @property
    def project(self) -> bool:
        return _storage.has_record(self.root / "project-manifest.md")

    def plan(self, unit: str | None) -> Path:
        return self.root / unit if unit else self.root


def place(path: Path) -> Place:
    folder = _storage.resolve_path(path)
    if not folder.is_dir():
        folder = folder.parent
    if folder.name == "sections":
        folder = folder.parent
    manifest = folder.parent / "project-manifest.md"
    if not _storage.has_record(folder / manifest.name) and _storage.has_record(manifest):
        units, unread = _plan_blocks.parse_numbered_manifest(_storage.read_text(manifest), "SPLIT_MANIFEST", _policy.SPLIT_RE)
        if folder.name in units or unread:  # A plan that the project does not list is one of its own.
            return Place(folder.parent, folder.name)
    return Place(folder)


def sound(question: Any, name: str) -> bool:
    """Whether this is a question as `save` writes it."""
    return (isinstance(question, dict) and question.get("name") == name and str(question.get("state")) in STATES
            and all(isinstance(question.get(field), kind) for field, kind in FIELDS.items())
            and all(isinstance(entry, str) for entry in (*question["requirements"], *question["blocks"]))
            and all(isinstance(option, dict) and isinstance(option.get("answer"), str) and isinstance(option.get("changes"), str)
                    for option in question["options"])
            and (question["options"] or question["state"] != "assumed")  # The build goes on with the first of them.
            and (question["state"] != "answered" or isinstance(question.get("answer"), dict)
                 and isinstance(question["answer"].get("text"), str)))


def load(root: Path) -> dict[str, dict[str, Any]]:
    """Every question here by name. One that cannot be read is an error: it may hold something back."""
    found = {}
    for path in _storage.entries(root / FOLDER, "*.json"):
        if not sound(question := _storage.load_json(path), path.stem):
            raise ValueError(f"{path} is not a question {_policy.PRODUCT} saved: restore it from Git.")
        found[path.stem] = question
    return found


def save(root: Path, question: dict[str, Any]) -> Path:
    path = root / FOLDER / f"{question['name']}.json"
    _storage.write_json(path, question)
    return path


def units(names: Iterable[str]) -> set[str]:
    """The units that these names of units and of UNIT/section lie in."""
    return {name.partition("/")[0] for name in names}


def only_added(before: Mapping[str, Any], now: Mapping[str, Any]) -> bool:
    """Whether a question still says and holds back what it did. Asking again may add to it, and name the sections of a
    unit in place of all of it."""
    return (now["question"] == before["question"] and now.get("answer") == before.get("answer")
            and now["state"] in STATES[before["state"]]
            and now["options"][:len(before["options"])] == before["options"]
            and set(before["requirements"]) <= set(now["requirements"])
            and (WHOLE in before["blocks"] or units(before["blocks"]) <= units(now["blocks"])))


def _owners(root: Path) -> dict[str, str]:
    """The unit each requirement belongs to, as the last project postflight saved it beside the brief's wording."""
    path = (root / FOLDER).with_name("brief.json")
    try:
        return {name: row["unit"] for name, row in _storage.load_json(path)["requirements"].items()} if _storage.has_record(path) else {}
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"{path} cannot be read: restore it from Git.") from exc


def _held(root: Path, question: Mapping[str, Any], owners: Mapping[str, str]) -> set[str]:
    """What a question holds back as the project is now: all of a unit whose named section is gone, and all of one that
    has since taken over a requirement it settles."""
    held, project = set(), Place(root).project
    for name in question["blocks"]:
        unit, _, section = name.rpartition("/")
        gone = (unit or not project and name != WHOLE) and not (root / unit / "sections" / f"{section}.md").is_file()
        held.add((unit or WHOLE) if gone else name)
    return held | {owners[name] for name in question["requirements"] if name in owners} - units(held) if project else held


def holds(root: Path) -> dict[str, set[str]]:
    """What each open question holds back, by the question's name."""
    if not (unanswered := [question for question in load(root).values() if question["state"] == "open"]):
        return {}
    owners = _owners(root)
    return {question["name"]: _held(root, question, owners) for question in unanswered}


def _covers(held: Collection[str], unit: str | None, section: str) -> bool:
    return not {unit, f"{unit}/{section}"}.isdisjoint(held) if unit else not {WHOLE, section}.isdisjoint(held)


def _none_asked(plan: Path) -> bool:
    """Whether nobody ever asked anything here. Then a project's manifest that cannot be read holds nothing back."""
    return not any((folder / FOLDER).exists() for folder in (plan, plan.parent))


def waiting(planning_dir: Path, sections: Iterable[str]) -> dict[str, dict[str, Any]]:
    """The sections that an open question holds back, as entries like those of blocked ones."""
    if _none_asked(planning_dir):
        return {}
    sections = list(sections)
    try:
        here = place(planning_dir)
        held, questions = holds(here.root), load(here.root)
    except (OSError, ValueError) as exc:  # It could name any of them.
        return {section: {"outcome": WAITING, "reason": str(exc), "evidence": None} for section in sections}
    return {section: {"outcome": WAITING, "evidence": None, "question": name,
                      "reason": f"the user has yet to answer `{name}`: {questions[name]['question']}"}
            for name in reversed(held) for section in sections if _covers(held[name], here.unit, section)}


def holding(held: Mapping[str, Collection[str]], unit: str | None, left: Mapping[str, Collection[str]]) -> list[str]:
    """The open questions, of those `holds` gave, without whose answers nothing in a unit can go on. `left` has its
    unfinished sections and what each depends on."""
    if whole := [name for name, names in held.items() if (unit or WHOLE) in names]:
        return whole
    named = {name: {section for section in left if _covers(names, unit, section)} for name, names in held.items()}
    stopped = set().union(*named.values())
    while more := {section for section, needs in left.items() if section not in stopped and stopped.intersection(needs)}:
        stopped |= more
    return sorted(name for name, sections in named.items() if sections) if left and stopped == set(left) else []


def stopping(planning_dir: Path) -> str | None:
    """Why a plan without section files, such as a Direct record, may not go on: a question that holds back all of it."""
    if _none_asked(planning_dir):
        return None
    try:
        here = place(planning_dir)
        if not (names := holding(holds(here.root), here.unit, {})):
            return None
        return f"the user has yet to answer `{names[0]}`: {load(here.root)[names[0]]['question']}"
    except (OSError, ValueError) as exc:  # It could hold this back.
        return str(exc)


def ruled(root: Path, held: str, reason: str | None) -> str | None:
    """What the user answered when asked how to go on with a section that ended blocked for this reason."""
    return next((question["answer"]["text"] for question in load(root).values() if question["state"] == "answered"
                 and question["kind"] == "ruling" and held in question["blocks"] and (reason or "") in question["question"]), None)
