"""The record of the Direct route, which carries a small change from a failing check to a reviewed whole change.

It fits a Git target with one owner, about 100 changed lines and no risk domain. Every stage
measures scope against the tree Direct started from; past the criteria, the record converts in
place into a state-first plan whose first section keeps the work done. `direct_stages` runs the stages.
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
from typing import Any

from ..changes import diffs, integrity
from ..checks import mutable_inputs
from ..core import policy, storage
from ..core.command_args import command
from ..plan import artifacts, sections
from ..project import questions
from . import state_first

MODE = "direct"
SECTION = "section-01-direct"  # Conversion's name for the work; measurements use it from the start.
LINE_LIMIT = 100
DIFF = "implementation/code_review/whole-change.diff"
# Beyond state-first's triggers, Direct refuses these contract words.
CONTRACT_RE = re.compile(r"\b(?:schemas?|public\s+contracts?)\b", re.I)
OID_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")  # SHA-1 or SHA-256 object names
CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


def active(planning_dir: Path) -> bool:
    return state_first.record_mode(planning_dir) == MODE


def _captured(value: Any) -> bool:
    """A check as Direct captured it: its argv, outcome, last output line, time and tree."""
    return (isinstance(value, dict) and isinstance(value.get("command"), list)
            and all(isinstance(part, str) for part in value["command"])
            and all(isinstance(value.get(key), str) for key in ("outcome", "result", "at", "tree")))


def load(planning_dir: Path) -> dict[str, Any]:
    path = planning_dir / policy.STATUS_FILE
    record = storage.load_json(path) if path.is_file() and not path.is_symlink() else None
    if (not isinstance(record, dict) or record.get("version") != 1 or record.get("mode") != MODE
            or not all(isinstance(record.get(key), str) and record[key]
                       for key in ("request", "target_dir", "base_tree", "created_at"))
            or not OID_RE.fullmatch(record["base_tree"])  # It reaches git diff's argv.
            or not isinstance(record.get("scope"), dict) or not isinstance(record.get("reds"), list)
            or not all(_captured(red) and isinstance(red.get("tree_after"), str)
                       and isinstance(red.get("proven", False), bool) for red in record["reds"])
            or not all(_captured(record[key]) for key in ("baseline", "green", "final") if key in record)
            or not isinstance(record.get("review", {}), dict)):
        raise ValueError(f'{path} must be a regular file with version 1, mode "direct", request, target_dir, a Git '
                         "object name as base_tree, created_at, reds and scope, whose checks keep the fields Direct "
                         "captured.")
    return record


def _contract_terms(text: str) -> list[str]:
    return sorted({" ".join(term.lower().split()) for term in CONTRACT_RE.findall(text)})


def entry_reasons(request: str, *, team: bool) -> list[str]:
    """Why a request needs a plan instead: the triggers that give a state-first section standard evidence, or a schema.

    CamelCase names count word by word, so PaymentService names a payment.
    """
    text = CAMEL_RE.sub(" ", request)
    terms = _contract_terms(state_first.CODE_SPAN_RE.sub(" ", text))
    return [*state_first.triggers({"cells": [text]}, team=team), *(f"risk term: {term}" for term in terms)]


def path_risks(path: str) -> list[str]:
    """Risk words a path names; separators and camelCase humps split words, since "_" joins them at word boundaries."""
    words = CAMEL_RE.sub(" ", re.sub(r"[^A-Za-z0-9]+", " ", path))
    return sorted({*sections.risk_terms(words), *_contract_terms(words)})


def run_git(target: Path, *args: str, env: dict[str, str] | None = None, codes: tuple[int, ...] = (0,),
            stdin: str | None = None) -> str:
    result = subprocess.run(["git", *args], cwd=target, input=stdin, capture_output=True, encoding="utf-8",
                            errors="surrogateescape", env=env, timeout=120)
    if result.returncode not in codes:
        raise ValueError(f"git {args[0]} failed: {(result.stderr or result.stdout).strip()}")
    return result.stdout


def _own_files(planning_dir: Path, target: Path) -> list[str]:
    """Pathspecs that keep this record's bookkeeping, the lock held while it runs and what any project saved of its
    brief, issues and questions out of Git's reads and diffs.

    Git never reads an ignored path but refuses one even as an exclusion, so only the others are named.
    """
    records = [f":(exclude,glob)**/{name}" for name in (*artifacts.PROJECT_RECORDS, f"{questions.FOLDER}/*.json")]
    if not planning_dir.is_relative_to(target):
        return records
    paths = [(planning_dir / name).relative_to(target).as_posix() for name in state_first.BOOKKEEPING]
    ignored = run_git(target, "check-ignore", "--stdin", "-z", codes=(0, 1),
                      stdin="".join(f"{path}\0" for path in paths)).split("\0")
    return [*records, *(f":(exclude){path}" for path in paths if path not in ignored)]


def tree(planning_dir: Path, target: Path) -> str:
    """The working tree without this record's own files, as a Git tree object built in a scratch index that reads
    the files Git would skip; the real index, refs and files stay untouched. Hidden tests or config are refused."""
    if hidden := integrity.hidden_checks(target):
        raise ValueError("Git skips reading test or config files, so Direct cannot measure them; first run: "
                         + "; ".join(command for *_, command in hidden))
    with diffs.revealed_index(target) as env:
        run_git(target, "add", "--all", "--", ".", *_own_files(planning_dir, target), env=env)
        return run_git(target, "write-tree", env=env).strip()


def changes_between(planning_dir: Path, target: Path, base: str, current: str, *options: str) -> str:
    try:
        return run_git(target, "diff", "--no-renames", "--relative", "--no-ext-diff", "--no-color", "--no-textconv",
                       "--src-prefix=a/", "--dst-prefix=b/", *options, base, current, "--", ".",
                       *_own_files(planning_dir, target))
    except ValueError as exc:
        raise ValueError(f"Cannot compare with the starting tree {base}; Git may have pruned it ({exc}). "
                         "Convert with --stage convert, or start a new record.") from exc


def scope(planning_dir: Path, target: Path, base: str) -> dict[str, Any]:
    """Lines and paths changed since start; edits that predate Direct and its own record never count.

    Git counts no lines in a binary change and the saved diff cannot show one to the review, so it outgrows Direct.
    """
    current = tree(planning_dir, target)
    files, binary, lines = [], [], 0
    for row in filter(None, changes_between(planning_dir, target, base, current, "--numstat", "-z").split("\0")):
        added, deleted, path = row.split("\t", 2)
        files.append(path)
        if "-" in (added, deleted):  # numstat's mark for a binary change
            binary.append(path)
        else:
            lines += int(added) + int(deleted)
    risky = [path for path in files if path_risks(path)]
    return {"lines": lines, "limit": LINE_LIMIT, "files": files, "risky_paths": risky, "binary_paths": binary,
            "within": lines <= LINE_LIMIT and not risky and not binary, "tree": current}


def passed_check(value: Any) -> dict[str, Any] | None:
    return value if isinstance(value, dict) and value.get("outcome") == "passed" else None


def _step(value: Any, digest: str | None) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    shown = {key: value[key] for key in ("command", "outcome", "result", "notes", "at") if key in value}
    return {**shown, "fresh": None if digest is None else value.get("tree") == digest}


def _pending(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Reds no passing green has rerun yet."""
    return [red for red in record["reds"] if not red.get("proven")]


