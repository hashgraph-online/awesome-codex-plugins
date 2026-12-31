"""Where one `git push` goes: its remote, its URLs, the branches it moves and the remote's default branches."""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field, replace
from urllib.parse import unquote

from .guard_context import Context, file_identity
from .guard_git import GitCall, git_lines
from .guard_git_options import PUSH_ALIASES, push_pairs, settled_options
from .guard_replay import Head, Replay, Tracks, git_settings, head_branch, last_setting
from .shell_state import single
from .shell_words import GuardError

_DEFAULTS = frozenset({"main", "master"})  # The branches a remote names no default for may use.
_TRUE = frozenset({"", "true", "yes", "on", "1"})


@dataclass
class Push:
    """One `git push` or `git send-pack`, with HEAD where it is when the call starts or at `head`: the URLs it
    reaches, the branches it forces or deletes, and why either is unknown. `upstream` names the Git command and
    branch whose upstream gives the branch it pushes, when an earlier command in the call sets that upstream."""
    urls: list[str] | None = None
    error: str | None = None
    remote: str | None = None
    branches: list[tuple[str | None, bool]] = field(default_factory=list)  # (branch or None for every, deletes)
    defaults: frozenset[str] = _DEFAULTS
    head: Head | None = None
    upstream: tuple[str, str] | None = None
    unknown: bool = False  # Whether it is a refspec only the shell knows, not every branch, that a None in `branches` stands for.


def url_key(text: str, context: Context, cwd: str | None, *, pattern: bool = False) -> str:
    """Network URLs use a folded host/path key. Local repositories keep their full native path."""
    if text.lower().startswith("file://"):
        # Git decodes a file URL before splitting it. Windows also accepts a drive or a UNC share after file://.
        location = unquote(text[7:], errors="surrogateescape")
        if context.nt:
            if location.startswith("/"):
                location = re.sub(r"^/(?=[A-Za-z]:/)", "", location)
            elif not re.match(r"[A-Za-z]:/", location):
                location = "//" + location
        else:
            _, slash, path = location.partition("/")
            location = slash + path
        return context.resolve(location, cwd, follow=True) or location
    if match := re.match(r"([A-Za-z][A-Za-z0-9+.-]*)://([^/?#\\]*)(.*)", text):
        authority, path = match[2], match[3]
        host = authority.rpartition("@")[2]
        host = host[:host.index("]") + 1] if host.startswith("[") and "]" in host else host.split(":")[0]
        text = f"{host}/{path}"
    elif (match := re.match(r"(?:[^@/\\]+@)?([^:/\\]+):(.*)", text)) and not (context.nt and len(match[1]) == 1):
        text = f"{match[1]}/{match[2]}"
    elif not pattern or re.match(r"[/.~]|[A-Za-z]:[\\/]|\\\\", text):
        text = context.expand_home(text) if pattern else text
        return context.resolve(text, cwd, follow=True) or text
    host, _, path = text.partition("/")
    path = posixpath.normpath("/" + path).lstrip("/")
    return f"{host}/{path}".rstrip("/").removesuffix(".git").rstrip("/").lower()


def same_destination(url: str, other: str, context: Context) -> bool:
    """A literal local entry can have another spelling only when the filesystem confirms its identity."""
    if url == other:
        return True
    if not context.path.isabs(url) or not context.path.isabs(other):
        return False
    identity = file_identity(context, url)[1]
    return identity is not None and identity == file_identity(context, other)[1]


def _instead_of(url: str, config: dict[str, list[str]], variable: str) -> str | None:
    """`url` with its longest prefix a `url.<base>.<variable>` setting names replaced by that base; None when no
    setting matches."""
    matches = [(len(prefix), key[4:-len(variable) - 1], prefix) for key, prefixes in config.items()
               if key.startswith("url.") and key.endswith(f".{variable}") for prefix in prefixes
               if prefix and url.startswith(prefix)]
    if not matches:
        return None
    _, base, prefix = max(matches)
    return base + url[len(prefix):]


