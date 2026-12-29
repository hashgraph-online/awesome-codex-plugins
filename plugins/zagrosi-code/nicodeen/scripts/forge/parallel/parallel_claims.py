"""Hold what a worker says against its files, its recorded runs and its change: its words count for nothing by themselves."""

from __future__ import annotations

import argparse
from collections.abc import Collection, Iterable, Iterator, Mapping
from contextlib import nullcontext
from dataclasses import replace
from datetime import datetime
from functools import partial
import hashlib
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
from typing import Any, NamedTuple

from ..changes import change_range as _change_range
from ..changes import change_snapshot as _change_snapshot
from ..changes import changed_file as _changed_file
from ..changes import integrity as _integrity
from ..changes import leftovers as _leftovers
from ..changes import provenance as _provenance
from ..checks import compatibility as _compatibility
from ..checks import mutable_inputs as _mutable_inputs
from ..checks import red_runs as _red_runs
from ..core import evidence_text as _evidence_text
from ..core import output as _output
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from ..plan import sections as _sections
from ..project import journeys as _journeys
from ..pull_requests import merge_case as _merge_case
from ..pull_requests import merge_trial as _merge_trial
from ..pull_requests import pr_conflicts as _pr_conflicts
from . import parallel_checks as _checks
from . import parallel_collisions as _collisions
from . import parallel_ignored as _ignored
from . import parallel_ledger as _ledger
from . import parallel_packet as _packet
from . import parallel_scope as _scope
from . import parallel_worker as _worker
from . import parallel_worktree as _worktree

OUTSIDE, THEIRS, HIDDEN = "outside", "theirs", "hidden"  # A file that no section names, one that another section does, and one that Git ignores.
MANY = 8  # More files than this of one folder are named by the folder.
MARKED = re.compile(r"[<>]{7} \S")  # Git's marks around the two sides of a conflict.
DIRTY = re.compile(r"Subproject commit \w+-dirty")  # How a diff shows a submodule with changes in it.
WORD = re.compile(r"\b(?!(?:true|false|none|null|nil|undefined|yes|no|on|off)\b|(?=[a-f]*\d)[\da-f]{7,}\b)_*[^\W\d_]\w*", re.IGNORECASE)  # No value or digest.
# Languages whose assertions `integrity` knows, and what else makes a test fail there.
CODE = {".c", ".cc", ".cjs", ".cpp", ".cs", ".cts", ".dart", ".ex", ".exs", ".go", ".java", ".js", ".jsx", ".kt", ".mjs", ".mts", ".php", ".py", ".rb", ".rs",
        ".scala", ".swift", ".ts", ".tsx"}
FAILS = re.compile(r"(?i:(?<!class )(?<!def )(?<!fn )(?<!fun )(?<!func )(?<!void )(?<!\bre\.)\b(?!_*test)\w*"  # In any name but that of the test itself.
                   r"(?:approve|assert|check(?!out|box)|compare|ensure|equal|expect(?!ed(?:\b|_))|fail|(?:find|get)(?:all)?by(?:alt|disp|label|place|role|test|text|title)"
                   r"|forall|golden|match|must|no_?err|panic|raise|refute|reject|scenario|should|snapshot|status_?code|throw|unwrap|validat|verif|wait_?(?:for|until)"
                   r"|warns\(|wont))"
                   r"|\bt\.(?:deep|false|is|like|not|ok|regex|same|strict|true|truthy|falsy)\w*\("  # AVA's and tap's.
                   r"|\b(?:BOOST_TEST|TEST_(?:ASSERT|CHECK|FAIL))|\bcontextLoads|\b(?:cy|page|suite)\.\w|\bdoctest|\btestscript|\btrybuild"
                   r"|\bawait(?:Item|Complete)|\?;$|\b_?exit\(|\beq_\(|==>|->(?:.*\bResult\b|(?:dontS|s)ee)|^\s*\{:\w.*\s=\s|@Test\(.*\bexpected\b")
