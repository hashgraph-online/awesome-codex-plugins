"""What Git makes of two sides by itself, and all that its merge stops over: the one judgement that every command asks for.

`git merge-tree` merges as `git merge` does and writes no file. What Git cannot settle it leaves unmerged, but for one thing: where a folder moved,
it can stop over files that it leaves at their old place, and then nothing but its words tells of them.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
import functools
from pathlib import Path
import re

from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from . import merge_case as _merge_case
from .merge_case import Case, Git

LINELESS = "Both sides changed it, and it has no lines to merge, so only one version can stay."
FAILS = "Git itself fails at that: its merge breaks off halfway."
PASSES = "Git calls it settled all the same, though the result can lack one side's work or hold conflict markers."
STAY, HELPS = ("-c", "merge.directoryRenames=false"), ", unless each file stays where it is when its folder moves."
PLAIN, EXECUTABLE, LINK, NESTED, NOTHING = "100644", "100755", "120000", "160000", "000000"  # The modes of a file, a nested repository and no file at all.
UNMERGED = "Git leaves it unmerged."
LINES, BINARY = "CONFLICT (contents)", "CONFLICT (binary)"
# What Git stops over without an unmerged file, each time with files that it leaves at the old place of a folder that moved: the folder went two ways, a
# file stands where another one would go, or two would get one name.
SPLIT = "CONFLICT(directory rename unclear split)"
MOVED = {SPLIT, "CONFLICT (file in way of directory rename)", "CONFLICT(directory rename collision)"}
SUGGESTED, FOLLOWED = "CONFLICT (directory rename suggested)", "Path updated due to directory rename"
# What it can tell of and then go on as if nothing were left to settle.
PASSED = {BINARY, "CONFLICT (rename involved in collision)", SUGGESTED}
IN_THE_WAY = "CONFLICT (file/directory)"
DECIDING = r"^(core\.attributesfile|(diff|merge)\.(algorithm|conflictstyle|default|directoryrenames|renamelimit|renames|renormalize))$"


@dataclass(frozen=True)
class Stop:
    """One thing that a merge stops over, or should: the names that Git gives it, and Git's words, if nothing else tells of them."""
    names: tuple[str, ...]
    text: str
    lines: bool = False  # Two versions of a text, which conflict markers show.
    stays: tuple[str, ...] | None = None  # Where no unmerged file shows it: the files that Git left at their old place, or that it calls settled.
    passed: bool = False  # Git calls it settled.
    why: str = ""  # What Git itself gets wrong there.

    @property
    def said(self) -> str:
        return f"{self.text} {self.why}".strip()


@dataclass(frozen=True)
class Trial:
    """What Git makes of both sides by itself: a tree, the files that stay unmerged, as the merge calls them and as the tree does, and each thing that
    it stops over. Without a tree, this Git is too old to say."""
    git: Git
    command: tuple[str, ...] = ()
    tree: str | None = None
    unmerged: Mapping[str, str] = field(default_factory=dict)
    stops: tuple[Stop, ...] = ()
    fails: Stop | None = None  # What Git's own merge breaks off at or passes over. If something helps, the rest is what it makes with what it `needs`.
    needs: tuple[str, ...] = ()  # What Git has to be told so that this merge comes out right.
    left: tuple[Stop, ...] = ()  # What stays at its old place, and Git says nothing of it, once Git is told to move no file after its folder.

    def over(self, unmerged: Collection[str] | None = None) -> list[str]:
        """The names of all that it stops over: files, a folder whose files went two ways, or "." where Git names nothing. `unmerged` is what still is in an
        open merge, which got past what Git fails at."""
        left = [*(self.fails.names if self.fails else ()), *self.unmerged] if unmerged is None else unmerged
        names = dict.fromkeys([*left, *(name for stop in self.stops if stop.stays is not None for name in stop.names)])
        return [name for name in names if name != "."] or [*names]

    @functools.cached_property
    def _whole(self) -> str:
        """The tree with both blocks of each clash whole. Git's usual view moves a last line that both share, such as a closing brace, below its markers,
        where it looks like one that both blocks can use. It is only a view: Git may stop over more with it."""
        return self.git.run("-c", "merge.conflictStyle=diff3", *self.command, fetch=True).stdout.decode("utf-8", "replace").partition("\0")[0]

    def read(self, names: Iterable[str]) -> dict[str, list[str]]:
        """The lines of files as the merge leaves them, with both versions of each clash."""
        named = {self.unmerged.get(name, name): name for name in names} if self.tree else {}
        return {named[path]: lines for path, lines in self.git.read(self._whole, named).items()} if named else {}


