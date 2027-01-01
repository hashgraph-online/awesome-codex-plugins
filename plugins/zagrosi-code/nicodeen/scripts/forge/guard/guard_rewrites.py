"""Which of the guard's files git stash, reset, checkout, switch, restore or clean would change."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from .guard_context import Context, quoted, sentence
from .guard_edits import changes_hooks, current_text
from .guard_files import HostSettings, host_settings
from .guard_git import GitCall, git_paths, in_standing_folder, named_object, work_tree
from .guard_git_options import rewriter_parts
from .shell_globs import wild
from .shell_state import single

_STASH_READS = frozenset({"list", "show", "drop", "clear", "create", "store", "apply", "pop", "branch"})


@dataclass
class _Rewrite:
    """What a Git command does to the work tree: the uncommitted states it throws away (tracked changes,
    untracked or ignored files), the revision whose files it writes, and the pathspecs that limit both; no
    pathspec means the whole tree, and None one the guard cannot read."""
    kinds: set[str] = field(default_factory=set)
    revision: str | None = None
    specs: list[str | None] = field(default_factory=list)


def read_rewrite(context: Context, call: GitCall) -> _Rewrite:
    """How a checkout, switch, restore, reset, clean or stash changes the work tree."""
    options, words, after = rewriter_parts(call)
    unread: list[str | None] = [None] if "--pathspec-from-file" in options else []  # Pathspecs from a file.
    command = call.command
    if command == "stash":
        if words[:1] and words[0] in _STASH_READS:
            return _Rewrite()  # Applying a stash refuses to overwrite changes; its content stays a known limit.
        kinds = {"tracked"} | ({"untracked"} if options.keys() & {"--include-untracked", "--all"} else set())
        return _Rewrite(kinds | ({"ignored"} if "--all" in options else set()), None,
                        (words[1:] if words[:1] == ["push"] else []) + after + unread)
    if command == "reset":
        if not options.keys() & {"--hard", "--merge", "--keep"}:
            return _Rewrite()  # Other modes leave the work tree alone.
        revision = named_object(context, call, words[0]) if words and words[0] not in ("HEAD", "@") else None
        return _Rewrite({"tracked"}, revision)
    if command == "checkout":
        forced = "--force" in options
        if options.keys() & {"-b", "-B", "--orphan"}:  # A new branch at a start, which -f checks out over changes.
            return _Rewrite({"tracked"} if forced else set(), named_object(context, call, words[0]) if words else None)
        if "--" in call.texts():
            revision = named_object(context, call, words[0], "tree") if words else None
            return _Rewrite({"tracked"}, revision, words[1:] + after + unread)
        revision = named_object(context, call, words[0], "tree" if len(words) > 1 else "commit") if words else None
        if revision is None and words:
            return _Rewrite({"tracked"}, None, words + unread)  # Paths, checked out from the index.
        paths = words[1:] + unread
        return _Rewrite({"tracked"} if paths or forced else set(), revision, paths)
    if command == "switch":
        kinds = {"tracked"} if options.keys() & {"--force", "--discard-changes"} else set()
        if "--orphan" in options:
            return _Rewrite(kinds, "")  # An orphan branch starts with no files.
        return _Rewrite(kinds, named_object(context, call, words[0]) if words else None)
    if command == "restore":
        if "--staged" in options and "--worktree" not in options:
            return _Rewrite()
        sourced = "--source" in options
        source = single(options["--source"]) if sourced else None
        revision = named_object(context, call, source, "tree") if sourced else None
        return _Rewrite({"tracked"}, revision, words + after + unread)
    if command == "clean" and "--dry-run" not in options:
        kinds = {"ignored"} if "-X" in options else {"untracked", "ignored"} if "-x" in options else {"untracked"}
        return _Rewrite(kinds, None, words + after or [call.cwd])  # Git cleans its folder and below.
    return _Rewrite()


def _covered(context: Context, path: str, specs: list[str | None], cwd: str | None) -> bool:
    """Whether pathspecs reach a path: none are given, or one is unknown, magic, a wildcard, or names the path
    or a folder above it in any case."""
    if not specs:
        return True
    for spec in specs:
        if spec is None or spec.startswith(":") or wild(spec):
            return True
        folder = context.resolve(spec, cwd)
        if folder is None:
            return True
        child, parent = context.key(path).casefold(), context.key(folder).casefold().rstrip("\\/")
        if child == parent or child.startswith(parent + context.path.sep):
            return True
    return False


def _blob(context: Context, call: GitCall, revision: str, relative: str) -> str | None:
    if not revision:
        return None  # An orphan branch starts with no files.
    result = context.git(call, "cat-file", "blob", f"{revision}:{relative}")
    return result.stdout.decode("utf-8", "replace") if not result.returncode else None


def rewritten_files(context: Context, call: GitCall, rewrite: _Rewrite) -> Iterator[tuple[str, str]]:
    """(path, what happens) for `C` and each project settings file in the command's repository that the command
    would change, by discarding its uncommitted state or by writing another revision's version: any change of `C`,
    and the hook settings of the others."""
    if not rewrite.kinds and rewrite.revision is None:
        return
    top = work_tree(context, call)
    config = HostSettings(context.config_file, False, True)
    items = [item for item in (*host_settings(context), config) if item.project and top and context.inside(item.path, top)
             and _covered(context, item.path, rewrite.specs, call.cwd)]
    if not items or top is None:
        return
    call = in_standing_folder(context, call)
    if rewrite.kinds:
        output = context.git_text(call, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignored",
                                  "--", *(item.path for item in items))
        for entry in git_paths(output):
            code = entry[:2]
            kind = "untracked" if code == "??" else "ignored" if code == "!!" else "tracked" if len(entry) > 3 else ""
            if kind in rewrite.kinds:
                yield entry[3:], f"would discard uncommitted changes to {quoted(entry[3:])}"
    if rewrite.revision is None:
        return
    for item in items:
        relative = "/".join(re.split(r"[\\/]", item.path[len(top):].strip("\\/")))
        new, head = _blob(context, call, rewrite.revision, relative), _blob(context, call, "HEAD", relative)
        if new == head:
            continue  # Git leaves the file as it is, or the discard check above covers it.
        try:
            current = current_text(item.path)
            changed = current != new if item is config else changes_hooks(current, new, item)
        except ValueError as exc:
            yield item.path, f"would write {quoted(item.path)} from another revision, which the guard cannot " \
                             f"compare: {sentence(exc)}"
            continue
        if changed:
            yield item.path, f"would write {quoted(item.path)} from another revision" + (
                "" if item is config else " with other hook settings")
