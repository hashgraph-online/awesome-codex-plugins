"""Rule guard-tamper: refuse to change the guard's config, the hooks that start it or its installed copies."""

from __future__ import annotations

import re
from collections.abc import Iterator

from ..core import policy as _policy
from .guard_config import RULES
from .guard_context import Context, Finding, acts, names_same_file, path_below, quoted, sentence
from .guard_copies import COPIERS, copied_arguments
from .guard_files import (changes_copy, changes_guard, guard_files, host_settings, host_settings_at, interpreter_name,
                          may_change_guard, starts_guard)
from .guard_git import work_tree
from .guard_git_options import REWRITERS
from .guard_powershell import ITEM_CHANGERS, PWSH_COPIERS, WINDOWS_CHANGERS, changer_feed, piped_items
from .guard_text import WRITES, cli_words, harmless, outside_messages
from .shell_state import Shell, Value

_HOOKS_ACTION = r"\bhooks(?:\W+--(?:pretty|full-output))*\W+{}\b"
# The hooks install options that take a value.
_INSTALL_VALUES = ("--host", "--target-dir", "--planning-dir", "--brief-session-limit")
# Commands judged by every path they name, as a file changes with its hard links.
_CHANGES_EACH = ITEM_CHANGERS | WINDOWS_CHANGERS | {
    "tee", "tee-object", "touch", "truncate", "unlink", "patch", "new-item", "ni", "out-file", "ln", "link", "mklink",
    "install", "ditto", "xcopy", "robocopy"}
# The option that makes others so, which may follow letters taking no value: an edit in place.
_CHANGES_WITH = {"sed": r"-[abElnrsuz]*[iI]|--i", **dict.fromkeys(("perl", "ruby"), r"-[0-9acglnpsStTuUvwWX]*i")}


def _tamper_tool(context: Context) -> Iterator[Finding]:
    from .guard_edits import changes_hooks, current_text, text_after, tool_writes

    rule = RULES[5]
    how = context.how_user(rule, "makes this change")
    for raw, operation in tool_writes(context):
        path = context.resolve(raw, context.cwd) or raw
        if names_same_file(context, path, context.config_file):
            yield Finding(rule, f"it writes {quoted(context.config_file)}, the guardrails config.", how)
            continue
        if starts_guard(context, path):
            yield Finding(rule, f"it writes {quoted(path)}, a file Windows would run as the guard's interpreter.", how)
            continue
        if what := changes_copy(context, path):
            yield Finding(rule, f"it writes {quoted(path)}, {what}.", how)
            continue
        if (guarded := host_settings_at(context, path)) is None:
            continue
        try:
            old = current_text(path)
            changed = changes_hooks(old, text_after(operation, old), guarded)
        except (ValueError, OSError) as exc:
            yield Finding(rule, f"it writes {quoted(path)}, whose hook settings the guard cannot compare: "
                                f"{sentence(exc)}", how)
            continue
        if changed:
            yield Finding(rule, f"it changes the hook settings in {quoted(path)}.", how)


def _installs_guard(words: list[str | None]) -> bool:
    """Whether the words after `hooks install` may hold --guardrails: a prefix of it down to --g, the only install
    option starting so, as argparse reads it, or a word only the shell knows where an option may stand."""
    for before, word in zip([None, *words], words):
        if word is None:
            if not (before and before.startswith("--") and "=" not in before
                    and any(name.startswith(before) for name in _INSTALL_VALUES)):
                return True
        elif len(word) > 2 and "--guardrails".startswith(word):
            return True
    return False


def _names_guard_flag(text: str) -> bool:
    return any("--guardrails".startswith(flag) for flag in re.findall(r"--g[\w-]*", text))


def _attached(word: str | None) -> list[str]:
    """The values written into an option word, as in -ofile, --output=file or -OutFile:file."""
    if not word or not word.startswith("-") or len(word) < 3:
        return []
    cut = min((index for index in (word.find("="), word.find(":")) if index > 0), default=0)
    return ([word[2:]] if word[1] != "-" else []) + ([word[cut + 1:]] if cut and word[cut + 1:] else [])


def _changed_arguments(context: Context, shell: Shell) -> Iterator[list[Value] | None]:
    """The arguments that may name what a file-changing command writes or removes."""
    name, texts = shell.program, [shell.text(index) for index in range(1, len(shell.argv))]
    option = _CHANGES_WITH.get(name)
    if name in _CHANGES_EACH or (option and any(text and re.match(option, text) for text in texts)):
        for text, values in zip(texts, shell.argv[1:]):
            if text is None or not text.startswith("-"):
                yield values
                continue
            # As in --target-directory=x and -Destination:x, and for ln, mv and install in -t, last of its cluster.
            joined = [*re.split("[=:]", text, maxsplit=1)[1:], "" if text[1:2] == "-" else text.partition("t")[2]]
            yield from ([Value(context.expand_home(value))] for value in joined if value)
    elif name in COPIERS or name in PWSH_COPIERS:
        yield from copied_arguments(context, shell)[1]
    elif name == "dd":  # bash expands a `~` after `of=`.
        yield from ([Value(context.expand_home(text[3:]))] for text in texts if text and text.startswith("of="))


