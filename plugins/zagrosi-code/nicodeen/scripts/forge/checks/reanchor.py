"""Anchor a section's compatibility pair to its original source, and re-anchor it after review changes its declaration.

`activate` does the first when a build starts, `anchor_here` where a plan goes on in another checkout, and the
`implement-reanchor` command the second.
"""

from __future__ import annotations

import argparse
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
from typing import Any, NamedTuple

from ..changes import diffs
from ..core import output, storage
from ..core.throwaway import ThrowawayFolder
from ..implement import state
from ..implement.progress import (ProgressSteps, Refusal, admitted_contract, progress_steps, refused, restore,
                                  restored_notes)
from . import compatibility, mutable_inputs, pair_chain
from .compatibility import (anchored_identity, declaration, observe_declared, pair_identity, read_pair, receipt_path,
                            require_first_activation, validate_live_pair)

# One checkout writes every file of a base, so it gets the minute each file had when one `cat-file` read it, up to a
# cap: Git stops within the cap, and no count of files reaches the timeouts CPython's `poll` refuses, above about 24.8
# days. On Windows, CPython then waits for the pipes a stuck smudge filter still holds.
CHECKOUT_SECONDS_PER_FILE = 60
CHECKOUT_SECONDS_CAP = 600


class _Found(NamedTuple):
    """The section's receipt as this run read it, the pair it holds, every source hash the pair's receipts recorded
    and the declaration that replaces the pair's."""

    path: Path
    raw: bytes
    pair: compatibility.AmendablePair
    recorded: dict[str, str]
    declared: dict


def implement_reanchor(args: argparse.Namespace) -> int:
    """Bind a section's pair to its changed declaration. Kept source paths carry their origin hashes and the origin's
    time verbatim; new ones hash from a proven base commit. The replaced receipt stays byte for byte in history, its
    baseline and candidate move to prior attempts, and the section needs both captured again."""
    from ..implement import direct, state_first

    planning = storage.resolve_path(args.planning_dir)
    if direct.active(planning):
        return direct.redirect(planning)
    if state_first.active(planning):
        return state_first.redirect(planning)
    section = args.section
    try:
        reason = args.reason.strip()
        if not pair_chain.is_finding(reason):  # A pair keeps its findings for good.
            raise Refusal("reanchor-refused", "--reason must be one printable line naming the review finding or "
                          "ruling that changed the declaration, not a placeholder.")
        state.plan_section(planning, section)
        compatibility.require_activation(planning, section)
        _unproven(planning, section)
        target = mutable_inputs.target_directory(planning, args.target_dir)
        found = _found(planning, target, section)
        if found.pair.pair["declaration"] == found.declared:
            if args.base is not None:
                raise Refusal("reanchor-refused", "--base proves only newly declared source paths, and the "
                              f"declaration of {section} is unchanged; rerun without --base.")
            return _restore(planning, section, found)
        saved = _reanchor(planning, target, section, found, reason, args.base)
        entry = saved["entry"]
        return output.print_json({
            "success": True, "planning_dir": str(planning), "receipt_path": str(found.path),
            "superseded_receipt": str(compatibility.history_folder(planning, section) / f"{entry['superseded']}.json"),
            "reanchor": entry, "event": saved["event"],
            **({"restored": saved["restored"], "note": " ".join(saved["notes"])} if saved["notes"] else {}),
            "next_action": _next_action(target, entry["base"], found.declared)})
    except Refusal as exc:
        return state_first.failure(planning, exc.code, str(exc))
    except TimeoutError as exc:
        return state_first.failure(planning, "reanchor-busy", f"{exc}. Another command holds that lock (a capture "
                                   "keeps the verification lock until its checks finish); nothing was re-anchored, so "
                                   "rerun this command once it is free.")
    except (ValueError, subprocess.SubprocessError) as exc:  # Activation refusals keep their own codes.
        return refused(planning, "reanchor-refused", exc)
    except OSError as exc:
        return state_first.failure(planning, "reanchor-unsaved", f"The re-anchor stopped ({exc}); rerun this command "
                                   "once the plan's files can be read and written: it saves again any re-anchor the "
                                   "pair kept and progress lost.")


