"""Tell a branch's own change from what merges of the default branch brought in, also once that holds the branch's work.

The change is read from the files that the work began with, as the newest merged commit of the default branch has them, but without
each step of the branch's own work. What may be that work counts as such: commits of the default branch on the branch's own line, where
a rebase, a fast-forward or a push leaves them, and another branch that was merged here. Once the default branch has that too, it
counts no longer, unless it landed in one merge with the branch's own work, or began on that or, without newer commits of the default
branch, where that did.
"""

from __future__ import annotations

import functools
import os
import shutil
import subprocess
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

from ..core import git_files as _git_files
from ..core import wording as _wording
from . import diffs as _diffs

Parents = Mapping[str, list[str]]  # Commits since the work began, each before its parents.
Flag = dict[str, Any]
Known = tuple[str, str, str, int | None]
LOST = ("assertion-removed", "threshold-loosened")  # Flags that may be about a line that went.
WEAKER = {*LOST, "assertion-loosened", "test-deleted", "test-emptied"}  # Flags of no marker: one may become another where lines move.
# For commits that nobody sees, and so that a new file stays where it is when its folder moves.
SETTINGS = "[user]\n\tname = nicodeen\n\temail = nicodeen@example.invalid\n[merge]\n\tdirectoryRenames = false\n[core]\n\tattributesFile = /dev/null\n"


class Stretch(NamedTuple):
    """A part of the branch's own line up to a merge, and what came with that."""
    end: str  # The last commit before the merge.
    merged: list[str]
    updates: list[str]  # The newest commits of the default branch.
    newest: str | None  # The newest on its own line.
    runs: dict[str, list[str]]  # Each run of commits of the branch's own work, by its last: the parents of its first.


def _line(parents: Parents, commit: str | None) -> list[str]:
    """A commit and its first parents, the oldest first."""
    found = []
    while commit in parents:
        found.append(commit)
        commit = next(iter(parents[commit]), None)
    return found[::-1]


def _news(parents: Parents, commit: str, seen: set[str]) -> set[str]:
    """What a commit adds to those seen, which hold it from then on."""
    found, ahead = set(), [commit]
    while ahead:
        if (one := ahead.pop()) in parents and one not in seen:
            found.add(one)
            seen.add(one)
            ahead += parents[one]
    return found


def _before(parents: Parents, commits: Iterable[str]) -> set[str]:
    """The parents of these commits."""
    return {parent for one in commits for parent in parents[one]}


def _whose(parents: Parents, base: str, ours: list[str], theirs: list[str], recorded: set[str]) -> tuple[set[str], set[str]]:
    """The commits that are the branch's own by where they stand, and those of the default branch. Each of these brings the pull
    request that it merged, which is the branch's own if it holds or began on such work, also on that of one before it."""
    # A branch that was merged here counts as an agent's if it began where the work did and took in nothing of the default branch.
    lines = [_line(parents, one) for commit in ours for one in parents[commit][1:]]
    agents = [line for line in lines if line and parents[line[0]][:1] == [base] and _before(parents, line).isdisjoint(theirs)]
    own, upstream, seen = recorded.union(ours, *agents).difference(theirs), set(), set()
    for commit in theirs:
        rest = _news(parents, commit, seen) - {commit}
        if commit not in ours:
            upstream.add(commit)
            (own if commit in recorded or not own.isdisjoint(rest | _before(parents, rest)) else upstream).update(rest)
    return own.union(ours), upstream


def _stretches(target: Path, base: str, refs: list[str], names: Iterable[str]) -> list[Stretch]:
    """The branch's own line from `base` to its last merge, the oldest first. What was merged of the default branch holds nothing of
    what came after. Commits with one of the `names`, which may be short, are the branch's own."""
    listed = _git_files.git_text(target, "rev-list", "--topo-order", "--parents", "HEAD", *refs, f"^{base}", "--").splitlines()
    parents = {commit: before for commit, *before in map(str.split, listed)}
    head, *tips = _git_files.git_text(target, "rev-parse", "HEAD", *refs).split()
    ours, theirs = _line(parents, head), [commit for tip in tips for commit in _line(parents, tip)]
    recorded = {commit for commit in parents if commit.startswith(tuple(map(str.lower, names)))}
    own, upstream = _whose(parents, base, ours, theirs, recorded)
    found, seen = [], set()
    for commit in ours:
        came = _news(parents, commit, seen) - {commit}
        if len(parents[commit]) < 2:
            continue
        rest, news = came - upstream, came & upstream
        if commit in recorded or not own.isdisjoint(rest | _before(parents, rest)):
            own |= rest  # So is what a later merge brings that began on this.
        updates, mine, runs = news - _before(parents, news), came & (own | recorded), {}
        for one in reversed(parents):
            if one in mine:
                before, *merged = parents[one] or [None]
                runs[one] = runs.pop(before) if before in runs and not merged else parents[one]
        before, *merged = parents[commit]
        found.append(Stretch(before, merged, [one for one in parents if one in updates],
                             next((one for one in parents if one in news.intersection(theirs)), None), runs))
    return found


