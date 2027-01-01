"""Keep in mind what sessions committed by themselves though nothing proves it: whoever goes on builds on that."""
from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
import hashlib
from pathlib import Path
import re
import shlex
from typing import Any

from ..changes import provenance as _provenance
from ..core import wording as _wording
from ..undo import undo_scan as _undo_scan
from . import overnight_tree as _tree
from . import overnight_units as _units

_COMMIT = re.compile(r"\x01([0-9a-f]{40,64})\0([0-9a-f]*)[^\0]*\0(\d+)\0([^\0]*)\0")
_CHANGE = re.compile(r":(\d+) (\d+) ([0-9a-f]+) ([0-9a-f]+) [A-Z]\0([^\0]+)\0")
_PLAIN = re.compile(r"(?:[^\W_]|\.)[^*?\[\\]*")  # A name that Git takes as it stands, for a file and not for a pattern.


def made(root: Path, since: str | None, ended: float | None = None, own: str | None = None) -> list[dict[str, Any]]:
    """The commits that this branch has got since one, oldest first: which one stood before each, and what every file it changed
    was then and is after it. What came once a session had `ended`, where that was a while ago, is the user's, but for the commit
    that has a title of the run's `own`: a hook can add to that."""
    if (head := _tree.tip(root)[1]) in (None, since):
        return []
    said = _provenance.git(root, "log", "--reverse", "--first-parent", "-m", "--raw", "--no-abbrev", "--no-renames", "-z",
                           "--format=%x01%H%x00%P%x00%ct%x00%s%x00", f"{since}..{head}" if since else str(head))
    _, *parts = _COMMIT.split(str(said))
    return [{"commit": commit, "since": before or _nothing(root), "files": {
                name: [f"{was} {old}" if int(was) else None, f"{now} {new}" if int(now) else None]
                for was, now, old, new, name in _CHANGE.findall(changes)}}
            for commit, before, at, title, changes in zip(*(parts[start::5] for start in range(5)), strict=True)
            if ended is None or int(at) <= ended or own and own.strip() in title]


def _nothing(root: Path) -> str:
    """What stood before the first commit of all: a tree without files."""
    return (_provenance.git_bytes(root, "hash-object", "-t", "tree", "-w", "--stdin", data=b"") or b"").decode().strip()


def owed(root: Path, word: Mapping[str, Any], ended: float | None = None) -> list[dict[str, Any]]:
    """What commits took in since a run wrote down which files it owes a `word`, by whose work each is. That says what the run was
    going to call its next commit, too: where it was cut off, `ended` is as in `made`. Nothing where what stood here then is no
    part of this branch, such as on another one."""
    files, at = word["files"], word["at"]
    if not files or at and not _provenance.is_ancestor(root, at, "HEAD"):
        return []
    return [{"project": project, "unit": unit, "doubt": doubt, **commit, "files": {
                name: steps for name, steps in commit["files"].items() if files.get(name) == [project, unit, doubt]}}
            for commit in made(root, at, ended, word["title"])
            for project, unit, doubt in dict.fromkeys((*files[name],) for name in commit["files"] if name in files)]


def without(rows: Iterable[Mapping[str, Any]], key: tuple[str, str | None], names: Collection[str]) -> list[dict[str, Any]]:
    """These commits, but for files that need no word any more in those of one unit, which `key` names with its project."""
    kept = ({**row, "files": {name: steps for name, steps in row["files"].items()
                              if name not in names or (row["project"], row["unit"]) != key}} for row in rows)
    return [row for row in kept if row["files"]]


