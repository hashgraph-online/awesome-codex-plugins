"""Past changes of a project as requests: the words that asked for each, and where the lines it wrote stand today."""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import NamedTuple

from ..changes import diffs as _diffs
from ..changes import integrity as _integrity
from ..changes import provenance as _provenance
from ..changes.whose_files import CODE
from .code_search import Place, named, place
from .own_code import NO_TEXT, Sources
from .request_words import COMMON, asked

PARTIAL = "This partial clone lacks the older versions of files that past changes are read from. Fetch them once: git fetch --refetch --no-filter"
COMMITS = 3000  # How far back to read; some thousand hold the few hundred changes that can be judged.
FILES = 8  # A change to more code files than this asks for several places at once.
SWEEP = 20  # Files past which a commit says little about any of them.
KEPT_BY_ALL, ALONE = .6, .25  # A file that only keeps books, such as a list of hashes, is touched by this share of all changes and rarely alone.
SPREAD = 3  # Files past which a line says nothing about where it went.
# A user may have set any of this otherwise.
LOG = ("-c", "core.quotePath=false", "-c", "diff.renameLimit=2000", "-c", "log.showRoot=true", "-c", "core.attributesFile=/dev/null",
       "log", "-O/dev/null", "--no-ext-diff", "--no-textconv", "--no-color", "--encoding=UTF-8")
PATCH = ("-M", "-p", "--unified=0", "--src-prefix=a/", "--dst-prefix=b/", "--diff-algorithm=default", "--indent-heuristic")
COMMIT = re.compile(rb"\x1e([0-9a-f]{40,64})\x1f([0-9a-f ]*)\x1f([^\x1f\n]*)\x1f([^\n]*)\n")
BOT = re.compile(r"\[bot\]|\b(?:dependabot|renovate|github-actions|greenkeeper|snyk)\b|[-_ ]bot$|^bot[-_ ]", re.IGNORECASE)
# Subjects that ask for no place in the code: releases, merges, reverts, other people's versions, work on something else than code, and answers
# to a review. An application may release stock, merge contacts or show comments, so one such word alone is not enough.
ROUTINE = re.compile(
    r"^\W*(?:(?:docs?|style|ci|tests?|build|deps|release|revert|merge)(?:\([^)]*\))?!?:|(?:chore|build|fix)\((?:deps|release)[^)]*\)|deps?\b|bump\b|wip\b|changelog\b|back-?port\b|cherry-?pick"
    r"|merged? (?:(?:branch|commit|pull request|pr|remote|tag|upstream|origin|main|master|develop|changes|latest|from|into|with|back)\b|\W)"
    r"|revert(?:s|ed)?\b(?! (?:button|link|icon|menu|dialog|modal|action|option)\b)"
    r"|release\w*\b(?:\W*$|\W*v?\d|\W*(?:notes?|candidate|version|commit|branch|of|for)\b|.*\bv?\d+\.\d+)|prepare\b.*\brelease|v?\d+\.\d+|version\b\W*(?:$|v?\d|(?:bump|packages?|updates?|to)\b)"
    r"|update (?:the )?(?:[\w.-]*changelog|dependenc(?:y|ies)\b|(?:deps|snapshots?|contributors|translations?|lock|[\w.-]*lock ?files?|[\w-]+[.-]lock(?:\.\w+)?)(?: files?)?\W*(?:$|\(|for\b|from\b|to\b))"
    r"|\[?automated\W+(?:commit|change|update|rollback|release|sync|merge|import|pr|pull)|auto-?update\W*(?:$|deps|dependenc|lock)"
    r"|sync\w*\b(?:\W*$|.*\b(?:upstream|main|master|develop|trunk|fork|submodules?|lock ?files?)\b)"
    r"|(?:fix|appl|address|resolv|incorporat)\w*\b.*\b(?:(?:code|pr|peer)[ -]?review|review(?:er)?(?:'s|s)? (?:comments?|feedback|suggestions?|remarks?|notes?|nits?|findings?)|pr (?:comments?|feedback)|suggestions? from)\b"
    r"|appl(?:y|ied) suggestions?\W*$|address\w* (?:\w+ ){0,3}(?:comments?|feedback|nits?|remarks?|review)\b)"
    r"|\bbump(?:s|ing|ed)?\b.*\b(?:from|to) v?\d|\b(?:typos?|spelling|grammar|grammatical|capitali[sz]ation)\b.*\b(?:comments?|docstrings?|docs?|documentation|readme|history|changelog)\b", re.IGNORECASE)
