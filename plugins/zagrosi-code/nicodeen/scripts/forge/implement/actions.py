"""The next commands of a build, as arguments to run: verify, record and finish a section or the whole change."""

from __future__ import annotations

import re
from pathlib import Path

from ..checks import mutable_inputs
from ..core import policy, storage
from ..core.command_args import command
from ..plan import artifacts, sections
from . import state

# Finish's whole-change review (skills/implement/references/finish-review.md) saves
# review progress events with these note prefixes; whether they exist, not when, decides what is left. Only deferred
# section coverage reads time: the latest rulings cover the deferred sections recorded before them.
WHOLE_CHANGE_FINDINGS = "Whole-change findings:"
WHOLE_CHANGE_RULINGS = "Whole-change rulings:"
# Rulings from a review that ran declare what it covered right after the reviewer's model, which may hold a colon
# but no colon and space: "{model}: Reviewed: section-01-api, section-02-ui. {rulings}". Only that declaration covers
# a deferred section, so no other wording, such as "was not reviewed", needs parsing.
COVERAGE = re.compile(r"(?P<model>(?:(?!:\s).)+):\s+Reviewed:\s*(?P<sections>[^.;]*)")
# Rulings for a review that never ran start with this in place of the model, so they cover no deferred section.
NOT_REVIEWED = "Not reviewed:"
CAPTURE_INTEGRATION = "capture the authorized full test command once with implement-verify"
# A fix stales any receipt, so a current one already covers the fixes made before it.
# Learn follows the rulings on every path, including a skipped review; its target edits stale the receipt.
LEARN = "apply Learn from finish-review.md unless done"
FIX_WAVE = ("finish the whole-change fix wave from the findings in whole_change_review.notes: fix what is still open "
            "once, then {capture}, re-review only the fixes, save the rulings, " + LEARN + ", then postflight; "
            "never review the whole change again")
FINISH_ACTIONS = {
    ("due", True): (f"run the whole-change review, {LEARN}, then postflight with the current passing integration "
                    "receipt, then summarize"),
    ("due", False): f"{CAPTURE_INTEGRATION}, run the whole-change review, {LEARN}, then postflight; an unchanged receipt is reused",
    ("fixing", True): FIX_WAVE.format(capture=f"{CAPTURE_INTEGRATION} only if that changes files"),
    ("fixing", False): FIX_WAVE.format(capture=f"{CAPTURE_INTEGRATION} after the fixes"),
    ("done", True): (f"{LEARN}, then postflight with the current passing integration receipt, then summarize with the "
                     "rulings in whole_change_review.notes"),
    ("done", False): f"{LEARN}, then {CAPTURE_INTEGRATION}, then postflight; the whole-change review is done",
}
# Agents pass the saved start commit to git, so only a full object name may reach them.
OBJECT_NAME = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def implementation_profile(planning_dir: Path, profile: str | None = None) -> str:
    if profile is not None:
        return profile
    return state.load_implementation_config(planning_dir).get("profile", "solo")


def _valid_start(start: object) -> bool:
    if not isinstance(start, dict):
        return False
    commit, branch, dirty = start.get("commit"), start.get("branch"), start.get("dirty")
    return ((commit is None or isinstance(commit, str) and OBJECT_NAME.fullmatch(commit) is not None)
            and (branch is None or isinstance(branch, str))
            and isinstance(dirty, list) and all(isinstance(line, str) for line in dirty))


