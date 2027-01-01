"""Which shell commands the permission hook allows without asking: nicodeen's own read-only commands, matched word for word."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .. import CLI_PATH
from .hook_launcher import copies_folder

READ_ONLY = (("status",), ("next-section",), ("resume",), ("team", "status"))
COMMAND_LIMIT = 4096


def _interpreters() -> tuple[tuple[str, ...], ...]:
    """The documented prefixes: python3, and on Windows also python or py -3."""
    return (("python3",), ("python",), ("py", "-3")) if os.name == "nt" else (("python3",),)


def _plain(char: str) -> bool:
    return char.isalnum() or char in " \"'/._-:="


def command_words(command: str, *, quoted: bool = False) -> list[str] | None:
    """Split a Bash-tool command as POSIX shells and PowerShell both would, or None when either could read it
    otherwise: any metacharacter, expansion, glob, comment, escape, control character, an unquoted backslash, which
    Git Bash drops on Windows, a quoted first word, which PowerShell reads as a string, an open or doubled quote, or
    text right after the closing quote of a word that starts with one, which PowerShell reads as another word.
    A Windows backslash counts only inside quotes. With `quoted`, a quoted part may hold any letter or digit and
    any printable ASCII both read literally there: all but `$`, `` ` ``, `\\` and `!` between double quotes."""
    if not command or len(command) > COMMAND_LIMIT or "''" in command or '""' in command:
        return None  # PowerShell reads a doubled quote inside quotes as one literal quote.
    if command.lstrip(" ")[:1] in ("'", '"'):
        return None
    if re.search(r"\\(?=[\"'\\]|$)", command):  # Shells disagree about these escapes.
        return None
    words: list[str] = []
    word: list[str] = []
    quote, started, leading, closed = "", False, False, False
    for char in command:
        if closed and char != " ":
            return None
        closed = False
        if quote and char == quote:
            quote, closed = "", leading
        elif quote and (char.isalnum() or " " <= char <= "~" and (quote == "'" or char not in "$`\\!") if quoted
                        else _plain(char) or char == "\\" and os.name == "nt"):
            word.append(char)
        elif quote or not _plain(char):
            return None
        elif char in "\"'":
            quote, leading, started = char, not started, True
        elif char == " ":
            if started:
                words.append("".join(word))
                word, started = [], False
        else:
            word.append(char)
            started = True
    if quote:
        return None
    if started:
        words.append("".join(word))
    return words


def _same_path(word: str, path: Path) -> bool:
    def normal(value: str) -> str:
        return os.path.normcase(os.path.normpath(value))

    return os.path.isabs(word) and normal(word) in {normal(str(path)), normal(str(path.resolve()))}


def _names_helper(word: str, helper: Path) -> bool:
    """Whether a word names this helper or another version's beside it, as a session older than an update still does."""
    copies = copies_folder(helper)
    return _same_path(word, helper) or (copies is not None and copies_folder(Path(word)) == copies)


def allows(command: str, helper: Path = CLI_PATH) -> bool:
    """Whether a command runs this helper with a read-only subcommand, matched word for word."""
    words = command_words(command)
    if not words:
        return False
    for interpreter in _interpreters():
        if tuple(words[:len(interpreter)]) == interpreter:
            rest = words[len(interpreter):]
            return (bool(rest) and _names_helper(rest[0], helper)
                    and any(tuple(rest[1:1 + len(name)]) == name for name in READ_ONLY))
    return False
