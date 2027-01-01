"""Which saved state an undo goes back to: the one named, the last that passed, or the start of the last turn that changed the files."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from ..core import storage as _storage
from .undo_plan import FIRST, Plan, Present, by_reason, reasons, some_names, standing_content, tree_entries
from .undo_save import observe, read_facts, stopped_undo
from .undo_scan import Folders, folders_above, lineage, stands
from .undo_store import RESCUE, Store, UndoError, ask_git, object_sizes

Pick = tuple[dict[str, Any], list[str]]  # A state to go back to, and the paths it is for; none for the whole project.


def _picks(present: Present, saved: dict[str, Any], number: int | None, names: list[str], passed: bool) -> list[Pick]:
    """The states to go back to: the one named, the newest that `passed` the finish check, or for everything, or each path
    on its own, what `last_changed` finds."""
    states = saved["states"]
    if number is not None:
        if not (state := next((state for state in states if state["id"] == number), None)):
            raise UndoError("undo-unknown-state", f"No saved state {number}. See them with undo list.")
        if state["kind"] == "aside" and not names:
            names, changed = set_aside(present.store, state)
            if not names:
                raise UndoError("undo-nothing-to-undo", (
                    f"All that is not back yet of state {number} changed since it was set aside: {some_names(changed[:FIRST], len(changed))}. "
                    "Name one with --path: undo show with --diff shows what it was, and undo restore puts that back all the same.")
                    if changed else f"What was set aside in state {number} is back.")
        return [(state, names)]
    if passed:
        state = next((state for state in reversed(states) if state["kind"] == "passed"), None)
        if state and present.plan(state, names).does:
            return [(state, names)]
        raise UndoError("undo-nothing-to-undo", f"The files are as the finish check last passed them, in state {state['id']}; undo list shows "
                        "older ones." if state else "No saved state passed the finish check; hooks install --check runs one.", next_action=RESCUE)
    found: dict[int, Pick] = {}
    for name in names or [None]:
        if state := last_changed(present, states, name):
            found.setdefault(state["id"], (state, []))[1].extend([name] if name else [])
    if not found:
        raise _nothing_to_undo(present, states, names)
    return [found[number] for number in sorted(found, reverse=True)]


def set_aside(store: Store, state: dict[str, Any]) -> tuple[list[str], list[str]]:
    """The files that a build set aside in a state, but for those that are back: those that stand as that left them, and
    those that someone has changed since, where going back would take away newer work."""
    names = read_facts(store, state)["aside"]  # Each with the tree it was put back from, or None for the last commit.

    def paths(tree: str | None, *args: str) -> set[str]:
        """Every path that Git names. Asked about some alone, it misses one that this disk or Git spells otherwise. None at all, not
        even an empty one, where it has thrown that tree away."""
        said = ask_git(store.root, *args, "-z", "--name-only", tree, "--") if tree else ""
        return set() if said is None else {*map(store.same, said.split("\0"))}

    looks = {tree: (paths(tree or state["head"], "ls-tree", "-r"), paths(tree or state["head"], "diff", "--no-renames"))
             for tree in {*names.values()}}
    then = {store.same(name): entry for name, entry in tree_entries(store, state["tree"]).items()}
    modes = store.word("config", "--type=bool", "--default=true", "core.fileMode") == "true"  # Whether the disk knows runnable files.

    def is_folder(path: Path) -> bool:
        return path.is_dir() and not path.is_symlink()

    def is_back(name: str) -> bool:
        entry, path, here = then.get(store.same(name)), store.root / name, stands(store.root, name)
        if not entry:
            return not here or is_folder(path)
        return here and standing_content(path, entry.blob) == entry.content and (
            not modes or path.is_symlink() or bool(path.stat().st_mode & 0o100) == (entry.mode == "100755"))

    def as_left(name: str) -> bool:
        path, same, (there, differ) = store.root / name, store.same(name), looks[names[name]]
        if same in there or not stands(store.root, name):
            return bool(there) and same not in differ
        # The commit can have a folder there, which is as it was where it holds nothing else.
        files = (file for file in path.rglob("*") if not is_folder(file))
        return is_folder(path) and all(store.same(file.relative_to(store.root).as_posix()) in there - differ for file in files)

    left, changed = [], []
    for name in names:
        if not is_back(name):
            (left if as_left(name) else changed).append(name)
    return left, changed


def last_changed(present: Present, states: list[dict[str, Any]], name: str | None) -> dict[str, Any] | None:
    """Where undoing a path, or everything, leads: the start of the last turn that changed it, this session's own where it
    has one; or, where a turn changed it and lost that again, the newest state from in between. A path that is gone comes
    from the newest state that holds it, such as the one from just before a command deleted it."""
    names = [name] if name else []
    ready = [state for state in reversed(states) if not _taken_back(present.store, state, name)]
    if name and not os.path.lexists(present.store.root / name):
        taken = [state for state in reversed(states) if _taken_back(present.store, state, name)]
        return next((state for state in (*ready, *taken) if "back" in present.plan(state, names).does.values()), None)
    session = current_session()
    for some in ([state for state in ready if session and state.get("session") == session], ready):
        between = None
        for state in some:
            if _would_change(present, state, names):
                if state["kind"] == "turn":
                    return state
                between = between or state
            if between and state["kind"] == "turn":
                break
        if between:
            return between
    return None


def _would_change(present: Present, state: dict[str, Any], names: list[str]) -> bool:
    """Whether going back to a state changes anything but paths taken back from it on their own."""
    marked = {*state.get("undone_for", ())}
    return any(marked.isdisjoint(map(present.store.same, lineage(name))) for name in present.plan(state, names).does)


def _taken_back(store: Store, state: dict[str, Any], name: str | None) -> bool:
    return bool(state.get("undone")) or name is not None and store.same(name) in state.get("undone_for", ())


def _nothing_to_undo(present: Present, states: list[dict[str, Any]], names: list[str]) -> UndoError:
    """Says why, with what differs all the same: a state that was taken back, and content no state holds."""
    said = f"No saved state holds another version of {', '.join(names)}." if names else "No earlier saved state differs from the present one."
    if later := next((state["id"] for state in reversed(states) if present.plan(state, names).does), None):
        said += f" State {later} does, but it was taken back."
    kept = by_reason(left_alone(present, states, names))
    return UndoError("undo-nothing-to-undo", " ".join((said, *(f"Undo leaves alone {line}." for line in reasons(kept)))),
                     next_action=RESCUE, **({"kept": kept} if kept else {}))


def left_alone(present: Present, states: list[dict[str, Any]], names: list[str]) -> dict[str, str]:
    """What undo leaves alone, with why, as the newest state tells that has any such thing."""
    return next((plan.kept for state in reversed(states) if (plan := present.plan(state, names)).kept), {})


def current_session() -> str | None:
    from ..implement import session_links

    current = session_links.host_session()
    return current[1] if current else None


def _chosen(store: Store, states: list[dict[str, Any]], paths: list[str]) -> list[str]:
    """The paths named, from the project's top. One is looked for in the folder asked for first, as it is now and in the
    saved states, and is else from the top."""
    names: list[str] = []
    for raw in paths:
        places = [name for name in dict.fromkeys(inside(store.root, raw, folder) for folder in (store.asked, store.root)) if name not in (None, ".")]
        if not places:
            raise UndoError("undo-path-outside", f"{raw} is not a file or folder inside {store.root}.")
        name = next((name for name in places[:-1] if os.path.lexists(store.root / name)
                     or object_sizes(store.git, [f"{state['tree']}:{name}" for state in states])), places[-1])
        names.append(Folders(store.root).spelled(name) if os.path.lexists(store.root / name) else name)
    return [name for name in dict.fromkeys(names) if not any(folder in names for folder in folders_above(name))]


def inside(root: Path, raw: str | os.PathLike[str], base: str | os.PathLike[str]) -> str | None:
    """A path as named from the project's top, or None for one outside. It may spell the project through a link, as macOS
    does for /tmp, or in another letter case."""
    path = Path(os.path.normpath(os.path.join(base, raw)))
    if not path.is_relative_to(root):
        path = Path(os.path.realpath(path.parent), path.name)
    if path.is_relative_to(root):
        return path.relative_to(root).as_posix()
    top = next((folder for folder in (path, *path.parents) if _storage.same_file(folder, root)), None)
    return path.relative_to(top).as_posix() if top else None


def begin_undo(store: Store, saved: dict[str, Any], number: int | None, paths: list[str],
               passed: bool) -> tuple[Present, list[str], list[Pick], dict[str, Any]]:
    """The project as it stands, the paths asked for, where to go back to, and what to note of it until it is done. Asked
    again, an undo that stopped halfway leads where it was going, and still leaves alone what it did at `first`, though
    the ignore files that told it may be back already."""
    names, stopped = _chosen(store, saved["states"], paths), stopped_undo(saved)
    states = {state["id"]: state for state in saved["states"]}
    first = read_facts(store, states[stopped["first"]]) if stopped else {"left_out": {}, "ignored": []}
    tree, facts = observe(store, first["left_out"])
    present = Present(store, tree, {**facts, "ignored": sorted({*facts["ignored"], *first["ignored"]})})
    note: dict[str, Any] = {"asked": [number, [*map(store.same, names)], passed]}
    picks = ([(states[goal], some) for goal, some in stopped["picks"]] if stopped.get("asked") == note["asked"]
             else _picks(present, saved, number, names, passed))
    note["picks"] = [[state["id"], some] for state, some in picks]
    goals, earlier = ([(goal, {*map(store.same, some)}) for goal, some in noted.get("picks", ())] for noted in (note, stopped))
    return present, names, picks, note | ({"first": stopped["first"]} if goals == earlier else {})


def whole_plan(present: Present, picks: list[Pick]) -> Plan:
    plan = Plan()
    for state, names in picks:
        plan.add(present.plan(state, names))
    return plan
