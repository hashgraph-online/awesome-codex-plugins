"""Build and offline-verify in-toto statements binding Forge evidence to a Git tree."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import posixpath
import re
import shlex
import subprocess

from ..changes import git_listing
from ..checks import mutable_inputs
from ..checks.red_runs import precedes
from ..checks.verification import NO_VERDICT
from ..core import output, readable_run, storage, tool_files
from ..core.policy import DEFERRED_REVIEW, EVIDENCE_DIRS, PRODUCT
from ..detached.handoff_wire import reject_json_constant
from ..implement.actions import uncovered_deferrals
from ..team.team_git import _REPOSITORY_ENV, _object
from .attestation_records import (BUILDER_ID, PREDICATE_TYPE, PREDICATE_V1, SCHEMAS, EvidenceError, Records, collect,
                                  finishes_before_start, is_link, moment, plan_files, predicate_errors, red_time,
                                  run_start)
from .json_schema import pointer

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
# GitHub's predicate limit; statements are untrusted input and are read as data only.
STATEMENT_LIMIT = 16 * 1024 * 1024
# Forge nests about eight levels; the bound keeps every later walk of hostile input off the recursion limit.
STATEMENT_DEPTH = 64
# attest-build writes statements here; Forge-era ones under the other evidence folder still verify.
EVIDENCE = EVIDENCE_DIRS[0]
# actions/attest splits `subject-path` on commas and line breaks and expands globs, so names stay literal.
STATEMENT_NAME = re.compile(r"[A-Za-z0-9._/-]+")
NAME_RULE = "Signing needs statement names of letters, digits, '.', '_', '-' and '/'"
RUN_TIMES = {"captured": ("started_at", "finished_at"), "declared": ("recorded_at",), "attestation": ("completed_at",),
             "inspection": ("completed_at",)}
REGULAR_FILES = (b"100644", b"100755")
PATHSPEC_ENV = {"GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"}
RECAPTURE = "capture integration with implement-verify without --section, commit changed records, then build again."


def statement_name(planning_path: str) -> str:
    """Where attest-build commits a plan's statement, relative to the target."""
    return f"{EVIDENCE}/{planning_path}.intoto.json"


