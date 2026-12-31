"""When a hook saves a state for undo on its own: before a prompt and before a shell command that can discard work."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Iterable
from typing import Any

from ..core import policy as _policy
from ..core import storage as _storage
from ..hooks import hook_calls as _hook_calls

# A shell command that can discard work, however it is spelled: `/bin/rm`, `\rm`, or inside `bash -c "…"`. A state costs
# little, so this errs towards saving. A word that also turns up in searches and messages counts only where a command starts.
_REST = r"(?>\\\n|'[^'\n]{0,300}'|\"[^\"\n]{0,300}\"|[^;&|\n]){0,300}?(?<![\w-])"  # The rest of a command, quoted text passed over.
_START = (r"(?:^|[;&|({`]|\s-\w*c\s+[\"']?|/c\s+[\"']?|\b(?:sudo|xargs|env|command|exec|npx|time|then|do|else)\s)[ \t]*"
          r"(?:[\w.~/-]*/|\\)?")
DISCARDS = re.compile("|".join((
    rf"\b(?:git|gh|hg|svn|jj)\b{_REST}(?:reset|checkout|restore|clean|stash|switch|rebase|merge|pull|cherry-pick|revert|am|apply"
    r"|rm|mv|update|purge|undo|abandon|bisect|gc|prune|reflog|filter-repo|filter-branch|read-tree|checkout-index|sparse-checkout"
    r"|worktree\s+(?:remove|move)|submodule\s+deinit)\b",
    r"(?<![\w.-])(?:rm|mv|cp|ln|dd|tee|srm|unlink|rmdir|shred|truncate|unzip|gunzip|gzip|rsync|rimraf|xcopy|robocopy"
    r"|(?:Remove|Move|Copy|Rename|Clear|New)-Item|(?:Clear|Set)-Content|Out-File)(?:\.exe)?(?![\w./=-])",
    rf"{_START}(?:del|erase|rd|ri|rni|mi|cpi|clc|copy|move|ren|rename|patch|install|trash|clean|reset|purge|wipe)(?:\.\w+)?(?![\w./=-])",
    rf"\b(?:npm|pnpm|yarn|bun|make|just|rake|cargo|gradlew?|mvn|go|rails)\b{_REST}(?:clean|reset|purge|wipe|nuke)\b",
    rf"\s-delete\b|\bg?(?:sed|perl|ruby|awk|yq)\b{_REST}-[a-zA-Z]*i",
    rf"\btar\b{_REST}(?:-?[a-zA-Z]*x|--extract|--get)|\b(?:curl|wget|sort)\b{_REST}-(?:[a-zA-Z]*o|-output)\b(?!\s*/dev/null)",
    r"rmtree|unlinkSync|rmSync|rmdirSync|writeFile|copyFile|renameSync|write_text|write_bytes|\.unlink\(|\bos\.(?:remove|rename|replace)"
    r"|\bshutil\.|\bFileUtils\b|\bopen\([^)\n]{0,200}[\"'][wx]b?\+?[\"']|\bIO\.(?:File|Directory)\]::",
    # A redirection that replaces a file, by any descriptor; not `>>`, an arrow, or one to another stream or nowhere.
    r"(?<![>=-])>(?![>=])(?:\||&(?![\d-]))?\s*(?!/dev/(?:null|stdout|stderr|tty|fd)|\$null|nul\b)[^\s&]")), re.I | re.M)
LONG = 20_000  # A longer command writes files, as with a heredoc, so it is not searched.
REMOVED_WORKTREE = re.compile(r"\bworktree\s+remove\s+(?:-\S+\s+)*(?:\"([^\"]+)\"|'([^']+)'|([^\s;&|\"')]+))")


def _checkouts(target: str, places: Iterable[Any]) -> list[str]:
    """The project a hook saves, and with it any other checkout one of the places is in: a worktree of the same repository,
    or a repository inside the project, which the project's own states leave out."""
    from .undo_store import ask_git

    found, root = [target], _storage.resolve_path(target)
    places = [place for place in places if isinstance(place, str) and os.path.isdir(place) and _storage.resolve_path(place) != root]
    there = ask_git(target, "rev-parse", "--show-toplevel") if places else None
    for place in places:
        here = ask_git(place, "rev-parse", "--show-toplevel")
        if here and here not in (there, *found):
            common = [os.path.realpath(os.path.join(folder, ask_git(folder, "rev-parse", "--git-common-dir") or "")) for folder in (place, target)]
            if there and common[0] == common[1] or _storage.resolve_path(here).is_relative_to(_storage.resolve_path(there or root)):
                found.append(here)
    return found


def run_hook(args: argparse.Namespace, limit: int) -> int:
    """Save for one host event: a prompt, or a shell command that can discard work. The host gets no answer, and exit 1
    on an error, which it reports without holding up the prompt or the command."""
    try:
        event = json.loads(_hook_calls.read_event(limit).decode("utf-8"))
    except ValueError:  # Too long, or no text: save all the same.
        event = {}
    event = event if isinstance(event, dict) else {}
    _hook_calls.note(event, args.target_dir, args.host, args.hook)
    given = event.get("tool_input")
    text = event.get("prompt") if args.hook == "undo" else given.get("command") if isinstance(given, dict) else None
    text = text if isinstance(text, str) else ""
    places = [event.get("cwd")]
    if args.hook == "undo-command" and text and len(text) <= LONG:
        if not DISCARDS.search(text):
            return 0
        places += [os.path.join(str(places[0] or ""), "".join(path)) for path in REMOVED_WORKTREE.findall(text)]
    from .undo_save import save  # Loaded only to save: this runs before every shell command, and few can discard work.

    session = event.get("session_id")
    try:
        for folder in _checkouts(args.target_dir, places):
            save(folder, "turn" if args.hook == "undo" else "command", text, session if isinstance(session, str) else None)
    except (OSError, ValueError) as exc:
        print(f"{_policy.PRODUCT} {args.hook} hook: this state was not saved: {exc}", file=sys.stderr)
        return 1
    return 0
