"""The `direct` command: take a small change through its stages, from a failing check to the review of the whole change."""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..checks import mutable_inputs, verification
from ..core import managed_path, output, recognize_tests, storage, wording
from ..core.command_args import command
from ..project import questions
from . import direct, state_first

REQUEST = "request.md"
ARCHIVE = "implementation/direct-record.json"
CAPTURED = ("red", "baseline", "green", "integration")
RULINGS = ("Whole-change rulings: ", "Not reviewed: ")
UNRUNNABLE = (126, 127)  # POSIX shells, and Forge when a command cannot spawn, report a check that never ran.
CRITERIA = [
    "Git work tree: scope is measured against the tree Direct starts from",
    "one owner: no team coordination is configured",
    ("the request names no risk term, schema, public contract or interface, risk: tag or REQ ID; camelCase names "
     "count word by word"),
    f"at most {direct.LINE_LIMIT} changed lines, no risk-term path and no binary change, checked at every stage",
]


def _scope_problem(measured: dict[str, Any]) -> str:
    reasons = [f"{measured['lines']} changed lines exceed {direct.LINE_LIMIT}"] if measured["lines"] > direct.LINE_LIMIT else []
    if measured["risky_paths"]:
        reasons.append(f"risk-term paths: {', '.join(measured['risky_paths'])}")
    if measured["binary_paths"]:
        reasons.append(f"binary paths, whose lines Git cannot count or show: {', '.join(measured['binary_paths'])}")
    return (f"The change outgrew Direct ({'; '.join(reasons)}). Convert in place with --stage convert; "
            f"{direct.SECTION} of the new state-first plan keeps this work.")


def _problem(args: argparse.Namespace, argv: list[str]) -> str | None:
    stage = args.stage
    if args.command_argv and args.command_argv[0] != "--":
        return "Separate the check from the options with --."
    if stage in CAPTURED and not argv:
        return f"{stage} needs its check after --, e.g. direct --planning-dir <dir> --stage {stage} -- python -m pytest tests/test_labels.py"
    if argv and stage not in CAPTURED:
        return f"{stage} takes no check; only {', '.join(CAPTURED)} capture one."
    if stage != "start" and (args.request or args.target_dir):
        return "--request and --target-dir belong to start."
    if args.notes and stage in ("start", "convert"):
        return f"--notes belongs to the stages that record it: {', '.join((*CAPTURED, 'review'))}."
    if stage == "start" and not (args.request or "").strip():
        return "start needs --request with the change, verbatim."
    if stage == "review" and not (args.notes or "").strip().startswith(RULINGS):
        return "review needs --notes 'Whole-change rulings: <model>: <rulings>' or 'Not reviewed: <reason>'."
    if args.allowance_seconds is not None and not argv:
        return "--allowance-seconds applies to a captured check after --."
    return state_first.timeout_problem(args.timeout)


def run(args: argparse.Namespace) -> int:
    planning_dir = storage.resolve_path(args.planning_dir)
    argv = state_first.after_separator(args.command_argv)
    if problem := _problem(args, argv):
        return state_first.failure(planning_dir, "direct-stage", problem)
    if args.stage == "start":
        return _start(args, planning_dir)
    if state_first.active(planning_dir):
        return state_first.redirect(planning_dir)
    if not direct.active(planning_dir):
        return state_first.failure(planning_dir, "direct-record", f"{planning_dir} holds no Direct record; begin with "
                                   "direct --stage start --request '<the change>'.")
    if args.stage != "convert" and (waits := questions.stopping(planning_dir)):
        return state_first.failure(planning_dir, "direct-waiting", f"{args.stage} waits: {waits}")
    try:
        with verification.verification_lock(planning_dir):
            record = direct.load(planning_dir)
            outcome = (_convert(planning_dir, record) if args.stage == "convert"
                       else _review(args, planning_dir, record) if args.stage == "review"
                       else _capture(args, planning_dir, record, argv))
        # A passing review's usage lines read transcripts once the lock is released.
        return outcome() if callable(outcome) else outcome
    except TimeoutError as exc:
        return state_first.failure(planning_dir, "direct-busy", state_first.busy_message(exc))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return state_first.failure(planning_dir, "direct-record", str(exc))