def run(git: Git, case: Case, there: Collection[str] = ()) -> Trial:
    """Merge both sides without touching a file. `there` is what an open merge left unmerged, by the names that Git gave it."""
    trial = _tried(git, case, there)
    if fails := trial.fails:
        other = _tried(git, case, there, STAY)
        if other.tree and not other.fails:
            stand = {*git.names("ls-tree", "-r", "--full-tree", "--name-only", "-z", other.tree)}
            left = [stop for stop in trial.left if not stand.isdisjoint(stop.stays or ())]
            same = next((stop for stop in left if stop.text == fails.text), fails)
            fails = replace(same, names=fails.names, why=fails.why.removesuffix(".") + HELPS)
            return replace(other, fails=fails, stops=(*(fails if stop is same else stop for stop in left), *other.stops))
        if case.planned and not trial.tree:
            raise ValueError(f"Git could not try the merge: {fails.said}")
    return trial


def _tried(git: Git, case: Case, there: Collection[str], needs: tuple[str, ...] = ()) -> Trial:
    """What comes of one try, and what is wrong with it."""
    # Asked to say more, Git would add what it met while it joined the points where the sides part. And a merge goes by the attributes that were there
    # when it began, not by those that came in with it.
    command = (*needs, *(() if case.planned else ("-c", f"attr.tree={case.sides[0][1]}")), "-c", "merge.verbosity=2", "merge-tree", "--write-tree",
               "--messages", "-z", *_algorithm(git), *([f"--merge-base={case.start}"] if case.picked else []),
               *(["--allow-unrelated-histories"] if case.unrelated else []), *(commit for _, commit in case.sides))
    ran, again = git.run(*command, fetch=True), f"Run `git merge --no-commit --no-ff {case.sides[1][0]}`, then this again."
    if ran.returncode not in (0, 1):
        error = _integrity._stderr(ran)[:300]
        if ran.returncode not in (128, 129):  # Neither an error that it knows nor a wrong use of it: it broke off, as its merge will.
            return Trial(git, fails=Stop((".",), error, stays=(), why=FAILS))
        if case.planned:
            raise ValueError("Git could not try the merge" + (f", which needs Git 2.38. {again}" if "usage:" in error else f": {error}"))
        return Trial(git)  # The finished files can be checked all the same.
    tree, *rest = ran.stdout.decode("utf-8", "replace").split("\0")
    end, modes = rest.index(""), {}
    for entry in rest[:end]:
        what, _, path = entry.partition("\t")
        modes.setdefault(path, {})[what[-1]] = what[:6]  # 1 is where the sides part, 2 is ours, 3 is theirs.
    said = [*_records(case, there, rest[end + 1:])]
    if not (ran.returncode or said):
        return Trial(git, command, tree, needs=needs)
    held = {path: what.split()[2] for what, _, path in (entry.partition("\t") for entry in git.names("ls-tree", "-r", "--full-tree", "-z", tree))}
    (stops, left), fails = _stops(case, held, modes, there, said), None
    if ran.returncode and not stops and case.planned:
        raise ValueError(f"Git would stop this merge, and doesn't say over what. {again}")
    # A trial goes on where the merge itself breaks off: at a file that it moves after a folder, and then has no version of, or no place for.
    lost = [_called(case, there, path) for path in (
        *(path for path, sides in modes.items() if NOTHING in sides.values() or path not in held and sides.keys() != {"1"}),
        *(path for path, blob in held.items() if not blob.strip("0")))]
    if lost:
        told = next((stop for stop in (*stops, *left) if not {*stop.names}.isdisjoint(lost)), Stop((), ""))
        fails = replace(told, names=(*dict.fromkeys([*lost, *told.names]),), stays=(), why=FAILS)
    elif stops and not ran.returncode:
        fails = stops[0]
    return Trial(git, command, tree, {_called(case, there, path): path for path in modes}, tuple(stops), fails, needs, tuple(left))