def strike(root: Path, rows: Iterable[Mapping[str, Any]], key: tuple[str, str | None], stood: Mapping[str, Any],
           names: Collection[str]) -> list[dict[str, Any]]:
    """These commits without what the last check of one unit passed with, as far as it tells that of these files: all that they had
    made of one by then, or until it was like that again. What is left of a file begins with what the check found, which no
    commit may have."""
    then, now, at = *(_tree.contents(root, tree, names) for tree in (stood["tree"], "HEAD")), stood["at"]
    # Where the commit that the check ran on is gone, as once the user has changed its title, nobody can tell which came before it.
    later = {row["commit"] for row in (made(root, at) if at and _provenance.commit_id(root, at) else rows)}
    kept = [{**row, "files": {**row["files"]}} for row in rows]
    for name in names:
        found, steps = then.get(name), [row for row in kept if (row["project"], row["unit"]) == key and name in row["files"]]
        over = [now.get(name) == found or row["commit"] not in later or row["files"][name][1] == found for row in steps]
        while any(over):
            del steps[0]["files"][name], steps[0], over[0]
        if steps:
            steps[0]["files"][name] = [found, steps[0]["files"][name][1]]
    return [row for row in kept if row["files"]]


def unproven(root: Path, rows: Sequence[Mapping[str, Any]], project: Path) -> dict[tuple[str, str | None], dict[str, Any]]:
    """What this branch still has of such commits, by the project and the unit they were made for, if for one, but for units that
    are done: each commit with its files, the command that takes all of it back, if one can, and the one that shows it."""
    done = {key: bool(key[1]) and _units.done(root / key[0], key[1]) for key in dict.fromkeys((row["project"], row["unit"]) for row in rows)}
    rows = [row for row in rows if not done[row["project"], row["unit"]] and _provenance.is_ancestor(root, row["commit"], "HEAD")]
    if not rows:
        return {}
    files = _Files(root, rows, {project, *(root / row["project"] for row in rows)})
    found: dict[tuple[str, str | None], list[Mapping[str, Any]]] = {}
    for row in rows:
        if left := [name for name in row["files"] if row in files.left.get(name, ())]:
            found.setdefault((row["project"], row["unit"]), []).append({**row, "files": left})
    return {key: {"commits": [{"commit": row["commit"], "files": row["files"]} for row in left], **files.back(key, left)}
            for key, left in found.items()}