def next_check(record: dict[str, Any]) -> dict[str, Any] | None:
    """The check green reruns next: the latest pending red, else the latest red, else a passing baseline."""
    reds = _pending(record) or record["reds"]
    return reds[-1] if reds else passed_check(record.get("baseline"))


def is_proven(record: dict[str, Any], files: list[str]) -> bool:
    """On a change since start, a passing green reran every red, or the baseline when no red ran."""
    green, baseline = passed_check(record.get("green")), passed_check(record.get("baseline"))
    if not (green and files):
        return False
    return not _pending(record) if record["reds"] else bool(baseline and green["command"] == baseline["command"])


def next_step(planning_dir: Path, record: dict[str, Any], current: dict[str, str] | None) -> tuple[str, list[str] | None]:
    def direct(stage: str, *extra: str) -> list[str]:
        return command("direct", "--planning-dir", str(planning_dir), "--stage", stage, *extra)

    if waits := questions.stopping(planning_dir):
        return f"stop: {waits}. Never answer for them; report what waits", None
    if not record["scope"].get("within", True):
        return (("the change outgrew Direct: convert in place, or undo the growth and rerun the stage, which "
                 "measures scope again"), direct("convert"))
    if not is_proven(record, record["scope"].get("files", [])):
        if source := next_check(record):
            return "make the change, then rerun the check as green", direct("green", "--", *source["command"])
        return ("capture a failing check as red, or a passing baseline before editing non-test files",
                direct("red", "--", "<check>", "<argument>"))
    if current is None or state_first.final_error(planning_dir, record, current) is not None:
        return "capture the full suite as integration", direct("integration", "--", "<full suite>", "<argument>")
    if not isinstance(record.get("review"), dict):
        return (f"review {DIFF} once in a fresh context, then record the rulings",
                direct("review", "--notes", "Whole-change rulings: <model>: <rulings>"))
    return "complete: integration passed on the current tree and the whole-change review is recorded", None


