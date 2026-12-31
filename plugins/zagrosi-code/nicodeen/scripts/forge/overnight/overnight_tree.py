"""Keep a run that nobody watches on its own branch: what a session left there, and what was never its to change."""
from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
import os
from pathlib import Path, PurePosixPath
import time
from typing import Any

from ..changes import provenance as _provenance
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from ..core.throwaway import ThrowawayFolder
from ..guard import guard_config as _guard_config
from ..implement import usage as _usage
from ..project import architecture as _architecture
from ..project import handover as _handover
from ..project import projects as _projects
from ..project import questions as _questions
from ..undo import undo_pick as _undo_pick
from ..undo import undo_plan as _undo_plan
from ..undo import undo_save as _undo_save
from ..undo import undo_scan as _undo_scan
from ..undo import undo_store as _undo_store

PATHS = 100  # Per Git command, which every system takes however long they are.
SHOWN = 20  # In a command for a person or an agent, which can name others the same way.
WAIT = 3  # Seconds that a Git command of someone else may take before its lock looks left behind.
RECORDS = PurePosixPath(_questions.FOLDER).parts[0]
SHARED = ("main", "master", "trunk", "develop", "development", "production")
HOOKS = (".claude/settings.json", ".claude/settings.local.json")  # What these name runs in the next session, outside every rule.


def tip(root: Path) -> tuple[str | None, str | None]:
    """The branch checked out here, and its last commit."""
    return _handover._branch(root), _provenance.commit_id(root, "HEAD")


def locked(root: Path) -> Path | None:
    """The lock that a Git command takes to write its index, where it stays for longer than most commands do."""
    lock = root / str(_provenance.git(root, "rev-parse", "--git-path", "index.lock")).removesuffix("\n")
    until = time.monotonic() + WAIT
    while lock.exists():
        if time.monotonic() > until:
            return lock
        time.sleep(.1)
    return None