def _tamper_command(context: Context, shell: Shell, files: list[str], folders: set[str], how: str) -> Iterator[Finding]:
    """What a command that may write changes of the guard: its `files` by name, below a folder or through Git, the
    `folders` that hold them, and its installed copies."""
    rule, call = RULES[5], context.git_call(shell)
    if call is not None and call.command in REWRITERS:  # Read exactly: what it discards or writes.
        from .guard_rewrites import read_rewrite, rewritten_files

        if call.cwd and work_tree(context, call) is None and not any(path_below(context, path, call.cwd) for path in (
                context.config_file, *(item.path for item in host_settings(context)))):
            return  # Outside Git, unless the call makes a repository there, which would hold no guard file.
        for _, what in rewritten_files(context, call, read_rewrite(context, call)):
            yield Finding(rule, f"git {call.command} {what}.", how)
        return
    from .guard_find import traversed_guard_files

    program = shell.program or "a command"
    for path, folder in dict.fromkeys(traversed_guard_files(context, shell, files)):
        yield Finding(rule, f"it runs {program} on what lies below {quoted(folder)}, which may include "
                            f"{quoted(path)}, {changes_guard(context, path) or 'a guard file'}.", how)
    feed = changer_feed(context, shell)
    piped = piped_items(context, feed) if feed is not None else []
    for target in [*(target for values in shell.argv[1:] if values
                     for target in context.targets(values, shell.cwd)), *piped]:
        if target.path is None:
            if target.unplaced and (what := may_change_guard(context, target.shown, folders)):
                yield Finding(rule, f"it runs {program} on {quoted(target.shown)} in a folder the guard "
                                    f"cannot resolve, {what}.", how)
            continue
        if what := changes_guard(context, target.path):
            yield Finding(rule, f"it runs {program} on {quoted(target.path)}, {what}.", how)
        elif not target.contents and any(names_same_file(context, target.path, folder) for folder in folders):
            # A filtered listing's items are judged above by its filters.
            yield Finding(rule, f"it runs {program} on {quoted(target.path)}, which holds hook settings.", how)
    for target in (target for values in _changed_arguments(context, shell)
                   for target in context.targets(values, shell.cwd)):
        if target.path and (what := changes_copy(context, target.path)):
            yield Finding(rule, f"it runs {program} on {quoted(target.path)}, {what}.", how)
    for index in range(1, len(shell.argv)):
        for value in _attached(shell.text(index)) if context.nt else []:  # Names in raw text cover the rest.
            path = context.resolve(value, shell.cwd)
            if starts_guard(context, path) if path else shell.cwd is None and interpreter_name(
                    context, context.path.basename(value)):
                yield Finding(rule, f"it runs {program} on {quoted(path or value)}, a file Windows would run as "
                                    "the guard's interpreter.", how)


def _tamper_shell(context: Context) -> Iterator[Finding]:
    rule = RULES[5]
    how = context.how_user(rule, "makes this change")
    texts = outside_messages(context)
    unsafe = [shell for shell in context.commands if acts(shell) and not harmless(context, shell)]
    # The helper's `hooks <action>` and the words after it, as the shell splits them and its CLI reads them.
    actions = [(line[index + 1], line[index + 2:]) for line in map(cli_words, unsafe)
               for index, word in enumerate(line[:-1]) if word == "hooks"]
    uninstalls = any(re.search(_HOOKS_ACTION.format("uninstall"), text) for text in texts) or any(
        name == "uninstall" for name, _ in actions)
    installs = any(re.search(_HOOKS_ACTION.format("install"), text) and _names_guard_flag(text)
                   for text in texts) or any(name == "install" and _installs_guard(rest) for name, rest in actions)
    if unsafe and uninstalls:
        yield Finding(rule, f"it removes {_policy.PRODUCT} hooks with hooks uninstall.", how)
    if unsafe and installs:
        yield Finding(rule, f"it installs {_policy.PRODUCT}'s guard with hooks install --guardrails.", how)
    if any(name is None for name, _ in actions):
        yield Finding(rule, "it runs hooks with an action only the shell knows, which may remove or install the "
                            "guard.", how)
    names = {"guardrails.json"} | {"/".join(re.split(r"[\\/]", item.path)[-2:]).lower() for item in host_settings(context)}
    named = sorted(name for name in names if any(name in text.replace("\\", "/") for text in texts))
    if named and unsafe:
        yield Finding(rule, f"it runs a command naming {named[0]} that is not a plain reader.", how)
    folders = {context.path.dirname(item.path) for item in host_settings(context)} | {context.path.dirname(
        context.config_file)}
    folders = {folder for folder in folders if not any(
        context.key(folder) == context.key(other) for other in (context.target, context.home) if other)}
    files = guard_files(context)
    for shell in context.commands:
        for operator, values in shell.redirects:
            targets = context.targets(values, shell.cwd) if WRITES.fullmatch(operator) else []
            for target in targets:
                if target.path and (what := changes_guard(context, target.path)
                                    or changes_copy(context, target.path)):
                    yield Finding(rule, f"it redirects output into {quoted(target.path)}, {what}.", how)
                elif target.unplaced and (what := may_change_guard(context, target.shown, folders)):
                    yield Finding(rule, f"it redirects output into {quoted(target.shown)} in a folder the guard "
                                        f"cannot resolve, {what}.", how)
            if named and any(target.path is None and not target.unplaced for target in targets):
                yield Finding(rule, f"it redirects output into a path only the shell knows, and the command names "
                                    f"{named[0]}, which may be the guardrails config or a host settings file.", how)
        if shell in unsafe:
            yield from _tamper_command(context, shell, files, folders, how)


def tamper_rule(context: Context) -> Iterator[Finding]:
    yield from _tamper_shell(context) if context.shell_call else _tamper_tool(context)