def summary(planning_dir: Path, record: dict[str, Any], current: dict[str, str] | None) -> dict[str, Any]:
    digest = None if current is None else mutable_inputs.digest(current)
    action, argv = next_step(planning_dir, record, current)
    steps = {name: _step(value, digest) for name, value in (
        ("red", record["reds"][-1] if record["reds"] else None), ("baseline", record.get("baseline")),
        ("green", record.get("green")), ("integration", record.get("final")), ("review", record.get("review")))}
    return {"mode": MODE, "planning_dir": str(planning_dir),
            "target_dir": str(state_first.target_dir(planning_dir, record)), "request": record["request"],
            "steps": steps, "reds": len(record["reds"]), "scope": record["scope"], "next_action": action,
            "commands": {"status": command("status", "--path", str(planning_dir)), **({"next": argv} if argv else {})}}


def status_payload(planning_dir: Path, *, check_fresh: bool = True) -> dict[str, Any]:
    """Everything a resumed session needs, without writing; scope is as the last stage measured it. `check_fresh=False` is
    for callers that show no next action: it leaves the project unread."""
    record = load(planning_dir)
    current, unread = (state_first.readable_tree(planning_dir, state_first.target_dir(planning_dir, record))
                       if check_fresh else (None, []))
    return {"success": True, **summary(planning_dir, record, current), "notes": state_first.latest_notes(planning_dir),
            "changed_since_status": state_first.changed_files(planning_dir, current),
            **({"warnings": unread} if unread else {})}


def redirect(planning_dir: Path) -> int:
    return state_first.failure(planning_dir, "direct-route", "This is a Direct record: continue with direct --stage red, "
                               "baseline, green, integration or review (status names the next one), or convert it in "
                               "place with direct --stage convert.")


def postflight_report(planning_dir: Path, phase: str) -> dict[str, Any]:
    """Plan grades the record and its scope; implement adds red-green proof, a fresh integration run and the review."""
    from ..plan import gates

    extras: dict[str, Any] = {"planning_dir": str(planning_dir), "workflow": MODE}
    try:
        record = load(planning_dir)
        target = state_first.target_dir(planning_dir, record)
        measured = scope(planning_dir, target, record["base_tree"])
        current = state_first.observe_tree(planning_dir, target)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        checks = [gates.direct_gate("direct-record", False, {"error": str(exc)})]
        return gates.flight_payload(phase=phase, stage="postflight", mode="strict", gates=checks, extras=extras)
    checks = [gates.direct_gate("direct-record", True, {"request": record["request"]}),
              gates.direct_gate("direct-scope", measured["within"], {
                  **{key: measured[key] for key in ("lines", "limit", "files", "risky_paths", "binary_paths")},
                  "message": "Convert in place with direct --stage convert."})]
    if phase == "implement":
        proof = is_proven(record, measured["files"])
        final = state_first.final_error(planning_dir, record, current)
        reviewed = isinstance(record.get("review"), dict)
        checks.extend([
            gates.direct_gate("direct-proof", proof, {"message": "Capture a failing red (or a passing baseline), make the "
                              "change, then rerun each as a passing green."}),
            gates.direct_gate("final-verification", final is None, {"error": final, "final": record.get("final")}),
            gates.direct_gate("whole-change-review", reviewed, {"review": record.get("review"),
                              "message": "Record the whole-change rulings after the last integration run."})])
        # Trial and eval readers take completion from the same field as a standard postflight.
        extras["sections_recorded_complete"] = measured["within"] and proof and final is None and reviewed
    return gates.flight_payload(phase=phase, stage="postflight", mode="strict", gates=checks, extras=extras)
