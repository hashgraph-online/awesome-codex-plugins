"""What `agent-ready --keep` writes down and `--check` holds: ceilings that only fall, and past changes that have to stay as easy to find."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass, field
import json
import math
from pathlib import Path, PurePosixPath
import re
from typing import Any

from ..changes import change_snapshot as _change_snapshot
from ..changes import leftovers as _leftovers
from ..changes import provenance as _provenance
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from . import obstacles as _obstacles
from . import own_code as _own_code
from . import past_changes as _past_changes
from . import purpose as _purpose
from .code_search import defined
from .own_code import Sources
from .past_changes import History
from .replay import ONE_READ, Replay, judged, replay

FILE = f"{_policy.STATE_DIRS[0]}/agent-ready.json"
VERSION = 1  # Of the file and of the measure behind it: a search that ranks otherwise finds other changes.
SLACK = .05  # How far a file may pass the size it was kept at. Without it, every seventh to third commit in projects with such files would fail.
MUTE, ENOUGH = 5, 10  # Where at most one in so many files of a language doesn't say what it is for, and there are so many of them, a new one has to say it as well.
GIVE = .15  # The share of the kept changes that were found then which may be lost to a project that grows: 300 later commits took up to 13%, and 600 up to 17%.
CONFLICT = re.compile(r"^<{7} ", re.MULTILINE)
RESTORE = "Restore it from Git, or delete it and run agent-ready --keep."
CHANCE = 2  # Moving code about loses some changes and brings up others. Where both are as likely, their difference passes so many times the root of their number once in forty.
PARTIAL = ("This clone holds only a part of the history that past changes come from. In GitHub Actions give actions/checkout fetch-depth: 0; "
           "elsewhere run git fetch --unshallow.")
SPARSE = "This sparse checkout leaves out {} with code, so what is kept here would fail where those are. Run git sparse-checkout disable first, or --keep in another clone."
# What to do about each kind, and how a person accepts it all the same.
ADVICE = {"size": f"Split such a file: agent-ready --split FILE. If it only moved, git add it: its size follows where Git shows it as renamed. Where it has to be so big, a person writes its size under sizes in {FILE}.",
          "flood": f"A change may only have led searches to files that came in before it. Where such files have to come up, a person adds the name to floods in {FILE}.",
          "silent": f"Where a file can't say what it is for, a person raises the number under silent in {FILE}.",
          "found": f"Look at what came first for the lost ones: agent-ready lists it. Where that can't be helped, a person deletes found and missed in {FILE} and runs agent-ready --keep."}


@dataclass
class State:
    """What there is to hold: the size of each file that is too big to read at once, the places where a tool wrote files, the number of files in
    each language that say nothing about themselves, and which changes a search finds."""
    sizes: dict[str, int] = field(default_factory=dict)
    floods: list[str] = field(default_factory=list)
    silent: dict[str, int] = field(default_factory=dict)
    found: list[str] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)
    version: int = VERSION

    def as_dict(self) -> dict[str, Any]:
        """With each change on a line of its own and in one order, so that Git can merge what two branches kept."""
        return {"version": self.version, "sizes": self.sizes, "floods": self.floods, "silent": self.silent, "found": sorted(self.found), "missed": sorted(self.missed)}

    @property
    def pinned(self) -> set[str]:
        """The changes that were kept, unless another version of the measure judged them."""
        return {*self.found, *self.missed} if self.version == VERSION else set()


def load(root: Path) -> State | None:
    try:
        if not _storage.has_record(path := root / FILE):
            return None
        clash = CONFLICT.search(_storage.read_text(path))
        held = {} if clash else _storage.load_json(path)
    except (OSError, ValueError) as exc:
        why = exc.strerror if isinstance(exc, OSError) else f"line {exc.lineno}, {exc.msg}" if isinstance(exc, json.JSONDecodeError) else "it is not UTF-8"
        raise ValueError(f"{FILE} cannot be read: {why}. {RESTORE}") from exc
    if clash:
        raise ValueError(f"{FILE} holds a merge conflict. Take one side whole, with git checkout --ours {FILE}, and run agent-ready --keep, which brings it up to date. "
                         "Then write in again what was raised or added on the other side.")
    shape = {"version": int, "sizes": dict, "floods": list, "silent": dict, "found": list, "missed": list}
    wrong = [name for name, kind in shape.items() if not isinstance(held, dict) or type(held.get(name, kind())) is not kind]
    wrong += [name for name in ("sizes", "silent") if name not in wrong and not all(type(number) is int and 0 <= number < 1 << 60 for number in held.get(name, {}).values())]
    wrong += [name for name in ("floods", "found", "missed") if name not in wrong and not all(isinstance(item, str) for item in held.get(name, []))]
    if wrong:
        raise ValueError(f"{FILE} does not read as --keep writes it ({', '.join(wrong)}). {RESTORE}")
    return State(**{name: held.get(name, kind()) for name, kind in shape.items()})


def _sizes(root: Path, done: Replay) -> dict[str, int]:
    """The files that people wrote and that are too big for one read, whether or not they could be read here."""
    return {place.path: place.size for place in done.search.places
            if place.size > ONE_READ and place.path not in done.sources.made and _own_code.is_program(place.path)} | _own_code.unseen(root, done.sources, ONE_READ)


def _kind(path: str) -> str:
    return PurePosixPath(path).suffix.lower()


def _mute(path: str, text: str) -> bool:
    """Whether a file defines something and says nothing about itself."""
    return not _purpose.purpose(path, text) and any(defined(line)[0] for line in text.split("\n"))


def _silent(sources: Sources) -> dict[str, tuple[list[str], int]]:
    """The files in each language that define something and say nothing about themselves, and how many files there are of it."""
    files: dict[str, list[str]] = {}
    for path in sources.code:
        if path not in sources.made and _own_code.is_program(path):
            files.setdefault(_kind(path), []).append(path)
    return {kind: ([path for path in sorted(paths) if _mute(path, sources.code[path])], len(paths)) for kind, paths in files.items() if len(paths) >= ENOUGH}


def _spoken(sources: Sources, silent: dict[str, tuple[list[str], int]], old: dict[str, int]) -> dict[str, int]:
    """How many files may say nothing about themselves: in the `old` languages no more than before, and in others where nearly all do say something."""
    held = dict(old)
    unread = Counter(_kind(path) for path in sources.skipped if path not in sources.code and sources.written(path))  # Each may be a silent one.
    for kind, (mute, files) in silent.items():
        if kind in old:
            held[kind] = min(old[kind], len(mute) + unread[kind])
        elif len(mute) * MUTE <= files and not unread[kind]:
            held[kind] = len(mute)
    return dict(sorted(held.items()))


def _results(done: Replay) -> tuple[list[str], list[str]]:
    return tuple([change.sha for change, found in zip(done.changes, done.found) if found.within is within] for within in (True, False))


def _written(root: Path) -> tuple[str | None, set[str]]:
    """The commit that last wrote the ceilings, or the last one of all where none did yet, and those after it."""
    commit = (_provenance.git(root, "log", "-1", "--format=%H", "--", FILE, check=False) or "").strip() or _provenance.commit_id(root, "HEAD")
    return commit, {*_provenance.git(root, "rev-list", f"{commit}..HEAD").split()} if commit else set()


def _look(root: Path, commit: str | None, names: Collection[str]) -> tuple[set[str], dict[str, str]]:
    """Which of these files stood in a commit, and what those held that can be read."""
    seen = _change_snapshot.look(root, commit, first=names, others=False) if commit else _change_snapshot.Look()
    return seen.names, {path: _own_code.text_of(_own_code.plain(data)) for path, data in seen.texts.items()}


def _over(sizes: dict[str, int], ceilings: dict[str, int]) -> list[str]:
    """The files that pass their ceiling by more than they may, or that have none."""
    return [path for path, size in sorted(sizes.items()) if size > ceilings.get(path, 0) * (1 + SLACK)]


def _moved(root: Path, old: State, sizes: dict[str, int], done: Replay) -> dict[str, str]:
    """What the files are called now that need the size kept under another name, where Git says that they were renamed: since the sizes were written,
    or whenever that was if no long file has the old name any more, for another size may have been raised since. What fits the size under its own name
    needs no other, as long as that didn't go with the file that had the name before."""
    if not (need := _over(sizes, old.sizes)):
        return {}
    commit, later = _written(root)  # A file may also have been moved after them and before the commit that brought both.
    names = done.history.went(old.sizes.keys() - sizes.keys()) | done.history.renamed({commit, *later})
    moved: dict[str, str] = {}
    while need:
        path = need.pop()
        came = [name for name in names.keys() & old.sizes.keys() - moved.keys() if names[name] == path]
        moved |= dict.fromkeys(came, path)
        need += [name for name in came if name in sizes]
    return moved


