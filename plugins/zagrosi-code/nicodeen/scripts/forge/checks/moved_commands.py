"""Where a plan's folder and target went since a record was made, and a recorded command led to where they are now."""

from __future__ import annotations

import re
from contextlib import suppress
from pathlib import Path
from typing import NamedTuple

from ..core import storage

# A full path inside a word of a command, such as after `--root=` or `cd `. In quotes it goes on over a blank, unless that
# starts another path or an option.
_START = r"""(?:~|\$HOME|\$\{HOME\}|"\$HOME"|"\$\{HOME\}")?/(?!/)"""
_PATH = rf"""(?<=['"]){_START}(?:(?!\s+[-~/$])[^'"`:;\n])+(?=['"])|(?<![\w.~/-]){_START}(?:\\.|[^\s'"`\\:;,&|()<>])+"""


class Moved(NamedTuple):
    """How a plan moved since a completion record was made: the folder it was in, the one that came along with it, then
    and now, and where the record's target is now, if anything tells. Where that is not sure, only its files unchanged
    confirm it."""
    home: Path
    then: Path
    now: Path
    target: Path | None
    sure: bool = True


def _leads(path: Path, folder: Path) -> bool:
    """Whether a path leads to a folder. One the system refuses to look up, such as a long pattern, does not."""
    with suppress(OSError):
        return path.samefile(folder)
    return False


def _escaped(path: Path) -> str:
    """A path as a shell script spells it outside quotes."""
    return re.sub(r"[ ()&;'\"$]", r"\\\g<0>", str(path))


def led_paths(argv: list[str], moved: Moved) -> list[str]:
    """A recorded command with each full path into the folder that came along with a plan led to where that is now, so
    that no program or file, such as of a `.venv`, comes from another checkout."""

    def led(path: Path) -> Path | None:
        """Where a path leads now, also one spelled through a link or in another letter case."""
        root = next((folder for folder in (path, *path.parents) if _leads(folder, moved.then)), None)
        return moved.now / path.relative_to(root) if root else None

    def written(match: re.Match[str], script: bool) -> str:
        path = re.sub(r"\\(.)", r"\1", re.sub(r'^"?\$\{?HOME\}?"?', "~", match[0]))
        now = moved.now if match[1] else led(storage.expand_home(path))
        quoted = len(re.findall(r"(?<!\\)['\"]", match.string[:match.start()])) % 2
        return match[0] if now is None else _escaped(now) if script and not quoted else str(now)

    def spelled(word: str) -> str:
        script = " " in paths.sub("", word)  # A blank outside every path.
        now = paths.sub(lambda match: written(match, script), word)
        whole = led(Path(word)) if now == word and Path(word).is_absolute() else None  # One path, which may hold blanks.
        return str(whole or now)

    paths = re.compile(rf"(?<![\w.-])({re.escape(str(moved.then))})(?![\w.-])|{_PATH}")
    return [spelled(word) for word in argv]


def led(argv: list[str], moved: Moved | None, target: str) -> list[str]:
    """A recorded command as it runs where its target is now: its full paths lead there, also those into a target of its
    own, which did not come along with the plan's folder."""
    if moved is None or str(moved.target) == target:
        return argv
    argv, own = led_paths(argv, moved), Path(target)
    return argv if moved.target is None or own.is_relative_to(moved.then) else led_paths(argv, moved._replace(then=own, now=moved.target))