def shared(root: Path, branch: str) -> bool:
    """Whether this branch is the project itself to others, by its name or since there is no other here."""
    head = _provenance.git(root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD", check=False)
    return (branch in SHARED or (head or "").strip() == f"refs/remotes/origin/{branch}"
            or str(_provenance.git(root, "for-each-ref", "--format=%(refname)", "refs/heads")).split() == [f"refs/heads/{branch}"])


def unable(root: Path) -> str | None:
    """Why Git could add no commit here, such as a missing name or a key that does not sign. It makes one that nothing
    points at to see that."""
    if not (tree := _provenance.git(root, "rev-parse", "--verify", "-q", "HEAD^{tree}", check=False)):
        return None  # The first commit will show it.
    try:
        _provenance.git(root, "commit-tree", *(["-S"] if signed(root) else []), "-p", "HEAD", "-m", "Can Git commit here?", tree.strip())
    except ValueError as exc:
        return str(exc)
    return None


def signed(root: Path) -> bool:
    return (_provenance.git(root, "config", "--type=bool", "commit.gpgsign", check=False) or "").strip() == "true"


def own(root: Path, project: Path) -> list[str]:
    """Where a project keeps its brief, plans and records. Whatever else its folder holds is code, or the user's. A plan on its
    own has its folder for itself."""
    if not _questions.Place(project).project:
        return [name] if (name := _undo_pick.inside(root, project, root)) else []
    manifest = _projects.read_manifest(project, [])
    mine = [*(project / unit for unit in manifest.splits), project / RECORDS, project / _architecture.RECORD, manifest.path]
    return [name for path in (*mine, manifest.source) if path and (name := _undo_pick.inside(root, path, root))]


def settings(root: Path) -> list[str]:
    """The files that say what an agent may do here. No unit's work changes them."""
    return [_usage.CONFIG, Path(_guard_config.config_path(root)).relative_to(root).as_posix(), *HOOKS]


def within(root: Path, names: Iterable[str], paths: Iterable[str]) -> set[str]:
    """Which of these names are one of the paths or lie in it, as this disk tells names apart: most of those on a Mac take
    letter case and accents that are spelled otherwise for the same."""
    same = _undo_store.fold_name if os.path.lexists(root / ".GIT") else str
    places = {same(path.rstrip("/")) for path in paths}
    return {name for name in names if not places.isdisjoint(map(same, _undo_scan.lineage(name)))}


def dirty(root: Path, project: Path | None, never: Iterable[str] = ()) -> list[str]:
    """Every file that differs from the last commit, but for those of a project given here and those `never` to be committed.
    Another repository in here ends with a slash."""
    names = _handover._changed(root)
    out = within(root, names, [*(own(root, project) if project else ()), *never])
    return [name for name in names if name not in out]


def committed(root: Path, since: str | None, names: Collection[str]) -> set[str]:
    """Which of these files the commits after one changed: all of them, where that commit is gone."""
    if not since or not _provenance.commit_id(root, since):
        return {*names}
    return {*_literally(root, names, "diff", "--name-only", "-z", "--no-renames", since, "HEAD").split("\0")} - {""}


def contents(root: Path, commit: str, names: Collection[str]) -> dict[str, str]:
    """The files that a commit has at these paths, each with its mode and its blob, which are the same where it is."""
    rows = (row.partition("\t") for row in _literally(root, names, "ls-tree", "-r", "-z", "--full-tree", commit).split("\0") if row)
    return {name: " ".join(facts.split()[::2]) for facts, _, name in rows}


def tracked(root: Path, names: Collection[str]) -> set[str]:
    """The files that Git's index has at these paths and in them."""
    return {*_literally(root, names, "ls-files", "-z").split("\0")} - {""}


def ignored(root: Path, names: Collection[str]) -> set[str]:
    """The files at these paths, and in them, that Git ignores."""
    return {*_literally(root, names, "ls-files", "-z", "--others", "--ignored", "--exclude-standard").split("\0")} - {""}


def exposed(root: Path, names: Collection[str]) -> dict[str, bool]:
    """Which files under these paths, all of which Git ignored once, it does not ignore now, and whether someone has committed
    each of them."""
    known = tracked(root, [name.rstrip("/") for name in names])
    return {name: name in known for name in sorted(known | within(root, _handover._changed(root), names))}


def marks(root: Path, names: Iterable[str]) -> dict[str, str]:
    """What stands at each path, so that a later look can tell whether anyone changed it."""
    return {name: _handover._mark(root / name, quick=False) for name in names}


def noted(root: Path, names: Iterable[str]) -> str:
    """The last commit with these files as they stand here now: a tree that no commit has, which Git keeps for two weeks."""
    with ThrowawayFolder() as folder:
        def git(*args: str, about: Iterable[str] = ()) -> str:
            return _undo_store.run_git(root, *args, data=_undo_store.join_names(about), env={"GIT_INDEX_FILE": f"{folder}/index"}).decode()

        mine = {name for name in names if not name.endswith("/")}  # The others are repositories that Git does not know here.
        # A folder that took a file's place is none of its content, but one that is a repository is what Git knows of it.
        there = {name for name in mine if _undo_scan.stands(root, name) and (_there(root / name) or os.path.lexists(root / name / ".git"))}
        git("read-tree", "HEAD")
        for change, about in (("--force-remove",), mine - there), (("--add", "--replace"), there):
            if about:
                git("update-index", *change, "-z", "--stdin", about=about)
        return git("write-tree", "--missing-ok").strip()  # A clone can leave out what this checkout never needed.


def kept(root: Path, tree: str) -> bool:
    """Whether Git still has a tree that no commit has."""
    return _provenance.git(root, "cat-file", "-e", tree, check=False) is not None


def differing(root: Path, tree: str, other: str) -> set[str]:
    return {*str(_provenance.git(root, "diff-tree", "-r", "-z", "--name-only", "--no-renames", tree, other)).split("\0")} - {""}


def _there(path: Path) -> bool:
    """Whether a file or a link is at a path itself. Behind a link that leads to itself is nothing."""
    return os.path.lexists(path) and (_storage.linked(path) or not path.is_dir())


def standing(root: Path, name: str) -> list[str]:
    """Every file or link on the disk that is at a path or where a folder above it would be, or else in a folder there. A disk
    that takes two spellings of a name for one has the file at both."""
    return ([place for place in _undo_scan.lineage(name) if _there(root / place)]
            or [found.relative_to(root).as_posix() for found in (root / name).rglob("*") if _there(found)])


def later(path: Path, moment: float) -> bool:
    """Whether a file was written, moved or marked after this time, or something came to a folder or left it."""
    found = path.lstat()
    return max(found.st_mtime, found.st_ctime) > moment


def may_have_changed(root: Path, name: str, moment: float) -> bool:
    """Whether a file may have changed, come here or gone after this time. Only the folders above it tell that it was deleted, or
    moved here with one of them. They look the same once anything else in them came or went, so then nobody can tell."""
    places = [place for place in (root / part for part in _undo_scan.lineage(name)) if os.path.lexists(place)]
    # Windows does not say when a folder was moved, only that something came to the one above it.
    return any(later(place, moment) for place in (places if places and os.name != "nt" else [*places, root]))


def commit(root: Path, message: str, project: Path | None = None, also: Iterable[str] | None = None,
           never: Iterable[str] = ()) -> str | None:
    """Commit every change that Git does not ignore, or only what is a project's own or `also` named, but nothing of what is
    `never` to be committed. Returns why not, such as what a hook said. Another repository in here stays out of it: Git
    would keep its name, and none of its files."""
    locked(root)  # Another Git command may be about to end.
    part = project is not None or also is not None
    try:
        dropped = _dropped(root)
        if part:
            _provenance.git(root, "reset", "--quiet")  # What a session had staged of the rest is not for this commit.
        names = {*dropped, *(name for name in _handover._changed(root) if not name.endswith("/"))}
        if out := within(root, names, never) | _foreign(root, names):
            _literally(root, out, "reset", "--quiet", "HEAD")
        only = (within(root, names, [*(own(root, project) if project else ()), *(also or ())]) if part else names) - out
        try:
            _commit(root, message, sorted(only), dropped)
        finally:
            _literally(root, dropped - only - out, "rm", "--quiet", "--cached", "--ignore-unmatch")
    except ValueError as exc:
        return str(exc)
    return None


def _dropped(root: Path) -> set[str]:
    """The files that someone took out of Git though they stand here, since Git ignores them now."""
    gone = str(_provenance.git(root, "diff", "--cached", "--name-only", "-z", "--no-renames", "--diff-filter=D")).split("\0")
    return ignored(root, [name for name in gone if name and _undo_scan.stands(root, name)])


def _commit(root: Path, message: str, names: list[str], dropped: Collection[str]) -> None:
    for again in (False, True):
        there = [name for name in names if name not in dropped and _undo_scan.stands(root, name)]
        _literally(root, there, "add", "--all")
        _literally(root, sorted({*names} - {*there}), "rm", "--quiet", "--cached", "--ignore-unmatch")  # Even where that is staged.
        if _provenance.git(root, "diff", "--cached", "--quiet", check=False) is not None:
            return
        try:
            _provenance.git(root, "commit", "--quiet", "--message", message, timeout=1800)
            return
        except ValueError:  # A hook that formats what it is given refuses that once, and takes what it made of it.
            if again or not _literally(root, names, "diff", "--name-only"):
                raise


def _foreign(root: Path, names: Iterable[str]) -> set[str]:
    """Which of these are repositories of their own that someone staged, and that the last commit does not know."""
    folders = {name for name in names if (root / name).is_dir() and not (root / name).is_symlink()}
    return folders - contents(root, "HEAD", folders).keys()


def _literally(root: Path, names: Collection[str], *args: str) -> str:
    """What Git says about these paths, none of them taken for a pattern."""
    listed = list(names)
    return "".join(str(_provenance.git(root, "--literal-pathspecs", *args, "--", *listed[start:start + PATHS]))
                   for start in range(0, len(listed), PATHS))


def saved(root: Path, label: str, names: Mapping[str, str | None]) -> dict[str, Any] | None:
    """Have `undo` keep these files, so that `clear` can take them out of the way. Each comes with the tree that it is then put back
    from, or None for the last commit: `undo` tells by that whether anyone changed it since. None where it can keep none of them."""
    if not names:
        return None
    state, facts, _ = _undo_save.save(root, "aside", label, aside=names)
    return {"state": state["id"], "files": sorted(facts["aside"])} if facts["aside"] else None


def clear(root: Path, names: Collection[str], tree: str = "HEAD") -> None:
    """Put these files back as the last commit or another tree has them. What is not in it goes first: a folder can stand where a
    file was, or a file or a link where a folder was, which then comes back with all its files. Where more than these files stands in
    the place, that stays, since Git would take away what it ignores there too."""
    _literally(root, names, "reset", "--quiet", "HEAD")
    known, mine = contents(root, tree, names), {*names}
    for path in (root / name for name in names if name not in known):
        if _there(path):  # By now a folder can stand where a staged file was, or a file or a link where its folder was.
            path.unlink()
        for folder in path.parents:
            if folder == root or folder.is_dir() and any(folder.iterdir()):
                break
            if folder.is_dir():
                folder.rmdir()
    _literally(root, [name for name in known if all(place == name and name in mine for place in standing(root, name))],
               "checkout", "--quiet", tree)


def ways_back(root: Path, asides: Sequence[Mapping[str, Any]]) -> list[tuple[Mapping[str, Any], dict[str, Any]]]:
    """What a unit had set aside and does not have back, newest first, each with how to get it. Of a file in several, the
    newest then counts: undo leaves alone what is no longer as the older one left it."""
    return [(aside, back) for aside in reversed(asides) if (back := bring_back(root, aside))["files"]]


def bring_back(root: Path, aside: Mapping[str, Any]) -> dict[str, Any]:
    """The files that are not back yet: the command for those that nobody has changed since, and the others, with the command
    that shows what the first of them were: putting them back whole would take away what was built since. No command where
    undo no longer has them."""
    if (kept := held(root, aside)) is None:
        return {"files": aside["files"], "command": None, "since": [], "look": None}
    left, changed = _undo_pick.set_aside(*kept)

    def said(*words: str) -> str:
        return _wording.shell_command(command("undo", words[0], str(aside["state"]), "--target-dir", str(root), *words[1:]))

    return {"files": sorted([*left, *changed]), "command": said("restore") if left else None, "since": changed,
            "look": said("show", "--diff", *(f"--path={name}" for name in changed[:SHOWN])) if changed else None}


def missing(root: Path, aside: Mapping[str, Any]) -> bool:
    """Whether undo has something of this that is not back yet."""
    return (kept := held(root, aside)) is not None and any(_undo_pick.set_aside(*kept))


def held(root: Path, aside: Mapping[str, Any]) -> tuple[_undo_store.Store, dict[str, Any]] | None:
    """Where undo keeps this, and in which state, which it drops once it is too old."""
    if (store := _undo_store.find_store(root)) is None:
        return None
    return next(((store, state) for state in _undo_save.read_states(store)["states"] if state["id"] == aside["state"]), None)


def lay_out(root: Path, aside: Mapping[str, Any], place: Path) -> list[str]:
    """Write what is set aside into a folder, each file under its own path, for a session whose sandbox closes Git's folder,
    where undo keeps it. Returns the files that this work had deleted."""
    kept = held(root, aside)
    assert kept is not None
    store, state = kept
    there = {store.same(name): name for name in _undo_plan.tree_entries(store, state["tree"])}
    with _undo_store.scratch_index(store) as index:
        store.git("read-tree", state["tree"], index=index)
        store.git("checkout-index", "--quiet", "--force", f"--prefix={place.as_posix()}/", "-z", "--stdin", index=index,
                  data=_undo_store.join_names(there[key] for name in aside["files"] if (key := store.same(name)) in there))
    return [name for name in aside["files"] if store.same(name) not in there]


class Kept:
    """What a session must leave as it was: the user's settings, the brief, and what they have or have not answered.
    `held` is plain data, so that a run that was killed can still tell what a session changed."""

    def __init__(self, project: Path, held: Mapping[str, Any]):
        self.project, self.held = project, held

    @classmethod
    def now(cls, root: Path, project: Path, unit: str | None = None) -> Kept:
        """What stands there now. A session on one unit leaves the list of all units alone, too."""
        manifest = _projects.read_manifest(project, [])
        files = [*(root / name for name in settings(root)), manifest.source, manifest.path if unit else None]
        return cls(project, {"files": {str(path): cls._content(path) for path in files if path}, "questions": _questions.load(project)})

    def paths(self) -> list[Path]:
        """The files that a session may not write to; the questions it asks go through the helper."""
        return [*map(Path, self.held["files"]), _questions.Place(self.project).folder]

    def names(self, root: Path) -> list[str]:
        """Those of them in the checkout, as Git names them."""
        return [path.relative_to(root).as_posix() for path in self.paths() if path.is_relative_to(root)]

    def put_back(self, aside: Path, levels: Mapping[str, str], ended: float | None = None, theirs: Collection[Path] = ()) -> list[str]:
        """Undo what changed of that while a session ran, and say what it was. The changed files go into the folder
        `aside`: the user may have edited one. `levels` is the policy that says which questions may be assumed. What was written
        after the session `ended`, where that was a while ago, is the user's and stays, and so is what they have committed since,
        which is `theirs`."""
        found = []
        for name, content in self.held["files"].items():
            path = Path(name)
            if (now := self._content(path)) != content and path not in theirs and not (
                    ended is not None and now is not None and later(path, ended)):
                if now is not None:
                    _storage.write_bytes(aside / path.name, now.encode("latin-1"))
                if content is None:
                    path.unlink()
                else:
                    _storage.write_bytes(path, content.encode("latin-1"))
                found.append(f"{path.name} changed: {aside / path.name} is that version" if now is not None else f"{path.name} was gone")
        return [*found, *self._questions_back(aside, levels, ended)]

    def _questions_back(self, aside: Path, levels: Mapping[str, str], ended: float | None) -> Iterator[str]:
        folder, before = _questions.Place(self.project).folder, self.held["questions"]
        theirs = {path for path in _storage.entries(folder, "*.json") if ended is not None and later(path, ended)}
        for path in _storage.entries(folder, "*.json"):
            if path in theirs:
                continue
            now, earlier = self._question(path), before.get(path.stem)
            if now is None and earlier is None:
                _storage.write_bytes(aside / path.name, path.read_bytes())
                path.unlink()
                yield f"{path.name} was no question that anyone could read: {aside / path.name} is that file"
            elif now and now["state"] != "open" and (
                    earlier is None and (now["state"] == "answered" or levels.get(now["topic"]) != "assume")):
                _questions.save(self.project, {**now, "state": "open", "answer": None})
                yield f"a session {now['state']} what only you can say about {path.stem}"
        for name, question in before.items():
            now = self._question(path := folder / f"{name}.json")
            if path not in theirs and (now is None or not _questions.only_added(question, now)):
                gone = not path.exists()
                _questions.save(self.project, question)
                yield f"the question {name} was {'gone' if gone else 'changed'}"

    @staticmethod
    def _content(path: Path) -> str | None:
        """A file's bytes in a form that JSON can hold."""
        return path.read_bytes().decode("latin-1") if path.is_file() else None

    @staticmethod
    def _question(path: Path) -> dict[str, Any] | None:
        try:
            question = _storage.load_json(path)
        except (OSError, ValueError):
            return None
        return question if _questions.sound(question, path.stem) else None
