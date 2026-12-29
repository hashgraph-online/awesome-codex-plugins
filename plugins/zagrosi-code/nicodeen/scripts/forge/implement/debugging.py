"""Debug records: a captured failing reproduction, falsifiable hypotheses, append-only evidence and fix gates."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Any

from ..checks import mutable_inputs, run_counts, verification, verification_allowance
from ..core import output, policy, storage, wording
from ..plan import artifacts, planning_contract
from . import state_first
from .state import load_implementation_config

PREFIX = {"symptom": "S", "hypothesis": "H", "evidence": "E", "cause": "C", "fix": "F", "escalation": "X", "lesson": "L"}
# Options that qualify one entry kind; any other kind refuses them.
OPTIONS = {"falsifier": "hypothesis", "rank": "hypothesis", "about": "evidence", "verdict": "evidence",
           "cites": "cause", "failed": "fix", "req": "fix", "spec_delta": "fix", "route": "escalation",
           "applies_when": "lesson"}
ESCALATE_AFTER = 3
RUN_KEYS = {"command", "exit_code", "outcome"}
RUN_OUTCOMES = ("passed", "failed", "timed_out")  # What verification.run_check reports.
UNRUNNABLE = {126, 127}  # The shell could not run the command, so its failure says nothing about the code.


def record_path(planning_dir: Path) -> Path:
    return planning_dir / "implementation" / "debug.json"


def _flag(name: str) -> str:
    return "--" + name.replace("_", "-")


def _text(value: str, flag: str) -> str:
    text = value.strip()
    if not text:
        raise ValueError(f"{flag} is blank; describe it in your own words.")
    return text


def _entry(args) -> tuple[dict[str, Any], list[str]]:
    """Validate the requested entry's own fields; the record's rules come later."""
    kind = next(name for name in PREFIX if getattr(args, name) is not None)
    for name, owner in OPTIONS.items():
        value = getattr(args, name)
        if owner != kind and value is not None and value is not False and value != []:
            raise ValueError(f"{_flag(name)} applies only to --{owner}.")
    command = args.command_argv[1:] if args.command_argv[:1] == ["--"] else args.command_argv
    if command and args.command_argv[:1] != ["--"]:
        raise ValueError("Separate the command with --.")
    if args.allowance_seconds is not None and not command:
        raise ValueError("--allowance-seconds applies to a captured command after --.")
    if command and kind not in {"symptom", "evidence", "fix"}:
        raise ValueError("A command after -- applies only to --symptom, --evidence and --fix.")
    if command and not 0 < args.timeout <= 86400:
        raise ValueError("--timeout must be positive and at most 86400 seconds.")
    entry: dict[str, Any] = {"kind": kind, "text": _text(getattr(args, kind), f"--{kind}")}
    if kind == "symptom" and not command:
        raise ValueError("A symptom needs its failing command after --.")
    if kind == "hypothesis":
        if args.falsifier is None:
            raise ValueError("--hypothesis needs --falsifier: an observation that would rule it out.")
        if args.rank is not None and args.rank < 1:
            raise ValueError("--rank must be 1 or more; 1 is the most likely.")
        entry.update(falsifier=_text(args.falsifier, "--falsifier"), rank=args.rank)
    if kind == "evidence" and (args.about is None) != (args.verdict is None):
        raise ValueError("Use --about and --verdict together, or neither for a plain observation.")
    if kind == "evidence" and args.about is not None:
        entry.update(about=args.about.strip(), verdict=args.verdict)
    if kind == "cause":
        if not args.cites:
            raise ValueError("--cause needs --cites with the evidence that shows it, such as E2.")
        entry["cites"] = list(dict.fromkeys(item.strip() for item in args.cites))
    if kind == "fix":
        if bool(command) == args.failed:
            raise ValueError("Give the fix either its check after -- or --failed for an uncaptured failure, not both.")
        if args.req is not None and not policy.REQ_ID_RE.fullmatch(args.req):
            raise ValueError("--req takes one requirement ID, such as REQ-003.")
        if args.spec_delta and args.req is None:
            raise ValueError("--spec-delta needs --req: the requirement whose spec line changed.")
        if args.req is not None:
            entry["req"] = args.req
        if args.spec_delta:
            entry["spec_delta"] = True
    if kind == "escalation":
        if args.route is None:
            raise ValueError("--escalation needs --route design, model or user.")
        entry["route"] = args.route
    if kind == "lesson":
        if args.applies_when is None:
            raise ValueError("--lesson needs --applies-when: the code or situation it applies to.")
        entry["applies_when"] = _text(args.applies_when, "--applies-when")
    return entry, command


def _load(path: Path) -> list[dict[str, Any]]:
    return _entries(storage.load_json(path), path) if storage.has_record(path) else []


def _entries(record: Any, path: Path) -> list[dict[str, Any]]:
    """Check the digest chain and its head, so an edited, reordered or removed entry is never read as valid."""
    entries = record.get("entries") if isinstance(record, dict) and record.get("version") == 1 else None
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise ValueError(f"{path} is not a version 1 debug record.")
    restore = "restore the record, or debug in another planning directory."
    previous = None
    for entry in entries:
        body = {key: value for key, value in entry.items() if key != "digest"}
        if entry.get("digest") != mutable_inputs.digest(body) or not _well_formed(entry):
            raise ValueError(f"Debug record entry {entry.get('id', '?')} changed outside debug-record; {restore}")
        if entry.get("previous") != previous or (previous is None and entry["kind"] != "symptom"):
            raise ValueError(f"An entry before {entry.get('id', '?')} is missing or out of order; {restore}")
        previous = entry["digest"]
    if record.get("head") != previous:
        raise ValueError(f"The latest debug record entries are missing; {restore}")
    return entries


def _well_formed(entry: dict[str, Any]) -> bool:
    """The fields this module reads, so a re-hashed but malformed entry is refused like an edited one."""
    kind, ident, run = entry.get("kind"), entry.get("id"), entry.get("run")
    return (isinstance(entry.get("text"), str) and isinstance(kind, str) and kind in PREFIX and isinstance(ident, str) and ident[:1] == PREFIX[kind]
            and ident[1:].isascii() and ident[1:].isdigit()
            and ("run" not in entry or isinstance(run, dict) and RUN_KEYS <= run.keys()
                 and type(run["exit_code"]) is int and run["outcome"] in RUN_OUTCOMES
                 and all(isinstance(run.get(key, ""), str)
                         for key in ("target", "tree", "tree_after", "unobserved", "unobserved_after",
                                     "stdout_tail", "stderr_tail"))
                 and ("unobserved_after" not in run or "tree" in run)
                 and isinstance(run["command"], list) and bool(run["command"])
                 and all(isinstance(part, str) for part in run["command"]))
            and (kind != "symptom" or "run" in entry)
            and (kind != "hypothesis" or type(entry.get("rank")) is int)
            and (kind != "evidence" or "about" not in entry
                 or isinstance(entry["about"], str) and isinstance(entry.get("verdict"), str))
            and (kind != "cause" or "cites" not in entry or isinstance(entry["cites"], list)
                 and all(isinstance(cite, str) for cite in entry["cites"]))
            and (kind != "fix" or entry.get("outcome") in ("passed", "failed"))
            and ("failed_tree" not in entry or isinstance(entry["failed_tree"], str))
            and ("req" not in entry or isinstance(entry["req"], str) and bool(policy.REQ_ID_RE.fullmatch(entry["req"])))
            and ("spec_delta" not in entry or entry["spec_delta"] is True)
            and isinstance(entry.get("seen_passing", ""), str)
            # Fixes saved before 0.7.31 kept their whole reproduction run; later ones name its evidence.
            and ("reproduction" not in entry or isinstance(entry["reproduction"], (str, dict))))


def _brought(planning: Path, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The entries as they stand in this checkout of the plan: a run in the plan's target elsewhere is one to repeat in the
    target here, so that its case can go on here."""
    if (own := recorded_target(planning)) is None:
        return entries
    home = load_implementation_config(planning).get("planning_dir")

    def led(entry: dict[str, Any]) -> dict[str, Any]:
        target = entry.get("run", {}).get("target")
        if target in (None, str(own)) or not mutable_inputs.came_from(
                planning, own, {"planning_dir": home, "target_dir": target}, {}):
            return entry
        return {**entry, "run": {**entry["run"], "target": str(own), "elsewhere": True}}

    return [led(entry) for entry in entries]