def _run_git(target: Path, *args: str, data: bytes | None = None, literal: bool = True,
             environment: dict[str, str] | None = None, timeout: float = 60) -> subprocess.CompletedProcess:
    """Git in `target` only: no inherited repository, pathspec setting, prompt, lazy fetch, replacement, lock refresh
    or glob. Pass `literal=False` for commands that take paths, not pathspecs, and refuse any pathspec setting,
    `environment` for variables the caller sets itself, such as a temporary `GIT_INDEX_FILE`, which win over the
    prompt and lazy-fetch settings above them, and `timeout`, in seconds, for a command that may need more than a
    minute."""
    env = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV and key not in PATHSPEC_ENV}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    env.update(environment or {})
    if literal:
        env["GIT_LITERAL_PATHSPECS"] = "1"
    try:
        return subprocess.run(["git", "--no-optional-locks", "--no-replace-objects", *args],
                              cwd=storage.looked_up(target), input=data, capture_output=True, timeout=timeout, env=env,
                              check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise EvidenceError("not-git", f"Cannot run git: {exc}") from exc


def _failed(result: subprocess.CompletedProcess, command: str) -> EvidenceError:
    detail = result.stderr.decode(errors="replace").strip() or f"exit code {result.returncode}"
    return EvidenceError("not-git", f"git {command} failed: {detail}")


def _command(args: tuple[str, ...]) -> str:
    """The Git command `args` run: the first argument past global options, such as --attr-source, and the values
    `-c` and `-C` take."""
    rest = iter(args)
    for arg in rest:
        if arg in ("-c", "-C"):
            next(rest, None)
        elif not arg.startswith("-"):
            return arg
    return args[0]


def _git(target: Path, *args: str, data: bytes | None = None, environment: dict[str, str] | None = None) -> bytes:
    result = _run_git(target, *args, data=data, environment=environment)
    if result.returncode:
        raise _failed(result, _command(args))
    return result.stdout


def _ignored(target: Path, path: str) -> bool:
    """Whether Git ignores `path`, so `git add -A` would leave a new statement out of the commit."""
    result = _run_git(target, "check-ignore", "-q", "--", path, literal=False)
    if result.returncode not in (0, 1):
        raise _failed(result, "check-ignore")
    return result.returncode == 0


def _hash_tree(target: Path, body: bytes) -> str:
    """Hash tree bytes without storing them; --literally skips fsck rules, such as the one against a symlinked
    .gitignore, that would refuse trees Git already holds."""
    return _git(target, "hash-object", "--literally", "-t", "tree", "--stdin", data=body).decode().strip()


def _toplevel(folder: Path) -> Path:
    return Path(os.fsdecode(_git(folder, "rev-parse", "--show-toplevel").removesuffix(b"\n"))).resolve()


def _repository(target: Path) -> None:
    try:
        root = _toplevel(target)
    except EvidenceError as exc:
        raise EvidenceError("not-git", f"Target must be a Git work tree: {exc}") from exc
    if root != target.resolve():
        raise EvidenceError("not-git", f"Target must be the work tree root: {root}")
    try:
        _git(target, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    except EvidenceError as exc:
        raise EvidenceError("not-git", f"Target has no commit yet: {target}") from exc


def _without_statements(target: Path, tree: str, prefix: str = "") -> str | None:
    """Hash `tree` without statement files, dropping emptied folders as Git does; nothing is stored."""
    rows, changed = [], False
    for entry in filter(None, _git(target, "ls-tree", "-z", tree).split(b"\0")):
        header, name = entry.split(b"\t", 1)
        mode, kind, oid = header.split(b" ")
        path = prefix + os.fsdecode(name)
        if kind == b"tree" and any(f"{folder}/".startswith(f"{path}/") or path.startswith(f"{folder}/")
                                   for folder in EVIDENCE_DIRS):
            child = _without_statements(target, oid.decode(), f"{path}/")
            changed |= child != oid.decode()
            if child is None:
                continue
            oid = child.encode()
        elif kind != b"tree" and mutable_inputs.is_statement(path):
            if mode not in REGULAR_FILES:  # A link or submodule here would leave the attested tree unseen.
                raise EvidenceError("invalid-evidence-path", f"Statements must be regular files, not links or "
                                                             f"submodules: {path}")
            changed = True
            continue
        rows.append((mode, name, oid))
    if not changed:
        return tree
    if not rows:
        return None
    return _hash_tree(target, b"".join(mode.lstrip(b"0") + b" " + name + b"\0" + bytes.fromhex(oid.decode())
                                       for mode, name, oid in rows))


def source_tree(target: Path) -> str:
    """The tree of HEAD without statements in either evidence folder: what a committed statement attests."""
    head = _git(target, "rev-parse", "HEAD^{tree}").decode().strip()
    return _without_statements(target, head) or _hash_tree(target, b"")


def dirty_paths(target: Path) -> list[str]:
    """Changed, untracked or status-hidden paths in `target` other than statements and untracked `__pycache__` bytecode;
    a rename names both of its paths. EvidenceError where Git cannot read the whole tree: status says nothing of it."""
    try:
        git_listing.refuse_unseen(target)
    except OSError as exc:
        raise EvidenceError("unreadable-worktree", f"Changes in the checkout may go unseen: {exc}") from exc
    except ValueError as exc:
        raise EvidenceError("not-git", f"git ls-files failed: {exc}") from exc
    status = _git(target, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all",
                  "--ignore-submodules=none", "--", ".")
    entries = [(entry[:2], os.fsdecode(entry[3:])) for entry in status.split(b"\0") if entry]
    # A clean checkout lacks the bytecode a test run caches, which Python loads only for the source beside it.
    paths = [path for state, path in entries if not (state == b"??" and tool_files.cached_bytecode(path))]
    # Skip-worktree (S) and assume-unchanged (lowercase) entries hide edits from status.
    paths += [os.fsdecode(entry[2:]) for entry in _git(target, "ls-files", "-v", "-z").split(b"\0")
              if entry[:1] == b"S" or entry[:1].islower()]
    return sorted({path for path in paths if not mutable_inputs.is_statement(path)})


def _committed_records(target: Path, names: list[str]) -> dict[str, tuple[str, str]]:
    """Mode and blob of each committed record, listed by folder so long plans fit any command line."""
    folders = sorted({posixpath.dirname(name) or "." for name in names})
    listed = {}
    for entry in filter(None, _git(target, "ls-files", "-s", "-z", "--", *folders).split(b"\0")):
        header, name = entry.split(b"\t", 1)
        mode, blob, _ = header.decode().split(" ")
        listed[os.fsdecode(name)] = (mode, blob)
    return {name: listed[name] for name in names if name in listed}


def _converted_records(target: Path, committed: dict[str, tuple[str, str]]) -> list[str]:
    """Committed files whose bytes differ from their blobs: Git converts them, such as line endings, on checkout."""
    files = [name for name, (mode, _) in committed.items() if mode != "120000"]
    if not files:
        return []
    # Record names passed the schema, so none holds a line break.
    hashed = _git(target, "hash-object", "--no-filters", "--stdin-paths",
                  data=b"".join(os.fsencode(name) + b"\n" for name in files)).split()
    return [name for name, blob in zip(files, hashed) if blob.decode() != committed[name][1]]


def _strings(value, where: str = ""):
    """Each string in `value` with its JSON pointer."""
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, (dict, list)):
        for key, item in value.items() if isinstance(value, dict) else enumerate(value):
            yield from _strings(item, pointer(where, key))


def _private_paths(value, roots: tuple[str, ...]) -> list[str]:
    """JSON pointers of strings that name this checkout or the home folder; statements get published."""
    return [pointer for pointer, text in _strings(value) if any(root in text for root in roots)]


def private_path_warnings(value, target: Path) -> list[str]:
    """A `private-path` warning per string of `value` naming `target` or the home folder."""
    try:
        homes = [Path.home()]
    except RuntimeError:  # No home folder is known.
        homes = []
    roots = tuple(str(path) for path in (target, *homes) if len(path.parts) > 2)
    return [f"private-path: {pointer}" for pointer in _private_paths(value, roots)]


def statement_bytes(statement: dict) -> bytes:
    """The one form statements are written in on every platform: sorted keys, two-space indent, ASCII, LF."""
    return (json.dumps(statement, indent=2, sort_keys=True) + "\n").encode("ascii")


def _refuse(code: str, message: str, **details) -> int:
    return output.print_json({"success": False, "error_code": code, "error": message, **details}, 1)


def _forge_version() -> str | None:
    from ..install.doctor import release_version

    return release_version(storage.current_plugin_root(), [])


def build(args) -> int:
    from ..implement import state
    from ..checks import verification

    try:
        planning = storage.resolve_path(args.planning_dir)
        target = mutable_inputs.target_directory(planning, getattr(args, "target_dir", None))
        _repository(target)
        if dirty := dirty_paths(target):
            return _refuse("dirty-worktree", "Commit or remove changes other than statements, and clear index flags "
                                             "that hide them.", paths=dirty)
        plan_files(planning, target)
        planning_path = planning.resolve().relative_to(target).as_posix()
        if not STATEMENT_NAME.fullmatch(planning_path):
            return _refuse("invalid-evidence-path", f"{NAME_RULE}; rename the planning folder: {planning_path}")
        destination = target / statement_name(planning_path)
        if any(is_link(path) for path in (destination, *destination.parents) if path.is_relative_to(target)):
            return _refuse("invalid-evidence-path", f"Write statements to real folders, never through links: {destination}")
        if _ignored(target, evidence_path := destination.relative_to(target).as_posix()):
            return _refuse("invalid-evidence-path", f"Git ignores {evidence_path}, so it would not be committed: "
                                                    f"git check-ignore -v {evidence_path} names the rule. Anchor "
                                                    f"it, such as /planning/, or add !/{EVIDENCE}/** after it.")
        status = state.implementation_recording_status(planning, target_dir=target)
        if unproven := status["unproven_sections"]:
            return _refuse("unproven-sections", "Blocked and disputed sections are unproven, never finished: "
                                                + "; ".join(readable_run.unproven_summary(section, entry) for section, entry in unproven.items())
                                                + f". Report them and ask the user to rule: {state.RULING}.",
                           unproven_sections=unproven)
        if not status["sections_recorded_complete"]:
            carried = status.get("carried_sections")
            return _refuse("incomplete-sections", "Every manifest section needs a current record. Record and build "
                                                  "in the checkout where the sections ran: records bind its paths."
                                                  + (" status leads through recording the carried ones here." if carried else ""),
                           remaining_sections=status["remaining_sections"], pending_sections=status["pending_sections"],
                           **({"carried_sections": carried} if carried else {}))
        integration = verification.integration_report(planning, target)
        if (outcome := integration["outcome"]) in ("failed", "timed_out"):
            return _refuse("failed-integration", f"The integration run {outcome.replace('_', ' ')}: fix it, then {RECAPTURE}")
        if not integration["success"]:
            reason = "No integration run is recorded." if outcome == "missing" else integration["error"]
            return _refuse("stale-integration", f"{reason} To bind the current tree, {RECAPTURE}")
        collected = collect(planning, target)
        if collected["finish_review"] is None:
            return _refuse("missing-finish-review", "Save the Finish rulings under the last section first: "
                                                    f"implement-progress --planning-dir {shlex.quote(str(planning))} "
                                                    f"--section {collected['plan']['sections'][-1]} --stage review "
                                                    "--notes 'Whole-change rulings: {model}: {rulings}'")
        tree = source_tree(target)
        predicate = {"builder": {"id": BUILDER_ID, "version": _forge_version()}, "built_at": storage.now_iso(),
                     "source": {"tree": tree, "planning_path": planning_path}, **collected}
        statement = {"_type": STATEMENT_TYPE, "subject": [{"name": "source", "digest": {"gitTree": tree}}],
                     "predicateType": PREDICATE_TYPE, "predicate": predicate}
        if errors := statement_errors(statement):
            return _refuse("invalid-predicate", "The collected evidence fails verification.", errors=errors)
        names = list(collected["records"])
        committed = _committed_records(target, names)
        if committed and (untracked := sorted(set(names) - set(committed))):
            return _refuse("untracked-record", "Commit every record or none; CI cannot recheck part of a planning folder.",
                           paths=untracked)
        if converted := _converted_records(target, committed):
            return _refuse("converted-record", "Git converts these records on checkout, so CI would hash other bytes. "
                                               "Mark the planning folder -text in .gitattributes and check it out again.",
                           paths=converted)
        storage.write_bytes(destination, statement_bytes(statement))
    except EvidenceError as exc:
        return _refuse(exc.code, str(exc))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return _refuse("invalid-record", str(exc))
    return output.print_json({"success": True, "statement_path": str(destination), "tree": tree,
                              "sections": list(collected["sections"]),
                              "warnings": private_path_warnings(predicate, target)})


def _passed(run: dict) -> bool:
    return run["outcome"] == "passed" and (run["kind"] != "captured" or run["exit_code"] == 0)


def _runs(predicate: dict):
    """Each run the schema defines, with its JSON pointer."""
    yield "/integration", predicate["integration"]
    for name, entry in predicate["sections"].items():
        where = pointer("/sections", name)
        yield f"{where}/green", entry["green"]
        for field in ("red", "late_red"):
            yield from ((pointer(f"{where}/{field}", index), run) for index, run in enumerate(entry[field]))


def _times(predicate: dict, v1: bool):
    """Each time the schema defines, with its JSON pointer; fields it leaves open, such as extensions and every
    section field v1 does not define, stay unread."""
    yield "/built_at", predicate["built_at"]
    yield "/finish_review/recorded_at", predicate["finish_review"]["recorded_at"]
    for name, entry in predicate["sections"].items():
        where = pointer("/sections", name)
        yield f"{where}/recorded_at", entry["recorded_at"]
        if not v1:
            yield from ((f"{pointer(f'{where}/reanchors', index)}/reanchored_at", item["reanchored_at"])
                        for index, item in enumerate(entry.get("reanchors", [])))
    for where, run in _runs(predicate):
        yield from ((f"{where}/{key}", run[key]) for key in RUN_TIMES[run["kind"]] if run.get(key) is not None)


def _time_errors(predicate: dict, v1: bool) -> list[str]:
    """Times the schema's pattern admits but the calendar does not, such as month 13, then runs timed backwards."""
    errors = []
    for where, text in _times(predicate, v1):
        try:
            moment(text)
        except ValueError as exc:
            errors.append(f"invalid-time: {where}: {exc}")
    return errors or [f"invalid-time: {where}: finishes before it starts"
                      for where, run in _runs(predicate) if finishes_before_start(run)]


def _repeated(names: list[str]) -> list[str]:
    """Each name listed more than once, in order of first appearance."""
    return [name for name, count in Counter(names).items() if count > 1]


# v1 collection, before the red-run gate, still lifted these exits as reds, so v1 statements may hold them.
LIFTED_BEFORE_GATE = frozenset({125, 130})


def known_type(statement) -> str | None:
    """The statement's predicate type when this release reads it, else None."""
    kind = statement.get("predicateType") if isinstance(statement, dict) else None
    return kind if isinstance(kind, str) and kind in SCHEMAS else None


def is_v1(statement: dict) -> bool:
    """Whether a statement is v1, built before the red-run gate, and so read by v1's rules."""
    return statement.get("predicateType") == PREDICATE_V1


def new_report(statement: str) -> dict:
    """A statement's verify report before any check. `predicate_type` names the type verified, the one signing gives
    the predicate, since v1 statements stay verifiable beside v2 ones."""
    return {"statement": statement, "predicate_type": None, "errors": [], "warnings": [], "records_checked": False}


def red_gate(entry: dict, v1: bool) -> tuple[bool, dict | None]:
    """A section's pre-gate label and waiver; one without `pre_gate` reads as pre-gate. v1 statements predate the
    gate, so the fields v1 does not define, `pre_gate` and `waiver`, go unread."""
    return (True, None) if v1 else (entry.get("pre_gate", True), entry.get("waiver"))


def collected_before_gate(entry: dict, v1: bool) -> bool:
    """Whether a release before the red-run gate collected the section, as every v1 section and any without
    `pre_gate`: it ordered reds by their exact time and lifted exits 125 and 130 as reds."""
    return v1 or "pre_gate" not in entry


def red_findings(name: str, entry: dict, *, v1: bool) -> tuple[list[str], list[str]]:
    """Errors and warnings about a section's red run: its green reruns a captured red of the same check on another
    tree (any captured red, for a manual green), or a waiver stands in. Pre-gate sections only warn."""
    (pre_gate, waiver), green = red_gate(entry, v1), entry["green"]
    captured = green["kind"] == "captured"
    pairing = [red for red in entry["red"]
               if red["kind"] == "captured" and (not captured or red["command"] == green["command"])]
    same = [red for red in pairing if captured and red["source_digest"] == green["source_digest"]]
    errors, findings = [], []
    verdictless = [red for red in entry["red"] + entry["late_red"] if red["kind"] == "captured"
                   and (red["exit_code"] in NO_VERDICT or red["outcome"] != "failed")]
    lifted = collected_before_gate(entry, v1)
    if any(not (lifted and red["exit_code"] in LIFTED_BEFORE_GATE and red["outcome"] == "failed") for red in verdictless):
        errors.append(f"invalid-red: {name} has a red run that passed or gave no verdict")
    elif verdictless:
        findings.append(f"invalid-red: {name} has a red run that gave no verdict")
    if waiver is not None and pre_gate:
        errors.append(f"invalid-waiver: {name} is pre-gate yet records a waiver")
    if waiver is not None and waiver["kind"] == "manual" and captured:
        errors.append(f"invalid-waiver: {name} waives a captured green as manual")
    if same:
        findings.append(f"unchanged-since-red: {name}")
    # Before the gate any red counted, a declared one included.
    if waiver is None and not (entry["red"] if pre_gate else [red for red in pairing if red not in same]):
        findings.append(f"no-red-run: {name}")
    if pre_gate:
        return errors, [f"{finding} (pre-gate)" for finding in findings]
    return errors + findings, []


def statement_errors(statement) -> list[str]:
    """Check a statement on its own: envelope, schema and the evidence chain it claims."""
    if not isinstance(statement, dict) or statement.get("_type") != STATEMENT_TYPE:
        return [f"invalid-statement: _type must be {STATEMENT_TYPE}"]
    if (predicate_type := known_type(statement)) is None:
        return [f"invalid-statement: predicateType must be {PREDICATE_TYPE} or {PREDICATE_V1}"]
    predicate, v1 = statement.get("predicate"), is_v1(statement)
    if found := predicate_errors(predicate, predicate_type):
        return [f"schema: {error}" for error in found]
    if found := _time_errors(predicate, v1):
        return found
    subjects = statement.get("subject")
    # Any other subject or digest would be a claim nothing here checks.
    one_tree = (isinstance(subjects, list) and len(subjects) == 1 and isinstance(subjects[0], dict)
                and subjects[0].get("digest") == {"gitTree": predicate["source"]["tree"]})
    errors = [] if one_tree else ["subject-mismatch: need one subject whose only digest is gitTree, equal to source.tree"]
    plan, entries = predicate["plan"], predicate["sections"]
    # Repeats would multiply the work of anything that pairs requirements with sections, such as a certificate.
    errors += [f"duplicate-requirement: {requirement}" for requirement in _repeated(plan["requirements"])]
    errors += [f"duplicate-section: {name}" for name in _repeated(plan["sections"])]
    errors += [f"duplicate-requirement: {requirement} in {name}" for name, entry in entries.items()
               for requirement in _repeated(entry["requirements"])]
    listed = set(plan["sections"])
    errors += [f"unbuilt-section: {name}" for name in plan["sections"] if name not in entries]
    errors += [f"unknown-section: {name}" for name in entries if name not in listed]
    covered = {requirement for entry in entries.values() for requirement in entry["requirements"]}
    errors += [f"uncovered-requirement: {requirement}" for requirement in plan["requirements"] if requirement not in covered]
    errors += [f"unknown-requirement: {requirement}" for requirement in sorted(covered - set(plan["requirements"]))]
    # A deferred section had no fresh review: only the Finish rulings, saved after its record by a review that ran,
    # cover it, by declaring it right after the model as Finish's own gate requires.
    review = predicate["finish_review"]
    body = review["rulings"] if review["model"] is None else f"{review['model']}: {review['rulings']}"
    deferred = {name: entry["recorded_at"] for name, entry in entries.items() if entry["review"] == DEFERRED_REVIEW}
    errors += [f"uncovered-deferred-review: {name}"
               for name in uncovered_deferrals(deferred, body if review["reviewed"] else None, review["recorded_at"])]
    if not _passed(predicate["integration"]):
        errors.append("failed-integration: the integration run did not pass")
    finish = run_start(predicate["integration"])
    for name, entry in entries.items():
        if not _passed(entry["green"]):
            errors.append(f"failed-green: {name}")
        start = moment(run_start(entry["green"]) or entry["recorded_at"])
        exact = entry["green"]["kind"] == "captured" or collected_before_gate(entry, v1)
        if any(not precedes(moment(red_time(red)), start, exact) for red in entry["red"]):
            errors.append(f"red-after-green: {name}")
        if any(precedes(moment(red_time(red)), start, exact)
               or not (finish and moment(red_time(red)) <= moment(finish)) for red in entry["late_red"]):
            errors.append(f"late-red-out-of-order: {name} has a late red run outside its green and integration runs")
        errors += red_findings(name, entry, v1=v1)[0]
    return errors


def _digest_errors(records: dict, target: Path) -> list[str]:
    reader, errors = Records(target), []
    for name, digest in records.items():
        path = target / name
        if not os.path.lexists(path):
            errors.append(f"missing-record: {name}")
            continue
        try:
            if hashlib.sha256(reader.read(path)).hexdigest() != digest:
                errors.append(f"record-digest-mismatch: {name}")
        except EvidenceError as exc:
            errors.append(f"{exc.code}: {exc}")
    return errors


def _recollect_errors(predicate: dict, target: Path, planning: Path) -> list[str]:
    try:
        recollected = collect(planning, target)
    except (EvidenceError, OSError, ValueError) as exc:
        return [f"recollect-failed: {exc}"]
    # Fields Forge does not collect, such as extensions, are ignored; every collected field must match.
    errors = []
    for key, value in recollected.items():
        claimed = predicate.get(key)
        if claimed == value:
            continue
        if isinstance(claimed, dict) and isinstance(value, dict):
            # Name the differing entry, such as one section or record, rather than the whole field.
            errors += [f"recollect-mismatch: {key}/{name}" for name in sorted(claimed.keys() | value.keys())
                       if name not in claimed or name not in value or claimed[name] != value[name]]
        else:
            errors.append(f"recollect-mismatch: {key}")
    return errors


def _finite(text: str) -> float:
    """A JSON number; one past the float range, such as 1e999, would read as infinity, which JSON forbids."""
    if not math.isfinite(value := float(text)):
        raise ValueError(f"number out of range: {text}")
    return value


def _depth(value) -> int:
    """How deeply `value` nests, counted without recursion so hostile input cannot exhaust the stack."""
    deepest, pending = 0, [(value, 1)]
    while pending:
        item, depth = pending.pop()
        if isinstance(item, (dict, list)):
            deepest = max(deepest, depth)
            pending += [(child, depth + 1) for child in (item.values() if isinstance(item, dict) else item)]
    return deepest


def read_regular(path: Path, limit: int) -> bytes:
    """At most `limit` bytes of the regular file at `path`; a link, folder or larger file is refused unread."""
    if not os.path.lexists(storage.looked_up(path)):
        raise ValueError("no such file")
    if is_link(path) or not path.is_file():
        raise ValueError("not a regular file")
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"larger than {limit} bytes")
    return data