# What names a check and makes none: what a file takes from others, and what a test says it can throw.
TAKEN = re.compile(r"^[ \t]*(?:import\b\s*[\w{*][^;'\"()=]*?\bfrom\s*['\"].*|(?:import|use|#\s*include)\b.*|using\s+(?!\().*|from\s+[\w.]+\s+import\s*(?:\([^)]*\)|.*)"
                   r"|require(?:_relative)?\s*[\"'(].*|(?:const|let|var)\s[^=\n]*=\s*(?:await\s+import|require)\(.*)|\bthrows\b(?=\s+\w|\s*(?:\{|->))", re.MULTILINE)
LIKE_COMMENTS = re.compile(r"\s*(?:#(?:expect|require)\(|%\w*\{.*\s=\s)")  # Checks of Swift Testing and ExUnit.


class Finding(NamedTuple):
    """One thing that a worker's words and its work disagree on."""
    kind: str
    at: str  # The file or the command it is about.
    says: str
    judged: bool = False  # A good reason settles it too. Otherwise only a change does.
    of: str = ""  # A digest of the change that it is about: a reason holds as long as that stays the same. Empty where it is about the name alone.

    @property
    def name(self) -> str:
        return f"{self.kind}:{self.at}" if self.at else self.kind

    def row(self) -> dict[str, Any]:
        return {"id": self.name, "says": self.says, "judged": self.judged}

    def settled(self, worker: _ledger.Worker) -> bool:
        return self.name in worker.accepted and (not self.of or worker.settled.get(self.name) == self.of)


def _digest(lines: Iterable[str]) -> str:
    return hashlib.sha256("\0".join(lines).encode("utf-8", "surrogateescape")).hexdigest()


def compare(run: _ledger.Run, worker: _ledger.Worker, said: dict[str, Any]) -> list[Finding]:
    """Everything in a worker's worktree that its words or its section contradict, without what was settled with a reason."""
    if not said:
        return [Finding("no-report", "", "it ended without a report")]
    try:
        text = _diff(worker)
        changed = _changed(worker, text)
        change = [*_change(worker, text, changed)]
        lost = [*_lost(worker, {item.at for item in change if item.kind == "conflict"})]
        found = [*_branch(worker), *_files(run, worker, said, changed), *_runs(worker, said, list(changed)), *change, *lost,
                 *(item for item in _took(run, worker, text) if item.at not in {other.at for other in lost})]
    except _integrity.IntegrityError as exc:
        raise ValueError(str(exc)) from exc
    return sorted((item for item in dict.fromkeys(found) if not item.settled(worker)), key=lambda item: item.judged)


def _branch(worker: _ledger.Worker) -> Iterator[Finding]:
    root = Path(worker.worktree)
    if (on := _ledger.branch(root) or "no branch") != worker.branch:
        yield Finding("branch", "", f"its worktree is on {on} and not on {worker.branch}, which it was given")
    elif not any(_provenance.is_ancestor(root, worker.base, side) for side in ("HEAD", "MERGE_HEAD")):  # The second while it settles a clash.
        yield Finding("base-moved", "", f"its branch no longer holds {worker.base[:9]}, the commit it was to build on")
    if _packet.amended(worker):
        yield Finding("plan-changed", "", "the plan says something else about its section than it did at the hand-out")


# Its files

def _diff(worker: _ledger.Worker, commit: str = "") -> str:
    """The worktree as it is, and as it would be committed, or a commit of all of it, against the commit it builds on."""
    root = Path(worker.worktree)
    with nullcontext(_worktree.environment()) if commit else _worktree.scratch_index(root, worker.leave_out, "--intent-to-add") as env:
        env.pop("GIT_DIFF_OPTS", None)  # It could widen the hunks, which are read one by one.
        ran = _integrity._git(root, "-c", f"core.bigFileThreshold={_change_snapshot.MAX_TEXT}", "diff", "--no-color", "--no-ext-diff", "--no-textconv",
                              "--full-index", "--unified=1", "--inter-hunk-context=0", "--find-renames", "--src-prefix=a/", "--dst-prefix=b/", "--submodule=short",
                              worker.base, *([commit, "--"] if commit else ["--", *_worktree.besides(worker.leave_out)]), env=env)
    return _integrity._checked(ran, "compare the worktree").stdout.decode("utf-8", "replace")