def _apart(target: Path, env: Mapping[str, str]) -> dict[str, str]:
    """The environment of an empty repository over the objects that `env` names. Merges there go by no setting of the project or
    its user, which could have a program merge a file in the checkout."""
    home = Path(env["GIT_OBJECT_DIRECTORY"], "apart")
    hashing, _, shallow = _git_files.git_text(target, "rev-parse", "--show-object-format", "--git-path", "shallow").partition("\n")
    alone = {**{name: value for name, value in env.items() if not name.startswith("GIT_")},
             "GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
             **{name: env[name] for name in ("GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")}}
    _git_files.git_text(target, "init", "--bare", "--quiet", "--template=", f"--object-format={hashing}", str(home), env=alone)
    with open(home / "config", "a", encoding="utf-8") as config:
        config.write(SETTINGS)
    if (target / shallow).is_file():
        shutil.copy(target / shallow, home / "shallow")
    return {**alone, "GIT_DIR": str(home)}


def _commit(target: Path, apart: Mapping[str, str], tree: str, *parents: str) -> str:
    return _git_files.git_text(target, "commit-tree", tree, *(part for parent in parents for part in ("-p", parent)), "-m", "start", env=apart)


def _nothing(target: Path, apart: Mapping[str, str]) -> str:
    """A commit without files."""
    return _commit(target, apart, _git_files.git_text(target, "mktree", env=apart, data=b""))


def _joined(target: Path, apart: Mapping[str, str], ours: str, theirs: str, *options: str, side: str = "theirs") -> str:
    """A commit that merges two, as `side` has it where they clash."""
    merged = _git_files.git_result(target, "merge-tree", "--write-tree", "--allow-unrelated-histories", "--no-messages", "-z",
                                   f"-X{side}", *options, ours, theirs, env=apart)
    if merged.returncode not in (0, 1) or not merged.stdout:  # It also says 1 of a commit that it does not find.
        raise ValueError("that takes Git 2.43 or later" if merged.returncode == 129 else merged.stderr.decode(errors="replace"))
    tree, *clashes = merged.stdout.decode(errors="surrogateescape").split("\0")
    stages = defaultdict(str)
    for about, _, name in (entry.partition("\t") for entry in clashes if entry):
        stages[name] += about[-1]
    gone = ("13", "3") if side == "ours" else ("12", "2")  # That side deleted the file, which the other changed, or gave it another name.
    if entries := "".join(f"0 {'0' * len(tree)}\t{name}\0" for name, sides in stages.items() if sides in gone):
        _git_files.git_text(target, "read-tree", tree, env=apart)
        _git_files.git_text(target, "update-index", "-z", "--index-info", env=apart, data=entries.encode(errors="surrogateescape"))
        tree = _git_files.git_text(target, "write-tree", env=apart)
    return _commit(target, apart, tree, ours, theirs)


def _steps(target: Path, apart: Mapping[str, str], start: str, stretches: list[Stretch]) -> list[tuple[str, str | None]]:
    """What the branch did, each time from one commit to another, the oldest first, and last to the working tree. A merge counts from
    what Git makes of its parents."""
    join = functools.partial(_joined, target, apart)
    steps, merged = [], []
    for stretch in stretches:
        steps += [(functools.reduce(join, merged, start), stretch.end),
                  *((functools.reduce(join, before or [_nothing(target, apart)]), last)
                    for last, before in stretch.runs.items())]
        start, merged = stretch.end, stretch.merged
    return [*steps, (functools.reduce(join, merged, start), None)]