def whole_change_review(planning_dir: Path) -> dict:
    """Finish's review state and marked notes from saved progress and each section's compatibility pair, the commit
    implement setup started from, and the sections recorded with a deferred review, with those the latest rulings
    leave uncovered."""
    saved = state.load_implementation_state(planning_dir)
    review: dict = {"start": saved.get("start")}
    if deferred := state.deferred_sections(saved):
        review.update(deferred_sections=sorted(deferred), uncovered_sections=sorted(deferred))
    if review["start"] is not None and not _valid_start(review["start"]):
        # Ignored rather than sent for repair: the same file holds every section record.
        review.update(start=None, start_error=(f"Ignored the saved start in {state.implementation_state_path(planning_dir)}: "
                                               "it needs a full commit object name or null, a branch or null, and git status lines."))
    path = planning_dir / "implementation"
    try:
        path = storage.progress_path(path)  # DEC-003: this run's progress name; both names fail closed.
        progress = (state.validate_implementation_progress(storage.load_json(path), path)
                    if storage.has_record(path) else {})
        saved_events = [event for event in progress.get("events", []) if isinstance(event, dict)]
        events = [event for event in saved_events
                  if event.get("stage") == "review" and isinstance(event.get("notes"), str)
                  and event["notes"].startswith((WHOLE_CHANGE_FINDINGS, WHOLE_CHANGE_RULINGS))]
    except (OSError, ValueError) as exc:
        return {**review, "state": "unreadable", "error": str(exc), "path": str(path)}
    # An amendment or a re-anchor can loosen a contract, or what its checks protect, after its code exists, so the
    # review and the packet list each one: those progress saved, then those only a section's pair keeps, since
    # progress lost their events.
    listed = _listed_changes(planning_dir, saved_events)
    for stage, field in (("amended", "amendments"), ("reanchored", "reanchors")):
        if changes := [_row(event) for event in listed if event.get("stage") == stage]:
            review[field] = changes
    rulings = [event for event in events if event["notes"].startswith(WHOLE_CHANGE_RULINGS)]
    if deferred and rulings:
        latest = rulings[-1]
        review["uncovered_sections"] = uncovered_deferrals(
            deferred, latest["notes"].removeprefix(WHOLE_CHANGE_RULINGS), latest.get("timestamp"))
    return {**review, "state": "done" if rulings else "fixing" if events else "due",
            "notes": [event["notes"] for event in events]}


def _row(event: dict) -> dict:
    """An amendment or re-anchor as Finish lists it. Only a hand edit saves a finding that is not text; it reads as
    none."""
    return {"section": event.get("section"),
            "finding": reason if isinstance(reason := event.get("reason"), str) else None,
            "timestamp": event.get("timestamp")}


def _listed_changes(planning_dir: Path, events: list[dict]) -> list[dict]:
    """The saved events, then events for the amendments and re-anchors each section's live pair keeps that progress
    lost. A saved event a hand edit left naming no step or receipt already lists its change, so one copy equal to its
    row drops for each such event: the pair's copy, or else the one a later run saved again, which names its step or
    receipt. Other saved events never merge, so two changes saved in one second with one finding list alike."""
    from ..checks import compatibility
    from ..checks import pair_chain

    listed, kept = list(events), []
    for section in sections.check_section_progress(planning_dir).get("sections", []):
        pair = compatibility.kept_pair(planning_dir, section)
        copies = [] if pair is None else [*pair_chain.lost_reanchors(section, events, pair),
                                          *pair_chain.lost_amendments(section, events, pair)]
        again = [event for event in events
                 if pair_chain.saved_again(event) and not pair_chain.names_nothing(event, section)]
        for event in events:
            if not pair_chain.names_nothing(event, section):
                continue
            for pool in (copies, again):
                shown = next((index for index, copy in enumerate(pool)
                              if copy.get("stage") == event["stage"] and _row(copy) == _row(event)), None)
                if shown is not None:
                    dropped = pool.pop(shown)
                    listed = [item for item in listed if item is not dropped]
                    break
        kept += copies
    return [*listed, *kept]


def _declared_sections(body: str) -> set[str]:
    """Sections whole-change rulings, as the text after their prefix, declare their review covered. `Not reviewed`
    rulings, and a declaration holding anything but section IDs, declare none."""
    body = body.strip()
    match = None if body.startswith(NOT_REVIEWED) else COVERAGE.match(body)
    if match is None:
        return set()
    sections = {section.strip() for section in match["sections"].split(",")}
    return sections if all(policy.SECTION_RE.fullmatch(section) for section in sections) else set()


