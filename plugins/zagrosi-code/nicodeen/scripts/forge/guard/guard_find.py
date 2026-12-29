"""What a command reaches below a folder it names: find and its tests, xargs, Get-ChildItem, recursive deletes."""

from __future__ import annotations

import fnmatch
import os
import re
import stat
from collections.abc import Iterator
from dataclasses import dataclass, replace

from .guard_context import Context, path_below
from .guard_delete import deleted_targets
from .guard_git_options import GIT_RM_ALIASES, GIT_RM_NAMES, settled_options
from .guard_powershell import (GET_CHILD_ITEM, GET_CHILD_ITEM_VALUES, PWSH_PATHS, changer_feed, piped_items,
                               pwsh_arguments)
from .shell_options import find_parts, option_pairs
from .shell_state import Shell, Value, single
from .shell_targets import PASSERS, WILDCARDS, Target
from .shell_words import GuardError

FIND_EXECS = frozenset({"-exec", "-execdir", "-ok", "-okdir"})
_FIND_OUTPUTS = frozenset({"-print", "-print0", "-printf", "-ls"})  # What a pipe or an -exec command may get.
_FIND_ACTIONS = FIND_EXECS | _FIND_OUTPUTS | {"-delete", "-fprint", "-fprint0", "-fprintf", "-fls"}
_FIND_ONE = frozenset((  # GNU and BSD primaries taking one word.
    "-amin -anewer -atime -cmin -cnewer -ctime -context -fls -fprint -fprint0 -fstype -gid -group -ilname -iname "
    "-inum -ipath -iregex -iwholename -links -lname -maxdepth -mindepth -mmin -mtime -name -newer -path -perm "
    "-printf -regex -regextype -samefile -size -type -uid -used -user -wholename -xtype -files0-from -Bmin -Bnewer "
    "-Btime -flags -xattrname").split())
_FIND_ZERO = frozenset((
    "-delete -depth -d -empty -executable -false -follow -ignore_readdir_race -noignore_readdir_race -ls -mount "
    "-nogroup -noleaf -nouser -print -print0 -prune -quit -readable -true -warn -nowarn -writable -xdev -daystart -x "
    "-acl -xattr -sparse").split())
_FIND_TRUE = frozenset((  # Primaries that hold for every file.
    "-true -print -print0 -printf -ls -fprint -fprint0 -fprintf -fls -prune -quit -maxdepth -mindepth -depth -d "
    "-xdev -mount -x -noleaf -follow -daystart -regextype -warn -nowarn -ignore_readdir_race "
    "-noignore_readdir_race").split())
# Primaries whose answer the guard can tell. With any other, such as -mtime, it can only say what find may reach.
_FIND_SURE = _FIND_TRUE - {"-quit"} | {
    "-exec", "-execdir", "-delete", "-false", "-type", "-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename"}
_LIST_SURE = {*PWSH_PATHS, "filter", "include", "file", "directory", "recurse", "depth", "force"}  # Get-ChildItem's.


@dataclass(frozen=True)
class _Visit:
    """A file `find` may visit: its name and the paths find may print for it, where the guard knows them, its type
    letter, and whether its case counts, as for find itself."""
    name: str | None
    printed: tuple[str, ...] | None
    kind: str | None
    exact: bool


def _names_below(context: Context, start: Target, path: str) -> list[str] | None:
    """The names from below `start` down to `path`, a guard file; for a start the guard cannot place, every name of
    `path` when the start's name may be one of its folders, `.` or `..`. None when `path` cannot lie below it."""
    if start.path is not None:
        relative = path_below(context, path, start.path)
        return None if relative is None else re.split(r"[\\/]", relative)
    names = [name for name in re.split(r"[\\/]", path) if name]
    last = re.split(r"[\\/]", start.shown.rstrip("\\/"))[-1].casefold()
    if start.unplaced and (last in ("", ".", "..") or last in {name.casefold() for name in names[:-1]}):
        return names
    return None


def _wildcards(start: Target) -> str:
    """The last name of a start such as `X/*` or `X/[!a]*`, which stands for names in the folder X."""
    last = re.split(r"[\\/]", start.shown)[-1]
    return last if WILDCARDS.fullmatch(last) else ""