def _changed(worker: _ledger.Worker, text: str) -> dict[str, str]:
    """The files that a diff changes, moved ones under both names, as the plan names files. Each with a digest of its new and lost lines, wherever
    they are, or of its bytes where it has none."""
    found = {}
    for change in _integrity.parse_diff(text):
        lines = [f"{sign}{line}" for hunk in change.hunks for sign, side in (("-", hunk.removed), ("+", hunk.added)) for _, line in side]
        for path in filter(None, (change.path, change.old_path)):
            name = _from_target(worker, path)
            found[name] = _digest([found.get(name, ""), change.status, change.mode, *(lines or [change.blob])])
    return dict(sorted(found.items()))


def _from_target(worker: _ledger.Worker, path: str) -> str:
    """A path from the checkout's root as the plan names it, from the folder it builds in. One outside that folder starts with `../`."""
    return posixpath.relpath(path, Path(worker.target).relative_to(worker.worktree).as_posix())


def _reported(worker: _ledger.Worker, said: dict[str, Any]) -> set[str]:
    """The files that a worker names, as the plan names files: it may give them in full, or from the root of its worktree."""
    top, target, found = Path(worker.worktree), Path(worker.target), set()
    for name in said.get("files", []):
        place = next((path for path in (target / name, top / name) if os.path.lexists(path)), target / name)
        place = Path(os.path.realpath(place.parent), place.name)  # The file itself may be a link.
        found.add(_from_target(worker, place.relative_to(top).as_posix()) if place.is_relative_to(top) else name)
    return found


def only_there(run: _ledger.Run, worker: _ledger.Worker, said: dict[str, Any], *, everywhere: bool = False) -> list[str]:
    """What a section owns, its worker names or its settings got new that Git ignores, so that it does not come in and its worktree alone has it. Or
    everything of that kind that somebody can have made there."""
    accepted = {name.partition(":")[2] for name in worker.accepted if name.startswith(f"{HIDDEN}:")}
    since = datetime.fromisoformat(worker.ready_at).timestamp() if worker.ready_at else 0.0
    top, given = Path(worker.worktree), _ignored.included(Path(run.root))
    settings = {_from_target(worker, name) for name in _ignored.settings_changed(Path(run.root), top, since)}
    places = {os.path.normpath(os.path.join(worker.target, name)): name for name in sorted({*worker.owned, *_reported(worker, said), *accepted, *settings})}
    there = [place for place in places if os.path.lexists(place)]
    hidden = {*_ignored.among(Path(worker.target), there)}
    folders = [f":(literal,top){Path(os.path.relpath(place, top)).as_posix()}" for place in there if os.path.isdir(place) and place not in hidden]
    inside = map(partial(_from_target, worker), _ignored.by_hand(top, _worktree.besides(worker.leave_out) if everywhere else folders))
    named = [places[place] for place in there if place in hidden]
    known = {*(Path(worker.target, name) for name in named), *(top / name for name in given if _ignored.data(top / name))}  # The checks fill such data.
    return [*named, *(name for name in inside if name not in named and _ignored.is_work(worker.home(run.root) / name, Path(worker.target, name), since, known))]


def _own(worker: _ledger.Worker, path: str) -> bool:
    """Whether a file belongs to a section: it or its folder is among those that it was given, or it is the snapshot of a test among them."""
    return _collisions._owns(worker.owned, path) or _snapshot(worker.owned, path)


def _said(run: _ledger.Run, worker: _ledger.Worker) -> _collisions.Said:
    """What somebody said of files, as the plan of a section names them."""
    return _collisions.said(worker.home(run.root), run.options.get("share", []), run.options.get("apart", []))


