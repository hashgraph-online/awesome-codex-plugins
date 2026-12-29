"""Read the options of Git's own commands: commit, branch, push, rebase and those that rewrite files."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import cache

from .guard_git import GitCall
from .shell_options import option_pairs
from .shell_state import Value, single

_PUSH_OPTIONS = ("--all", "--branches", "--mirror", "--tags", "--follow-tags", "--delete", "--dry-run", "--porcelain",
                 "--force", "--force-with-lease", "--force-if-includes", "--prune", "--repo", "--set-upstream",
                 "--thin", "--quiet", "--verbose", "--progress", "--receive-pack", "--exec", "--push-option",
                 "--signed", "--atomic", "--recurse-submodules", "--verify", "--ipv4", "--ipv6", "--stdin", "--remote")
PUSH_ALIASES = {"-n": "--dry-run", "-f": "--force", "-d": "--delete", "-u": "--set-upstream", "-q": "--quiet",
                "-v": "--verbose"}

_BRANCH_VALUES = frozenset({"--set-upstream-to", "--contains", "--no-contains", "--with", "--without", "--merged",
                            "--no-merged", "--forked", "--sort", "--points-at", "--format", "--delete-merged"})
REBASE_VALUES = frozenset({"--onto", "--trailer", "--whitespace", "--empty", "--exec", "--strategy",
                           "--strategy-option"})
BRANCH_ALIASES = {"-m": "--move", "-M": "--move", "-c": "--copy", "-C": "--copy", "-d": "--delete", "-D": "--delete",
                  "-u": "--set-upstream-to", "-t": "--track", "-f": "--force", "-l": "--list", "-a": "--all",
                  "-r": "--remotes", "-q": "--quiet", "-v": "--verbose"}
# The options with which `git branch NAME [START]` lists, deletes or edits branches rather than creating one.
BRANCH_MODES = frozenset({"--list", "--all", "--remotes", "--delete", "--move", "--copy", "--edit-description",
                          "--set-upstream-to", "--unset-upstream", "--show-current", "--contains", "--merged",
                          "--points-at", "--set-upstream"})
_COMMIT_VALUES = frozenset({"--message", "--file", "--reuse-message", "--reedit-message", "--fixup", "--squash",
                            "--author", "--date", "--template", "--cleanup", "--trailer", "--pathspec-from-file"})
COMMIT_ALIASES = {"-a": "--all", "-i": "--include", "-o": "--only", "-p": "--patch"}
REWRITERS = {  # Per command: short options taking a value, long ones taking a value, every other long option, and
    # the long name of each short option the guard reads.
    "stash": ("m", ("--message", "--pathspec-from-file"), (
        "--patch", "--staged", "--keep-index", "--include-untracked", "--all", "--quiet", "--pathspec-file-nul",
        "--index", "--only-untracked"), {"-u": "--include-untracked", "-a": "--all"}),
    "reset": ("", ("--pathspec-from-file",), (
        "--hard", "--soft", "--mixed", "--merge", "--keep", "--quiet", "--recurse-submodules", "--intent-to-add",
        "--pathspec-file-nul", "--refresh", "--patch"), {}),
    "checkout": ("bB", ("--orphan", "--conflict", "--pathspec-from-file"), (
        "--quiet", "--progress", "--force", "--ours", "--theirs", "--track", "--guess", "--detach",
        "--ignore-skip-worktree-bits", "--merge", "--patch", "--ignore-other-worktrees", "--overwrite-ignore",
        "--recurse-submodules", "--overlay", "--pathspec-file-nul"), {"-f": "--force", "-t": "--track"}),
    "switch": ("cC", ("--create", "--force-create", "--orphan", "--conflict"), (
        "--detach", "--guess", "--force", "--discard-changes", "--merge", "--quiet", "--progress", "--track",
        "--ignore-other-worktrees", "--recurse-submodules"), {"-f": "--force", "-t": "--track"}),
    "restore": ("s", ("--source", "--conflict", "--pathspec-from-file"), (
        "--patch", "--worktree", "--staged", "--quiet", "--progress", "--ours", "--theirs", "--merge",
        "--ignore-unmerged", "--ignore-skip-worktree-bits", "--recurse-submodules", "--overlay",
        "--pathspec-file-nul"), {"-s": "--source", "-S": "--staged", "-W": "--worktree"}),
    "clean": ("e", ("--exclude",), ("--dry-run", "--force", "--interactive", "--quiet"), {"-n": "--dry-run"}),
}
GIT_RM_ALIASES = {"-n": "--dry-run", "-f": "--force"}


@cache
def negatable(*names: str) -> tuple[str, ...]:
    """Long options with the other form Git reads for each: `--no-NAME` for NAME, and NAME for `--no-NAME`."""
    return tuple(dict.fromkeys(form for name in names for form in (
        name, f"--{name[5:]}" if name.startswith("--no-") else f"--no-{name[2:]}")))


def settled_options(pairs: Iterable[tuple[str | None, list[Value] | None]], aliases: Mapping[str, str] | None = None
                    ) -> dict[str, list[Value] | None]:
    """Options as Git leaves them once it has read them all in order: a short option or another spelling counts as
    the long name `aliases` gives it, `--no-NAME` unsets NAME, and the last of each wins. Each option left set maps
    to its value, None for a flag."""
    settled: dict[str, list[Value] | None] = {}
    for option, values in pairs:
        if option is None:
            continue
        name, on = resolved_option(option, aliases or {})
        if on:
            settled[name] = values
        else:
            settled.pop(name, None)
    return settled


def resolved_option(option: str, aliases: Mapping[str, str]) -> tuple[str, bool]:
    """An option's long name once `aliases` and each `--no-` are read, and whether it sets rather than unsets it."""
    name, on = aliases.get(option, option), True
    while name.startswith("--no-"):
        name, on = aliases.get(f"--{name[5:]}", f"--{name[5:]}"), not on
    return name, on