def anchor_here(planning: Path, target: Path, section: str) -> dict[str, Any]:
    """The pair of another checkout anchored in this one, for a setup that holds the verification lock. Its original
    source stays the one hashed there; its baseline and candidate have to be captured here."""
    found = _found(planning, target, section)
    return _reanchor(planning, target, section, found, compatibility.CAME_ALONG, None, locked=True)["pair"]


def _unproven(planning: Path, section: str) -> None:
    if error := state.reopen_error(planning, section):
        raise Refusal("section-unproven", error)


def _found(planning: Path, target: Path, section: str) -> _Found:
    declared = compatibility.declaration(planning, section)
    if not declared or declared["mode"] != "required":
        raise Refusal("reanchor-refused", f"{section} no longer declares required compatibility checks, so nothing "
                      "binds a pair to re-anchor; restore a required declaration first.")
    path = compatibility.receipt_path(planning, section)
    if not storage.has_record(path):  # Activation was checked: only a recorded section gets here without its pair.
        raise compatibility.OriginMissing(f"Compatibility origin is missing for {section}; restore the original "
                                          f"receipt at {path}.")
    raw = path.read_bytes()
    pair, recorded = compatibility.anchored(planning, target, section, path, raw)
    return _Found(path, raw, pair, recorded, declared)


def _reanchor(planning: Path, target: Path, section: str, found: _Found, reason: str, base: str | None, *,
              locked: bool = False) -> dict[str, Any]:
    """Write the pair bound to the current declaration, contract and folders, and return it with its entry, its event and
    what the run restored. A caller may hold the verification lock already."""
    from .verification import archive_receipts, verification_lock

    old, declared = found.pair.pair, found.declared
    recorded = old["origin"]["source"]
    added = [name for name in declared["source_paths"] if name not in recorded]
    if added and base is None:
        raise Refusal("reanchor-refused", f"{section} now declares source paths its origin never recorded "
                      f"({', '.join(added)}); name the commit holding their original source with --base <commit>: "
                      "HEAD or an ancestor, authored and committed before activation, that reproduces every source "
                      "hash the pair recorded.")
    if base is not None and not added:
        raise Refusal("reanchor-refused", "--base proves only newly declared source paths, and this declaration adds "
                      "none; rerun without --base.")
    progress_steps(section, list(compatibility.progress_events(planning)), found.pair)  # Refused before the lock.
    commit, proven = (_base_source(target, base, old["origin"]["captured_at"], found.recorded, added)
                      if base is not None else (None, {}))
    admitted, snapshot = admitted_contract(planning, section, target, "re-anchor the section")
    # Unchanged source paths keep the origin as it is; otherwise kept hashes carry over and new ones come from the base.
    origin = old["origin"] if set(declared["source_paths"]) == set(recorded) else {
        **old["origin"], "source": {name: recorded[name] if name in recorded else proven[name]
                                    for name in declared["source_paths"]}}
    superseded = hashlib.sha256(found.raw).hexdigest()
    saved: dict[str, Any] = {}

    def record(progress: dict) -> None:
        events = _events(planning, section, progress)
        lost, steps = _put_back(section, events, found.pair)
        now = storage.now_iso()
        # The entry keeps every amendment it supersedes, those a stopped run left unbound included.
        entry = {"reason": reason, "reanchored_at": now, "superseded": superseded,
                 "amendments": [*found.pair.amendments, *steps.unbound], "declaration": old["declaration"],
                 "base": commit}
        saved["pair"] = compatibility.reanchored_pair(planning, target, section, old, declared, origin, entry)
        archive_receipts(planning, [found.path])  # The receipt stays byte for byte, under its own SHA-256.
        storage.write_json(found.path, saved["pair"])  # Before progress: a rerun saves an event progress then lacks.
        saved["event"] = {"timestamp": now, "section": section, "stage": "reanchored", "command": None,
                          "result": None, "notes": None, "reason": reason, "snapshot": snapshot,
                          "compatibility": {"superseded": superseded}}
        saved["entry"] = entry
        saved["restored"], saved["notes"] = [*lost, *steps.restored], restored_notes(lost, steps) + (
            ["This re-anchor also superseded the amendment a stopped run saved, which the pair did not bind yet."]
            if steps.unbound else [])
        events.append(saved["event"])

    with nullcontext() if locked else verification_lock(planning):
        _unchanged_meanwhile(planning, section, found, admitted)
        storage.update_json_locked(storage.progress_path(planning / "implementation"), _new_progress, record)
    return saved


