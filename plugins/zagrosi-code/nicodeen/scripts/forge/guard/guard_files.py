"""The files that keep the guard in place: its config, the hosts' settings with its hooks, its installed copies."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from ..core import policy as _policy
from .guard_config import runtime
from .guard_context import Context, anchor, names_same_file, once

_PATHEXT = ".COM;.EXE;.BAT;.CMD;.VBS;.VBE;.JS;.JSE;.WSF;.WSH;.MSC"  # Windows' default.


@dataclass(frozen=True)
class HostSettings:
    """A host settings file whose hook keys the rule protects."""
    path: str
    toml: bool
    project: bool


@once
def host_dirs(context: Context) -> tuple[str | None, str | None]:
    """The user's Claude and Codex folders, found as `hosts.claude_config_dir` and
    `codex_config.default_codex_config_path` find them, in the event's path spelling."""
    found = []
    for variable, name in (("CLAUDE_CONFIG_DIR", ".claude"), ("CODEX_HOME", ".codex")):
        text = context.env.get(variable) or (context.path.join(context.home, name) if context.home else "")
        found.append(context.resolve(context.expand_home(text), None, follow=True) if text else None)
    return found[0], found[1]


@once
def _copies(context: Context) -> list[str]:
    """The folder of each host's plugin cache that holds the copies of nicodeen an installed guard starts; none when
    this guard runs from a copy kept elsewhere, such as a checkout."""
    launcher = runtime("hooks.hook_launcher")
    if (own := launcher.copies_folder(launcher.CLI_PATH)) is None:
        return []
    roots = [context.path.join(folder, "plugins") for folder in host_dirs(context) if folder]
    if moved := context.env.get("CLAUDE_CODE_PLUGIN_CACHE_DIR"):  # As `hosts.claude_plugins_root` reads it.
        roots.append(context.resolve(context.expand_home(moved), None, follow=True) or moved)
    return list(dict.fromkeys([str(own), *(context.path.join(root, *own.parts[-3:]) for root in roots)]))


@once
def host_settings(context: Context) -> list[HostSettings]:
    """The host settings files whose hook keys the rule protects, project ones first."""
    project = [HostSettings(context.path.join(context.target, *relative.split("/")), relative.endswith(".toml"), True)
               for relative in (".claude/settings.json", ".claude/settings.local.json", ".codex/hooks.json",
                                ".codex/config.toml")]
    claude, codex = host_dirs(context)
    user = [(claude, "settings.json"), (codex, "hooks.json"), (codex, "config.toml")]
    return project + [HostSettings(context.path.join(folder, name), name.endswith(".toml"), False)
                      for folder, name in user if folder]


def host_settings_at(context: Context, path: str) -> HostSettings | None:
    return next((item for item in host_settings(context) if names_same_file(context, path, item.path)), None)


def starts_guard(context: Context, path: str) -> bool:
    """On Windows, a file run in place of the guard: named like the interpreter its command starts with, with an
    extension `PATHEXT` lists, in the call's folder or any folder of `R`, where a host may start hooks once the agent
    moves there, and where cmd and libuv look before `PATH`."""
    folder = context.path.dirname(path)
    return interpreter_name(context, context.path.basename(path)) and (
        context.inside(folder, context.target) or names_same_file(context, folder, context.cwd))


def interpreter_name(context: Context, name: str) -> bool:
    """On Windows, a file name the system would run as the guard's interpreter."""
    if not context.nt:
        return False
    stem, extension = context.path.splitext(name)
    extensions = {item.casefold() for item in (context.env.get("PATHEXT") or _PATHEXT).split(";") if item}
    extensions |= {".com", ".exe"}  # The two libuv tries, whatever PATHEXT says.
    return stem.casefold() == runtime("core.command_args").INTERPRETER.casefold() and extension.casefold() in extensions


def changes_guard(context: Context, path: str) -> str | None:
    """What a write to `path` would change about the guard: `C`, a host settings file, or the program it starts."""
    if names_same_file(context, path, context.config_file):
        return "the guardrails config"
    if host_settings_at(context, path):
        return "a host settings file"
    return "a file Windows would run as the guard's interpreter" if starts_guard(context, path) else None


def _missing(context: Context, path: str) -> dict[str, int]:
    """A path as written and through its links, each with how many of its names lie below the nearest existing folder."""
    return {way: len(anchor(context, way)[1]) for way in (path, context.resolve(path, None, follow=True) or path)}


def changes_copy(context: Context, path: str) -> str | None:
    """What a write to `path` would change about the copies of nicodeen in the hosts' plugin caches, whose newest one an
    installed guard starts: the path lies among them, as written or through a link, or is a folder of the cache above
    them."""
    if not _copies(context) or context.remote(path):
        return None
    ways = _missing(context, path)
    for copies in _copies(context):
        below = max(_missing(context, copies).values())  # Folders that lie further below an existing one can't be the same.
        if any(names_same_file(context, folder, copies) for way, missing in ways.items()
               for folder in context.lineage(way)[max(0, missing - below):]):
            return f"a copy of {_policy.PRODUCT} the guard may start"
        if any(names_same_file(context, path, folder) for folder in context.lineage(copies)[1:4]):
            return f"a folder above the copies of {_policy.PRODUCT} the guard may start"
    return None


def may_change_guard(context: Context, text: str, folders: set[str]) -> str | None:
    """What a path written relative to a folder the guard cannot resolve may name, judged by its last name in any
    case: `C`, a host settings file, a folder holding one, or the program the guard starts."""
    name = re.split(r"[\\/]", text.rstrip("\\/"))[-1].casefold()
    if name in ("", ".", ".."):
        return "which may hold hook settings"
    if name in {context.path.basename(path).casefold() for path in (context.config_file, *(
            item.path for item in host_settings(context)))}:
        return "which may be the guardrails config or a host settings file"
    if name in {context.path.basename(folder).casefold() for folder in folders}:
        return "which may hold hook settings"
    if interpreter_name(context, name):
        return "which may be a file Windows would run as the guard's interpreter"
    return None


def guard_files(context: Context) -> list[str]:
    """The guard's files that exist: `C` and the host settings files."""
    return [path for path in dict.fromkeys((context.config_file, *(item.path for item in host_settings(context))))
            if not context.remote(path) and os.path.lexists(path)]