class _Files:
    """The files that some commits changed: how they stand here, and what sections were recorded with. `left` has those that
    nothing proves, each with the commits that made it so."""

    def __init__(self, root: Path, rows: Sequence[Mapping[str, Any]], projects: Iterable[Path]):
        names, recorded = {name for row in rows for name in row["files"]}, [pair for one in projects for pair in _units.hashed(root, one)]
        self.root, self.here = root, _tree.contents(root, "HEAD", names)
        self.recorded: dict[str, set[str | None]] = {}
        for name, saved in recorded:
            self.recorded.setdefault(name, set()).add(saved)
        names -= _units.unchanged(root, recorded, names)
        chains = {name: self._since([row for row in rows if name in row["files"]], name) for name in sorted(names)}
        self.left = {name: chain for name, chain in chains.items() if chain}

    def _since(self, rows: list[Mapping[str, Any]], name: str) -> list[Mapping[str, Any]]:
        """The commits to a file that still count: none before it was as a section was recorded with, and none that was taken
        back since. Where a check may have passed in between, that is so only if somebody else took them back."""
        left: list[Mapping[str, Any]] = []

        def stands(content: str | None) -> list[Mapping[str, Any]]:
            others = bool(left) and left[-1]["files"][name][1] != content
            back = next((number for number, row in enumerate(left) if row["files"][name][0] == content
                         and (others or not any(later["doubt"] for later in left[number:]))), len(left))
            return [] if self._proven(name, content) else left[:back]

        for row in rows:
            was, became = row["files"][name]
            left = [*stands(was), row]
            left = stands(became)
        return stands(self.here.get(name))

    def _proven(self, name: str, content: str | None) -> bool:
        """Whether a section was recorded with a file as a commit had it. Of a folder that was recorded as a whole, nobody can
        tell that here."""
        saved = self.recorded.get(name, set())
        if not (content and saved):
            return content in saved
        mode, blob = content.split()
        data = _provenance.git_bytes(self.root, "cat-file", "--filters", f"--path={name}", blob, check=False) if mode[:3] == "100" else None
        return data is not None and hashlib.sha256(data).hexdigest() in saved

    def back(self, key: tuple[str, str | None], rows: list[Mapping[str, Any]]) -> dict[str, str | None]:
        """How to take back what a unit's commits left. No command does that where it would take more along: what someone else has
        changed there since or put in the place, what is not committed yet or ignored by Git, or what a section was recorded with
        before it was changed again. Nor where proven code may need it, since nobody knows what its check ran on."""
        names = sorted({name for row in rows for name in row["files"]})
        show = ["git", "show", "-m", "--first-parent", *(row["commit"][:12] for row in rows)]  # Of a merge, Git shows no file otherwise.
        if len(names) > _tree.SHOWN:
            return {"take_back": None, "look": shlex.join(show)}
        before = {name: self.left[name][0]["files"][name][0] for name in names}
        theirs = self.here.keys() & {*names}
        whole = (not any(row["doubt"] for row in rows)
                 and all(self._alone(name, key) for name in names)
                 and all(place in theirs for name in names for place in _tree.standing(self.root, name))
                 # Git can know a file by two names that this disk takes for one: `Ä.md` and `ä.md`.
                 and not _tree.within(self.root, [*_tree.dirty(self.root, None), *(_tree.tracked(self.root, ["."]) - {*names})], names)
                 and all(self._proven(name, before[name]) for name in _tree.within(self.root, names, self.recorded)))
        source = next((row["since"] for row in rows if _tree.contents(self.root, row["since"], names)
                       == {name: was for name, was in before.items() if was}), None) if whole else None
        # From the top, whatever folder the shell is in. Where a folder took a file's place, or a file a folder's, its name stands for both.
        paths = [f":/{name}" if _PLAIN.fullmatch(name) else f":(top,literal){name}"
                 for name in names if not any(folder in names for folder in _undo_scan.folders_above(name))]
        back = shlex.join(["git", "restore", f"--source={source[:12]}", "--staged", "--worktree", "--", *paths]) if source else None
        since = source or rows[0]["since"]
        then = _tree.contents(self.root, since, names)
        look = show if any(then.get(name) == self.here.get(name) for name in names) else ["git", "diff", since[:12]]  # No diff has those.
        return {"take_back": back, "look": shlex.join([*look, "--", *paths])}

    def _alone(self, name: str, key: tuple[str, str | None]) -> bool:
        """Whether a file is what the commits of this one unit made of it, step by step."""
        steps = [row["files"][name] for row in self.left[name]]
        return ({(row["project"], row["unit"]) for row in self.left[name]} == {key}
                and [became for _, became in steps] == [*(was for was, _ in steps[1:]), self.here.get(name)])


def listed(commits: Iterable[Mapping[str, Any]]) -> str:
    return _wording.some([f"{row['commit'][:10]} ({_wording.some(row['files'], 3)})" for row in commits])


def notes(root: Path, rows: Sequence[Mapping[str, Any]], project: Path, unit: str | None, *, commits: bool) -> Iterator[str]:
    """What a session on one unit has to know of them. One that cannot commit, since its sandbox closes Git's folder, can take
    nothing back by a command either."""
    here = project.relative_to(root).as_posix()
    for (place, name), left in unproven(root, rows, project).items():
        back = left["take_back"] if commits else None
        if name and (place, name) == (here, unit):
            yield (f"Sessions before this one committed work on this unit that nothing proves yet: {listed(left['commits'])}. Go on from it, "
                   + (f"or take it back: {back}" if back else f"or take back by hand what is wrong. To see it: {left['look']}"))
        else:
            whose = (f"{name}{'' if place == here else f' of {place}'} is not done, and this branch has work on it that nothing proves"
                     if name else "A session on the records of a project left work on this branch that nothing proves")
            yield (f"{whose}: {listed(left['commits'])}. Where that breaks a check of yours, take " + (
                       f"it back, commit that by itself, and say so in your last message: {back}" if back else
                       f"back by hand what breaks it, and say so in your last message. To see it: {left['look']}"))