def _snapshot(owned: Iterable[str], path: str) -> bool:
    """Whether a file holds what one of these tests saw, as Jest calls it (`__snapshots__/login.test.ts.snap`), Syrupy (`__snapshots__/test_login.ambr`),
    Playwright (`login.spec.ts-snapshots/page.png`) or insta (`snapshots/shop__login__works.snap`)."""
    if any(path.startswith(f"{test}-snapshots/") for test in owned):
        return True
    if not (held := re.fullmatch(r"(?:(.*)/)?(?:__snapshots__|snapshots)/([^/]+)(?:/.*)?", path)):
        return False
    name = PurePosixPath(held[2])
    return any(test.parent == PurePosixPath(held[1] or ".") and (name.name.startswith(f"{test.name}.") or test.stem in name.stem.split("__"))
               for test in map(PurePosixPath, owned))


def _others_files(run: _ledger.Run, worker: _ledger.Worker) -> list[tuple[str, list[str]]]:
    """The other sections, of its plan or in other hands, with the files that belong to each, as this one's plan would name them."""
    planning, target, home = Path(worker.planning), Path(worker.target), worker.home(run.root).as_posix()
    return [*((name, _scope.owned(target, _storage.read_text(planning / "sections" / f"{name}.md"))[0])
              for name in _sections.check_section_progress(planning).get("sections", []) if name != worker.short),
            *((other.section, [posixpath.relpath((other.home(run.root) / path).as_posix(), home) for path in other.owned])
              for other in run.open_workers if other.section != worker.section)]


def _strangers(run: _ledger.Run, worker: _ledger.Worker, changed: Mapping[str, str]) -> list[Finding]:
    """The files among those that changed, each with a digest of its change, which the section may not write and that nobody accepted. Many of one
    folder go by its name."""
    said = _said(run, worker)
    strange = [path for path in changed if not (_own(worker, path) or path in worker.meets or said.shared(path))]
    others, folders = _others_files(run, worker) if strange else [], tuple(name for name in worker.accepted if name.endswith("/"))
    groups: dict[tuple[str, str], list[Finding]] = {}
    for path in strange:
        whose = next((name for name, files in others if _collisions._owns(files, path)), "")
        kind, which = (THEIRS, f"which belongs to {whose}") if whose else (OUTSIDE, "which its section does not name")
        item = Finding(kind, path, f"it changed {path}, {which}", True, changed[path])
        if not item.name.startswith(folders) and not item.settled(worker):
            top = re.match(r"(?:\.\./)*[^/]+/", path)
            groups.setdefault((which, top[0] if top else path), []).append(item)
    found = []
    for (which, _), items in groups.items():
        if len(items) > MANY:
            folder = os.path.commonpath([item.at for item in items]).replace(os.sep, "/") + "/"
            found.append(Finding(items[0].kind, folder, f"it changed {len(items)} files in {folder}, such as {items[0].at}, {which}", True))
        else:
            found += items
    return found


def _took(run: _ledger.Run, worker: _ledger.Worker, text: str) -> Iterator[Finding]:
    """What a section took out of files that others write too, its own ones among them that --share names, but for lock files, which their tool writes.
    Each only adds its own lines there. One that it changed has its words in a new one."""
    said, others = _said(run, worker), None
    for change in _integrity.parse_diff(text):
        path = _from_target(worker, change.old_path or change.path)
        if PurePosixPath(path).name in _collisions.LOCK_NAMES or not said.shared(path) and (_own(worker, path) or path not in worker.meets):
            continue
        new = {word for hunk in change.hunks for _, line in hunk.added for word in WORD.findall(line)}
        gone = [line.strip() for hunk in change.hunks for _, line in hunk.removed if not new.issuperset(WORD.findall(line))]
        away = change.status == "D" or bool(change.old_path)
        if gone or away:
            others = _others_files(run, worker) if others is None else others
            whose = next((f"which belongs to {name}" for name, files in others if _collisions._owns(files, path)), "which other sections write too")
            what = f"it took {path} away, {whose}" if away else f"it took {_wording.plural(len(gone), 'line')} out of {path}, {whose}"
            yield Finding("took", path, what + ("" if away else f": {_wording.some([f'`{_wording.brief(line, 80)}`' for line in gone], 3)}"), True, _digest([what, *gone]))