def load_statement(data: bytes):
    """Parse untrusted statement bytes within the size and nesting bounds."""
    if len(data) > STATEMENT_LIMIT:
        raise ValueError(f"larger than {STATEMENT_LIMIT} bytes")
    # Repeated keys, NaN or 1e999 would let another parser read a statement other than the one checked here.
    statement = json.loads(data, object_pairs_hook=_object, parse_constant=reject_json_constant, parse_float=_finite)
    if _depth(statement) > STATEMENT_DEPTH:
        raise ValueError(f"nested deeper than {STATEMENT_DEPTH} levels")
    return statement


def verify_statement(path: Path, target: Path, *, require_records: bool = False,
                     data: bytes | None = None) -> tuple[dict, dict | None]:
    """Verify the statement at `path`, or `data` already read for it, such as one a certificate embeds."""
    report = new_report(str(path))
    try:
        statement = load_statement(read_regular(path, STATEMENT_LIMIT) if data is None else data)
    except (OSError, ValueError, RecursionError) as exc:
        report["errors"].append(f"invalid-statement: {exc}")
        return report, None
    errors, warnings = report["errors"], report["warnings"]
    errors += statement_errors(statement)
    report["predicate_type"] = known_type(statement)
    if errors:
        return report, None
    predicate, v1 = statement["predicate"], is_v1(statement)
    warnings += [warning for name, entry in predicate["sections"].items()
                 for warning in red_findings(name, entry, v1=v1)[1]]
    if (tree := source_tree(target)) != predicate["source"]["tree"]:
        errors.append(f"tree-mismatch: statement binds {predicate['source']['tree']}, HEAD has {tree}: verify at the "
                      "commit that last changed the statement, or rebuild it for this one")
    errors += [f"dirty-worktree: {name}" for name in dirty_paths(target)]
    strict = errors if require_records else warnings
    planning = target / predicate["source"]["planning_path"]
    if not planning.is_dir():
        strict.append(f"records-not-checked: {predicate['source']['planning_path']} is not in the checkout")
        return report, statement
    errors += _digest_errors(predicate["records"], target)
    version = _forge_version()
    if (built := predicate["builder"]["version"]) != version:
        strict.append(f"recollect-skipped: built by {PRODUCT} {built}, running {version}; rebuild with "
                      f"{PRODUCT} {version} or verify with {PRODUCT} {built}")
    elif not errors:
        # This release builds only the current predicate type, so a statement naming it as builder carries that type.
        errors += [] if statement["predicateType"] == PREDICATE_TYPE else ["recollect-mismatch: predicateType"]
        errors += _recollect_errors(predicate, target, planning)
        report["records_checked"] = True
    return report, statement


