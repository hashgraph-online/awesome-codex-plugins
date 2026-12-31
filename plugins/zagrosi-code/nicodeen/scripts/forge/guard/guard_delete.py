"""Rule delete-outside-project: refuse a recursive or forced delete that reaches outside the project."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import replace
from itertools import takewhile

from .guard_config import RULES
from .guard_context import Context, Finding, acts, once, quoted
from .guard_copies import rsync_deleted
from .guard_powershell import ITEM_VALUES, PWSH_PATHS, REMOVE_ITEM, piped_items
from .shell_options import abbreviation
from .shell_state import Shell, Value
from .shell_targets import Target

_DELETERS = frozenset({"rm", "remove-item", "ri", "del", "erase", "rd", "rmdir", "rimraf"})
_RM_LONG = ("--recursive", "--force", "--dir", "--interactive", "--one-file-system", "--preserve-root",
            "--no-preserve-root", "--verbose", "--help", "--version")


def _delete_operands(context: Context, shell: Shell, name: str | None, pwsh: bool
                     ) -> tuple[set[str], bool, list[list[Value] | None]]:
    """Whether a delete is recursive (r) or forced (f), whether a word only the shell knows may make it so, and its
    operands, read as rm, Remove-Item and cmd read them. `pwsh` when Remove-Item binds them; del, erase and rd
    keep cmd's switches in any shell, since a Windows host may hand the command to cmd."""
    maybe = any(values is None or (len(values) > 1 and any(value.text[:1] in "-/" for value in values))
                for values in shell.argv[1:])
    flags = {"r"} if name == "rimraf" else set[str]()
    switches = shell.dialect == "cmd" or name in ("del", "erase", "rd")
    operands: list[list[Value] | None] = []
    index, options = 1, True
    while index < len(shell.argv):
        values, text = shell.argv[index], shell.text(index)
        index += 1
        lowered = (text or "").lower()
        if text is None or not options:
            operands.append(values)
        elif text == "--":
            options = False
        elif switches and re.fullmatch(r"(?:/[a-z])+|/[a-z]:\S*", lowered):
            flags |= {"r" if letter == "s" else "f" for letter in lowered.partition(":")[0][1::2] if letter in "sqf"}  # rd /s, del /s/q /f.
        elif pwsh and lowered[:1] == "-" and lowered[:2] != "--" and (
                found := abbreviation(lowered[1:].partition(":")[0], REMOVE_ITEM)):
            attached = text.partition(":")[2]
            flags |= {"recurse": {"r"}, "force": {"f"}}.get(found, set())
            if found in ITEM_VALUES:
                # PowerShell's file system provider reads a leading `~` in any path as the home folder.
                value = [Value(context.expand_home(attached))] if attached else (
                    shell.argv[index] if index < len(shell.argv) else None)
                index += 0 if attached else 1
                if found in PWSH_PATHS:
                    operands.append(value)
        elif lowered.startswith("--"):
            flags |= {"--recursive": {"r"}, "--force": {"f"}}.get(abbreviation(lowered.partition("=")[0], _RM_LONG) or "", set())
        elif lowered.startswith("-") and len(lowered) > 1:
            flags |= set("rf").intersection(lowered) if re.fullmatch(r"-[a-z]*", lowered) else set()
        else:
            operands.append(values)
    return flags, maybe, operands


def _may_delete(shell: Shell, pwsh: bool) -> bool:
    """Whether a command only the shell knows may be a delete: its words name one, as after `$SUDO`, or rm or Remove-Item
    takes each of its options, unlike the `-m` of `$PY -m pytest -rf`."""
    texts = [shell.text(index) or "" for index in range(1, len(shell.argv))]
    if any(text.rpartition("/")[2].lower() in _DELETERS for text in texts):
        return True
    for option in (text.partition("=")[0] for text in takewhile(lambda text: text != "--", texts) if text.startswith("-")):
        if not (re.fullmatch(r"-[dfiIPRrvWx]*", option) or option.startswith("--") and abbreviation(option, _RM_LONG)
                or pwsh and abbreviation(option[1:].partition(":")[0].lower(), REMOVE_ITEM)):
            return False
    return True


def deleted_targets(context: Context, shell: Shell) -> list[Target]:
    """What a command deletes recursively or by force, or through `find`, `xargs` or `rsync --delete`."""
    name = shell.program
    if name == "find":
        deletes, targets = context.find_targets(shell)
        return targets if deletes else []
    if name == "rsync":
        return rsync_deleted(context, shell)
    # PowerShell outside Windows runs rm and rmdir as programs, not as Remove-Item.
    native = shell.dialect == "posix" or (shell.dialect == "pwsh" and not context.nt and name in ("rm", "rmdir"))
    pwsh = (shell.dialect == "pwsh" and not native) or name in ("remove-item", "ri")
    if name in _DELETERS and not (name == "rmdir" and native):
        flags, maybe, operands = _delete_operands(context, shell, name, pwsh)
        if pwsh and flags and not operands and (source := context.items_source(shell.feed)) is not None:
            return [replace(target, flat="r" not in flags, fed=True) for target in piped_items(context, source)]
    elif name is None and shell.argv and _may_delete(shell, pwsh):
        flags, _, operands = _delete_operands(context, shell, None, pwsh)  # An unknown command with delete flags.
        maybe = False
    else:
        return []
    fed = any(values and any(value.feed is not None for value in values) for values in operands)
    if not (flags or fed or maybe):
        return []
    if not (flags or fed):
        operands = [values for values in operands if values is not None]  # An unknown word may be the flag.
    # For `.*` bash before 5.2 finds `.` and `..` too, which rm declines, and PowerShell finds neither.
    declines = name not in (None, "rimraf")
    return [replace(target, flat="r" not in flags) for values in operands for target in context.targets(values, shell.cwd)
            if not (declines and values and any(value.pattern for value in values) and re.search(r"[/\\]\.\.?$", target.shown))]


@once
def deletes(context: Context) -> list[tuple[Shell, list[Target]]]:
    """The commands of a call that delete, each with what `deleted_targets` finds."""
    return [(shell, targets) for shell in context.commands
            if acts(shell) and (targets := deleted_targets(context, shell))] if context.shell_call else []


def _delete_finding(context: Context, target: Target) -> Finding | None:
    rule = RULES[0]
    path = target.path
    if path is None:
        return Finding(rule, f"it deletes {target.shown}, a path the guard cannot resolve.", context.how_written(rule))
    kind = context.protected(path)
    if target.contents:
        if context.inside(path, context.target) or (kind is None and (
                context.in_temp(path, strict=False) or context.allowed(rule, path))):
            return None
    elif kind is None and (context.inside(path, context.target, strict=True) or context.in_temp(path)
                           or context.allowed(rule, path)):
        return None
    what = f"everything inside {quoted(path)}" if target.contents else quoted(path)
    if kind:
        return Finding(rule, f"it deletes {what}, {kind}.", context.how_user(rule))
    return context.allows(rule, f"it deletes {what}, outside the project.", path)


def delete_rule(context: Context) -> Iterator[Finding]:
    for _, targets in deletes(context):
        for target in targets:
            if finding := _delete_finding(context, target):
                yield finding
