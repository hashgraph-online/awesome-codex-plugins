"""What a section still has to show here before it can be recorded: its check failing first, then passing.

One that another checkout recorded, which `carried` recognizes, shows it here again.
"""

from __future__ import annotations

import shlex
from contextlib import suppress
from pathlib import Path

from ..checks import compatibility, mutable_inputs, red_runs
from ..core import storage
from ..core.command_args import command
from . import actions
from .carried import BASELINE, Proof, led_command


def start_action(planning_dir: Path, section: str, target_dir: Path | None = None) -> str:
    """A started section's next step: its check fails first, then passes on the changed tree, then it is recorded."""
    if red_runs.current_red(planning_dir, section, target_dir) is not None:
        return f"implement {section} until its captured red check passes"
    pairing = red_runs.green_pairing(planning_dir, section, target_dir)
    if pairing == "stale":
        return f"rerun {section}'s passing check on the current source and contract, then review and record it"
    if pairing == "paired":
        return f"review {section}, then record it: its green reruns its captured red run"
    if pairing == "unchanged":
        return (f"make {section}'s change, or make its check independent of outside state, then rerun it: its check "
                "failed on this same source tree, and no --red-waiver excuses that")
    return (f"implement {section}: capture its check failing first, or record a --red-waiver with a green taken "
            "after the last edit")


def proof_commands(planning_dir: Path, target_dir: Path, section: str, found: Proof,
                   given: dict[str, list[str]]) -> dict[str, list[str]]:
    """The commands of a section to prove, from those `given` for any section: its recorded checks fill them."""
    filled = dict(given)
    if not mutable_inputs.set_up_here(planning_dir):
        filled["activate"] = command("implement-setup", "--sections-dir", str(planning_dir / "sections"), "--target-dir",
                                     str(target_dir), "--section", section)
    if found.check:
        filled["verify_section"] = actions.verify_command(planning_dir, target_dir, section, "--", *found.check)
    if "its check" in found.before:
        filled["verify_before"] = actions.verify_command(planning_dir, target_dir, section, "--before", "--",
                                                         *(found.check or ["<command>", "<argument>"]))
    if BASELINE in found.before and "activate" not in filled:
        argv = led_command(found.record["compatibility"]["baseline"]["command"], found.moved, found.record)
        original = compatibility.is_original(planning_dir, target_dir, section)
        for stage, options in (("baseline", [] if original else ["--before"]), ("candidate", [])):
            filled[f"verify_{stage}"] = actions.verify_command(planning_dir, target_dir, section, "--stage", stage, *options,
                                                               "--", *argv)
    return filled


def proof_action(planning_dir: Path, target_dir: Path, section: str, found: Proof) -> str:
    """What proving a section takes next: the runs on its source as it was, then the same checks on its change, a review
    and its record."""
    record, waiver = found.record, found.record.get("red_waiver")
    lead = _lead(planning_dir, section, found)
    stage = compatibility.status(planning_dir, target_dir, section)["stage"] if found.paired else None
    if stage == "activate" or not mutable_inputs.set_up_here(planning_dir):
        return (f"{lead}set the plan up in this checkout with implement-setup --section {section}"
                + (", which anchors its compatibility pair here" if found.paired else ""))
    if (not found.before and not waiver and stage in (None, "complete")
            and red_runs.green_pairing(planning_dir, section, target_dir)):
        return start_action(planning_dir, section, target_dir)
    source = record["verification_result"].get("source")
    after = [*(["capture --stage candidate with the same command"] if stage not in (None, "complete") else []),
             *(["capture each acceptance journey"] if record.get("journeys") else []),
             f"repeat its evidence by {source}" if source in red_runs.MANUAL_SOURCES else "capture its check passing",
             "review it", "record it" + (f" with --red-waiver {waiver['kind']} {shlex.quote(waiver['reason'])}" if waiver else "")]
    then = f"{', '.join(after[:-1])} and {after[-1]}"
    if not found.before:
        return f"{lead}{then}{_newer_checks(target_dir, section, found)}"
    earlier = found.before
    if BASELINE in earlier and compatibility.is_original(planning_dir, target_dir, section):
        lead, earlier = f"{lead}capture {BASELINE} with --stage baseline, then ", [item for item in earlier if item != BASELINE]
    copies = (f"capture {' and '.join(earlier)} with --before, which runs it in copies of this checkout, with the source from "
              "before the change and as it is, so allow twice its time; then ") if earlier else ""
    return f"{lead}{copies}{then}{_newer_checks(target_dir, section, found)}"


def _lead(planning_dir: Path, section: str, found: Proof) -> str:
    """Why a section has to be proven here, or that it need not be where the whole plan was finished elsewhere."""
    from ..project import unit_evidence

    with suppress(OSError, ValueError):
        if actions.whole_change_review(planning_dir)["state"] == "done" and unit_evidence.planned_unit(planning_dir).state == "done":
            return (f"this plan was finished in {found.place}, so nothing is left to do; to finish it here too, as attest-build "
                    f"needs, prove {section} here: ")
    return (f"{section} was recorded in {found.place}, which lets later sections build on it, but only runs made here count at "
            "Finish, so prove it here, once what its check needs is installed: ")


def _newer_checks(target_dir: Path, section: str, found: Proof) -> str:
    """What to do where the check files of a pair changed since it was recorded and may not fit its original source: put
    them back as they were then and, once they are, restore them in the end."""
    if not found.paired:
        return ""
    recorded = found.record["compatibility"]["baseline"]["checks"]
    now, _ = mutable_inputs.regular_tree_observations(target_dir, recorded, allow_missing=True)
    if (changed := [name for name, value in recorded.items() if now[name] != value]) and BASELINE in found.before:
        return (f". {', '.join(changed)} changed since: if the baseline fails with that, save any edits of your own there, put it "
                f"back as {section} was recorded with, and restore it once the section is recorded here")
    older = [name for name in recorded if name not in changed and _older(target_dir, name)]
    return f", then restore {', '.join(older)}, which is as it was then" if older else ""


def _older(target_dir: Path, name: str) -> bool:
    """Whether a file is as an earlier commit had it, unlike the last one."""
    if not storage.git(["--literal-pathspecs", "status", "--porcelain", "--", name], target_dir).stdout:
        return False
    blob = storage.git(["hash-object", "--", name], target_dir)
    return blob.returncode == 0 and bool(storage.git(["--literal-pathspecs", "log", "-1", "--format=%H",
                                                      f"--find-object={blob.stdout.strip()}", "--", name], target_dir).stdout)