def uncovered_deferrals(deferred: dict, body: str | None, ruled_at: object) -> list[str]:
    """Deferred sections, each mapped to when it was recorded, that the latest whole-change rulings leave uncovered.

    As in the attestation, only the latest rulings count, and only for sections recorded before they were saved: an
    unproven section is never recorded, so rulings saved before it is reopened and recorded never cover it."""
    from ..team.group_evidence import utc_time

    def saved_since(recorded_at: object) -> bool:
        try:
            return utc_time(ruled_at) >= utc_time(recorded_at)
        except ValueError:  # A missing or unreadable time proves no order.
            return False

    declared = _declared_sections(body) if body is not None else set()
    return sorted(section for section, recorded_at in deferred.items()
                  if section not in declared or not saved_since(recorded_at))


def plan_commands(planning_dir: Path, depth: str, target_dir: Path, *, detached: bool = False) -> dict:
    commands = {
        "verify_plan": command("postflight", "--phase", "plan", "--planning-dir", str(planning_dir),
                               "--target-dir", str(target_dir), "--depth", depth, "--strict"),
        "implement_after_pass": command("implement-setup", "--sections-dir", str(planning_dir / "sections"),
                                        "--target-dir", str(target_dir), "--depth", depth),
    }
    if detached:
        commands["implement_after_pass"].extend([
            "--implementation-root", "<external-state-root>", "--admission-pinner", "<admission-pinner>",
            "--expected-admission-pinner-sha256", "<admission-sha256>",
            "--expected-implement-tool-sha256", "<tool-sha256>",
            "--expected-implement-skill-sha256", "<skill-sha256>",
            "--expected-implement-test-sha256", "<test-sha256>",
        ])
    return commands


def verify_command(planning_dir: Path, target_dir: Path | str, section: str, *tail: str) -> list[str]:
    """implement-verify for one section; the tail holds its options, then `--` and the check's argv."""
    return command("implement-verify", "--planning-dir", str(planning_dir), "--target-dir", str(target_dir),
                   "--section", section, *tail)


def postflight_command(planning_dir: Path, target_dir: Path | str, profile: str | None = None) -> list[str]:
    """The command that finishes a plan."""
    return command("postflight", "--phase", "implement", "--planning-dir", str(planning_dir),
                   "--sections-dir", str(planning_dir / "sections"), "--target-dir", str(target_dir),
                   "--depth", artifacts.planning_depth(planning_dir), "--profile", implementation_profile(planning_dir, profile),
                   "--strict")


