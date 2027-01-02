"""Rule binary-commit: refuse to commit a new screenshot or media file, or a large binary."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from dataclasses import replace

from .guard_config import RULES
from .guard_context import Context, Finding, quoted, sentence
from .guard_git import SNIFF, GitCall, git_lines, git_paths, in_standing_folder, index_of, named_object, work_tree
from .guard_git_options import (COMMIT_ALIASES, GIT_RM_ALIASES, GIT_RM_NAMES, commit_pairs, negatable, resolved_option,
                                rewriter_parts, settled_options)
from .shell_options import option_pairs
from .shell_state import Shell, single
from .shell_words import GuardError

_MEDIA = re.compile(r".+\.(?:png|jpe?g|gif|webp|bmp|tiff?|heic|heif|avif|mov|mp4|m4v|webm|mkv|avi)", re.IGNORECASE)
_ADD_NAMES = negatable("--all", "--update", "--force", "--dry-run", "--chmod", "--pathspec-from-file",
                       "--pathspec-file-nul", "--intent-to-add", "--refresh", "--ignore-errors", "--ignore-missing",
                       "--ignore-removal", "--renormalize", "--sparse", "--verbose", "--patch", "--interactive",
                       "--edit", "--warn-embedded-repo")
_ADD_ALIASES = {"-n": "--dry-run", "-v": "--verbose", "-i": "--interactive", "-p": "--patch", "-e": "--edit",
                "-f": "--force", "-u": "--update", "-N": "--intent-to-add", "-A": "--all",
                "--ignore-removal": "--no-all"}
_DIFF = ("--no-relative", "--no-ext-diff", "--no-textconv")  # Paths from the top; no program the config names.

_INDEX_MARKS = frozenset({"--assume-unchanged", "--no-assume-unchanged", "--skip-worktree", "--no-skip-worktree",
                          "--fsmonitor-valid", "--no-fsmonitor-valid", "--force-remove"})  # update-index: no content.
_INDEX_QUIET = frozenset({"--refresh", "--really-refresh", "-q", "--ignore-missing", "--unmerged",
                          "--ignore-submodules", "--split-index", "--no-split-index", "--untracked-cache",
                          "--no-untracked-cache", "--test-untracked-cache", "--force-untracked-cache", "--fsmonitor",
                          "--no-fsmonitor", "--verbose"})  # update-index options that stage no content.

_APPLY_STAGING = ("--cached", "--index", "--3way", "--intent-to-add")  # git apply options that write the index.
_RESOLVERS = frozenset({"merge", "pull", "cherry-pick", "revert", "rebase", "am", "merge-index", "merge-one-file",
                        "mergetool", "rerere"})  # They may stop, or finish, with a result staged and no commit.
_STAGERS = frozenset({"apply", "update-index", "read-tree", "stash", "checkout", "reset", "restore", *_RESOLVERS})


def _sniffed(path: str) -> tuple[int, bool]:
    """A work-tree file's size and whether Git would call it binary: a NUL byte in its first SNIFF bytes."""
    info = os.stat(path)
    with open(path, "rb") as handle:
        return info.st_size, b"\0" in handle.read(SNIFF)


def _staged(context: Context, call: GitCall, spec: list[str]) -> dict[str, tuple[bool, int, bool]]:
    """What the index stores anew against HEAD among the paths `spec` matches: (new, size, binary) per path. Git
    reads each size by object ID, which no file name can split, and each object as stored, which the commit keeps
    whatever `git replace` shows for it; a size it cannot read is a GuardError. An object at or above `max_bytes` is
    binary by its content alone, which no attribute changes, and a smaller one never counts as binary."""
    call = replace(call, modes=(*call.modes, "--no-replace-objects"))
    entries = git_paths(context.git_text(call, "diff", *_DIFF, "--cached", "--raw", "-z", "--no-abbrev",
                                         "--find-renames=100%", *spec))
    staged: list[tuple[str, str, str]] = []  # (status, path, object ID)
    index = 0
    while index < len(entries):
        fields = entries[index].split(" ")  # ":old-mode new-mode old-ID new-ID status", then its path or paths.
        if len(fields) != 5:
            raise GuardError("Git listed staged changes in a form the guard does not read")
        if fields[4][0] in "RC":
            index += 3  # An exact rename stores nothing new.
            continue
        if fields[4] not in ("D", "U") and fields[1] != "160000":  # A submodule's entry names a commit, not a file.
            staged.append((fields[4], entries[index + 1], fields[3]))
        index += 2
    if not staged:
        return {}
    names = "".join(f"{name}\n" for *_, name in staged)
    listed = context.git_text(call, "cat-file", "--batch-check", data=names.encode())
    sizes = {found[1]: int(found[2]) for line in git_lines(listed)
             if (found := re.fullmatch(r"([0-9a-f]+) blob (\d+)", line))}
    if unread := next((path for _, path, name in staged if name not in sizes), None):
        raise GuardError(f"Git could not read the size of {quoted(unread)}")
    limit = context.config.max_bytes()
    binary = {path for _, path, name in staged
              if sizes[name] >= limit and b"\0" in context.git_head(call, name, sizes[name])}
    return {path: (code == "A", sizes[name], path in binary) for code, path, name in staged}


