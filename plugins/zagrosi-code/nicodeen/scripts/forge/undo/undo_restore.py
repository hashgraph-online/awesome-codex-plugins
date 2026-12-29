"""Show what an undo would do, or do it: `show` and `restore`, which saves the present first."""

from __future__ import annotations

import os
from contextlib import suppress
from pathlib import Path
from typing import Any

from ..core import storage as _storage
from ..core import wording as _wording
from .undo_pick import Pick, begin_undo, current_session, last_changed, left_alone, set_aside, whole_plan
from .undo_plan import FIRST, Entry, Plan, Present, by_reason, some_names, standing_content
from .undo_save import head_commit, read_states, save_present, tidy
from .undo_scan import Folders, folders_above, through_link
from .undo_store import LOCK_SECONDS, RESCUE, Store, UndoError, join_names, object_sizes, scratch_index, split_names

SHOWN = 12  # Names a line lists before it counts the rest.
DIFF_LIMIT = 200_000


def _describe(present: Present, saved: dict[str, Any], picks: list[Pick], names: list[str], plan: Plan, *, chosen: bool) -> dict[str, Any]:
    """What an undo does, or would do, and what to know about it."""
    session, head, warnings = current_session(), head_commit(present.store), []
    brings = _brings(picks, names)
    if not brings and len({other["session"] for other in saved["states"] if other["id"] >= picks[-1][0]["id"] and other.get("session")}) > 1:
        warnings.append("Several sessions worked here since; this takes back what each of them changed in these files.")
    turns = [state for state in saved["states"] if state["kind"] == "turn" and session and state.get("session") == session]
    if not chosen and turns and picks[0][0] is turns[-1]:
        earlier = last_changed(present, [state for state in saved["states"] if state["id"] < turns[-1]["id"]], next(iter(picks[0][1]), None))
        warnings.append("This is the start of the turn you are in" + (f"; what came before it starts at state {earlier['id']}." if earlier else "."))
    if any(state["head"] != head for state, _ in picks):
        warnings.append("Commits made since stay: only files change, so Git then shows the difference.")
    kept = dict(plan.kept)
    if brings:
        kept |= dict.fromkeys(set_aside(present.store, picks[0][0])[1],
                              "changed since it was set aside; name it with --path to go back to that all the same")
    for name in names:
        state = next((state for state, some in picks if name in some), None)
        if not state:
            kept |= left_alone(present, saved["states"], [name]) or {name: "no saved state holds another version"}
        elif not (alone := present.plan(state, [name])).does and not alone.kept:
            kept[name] = "it is as that state holds it"
    return {"state": public_state(picks[0][0]),
            **({"states": [{**public_state(state), "paths": some} for state, some in picks]} if len(picks) > 1 else {}),
            **({"paths": [name for _, some in picks for name in some]} if names else {}),
            **{verb: sorted(name for name, does in plan.does.items() if does == verb) for verb in ("changed", "back", "removed")},
            "kept": by_reason(kept), **({"warnings": warnings} if warnings else {})}


def _brings(picks: list[Pick], names: list[str]) -> bool:
    """Whether this brings back work that was set aside, which takes nothing back: only that is for some files that nobody named."""
    return bool(picks[0][1]) and not names


def public_state(state: dict[str, Any]) -> dict[str, Any]:
    return {key: state[key] for key in ("id", "at", "kind", "label", "undone") if key in state}


def show(store: Store, number: int | None, paths: list[str], patch: bool = False, passed: bool = False) -> dict[str, Any]:
    with _storage.file_lock(store.log, LOCK_SECONDS):
        saved = read_states(store)
        present, names, picks, _ = begin_undo(store, saved, number, paths, passed)
        plan = whole_plan(present, picks)
        result = _describe(present, saved, picks, names, plan, chosen=passed or number is not None)
        if patch:
            _add_patch(store, plan, names, result)
        return result