def _start(args: argparse.Namespace, planning_dir: Path) -> int:
    from ..plan import gates
    from ..team import team

    request = args.request.strip()
    target = storage.resolve_path(args.target_dir or os.getcwd())
    if existing := state_first.existing_plan(planning_dir):
        # Loose plan files or a damaged record block Direct too, but give status no run to read.
        reads = gates.run_internal_gate("status", ["status", "--path", str(planning_dir)])["success"]
        return state_first.failure(planning_dir, "direct-existing-plan", f"{planning_dir} already holds {existing}; "
                                   f"{'resume with status, or ' if reads else ''}start Direct in a new planning directory.")
    try:
        inside = direct.run_git(target, "rev-parse", "--is-inside-work-tree").strip()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        inside = str(exc)
    if inside != "true":  # Git answers "false" inside .git or a bare repository.
        return state_first.failure(planning_dir, "direct-git", f"Direct measures scope with Git, and {target} is not "
                                   f"inside a Git work tree ({inside}); use Plan instead.")
    if reasons := direct.entry_reasons(request, team=team.configured(target)):
        return state_first.failure(planning_dir, "direct-criteria", f"Direct does not fit: {'; '.join(reasons)}. "
                                   "Use Plan: state-first lean or a standard plan.", reasons=reasons)
    try:
        planning_dir.mkdir(parents=True, exist_ok=True)
        with verification.verification_lock(planning_dir):
            record = {"version": 1, "mode": direct.MODE, "request": request,
                      "target_dir": state_first.stored_target(planning_dir, target),
                      "base_tree": direct.tree(planning_dir, target), "created_at": storage.now_iso(), "reds": [],
                      "scope": {"lines": 0, "limit": direct.LINE_LIMIT, "files": [], "risky_paths": [], "binary_paths": [],
                                "within": True}}
            current = state_first.observe_tree(planning_dir, target)
            state_first.write_status(planning_dir, record, current)
            state_first.append_note(planning_dir, direct.MODE, "start", request)
    except TimeoutError as exc:
        return state_first.failure(planning_dir, "direct-busy", state_first.busy_message(exc))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        closed = " Direct saves the starting tree in Git's own folder, which a sandbox can close: use Plan instead."
        return state_first.failure(planning_dir, "direct-start", str(exc) + (closed if "insufficient permission" in str(exc) else ""))
    return output.print_json({"success": True, "criteria": CRITERIA, **direct.summary(planning_dir, record, current)})


def _gate(stage: str, record: dict[str, Any], measured: dict[str, Any], argv: list[str], digest: str) -> str | None:
    """Why this stage cannot run yet; None when it may capture."""
    if stage == "baseline":
        edited = [path for path in measured["files"] if not recognize_tests.is_test_path(path)]
        return (f"Non-test files changed since start ({', '.join(edited)}); a baseline must pass on the original "
                "source. Capture a failing red instead.") if edited else None
    if stage == "green":
        source = direct.next_check(record)
        if not source:
            return "Capture a failing red first, or a passing baseline before editing non-test files."
        reds = [red for red in record["reds"] if red["command"] == argv]
        reruns = bool(reds) if record["reds"] else argv == source["command"]
        if not reruns:
            return (f"Green reruns {'a red' if record['reds'] else 'the baseline'} check; next: -- "
                    f"{shlex.join(source['command'])}")
        if not measured["files"]:
            return "Nothing changed since start; make the change first."
        if reds and all(red["tree_after"] == digest for red in reds):
            return "Nothing changed since the red check ran; make the change first."
        return None
    if stage == "integration" and not direct.is_proven(record, measured["files"]):
        return ("Integration follows a passing green for every red, or for the baseline, on a change since start; "
                "capture it first.")
    return None