_PUSH_NAMES = negatable(*_PUSH_OPTIONS)
_BRANCH_NAMES = negatable(*_BRANCH_VALUES, "--verbose", "--quiet", "--track", "--set-upstream", "--unset-upstream",
                          "--color", "--remotes", "--abbrev", "--all", "--delete", "--move", "--omit-empty", "--copy",
                          "--list", "--show-current", "--create-reflog", "--edit-description", "--dry-run", "--force",
                          "--column", "--ignore-case", "--recurse-submodules")
REBASE_NAMES = negatable(*REBASE_VALUES, "--keep-base", "--verify", "--quiet", "--verbose", "--stat", "--signoff",
                         "--committer-date-is-author-date", "--reset-author-date", "--ignore-date",
                         "--ignore-whitespace", "--force-rebase", "--ff", "--continue", "--skip", "--abort", "--quit",
                         "--edit-todo", "--show-current-patch", "--apply", "--merge", "--interactive",
                         "--preserve-merges", "--rerere-autoupdate", "--keep-empty", "--autosquash", "--update-refs",
                         "--gpg-sign", "--autostash", "--allow-empty-message", "--rebase-merges", "--fork-point",
                         "--root", "--reschedule-failed-exec", "--reapply-cherry-picks")


def branch_pairs(call: GitCall) -> list[tuple[str | None, list[Value] | None]]:
    return list(option_pairs(call.args, short="u", optional="t", long=_BRANCH_VALUES, names=_BRANCH_NAMES))


def push_pairs(call: GitCall) -> list[tuple[str | None, list[Value] | None]]:
    return list(option_pairs(call.args, short="o", long=frozenset({"--repo", "--push-option", "--receive-pack",
                                                                    "--exec"}), names=_PUSH_NAMES))


_COMMIT_NAMES = negatable(*_COMMIT_VALUES, "--all", "--include", "--only", "--dry-run", "--patch", "--interactive",
                          "--amend", "--edit", "--signoff", "--verify", "--allow-empty", "--allow-empty-message",
                          "--reset-author", "--short", "--branch", "--porcelain", "--long", "--null",
                          "--untracked-files", "--verbose", "--quiet", "--status", "--gpg-sign", "--post-rewrite",
                          "--pathspec-file-nul")


def commit_pairs(call: GitCall) -> list[tuple[str | None, list[Value] | None]]:
    """A `git commit`'s arguments; -u and -S take only an attached value."""
    return list(option_pairs(call.args, short="mFCct", optional="uS", long=_COMMIT_VALUES, names=_COMMIT_NAMES))


def rewriter_pairs(call: GitCall) -> list[tuple[str | None, list[Value] | None]]:
    """A rewriting command's options and operands before `--`, in order."""
    short, long, flags, _ = REWRITERS[call.command or ""]
    texts = call.texts()
    cut = texts.index("--") if "--" in texts else len(texts)
    return list(option_pairs(call.args[:cut], short=short, long=long, names=negatable(*long, *flags)))


def rewriter_parts(call: GitCall) -> tuple[dict[str, list[Value] | None], list[str | None], list[str | None]]:
    """A rewriting command's options as Git settles them, its operands before `--` and the pathspecs after it."""
    pairs, texts = rewriter_pairs(call), call.texts()
    paths = [single(value) for value in call.args[texts.index("--") + 1:]] if "--" in texts else []
    return (settled_options(pairs, REWRITERS[call.command or ""][3]), [single(value) for option, value in pairs
                                                                       if option is None], paths)


GIT_RM_NAMES = negatable("--cached", "--dry-run", "--force", "--quiet", "--ignore-unmatch", "--sparse",
                         "--pathspec-from-file", "--pathspec-file-nul")