def _case(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The latest case: its symptom and everything recorded after it."""
    starts = [index for index, entry in enumerate(entries) if entry["kind"] == "symptom"]
    return entries[starts[-1]:] if starts else []


def _failed_fixes(case: list[dict[str, Any]]) -> int:
    escalations = [index for index, entry in enumerate(case) if entry["kind"] == "escalation"]
    since = case[escalations[-1] + 1:] if escalations else case
    return sum(entry["kind"] == "fix" and entry["outcome"] == "failed" for entry in since)


def _state(case: list[dict[str, Any]]) -> str:
    fixes = [entry for entry in case if entry["kind"] == "fix"]
    # A later failed fix, such as one that broke a wider check, reopens the case.
    if fixes and fixes[-1]["outcome"] == "passed":
        return "resolved"
    if (case[-1]["kind"], case[-1].get("route")) == ("escalation", "user"):
        return "awaiting_user"
    if _failed_fixes(case) >= ESCALATE_AFTER:
        return "escalate"
    return "fixing" if any(entry["kind"] == "cause" for entry in case) else "investigating"


def _same(run: dict[str, Any], check: dict[str, Any]) -> bool:
    """The same command in the same directory; a run saved before runs kept their directory matches any."""
    return run["command"] == check["command"] and len({run.get("target"), check.get("target")} - {None}) < 2


def _finished(run: dict[str, Any], outcome: str) -> bool:
    """A run that ended on its own with this outcome; a timeout or processes left running prove nothing."""
    return run["outcome"] == outcome and "termination_error" not in run


def _failed(run: dict[str, Any]) -> bool:
    """A finished failure of the command itself, not of the shell that could not run it."""
    return _finished(run, "failed") and run.get("exit_code") not in UNRUNNABLE


def _changed(red: dict[str, Any], check: dict[str, Any]) -> bool:
    """The tree changed since the red run, beyond what that run wrote; runs saved before trees were kept count."""
    return "tree" not in check or "tree" not in red or check["tree"] not in (red["tree"], red.get("tree_after"))


def _on_tree(run: dict[str, Any], check: dict[str, Any]) -> bool:
    """The run saw the tree the check runs on, before or after its own writes; a run that could not observe its tree
    saw none, while runs saved before trees were kept count."""
    return "unobserved" not in run and (
        "tree" not in check or "tree" not in run or check["tree"] in (run["tree"], run.get("tree_after")))


@dataclass(frozen=True)
class _Challenge:
    cause: str
    check: dict
    hypotheses: set[str]
    tree: str | None

    def answered_by(self, probe: dict, symptom: dict) -> bool:
        """A recorded verdict from a different input on the failed tree, before another edit."""
        from ..review import review_findings

        run = probe.get("run")
        if (not run or run.get("stdout_truncated") or run.get("stderr_truncated")
                or probe.get("verdict") not in {"supports", "refutes"}
                or self.hypotheses and probe.get("about") not in self.hypotheses):
            return False
        if ("target" in self.check and run.get("target") != self.check["target"]
                or _same(run, self.check) or _same(run, symptom)
                or self.tree is not None and run.get("tree") != self.tree):
            return False
        failed = _failed(run) and run["exit_code"] > 0 and run["exit_code"] not in verification.NO_VERDICT
        return ((_finished(run, "passed") or failed) and bool(review_findings.tail_lines(run))
                and not review_findings.setup_error(run))

    def action(self) -> str:
        subject = " or ".join(sorted(self.hypotheses)) or "a hypothesis for this cause"
        return (f"Two fixes failed on the same check. Test the shared premise of {self.cause} "
                "before another edit. On the failed tree, capture a different probe with observable output using "
                f"--evidence, --about {subject}, --verdict supports or refutes and the command after --.")


def _challenge(case: list[dict[str, Any]]) -> str | None:
    """Handoffs reset the escalation count only. A passing fix or a fresh probe resets the premise history."""
    previous = pending = cause = None
    about = {}
    symptom = case[0]["run"]
    for item in case:
        if item["kind"] == "evidence":
            # A cause can cite both its supporting evidence and alternatives it ruled out.
            if "about" in item and item.get("verdict") == "supports":
                about[item["id"]] = item["about"]
            if pending and pending.answered_by(item, symptom):
                previous = pending = None
        elif item["kind"] == "cause":
            cause = item
        elif item["kind"] == "fix" and item["outcome"] == "passed":
            previous = pending = None
        elif item["kind"] == "fix" and cause:
            # A manual failure or a passed check on a failed fix counts against the reproduction.
            # Keep the actual check too, so rerunning it cannot answer the challenge.
            check = item.get("run", symptom)
            failed_check = symptom if check["outcome"] == "passed" else check
            current = {about[cite] for cite in cause.get("cites", ()) if cite in about}
            if previous:
                first, before, hypotheses = previous
                shared = hypotheses & current
                same_cause = first["text"].casefold().split() == cause["text"].casefold().split()
                if _same(before, failed_check) and (shared or same_cause):
                    run = item.get("run", {})
                    tree = run.get("tree_after", run.get("tree", item.get("failed_tree")))
                    pending = _Challenge(cause["id"], check, shared or current or hypotheses, tree)
            previous = cause, failed_check, current
    return pending.action() if pending else None


def _admit(entries: list[dict[str, Any]], entry: dict[str, Any], check: dict[str, Any] | None) -> None:
    """Refuse an entry the record's rules do not allow next; `check` is the command and target a fix runs."""
    case = _case(entries)
    kind = entry["kind"]
    state = _state(case) if case else None
    if kind == "symptom":
        # A symptom with nothing recorded against it may be corrected; after that only the user redefines it.
        if len(case) > 1 and state not in {"resolved", "awaiting_user"}:
            raise ValueError(f"Case {case[0]['id']} is under investigation, so its symptom cannot change; resolve it, "
                             "or record --escalation with --route user and let the user redefine it.")
        return
    if not case:
        raise ValueError("Record the symptom first: --symptom with its failing command after --.")
    if state == "resolved" and kind not in {"lesson", "fix"}:
        raise ValueError(f"Case {case[0]['id']} is resolved; record a --lesson, a --fix with --failed "
                         "if it broke a wider check, or a new --symptom.")
    kinds = {item["id"]: item["kind"] for item in case}
    if kind == "evidence" and "about" in entry and kinds.get(entry["about"]) != "hypothesis":
        raise ValueError(f"{entry['about']} is not a hypothesis in case {case[0]['id']}.")
    for cited in entry.get("cites", []):
        if kinds.get(cited) != "evidence":
            raise ValueError(f"{cited} is not evidence in case {case[0]['id']}.")
    if kind in {"fix", "lesson"} and "cause" not in kinds.values():
        raise ValueError("State the root cause with --cause, citing its evidence, before any fix or lesson.")
    if kind == "fix" and state == "escalate":
        raise ValueError(f"{ESCALATE_AFTER} fixes failed since the last escalation. Stop: question the design, use "
                         "a stronger model or ask the user, and record --escalation with its --route first.")
    if kind == "fix" and (challenge := _challenge(case)):
        raise ValueError(challenge)
    if kind == "fix" and check:
        if "unobserved" in check:
            raise ValueError(f"The tree in {check['target']} could not be observed ({check['unobserved']}), so the fix "
                             "gates could not tell which runs saw it. Make it observable, such as by ignoring an "
                             "untracked entry it names, or record a new --symptom whose --target-dir holds what a link "
                             "reaches.")
        _reproduced(case, check)  # Refuses a check this fix cannot stand on.


def _reds(case: list[dict[str, Any]], check: dict[str, Any]) -> list[int]:
    """Where the check failed in this case, in the same directory and after any passing fix, so its green proves the
    fix; a failed fix's own run counts, so the next attempt needs a change too. A run made elsewhere proves nothing."""
    passed = max((index for index, item in enumerate(case) if item["kind"] == "fix" and item["outcome"] == "passed"),
                 default=-1)
    return [index for index, item in enumerate(case)
            if index > passed and "run" in item and _same(item["run"], check) and _failed(item["run"])
            and "elsewhere" not in item["run"]]


def _seen_passing(case: list[dict[str, Any]], red: int, check: dict[str, Any]) -> dict[str, Any] | None:
    """The latest evidence of the check passing on its tree, which that run bound, since the red run at `red`."""
    return next((item for item in reversed(case[red + 1:]) if item["kind"] == "evidence" and "tree" in item.get("run", {})
                 and "elsewhere" not in item["run"] and _same(item["run"], check) and _finished(item["run"], "passed")
                 and _on_tree(item["run"], check)), None)


def _reproduced(case: list[dict[str, Any]],
                check: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The evidence a fix with this check stands on: the reproduction, None when the check is the reproduction itself,
    and the check seen passing when the tree is unchanged since a fix failed on it, else None."""
    runs = [(index, item) for index, item in enumerate(case) if "run" in item]
    red = _reds(case, check)
    if not red:
        raise ValueError("Capture the check failing first, in the same target and after any passing fix: record it as "
                         "--evidence after --, then fix and record --fix with the same check.")
    last, seen = case[red[-1]], None
    if not _changed(last["run"], check):
        # Once a fix failed on this very tree, the check seen passing here since stands in for a change the tree cannot
        # show, such as rebuilt ignored output. Before that, a chance pass of a flaky check never does.
        tried = any(case[index]["kind"] == "fix" and not _changed(case[index]["run"], check) for index in red)
        seen = _seen_passing(case, red[-1], check) if tried else None
        if seen is None:
            hint = (" After a failed fix, a change outside the observed tree, such as rebuilt ignored output, needs "
                    "the check captured passing as --evidence first." if tried else "")
            raise ValueError(f"Nothing changed since {last['id']} failed: fix at the source, then record --fix with the "
                             f"same check.{hint}")
    reproduction = case[0]["run"]
    if _same(reproduction, check):
        return None, seen
    # The case's own reproduction must have run to its end since the check failed and since the last fix, on the tree
    # the check runs on.
    since = max([red[-1], *(index for index, item in enumerate(case) if item["kind"] == "fix")])
    after = [item for index, item in runs if item["kind"] != "fix" and index > since and "elsewhere" not in item["run"]
             and _same(item["run"], reproduction) and _on_tree(item["run"], check) and (_finished(item["run"], "passed") or _failed(item["run"]))]
    if after:
        return after[-1], seen
    if (where := reproduction.get("target")) and check.get("target") not in (None, where):
        raise ValueError(f"The check runs in {check['target']}, but the reproduction of {case[0]['id']} runs in {where}, "
                         f"so no capture of it shows the tree this check runs on: capture the check failing in {where}, "
                         "then record the fix there.")
    raise ValueError(f"Capture the reproduction after the fix, on the tree this check runs on: record --evidence "
                     f"with the command of {case[0]['id']} after --, in its target, then record this fix; it holds "
                     "only if both pass.")


def _append(record: dict[str, Any], entry: dict[str, Any], planning: Path, case_id: str | None) -> None:
    entries = _entries(record, record_path(planning))
    brought = _brought(planning, entries)
    case = _case(brought)
    if (case[0]["id"] if case else None) != case_id:
        raise ValueError("Another debug-record call changed the case while this one ran; nothing was recorded. "
                         "Check status, then record again.")
    # The check may have edited the plan while it ran, so its requirement is read again here.
    _known_requirement(planning, entry, "run" in entry)
    _admit(brought, entry, entry.get("run"))
    if entry["kind"] == "fix":
        # Decided under the lock, from the latest reproduction run of the case the fix lands in.
        evidence, seen = _reproduced(case, entry["run"]) if "run" in entry else (None, None)
        if evidence:
            entry["reproduction"] = evidence["id"]
        if seen:
            entry["seen_passing"] = seen["id"]
        entry["outcome"] = ("passed" if "run" in entry and entry["run"]["outcome"] == "passed"
                            and (evidence is None or evidence["run"]["outcome"] == "passed") else "failed")
    if entry["kind"] == "hypothesis" and entry["rank"] is None:
        entry["rank"] = 1 + max((item["rank"] for item in case if item["kind"] == "hypothesis"), default=0)
    entry["id"] = PREFIX[entry["kind"]] + str(1 + sum(item["kind"] == entry["kind"] for item in entries))
    entry.update(recorded_at=storage.now_iso(), previous=entries[-1]["digest"] if entries else None)
    entry["digest"] = mutable_inputs.digest(entry)
    entries.append(entry)
    record["head"] = entry["digest"]


def _tree(planning: Path, target: Path) -> dict[str, str]:
    """The target's code tree without the plan's own files, so no plan or spec edit fixes code. When the tree cannot be
    observed, such as through a link that leaves the target, or the plan's own files are unknown because the plan
    cannot be read, the reason instead: the run binds no tree."""
    try:
        own = _own_files(planning, target)
    except (OSError, ValueError) as exc:
        return {"unobserved": f"the plan could not be read: {_reason(exc)}"}
    try:
        return {"tree": mutable_inputs.digest(state_first.observe_tree(planning, target, own))}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {"unobserved": _reason(exc)}


def _manual_tree(planning: Path, target_dir: str | None, symptom: dict) -> str:
    """Bind an uncaptured failure to the reproduction's checkout without inventing a check result."""
    home = symptom.get("target")
    target = storage.looked_up(mutable_inputs.target_directory(planning, target_dir or home))
    if home and str(target) != home:
        raise ValueError(f"Record --failed in the reproduction's target: {home}.")
    if not target.is_dir():
        raise ValueError(f"Target directory not found: {target}")
    observed = _tree(planning, target)
    if "tree" not in observed:
        raise ValueError(f"Cannot observe the failed tree in {target} ({observed['unobserved']}). "
                         "Make the tree observable before recording --failed.")
    return observed["tree"]


def _reason(exc: Exception) -> str:
    return str(exc) or type(exc).__name__


def _own_files(planning: Path, target: Path) -> tuple[Path, ...]:
    """What the debug tree leaves out beyond bookkeeping: the plan's directory and its spec, or, when the plan holds its
    target and shares it with the code, the plan's own files and a state-first plan.md."""
    if target.is_relative_to(planning):
        return (*mutable_inputs.plan_files(planning, []),
                *((planning / state_first.PLAN,) if state_first.active(planning) else ()))
    spec = artifacts.requirement_source_spec(planning)
    return (planning, *((spec,) if spec else ()))


def recorded_target(planning: Path) -> Path | None:
    """The target a state-first or Direct record names, else the one implement-setup saved; None when the plan names
    none or cannot be read, so a damaged plan never stops a capture."""
    try:
        if state_first.record_mode(planning):
            status = storage.load_json(planning / policy.STATUS_FILE)
            named = status.get("target_dir") if isinstance(status, dict) else None
            return state_first.target_dir(planning, status) if isinstance(named, str) and named else None
        return mutable_inputs.target_directory(planning) if load_implementation_config(planning).get("target_dir") else None
    except (OSError, ValueError):
        return None


def _allowance_target(planning: Path, target: Path, total: float | None, home: str | None) -> Path:
    """The target the plan's allowance is set for: the saved one; else, as one is set, the plan's own, else `home`, its
    case's, so a capture elsewhere, such as in a bisect worktree, sets the allowance its plan's checks share. Without
    an allowance none binds, so this capture's own."""
    path = verification_allowance.checked_path(planning)
    saved = storage.load_json(path) if path.exists() else None
    if isinstance(saved, dict) and isinstance(saved.get("target_dir"), str):
        own = recorded_target(planning)
        return own if own and mutable_inputs.came_from(planning, own, saved, {}) else Path(saved["target_dir"])
    return (recorded_target(planning) or Path(home or target)) if total is not None else target


def _capture(planning: Path, command: list[str], target: Path, timeout: float, total: float | None, home: str | None,
             admit: Callable[[dict[str, str]], None]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run one command where it is recorded, charged to the plan's verification allowance like any helper check, once
    `admit` accepts the tree it runs on; returns the run, with the trees it saw, and the allowance it spent."""
    if not target.is_dir():
        raise ValueError(f"Target directory not found: {target}")
    try:
        with verification.verification_lock(planning):
            bound = _allowance_target(planning, target, total, home)
            allowance = verification_allowance.Allowance(planning, bound, total)
            before = _tree(planning, target)
            admit(before)
            result = verification.run_check(command, target, allowance.reserve(timeout))
            allowance.settle(result)
            after = _tree(planning, target)
    except TimeoutError as exc:
        raise ValueError(f"{exc}. Another {policy.PRODUCT} command is using this plan; retry once it finishes. "
                         "Nothing was recorded.") from exc
    # The tree the command ran on binds the run even when the tree after it cannot be observed.
    trees = ({"tree": before["tree"], **({"tree_after": after["tree"]} if "tree" in after
                                         else {"unobserved_after": after["unobserved"]})}
             if "tree" in before else {"unobserved": before["unobserved"]})
    run = {"command": command, "target": str(target), "outcome": result["outcome"], **verification.check_summary(result),
           **({"termination_error": result["termination_error"]} if "termination_error" in result else {}), **trees}
    return run, allowance.report()


def _cut_short(subject: str, run: dict[str, Any], limit: float | None) -> str | None:
    """Why a run timed out early: the allowance cut its timeout to `limit`, which None says it did not."""
    if limit is None or run["outcome"] != "timed_out":
        return None
    return (f"The {subject} stopped when the plan's verification allowance ran out after "
            f"{wording.plural(limit, 'second')}; raise it with --allowance-seconds, then capture it again.")


def _warnings(entry: dict[str, Any], limit: float | None, entries: list[dict[str, Any]]) -> list[str]:
    """What a recorded entry leaves unproven: a run with no tree, or none after it, to check fixes against; evidence
    the allowance cut short; a fix that stands on runs with no tree, or with none after them, or on its check passing
    since a failed fix, as a flaky check can by chance. `entries` is the saved record, the entry last."""
    run = entry.get("run") or {}
    warnings = [f"The tree was not observed ({run['unobserved']}), so this run binds none: a fix that stands on it "
                "is checked neither for a changed tree nor for a reproduction on its check's tree."
                ] if "unobserved" in run else []
    if "unobserved_after" in run:
        warnings.append(f"The tree after this run was not observed ({run['unobserved_after']}), so what the run "
                        "wrote counts as a change for the next fix.")
    if entry["kind"] == "evidence" and (cut := _cut_short("evidence", run, limit)):
        warnings.append(cut)
    if entry["kind"] == "fix" and run:
        case = _case(entries)[:-1]
        red = case[_reds(case, run)[-1]]
        stood = [red, *(item for item in case if item["id"] == entry.get("reproduction"))]
        if unbound := [item["id"] for item in stood if "tree" not in item["run"]]:
            warnings.append(f"{entry['id']} stands on {' and '.join(unbound)}, which bound no tree, so the fix gates "
                            f"could not check them against the tree {entry['id']} ran on.")
        if "unobserved_after" in red["run"] and red["run"]["tree"] != run["tree"]:
            warnings.append(f"{entry['id']} stands on {red['id']}, whose tree after it ran was not observed, so what "
                            f"{red['id']} wrote may be all that changed since; a flaky check can pass by chance, so "
                            "rerun it to be sure.")
    if "seen_passing" in entry:
        warnings.append(f"The tree is unchanged since the last failed fix, so {entry['id']} stands on "
                        f"{entry['seen_passing']}, its check passing since; a flaky check can pass both by chance, so "
                        "rerun it to be sure.")
    return warnings


def _refusal(kind: str, run: dict[str, Any], limit: float | None) -> str | None:
    """Why a captured run cannot be recorded: a command that never started or ran no tests, or, as this symptom or fix,
    a passing reproduction or a run that could not run or did not finish, which shows neither; `limit` is the
    allowance's cut when it shortened the timeout."""
    # execute counts output for every process it starts, so a command that never started has no count.
    if "stdout_bytes" not in run:
        return f"Could not start {run['command'][0]}: {run.get('stderr_tail')}. Nothing was recorded."
    if idle := run_counts.problem(run.get("tests")):
        return f"Nothing was recorded: {idle}. Check the test names and filters in the command."
    if kind not in {"symptom", "fix"} or _failed(run) or kind == "fix" and _finished(run, "passed"):
        return None
    if kind == "symptom" and _finished(run, "passed"):
        return "The reproduction passed; a symptom needs a command that fails."
    if cut := _cut_short("reproduction" if kind == "symptom" else "check", run, limit):
        return cut
    if _finished(run, "failed"):
        problem = f"could not run (exit {run['exit_code']})"
    else:
        problem = "did not finish on its own ({})".format(
            "it timed out" if run["outcome"] == "timed_out" else run["termination_error"])
    if kind == "symptom":
        return f"The reproduction {problem}; a symptom needs a command that fails."
    return (f"The check {problem}, so it shows neither a fix nor a failure. Rerun it once it can finish, with a longer "
            "--timeout if it needs one, or record --fix with --failed if the fix made it hang.")


def _brief(entry: dict[str, Any]) -> dict[str, Any]:
    """An entry without its chain fields; its run keeps what ran where, and how it ended."""
    brief = {key: value for key, value in entry.items() if key not in {"kind", "recorded_at", "previous", "digest"}}
    for key in ("run", "reproduction"):  # A fix saved before 0.7.31 kept its whole reproduction run.
        if isinstance(brief.get(key), dict):
            brief[key] = {name: brief[key][name] for name in (
                "command", "target", "elsewhere", "exit_code", "outcome", "unobserved", "unobserved_after") if name in brief[key]}
    return brief


def _next_action(state: str, hypotheses: list[dict[str, Any]], failed: int, lessons: list, takes_req: bool) -> str:
    if state == "resolved":
        finish = ("finish through Implement: green and integration receipts, the whole-change review, then postflight; "
                  "record --fix with --failed if a wider check breaks")
        return finish if lessons else f"record what would have caught this earlier with --lesson, then {finish}"
    if state == "escalate":
        return (f"stop: {ESCALATE_AFTER} fixes failed; question the design, use a stronger model or ask the user, "
                "then record --escalation")
    if state == "awaiting_user":
        return "follow the user's ruling: continue the case, or record a corrected --symptom if they redefined it"
    if state == "fixing":
        if failed:
            return f"{failed} of {ESCALATE_AFTER} fixes failed; check the cause against new evidence before the next fix"
        return ("capture a regression check failing as --evidence, fix at the source, capture the reproduction "
                f"as --evidence unless it is the check, then record --fix{' with --req and' if takes_req else ' with'} "
                "the check after --")
    if any(item["status"] == "supported" for item in hypotheses):
        return "state the root cause with --cause, citing the evidence that shows it"
    if candidates := [item for item in hypotheses if item["status"] == "open"]:
        return f"test {candidates[0]['id']} against its falsifier, changing one variable at a time"
    if hypotheses:
        return "every hypothesis is refuted: instrument the boundaries for new evidence, then rank new hypotheses"
    return "rank hypotheses with --hypothesis, each with a --falsifier"


def summary(path: Path, entries: list[dict[str, Any]], takes_req: bool) -> dict[str, Any]:
    """The latest case, grouped, with hypothesis statuses, its state and the next action; `takes_req` says whether its
    fixes name a requirement, which a Direct record or a state-first plan without IDs keeps none of."""
    case = _case(entries)
    verdicts: dict[str, set[str]] = {}
    for entry in case:
        if entry["kind"] == "evidence" and "about" in entry:
            verdicts.setdefault(entry["about"], set()).add(entry["verdict"])
    hypotheses = sorted(({**_brief(entry), "status": "refuted" if "refutes" in verdicts.get(entry["id"], ())
                          else "supported" if "supports" in verdicts.get(entry["id"], ()) else "open"}
                         for entry in case if entry["kind"] == "hypothesis"),
                        key=lambda item: (item["rank"], int(item["id"][1:])))
    grouped = {kind: [_brief(entry) for entry in case if entry["kind"] == kind]
               for kind in ("evidence", "cause", "fix", "escalation", "lesson")}
    state = _state(case)
    failed = _failed_fixes(case)
    challenge = _challenge(case) if state == "fixing" else None
    lead = "check the run shows the reported failure, or record a corrected --symptom; then " if len(case) == 1 else ""
    return {"path": str(path), "cases": sum(entry["kind"] == "symptom" for entry in entries), "state": state,
            "symptom": _brief(case[0]), "hypotheses": hypotheses, "evidence": grouped["evidence"],
            "cause": grouped["cause"][-1] if grouped["cause"] else None, "failed_fixes": failed,
            "fixes": grouped["fix"], "escalations": grouped["escalation"], "lessons": grouped["lesson"],
            **({"probe_required": True} if challenge else {}),
            "next_action": challenge or lead + _next_action(state, hypotheses, failed, grouped["lesson"], takes_req)}


def requirement_fixes(planning_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Recorded fixes by the requirement they name, with their case, for traceability; a fix held when it passed and
    no later fix in its case followed."""
    entries = _load(record_path(planning_dir))
    cases = [entry["id"] if entry["kind"] == "symptom" else None for entry in entries]
    for index, case in enumerate(cases):
        cases[index] = case or cases[index - 1]
    last = {case: entry["id"] for case, entry in zip(cases, entries) if entry["kind"] == "fix"}
    linked: dict[str, list[dict[str, Any]]] = {}
    for case, entry in zip(cases, entries):
        if entry["kind"] == "fix" and "req" in entry:
            linked.setdefault(entry["req"], []).append({
                "fix": entry["id"], "case": case, "outcome": entry["outcome"], "spec_delta": entry.get("spec_delta", False),
                "held": entry["outcome"] == "passed" and last[case] == entry["id"],
                **({"seen_passing": entry["seen_passing"]} if "seen_passing" in entry else {})})
    return linked


def _plan_requirements(planning: Path) -> tuple[Path, list[str], list[str]] | None:
    """Where a fix's requirement is listed, its IDs and the contract errors hiding them; None when the plan keeps none.

    A Direct record keeps no requirements; a state-first plan lists them in plan.md, and may list none.
    """
    mode = state_first.record_mode(planning)
    if mode == "direct":
        return None
    requirements, errors = planning_contract.requirements(planning)
    if mode != "state-first":
        return artifacts.requirement_source_spec(planning) or planning, requirements, errors
    return (planning / state_first.PLAN, requirements, errors) if requirements or errors else None


def _takes_req(planning: Path) -> bool:
    """Whether a fix here names its requirement; a plan that cannot be read yet is assumed to keep some."""
    try:
        return _plan_requirements(planning) is not None
    except (OSError, ValueError):
        return True


def _known_requirement(planning: Path, entry: dict[str, Any], checked: bool) -> None:
    """A checked fix names a requirement of a valid plan contract when the plan keeps any; a changed spec shows the
    change under Spec deltas."""
    if entry["kind"] != "fix":
        return
    plan = _plan_requirements(planning)
    if plan is None:
        if "req" in entry:
            raise ValueError(f"{planning} lists no requirements, as a Direct record or a state-first plan without IDs; "
                             "record the fix without --req.")
        return
    spec, requirements, errors = plan
    if "req" not in entry:
        if checked:
            raise ValueError(f"A fix with a check needs --req: the requirement of {spec} it restores, such as REQ-003.")
        return
    if errors:
        raise ValueError(f"The plan's contract for {spec} does not hold: {errors[0]} Correct it, then record the fix.")
    if entry["req"] not in requirements:
        raise ValueError(f"{entry['req']} is not a requirement of {spec}. Name the requirement the bug broke, or add "
                         "the missing one under ## Spec deltas there, mapped in the plan's contract when it has one.")
    if entry.get("spec_delta") and entry["req"] not in planning_contract.spec_delta_requirements(planning):
        spec = artifacts.requirement_source_spec(planning) or planning
        raise ValueError(f"--spec-delta needs a bullet correcting {entry['req']} under ## Spec deltas, the last "
                         f"section of {spec}: name it first on the bullet, or link the bullet from the contract when "
                         "it assigns the IDs.")


def view(planning_dir: Path) -> dict[str, Any] | None:
    """The saved record for status, or None when the planning directory has none."""
    path = record_path(planning_dir)
    entries = _brought(planning_dir, _load(path))
    return summary(path, entries, _takes_req(planning_dir)) if entries else None


def debug_record(args) -> int:
    planning = storage.resolve_path(args.planning_dir)
    path = record_path(planning)
    spent: dict[str, Any] = {}
    limit = None
    try:
        entry, command = _entry(args)
        # A capture can take minutes, so check the rules first, against the tree it runs on, and again under the lock.
        entries = _brought(planning, _load(path))
        case = _case(entries)
        _known_requirement(planning, entry, bool(command))
        if not command:
            _admit(entries, entry, None)
            if entry["kind"] == "fix":
                entry["failed_tree"] = _manual_tree(planning, args.target_dir, case[0]["run"])
        else:
            target = storage.looked_up(mutable_inputs.target_directory(planning, args.target_dir))
            check = {"command": command, "target": str(target)}
            _admit(entries, entry, check)

            def admit(tree: dict[str, str]) -> None:
                if entry["kind"] == "fix":
                    _admit(entries, entry, {**check, **tree})

            # The case's own target binds a first allowance when the plan names none; a symptom opens a new case.
            home = case[0]["run"].get("target") if case and entry["kind"] != "symptom" else None
            entry["run"], spent = _capture(planning, command, target, args.timeout, args.allowance_seconds, home, admit)
            limit = (spent.get("allowance") or {}).get("effective_timeout_seconds")
            limit = limit if limit is not None and limit < args.timeout else None
            if refusal := _refusal(entry["kind"], entry["run"], limit):
                return output.print_json({"success": False, "record_path": str(path), "run": _brief(entry)["run"],
                                          **spent, "error": refusal}, 1)
        record = storage.update_json_locked(path, lambda: {"version": 1, "entries": []},
                                            lambda saved: _append(saved, entry, planning, case[0]["id"] if case else None))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, "record_path": str(path), **spent, "error": str(exc)}, 1)
    warnings = _warnings(entry, limit, record["entries"])
    return output.print_json({"success": True, "record_path": str(path), "entry": entry, **spent,
                              **({"warnings": warnings} if warnings else {}),
                              "debug": summary(path, _brought(planning, record["entries"]), _takes_req(planning))})