# A line that brings in what other files hold: several do, wherever the code went that needed it.
BRINGS = re.compile(r"(?:import|from|use|using|require(?:_relative|_once)?|include|#\s*include|package|namespace|export\b.*\bfrom)\b")


class File(NamedTuple):
    """What became of a file in a commit, in Git's word for it, its name before and after, the one it has now, and what Git calls its text before."""
    status: str
    old: str
    new: str
    now: str
    before: str


@dataclass(frozen=True)
class Commit:
    sha: str
    author: str
    subject: str
    files: tuple[File, ...]

    @property
    def by_bot(self) -> bool:
        return bool(BOT.search(self.author))


@dataclass(frozen=True)
class Change:
    """A commit that can be replayed: what it asked for, and where to look for it today."""
    sha: str
    subject: str
    words: tuple[str, ...]
    right: dict[str, int]  # Each file it edited, and how many bytes into it the middle one of its lines stands.
    own: dict[str, Place]  # What it brought to a file itself, which nobody could have searched for. What it only rewrote or moved was there.
    absent: frozenset[str]  # Files it created, which were not there to be found.
    age: int  # How many commits are newer.


@dataclass
class History:
    commits: list[Commit]  # The newest first, without merges, since those repeat what their branches say.
    shallow: bool
    waiting: dict[str, str]  # What a file is called now that has another name in the last commit.

    def renamed(self, since: Collection[str]) -> dict[str, str]:
        """What the files are called now that had another name before these commits: the first of several that had it in turn."""
        names = dict(self.waiting)
        for commit in self.commits:
            if commit.sha in since:
                names |= {file.old: file.now for file in commit.files if file.status == "R"}
        return names

    def went(self, names: Collection[str]) -> dict[str, str]:
        """What the files are called now that had one of these names until a commit took it away, the last one that did, where that renamed the file."""
        last: dict[str, File] = {}
        for file in (file for commit in self.commits for file in commit.files if file.status in "DR" and file.old in names):
            last.setdefault(file.old, file)
        return {name: file.now for name, file in last.items() if file.status == "R"}

    def earlier(self) -> dict[str, set[str]]:
        """The names that files had before the one that each has now."""
        names: dict[str, set[str]] = defaultdict(set)
        for old, now in (*self.waiting.items(), *((file.old, file.now) for commit in self.commits for file in commit.files if file.status == "R")):
            names[now].add(old)
        return names


def _partial(root: Path) -> bool:
    """Whether this clone leaves out what older commits hold until someone asks for it, which nothing here does."""
    return bool(_provenance.git(root, "config", "--get-regexp", r"^(remote\..*\.(promisor|partialclonefilter)|extensions\.partialclone)$", check=False))