def _add_patch(store: Store, plan: Plan, names: list[str], result: dict[str, Any]) -> None:
    """The lines going back changes. Those of a file Git ignores, which may be secrets, show only when it was named."""
    named = {store.same(name) for name in names}
    unsaid = {name for name in plan.does if name in plan.ignored and store.same(name) not in named}
    trees = []
    for side in (plan.now, plan.then):
        with scratch_index(store) as index:
            _fill(store, index, {name: entry for name, entry in side.items() if name not in unsaid})
            trees.append(store.word("write-tree", index=index))
    text = store.git("diff-tree", "-r", "-p", "--no-renames", "--no-ext-diff", "--no-textconv", *trees).decode("utf-8", "replace")
    result["diff"] = text[:DIFF_LIMIT]
    warnings = ["The patch is cut short; name files with --path for the rest."] if len(text) > DIFF_LIMIT else []
    if unsaid:
        warnings.append(f"Not in the patch: {some_names(sorted(unsaid)[:FIRST], len(unsaid))}. Git ignores what may hold secrets; name a file with "
                        "--path to see its lines.")
    if warnings:
        result["warnings"] = [*result.get("warnings", []), *warnings]


def _fill(store: Store, index: Path, entries: dict[str, Entry]) -> None:
    store.git("update-index", "-z", "--index-info", index=index,
              data=join_names(f"{entry.mode} {entry.blob}\t{name}" for name, entry in entries.items()))


def restore(store: Store, number: int | None, paths: list[str], passed: bool = False) -> dict[str, Any]:
    with _storage.file_lock(store.log, LOCK_SECONDS):
        saved = read_states(store)
        present, names, picks, note = begin_undo(store, saved, number, paths, passed)
        goals = note["picks"]
        before, _ = save_present(store, saved, "undo", f"the files before going back to {', '.join(str(goal) for goal, _ in goals)}",
                                 present=(present.tree, present.facts))
        first = next(state for state in saved["states"] if state["id"] == note.setdefault("first", before["id"]))
        plan = whole_plan(present, picks)
        result = {**_describe(present, saved, picks, names, plan, chosen=passed or number is not None), "saved_before": first["id"]}
        if since := sorted(plan.now.keys() & present.changes(first["tree"]).keys()):
            result.setdefault("warnings", []).append(f"Changed after this undo stopped halfway: {some_names(since[:SHOWN], len(since))}. State "
                                                     f"{before['id']} holds that.")
        _require(store, plan)
        # Noted before any file changes, so that the same undo, run again after it was killed, goes on where it stopped.
        if not _brings(picks, names):
            _mark(store, saved, picks)
        saved["unfinished"] = note
        _storage.write_json(store.log, saved)
        if failed := _apply(store, plan):
            why = next(iter(failed.values())).splitlines()[0]
            raise UndoError("undo-incomplete", f"{some_names(list(failed)[:SHOWN], len(failed))} did not go back: {why}", **result,
                            next_action="close what holds these files, then run the next command; it goes on where this one stopped",
                            next_command=undo_command(store, goals[0][0] if len(goals) == 1 else None,
                                                      goals[0][1] if names and len(goals) == 1 else names))
        tidy(store, saved)
        del saved["unfinished"]
        _storage.write_json(store.log, saved)
        return result


def undo_command(store: Store, number: int | None, names: list[str]) -> str:
    from ..core import command_args

    return _wording.shell_command(command_args.command("undo", "restore", *([str(number)] if number else []), "--target-dir", str(store.root),
                                                       *(f"--path={name}" for name in names)))


def _require(store: Store, plan: Plan) -> None:
    """Refuse to touch a file whose content the store lacks, or that changed since it was read."""
    held = object_sizes(store.git, {entry.blob for side in (plan.now, plan.then) for entry in side.values()})
    if lost := [name for name, entry in plan.then.items() if entry.blob not in held]:
        raise UndoError("undo-content-missing", f"The saved content of {some_names(sorted(lost)[:SHOWN], len(lost))} is gone from {store.folder}, "
                        "so no file was touched. Name other files with --path, or take another state.", next_action=RESCUE)
    moving = [name for name in split_names(store.git("diff-files", "--name-only", "-z")) if name in plan.now]
    if unsaved := [name for name, entry in plan.now.items() if entry.blob not in held]:
        store.index.unlink(missing_ok=True)  # It goes by content that is gone; the next run reads every file anew.
        moving += unsaved
    if moving:
        raise UndoError("undo-files-moving", f"{some_names(moving[:SHOWN], len(moving))} changed while undo was reading, so no file was touched. "
                        "Stop what is writing there, then run it again.")


