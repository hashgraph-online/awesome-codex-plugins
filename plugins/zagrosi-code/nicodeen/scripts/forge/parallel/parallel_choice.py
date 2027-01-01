"""Choose which sections can be built at the same time, say why the others wait, and whether it pays.

It takes one admitted plan or a project of several, and what is being built already. Two sections go on together when
neither needs the other and no file, declared or guessed, belongs to both.
"""

from __future__ import annotations

import argparse
from collections.abc import Collection, Iterable, Iterator, Mapping
import os
from pathlib import Path
from typing import Any, NamedTuple

from ..checks import compatibility as _compatibility
from ..checks import mutable_inputs as _mutable_inputs
from ..core import models as _models
from ..core import storage as _storage
from ..implement import readiness as _readiness
from ..implement import scheduling as _scheduling
from ..plan import sections as _sections
from ..project import projects as _projects
from ..project import unit_evidence as _unit_evidence
from . import parallel_collisions as _collisions
from . import parallel_scope as _scope

WEIGHTS = {"small": 1.0, "medium": 2.0, "large": 3.0}
SHARE = 0.3  # What handing out, checking and merging a section takes of the coordinator, beside building a small one.
WORTH = 1.3  # Times as fast; with less, one worker after the other is simpler.
BUILDS_ON = "it builds on them"
FINISH = "is built and waits for its final checks"


class ChoiceError(ValueError):
    """Nothing can be chosen, with what the command prints instead."""

    def __init__(self, payload: dict[str, Any]):
        super().__init__(payload.get("error") or payload.get("next_action") or "The plan cannot be read.")
        self.payload = payload


class Plan(NamedTuple):
    folder: Path
    target: Path
    unit: str  # Its name in a project, else "".
    readiness: dict[str, Any]
    dependencies: dict[str, list[str]]

    def name(self, section: str) -> str:
        return f"{self.unit}/{section}" if self.unit else section

    @property
    def built(self) -> set[str]:
        return {*self.readiness["completed_sections"], *self.readiness.get("carried_sections", {})}


class Task(NamedTuple):
    """A section that is still to be built."""
    name: str
    plan: Plan
    section: str
    after: list[str]  # The tasks it needs, by name.
    keys: set[str | tuple[int, int]]
    work: _collisions.Work
    weight: float
    unsaid: list[str]  # Files that it speaks of among its own without a word on whose they are.


class Wait(NamedTuple):
    section: str
    on: list[str]
    why: str

    @property
    def text(self) -> str:
        if not self.on:
            return self.why
        return f"after {listed(self.on)}" + ("" if self.why == BUILDS_ON else f": {self.why}")


class Pay(NamedTuple):
    worth: bool
    times: float  # As fast as one worker after the other.
    enough: int  # The fewest workers that are nearly as fast.
    why: str


def read(folder: Path, target: Path | None = None, unit: str = "") -> Plan:
    """A plan's readiness; ChoiceError when it is not admitted."""
    _compatibility.progress_events(folder)  # Unreadable progress fails here: it may name disputed sections.
    found = _mutable_inputs.target_directory(folder, target)
    readiness = _readiness.mutable_admitted_readiness(folder, target_dir=found)
    dependencies = _sections.dependency_graph(folder, readiness["section_progress"])
    plan = Plan(folder, found, unit, readiness, dependencies)
    if not readiness["admission"]["success"]:
        raise ChoiceError({"planning_dir": str(folder), **readiness, "layers": [], "unknown_dependencies": unknown(plan),
                           "blocked_or_cyclic": sorted(readiness["blocked_sections"])})
    return plan


def unknown(plan: Plan) -> dict[str, list[str]]:
    known = set(plan.readiness["section_progress"].get("sections", []))
    missing = {section: [name for name in plan.dependencies.get(section, []) if name not in known] for section in known}
    return {section: names for section, names in missing.items() if names}