def read(root: Path, most: int = COMMITS) -> History:
    if _provenance.commit_id(root, "HEAD") is None:  # Nothing is committed yet.
        return History([], False, {})
    listing = ("-z", "--no-merges", f"-{most}", "--raw", "--no-abbrev", "--format=%x1e%H%x1f%P%x1f%an%x1f%s%n", "HEAD", "--")
    try:
        raw = _provenance.git_bytes(root, *LOG, "-M", *listing)
    except ValueError:  # A partial clone lacks what older files held, but still knows those that moved as they were.
        try:
            raw = _provenance.git_bytes(root, *LOG, "-M100%", *listing)
        except ValueError as exc:
            if _partial(root):  # Not even the names of the files are there.
                raise ValueError(PARTIAL) from exc
            raise
    shallow = (_provenance.git(root, "rev-parse", "--is-shallow-repository") or "").strip() == "true"
    waiting = _provenance.git_bytes(root, "diff", "-M", "--name-status", "-z", "--diff-filter=R", "HEAD", "--").split(b"\0")
    moves = {_diffs._decoded(old): _diffs._decoded(new) for old, new in zip(waiting[1::3], waiting[2::3])}
    today = dict(moves)
    commits: list[Commit] = []
    parts = COMMIT.split(raw)[1:]
    for sha, parents, author, subject, rest in zip(*(parts[at::5] for at in range(5))):
        if shallow and not parents:  # Where the clone ends, a commit seems to add all there is.
            continue
        names, files, moved = iter(rest.strip(b"\0\n").split(b"\0")), [], {}
        for told in filter(None, names):  # Its mode and its blob before and after, and what became of it.
            _, _, before, _, status = told.decode().split()
            old = _diffs._decoded(next(names, b""))
            new = _diffs._decoded(next(names, b"")) if status[0] in "RC" else old
            files.append(File(status[0], old, new, today.get(new, new), before))
            if status[0] == "R":
                moved[old] = today.get(new, new)
        today |= moved
        commits.append(Commit(sha.decode(), author.decode("utf-8", "replace"), subject.decode("utf-8", "replace"), tuple(files)))
    return History(commits, shallow, moves)


def _bookkeeping(commits: Iterable[Commit], sources: Sources) -> set[str]:
    """Files that most changes touch whatever they are about."""
    changes = [{file.now for file in commit.files if sources.written(file.now)} for commit in commits if len(commit.files) <= SWEEP]
    touched, alone = Counter(name for names in changes for name in names), Counter(name for names in changes if len(names) == 1 for name in names)
    judged = sum(map(bool, changes))
    return {name for name, times in touched.items() if judged >= 20 and times > KEPT_BY_ALL * judged and alone[name] < ALONE * times}


@dataclass(frozen=True)
class _Asking:
    """A commit that asks for something, with its words and the source files it touched."""
    age: int
    commit: Commit
    subject: str
    words: tuple[str, ...]
    files: list[File]
    newest: bool  # Whether it counts among the last ones, or only because it is asked for by name.


def _asking(history: History, sources: Sources, most: int, pinned: Collection[str], said: Mapping[str, str]) -> tuple[list[_Asking], list[tuple[int, str]]]:
    """The commits that can be replayed, the newest first, and why others can't, each with how many are newer."""
    books, seen, found, others = _bookkeeping(history.commits, sources), set(), [], []
    for age, commit in enumerate(history.commits):
        kept, full = commit.sha[:12] in pinned, len(seen) >= most
        if full and not kept:
            continue
        code = [file for file in commit.files if file.status != "D" and sources.written(file.new)]
        files = [file for file in code if file.now not in books]
        words = asked(subject := said.get(commit.sha[:12], commit.subject))
        why = ("made by a bot" if commit.by_bot else "a release, a merge or housekeeping" if ROUTINE.search(commit.subject)
               else "edits no code that was there before" if not any(file.status in "MR" for file in code)
               else "edits only what nearly every change edits" if not any(file.status in "MR" for file in files)
               else f"touches more than {FILES} code files" if len(files) > FILES
               else "says too little to search for" if len(words) < 2 else "says the same as a newer one" if frozenset(words) in seen else "")
        if why and not full:
            others.append((age, why))
        if not why or kept:
            found.append(_Asking(age, commit, subject, words, files, not why and not full))
        if not why:
            seen.add(frozenset(words))
    return found, others


Lines = Counter[str]  # Lines without the spaces around them, by how often they come.
Standing = dict[str, dict[str, list[int]]]  # Where a line stands today: in each file, the bytes at which it starts.


class Edit(NamedTuple):
    """The lines that a commit wrote to a file, and those it took out."""
    wrote: Lines
    took: Lines


NOTHING = Edit(Counter(), Counter())