def slipped_in(run: _ledger.Run, worker: _ledger.Worker, commit: str) -> list[Finding]:
    """What a commit of a worker's work holds beyond its section and beyond what somebody accepted, as a commit hook can add it."""
    try:
        return _strangers(run, worker, _changed(worker, _diff(worker, commit)))
    except _integrity.IntegrityError as exc:
        raise ValueError(str(exc)) from exc


def _files(run: _ledger.Run, worker: _ledger.Worker, said: dict[str, Any], changed: Mapping[str, str]) -> Iterator[Finding]:
    if not changed:
        yield Finding("nothing-changed", "", "it changed no file")
        return
    yield from _strangers(run, worker, changed)
    hidden = only_there(run, worker, said)
    for path in hidden:
        yield Finding(HIDDEN, path, f"Git ignores {path}, so it would not come in", True)
    for name in _worktree.nested(Path(worker.worktree), worker.leave_out):
        yield Finding(HIDDEN, path := _from_target(worker, name), f"{path} is a Git repository of its own, so nothing in it would come in", True)
    for path in sorted(_reported(worker, said) - {*changed, *hidden}):
        if not any(_collisions._owns([path], name) for name in changed):  # It may name a folder.
            yield Finding("unchanged", path, f"it says that it changed {path}, and it did not", True)
    for path in worker.owned:
        if not (Path(worker.target) / path).exists() and path not in changed:
            yield Finding("missing", path, f"its section names {path}, which is not there", True)


# Its runs

def runs_of(worker: _ledger.Worker, check: list[str]) -> list[dict[str, Any]]:
    """The recorded runs of a check in a worker's worktree, oldest first."""
    return [receipt for receipt in _red_runs._receipts(Path(worker.plan), worker.short) if _checks.covers(receipt.get("command"), check)]


def _runs(worker: _ledger.Worker, said: dict[str, Any], changed: list[str]) -> Iterator[Finding]:
    planning, target = Path(worker.plan), Path(worker.target)
    if _checks.inspected(worker.plan, worker.short):
        if not _evidence_text.substantive(said.get("summary")):
            yield Finding("no-evidence", "", "its section asks for an inspection, and its report does not say what it saw")
        return
    now = sight(worker)
    checks = _checks.checks(worker.plan, worker.short)
    for check in checks:
        yield from _ran(worker, check, now, "its section asks for")
    for claim in filter(None, map(_checks.words, said["tests"])):
        if not any(_checks.covers(claim, check) for check in checks):
            yield from _ran(worker, claim, now, "it says that it ran")
    if greens := [run for check in checks for run in runs_of(worker, check)[-1:] if _red_runs._passes(run) and _stands(worker, run, now)]:
        yield from _failed_first(worker, greens, said, changed)
    for row in _journeys.observed(planning, target, worker.short, _journeys.for_section(planning, worker.short)):
        if row["status"] != "passed":
            yield Finding("journey", row["id"], f"the acceptance journey {row['id']} is {row['status']}")
    pair = _compatibility.status(planning, target, worker.short)
    if pair["stage"] not in {None, "complete"}:
        yield Finding("callers", "", f"the check of its callers before and after the change is not recorded{': ' + pair['error'] if pair['error'] else ''}")


def sight(worker: _ledger.Worker) -> dict[str, Any]:
    """What the record of a check would note of a worker's files as they are."""
    return _mutable_inputs.verification_snapshot(Path(worker.plan), Path(worker.target), worker.short)


def _stands(worker: _ledger.Worker, run: dict[str, Any], now: dict[str, Any]) -> bool:
    """Whether a run saw the files as they are, or as they were until a commit that changed none of them."""
    return run["snapshot"] == now or [run["snapshot"], now] == worker.held