def implementation_commands(planning_dir: Path, section: str | None = None, *, target_dir: Path | None = None,
                            pending: bool = False, profile: str | None = None) -> dict:
    target = str(mutable_inputs.target_directory(planning_dir, target_dir))
    depth = artifacts.planning_depth(planning_dir)
    profile = implementation_profile(planning_dir, profile)
    commands = {"postflight": postflight_command(planning_dir, target, profile)}
    payload = {"commands": commands}
    if section:
        from ..checks.red_runs import WAIVER_HELP, current_red
        from ..checks.verification import receipt_path

        # A deferred review has no section reviewer to name; the whole-change review at Finish covers it.
        deferred = state.review_deferrable(planning_dir)
        commands["record"] = command(
            "implement-record-section", "--sections-dir", str(planning_dir / "sections"), "--section", section,
            "--target-dir", target, "--depth", depth, "--profile", profile,
            "--review-status", policy.DEFERRED_REVIEW if deferred else "<review-status>",
            "--verification-receipt", str(receipt_path(planning_dir, section)),
            "--file", "<changed-file>", "--model", "<model>", *([] if deferred else ["--review-model", "<review-model>"]),
            "--flight", "strict" if pending else "off",
        )
        fill = ("changed files and the models that wrote the section" if deferred else
                "pass/fixed review, changed files, and the models that wrote and reviewed the section")
        payload["record_inputs"] = (f"Capture the authorized targeted checks with verify_section: failing before the "
                                    f"change (a red run), then the same argv passing after it. Then replace record "
                                    f"placeholders with actual {fill}: the ID the host reports, else the model passed, "
                                    "else host default. The receipt must still match current inputs.")
        # After a red run, the green reruns it on the changed tree.
        commands["verify_section"] = verify_command(planning_dir, target, section,
                                                    *(current_red(planning_dir, section, Path(target))
                                                      or ["--", "<command>", "<argument>"]))
        payload["record_options"] = {"--test-file": "Repeat for actual changed test files.",
                                     "--commit": "Existing commit only; follow the user's Git authorization.",
                                     "--notes": "One string holding every justified review deferral; the whole-change review at Finish reports them.",
                                     "manual_evidence": "Replace --verification-receipt with --verification-source attestation|inspection --verification-outcome passed --verification TEXT. This labels manual evidence, not captured execution.",
                                     "--red-waiver": f"Only when no captured check can fail first: {WAIVER_HELP}."}
        from ..checks import compatibility

        progress = compatibility.status(planning_dir, Path(target), section)
        payload["compatibility"] = progress
        stage = progress["stage"]
        if stage == "activate":
            commands["activate"] = command("implement-setup", "--sections-dir", str(planning_dir / "sections"),
                                            "--target-dir", target, "--section", section, "--depth", depth, "--profile", profile)
            payload["next_action"] = "activate this section before changing source, then capture caller checks against the original code"
        elif stage in {"baseline", "candidate"}:
            commands[f"verify_{stage}"] = verify_command(planning_dir, target, section, "--stage", stage, "--",
                                                          *progress.get("command", ["<command>", "<argument>"]))
            payload["next_action"] = ("capture caller checks against the unchanged original source before implementation"
                                      if stage == "baseline" else "implement the section, then rerun the unchanged caller checks and verify the requested change")
        elif stage == "reanchor":
            commands["reanchor"] = command("implement-reanchor", "--planning-dir", str(planning_dir), "--target-dir",
                                           target, "--section", section, "--reason", "<finding>")
            payload["next_action"] = ("restore the Compatibility declaration, or re-anchor its pair with the finding "
                                      "that changed it, adding --base <commit> when it declares new source paths; "
                                      "implement-reanchor then needs a fresh baseline and candidate")
        elif stage == "blocked":
            pair = compatibility.kept_pair(planning_dir, section) if progress.get("reanchors") else None
            if (pair is not None and pair["reanchors"][-1]["reason"] == compatibility.CAME_ALONG
                    and not compatibility.has_baseline(planning_dir, section)):
                commands["verify_baseline"] = verify_command(planning_dir, target, section, "--stage", "baseline", "--before", "--",
                                                              "<command>", "<argument>")
                payload["next_action"] = ("capture caller checks with --stage baseline --before, which runs them in a copy with the "
                                          "original source, as it changed already; then go on with the section")
            else:
                payload["next_action"] = "resolve the compatibility evidence error before implementation or completion"
    else:
        from ..checks.verification import integration_report

        integration = integration_report(planning_dir, Path(target))
        payload["integration_verification"] = integration
        payload["test_command"] = sections.check_section_progress(planning_dir).get("project_config", {}).get("test_command")
        review = payload["whole_change_review"] = whole_change_review(planning_dir)
        if not integration["success"]:
            from ..checks.verification import host_shell_inputs, integration_command

            try:
                environment, argv = integration_command(planning_dir)
            except ValueError as exc:
                # The implement-verify refusal and plan postflight give this same reason.
                environment, argv = [], ["<command>", "<argument>"]
                payload["test_command_error"] = str(exc)
            commands["verify_integration"] = command("implement-verify", "--planning-dir", str(planning_dir),
                                                     "--target-dir", target, "--", *argv)
            if environment:
                payload["integration_inputs"] = host_shell_inputs(environment)
        payload["next_action"] = (
            "repair the file at whole_change_review.path, then check status again"
            if review["state"] == "unreadable" else FINISH_ACTIONS[review["state"], integration["success"]]
        )
        if review["state"] != "unreadable" and (uncovered := review.get("uncovered_sections")):
            payload["next_action"] += (f"; the latest whole-change rulings, from a review that ran after the deferred "
                                       f"records, must declare Reviewed: {', '.join(uncovered)} right after the "
                                       "reviewer's model")
    return payload