def _capture(args: argparse.Namespace, planning_dir: Path, record: dict[str, Any], argv: list[str]) -> int:
    stage = args.stage
    target = state_first.target_dir(planning_dir, record)
    measured = direct.scope(planning_dir, target, record["base_tree"])
    record["scope"] = {key: value for key, value in measured.items() if key != "tree"}
    current = state_first.observe_tree(planning_dir, target)
    if not measured["within"]:
        state_first.write_status(planning_dir, record, current)
        return state_first.failure(planning_dir, "direct-scope", _scope_problem(measured), scope=record["scope"],
                                   commands={"next": direct.next_step(planning_dir, record, current)[1]})
    if problem := _gate(stage, record, measured, argv, mutable_inputs.digest(current)):
        return state_first.failure(planning_dir, f"direct-{stage}", problem)
    key = "final" if stage == "integration" else stage
    # Every Direct record holds run IDs, so no legacy measurement needs keeping.
    check, tails, after = state_first.capture(planning_dir, target, argv, args.timeout, args.allowance_seconds,
                                              before=current, section=None if stage == "integration" else direct.SECTION,
                                              previous={})
    if stage == "red":
        unrunnable = check["exit_code"] in UNRUNNABLE
        if check["outcome"] != "failed" or check.get("error") or unrunnable:
            detail = check.get("error") or (f"exit {check['exit_code']}: the command could not run" if unrunnable else "")
            suffix = f" ({detail})" if detail else ""
            return state_first.failure(planning_dir, "direct-red", f"A red check must fail before the change; it "
                                       f"{check['outcome']}{suffix}.", check=check, **tails)
        check["tree_after"] = mutable_inputs.digest(after)  # Green needs a change beyond what the red run wrote.
        record["reds"].append(check)
        record.pop("green", None)  # Proof waits for a green after this red.
    else:
        record[key] = check
        if stage == "green" and check["outcome"] == "passed":
            for red in record["reds"]:
                if red["command"] == argv and red["tree_after"] != check["tree"]:
                    red["proven"] = True  # Rerun on a change since that red ran.
    payload: dict[str, Any] = {}
    if stage == "integration":
        record.pop("review", None)  # Rulings must follow the latest integration run.
        if check["outcome"] == "passed":
            diff = planning_dir / direct.DIFF
            managed_path.check_managed_path(planning_dir, diff, single_link=True)
            storage.write_bytes(diff, direct.changes_between(planning_dir, target, record["base_tree"], measured["tree"]).encode(
                "utf-8", "surrogateescape"))
            payload["diff"] = str(diff)
    state_first.write_status(planning_dir, record, after)
    note = f"{check['outcome']}: {shlex.join(argv)}" + (f" -> {check['result']}" if check["result"] else "")
    state_first.append_note(planning_dir, direct.MODE, stage, f"{note}\n\n{args.notes.strip()}" if args.notes else note)
    overview = direct.summary(planning_dir, record, after)
    payload.update(stage=stage, check=check, **tails, **{key: overview[key] for key in ("scope", "next_action", "commands")})
    if stage != "red" and check["outcome"] != "passed":
        problem = f": {check['error']}" if check.get("error") else "; fix and rerun it."
        return state_first.failure(planning_dir, "direct-check", f"The {stage} check {check['outcome']}{problem}", **payload)
    return output.print_json({"success": True, "mode": direct.MODE, **payload})


def _review(args: argparse.Namespace, planning_dir: Path, record: dict[str, Any]) -> int | Callable[[], int]:
    target = state_first.target_dir(planning_dir, record)
    current = state_first.observe_tree(planning_dir, target)
    if error := state_first.final_error(planning_dir, record, current):
        return state_first.failure(planning_dir, "direct-review", f"{error} The rulings follow integration on the "
                                   "current tree.")
    notes = args.notes.strip()
    record["review"] = {"notes": notes, "at": storage.now_iso(), "tree": mutable_inputs.digest(current)}
    state_first.write_status(planning_dir, record, current)
    state_first.append_note(planning_dir, direct.MODE, "review", notes)
    report = direct.postflight_report(planning_dir, "implement")
    payload = {"success": report["success"], **direct.summary(planning_dir, record, current), "postflight": report}
    if not report["success"]:
        return output.print_json(payload, 1)

    def show() -> int:
        from .usage import with_usage

        return output.print_json(with_usage(payload, planning_dir, link=True), 0)

    return show