def _reached(context: Context, shell: Shell, start: Target, path: str, sure: bool) -> list[str] | None:
    """`_names_below`; while only what is `sure` counts, no name for the start itself, and None too for what lies below a
    start that is unknown or `flat`, or has other wildcards than `*`, for which a POSIX shell leaves out hidden names."""
    names, wild = _names_below(context, start, path), _wildcards(start)
    if not sure:
        return names
    if start.path is None or names is None:
        return [] if start.path and not wild and context.key(path) == context.key(start.path) else None
    return None if start.flat or wild.strip("*") or wild and shell.dialect == "posix" and names[0].startswith(".") else names


def _kind(path: str, follow: bool, missing: str | None = None) -> str | None:
    """A path's type letter as find's -type reads it, or `missing`; None when find follows a link or the guard cannot tell."""
    try:
        mode = os.lstat(path).st_mode
    except (OSError, ValueError):
        return missing
    if stat.S_ISLNK(mode):
        return None if follow else "l"
    return "d" if stat.S_ISDIR(mode) else "f" if stat.S_ISREG(mode) else None


def _stand_in(sure: bool, folder: bool) -> str | None:
    """The type of a path that isn't there: to be `sure`, one stands for a file of any name, in folders of any name."""
    return ("d" if folder else "f") if sure else None


def _wild(pattern: str, texts: tuple[str, ...] | None, exact: bool = False) -> set[bool]:
    """Whether a shell pattern matches each text, in any case, as a disk may ignore it, unless `exact`; either when a
    text is unknown or the pattern holds an escape or a class Python reads otherwise."""
    if texts is None or re.search(r"\\|\[\^|\[:", pattern):
        return {True, False}
    fold = str if exact else str.casefold
    return {fnmatch.fnmatchcase(fold(text), fold(pattern)) for text in texts}


def _picks(values: list[Value] | None, name: str, windows: bool, sure: bool) -> bool:
    """Whether a pattern argument, any value it may hold, may pick a name, or does for `sure`; an unknown or escaped
    one may."""
    if values is None or any(value.feed is not None or "`" in value.text for value in values):
        return not sure
    return any(_windows_wild(value.text, name, sure) if windows else True in _wild(value.text, (name,)) for value in values)


def _windows_wild(pattern: str, name: str, sure: bool = False) -> bool:
    """Whether a Windows file pattern picks a name, as del and -Filter match: in any case, `[` as itself, and,
    unless it is to be `sure`, through the short names Windows may give files, a three-letter extension also longer
    ones and a `~` and digit any name."""
    _, dot, extension = pattern.rpartition(".")
    short = bool(dot) and len(extension) == 3 and not re.search(r"[*?]", extension)
    pattern, name = pattern.casefold().replace("[", "[[]"), name.casefold()
    return fnmatch.fnmatchcase(name, pattern) or not sure and (
        bool(re.search(r"~\d", pattern)) or short and fnmatch.fnmatchcase(name, pattern + "*"))


def _find_tree(shell: Shell, start: int) -> tuple | None:
    """A `find` expression from word `start` as a tree of ("and" | "or" | ",", left, right), ("not", node) and
    primaries with their words, with the -print find adds when it holds no action; None when a word is unknown or
    the guard does not know a primary."""
    words: list[str] = []
    for index in range(start, len(shell.argv)):
        if (text := shell.text(index)) is None:
            return None
        words.append(text)
    position = 0

    def take() -> str:
        nonlocal position
        if position == len(words):
            raise ValueError("the expression ends early")
        position += 1
        return words[position - 1]

    def unary() -> tuple:
        word = take()
        if word in ("!", "-not"):
            return ("not", unary())
        if word == "(":
            node = sequence()
            if take() != ")":
                raise ValueError("a parenthesis stays open")
            return node
        if word in FIND_EXECS:
            command = []
            while (part := take()) not in (";", "+"):
                command.append(part)
            return (word, *command)
        count = 2 if word == "-fprintf" else 1 if (
            word in _FIND_ONE or re.fullmatch(r"-newer[aBcmt][aBcmt]", word)) else 0
        if not count and word not in _FIND_ZERO:
            raise ValueError(f"{word} is not a primary the guard knows")
        return (word, *[take() for _ in range(count)])

    def conjunction() -> tuple:
        node = unary()
        while position < len(words) and words[position] not in (")", "-o", "-or", ","):
            if words[position] in ("-a", "-and"):
                take()
            node = ("and", node, unary())
        return node

    def disjunction() -> tuple:
        node = conjunction()
        while position < len(words) and words[position] in ("-o", "-or"):
            take()
            node = ("or", node, conjunction())
        return node

    def sequence() -> tuple:
        node = disjunction()
        while position < len(words) and words[position] == ",":
            take()
            node = (",", node, disjunction())
        return node

    try:
        tree = sequence() if words else ("-true",)
        if position < len(words):
            raise ValueError("a parenthesis closes nothing")
    except ValueError:
        return None
    return tree if any(node[0] in _FIND_ACTIONS for node in _find_primaries(tree)) else ("and", tree, ("-print",))


