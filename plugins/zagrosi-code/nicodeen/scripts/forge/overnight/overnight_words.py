"""Read a command that someone wrote down as a shell would: its folder, its words, and which of these only that shell will know."""
from __future__ import annotations

from contextlib import suppress
import re
import shlex

from ..guard import shell_globs as _shell_globs

NEXT = "\0"  # Stands for a word that no command has. In a word, it says that only a shell will know the rest, or all of it.
# What `sh` takes as it stands, so that no command lies in it, such as the `$` that ends a pattern, and in the group a string that it
# reads. `cmd` on Windows has its own rules.
_LITERAL = re.compile(r"\\.|\$(?=\s|\Z)|'[^'\r\n]*'|\"(?:[^\"\\$`\r\n]|\\.|\$(?=[\"\s]))*\"|(\"(?:[^\"\\]|\\.)*\")")
_CMD_LITERAL = re.compile(r'"[^"%\r\n]*"|([%^\'])')
# A line that runs one program, with `""` for all that. In the group, it goes to a folder first, under a name that every shell takes.
_ONE = re.compile(r"(cd +(?:[\w@%+=:,./-]|\"\")+ +&& +)?[^;&|<>$`\r\n]+")
# What stands as it is, what a shell makes other words of, and braces that hold a quote or an escape.
_PATTERN = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"|\\.|([*?\[(]|\{(?=[^\s'\"\\]*+(?!\S)))|(\{)")


def words(text: str) -> list[str]:
    """The words of a command that someone wrote down. `cd web && npm test` stays one command for that folder."""
    given = shlex.split(text)
    return placed(given[1], given[3:]) if given[:1] == ["cd"] and given[2:3] == ["&&"] and given[3:] else given


def placed(folder: str, words: list[str]) -> list[str]:
    """A command for a folder of the checkout, or for any where that is empty, the way `in_folder` reads it."""
    return ["sh", "-c", f"cd {shlex.quote(folder)} && {shlex.join(words)}"] if folder else words


def in_folder(command: list[str]) -> tuple[str, list[str]]:
    """The folder of the checkout that an approved command is for, and its words there: a check of a subfolder reads
    `sh -c 'cd web && npm test'`, and a session that went there runs `npm test`. A script of several lines is no such command: a shell
    runs each of them, where `shlex` takes the break for a space."""
    if command[:2] == ["sh", "-c"] and len(command) == 3 and (one := one_program(command[2])) and one[1]:
        with suppress(ValueError):  # A quote that nothing closes.
            _, folder, _, *words = shlex.split(command[2])
            if not folder.startswith("-"):
                return folder, words
    return "", command


def one_program(line: str, cmd: bool = False) -> re.Match[str] | None:
    """Whether a line for a shell runs one program, here or in a folder, and nothing that brings along another."""
    return _ONE.fullmatch((_CMD_LITERAL if cmd else _LITERAL).sub(lambda found: ";" if found[1] else '""', line))


def marked(line: str) -> str:
    """A line with a mark in each word that a shell makes others of, and two in braces that nobody here can read."""
    return _PATTERN.sub(lambda found: found[0] + NEXT * (1 if found[1] else 2 if found[2] else 0), line)


def several(word: str) -> list[str] | None:
    """The words that braces make of a marked one, as `{a,b}` does, or None where nobody can tell them."""
    if NEXT * 2 in word or word.count("{") > _shell_globs.CANDIDATES:
        return None
    found = _shell_globs.braces(word.replace(f"{{{NEXT}", "{"))
    return None if len(found) > _shell_globs.CANDIDATES or any("{" in one for one in found) else found