def _algorithm(git: Git) -> list[str]:
    """How `git merge` compares files since 2.47, which a trial does only when it is told to."""
    named = git.config.get("diff.algorithm")
    version = re.search(r"(\d+)\.(\d+)", git.ask("version")) if named else None
    return [f"--strategy-option=diff-algorithm={named}"] if version and (int(version[1]), int(version[2])) >= (2, 47) else []


def _apart(case: Case, name: str) -> tuple[str, int] | None:
    """A file that a trial moves out of the way goes by `x~` and the commit of its side: its own name, and which side that is."""
    stem, _, label = name.rpartition("~")
    return next(((stem, side) for side, (_, commit) in enumerate(case.sides) if stem and label == commit.replace("/", "_")), None)


def _called(case: Case, there: Collection[str], name: str) -> str:
    """How the merge itself calls a file that it moves out of the way: `x~HEAD`, or `x~` and what comes in."""
    if (moved := _apart(case, name)) is None:
        return name
    (stem, side), mine = moved, f"{moved[0]}~HEAD"
    usual = f"{stem}~{case.sides[1][0].replace('/', '_')}" if side else mine
    known = [other for other in there if other.startswith(f"{stem}~") and other.startswith(mine) != bool(side)]
    return usual if usual in known or not known else known[0]


def _renamed(text: str, names: dict[str, str]) -> str:
    """Words with other names in them, each put in once, because a file's name can hold that of a commit."""
    return re.sub("|".join(map(re.escape, names)), lambda was: names[was[0]], text)


def _records(case: Case, there: Collection[str], parts: list[str]) -> Iterator[tuple[list[str], list[str], str, str]]:
    """Each clash that Git tells of, and each file that it moved after its folder: the files it is about, how the merge calls them, its kind, and Git's
    words with those names and each side's."""
    rest = iter(parts)
    while (count := next(rest, "")).isdigit():  # An older Git ends with advice about nested repositories.
        paths, kind, text = [next(rest) for _ in range(int(count))], next(rest), " ".join(next(rest).split())
        if kind.startswith(("CONFLICT", FOLLOWED)):
            names = [_called(case, there, path) for path in paths]
            yield paths, names, kind, _renamed(text, {commit: name for name, commit in case.sides} | dict(zip(paths, names)))


def _stops(case: Case, held: Iterable[str], modes: dict[str, dict[str, str]], there: Collection[str],
           said: list[tuple[list[str], list[str], str, str]]) -> tuple[list[Stop], list[Stop]]:
    """Everything that Git stops over, whole files first, with each file as the merge calls it and each side by its name; and what would stay at its old
    place if no file went after its folder. `held` are the files of the tree that it makes, `modes` those that it leaves unmerged with the mode of each
    version, and `said` what it tells of."""
    stops: list[Stop] = []
    left: list[Stop] = []
    versions: dict[str, Stop] = {}  # Two versions of one file, of which Git may say more in another sentence.
    away = {moved[0]: path for path in modes if (moved := _apart(case, path))}
    for paths, called, kind, text in said:
        if kind != SPLIT:  # Git may move a file out of the way after it spoke of it.
            paths = [path if path in modes else away.get(path, path) for path in paths]
        sides = modes.get(paths[0], {})
        if kind == IN_THE_WAY and not sides:
            continue  # The file goes for good, so the folder can have its name.
        now = [_called(case, there, path) for path in paths]
        names = tuple(dict.fromkeys(now + called + [stem for stem, path in away.items() if path in paths]))
        if kind == LINES:
            lines = {LINK, NESTED}.isdisjoint(sides.values())
            versions[names[0]] = Stop(names, text if lines else LINELESS, lines=lines)
            if "1" not in sides and {*sides.values()} == {PLAIN, EXECUTABLE}:  # No marker shows that.
                stops.append(Stop(names, f"Both sides added it, and only {case.sides[sides['3'] == EXECUTABLE][0]} made it executable."))
            continue
        if unsaid := [name for name in names[1:] if name not in text]:
            text += f" See also {' and '.join(unsaid)}."
        if kind in MOVED | {SUGGESTED, FOLLOWED}:
            old = (name for name in held if name.startswith(f"{paths[0]}/")) if kind == SPLIT else dict.fromkeys(now[1:] + called[1:])
            left.append(Stop(names, text, stays=tuple(old)))
            if kind == FOLLOWED:
                continue  # It is where it belongs.
        aside = kind in MOVED or modes.keys().isdisjoint(paths)
        passed = aside and kind in PASSED
        stays = None if not aside else names if passed else left[-1].stays if kind in MOVED else names[1:]
        stops.append(Stop(names, LINELESS if kind == BINARY else text, stays=stays, passed=passed, why=PASSES if passed else ""))
    # Git says nothing of the lines that clash in a file which each side gave another name.
    rest = {name: Stop((name,), UNMERGED, lines=True) for path in modes if (name := _called(case, there, path)) not in versions}
    told = {name for stop in stops for name in stop.names}
    return [*stops, *(replace(stop, text="") if name in told else stop for name, stop in (versions | rest).items() if stop.lines or name not in told)], left