def units(project: Path, target: Path | None) -> tuple[list[Plan], dict[str, str]]:
    """The plans of a project whose sections can be built now, and why each other unit has none to give."""
    if session := _projects.session_finding(project):
        raise ValueError(session.message)
    findings: list[_models.Finding] = []
    manifest = _projects.read_manifest(project, findings)
    if broken := next((item for item in findings if item.severity in {"critical", "high"}), None):
        raise ValueError(f"repair the project manifest: {broken.message}")
    read_units = {split: _unit_evidence.read_unit(project / split, split in manifest.ownership.adopted) for split in manifest.splits}
    done = {split for split, unit in read_units.items() if unit.state == "done" or unit.finished}
    plans, others = [], {}
    for split, unit in read_units.items():
        if split in done:
            continue
        if waiting := [name for name in manifest.ownership.dependencies.get(split, []) if name not in done]:
            others[split] = f"waits for {listed(waiting)}"
        elif unit.error:
            others[split] = unit.error
        elif split in manifest.ownership.adopted:
            others[split] = "is code that is not taken over yet" if unit.state == "missing" else f"waits until adopt check --area {split} finds nothing left to settle"
        elif unit.state in {"missing", "unplanned"}:
            others[split] = "has no plan yet"
        elif unit.state == "finishing":
            others[split] = FINISH
        elif unit.state not in {"planning", "building"}:
            others[split] = f"is {unit.state}"
        else:
            try:
                plans.append(read(project / split, target, split))
            except ChoiceError:
                others[split] = "has a plan that is not admitted yet"
    return plans, others


def plans(args: argparse.Namespace) -> tuple[list[Plan], dict[str, str]]:
    """What a command names: its plan, or the units of its project that can be built now and why each other one cannot."""
    target = Path(args.target_dir) if args.target_dir else None
    if args.project_dir:
        return units(_storage.resolve_path(args.project_dir), target)
    return [read(_storage.resolve_path(args.planning_dir), target)], {}


def named(args: argparse.Namespace) -> list[str]:
    """What a command names, as the next one has to."""
    return [word for flag in ("project-dir", "planning-dir", "target-dir") if (value := getattr(args, flag.replace("-", "_"))) for word in (f"--{flag}", value)]


def refuse_both(share: Iterable[str], apart: Iterable[str]) -> None:
    """Nobody can let every section write a file and keep them apart there."""
    if both := sorted({*share} & {*apart}):
        raise ValueError(f"Say either --share or --apart of {listed(both)}, not both.")


def listed(names: Iterable[str]) -> str:
    """Names as a sentence holds them: `a, b and c`."""
    *most, last = names
    return f"{', '.join(most)} and {last}" if most else last


def _tasks(plans: list[Plan], told: Mapping[Path, _collisions.Said]) -> dict[str, Task]:
    """Every section still to be built; ChoiceError when one does not say which files it owns. Nobody has what is shared for itself."""
    found: dict[str, Task] = {}
    for plan in plans:
        silent, patterns = [], {}
        for section in plan.readiness["section_progress"]["sections"]:
            if section in plan.built:
                continue
            path = plan.folder / "sections" / f"{section}.md"
            text = _storage.read_text(path)
            metrics = _sections.section_metrics(section, path, plan.dependencies)
            files, unclear, unsaid = _scope.owned(plan.target, text)
            if unclear:
                patterns[section] = unclear
            if unclear or not files:
                silent.append(section)
            keys = _scheduling.path_keys(plan.target, (name for name in files if not told[plan.target].shared(name)))
            after = [plan.name(name) for name in plan.dependencies.get(section, []) if name not in plan.built]
            found[plan.name(section)] = Task(plan.name(section), plan, section, after, keys, _collisions.Work(files, text, plan.target),
                                             WEIGHTS[metrics["effort"]], unsaid)
        if silent:
            raise ChoiceError({"success": False, "planning_dir": str(plan.folder), "layers": [],
                               "completed_sections": plan.readiness["completed_sections"], "unknown_ownership": sorted(silent),
                               "unknown_dependencies": unknown(plan), "error_code": "unknown-section-ownership",
                               **({"no_single_file": patterns} if patterns else {}),
                               "next_action": f"declare valid repo-relative owned paths for {listed(sorted(silent))}, then rerun parallel-plan"
                                              + (f": name each file or folder, and no pattern such as {listed(sorted({name for names in patterns.values() for name in names}))}"
                                                 if patterns else "")})
    return found