def _next_action(target: Path, commit: str | None, declared: dict[str, Any]) -> str:
    """How to capture the fresh baseline on the original source without losing work. The restore overwrites every
    tracked file under the paths, whoever changed it, so every change is saved first in a WIP commit, new files
    included, which the reset then undoes, keeping every change, so nothing a commit should leave out stays in history;
    a bare stash leaves new files behind, on a stack every checkout of the repository shares. A commit is the user's to
    allow, so the agent asks first, and undoes a refused one's save before it asks. `add --sparse` takes in edits to
    files a sparse checkout leaves out that the work tree holds again. Git runs in the target, whose paths the
    declaration lists, and reads them literally, so `app/[slug]` matches no other folder. `--attr-source`, from Git
    2.41, reads the commit's attributes, not the work tree's, and `--no-overlay` removes tracked files the commit lacks,
    such as a move's destination, which the paths name once the section has created it. Without --base no commit is
    proven, so the agent names the one activation started from; the baseline capture refuses any source but the
    origin, and the work comes back either way."""
    moved = [path for path in declared.get("source_moves", {}).values() if os.path.lexists(target / path)]
    paths = [*declared["source_paths"], *moved]
    name, listed = commit or "<commit>", shlex.join(paths)
    git, source = f"git -C {shlex.quote(str(target))} --literal-pathspecs", "" if commit else (
        " from the commit activation started from")
    save, refused, restored, reset = _mark_steps(target, paths, git, listed)
    return (f"a WIP commit saves the work, so if commits are not yours to make, ask the user first; {save}commit every "
            f"uncommitted change, new files included, with {git} add -A --sparse and a WIP commit, never a bare git "
            f"stash; if hooks refuse the commit, undo the save with {git} reset{refused} and ask the user; the restore "
            f"below overwrites every tracked file under its paths, so let nothing edit them until the work is back; "
            f"restore the original source{source} with {git} --attr-source={name} checkout --no-overlay {name} -- "
            f"{listed}, which needs Git 2.41 or later, reads that commit's attributes and removes the files there it "
            f"lacks; {restored}capture --stage baseline with its checks; bring the work back with {git} checkout "
            f"--no-overlay HEAD -- {listed}, even if the baseline is refused; if you made a WIP commit, undo it with "
            f"{git} reset HEAD~1, which keeps every change, and never push it; {reset}then capture --stage candidate "
            f"with the same command; a re-anchor closes no work")


class _Marks(NamedTuple):
    """Index marks under the restore's paths. `clear` holds, by flag, the files whose changes Git leaves out of a
    commit, which the save unmarks; `again` those of them HEAD holds, as the reset that undoes the save takes the others
    out of the index, where no mark holds. `absent` holds the skip-worktree files the work tree lacks, as a sparse
    checkout leaves them: they hold no change, and once unmarked a commit would delete them, but a checkout writes them
    where its commit holds another version. `sparse` says a sparse checkout is on, whose `reapply` takes them out
    again."""
    clear: dict[str, list[str]]
    again: dict[str, list[str]]
    absent: list[str]
    sparse: bool


def _marks(target: Path, paths: list[str]) -> _Marks:
    """The marks under `paths`, naming each file as the file system spells it. Raises ValueError when Git cannot say."""
    from ..delivery.attestation import _git

    clear: dict[str, list[str]] = {}
    absent: list[str] = []
    for raw, flag in diffs.hidden_entries(_git(target, "ls-files", "-v", "-z", "--", *paths)):
        name = os.fsdecode(raw)
        if flag == "skip-worktree" and not os.path.lexists(target / name):
            absent.append(name)
        else:
            clear.setdefault(flag, []).append(name)
    held = set(os.fsdecode(_git(target, "ls-tree", "-r", "-z", "--name-only", "HEAD", "--", *paths)).split("\0")
               if clear else ())
    again = {flag: kept for flag, names in clear.items() if (kept := [name for name in names if name in held])}
    sparse = _git(target, "config", "--type=bool", "--default=false", "core.sparseCheckout").strip() == b"true"
    return _Marks(clear, again, absent, sparse)