def _find_primaries(node: tuple) -> Iterator[tuple]:
    if node[0] in ("and", "or", ","):
        yield from _find_primaries(node[1])
        yield from _find_primaries(node[2])
    elif node[0] == "not":
        yield from _find_primaries(node[1])
    else:
        yield node


def _find_outcomes(node: tuple, visit: _Visit, acts: frozenset[str], sure: bool = False) -> tuple[set[bool], bool]:
    """The values a `find` expression may take for a visited file, and whether it may run one of `acts` on it; with `sure`,
    whether it does for certain."""
    kind = node[0]
    if kind == "not":
        values, acted = _find_outcomes(node[1], visit, acts, sure)
        return {not value for value in values}, acted
    if kind in ("and", "or", ","):
        left, acted = _find_outcomes(node[1], visit, acts, sure)
        go = kind == "," or (kind == "and") in left  # `-o` goes on where the left fails, `-a` where it holds.
        right, later = _find_outcomes(node[2], visit, acts, sure) if go else (set(), False)
        later &= not sure or kind == "," or len(left) == 1  # The guard can't tell what a test such as -mtime says.
        return (set() if kind == "," else left & {kind == "or"}) | right, acted or later
    if kind in _FIND_TRUE:
        return {True}, kind in acts
    if kind == "-false":
        return {False}, False
    exact = visit.exact and not kind.startswith("-i")
    if kind in ("-name", "-iname"):
        return _wild(node[1], None if visit.name is None else (visit.name,), exact), False
    if kind in ("-path", "-ipath", "-wholename", "-iwholename"):
        return _wild(node[1], visit.printed, exact), False
    if kind == "-type" and visit.kind is not None:
        return {visit.kind in node[1].split(",")}, False
    return {True, False}, kind in acts


def _find_reaches(context: Context, find: Shell, files: list[str], acts: frozenset[str],
                  subtree: bool, sure: bool) -> Iterator[tuple[str, str]]:
    """The guard files a `find` may run one of `acts` on, each with the start it lies below: the file, or with
    `subtree` a folder holding it, as find's tests, the paths it prints and the least -mindepth and greatest
    -maxdepth allow; any when the guard cannot read its expression, or none when only `sure` ones count."""
    follow, starts, index = find_parts(find)
    tree = _find_tree(find, index)
    words = [node[0] for node in _find_primaries(tree)] if tree else []
    named = set(words)
    if sure and not (tree and named <= _FIND_SURE and (acts.isdisjoint(FIND_EXECS) or sum(word in FIND_EXECS for word in words) == 1)):
        return  # Of two -exec commands one may be a test.
    prunes = sure and "-prune" in named and not named & {"-depth", "-d", "-delete"}  # The others count what may lie below.
    limits = {name: [int(node[1]) for node in (_find_primaries(tree) if tree else ()) if node[0] == name
                     and node[1].isdigit()] for name in ("-mindepth", "-maxdepth")}
    low, high = min(limits["-mindepth"], default=0), max(limits["-maxdepth"], default=float("inf"))
    for values in starts or [[Value(".")]]:
        prefix = single(values) if values and len(values) == 1 and values[0].pattern is None else None
        stripped = prefix and (prefix.rstrip("/") or prefix)
        for start in context.targets(values, find.cwd, follow=follow):
            if sure and _wildcards(start) and named != {"-delete"}:
                continue  # It starts at each thing in X, where tests and depths count from.
            for path in files:
                if (parts := _reached(context, find, start, path, sure)) is None:
                    continue
                if start.path is None:  # The guard cannot tell where it lies below the start.
                    yield path, start.shown
                    continue
                for depth in range(0 if subtree or prunes else len(parts), len(parts) + 1):
                    below = "/".join(parts[:depth])
                    visit = _Visit(
                        parts[depth - 1] if depth else stripped and (stripped.rsplit("/", 1)[-1] or stripped),
                        # GNU drops a doubled `/` after a start that ends in one; BSD keeps it.
                        None if prefix is None else tuple(dict.fromkeys((
                            prefix.rstrip("/") + "/" + below, prefix + "/" + below))) if depth else (prefix,),
                        _kind(context.path.join(start.path, *parts[:depth]), follow, _stand_in(sure, depth < len(parts))), sure)
                    if (subtree or depth == len(parts)) and low <= depth <= high and (
                            tree is None or _find_outcomes(tree, visit, acts, sure)[1]):
                        yield path, start.path
                        break
                    if prunes and tree and low <= depth and _find_outcomes(tree, visit, frozenset({"-prune"}))[1]:
                        break  # It goes no deeper.