def _edits(root: Path, commits: Iterable[Commit]) -> dict[str, dict[str, Edit]]:
    """What each commit did to each code file."""
    if not (shas := "\n".join(commit.sha for commit in commits)):
        return {}
    endings = (f":(icase)*{ending}" for ending in sorted(CODE))
    try:
        raw = _provenance.git_bytes(root, *LOG, "--no-walk=unsorted", "--stdin", *PATCH, "--format=%x1e%H", "--", *endings, data=shas.encode())
    except ValueError as exc:
        if _partial(root):
            raise ValueError(PARTIAL) from exc
        raise
    edits: dict[str, dict[str, Edit]] = {}
    parts = re.split(rb"(?m)^\x1e([0-9a-f]{40,64})$", raw)[1:]
    for sha, body in zip(parts[::2], parts[1::2]):
        files = edits.setdefault(sha.decode(), {})
        for change in _integrity.parse_diff(body.decode("utf-8", "surrogateescape")):
            name = _diffs._decoded(change.path.encode("utf-8", "surrogateescape")) if NO_TEXT.search(change.path) else change.path
            edit = files.setdefault(name, Edit(Counter(), Counter()))
            for hunk in change.hunks:
                for lines, side in ((edit.wrote, hunk.added), (edit.took, hunk.removed)):
                    lines.update(NO_TEXT.sub("?", bare) for _, line in side if (bare := line.strip()))
    return edits


def telling(line: str) -> bool:
    """Whether a line is particular enough to be followed to another file."""
    return len(line) >= 12 and len(re.findall(r"\w{2,}", line)) >= 2 and not BRINGS.match(line)


def _standing(sources: Sources, asking: Iterable[_Asking], edits: Mapping[str, Mapping[str, Edit]]) -> Standing:
    """Where the lines that these changes wrote stand today: those that tell something anywhere, and the others in the same file."""
    anywhere: set[str] = set()
    inside: dict[str, set[str]] = defaultdict(set)
    for item in asking:
        for file in item.files:
            for line in edits.get(item.commit.sha, {}).get(file.new, NOTHING).wrote:
                (anywhere if telling(line) else inside[file.now]).add(line)
    found: Standing = defaultdict(dict)
    for path, text in sources.code.items():
        at, here = 0, inside.get(path, frozenset())
        for line in text.split("\n"):
            if (bare := line.strip()) in anywhere or bare in here:
                found[bare].setdefault(path, []).append(at)
            at += len(line) + 1 if line.isascii() else len(line.encode()) + 1
    return found


def requests(root: Path, sources: Sources, history: History, *, most: int, pinned: Collection[str] = (),
             said: Mapping[str, str] = {}) -> tuple[list[Change], list[Change], Counter[str]]:
    """The last changes that can be judged, newest first, those `pinned` by the start of their names wherever they are, and why others were left
    out. What a change is asked for with is its subject, unless `said` holds something else."""
    # Some lines are gone by now, and their changes with them, so look at more than are needed.
    asking, others = _asking(history, sources, most * 2, pinned, said)
    edits = _edits(root, (item.commit for item in asking))
    standing = _standing(sources, asking, edits)
    newest: list[Change] = []
    kept: list[Change] = []
    for item in asking:
        wanted = item.newest and len(newest) < most
        if not wanted and item.commit.sha[:12] not in pinned:
            continue
        change = _change(item, sources, edits.get(item.commit.sha, {}), standing)
        if change is None:
            others += [(item.age, "none of what it wrote is found in code that people write")] if wanted else []
            continue
        if wanted:
            newest.append(change)
        if change.sha in pinned:
            kept.append(change)
    oldest = newest[-1].age if newest and len(newest) == most else len(history.commits)
    return newest, kept, Counter(why for age, why in others if age < oldest)


def _says(lines: Lines, words: Collection[str]) -> tuple[Counter[str], Counter[str]]:
    """How often these lines say each of the words, and how often in the name of what they define."""
    found = place("", "\n".join(lines.elements()), words, closely=True)
    return Counter(found.said), Counter(found.defines)