def _too_long(old: State, sizes: dict[str, int], sources: Sources, moved: dict[str, str]) -> tuple[dict[str, int], list[dict[str, Any]]]:
    """The size that each file is held to, and those of today's `sizes` that pass it or that have none."""
    names = {moved.get(name, name): name for name in sorted(old.sizes, key=old.sizes.__getitem__)}  # Where two are kept for one file, the greater counts.
    ceilings = {path: old.sizes[name] for path, name in names.items() if sources.there(path)}
    idle = sorted(name for name in {*old.sizes} - {names[path] for path in sizes if path in names}
                  if (path := moved.get(name, name)) in sources.code or not sources.there(path))  # What wasn't read may be as long as ever.

    def why(path: str) -> str:
        if path in ceilings:
            return f"it was kept at {ceilings[path]:,}{f' as {names[path]}' * (names[path] != path)} and may pass that by {SLACK:.0%}"
        kept = f"the size under its name went with another file to {moved[path]}" if path in moved else "no size is kept for it"
        return f"one read shows {ONE_READ:,}, and {kept}" + f". Kept for files that are gone or short now: {_wording.some(idle, 3)}" * bool(idle)

    return ceilings, [{"kind": "size", "path": path, "text": f"{sizes[path]:,} bytes; {why(path)}"} for path in _over(sizes, ceilings)]