def _ran(worker: _ledger.Worker, check: list[str], now: dict[str, Any], who: str) -> Iterator[Finding]:
    shown = _wording.pretty_command(check)
    runs = runs_of(worker, check)
    if not runs:
        yield Finding("not-run", shown, f"{who} `{shown}`, and no recorded run shows it")
    elif not _red_runs._passes(runs[-1]):
        yield Finding("failed", shown, f"`{shown}` did not pass in its last recorded run (exit {runs[-1].get('exit_code')})"
                      + (f": {_wording.brief(why, 400)}" if (why := runs[-1].get("error")) else ""))
    elif not _stands(worker, runs[-1], now):
        yield Finding("stale", shown, f"something changed after `{shown}` passed, so that run shows nothing of the files as they are")


def _failed_first(worker: _ledger.Worker, greens: list[dict[str, Any]], said: dict[str, Any], changed: list[str]) -> Iterator[Finding]:
    """What is open when no check of a section failed before its change, which would show that the change made the difference."""
    planning, target = Path(worker.plan), Path(worker.target)
    changed = [path for path in changed if not path.startswith("../")]
    why = ""
    for waiver in (None, *([said["waiver"]] if len(said["waiver"]) == 2 else [])):  # A reason counts only where no run does.
        for green in greens:
            record = {"verification_result": green, "files_changed": changed, "test_files": [path for path in changed if _recognize_tests.is_test_path(path)]}
            try:
                _red_runs.proof(planning, target, worker.short, record, waiver)
            except _red_runs.RedRunError as exc:
                shown = _wording.pretty_command(green["command"])
                why = str(exc) if exc.code != "missing-red-run" else (
                    f"no recorded run shows `{shown}` failing before the change. This records one in a copy: `"
                    + _wording.shell_command(command("implement-verify", "--planning-dir", worker.plan, "--target-dir", worker.target, "--section", worker.short,
                                                    "--before", worker.base[:12], "--", *green["command"])) + "`. Then record the check passing again")
            else:
                if waiver and waiver[0] == "config":  # The reasons of the other kinds are held against the files and runs.
                    yield Finding("waived", waiver[0], f"it recorded no failing run, and says why: {_wording.brief(waiver[1], 300)}", True, _digest(waiver))
                return
    yield Finding("no-red", "", why)


# Its change

def _checks_nothing(path: Path) -> bool:
    """Whether a file has tests in it, and none that can fail."""
    if not path.is_file() or path.suffix not in CODE or path.stem == "conftest" or not _recognize_tests.is_test_path(path.name):
        return False
    text = TAKEN.sub("", path.read_text(encoding="utf-8", errors="replace")).splitlines()
    lines = [line for line in text if not _integrity.COMMENT.match(line)]
    return any(_integrity.TEST.search(line) or line.lstrip().startswith("def test_") for line in lines) and not any(map(LIKE_COMMENTS.match, text)) and not any(
        _integrity._context(line, match.start()) == "code" for line in lines for kind in (_integrity.ASSERTION, FAILS) for match in kind.finditer(line))


def _change(worker: _ledger.Worker, text: str, changed: Mapping[str, str]) -> Iterator[Finding]:
    here = re.compile(r"(?:/|\\\\?)".join(map(re.escape, Path(worker.worktree).parts[-3:])))
    scripts = {word for check in _checks.checks(worker.plan, worker.short) for word in re.findall(r"[\w:.-]+", " ".join(check))}
    weaker: dict[str, list[dict[str, Any]]] = {}
    for flag in _integrity.weakened(text, scripts):
        weaker.setdefault(flag["path"], []).append(flag)
    for change in _integrity.parse_diff(text):
        added, path = [line for hunk in change.hunks for _, line in hunk.added], _from_target(worker, change.path)
        if any(map(MARKED.match, added)):
            yield Finding("conflict", path, f"{change.path} still holds the marks of a conflict", True, changed[path])
        if any(map(DIRTY.fullmatch, added)):
            yield Finding(HIDDEN, path, f"{path} is a submodule, and no commit in it has what changed there, so that would not come in", True)
        if change.path not in weaker and _checks_nothing(Path(worker.worktree, change.path)):
            yield Finding("empty-test", path, f"no test in {change.path} checks anything", True, changed[path])
        if inside := [line for line in added if here.search(line)]:
            yield Finding("own-path", path, f"{change.path} names a place in this worktree, which goes once the section is in: {_wording.brief(inside[0].strip(), 200)}",
                          True, _digest(inside))
    for path, flags in weaker.items():
        shown = [flag["kind"] + (f" at line {flag['line']}" if flag["line"] else "") for flag in flags]
        yield Finding("weakened", _from_target(worker, path), f"checks in {path} say less than before: {_wording.some(shown, 3)}", True,
                      _digest(sorted(flag.get("id") or f"{flag['kind']} {flag['text']}" for flag in flags)))
    files, project = _change_range.changed_files(Path(worker.worktree), worker.base, None)
    stand_ins: dict[str, list[_changed_file.Finding]] = {}
    for item in _leftovers.judge([file for file in files if not _collisions._owns(worker.leave_out, file.path)], project):
        if item.kind == "placeholder":
            stand_ins.setdefault(item.path, []).append(item)
    for path, items in stand_ins.items():
        yield Finding("stand-in", _from_target(worker, path), f"{path}:{items[0].line} holds a stand-in for real work: {_wording.brief(items[0].text, 100)}", True,
                      _digest(sorted(item.text for item in items)))