def _refspec(spec: str | None, current: str | None, forced: bool, deletes: bool) -> tuple[str | None, bool, bool]:
    """(branch or None for every branch, forced, deletes) for one refspec; '' when it names no branch."""
    if spec is None:
        return None, forced, deletes
    plus = spec.startswith("+")
    source, colon, destination = spec.lstrip("+").partition(":")
    if colon and not source and not destination:
        return None, forced or plus, deletes  # `:` pushes every matching branch.
    branch = destination if colon and destination else source
    deletes = deletes or bool(colon and not source)
    if "*" in branch:
        return None, forced or plus, deletes
    if branch in ("HEAD", "@") or branch.startswith(("HEAD~", "HEAD^", "@{")):
        branch = current or ""
    branch = re.sub(r"^(?:refs/)?heads/", "", branch)  # Git reads heads/main as refs/heads/main.
    return ("" if branch.startswith("refs/") else branch), forced or plus, deletes


def read_push(context: Context, call: GitCall, head: Head | None, replay: Replay) -> list[Push]:
    """The destination and branches of a `git push` or `git send-pack` with HEAD where it is when the call starts, or
    at `head`, one reading per upstream `replay` says the branch may have where the push follows upstreams. A `head`
    the guard cannot name counts as each default branch of the remote and, where the push follows upstreams, each
    branch with one. The implicit remote must not depend on the branch or its upstream. No reading for a dry run,
    which sends nothing."""
    pairs = push_pairs(call)
    options = settled_options(pairs, PUSH_ALIASES)
    if "--dry-run" in options:
        return []
    operands = [single(values) for option, values in pairs if option is None]
    explicit = "--repo" in options
    repository = single(options["--repo"]) if explicit else None
    send = call.command == "send-pack"  # Its first operand is the destination; it reads no remote settings.
    force = bool(options.keys() & {"--force", "--force-with-lease", "--mirror", "--prune"})
    deletes = "--delete" in options
    every = bool(options.keys() & {"--all", "--branches", "--mirror", "--stdin"})
    tags = "--tags" in options  # It pushes tags alone unless refspecs name more.
    if operands:
        repository, explicit = operands[0], True
    push = Push(head=head)
    unnamed = head is not None and head.branch is None
    current: str | None = None
    config: dict[str, list[str]] = {}
    try:
        if explicit and repository is None:
            raise GuardError("the destination is a value only the shell knows")
        config = git_settings(context, call)
        current = head_branch(context, call) if head is None else head.branch
        remotes = {key[7:-4] for key in config if key.startswith("remote.") and key.endswith(".url")}
        if not explicit:
            # A branch the guard cannot name may be any configured one, any an earlier command gives an upstream, or
            # one with no settings ("").
            branches = ["", *{key[7:].rpartition(".")[0] for key in config if key.startswith("branch.")},
                        *filter(None, replay.tracks)] if unnamed else [current]
            reached = {_push_remote(config, branch, state) for branch in branches for state in replay.states(branch)}
            if len({name or "origin" for name in reached}) > 1:
                raise GuardError(f"the remote depends on the branch git {head.after} moves HEAD to, which the guard "
                                 f"cannot name" if head and unnamed else
                                 "the remote depends on the upstream a Git command earlier in the call may set")
            repository = next((name for name in reached if name), None)
            if repository is None and "origin" not in remotes:
                raise GuardError("no push destination is configured")
            repository = repository or "origin"
        repository = repository or ""
        if any("\n" in text for text in (repository, *config.get(f"remote.{repository}.url", []),
                                          *config.get(f"remote.{repository}.pushurl", []))):
            raise GuardError(f"a URL of {repository} holds a line break, which the guard does not read")
        if repository in remotes and not send:
            push.remote = repository
            urls = git_lines(context.git_text(call, "remote", "get-url", "--push", "--all", repository))
            if (config.get(f"remote.{repository}.mirror") or ["false"])[-1].lower() in _TRUE:
                force = every = True  # A mirror remote pushes as --mirror does.
        elif (pushed := _instead_of(repository, config, "pushinsteadof")) is not None:
            urls = [pushed]  # A URL Git rewrites for pushes only, which ls-remote does not show.
        else:
            urls = git_lines(context.git_text(call, "ls-remote", "--get-url", repository))
        push.urls = [url_key(url, context, call.cwd) for url in urls if url.strip()]
        # A URL reaches the remotes configured with it, so their default branches count.
        named = [push.remote] if push.remote else []
        if not push.remote:
            for name in sorted(remotes):
                configured = (url_key(raw, context, call.cwd) for key in ("url", "pushurl")
                              for raw in config.get(f"remote.{name}.{key}", []) if raw.strip())
                if any(same_destination(url, destination, context) for url in configured for destination in push.urls):
                    named.append(name)
        if named:
            push.defaults = frozenset().union(*(_default_branches(context, call, name) for name in named))
    except GuardError as exc:
        push.error, current, config = str(exc), None, {}
    specs = operands[1:] or ([] if tags else config.get(f"remote.{push.remote}.push", []) if push.remote else [])
    mode = "matching" if send else (config.get("push.default") or ["simple"])[-1].lower()
    follows = mode in ("upstream", "tracking") and not specs and not every and not tags  # Each to its upstream.
    names: list[str | None] = [current]
    if unnamed:  # An unnamed branch counts as each default one, and as each with an upstream that may name one.
        names = sorted(push.defaults | ({key[7:-6] for key in config if key.startswith("branch.")
                                         and key.endswith(".merge")} | set(filter(None, replay.tracks))
                                        if follows else set()))
    readings = []
    for branch in names:
        for state in replay.states(branch) if follows and branch else (None,):
            destinations = [_refspec(spec, branch, force, deletes) for spec in specs]
            if every:
                destinations.append((None, force, deletes))
            if not specs and not every and not tags:
                if mode == "matching":
                    destinations.append((None, force, deletes))
                elif mode != "nothing" and branch:
                    merge = _merge(config, state) if state else ""  # None for one the guard cannot tell.
                    destinations.append((merge if merge != "" else branch, force, deletes))
                elif mode != "nothing" and push.error:
                    destinations.append((None, force, deletes))  # Git failed, so the pushed branch stays unknown.
            readings.append(replace(
                push, head=replace(head, branch=branch, unnamed=True) if head and unnamed else head,
                upstream=(state.after, branch or "") if state and state.after else None, unknown=None in specs and not every,
                branches=[(name, removes) for name, forced, removes in destinations
                          if (forced or removes) and name != ""]))
    return readings