def _silent_before(root: Path, mute: Collection[str], done: Replay) -> dict[str, str]:
    """Those of these files that were code when the ceilings were written and said nothing about themselves, as far as Git knows, with the name that
    each had then."""
    commit, later = _written(root)
    names = {path: name for name, path in done.history.renamed(later).items()}
    stood, was = _look(root, commit, {names.get(path, path) for path in mute})
    return {path: name for path in mute if (name := names.get(path, path)) in stood and done.sources.written(name) and (name not in was or _mute(name, was[name]))}


def _newest(root: Path, paths: Collection[str], done: Replay) -> list[str]:
    """These files, the one that changed last first."""
    committed, changed = _look(root, _provenance.commit_id(root, "HEAD"), paths)[1], {}
    for age, commit in enumerate(done.history.commits):
        for file in commit.files:
            changed.setdefault(file.now, age)
    return sorted(paths, key=lambda path: (changed.get(path, len(done.history.commits)) if committed.get(path) == done.sources.code[path] else -1, path))


@dataclass
class _Compared:
    """Today next to what was kept."""
    sizes: dict[str, int]  # Today's, and the ceilings by today's names.
    ceilings: dict[str, int]
    silent: dict[str, tuple[list[str], int]]
    most: dict[str, int]  # How many may be silent in each language, with those that came from another one.
    broken: list[dict[str, Any]]


def _known(old: State, sources: Sources, history: History) -> tuple[dict[str, set[str]], set[str]]:
    """For each file of a tool that a search brings up, the places that were known in which it lies: folders, endings and the file itself. And
    those that lie in none, but did under a name they had before."""
    places, endings = {*old.floods}, [name for name in old.floods if name.startswith("*")]

    def around(path: str) -> set[str]:
        return places & {path, *(f"{folder}/" for folder in PurePosixPath(path).parents)} | {name for name in endings if path.endswith(name[1:])}

    known = {path: around(path) for path in sources.made}
    return known, {path for path, names in history.earlier().items() if path in known and not known[path] and any(map(around, names))}


def _unknown(old: State, sources: Sources, history: History) -> set[str]:
    known, moved = _known(old, sources, history)
    return {path for path, places in known.items() if not places} - moved