def _lost(worker: _ledger.Worker, marked: Collection[str]) -> Iterator[Finding]:
    """What others brought in and is gone again, or stands twice, since a worker has their work in its branch: it can settle a clash with its own
    side alone, or not at all. Files that are `marked` as a conflict say so themselves."""
    root, base, others = Path(worker.worktree), worker.base, "what came in"
    merges = (_provenance.git(root, "log", "--merges", "--first-parent", "--format=%H %P", f"{base}..HEAD") or "").splitlines()
    merge = next((commit for commit, _, *came in map(str.split, merges) if base in came), None)
    if not merge and _provenance.commit_id(root, "MERGE_HEAD") != base:
        return
    with _merge_case.opened(root) as git:
        case = _merge_case.find(git, commit=merge)
        case = replace(case, result=None, sides=(("its own side", case.sides[0][1]), (others, case.sides[1][1])))  # Against the files as they are now.
        sides = [_pr_conflicts._changes(git, case.start, side, "--") for _, side in case.sides]
        unmerged = git.names("diff", "--name-only", "--diff-filter=U", "-z")
        judged, waiting = _pr_conflicts._judged(git, case, _merge_trial.run(git, case, unmerged), sides, _pr_conflicts._on_disk(git, case, sides), None,
                                                  _pr_conflicts._others(git, case, sides), unmerged)
    lost: dict[str, list[str]] = {name: ["it clashes, and nobody has settled it. Change it, or `git add` it if it stays so"]
                                  for name in sorted(waiting) if _from_target(worker, name) not in marked}
    for item in judged["findings"]:
        said = [f"it lost {_wording.plural(side['lost'], 'line')} of {others}: {_wording.some([f'`{line.strip()}`' for line in side['gone']], 3)}"
                for side in item.get("sides", ()) if side["name"] == others and side["gone"]]
        said += [f"it has lines again that {others} had taken out: {_wording.some([f'`{line.strip()}`' for line in side['back']], 3)}"
                 for side in item.get("sides", ()) if side["name"] == others and side["back"]]
        if item["kind"] == "left":
            said += [f"{item['text']}: {_wording.some(item['quoted'])}"]
        elif item["kind"] in {"twice", "both"} or others in item.get("text", ""):
            said += [item["text"] + "".join(f": `{line}`" for line in item["quoted"][:1])]
        if said and item["kind"] != "joined":
            lost.setdefault(item["path"], []).extend(said)
    for path, says in ((path, says) for path, says in lost.items() if not _collisions._owns(worker.leave_out, path)):
        yield Finding("lost", _from_target(worker, path), f"{path} is not what both sides of a merge wanted: {'; '.join(says)}", True, _digest(sorted(says)))


# The commands

def look(run: _ledger.Run, worker: _ledger.Worker) -> list[Finding]:
    """Compare a worker's words with its work, and keep what was found, its files as they were then, and up to which sign of life that counts."""
    seen, found = _worker.pulse(run, worker).seen, compare(run, worker, _packet.told(worker))
    _ledger.change(run, worker.section, found=[{**item.row(), "of": item.of} for item in found], checked=seen.isoformat() if seen else _ledger.now(),
                   seen=_worktree.snapshot(Path(worker.worktree), worker.leave_out))
    return found