class OpenWork:
    """The sections still to be built, what keeps them apart, and which goes first."""

    def __init__(self, plans: list[Plan], *, share: Collection[str] = (), apart: Collection[str] = ()):
        refuse_both(share, apart)
        self.told = {target: _collisions.said(target, share, apart) for target in {plan.target for plan in plans}}
        self.tasks = _tasks(plans, self.told)
        self.ruled = {plan.name(section): row for plan in plans for section, row in plan.readiness["unproven_sections"].items()}
        self.lost = {plan.name(section): names for plan in plans for section, names in unknown(plan).items()}
        self.needs = {name: list(task.after) for name, task in self.tasks.items()}
        before = {name: self._before(name) for name in self.tasks}
        self.collisions, self.guesses, nobody = _collisions.find({name: task.work for name, task in self.tasks.items()}, before, self.told)
        self.notes = [*self._unsaid(), *(f"No section that is left is known to write {name}, so " + (
            "--apart changes nothing there. Name it in the text of those that do." if name in apart else "--share matters there only if one does after all.") for name in nobody)]
        for item in self.collisions:
            if item.last and item.last not in self._before(first := item.left if item.last == item.right else item.right):
                self.needs[item.last].append(first)  # Else this order would close a circle: they only never go on at once.
        self._apart: dict[frozenset[str], str] = {}
        self.chains = self._chains()
        self.circle = [name for name in self.tasks if name in self._before(name)]  # Sections that wait for each other, so that none ever starts.

    def _unsaid(self) -> Iterator[str]:
        """What to say of files that a section speaks of among its own, and that neither it nor another one owns: maybe it was to."""
        owned = [(task.work.target, task.work.owned) for task in self.tasks.values()]
        for task in self.tasks.values():
            if files := [name for name in task.unsaid if not any(target == task.work.target and _collisions._owns(names, name) for target, names in owned)]:
                yield f"{task.name} speaks of {listed(files)} among its files. If that is its own too, give it a line of its own there."

    def _before(self, name: str) -> set[str]:
        """Everything a task waits for, directly or not."""
        seen: set[str] = set()
        left = [*self.needs[name]]
        while left:
            if (at := left.pop()) not in seen:
                seen.add(at)
                left += self.needs.get(at, [])
        return seen

    def _chains(self) -> dict[str, float]:
        """The weight of the longest row of tasks that starts with each one: what it holds up."""
        behind: dict[str, list[str]] = {name: [name_ for name_, needs in self.needs.items() if name in needs] for name in self.tasks}
        lengths = {name: task.weight for name, task in self.tasks.items()}
        for _ in self.tasks:  # As often as the longest row can be; a circle, which never gets built, just stops growing here.
            lengths = {name: task.weight + max((lengths[other] for other in behind[name]), default=0.0) for name, task in self.tasks.items()}
        return lengths

    def apart(self, one: str, other: str) -> str:
        """Why two tasks cannot go on at the same time, or nothing."""
        pair = frozenset((one, other))
        if pair not in self._apart:
            self._apart[pair] = self._why_apart(self.tasks[one], self.tasks[other])
        return self._apart[pair]

    def _why_apart(self, left: Task, right: Task) -> str:
        if _scheduling.ownership_overlaps(left.keys, right.keys):
            both = sorted({path for path in left.work.owned for owned in right.work.owned  # Of a folder and a file in it, the file is what both own.
                           if (_collisions._owns([owned], path) or _collisions._owns([path], owned)) and not self.told[left.work.target].shared(max(path, owned, key=len))})
            return f"both own {listed(both[:3])}" if both else "both own one file under two names"
        return next((item.why if item.last else f"both would write {item.path} ({item.why})" for item in self.collisions
                     if item.apart and {item.left, item.right} == {left.name, right.name}), "")

    def now(self, workers: int, *, running: Collection[str] = (), held: Collection[str] = (),
            failed: Mapping[str, str] | None = None) -> tuple[list[str], list[Wait]]:
        """What can start beside what is running, with a reason for each section that cannot. `held` sections were handed
        out and are not merged yet, although nobody works on them: their files are still taken. `failed` ones could not be handed out."""
        taken = [name for name in (*running, *held) if name in self.tasks]
        order = list(self.tasks)
        start: list[str] = []
        waits: dict[str, Wait] = {}
        for name in sorted(self.tasks, key=lambda name: (-self.chains[name], order.index(name))):
            if name in taken:
                continue
            needed = list(dict.fromkeys(other for other in self.needs[name] if other in self.tasks))
            guessed = [item.why for item in self.collisions if item.last == name and {item.left, item.right} & set(needed) - set(self.tasks[name].after)]
            if name in self.ruled:
                waits[name] = Wait(name, [], f"it is {self.ruled[name]['outcome']} and waits for a ruling")
            elif name in self.lost:
                waits[name] = Wait(name, [], f"it depends on {listed(self.lost[name])}, which the plan does not have")
            elif needed:
                waits[name] = Wait(name, needed, "; ".join(guessed) or BUILDS_ON)
            elif failed and name in failed:
                waits[name] = Wait(name, [], f"it could not be handed out: {failed[name]}")
            elif beside := next(((other, why) for other in (*taken, *start) if (why := self.apart(name, other))), None):
                waits[name] = Wait(name, [beside[0]], beside[1])
            elif len(start) + len(running) >= workers:
                waits[name] = Wait(name, [], "no worker is free for it")
            else:
                start.append(name)
        return start, [waits[name] for name in order if name in waits]

    def layers(self) -> list[list[str]]:
        """The whole plan as rounds, however many workers it takes."""
        layers: list[list[str]] = []
        left = {name for name in self.tasks if name not in self.ruled}
        while left:
            layer: list[str] = []
            for name in sorted(left):
                waiting = any(other in left or other in self.ruled or other not in self.tasks for other in self.needs[name])
                if not waiting and not any(self.apart(name, other) for other in layer):
                    layer.append(name)
            if not layer:
                break
            layers.append(layer)
            left.difference_update(layer)
        return layers

    def pays(self, workers: int | None) -> Pay:
        """Play the rest of the plan through with one worker and with more. The weights are a guess from the plan's text."""
        most = workers or max(1, min(8, (os.cpu_count() or 4) // 2))
        layers = self.layers()
        names = {name for layer in layers for name in layer}
        if len(names) < 2:
            return Pay(False, 1.0, 1, "one section is left" if names else "no section is left to build")
        spans = {count: self._span(names, count) for count in range(1, most + 1)}
        best = min(spans.values())
        enough = min(count for count, span in spans.items() if span <= best * 1.05)
        times = round(sum(self.tasks[name].weight for name in names) / best, 1)
        if times >= WORTH:
            return Pay(True, times, enough, f"about {times:g} times as fast as one worker"
                       + (f"; {enough} would do as well as {most}" if workers and enough < most else ""))
        reason = "the sections wait for each other" if len(layers) > len(names) / 2 else "there is too little to build"
        return Pay(False, times, 1, f"{reason}, and handing out and merging take time too")

    def _span(self, names: set[str], workers: int) -> float:
        """How long the tasks take when each worker takes the next one it can, and one coordinator merges them in turn. Of two that meet in a file,
        the later one may have to settle that first."""
        clock, free_at = 0.0, 0.0
        meets = {frozenset((item.left, item.right)) for item in self.collisions if not item.apart}
        begun: dict[str, float] = {}
        ends: dict[str, float] = {}
        merged: dict[str, float] = {}
        left = sorted(names, key=lambda name: (-self.chains[name], name))
        while True:
            out = [name for name in ends if merged.get(name, clock + 1) > clock]
            busy = sum(ends[name] > clock for name in ends)
            for name in list(left):
                ready = all(other not in names or merged.get(other, clock + 1) <= clock for other in self.needs[name])
                if busy < workers and ready and not any(self.apart(name, other) for other in out):
                    left.remove(name)
                    begun[name], ends[name] = clock, clock + self.tasks[name].weight
                    out.append(name)
                    busy += 1
            for name in sorted((name for name in ends if name not in merged and ends[name] <= clock), key=lambda name: ends[name]):
                clashes = any(moment > begun[name] and frozenset((name, other)) in meets for other, moment in merged.items())
                free_at = merged[name] = max(free_at, clock) + SHARE * (2 if clashes else 1)
            later = [moment for moment in (*ends.values(), *merged.values()) if moment > clock]
            if not later:
                return clock
            clock = min(later)