def _changed(context: Context, call: GitCall, spec: list[str], *, deleted: bool = True) -> list[str]:
    """Tracked paths `spec` matches whose work-tree content differs from what is staged, relative to the top; those
    deleted from the work tree only when `deleted`."""
    return git_paths(context.git_text(call, "diff", *_DIFF, "--name-only", "-z", "--no-renames",
                                      *([] if deleted else ["--diff-filter=d"]), *spec))


def _others(*, ignored: bool) -> list[str]:
    """The `git ls-files` options that list untracked files, ignored ones too when `ignored`."""
    return ["--others", *([] if ignored else ["--exclude-standard"])]


def _untracked(context: Context, call: GitCall, spec: list[str], *, ignored: bool) -> list[str]:
    """Untracked files `spec` matches, relative to the top; ignored ones too when `ignored`."""
    return git_paths(context.git_text(call, "ls-files", "-z", "--full-name", *_others(ignored=ignored), *spec))


def _whole(call: GitCall, spec: list[str]) -> tuple[GitCall, list[str]]:
    """The call and pathspec that list what `spec` matches, or the whole tree where it names nothing, as Git reads an
    add or interactive pick that names no path from any folder: `:/`, which Git reads as magic only without
    --literal-pathspecs, so with no pathspec option."""
    return (call, spec) if spec else (replace(call, modes=()), ["--", ":/"])


def _unstaged_paths(context: Context, call: GitCall, index: tuple[str, ...], *, added: bool) -> list[str] | None:
    """Paths a successful index removal clears of new content. Let Git match its pathspecs from the original
    directory and index. With partial, interactive or unfamiliar options, keep every candidate."""
    if call.command == "rm":
        pairs = list(option_pairs(call.args, long=frozenset({"--pathspec-from-file"}), names=GIT_RM_NAMES))
        options = settled_options(pairs, GIT_RM_ALIASES)
        if "--cached" not in options or options.keys() - {"--cached", "-r", "-f", "--force", "-q", "--quiet"}:
            return None
        paths = [single(values) for option, values in pairs if option is None]
    else:
        options, words, after = rewriter_parts(call)
        if call.command == "restore":
            if options.keys() != {"--staged"}:
                return None
        elif options or not (words[:1] == ["HEAD"] or not words and after):
            return None  # Only a reset of the named paths to HEAD.
        paths = (words if call.command == "restore" else words[1:]) + after
    if not paths or any(path is None or path.startswith(":") for path in paths):
        return None
    if index_of(context, call) != index:
        return None
    # A sparse checkout can omit paths even when other paths in the command are unstaged.
    sparse = context.git(call, "config", "--bool", "--get", "core.sparseCheckout")
    if sparse.returncode != 1 and not (sparse.returncode == 0 and sparse.stdout.strip() == b"false"):
        return None
    # An earlier add may stage a file that is still untracked when the hook runs.
    listed = ["--cached", *(["--others"] if added else [])]
    entries = git_paths(context.git_text(call, "ls-files", "-t", "-z", "--full-name", *listed, "--", *paths))
    return [entry[2:] for entry in entries if entry.startswith(("H ", "? "))]