def report(args: argparse.Namespace) -> int:
    """A worker says that it is done or cannot go on. The answer names what its files and recorded runs contradict."""
    planning = _storage.resolve_path(args.planning_dir)
    if (mine := _ledger.mine(planning)) is None:
        raise ValueError("Only a worker reports, from the worktree that parallel start or parallel run made for it.")
    run, worker = mine
    if args.status == _packet.BLOCKED and not args.question:
        raise ValueError("Say with --question what keeps you from going on.")
    said = {"status": args.status, "summary": args.summary or "", "files": args.changed, "tests": args.ran, "message": args.message or "",
            "question": args.question or "", "waiver": args.red_waiver or [], "at": _ledger.now()}
    found = compare(run, worker, said) if args.status == _packet.DONE else []
    _storage.write_json(_packet.told_path(worker), {**said, "told": [item.name for item in found]})
    return _output.print_json({"success": not found, "section": worker.section, "open": [item.row() for item in found],
                               "next_action": ("Settle each of these, and report again. If one is meant, say why in --summary." if found else
                                               "You are done: end here." if args.status == _packet.DONE else "End here. The coordinator reads your question.")},
                              1 if found else 0, text=_told_text)


def _told_text(answer: dict[str, Any]) -> list[str]:
    return [*(f"- {item['says']}" for item in answer["open"]), answer["next_action"]]


def accept(run: _ledger.Run, worker: _ledger.Worker, names: Collection[str], reason: str) -> None:
    """Settle mismatches that are as they should be. A run that is missing or failed is settled by a run alone."""
    found = {row["id"]: row for row in worker.found}
    for name in names:
        if name not in found:
            raise ValueError(f"{worker.section} has no open mismatch {name}: {', '.join(found) or 'none is open'}.")
        if not found[name]["judged"]:
            raise ValueError(f"No reason settles {name}: {found[name]['says']}. Send it back with parallel resume.")
    if not _evidence_text.substantive(reason):
        raise ValueError("Say with --reason why this is as it should be.")
    with _ledger.edit(run) as saved:
        kept = saved.workers[worker.section]
        kept.accepted |= {name: reason.strip() for name in names}
        kept.settled |= {name: found[name]["of"] for name in names}
        kept.found = [row for row in kept.found if row["id"] not in names]


def check(args: argparse.Namespace) -> int:
    """Hold what the workers say against what they did, or settle a mismatch with a reason."""
    with _ledger.coordinate(args) as run:
        chosen = [run.worker(args.section)] if args.section else run.open_workers
        if args.section and not chosen[0].open:
            raise ValueError(f"{chosen[0].section} is in already.")
        if args.accept:
            if not args.section:
                raise ValueError("Say with --section whose mismatch this is.")
            if not chosen[0].found:  # Its worker was told, and nobody here looked yet.
                look(run, chosen[0])
            accept(run, chosen[0], args.accept, args.reason or "")
        rows = []
        for worker in chosen:
            try:
                found = worker.found if args.accept else [{**item.row(), "of": item.of} for item in look(run, worker)]
            except (OSError, ValueError) as exc:  # It keeps nothing from the others.
                found = [{"id": "unread", "says": f"it cannot be held against its files: {exc}", "judged": False}]
            rows.append({"section": worker.section, "open": [{key: value for key, value in row.items() if key != "of"} for row in found]})
        good = not any(row["open"] for row in rows)
        return _output.print_json({"success": good, "sections": rows}, 0 if good else 1, text=_check_text)


def _check_text(answer: dict[str, Any]) -> list[str]:
    lines = []
    for row in answer["sections"]:
        lines += [f"{row['section']}: {'' if row['open'] else 'nothing is open'}", *(f"  {item['id']}: {item['says']}" for item in row["open"])]
    return lines or ["Nothing is handed out."]
