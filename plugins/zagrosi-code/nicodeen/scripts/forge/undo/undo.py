"""Take back what an agent changed: saved states of a project's files, kept apart from its Git history.

A hook saves one before each prompt and before a shell command that can discard work; a build saves one after each
section. A state is a Git tree of the whole project in a repository of nicodeen's own, `nicodeen/undo` inside the
project's Git folder, or `.nicodeen/undo` in a project without Git, so the project's index, branches and history never
change. That repository holds all its content itself: the project's own Git drops what nothing there names.

Going back saves the present first, so it can be taken back too, and it never overwrites or removes a file whose
present content no state holds. What it cannot bring back, it names.

This module is the `undo` command. In the order they run: `undo_store`, `undo_scan`, `undo_save`, `undo_plan`,
`undo_pick`, `undo_restore`. `undo_hooks` and `undo_marks` save by themselves, for a host's hooks and for a build.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from itertools import pairwise
from typing import Any

from ..core import output as _output
from ..core import wording as _wording
from .undo_pick import current_session
from .undo_plan import by_reason, reasons, some_names
from .undo_restore import SHOWN, public_state, restore, show, undo_command
from .undo_save import CLOSED, load_states, read_states, save
from .undo_store import RESCUE, Store, UndoError, locate_store, still_there, store_beside


def run(args: argparse.Namespace) -> int:
    try:
        payload, text = _answer(args)
        return _output.print_json({"success": True, **payload}, text=text)
    except TimeoutError:
        failed = UndoError("undo-busy", "Another session is saving or restoring this project; run it again.")
    except UndoError as exc:
        failed = exc
    except (OSError, ValueError) as exc:
        failed = UndoError("undo-failed", str(exc))
    if CLOSED.search(str(failed)) and failed.code in ("undo-git-failed", "undo-failed"):
        failed = UndoError("undo-store-closed", f"The saved states could not be written: {failed}", next_action="run the same "
                           "command again with the user's approval, since a sandbox may keep the Git folder read-only")
    return _output.print_json({"success": False, "error_code": failed.code, "error": str(failed), **failed.details}, 1)


def _answer(args: argparse.Namespace) -> tuple[dict[str, Any], Any]:
    if args.undo_action == "save":
        state, facts, store = save(args.target_dir, "saved", args.label, current_session())
        return {"state": public_state(state), "store": str(store.folder), "left_out": by_reason(facts["left_out"])}, _saved_text
    store = locate_store(args.target_dir)
    if not (saved := read_states(store))["states"]:
        others = " and ".join(sorted(_neighbours(store)))
        raise UndoError("undo-nothing-saved", "Nothing is saved for this project yet" + (
            f"; there are saved states for {others}, to pass with --target-dir." if others else "."), next_action=RESCUE)
    if args.undo_action == "list":
        return {"states": _history(store, saved["states"]), "store": str(store.folder)}, _list_text
    if args.undo_action == "show":
        result = show(store, args.id, args.only, args.diff, args.passed)
        return {"applied": False, **result, "next_command": undo_command(
            store, None if "states" in result else result["state"]["id"], result.get("paths", []))}, _change_text
    result = restore(store, args.id, args.only, args.passed)
    return {"applied": True, **result, "take_back": undo_command(store, result["saved_before"], result.get("paths", []))}, _change_text


def _neighbours(store: Store) -> set[str]:
    """The other projects with saved states: checkouts of the same repository, and folders this one is in."""
    return {*(root for log in store.folder.glob("states-*.json") if log != store.log and still_there(log, root := load_states(log)["root"])),
            *(str(folder) for folder in store.root.parents if store_beside(folder, folder).log.exists())}


def _history(store: Store, states: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The states, newest first, each with the files that changed between it and the next one."""
    pairs = [f"{state['tree']} {after['tree']}" for state, after in pairwise(states)]
    found: dict[str, list[str]] = {}
    for line in store.git("diff-tree", "--stdin", "-r", "--no-renames", "--name-only",
                          data="".join(f"{pair}\n" for pair in pairs).encode("ascii")).decode("utf-8", "replace").splitlines():
        if line in pairs:
            names = found.setdefault(line, [])
            names.clear()  # The same pair, come back to: Git lists it again.
        else:
            names.append(line)
    listed = [{**public_state(state), "then_changed": {"files": len(names := found.get(pair, [])), "first": names[:3]}}
              for state, pair in zip(states, pairs)]
    return [public_state(states[-1]), *reversed(listed)]


def _title(state: dict[str, Any]) -> str:
    label = state["label"]
    said = {"turn": f"before “{label}”" if label else "before a prompt",
            "command": f"before running “{label}”" if label else "before a command",
            "passed": f"passed {label}",
            "aside": f"with {label}",
            "saved": f"saved as “{label}”" if label else "saved by hand"}.get(state["kind"], label)
    return " · ".join((str(state["id"]), _wording.when(datetime.fromisoformat(state["at"])), said)) + (
        " (taken back)" if state.get("undone") else "")


def _saved_text(payload: dict[str, Any]) -> list[str]:
    return _wording.printable_lines([_title(payload["state"]), *(f"  left out: {line}" for line in reasons(payload["left_out"]))])


def _list_text(payload: dict[str, Any]) -> list[str]:
    lines = []
    for state in payload["states"]:
        lines.append(_title(state))
        if (then := state.get("then_changed")) and then["files"]:
            lines.append(f"    then changed: {some_names(then['first'], then['files'])}")
    return _wording.printable_lines([*lines, f"Kept in {payload['store']}"])


def _change_text(payload: dict[str, Any]) -> list[str]:
    done = payload["applied"]
    lines = [f"{'Went' if done else 'Going'} back to {_title(state)}{': ' + ', '.join(state['paths']) if 'paths' in state else ''}"
             for state in payload.get("states", [payload["state"]])]
    for key, words in (("changed", "changed back"), ("back", "returned"), ("removed", "removed, new since then")):
        if names := payload[key]:
            lines.append(f"  {_wording.plural(len(names), 'file')} {words}: {some_names(names[:SHOWN], len(names))}")
    if not any(payload[key] for key in ("changed", "back", "removed")):
        lines.append("  No file changes.")
    lines.extend(f"  left alone: {line}" for line in reasons(payload["kept"]))
    lines.extend(f"Note: {warning}" for warning in payload.get("warnings", []))
    lines.append(f"To take this back: {payload['take_back']}" if done else
                 f"Nothing changed yet. To go back: {payload['next_command']}")
    lines.extend(line.expandtabs() for line in payload.get("diff", "").splitlines())
    return _wording.printable_lines(lines)