def _mark_steps(target: Path, paths: list[str], git: str, listed: str) -> tuple[str, str, str, str]:
    """What next_action says of the marks under `paths`: before the save, after a refused commit, after the restore
    and after the reset. When Git cannot say which files it hides, it names how to find them, as the restore would
    overwrite their edits. A sparse checkout's `reapply` runs before the marks are set again, as it would write a file
    it finds marked inside its patterns."""
    try:
        marks = _marks(target, paths)
    except ValueError as exc:
        unknown = (f"Git could not say which files under the paths it hides from a commit ({exc}), so list them with "
                   f"{git} ls-files -v -- {listed}: clear the marks on those it tags in lowercase or with S that the "
                   f"work tree holds, with {git} update-index --no-assume-unchanged or --no-skip-worktree, and set them "
                   f"again after any reset; if a sparse checkout is on, run {git} sparse-checkout reapply after the "
                   f"restore and after the reset; ")
        return unknown, "", "", ""
    files = sorted({name for names in marks.clear.values() for name in names})
    unmark, remark = (" and ".join(f"{git} update-index --{prefix}{flag} -- {shlex.join(names)}"
                                   for flag, names in found.items())
                      for prefix, found in (("no-", marks.clear), ("", marks.again)))
    which = "its mark" if len(files) == 1 else "their marks"
    save = f"Git hides changes to {', '.join(files)} from a commit, so clear {which} with {unmark}; " if files else ""
    again = f"set the marks again with {remark}" if marks.again else ""
    restored = out = ""
    if marks.sparse:
        restored = (f"run {git} sparse-checkout reapply, as a checkout writes files the sparse checkout leaves out "
                    "wherever its commit holds another version; ")
        out = f"run {git} sparse-checkout reapply again; "
    elif marks.absent:
        one, names = len(marks.absent) == 1, ", ".join(marks.absent)
        keep = f"{git} update-index --skip-worktree -- {shlex.join(marks.absent)}"
        restored = (f"a checkout writes {names}, which Git marks skip-worktree and the work tree lacks, wherever its "
                    f"commit holds another version, so set {'its mark' if one else 'their marks'} again with {keep} "
                    f"and delete {'it if the restore wrote it' if one else 'those the restore wrote'}; ")
        out = (f"set the {'mark' if one else 'marks'} on {names} again with {keep} and delete "
               f"{'it if the checkout wrote it' if one else 'those the checkout wrote'}; ")
    return save, f", {again}" if again else "", restored, f"{out}{again}; " if again else out


def _restore(planning: Path, section: str, found: _Found) -> int:
    """With the declaration unchanged, a run only saves again the events progress lost of re-anchors and amendments
    the pair keeps; otherwise the change is an amendment's."""
    from .verification import verification_lock

    lost, steps = _put_back(section, list(compatibility.progress_events(planning)), found.pair)
    if not lost and not steps.restored:
        since = "its last re-anchor" if found.pair.reanchored else "activation"
        raise Refusal("reanchor-unneeded", f"The Compatibility declaration of {section} is unchanged since {since}, "
                      "so there is nothing to re-anchor; record a contract-only change as an amendment: "
                      f"implement-progress --section {section} --stage amended --reason '<finding>'.")
    restored: dict[str, Any] = {}

    def record(progress: dict) -> None:
        restored["lost"], restored["steps"] = _put_back(section, _events(planning, section, progress), found.pair)

    with verification_lock(planning):
        _unchanged_meanwhile(planning, section, found, None)
        saved = storage.update_json_locked(storage.progress_path(planning / "implementation"), _new_progress, record)
    lost, steps = restored["lost"], restored["steps"]
    notes = [*restored_notes(lost, steps), "The declaration is unchanged since, so this run's --reason was not recorded."]
    return output.print_json({"success": True, "planning_dir": str(planning), "receipt_path": str(found.path),
                              "restored": [*lost, *steps.restored], "event_count": len(saved["events"]),
                              "note": " ".join(notes)})