def _change(item: _Asking, sources: Sources, edits: Mapping[str, Edit], standing: Standing) -> Change | None:
    """The change as a request, or None where nothing of what it did to code that was there before can be looked for."""
    right: dict[str, int] = {}
    brought: dict[str, tuple[Counter[str], Counter[str]]] = defaultdict(lambda: (Counter(), Counter()))
    called: dict[str, frozenset[str]] = defaultdict(frozenset)
    taken = Counter(line for path, edit in edits.items() if sources.written(path) for line in edit.took.elements() if telling(line))
    for file in item.files:
        edit = edits.get(file.new, NOTHING)
        homes = _right(file.now, edit.wrote, standing)
        # Without the lines that came from another file as they are, and the words that stood in the lines it took out here.
        wrote = edit.wrote - (taken - edit.took)
        new = [now - before for now, before in zip(_says(wrote, item.words), _says(edit.took, item.words))]
        if file.status in "MR":
            right |= {file.now: 0} if file.now in sources.buried else {path: at for path, at in homes.items() if path not in sources.made}
        if file.status in "RC":
            called[file.now] |= named(file.new) - named(file.old)
        for path in dict.fromkeys([file.now, *homes]):
            here = Counter({line: min(times, len(at)) for line, times in wrote.items() if (at := standing.get(line, {}).get(path))})
            for own, now, most in zip(brought[path], _says(here, item.words), new):
                own.update(now & most)
    if not right:
        return None
    own = {path: Place("", 0, brought[path][0], called[path], brought[path][1]) for path in dict.fromkeys([*brought, *called])}
    absent = frozenset(file.now for file in item.files if file.status in "AC") - right.keys()
    return Change(item.commit.sha[:12], item.subject, item.words, right, own, absent, item.age)


def _right(name: str, lines: Lines, standing: Standing) -> dict[str, int]:
    """The files that hold what a change wrote to this one, which is itself or where that code went since, with its middle line in each."""
    places: dict[str, list[list[int]]] = defaultdict(list)
    told = [line for line in lines if telling(line)]
    for line in told:
        homes = standing.get(line, {})
        if name in homes:
            places[name].append(homes[name])
        elif len(homes) <= SPREAD:
            for path, at in homes.items():
                places[path].append(at)
    most = max(map(len, places.values()), default=0)
    found = {path: at for path, at in places.items() if len(at) * 3 >= (most if path == name else max(most, len(told)))}
    if not found:  # What is too short to be told apart still is where it stands only once.
        found[name] = [at for line in lines if re.search(r"\w{2,}", line) and len(at := standing.get(line, {}).get(name, [])) == 1]
    return {path: _middle(at) for path, at in found.items() if at}


def _middle(places: list[list[int]]) -> int:
    """The middle one of the lines that stand in one place, or else of all."""
    at = sorted(one[0] for one in places if len(one) == 1) or sorted(one for many in places for one in many)
    return at[len(at) // 2]


class Past:
    """What people called the things that older changes touched."""

    def __init__(self, history: History):
        self.commits = history.commits
        self.by_word: dict[str, list[int]] = defaultdict(list)
        for age, commit in enumerate(self.commits):
            for word in {*asked(commit.subject)} if len(commit.files) <= SWEEP and not commit.by_bot else ():
                self.by_word[word].append(age)

    def rarity(self, word: str) -> float:
        times = len(self.by_word.get(word, ()))
        return math.log(1 + (len(self.commits) - times + .5) / (times + .5))

    def alike(self, words: Iterable[str], newer: int = -1) -> dict[int, float]:
        """How much of what the words say each change asked for as well, from 0 to 1, among those older than one that has so many `newer` ones."""
        shared: Counter[int] = Counter()
        whole = 0.
        for word in words:
            if word in COMMON:  # `asked` left it out of what the changes are known by.
                continue
            weight = self.rarity(word)
            whole += weight
            ages = self.by_word.get(word, ())
            for age in ages[bisect_right(ages, newer):]:
                shared[age] += weight
        return {age: weight / whole for age, weight in shared.items()}

    def like(self, words: Iterable[str], newer: int = -1) -> dict[str, float]:
        """The files of those changes: the more alike and the fewer the files, the more it counts."""
        found: dict[str, float] = defaultdict(float)
        for age, share in self.alike(words, newer).items():
            files = self.commits[age].files
            for file in files:
                found[file.now] += share ** 2 / math.sqrt(len(files))
        return found