def _commit_candidates(context: Context, call: GitCall, top: str, adds: list[tuple[GitCall, bool]],
                       unstages: list[GitCall]) -> dict[str, tuple[bool, int, bool]]:
    """Each path a `git commit` would record, relative to `top`: (new, size, binary). It records what is staged: with
    -a after every tracked change, with --include after the tracked changes its pathspecs match, and with --patch or
    --interactive after what it picks among the changes they match. Naming paths otherwise, or with --only, it records
    HEAD with what the work tree holds for the paths its pathspecs match among those the index lists by then, an
    earlier `git add` into the same index included. Where a pick, or an add that may not run, chooses between what is
    staged and what the work tree holds, either may count."""
    pairs = commit_pairs(call)
    options = settled_options(pairs, COMMIT_ALIASES)
    if "--pathspec-from-file" in options:
        raise GuardError("--pathspec-from-file names paths the guard does not read")
    pathspecs: list[str] = []
    for option, values in pairs:
        if option is None:
            if (text := single(values)) is None:
                raise GuardError("a pathspec is a value only the shell knows")
            pathspecs.append(text)
    every, include = "--all" in options, "--include" in options
    picks = bool(options.keys() & {"--patch", "--interactive"})
    partial = bool(pathspecs or "--only" in options) and not (every or include or picks)
    if partial and not pathspecs:
        return {}  # --only naming no path records what HEAD holds, where Git runs it at all.
    spec = ["--", *pathspecs] if pathspecs and not every else []
    found = _staged(context, call, spec if partial else [])
    worktree: dict[str, bool] = {}  # path -> new, for what the work tree holds in place of what is staged
    maybe: dict[str, bool] = {}  # The same, for what the work tree holds beside what is staged.
    if every or (pathspecs and not picks):
        worktree.update(dict.fromkeys(_changed(context, call, spec), False))
    if picks:  # It may take any change, and with --interactive a new file too.
        maybe.update(dict.fromkeys(_changed(context, call, spec), False))
        maybe.update(dict.fromkeys(_untracked(context, *_whole(call, spec), ignored=False), True))
    if (index := index_of(context, call)) is None:
        raise GuardError("Git finds no work tree for the commit")
    news: list[tuple[str, dict[str, bool]]] = []  # Untracked files an earlier add stages, and where they count.
    intents: list[str] = []  # New paths `git add -N` records with no content.
    forced = False  # Whether an earlier add may stage an ignored file.
    for add, sure in adds:
        if (staging := index_of(context, add)) is None or staging[-1] != index[-1]:
            continue  # It fails, or stages into another index, so what this commit records stays as it is.
        if staging != index:
            raise GuardError("an earlier git add stages another work tree's files into this index")
        pairs = list(option_pairs(add.args, long=frozenset({"--chmod", "--pathspec-from-file"}), names=_ADD_NAMES))
        options = settled_options(pairs, _ADD_ALIASES)
        operands = [values for option, values in pairs if option is None]
        paths = [text for values in operands if (text := single(values)) is not None]
        if "--pathspec-from-file" in options or len(paths) != len(operands):
            raise GuardError("an earlier git add names paths the guard cannot resolve")
        # Git runs -i and -p, and then -e, before it reads the other options, so naming no path they pick from the
        # whole tree: -i among the tracked changes and the untracked files, -p and -e among the tracked changes.
        picking = bool(options.keys() & {"--interactive", "--patch"})
        if picking or "--edit" in options:
            if picking and "--dry-run" in options:
                continue  # Git refuses a dry run of an interactive add; -e ignores --dry-run.
        elif options.keys() & {"--dry-run", "--refresh", "--ignore-missing"} or options.keys() >= {
                "--all", "--update"} or not (paths or options.keys() & {"--all", "--update"}):
            continue  # Nothing staged: a dry run, `--refresh`, which updates only the index's file stats, or
            # `--ignore-missing` without --dry-run and -A with -u, which Git refuses.
        add, add_spec = _whole(add, ["--", *paths] if paths else [])
        forced = forced or "--force" in options
        tracked = "--interactive" not in options if picking or "--edit" in options else bool(
            options.keys() & {"--update", "--renormalize"})  # It stages tracked files only.
        untracked = [] if tracked else _untracked(context, add, add_spec, ignored="--force" in options)
        if tracked and intents:  # The files it takes include the new ones an earlier `git add -N` records.
            untracked = [path for path in _untracked(context, add, add_spec, ignored=True) if path in intents]
        if "--intent-to-add" in options and not (picking or "--edit" in options):
            intents.extend(untracked)
            continue
        # A path that matches nothing stops the add before it stages anything, and so does a file --renormalize
        # finds deleted, while a commit after `;` or `||` still runs.
        listed = ["--cached", *([] if tracked else _others(ignored="--force" in options))]
        stops = bool(paths) and bool(context.git(add, "ls-files", "--error-unmatch", *listed, *add_spec).returncode)
        definite = sure and not stops and not options.keys() & {"--patch", "--interactive", "--edit", "--renormalize"}
        found_by = worktree if definite else maybe
        if not partial:  # A partial commit reads the tracked paths it names itself.
            # It stages a deletion with -u or -A, and naming paths unless --no-all or --ignore-removal comes last.
            deleted = bool(options.keys() & {"--update", "--all"}) or ("--all", False) not in (
                resolved_option(option, _ADD_ALIASES) for option, _ in pairs if option is not None)
            found_by.update(dict.fromkeys(_changed(context, add, add_spec, deleted=deleted), False))
        news.extend((path, found_by) for path in untracked)
    # A file staged only now counts where the commit's pathspecs match it: in a partial commit, and as an
    # intent-to-add entry, which only -a, a pathspec or a pick records.
    matched = set(_untracked(context, call, spec, ignored=forced)) if spec and (intents or (partial and news)) else None
    for path, found_by in news:
        if not partial or matched is None or path in matched:
            found_by[path] = True
    if every or pathspecs or picks:
        (maybe if picks else worktree).update(
            {path: True for path in intents if (matched is None or path in matched) and path not in worktree})
    for path in {**maybe, **worktree}:
        absolute = context.path.join(top, *path.split("/"))
        if not os.path.isfile(absolute):
            if path in worktree:
                found.pop(path, None)  # Git surely stages what stands there instead: no file, or a link or folder.
            continue
        size, is_binary = _sniffed(absolute)
        was = found.get(path)
        new = worktree.get(path, maybe.get(path)) or bool(was and was[0])
        found[path] = (new, size, is_binary) if path in worktree or was is None else (
            new, max(size, was[1]), is_binary or was[2])
    if found and not (every or include or partial or picks):
        for unstage in unstages:  # Newest first, up to a command whose effect on this index is uncertain.
            paths = _unstaged_paths(context, unstage, index, added=bool(news))
            if paths is None:
                break
            for path in paths:
                found.pop(path, None)
    return found