def _put_back(section: str, events: list, pair: compatibility.AmendablePair) -> tuple[list[dict], ProgressSteps]:
    """Save again, where they happened, the events progress lost of the re-anchors and amendments the pair keeps."""
    lost, steps = pair_chain.lost_reanchors(section, events, pair.pair), progress_steps(section, events, pair)
    restore(events, section, steps.restored, lost)
    return lost, steps


def _events(planning: Path, section: str, progress: dict) -> list:
    """Progress events under the progress lock, which an unproven section, checked again, keeps unchanged."""
    state.validate_implementation_progress(progress, storage.progress_path(planning / "implementation"))
    _unproven(planning, section)
    return progress.setdefault("events", [])


def _new_progress() -> dict[str, Any]:
    return {"events": [], "created_at": storage.now_iso()}


def _unchanged_meanwhile(planning: Path, section: str, found: _Found, admitted: str | None) -> None:
    """The receipt and declaration, and the contract admission checked, as this run found them before waiting for the
    lock."""
    path = found.path
    if (not path.is_file() or path.read_bytes() != found.raw
            or compatibility.declaration(planning, section) != found.declared
            or (admitted is not None and compatibility.contract_digest(planning, section) != admitted)):
        raise Refusal("reanchor-refused", f"The compatibility pair, declaration or contract of {section} changed while "
                      "this run waited for the lock; rerun this command.")


def _dated(target: Path, commit: str) -> datetime:
    """The later of a commit's author and committer dates, from the commit object itself, so no log setting changes
    them. Amending, rebasing and cherry-picking keep the author date but not the committer date."""
    from ..delivery.attestation import _git

    header = _git(target, "cat-file", "commit", commit).split(b"\n\n", 1)[0]
    dates = [datetime.fromtimestamp(int(line.rsplit(b" ", 2)[1]), timezone.utc)
             for line in header.split(b"\n") if line.startswith((b"author ", b"committer "))]
    if len(dates) != 2:
        raise ValueError(f"--base {commit} has no author and committer dates.")
    return max(dates)