def _start(target: Path, apart: Mapping[str, str], start: str, newest: str, steps: list[tuple[str, str | None]], first: str, then: str) -> str:
    """The tree at `start` with the default branch's `newest` files but without the steps that these may have. Of the two that are
    joined, the side `first` has its way where those clash with what was there, and the side `then` where a step clashes with all that."""
    start = _joined(target, apart, start, newest, side=first)
    for began, ended in reversed(steps[:-1]):
        start = _joined(target, apart, start, began, f"--merge-base={ended}", side=then)
    return _git_files.git_text(target, "rev-parse", f"{start}^{{tree}}", env=apart)


def _known(flag: Flag) -> Known:
    """What tells a flag from the others of one working tree. Lines that went have other numbers in each start."""
    return flag["kind"], flag["path"], flag["identity"], None if flag["kind"] in LOST else flag["line"]


def _signs(flag: Flag) -> list[tuple[str, ...]]:
    """What a flag of the same test or line has too, the surest first: all of it, what its marks are about wherever that stands now,
    and last its place."""
    (kind, *place, _), marks = _known(flag), flag.get("marks", ())
    return [(kind, *place, *marks), *((kind, mark) for mark in marks), (kind, *place)]


def _unpaired(flags: list[Flag], others: list[Flag]) -> list[Flag]:
    """The flags that are left once each is paired with one of the others about the same test or line, the surest first."""
    spare, alike = set(range(len(others))), defaultdict(list)
    for number, flag in enumerate(others):
        for sign in _signs(flag):
            alike[sign].append(number)
    for part in slice(1), slice(1, 2), slice(2, -1), slice(-1, None):
        left = []
        for flag in flags:
            number = next((number for sign in _signs(flag)[part] for number in alike[sign] if number in spare), None)
            spare.discard(number)
            left += [flag] if number is None else []
        flags = left
    return flags


def _of_the_branch(target: Path, source: str, kept: list[Flag], cut: list[Flag], everything: list[Flag], given: Iterable[Flag],
                   before: Callable[[], tuple[list[Flag], list[Flag], list[Flag]]]) -> list[Flag]:
    """The flags that stand whichever side wins each clash, and those of the others that a step of the branch was given too: about the
    same test or line, or else in its file, or in a new one where that is gone, as its line may have been rewritten. What was so
    `before` the work began never counts."""
    def gone(path: str) -> bool:
        return not os.path.lexists(target / path)

    @functools.cache
    def new(path: str) -> bool:
        return _git_files.git_result(target, "cat-file", "-e", f"{source}:./{path}").returncode != 0

    def flags(counts: Counter[Known]) -> list[Flag]:
        """So many flags of each, from where there are the fewest more: those are the default branch's."""
        return [flag for key, count in counts.items()
                for flag in min((held[key] for held in reversed(shown) if len(held[key]) >= count), key=len)[:count]]

    shown = [defaultdict(list) for _ in range(3)]
    for some, held in zip((kept, cut, everything), shown):
        for flag in some:
            held[_known(flag)].append(flag)
    one, other, rest = (Counter({key: len(some) for key, some in held.items()}) for held in shown)
    if alone := one - (other | rest):
        early, left, since = (Counter(map(_known, some)) for some in before())
        # Nothing tells equal lines that went from each other, so of these as many are old as the first start has again.
        one -= Counter({key: min(count, (early - left)[key]) if key[0] in LOST else count for key, count in (alone & since).items()})
    sure, moved = one & other, rest - (one | other)
    clashes, alike, found = (one | other) - sure, defaultdict(set), set()
    for flag in flags(clashes + moved):
        for sign in _signs(flag)[1:-1]:
            alike[sign].add(_known(flag))
    # One that may be there gives way to those that are not, where a flag that stands anyway could answer for either.
    given = sorted(given, key=lambda flag: any(sign in alike for sign in _signs(flag)[1:-1])) if clashes or moved else []
    for flag in _unpaired(given, flags(sure)):
        kind, path, text, _ = _known(flag)
        same = {key for sign in _signs(flag)[1:-1] for key in alike.get(sign, ())}
        here = {key for key in clashes if key[1] == path or gone(path) and new(key[1])}
        found |= same
        if not any(key[1] == path or key in here for key in same):
            found.update([key for key in here if (key[0], key[2]) == (kind, text)] or [key for key in here if key[0] == kind or {kind, key[0]} <= WEAKER])
    return sorted(flags(sure + Counter({key: count for key, count in (clashes + moved).items() if key in found})),
                  key=lambda flag: (flag["path"], flag["line"] or 0, flag["kind"]))