def _handing(shell: Shell, find: Shell) -> frozenset[str]:
    """What hands a command the very paths that a find visits: the -exec that runs it, or else what prints them."""
    by = shell.by
    while by is not None and by is not find:
        by = by.by
    return FIND_EXECS if by else frozenset({"-print", "-print0"})


def _listed(context: Context, feed: Shell, files: list[str], sure: bool) -> Iterator[tuple[str, str]]:
    """The guard files Get-ChildItem may hand down a pipe, each with the folder it lists: the file, or a folder
    holding it, as -Recurse, -Depth, -Filter, -Include, -File and -Directory allow. A wildcard path recursed
    filters names as -Filter does. Without -Force it isn't `sure` to list a name with a leading dot."""
    named, positional = pwsh_arguments(context, feed, GET_CHILD_ITEM, GET_CHILD_ITEM_VALUES)
    paths = [values for key in PWSH_PATHS for values in named.get(key, [])]
    bound = dict(zip(([] if paths else ["path"]) + ([] if "filter" in named else ["filter"]), positional,
                     strict=False))
    recurse = "recurse" in named or "depth" in named
    depths = [single(values) for values in named.get("depth", [])]
    known = [int(text) for text in depths if text and text.isdigit()]
    # The levels it lists: -Depth counts those below the first; None for every level.
    deepest = (max(known) + 1 if known and len(known) == len(depths) else None) if recurse else 1
    filters = [*named.get("filter", []), *([bound["filter"]] if "filter" in bound else [])]
    includes = [value for values in named.get("include", []) if recurse for value in values or [Value("" if sure else "*")]]
    kinds = {kind for key, kind in (("file", "f"), ("directory", "d")) if key in named}
    for values in paths or ([bound["path"]] if "path" in bound else [[Value(".")]]):
        names = list(filters)
        text = single(values)
        if recurse and text and re.search(r"[*?[]", text):  # Recursed, a wildcard path picks names at each depth.
            parts = text.replace("\\", "/").split("/")
            cut = next(index for index, part in enumerate(parts) if re.search(r"[*?[]", part))
            values = [Value("/".join(parts[:cut]) or ".")]
            names += [[Value(parts[-1])]] if cut == len(parts) - 1 else [None]
        for start in context.targets(values, feed.cwd):
            for path in files:
                if (parts := _reached(context, feed, start, path, sure)) is None:
                    continue
                for depth in range(min(len(parts), deepest or len(parts)) if start.path else len(parts), 0, -1):
                    if sure and "force" not in named and any(name.startswith(".") for name in parts[:depth]):
                        continue
                    name = parts[depth - 1]
                    kind = start.path and _kind(context.path.join(start.path, *parts[:depth]), False, _stand_in(sure, depth < len(parts)))
                    if ((kind not in ("f", "d") or not kinds or kind in kinds)
                            and all(_picks(values, name, True, sure) for values in names)
                            and (not includes or any(_picks([item], name, False, sure) for item in includes))):
                        yield path, start.path or start.shown
                        break


def _deleted_by_pattern(context: Context, shell: Shell, files: list[str]) -> Iterator[tuple[str, str]]:
    """The guard files `del /s` or `erase /s` may delete: below an operand's folder, by their name or the name of
    a folder holding them."""
    texts = [shell.text(index) for index in range(1, len(shell.argv))]
    if shell.program not in ("del", "erase") or not any(
            text and re.fullmatch(r"(?:/[a-z])+", text.lower()) and "s" in text.lower()[1::2] for text in texts):
        return
    for text in texts:
        if text is None or text.startswith("/"):
            continue  # A switch, or a value only the shell knows, which names no guard file.
        folder, _, pattern = text.replace("\\", "/").rpartition("/")
        for start in context.targets([Value(folder or ".")], shell.cwd):
            for path in files:
                if any(_windows_wild(pattern, name) for name in _names_below(context, start, path) or []):
                    yield path, start.path or start.shown