def _stages_unread(context: Context, call: GitCall) -> bool:
    """Whether a Git command may stage content the guard doesn't read: a patch applied to the index, update-index
    writing entries, read-tree, content checkout, reset or restore copy in from a tree other than HEAD's, a stash
    applied, and a merge, pull, pick, revert, rebase, am or conflict resolver, but for --abort and --quit. What
    stages nothing new, such as `git rm --cached`, `git mv`, unstaging, a switch or a patch applied to the work tree
    alone, passes. A value only the shell knows that decides it is a GuardError."""
    command, texts = call.command or "", call.texts()
    if command in _RESOLVERS:
        return texts[:1] not in (["--abort"], ["--quit"])
    if command == "apply":
        longs = [text.partition("=")[0] for text in texts if text and text.startswith("--") and len(text) > 2]
        shorts = {char for text in texts if text and text[:1] == "-" and text[1:2] not in ("", "-")
                  for char in re.split("[pC]", text[1:], maxsplit=1)[0]}  # -p and -C take a value.
        if None in texts:
            raise GuardError("git apply takes a word only the shell knows")
        listing = bool({"--check", "--stat", "--numstat", "--summary"} & set(longs)) and not any(
            "--apply".startswith(name) for name in longs)  # It lists instead of applying, unless --apply.
        return not listing and bool(shorts & {"3", "N"} or any(
            option.startswith(name) for name in longs for option in _APPLY_STAGING))  # Long options may be cut.
    if command == "update-index":
        marking, words = False, iter(texts)
        for text in words:
            if text is None:
                raise GuardError("git update-index takes a word only the shell knows")
            if text == "--":
                return not marking and next(words, None) is not None
            if text in _INDEX_MARKS:
                marking = True  # The paths after it get a mark and keep their content.
            elif text == "--index-version":
                next(words, None)
            elif (not marking and not text.startswith("-")) or (text.startswith("-") and text not in _INDEX_QUIET):
                return True
        return False
    if command == "read-tree":
        return not {"-n", "--dry-run"} & set(texts)
    if command == "stash":
        return (texts[0] if texts else "push") in (None, "apply", "pop", "branch")
    if command not in ("checkout", "reset", "restore"):
        return False
    options, words, after = rewriter_parts(call)
    if command == "checkout" and options.keys() & {"-b", "-B", "--orphan"}:
        return False  # A switch to a new branch, which keeps what is staged.
    if command == "restore":
        if None in words:
            raise GuardError("git restore takes a word only the shell knows, which may be --staged or --source")
        if "--staged" not in options:
            return False  # It writes the work tree alone.
        revision = single(options["--source"]) if "--source" in options else "HEAD"
    elif after or len(words) > 1 or options.keys() & {"--pathspec-from-file", "--patch", "-p"}:
        revision = words[0] if words else "HEAD"
        if not after and words and named_object(context, call, words[0], "tree") is None:
            revision = "HEAD"  # Every word names a path, which Git reads from the index, or HEAD for reset.
    else:
        return False  # A switch, a reset of HEAD, or paths read from the index or HEAD.
    return named_object(context, call, revision, "tree") != named_object(context, call, "HEAD", "tree")