def own(target: Path, base: str, source: str, recorded: Iterable[str], read: Callable[..., list[Any]],
        test_at: Callable[[Mapping[int, str], int], list[str]] | None = None) -> tuple[list[Any], str | None]:
    """What `read` finds in the branch's own change, and a line on what was left out where merges brought in the default branch.

    The work began at the commit `base` with the files of `source`: that commit, or a tree of uncommitted edits. `read` takes where
    a change starts, the environment whose objects hold that, and where it ends if that is not the working tree. What a `recorded`
    commit did is the branch's own. So is all in a place where a step of the branch clashes with the default branch's newest files,
    but of flags, whose tests `test_at` names, only those there that a step was given too: the default branch made the others.
    """
    refs = _git_files.default_branch(target)
    stretches = _stretches(target, base, refs, recorded) if refs else []
    updates = [update for stretch in stretches for update in stretch.updates]
    if not updates:
        return read(source, os.environ), None
    # Of a branch that is in the default branch now, each merge counts only where no other brought that itself.
    merges = [stretch.newest for stretch in stretches if stretch.newest] or [stretch.updates[0] for stretch in stretches if stretch.updates]
    newest = merges[-1]
    name = next((ref for ref in refs if _git_files.git_result(target, "merge-base", "--is-ancestor", newest, ref).returncode == 0), refs[0])
    others = f"what {_wording.plural(len(merges), 'merge')} of {name.removeprefix('refs/heads/').removeprefix('refs/remotes/')} brought in"
    with _diffs.writing_elsewhere(target, os.environ) as env:
        try:
            apart = _apart(target, env)
            start = source if source == base else _commit(target, apart, source, base)
            steps = _steps(target, apart, start, stretches)
            # In a clash the default branch has its way once, and the branch once.
            sides = [("theirs", "ours"), ("ours", "theirs")] if test_at else [("theirs", "theirs")]
            # Its copies at two remotes may each have commits of their own.
            tops = _git_files.git_text(target, "merge-base", "--independent", *updates).split()
            latest = functools.reduce(functools.partial(_joined, target, apart), tops)
            starts = [_start(target, apart, start, latest, steps, *each) for each in sides]
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return read(source, os.environ), f"Could not leave out {others}, so it counts as new: {' '.join(str(exc).split())}."
        if not test_at:
            return read(*starts, env), None

        @functools.cache
        def lines(path: str, end: str | None) -> dict[int, str]:
            file = target / path
            data = _git_files.git_result(target, "cat-file", "blob", f"{end}:./{path}").stdout if end else file.read_bytes() if file.is_file() else b""
            return dict(enumerate(data.decode(errors="replace").split("\n"), 1))

        def look(start: str, env: Mapping[str, str], end: str | None = None) -> list[Flag]:
            """What `read` finds, with the test of each marker as its file names it: the lines around a change may not."""
            flags = read(start, env, end)
            for flag in flags:
                if "marks" in flag:
                    flag["marks"] += test_at(lines(flag["path"], end), flag["line"])
            return flags

        def before() -> tuple[list[Flag], list[Flag], list[Flag]]:
            """What the branch did before the work began, what of that the first start has, and all that it did since then."""
            fork = _git_files.git_result(target, "merge-base", base, *updates).stdout.decode().strip() or _nothing(target, apart)
            undone = _joined(target, apart, _commit(target, apart, starts[0]), fork, f"--merge-base={start}", side="ours")
            return read(fork, env, source), read(undone, env, starts[0]), read(fork, env)

        everything = look(source, os.environ)
        found = _of_the_branch(target, source, *(look(start, env) for start in starts), everything,
                               (flag for began, ended in steps for flag in look(began, env, ended)), before)
    left = Counter(map(_known, everything)) - Counter(map(_known, found))
    number = len({key[:2] if key[0] == "assertion-removed" else key for key in left})
    return found, f"Left out {others}, up to {newest[:12]}: {_wording.plural(number, 'flag')}."