def _git_removed(context: Context, shell: Shell, files: list[str]) -> Iterator[tuple[str, str]]:
    """The guard files `git rm` may delete: those its pathspecs match, Git's wildcards crossing folders, or that lie
    below a folder `-r` names. Pathspec magic, or pathspecs read from a file, may match any in the project."""
    call = context.git_call(shell)
    if call and call.command == "rm" and call.lost:
        raise GuardError(call.lost)
    if call is None or call.command != "rm" or call.cwd is None:
        return
    pairs = list(option_pairs(call.args, long=frozenset({"--pathspec-from-file"}), names=GIT_RM_NAMES))
    options = settled_options(pairs, GIT_RM_ALIASES)
    if options.keys() & {"--dry-run", "--cached"}:
        return
    # A value only the shell knows names no guard file.
    texts = [value.text for option, values in pairs if option is None for value in values or [] if value.feed is None]
    if "--pathspec-from-file" in options or any(text.startswith(":") for text in texts):
        yield from ((path, context.target) for path in files if path_below(context, path, context.target))
        return
    for text in texts:
        parts = text.replace("\\", "/").split("/")
        cut = next((index for index, part in enumerate(parts) if re.search(r"[*?[]", part)), None)
        pattern = "/".join(parts[cut:]) if cut is not None else None
        for start in context.targets([Value(text if cut is None else "/".join(parts[:cut]) or ".")], call.cwd):
            for path in files:
                names = _names_below(context, start, path)
                if names is not None and ("-r" in options if pattern is None else any(  # Wildcards cross folders.
                        True in _wild(pattern, ("/".join(names[index:]),))
                        for index in range(len(names) if start.path is None else 1))):
                    yield path, start.path or start.shown


def _by_folder(context: Context, files: list[str]) -> dict[str, dict[str, None]]:
    """The files that lie at or below each folder, as written or through links."""
    found: dict[str, dict[str, None]] = {}
    for path in files:
        for spelling in {path, context.resolve(path, None, follow=True) or path}:
            for folder in context.lineage(spelling):
                found.setdefault(context.key(folder), {})[path] = None
    return found


def traversed_guard_files(context: Context, shell: Shell, files: list[str], *, sure: bool = False
                          ) -> Iterator[tuple[str, str]]:
    """Guard files a command may change below a folder it names, each with that folder: what its own find -delete,
    a find feeding it or Get-ChildItem piping to it may pick, and what a recursive delete, rsync --delete, del /s
    or git rm reaches. `sure` leaves out what the guard cannot tell, such as what a find picks by -mtime, and what a
    delete without -r leaves in folders."""
    if sure:  # Of `{}/build` only the start is known, the folder that a find hands on.
        shell = replace(shell, argv=[None if values and any(value.feed is not None and value.text != "{}" for value in values) else values
                                     for values in shell.argv])
    targets = deleted_targets(context, shell) if files else []
    subtree = not (sure and any(target.flat for target in targets))
    if not (files := files if subtree else [path for path in files if not os.path.isdir(path)]):
        return
    if shell.program == "find":
        if any(shell.text(index) == "-delete" for index in range(1, len(shell.argv))):
            yield from _find_reaches(context, shell, files, frozenset({"-delete"}), subtree=False, sure=sure)
        return
    judged: set[str] = set()  # Folders whose traversal the code below reads by its tests.
    feeds = {id(value.feed): value.feed for values in shell.argv[1:] if values for value in values
             if value.feed is not None}
    if (piped := changer_feed(context, shell)) is not None:
        feeds[id(piped)] = piped
    for feed in feeds.values():
        if feed.program == "find" and context.lister(feed):
            yield from _find_reaches(context, feed, files, _handing(shell, feed) if sure else FIND_EXECS | _FIND_OUTPUTS, subtree, sure)
        elif context.lists_children(feed):
            if not sure or subtree and _LIST_SURE.issuperset(pwsh_arguments(context, feed, GET_CHILD_ITEM, GET_CHILD_ITEM_VALUES)[0]) and not any(
                    other.feed is feed and other.program in PASSERS for other in context.commands):  # As Where-Object.
                yield from _listed(context, feed, files, sure)
        else:
            continue
        judged.update(target.path for target in piped_items(context, feed) if target.path)
    if not sure:  # Their patterns say what may go.
        yield from _deleted_by_pattern(context, shell, files)
        yield from _git_removed(context, shell, files)
    if targets := [target for target in targets if not (target.fed and target.path in judged)]:  # A folder it names itself goes.
        below = _by_folder(context, files)
        for target in targets:
            yield from ((path, target.path or target.shown) for path in (below.get(context.key(target.path), ()) if target.path else files)
                        if _reached(context, shell, target, path, sure) is not None)