def _changed_statements(target: Path, revision: str) -> list[Path]:
    """Statements present at HEAD that differ from the merge base; renames count as additions."""
    if revision.startswith("-"):
        raise EvidenceError("invalid-revision", f"Not a revision: {revision}")
    try:
        base = _git(target, "merge-base", revision, "HEAD").decode().strip()
    except EvidenceError as exc:
        raise EvidenceError("invalid-revision", f"No merge base with {revision}: {exc}; fetch the full history, such "
                                                "as fetch-depth: 0 in actions/checkout") from exc
    names = _git(target, "diff-tree", "-r", "-z", "--name-only", "--no-renames", "--diff-filter=d", base, "HEAD",
                 "--", *EVIDENCE_DIRS).split(b"\0")
    paths = [os.fsdecode(name) for name in names if mutable_inputs.is_statement(os.fsdecode(name))]
    # CI passes these names on to signing steps, which would split or expand them.
    if unsafe := [path for path in paths if not STATEMENT_NAME.fullmatch(path)]:
        raise EvidenceError("invalid-statement-path", f"{NAME_RULE}: {unsafe!r}")
    return [target / path for path in paths]


def checkout(target_dir: str | None) -> Path:
    """The work tree root named by `target_dir`, or holding the current directory; it must have a commit."""
    target = storage.real_path(target_dir or _toplevel(Path.cwd()))
    _repository(target)
    return target


def verify(args) -> int:
    try:
        target = checkout(getattr(args, "target_dir", None))
        # A named statement is checked as given: a link there fails like a link from the tree.
        paths = ([storage.absolute_path_no_follow(args.statement)] if args.statement is not None
                 else _changed_statements(target, args.changed_since))
        results = [verify_statement(path, target, require_records=args.require_records) for path in paths]
    except EvidenceError as exc:
        return _refuse(exc.code, str(exc))
    reports = [report for report, _ in results]
    statements = [statement for _, statement in results if statement is not None]
    success = all(not report["errors"] for report in reports)
    if success and getattr(args, "predicate_output", None) and statements:
        if len(statements) > 1:
            return _refuse("predicate-output", "--predicate-output signs one statement; split the push.",
                           statements=reports)
        try:
            storage.write_json(storage.resolve_path(args.predicate_output), statements[0]["predicate"])
        except OSError as exc:
            return _refuse("predicate-output", f"Cannot write the predicate: {exc}", statements=reports)
    return output.print_json({"success": success, "statements": reports}, 0 if success else 1)