def _base_source(target: Path, base: str, captured_at: str, recorded: dict[str, str],
                 added: list[str]) -> tuple[str, dict]:
    """The hashes of newly declared source paths as `base` holds them in checkout form, once `base` is proven to hold
    the original source: HEAD or an ancestor of it, dated before the origin, reproducing every source hash the pair's
    receipts recorded, dropped paths included. A later commit could hold the section's own edits, so it never proves
    an origin. Git reads only the target's repository, as attestations do: no inherited repository setting or
    replacement object changes what the commit holds."""
    from ..delivery.attestation import _failed, _git, _run_git
    from ..delivery.attestation_records import EvidenceError
    from ..core.git_files import tree_modes

    try:
        found = _run_git(target, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{base}^{{commit}}")
        if found.returncode == 1 and not found.stderr.strip():  # --quiet: the name resolves to no commit.
            raise Refusal("reanchor-refused", f"--base {base} names no commit in {target}.")
        if found.returncode:
            raise _failed(found, "rev-parse")
        commit = found.stdout.decode().strip()
        ancestry = _run_git(target, "merge-base", "--is-ancestor", commit, "HEAD")
        if ancestry.returncode not in (0, 1):
            raise _failed(ancestry, "merge-base")
        if ancestry.returncode == 1:
            raise Refusal("reanchor-refused", f"--base {commit} is neither HEAD nor an ancestor of it, so it may hold "
                          "source this branch never had.")
        captured = pair_chain.instant(captured_at)
        if captured is None:
            raise Refusal("reanchor-refused", "The pair's origin records no time a base commit can be checked against "
                          f"({captured_at!r}).")
        # Git dates a commit to the second, so only a commit dated a whole second before the origin's time precedes it.
        if (dated := _dated(target, commit)) + timedelta(seconds=1) > captured:
            raise Refusal("reanchor-refused", f"--base {commit} is dated {dated.isoformat()}, not before activation "
                          f"recorded the origin at {captured_at} (Git dates commits to the second): a commit written, "
                          "amended or rebased since may hold the section's own edits; name the commit activation "
                          "started from.")
        names = list(dict.fromkeys([*recorded, *added]))
        # Index paths start at the repository's top level, which may sit above the target.
        prefix = os.fsdecode(_git(target, "rev-parse", "--show-prefix").rstrip(b"\n"))
        listings, files = [], {}
        for name in names:
            listings.append(_git(target, "ls-tree", "-r", "-z", "--full-name", commit, "--", name))
            if not (held := tree_modes(listings[-1])):
                raise Refusal("reanchor-refused", f"--base {commit} holds no {name}.")
            files.update(held)
        if linked := sorted(path.removeprefix(prefix) for path, mode in files.items()
                            if mode not in ("100644", "100755")):
            raise Refusal("reanchor-refused", f"--base {commit} holds {', '.join(linked)} as links or submodules, "
                          "which compatibility inputs never are.")
        with ThrowawayFolder() as scratch:
            # One temporary index and one checkout write every file as `git --attr-source=<base> checkout <base> --
            # <path>` would: with the base's own `.gitattributes`, this repository's filters and the umask, whatever
            # the work tree holds now. The index never splits, which would leave a shared index file in `.git`.
            index, copy = {"GIT_INDEX_FILE": str(Path(scratch, "index"))}, Path(scratch, "copy")
            _git(target, "-c", "core.splitIndex=false", "update-index", "-z", "--index-info",
                 data=b"".join(listings), environment=index)
            checkout = _run_git(target, f"--attr-source={commit}", "checkout-index", "--all",
                                f"--prefix={copy.as_posix()}/", environment=index,
                                timeout=min(CHECKOUT_SECONDS_PER_FILE * len(files), CHECKOUT_SECONDS_CAP))
            if checkout.returncode == 129 and b"--attr-source" in checkout.stderr:  # Git names an unknown option.
                raise Refusal("reanchor-refused", "--base needs Git 2.41 or later, whose --attr-source reads "
                              "attributes from the base commit; this Git does not know the option.")
            if checkout.returncode:
                raise _failed(checkout, "checkout-index")
            source, _ = mutable_inputs.regular_tree_observations(copy / prefix, names)
    except (OSError, EvidenceError) as exc:  # Git or the scratch copy failed, not the plan's files.
        raise ValueError(f"--base {base} could not be read in {target} ({exc}).") from exc
    if differing := [name for name in recorded if source[name] != recorded[name]]:
        raise Refusal("reanchor-refused", f"--base {commit} does not reproduce the origin recorded for "
                      f"{', '.join(differing)}, so it is not the source activation saw; name the commit activation "
                      "started from.")
    return commit, {name: source[name] for name in added}


def activate(planning: Path, target: Path, section: str) -> dict | None:
    """Anchor the selected section once. The setup caller holds the mutable lock."""
    mutable_inputs.prepared_contract(planning, target)
    declared = declaration(planning, section)
    if not declared or declared["mode"] == "not_required":
        return declared
    path = receipt_path(planning, section)
    if storage.has_record(path):
        pair = read_pair(path)
        identity, moved = anchored_identity(planning, target, section, declared, pair)
        validate_live_pair(planning, pair, identity)
        if moved is None or state.reopen_error(planning, section):  # An unproven section waits for the user as it is.
            return pair
        return anchor_here(planning, target, section)
    identity = pair_identity(planning, target, section, declared)
    require_first_activation(planning, section)
    source, _ = observe_declared(target, declared, allow_missing_checks=True)
    pair = {**identity, "origin": {"source": source, "captured_at": storage.now_iso()}, "prior_attempts": []}
    mutable_inputs.prepared_contract(planning, target)
    storage.write_json(path, pair)
    return pair