def _mark(store: Store, saved: dict[str, Any], picks: list[Pick]) -> None:
    """Note what is taken back from the states after those gone back to, so that the next undo goes further."""
    for state, paths in picks:
        names = {*map(store.same, paths)}
        for other in saved["states"]:
            later, marked = other["id"] > state["id"], {*other.pop("undone_for", ())}
            if not names:
                other.pop("undone", None)
                other |= {"undone": True} if later else {}
            elif marked := marked | names if later else marked - names:
                other["undone_for"] = sorted(marked)


def _apply(store: Store, plan: Plan) -> dict[str, str]:
    """Put the files back, going on past one that refuses; returns those that did not go back, with why."""
    failed, links = _take_away(store, plan) | _bring_back(store, plan), {"": False}
    # Folders last, and each after those inside, as its own permissions may close it.
    for name, mode in sorted(plan.modes.items(), key=lambda item: (item[0].endswith("/"), -item[0].count("/"))):
        path = store.root / name
        if name in failed or through_link(store, name.rstrip("/"), links) or name.endswith("/") and not path.is_dir():
            continue  # It did not come back, or a link stands there that did not go.
        try:
            path.chmod(mode)
        except OSError as exc:
            failed[name] = str(exc)
    return failed


def _take_away(store: Store, plan: Plan) -> dict[str, str]:
    needed = {folder for name, verb in plan.does.items() if verb != "removed" for folder in folders_above(name)}
    if store.folds:  # A folder that was renamed only in case gets its name back.
        disk = Folders(store.root)
        for folder in sorted(needed, key=len):
            if (there := disk.spelled(folder)) != folder:
                with suppress(OSError):
                    (store.root / there).rename(store.root / folder)
    failed, gone = {}, [name for name, verb in plan.does.items() if verb == "removed"]
    for name in gone:
        path = store.root / name
        try:
            path.rmdir() if name.endswith("/") else path.unlink()
        except FileNotFoundError:
            pass
        except OSError as exc:
            failed[name] = str(exc)
    stays = {store.same(folder) for folder in (*needed, *plan.stays)}
    for folder in sorted({folder for name in gone for folder in folders_above(name)}, key=lambda folder: -folder.count("/")):
        if store.same(folder) not in stays:
            with suppress(OSError):  # Only an empty folder goes.
                (store.root / folder).rmdir()
    for path in (store.root / name for name in plan.then):  # One that stands where a file was makes way for it.
        if os.path.isdir(path) and not _storage.linked(path):
            for folder, _, _ in os.walk(path, topdown=False):
                with suppress(OSError):
                    os.rmdir(folder)
    return failed


def _bring_back(store: Store, plan: Plan) -> dict[str, str]:
    failed, coming, refused = {}, {}, {}
    made = [name for name, verb in plan.does.items() if verb == "back" and name.endswith("/")]
    for folder in {name.rpartition("/")[0] for name in (*made, *plan.then)}:
        try:
            (store.root / folder).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            refused[folder] = str(exc)
    for name, entry in (*dict.fromkeys(made).items(), *plan.then.items()):
        path = store.root / name
        if why := refused.get(name.rpartition("/")[0]):
            failed[name] = why
        elif entry and os.path.lexists(path) and (plan.does[name] == "back" or path.is_dir() and not path.is_symlink()):
            # Git would replace it, even a folder with all it holds.
            failed[name] = "what stands in its place is new, or did not go"
        elif entry:
            coming[name] = entry
    if coming:
        try:
            with scratch_index(store) as index:
                _fill(store, index, coming)
                store.git("checkout-index", "--all", "--force", index=index)
        except (OSError, UndoError) as exc:
            failed |= {name: str(exc) for name, entry in coming.items() if standing_content(store.root / name, entry.blob) != entry.content}
    return failed