def _places(old: State, last: Replay) -> list[str]:
    """The known places as they are called today. One that a search no longer sees is known no more, and a new one is not taken for granted, or it
    could never be told of."""
    known, moved = _known(old, last.sources, last.history)
    found, ours = set().union(*known.values()), moved | {path for path, places in known.items() if places}
    for fix in _obstacles.floods(last.sources, last.changes) if moved else ():
        came = fix.hides & moved
        found |= {fix.path} if came and fix.hides <= ours else came
    return sorted(found)


def _worse(then: int, now: int, lost: int) -> bool:
    """Whether fewer of the kept changes are found by more than a project loses as it grows, and by more than chance."""
    won = now - (then - lost)
    return then - now > GIVE * then and then - now >= CHANCE * math.sqrt(lost + won)


def _compared(root: Path, old: State, done: Replay, last: Replay) -> _Compared:
    """The kept changes `done` again, and the `last` ones, which tell whether what a tool wrote since comes up in searches."""
    sizes, silent = _sizes(root, done), _silent(done.sources)
    ceilings, broken = _too_long(old, sizes, done.sources, _moved(root, old, sizes, done))
    unknown = _unknown(old, last.sources, last.history)
    for fix in _obstacles.worth(root, last, _obstacles.floods(last.sources, last.changes)) if unknown else ():
        if new := fix.hides & unknown:
            ways = _obstacles.hiding(fix)
            broken.append({"kind": "flood", "path": fix.path, "text": f"{_wording.plural(len(new), 'file')} that a tool wrote or that came from elsewhere, and searches bring up{_obstacles.unsigned(fix)}. "
                           f"Put {ways['line']} into .ignore" + (f" ({ways['but']} leaves one of those in searches)" if "but" in ways else "") + ", or keep what a tool wrote out of Git"} | ways)
    most = dict(old.silent)
    for kind in most:
        mute = silent.get(kind, ([], 0))[0]
        if len(mute) > most[kind]:
            before = _silent_before(root, mute, done)
            most[kind] += sum(_kind(name) != kind for name in before.values())
            broken += [{"kind": "silent", "path": path, "text": "begin it with one sentence that says what it is for, as the other files here do"}
                       for path in _newest(root, [path for path in mute if path not in before] or mute, done)[:max(0, len(mute) - most[kind])]]
    then, still = _then(old, done), done.score.within
    lost = [change.subject for change, found in zip(done.changes, done.found) if change.sha in old.found and not found.within]
    if _worse(then, still, len(lost)):
        broken.append({"kind": "found", "path": "", "text": f"searches find {still} of {len(done.changes)} kept changes in time; it was {then}. Lost, for example: {_wording.some(lost, 3)}"})
    return _Compared(sizes, ceilings, silent, most, broken)


def _then(old: State, done: Replay) -> int:
    """How many of the kept changes that can still be judged were found when they were kept."""
    found = {*old.found}
    return sum(change.sha in found for change in done.changes)


def since(done: Replay, old: State | None) -> dict[str, int] | None:
    """How the changes that were kept come out today."""
    return {"changes": len(done.changes), "then": _then(old, done), "now": done.score.within} if old and done.changes else None


def _whole(old: State, history: History) -> bool:
    """Whether a clone holds all commits since the ceilings were written, going by the kept changes, which came before them."""
    return not history.shallow or bool(old.pinned) and old.pinned <= {commit.sha[:12] for commit in history.commits}


def _faded(old: State, done: Replay) -> bool:
    """Whether most of the kept changes can no longer be judged, because their lines are gone or another version of the measure kept them."""
    return len(done.changes) * 2 < len({*old.found, *old.missed}) or not done.changes


def _report(held: State, broken: list[dict[str, Any]], compared: dict[str, int] | None, sources: Sources) -> dict[str, Any]:
    free = Counter(_kind(path) for path in sources.code if path not in sources.made and not _own_code.is_program(path))
    return {"success": not broken, "file": FILE, "ceilings": {"sizes": len(held.sizes), "floods": len(held.floods), "silent": held.silent}, "since_kept": compared, "broken": broken,
            "not_held": dict(sorted(free.items())), "not_looked_at": _leftovers.few(sources.not_read)}