def _push_remote(config: dict[str, list[str]], branch: str | None, tracks: Tracks | None = None) -> str | None:
    """The remote an implicit push from `branch` reaches, as Git picks it: its push remote, remote.pushdefault, then
    its remote, as `tracks` leaves them; None for origin. A detached HEAD, `branch` None, has remote.pushdefault
    alone. A GuardError for a remote the guard cannot tell."""
    tracks = tracks or Tracks(of=branch)
    owner = branch if tracks.of is None else tracks.of  # Whose push remote counts.
    found = (config.get(f"branch.{owner}.pushremote") if owner is not None else None) or config.get(
        "remote.pushdefault")
    if found or branch is None:
        return found[-1] if found else None
    if not tracks.known:
        raise GuardError("the remote depends on an upstream a Git command earlier in the call sets, which the guard "
                         "cannot tell")
    return last_setting(config, f"branch.{tracks.of}.remote") if tracks.of is not None else tracks.remote


def _merge(config: dict[str, list[str]], tracks: Tracks) -> str | None:
    """The branch an upstream names on its remote, "" for none and None for one the guard cannot tell."""
    if not tracks.known:
        return None
    merge = last_setting(config, f"branch.{tracks.of}.merge") if tracks.of is not None else tracks.merge
    return (merge or "").removeprefix("refs/heads/")


def _default_branches(context: Context, call: GitCall, remote: str) -> frozenset[str]:
    """The branch a remote's HEAD names, as Git last recorded it, or main and master when it names none."""
    result = context.git(call, "symbolic-ref", "-q", f"refs/remotes/{remote}/HEAD")
    name = result.stdout.decode("utf-8", "surrogateescape").strip()
    return frozenset({name.removeprefix(f"refs/remotes/{remote}/")}) if not result.returncode and name else _DEFAULTS