# Merging one commit into a checkout

class Untrusted(ValueError):
    """Git can't be trusted with a merge, and nothing helps. It is about these files."""

    def __init__(self, said: str, names: list[str]) -> None:
        super().__init__(f"Git can't be trusted with that merge: {said} Merge it by hand.")
        self.names = names


def ahead(root: Path, commit: str, name: str) -> list[str]:
    """What Git would stop over if it merged a commit into the one checked out here: files, or a folder whose files went two ways. ValueError where this
    Git can't say."""
    with _merge_case.opened(root) as git:
        return run(git, Case("", (("HEAD", "HEAD"), (name, commit)), planned=True)).over()


def needs(root: Path, commit: str, env: Mapping[str, str] | None = None) -> tuple[tuple[str, ...], list[str]]:
    """What `git merge` has to be told so that it comes out right when a commit comes into the one checked out here; and what has to be settled if it
    then leaves files at the old place of a folder that moved, because it says nothing of them. ValueError where that can't be known, or nothing helps."""
    with _merge_case.opened(root, env) as git:
        trial = run(git, Case("", (("HEAD", "HEAD"), (commit, commit))))
    if trial.fails and (not trial.needs or "." in trial.fails.names):  # Without a word from Git, nobody knows which files it would leave behind.
        raise Untrusted(trial.fails.said, trial.over())
    return trial.needs, trial.over(trial.unmerged) if trial.needs and trial.over(()) else []


def stopped(root: Path, commit: str, env: Mapping[str, str] | None = None) -> list[str]:
    """What the open merge of a commit into a checkout stopped over: what is still unmerged, and what no unmerged file shows, if this Git can say."""
    with _merge_case.opened(root, env) as git:
        unmerged = git.names("diff", "--name-only", "--diff-filter=U", "-z")
        return run(git, Case("", (("HEAD", "HEAD"), (commit, commit))), unmerged).over(unmerged)


def by_hand(root: Path, merge: str) -> bool:
    """Whether somebody had a hand in a merge, which is not what Git makes of its two sides by itself then. One before 2.38 can't say, so it may be."""
    with _merge_case.opened(root) as git:
        trial = run(git, Case("", (("", f"{merge}^1"), ("", f"{merge}^2"))))
        return not trial.tree or bool(trial.over(trial.unmerged)) or trial.tree != git.ask("rev-parse", f"{merge}^{{tree}}")


def settings(root: Path) -> dict[str, str]:
    """What people set for a repository that decides where its merges stop, as the environment for a copy that knows none of it."""
    found = [entry.partition("\n") for entry in (_provenance.git(root, "config", "--null", "--get-regexp", DECIDING, check=False) or "").split("\0") if entry]
    # A file's path may start at the repository, which isn't where the copy is.
    entries = [(name, (root / value).as_posix() if name == "core.attributesfile" and value[:1] not in ("", "~", "%") else value if equals else "true")
               for name, equals, value in found]
    return {"GIT_CONFIG_COUNT": str(len(entries)), **{
        f"GIT_CONFIG_{what}_{at}": word for at, entry in enumerate(entries) for what, word in zip(("KEY", "VALUE"), entry)}}


def untried(git: Git) -> str:
    """The setting that has `git merge` go about it here in a way that a trial doesn't follow: with another strategy, or with options for one."""
    options = {name: value for name, value in git.config.items() if name.endswith(".mergeoptions") and re.search(r"(?:^|\s)(?:-[sX]|--strategy)", value)}
    here = f"branch.{git.ask('symbolic-ref', '--short', '-q', 'HEAD')}.mergeoptions" if options else ""
    usual = git.config.get("pull.twohead", "ort")
    return f"{here} = {options[here]}" if here in options else f"pull.twohead = {usual}" if usual not in ("ort", "recursive") else ""