def check(root: Path, most: int) -> dict[str, Any]:
    old = load(root)
    if old is None:
        raise ValueError(f"There is no {FILE} to check against. Write it once with agent-ready --keep, and commit it.")
    sources, history = _own_code.read(root), _past_changes.read(root)
    last, done = judged(root, sources, history, most=most if _unknown(old, sources, history) else 0, pinned=old.pinned)
    if not _whole(old, done.history):
        raise ValueError(PARTIAL)
    count = len({*old.found, *old.missed})
    note = (f"Only {len(done.changes)} of {_wording.plural(count, 'kept change')} can still be compared: run agent-ready --keep, which takes newer ones." if count else
            "No past change was kept, so sizes and first lines are held, but not how code is found: run agent-ready --keep once some can be replayed.")
    return _report(old, _compared(root, old, done, last).broken, since(done, old), sources) | {"note": note if _faded(old, done) else ""}


def keep(root: Path, most: int) -> dict[str, Any]:
    """Write today's state down. Where there is one already, only what is lower takes its place."""
    old = load(root)
    last, kept = replay(root, most=most, pinned=old.pinned if old else ())
    if last.history.shallow and len(last.changes) < most or old and not _whole(old, last.history):
        raise ValueError(PARTIAL)
    if last.sources.outside:
        raise ValueError(SPARSE.format(_wording.plural(len(last.sources.outside), "file")))
    if old is None:
        places = sorted(fix.path for fix in _obstacles.floods(last.sources, last.changes))
        silent = _spoken(last.sources, _silent(last.sources), {})
        held, broken, compared = State(dict(sorted(_sizes(root, last).items())), places, silent, *_results(last)), [], None
    else:
        now, compared = _compared(root, old, kept, last), since(kept, old)
        broken = now.broken
        # What was not read, such as a file that is closed to this user, keeps its ceiling.
        sizes = {path: min(size, now.sizes.get(path, size)) for path, size in now.ceilings.items() if path in now.sizes or path not in kept.sources.code}
        silent = _spoken(kept.sources, now.silent, now.most)
        # Changes that were lost stay on the list, or small losses would add up from one time to the next.
        renew = all(item["kind"] != "found" for item in broken) and (_faded(old, kept) or kept.score.within >= _then(old, kept))
        held = State(dict(sorted(sizes.items())), _places(old, last), silent, *(_results(last) if renew else (old.found, old.missed)))
    try:
        _storage.write_json(root / FILE, held.as_dict())
    except OSError as exc:
        raise ValueError(f"{FILE} cannot be written: {exc.strerror}.") from exc
    return _report(held, broken, compared, last.sources) | {"success": True, "written": True}


def text(report: dict[str, Any]) -> list[str]:
    held, written = report["ceilings"], "written" in report
    lines = [f"Wrote {report['file']}: commit it." if written else "Nothing is past its ceiling." if report["success"] else "This makes the code harder to find:"]
    lines += ["These are above what was kept, and that was not raised:"] if written and report["broken"] else []
    lines += [f"  [{item['kind']}] {item['path']}{': ' if item['path'] else ''}{item['text']}" for item in report["broken"]]
    lines += [advice for kind, advice in ADVICE.items() if any(item["kind"] == kind for item in report["broken"])]
    if compared := report["since_kept"]:
        lines.append(f"Of {_wording.plural(compared['changes'], 'kept change')}, searches find {compared['now']} in time; it was {compared['then']}.")
    silent = "".join(f", {_wording.plural(count, f'{kind} file')} that {'says nothing about itself' if count == 1 else 'say nothing about themselves'}"
                     for kind, count in sorted(held["silent"].items()) if count)
    floods = f", {_wording.plural(held['floods'], 'place')} with generated files" if held["floods"] else ""
    lines.append(f"Held: {_wording.plural(held['sizes'], 'file')} of more than {ONE_READ:,} bytes{silent}{floods}.")
    if free := report["not_held"]:
        lines.append(f"Not held: {_wording.plural(sum(free.values()), 'file')} in {_wording.some(sorted(free, key=lambda kind: (-free[kind], kind)))}, where no definitions are read.")
    return lines + [f"Not looked at: {gap}" for gap in report["not_looked_at"]] + ([note] if (note := report.get("note")) else [])