def _unread_before(context: Context, call: GitCall, before: list[GitCall]) -> str | None:
    """Why a commit is denied when a Git command before it in the call may stage content the guard doesn't read
    into its index; None when none may."""
    index = index_of(context, call) if any(earlier.command in _STAGERS for earlier in before) else None
    for earlier in before:
        if earlier.command not in _STAGERS:
            continue
        why = f"it commits after `git {earlier.command}`, which may stage content the guard doesn't read"
        try:
            if index_of(context, earlier) == index and _stages_unread(context, earlier):
                return f"{why}."
        except GuardError as exc:
            return f"{why}: {sentence(exc)}"
    return None


def binary_rule(context: Context) -> Iterator[Finding]:
    rule = RULES[4]
    adds: dict[str, list[tuple[GitCall, bool]]] = {}  # Per reading of the call, the adds read so far.
    others: dict[str, list[GitCall]] = {}  # Per reading, the other Git commands read so far.
    limit = context.config.max_bytes()
    removals: list[tuple[Shell, GitCall]] = []  # Consecutive index removals, with only git status between them.
    for shell in context.commands:
        call = context.git_call(shell)
        if call is None or call.command not in ("rm", "reset", "restore", "status", "commit"):
            removals.clear()  # An intervening command could stage a file again.
        if call is None:
            continue
        if not any(text is None or ".." in re.split(r"[\\/]", text) for text in call.texts()):
            call = in_standing_folder(context, call)
        if call.command in ("add", "stage"):
            adds.setdefault(shell.reading, []).append((call, shell.sure))
            continue
        if call.command != "commit":
            if call.command in ("rm", "reset", "restore"):
                removals.append((shell, call))
            others.setdefault(shell.reading, []).append(call)
            continue
        unstages = []
        for before, removal in reversed(removals):
            if before.reading != shell.reading or before.step not in shell.needs:
                break
            unstages.append(removal)
        removals.clear()
        if "--dry-run" in settled_options(commit_pairs(call)):
            continue
        try:
            if (top := work_tree(context, call)) is None:
                continue  # Outside Git the commit fails on its own.
            if why := _unread_before(context, call, others.get(shell.reading, [])):
                yield Finding(rule, why, context.how_written(rule))
                continue
            candidates = _commit_candidates(context, call, top, adds.get(shell.reading, []), unstages)
        except (GuardError, OSError) as exc:
            yield Finding(rule, f"Git could not list what it commits: {sentence(exc)}", context.how_written(rule))
            continue
        for path, (new, size, is_binary) in sorted(candidates.items()):
            absolute = context.path.join(top, *path.split("/"))
            media = new and bool(_MEDIA.fullmatch(path.rsplit("/", 1)[-1]))
            if not (media or (is_binary and size >= limit)) or context.allowed(rule, absolute):
                continue
            entry = path if context.key(top) == context.key(context.target) else absolute
            what = "a new screenshot or media file" if media else (
                f"a {size / 2 ** 20:.1f} MiB binary at or above the {limit / 2 ** 20:.1f} MiB limit")
            yield context.allows(rule, f"it commits {quoted(path)}, {what}.", entry)
