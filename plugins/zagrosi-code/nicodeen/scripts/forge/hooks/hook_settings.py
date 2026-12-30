"""Read a project's host settings and nicodeen's hook entries in them, whichever version wrote them."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
from pathlib import Path
from typing import Any

from ..core import policy as _policy
from ..core import storage as _storage
from .hook_launcher import copies_folder
from .hook_table import BRIEF_SESSION_LIMIT, HOOKS, SETTINGS

ENTRY = re.compile(rf"zagrosi_skills\.py[\"']? hooks run ({'|'.join(map(re.escape, HOOKS))})(?![\w-])")


def _disk_spelling(path: Path) -> Path:
    """`path` as the disk spells it, so each spelling of one folder (another case, Unicode normalization or Windows
    short name) installs, and self-test expects, the same guard command. A part that is missing or in an unreadable
    folder stays as given."""
    spelled = Path(path.anchor.upper() if os.name == "nt" else path.anchor)
    for index, name in enumerate(path.parts[1:], start=1):
        try:
            names = os.listdir(spelled)
            if name not in names:
                typed = os.lstat(spelled / name)
                name = next((entry for entry in names if _same_entry(spelled / entry, typed)), name)
        except OSError:
            return spelled.joinpath(*path.parts[index:])
        spelled /= name
    return spelled


def _same_entry(path: Path, info: os.stat_result) -> bool:
    try:
        return os.path.samestat(os.lstat(path), info)
    except OSError:
        return False


def settings_path(args: argparse.Namespace) -> Path:
    """The host's project settings file, checked for links on every component before anything reads it."""
    folder, name = SETTINGS[args.host]
    target = _disk_spelling(_storage.absolute_path_no_follow(args.target_dir))
    path = target / folder / name
    if link := next((part for part in (path, *path.parents) if _storage.linked(part)), None):
        raise ValueError(f"{path} passes through {link}, a symbolic link or junction; pass the real project "
                         "directory, or edit the file by hand.")
    if not target.is_dir():
        raise ValueError(f"No project directory at {target}.")
    return path


def _user_config_dirs(host: str) -> set[Path]:
    """The host's user configuration: its home default and any directory the environment names."""
    if host == "claude":
        from ..install.hosts import claude_config_dir

        configured = claude_config_dir()
    else:
        from ..install.codex_config import default_codex_config_path

        configured = default_codex_config_path().parent
    return {_disk_spelling(folder.resolve()) for folder in (Path.home() / SETTINGS[host][0], configured)}


def load_settings(path: Path, host: str) -> tuple[dict[str, Any], str | None]:
    """The project file and its text; refuses user config, however its path is spelled, and anything but a JSON
    object of hook lists."""
    if _disk_spelling(path.parent.resolve()) in _user_config_dirs(host):
        raise ValueError(f"{path} is your user {host} configuration; {_policy.PRODUCT} hooks go only in project files.")
    if not path.exists():
        return {}, None
    text = path.read_text(encoding="utf-8-sig")
    document = json.loads(text)
    hooks = document.get("hooks", {}) if isinstance(document, dict) else None
    if not isinstance(hooks, dict) or not all(isinstance(groups, list) for groups in hooks.values()):
        raise ValueError(f"{path} must hold a JSON object whose hooks map each event to a list.")
    return document, text


def hook_name(handler: Any) -> str | None:
    """Forge's entries run `hooks run <hook>` through the helper; nothing else is Forge's."""
    if not isinstance(handler, dict):
        return None
    args = handler.get("args") if isinstance(handler.get("args"), list) else []
    match = ENTRY.search(" ".join(part for part in (handler.get("command"), *args) if isinstance(part, str)))
    return match[1] if match else None


def installed_entries(document: dict[str, Any]) -> list[tuple[str, Any, dict[str, Any], str]]:
    return [(event, group.get("matcher"), handler, name)
            for event, groups in document.get("hooks", {}).items() for group in groups
            if isinstance(group, dict) and isinstance(group.get("hooks"), list)
            for handler in group["hooks"] if (name := hook_name(handler))]


def _installed_words(handler: dict[str, Any]) -> list[Any]:
    """An installed entry's words after its program, or with it where the host's shell splits them."""
    command = handler.get("command") if isinstance(handler.get("command"), str) else ""
    return handler["args"] if isinstance(handler.get("args"), list) else (
        [quoted or bare for quoted, bare in re.findall(r'"([^"]*)"|(\S+)', command)] if os.name == "nt"
        else shlex.split(command))


def _installed_value(handler: dict[str, Any], option: str) -> str | None:
    """The value an installed entry's command ends with after `option`; the probe then requires the whole entry to
    match a fresh render."""
    words = _installed_words(handler)
    return words[-1] if len(words) > 1 and words[-2] == option and isinstance(words[-1], str) else None


def installed_plan(handler: dict[str, Any]) -> Path | None:
    """The run an installed entry reads."""
    plan = _installed_value(handler, "--planning-dir")
    return None if plan is None else Path(plan)


def installed_limit(handler: dict[str, Any]) -> int:
    """The session limit an installed brief carries: self-test renders the entry with it, and a reinstall without
    --brief-session-limit keeps it. An unreadable one gives the default, which then differs from the entry."""
    limit = _installed_value(handler, "--session-limit")
    return int(limit) if limit is not None and limit.isascii() and limit.isdigit() else BRIEF_SESSION_LIMIT


def installed_checks(handler: dict[str, Any]) -> tuple[str, ...]:
    """The commands an installed finish check runs."""
    words = [word for word in _installed_words(handler) if isinstance(word, str)]
    return tuple(after for word, after in zip(words, words[1:]) if word == "--check")


def names_version(handler: dict[str, Any], cache: Path) -> bool:
    """Whether an entry names one version's folder in this plugin cache, as releases before the launcher wrote it."""
    named = (copies_folder(Path(word)) for word in _installed_words(handler) if isinstance(word, str))
    return any(copies is not None and copies.parents[1] == cache for copies in named)