def _convert(planning_dir: Path, record: dict[str, Any]) -> int:
    """Rewrite the record in place as a state-first plan; section 1 keeps the work done and the record is archived."""
    taken = [name for name in (state_first.PLAN, REQUEST) if (planning_dir / name).exists() or (planning_dir / name).is_symlink()]
    if taken:
        return state_first.failure(planning_dir, "direct-convert", f"{', '.join(taken)} already exists in {planning_dir}; "
                                   "move it aside, then convert.")
    target = state_first.target_dir(planning_dir, record)
    current = state_first.observe_tree(planning_dir, target)
    warning = None
    try:
        files = direct.scope(planning_dir, target, record["base_tree"])["files"]
    except ValueError as exc:
        files = list(record["scope"].get("files", []))
        warning = f"Git could not measure scope ({exc}); the files are those the last stage measured."
    green, red, baseline = direct.passed_check(record.get("green")), (record["reds"] or [None])[-1], direct.passed_check(record.get("baseline"))
    # Done only when green proved the change and nothing changed after it.
    done = bool(green and direct.is_proven(record, files) and green["tree"] == mutable_inputs.digest(current))
    check = green or red or baseline
    done_when = f"`{shlex.join(check['command'])}` passes" if check else state_first.TODO_CHECK
    risks = sorted({term for path in files for term in direct.path_risks(path)})
    tag = f"; risk: {' and '.join(risks)} paths" if risks else ""  # State-first then asks for standard evidence.
    rows = [f"| {direct.SECTION} | {', '.join(files)} | {done_when}{tag} |"] if files else []
    todo = f"section-{len(rows) + 1:02d}-todo"
    goal = " ".join(record["request"].split())
    plan = (f"# Plan: {goal[:80]}\n\nConverted from Direct when it outgrew its scope. Replace every TODO, then rerun "
            "plan-setup --state-first.\n\n"
            f"## Goal\n{goal}\n\n## Acceptance\n" + (f"- {done_when}.\n" if check else "")
            + "- TODO: what the grown change must also deliver.\n\n"
            + state_first.SECTIONS_TABLE + "".join(f"{row}\n" for row in rows)
            + f"| {todo} | TODO | {state_first.TODO_CHECK} |\n")
    stage = "done" if done else "red" if red else "baseline" if baseline else "started"
    entry: dict[str, Any] = {"state": "done" if done else "active", "stage": stage,
                             "host": state_first.host(), "updated_at": storage.now_iso(), "files": files,
                             # Files Direct already changed count as edited, so no later baseline certifies them.
                             "origin": {path: "" for path in files if not recognize_tests.is_test_path(path)}}
    if red:
        entry["red"] = {"command": shlex.join(red["command"]), "result": red["result"], "at": red["at"]}
    if isinstance(record.get("baseline"), dict):
        entry["baseline"] = record["baseline"]
    if isinstance(record.get("green"), dict):
        entry["check"] = record["green"]
    if done:
        entry["completed_at"] = green["at"]
    status = {"version": 1, "mode": "state-first", "spec": REQUEST, "target_dir": record["target_dir"],
              "created_at": record["created_at"], "converted_from": direct.MODE,
              "sections": {direct.SECTION: entry} if files else {},
              **({"final": record["final"]} if isinstance(record.get("final"), dict) else {})}
    created: list[Path] = []
    try:
        for name, text in ((REQUEST, f"# Direct request\n\n{record['request']}\n"), (state_first.PLAN, plan)):
            with (planning_dir / name).open("x", encoding="utf-8") as handle:
                created.append(planning_dir / name)
                handle.write(text)
        archive = planning_dir / ARCHIVE
        managed_path.check_managed_path(planning_dir, archive, single_link=True)
        storage.write_json(archive, record)
        state_first.write_status(planning_dir, status)
    except BaseException:
        if direct.active(planning_dir):  # Still Direct: remove the drafts so convert can run again.
            for path in created:
                path.unlink(missing_ok=True)
        raise
    state_first.append_note(planning_dir, "plan", "convert",
                            f"Converted from Direct ({wording.plural(len(files), 'changed file')}). "
                            f"{direct.SECTION if files else 'No section'} keeps the work done; the Direct record is in "
                            f"{ARCHIVE}. Replace TODO in {state_first.PLAN}, then rerun plan-setup --state-first."
                            + (f" {warning}" if warning else ""))
    return output.print_json({"success": True, "mode": "state-first", "converted_from": direct.MODE, "planning_dir": str(planning_dir),
                              "next_action": f"replace TODO in {state_first.PLAN}, then rerun plan-setup --state-first",
                              **({"warning": warning} if warning else {}),
                              "commands": {"plan_setup": command("plan-setup", "--file", str(planning_dir / REQUEST),
                                                                 "--state-first", "--target-dir", str(target)),
                                           "status": command("status", "--path", str(planning_dir))}})
