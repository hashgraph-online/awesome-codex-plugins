"""Rules push-remote and force-push-default: refuse a push to an unlisted place or over a default branch."""

from __future__ import annotations

import fnmatch
import os
from collections.abc import Iterator

from .guard_config import RULES
from .guard_context import Context, Finding, once, quoted, sentence
from .guard_git import GitCall, git_lines
from .guard_push_targets import Push, read_push, same_destination, url_key
from .guard_replay import Replay
from .shell_globs import wild
from .shell_state import Shell

# The Git commands that may move HEAD or give a branch an upstream for a later push to read.
_SHIFTERS = frozenset({"switch", "checkout", "symbolic-ref", "branch", "rebase", "stash", "bisect", "push"})


def _url_allowed(url: str, patterns: list[str], context: Context) -> bool:
    local = context.path.isabs(url)
    separator = context.path.sep if local else "/"
    segments = url.split(separator)
    for pattern in patterns:
        key = url_key(pattern, context, context.target, pattern=True)
        if local != context.path.isabs(key):
            continue
        parts = key.split(separator)
        if len(parts) == len(segments) and all(map(fnmatch.fnmatchcase, segments, parts)):
            return True
        if local and not wild(key) and same_destination(url, key, context):
            return True
    return False


@once
def _pushes(context: Context) -> list[Push]:
    """Each `git push` and `git send-pack` the call runs, read once for both push rules, with HEAD and the
    upstreams of branches wherever the Git commands before it in the call may leave them: see `Replay`. A
    reading lists only branches no earlier reading of the push lists."""
    found: list[Push] = []
    earlier: list[tuple[Shell, GitCall]] = []  # The Git commands before it that may move HEAD or upstreams.
    for shell, call in [(shell, context.git_call(shell)) for shell in context.commands]:
        if call is None:
            continue
        if call.command in ("push", "send-pack"):
            replay = Replay(context, shell, call, earlier)
            seen: set[tuple[tuple[str, ...], str | None, str | None, bool]] = set()
            for head in replay.heads:
                for push in read_push(context, call, head, replay):
                    key = (tuple(push.urls or ()), push.remote)
                    push.branches = [branch for branch in push.branches if (*key, *branch) not in seen]
                    seen.update((*key, *branch) for branch in push.branches)
                    found.append(push)
        if call.command in _SHIFTERS:
            earlier.append((shell, call))
    return found


def unlisted_origin_urls(target_dir: str | os.PathLike[str]) -> list[str]:
    """Origin's push URLs as push-remote reads them, less those `C` already allows; a GuardError when Git cannot
    read them, as without a repository or `origin`."""
    context = Context({"tool_name": "Bash", "tool_input": {}}, target_dir)
    lines = git_lines(context.git_text(GitCall(context.target, (), "remote", []), "remote", "get-url", "--push",
                                       "--all", "origin"))
    urls = dict.fromkeys(url_key(line, context, context.target) for line in lines if line.strip())
    return [url for url in urls if not _url_allowed(url, context.config.allow(RULES[1]), context)]


def push_remote_rule(context: Context) -> Iterator[Finding]:
    rule = RULES[1]
    for push in _pushes(context):
        if push.urls is None or not push.urls:
            detail = push.error or "Git names no push URL"
            yield Finding(rule, f"it pushes to a destination the guard cannot resolve: {sentence(detail)}",
                          context.how_written(rule))
            continue
        for url in push.urls:
            if not _url_allowed(url, context.config.allow(rule), context):
                yield context.allows(rule, f"it pushes to {quoted(url)}, which rules.{rule}.allow does not list.", url)


def _force_allowed(context: Context, push: Push, name: str) -> bool:
    """Whether entries allow forcing or deleting branch `name`: one written as a branch pattern alone, at every
    destination, or ones written `<url pattern>:<branch>` matching each push URL. Git allows no `:` in branch
    names."""
    scopes = []
    for entry in context.config.allow(RULES[2]):
        where, scoped, branch = entry.rpartition(":")
        if fnmatch.fnmatchcase(name, branch):
            if not scoped:
                return True
            scopes.append(where)
    urls = push.urls or []
    return bool(urls) and all(_url_allowed(url, scopes, context) for url in urls)


def force_push_rule(context: Context) -> Iterator[Finding]:
    rule = RULES[2]
    for push in _pushes(context):
        where = f"the default branch of {push.remote}" if push.remote else "a default branch"
        if push.upstream:  # Read as the upstream an earlier Git command in the call may give HEAD's branch.
            where += f" and the upstream git {push.upstream[0]} may give {quoted(push.upstream[1])}"
        if push.head:  # Read with HEAD where an earlier Git command in the call may move it.
            where += f", if git {push.head.after} moves HEAD to {quoted(push.head.branch or '')}" + (
                ", which the guard cannot rule out" if push.head.unnamed else "")
        urls = push.urls or []
        for branch, removes in push.branches:
            names = sorted(push.defaults) if branch is None else [branch] if branch in push.defaults else []
            for name in names:
                if _force_allowed(context, push, name):
                    continue
                verb = "deletes" if removes else "force-pushes"
                what = quoted(name) if branch is not None else (
                    f"{'a branch only the shell knows, which may be' if push.unknown else 'every branch, including'} {quoted(name)}")
                reason = f"it {verb} {what}, {where}."
                if branch is None and push.unknown:
                    yield Finding(rule, reason, context.how_written(rule))
                    continue
                # The hint scopes the entry to this destination; a bare branch would allow every remote's.
                yield (context.allows(rule, reason, *(f"{url}:{name}" for url in urls)) if urls
                       else Finding(rule, reason, context.how_user(rule)))
