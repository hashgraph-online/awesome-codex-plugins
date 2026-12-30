"""Read GNU-style options, those of grep-like readers, the start paths of find and the files an `apply_patch` patch names."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator

from .shell_state import Shell, Value, single

FIND_NON_TESTS = frozenset({"-delete", "-print", "-print0", "-printf", "-ls", "-prune", "-quit", "-depth", "-d",
                            "-xdev", "-mount", "-x", "-follow", "-noleaf", "-ignore_readdir_race",
                            "-noignore_readdir_race", "-warn", "-nowarn", "-daystart", "-not", "-a", "-and", "-o",
                            "-or", "-true"})

PATTERN_READERS = {  # A pattern or script comes first unless an option gives it; letters take a value.
    "grep": ("efmABCdD", {"--regexp", "--file", "--max-count", "--after-context", "--before-context", "--context",
                          "--devices", "--directories", "--label", "--exclude-dir", "--binary-files", "--include",
                          "--exclude", "--exclude-from"}),
    "rg": ("efgtTmABCjMrE", {"--regexp", "--file", "--glob", "--iglob", "--type", "--type-not", "--max-count",
                             "--after-context", "--before-context", "--context", "--threads", "--max-columns",
                             "--replace", "--encoding", "--max-depth", "--max-filesize", "--type-add", "--sort",
                             "--sortr", "--pre", "--pre-glob"}),
    "sed": ("efl", {"--expression", "--file", "--line-length"}),
    "awk": ("fvF", {"--file", "--assign", "--field-separator"}),
    "jq": ("fL", {"--from-file", "--arg", "--argjson", "--indent", "--slurpfile", "--rawfile"}),
    "yq": ("", set()),
}
PATTERN_READERS.update(egrep=PATTERN_READERS["grep"], fgrep=PATTERN_READERS["grep"], ugrep=PATTERN_READERS["grep"],
                       gawk=PATTERN_READERS["awk"], nawk=PATTERN_READERS["awk"], mawk=PATTERN_READERS["awk"],
                       ag=("GmABC", set()))
PATTERN_OPTIONS = frozenset({"-e", "--regexp", "--expression"})
FILE_OPTIONS = frozenset({"-f", "--file", "--from-file", "--slurpfile", "--rawfile"})
# The kind and path each file line of an `apply_patch` patch names, read without parsing its hunks.
PATCH_FILES = re.compile(r"^\*\*\* ((?:Add|Delete|Update) File|Move to):[ \t]*(.+?)\s*$", re.MULTILINE)


def option_pairs(args: list[list[Value] | None], *, short: str = "", optional: str = "",
                 long: Collection[str] = frozenset(), names: Collection[str] = (),
                 start: int = 0) -> Iterator[tuple[str | None, list[Value] | None]]:
    """GNU-style arguments as (option, value) pairs; operands come as (None, values). Short options in `short`
    and long options in `long` take a value, attached or in the next argument; those in `optional` take only an
    attached one. `--` ends options. A long option cut to a unique prefix of one in `names` stands for it, as Git
    and GNU tools read it."""
    index, options = start, True
    while index < len(args):
        values = args[index]
        text = single(values)
        span = values[0].span if values else None  # An attached value keeps its word's.
        index += 1
        if not options or text is None or text == "-" or not text.startswith("-"):
            yield None, values
        elif text == "--":
            options = False
        elif text.startswith("--"):
            name, equals, value = text.partition("=")
            name = abbreviation(name, names) or name
            if equals:
                yield name, [Value(value, span=span)]
            elif name in long and index < len(args):
                yield name, args[index]
                index += 1
            else:
                yield name, None
        else:
            for position, char in enumerate(text[1:], 2):
                if char in short or char in optional:
                    rest = text[position:]
                    if rest:
                        yield f"-{char}", [Value(rest, span=span)]
                    elif char in short and index < len(args):
                        yield f"-{char}", args[index]
                        index += 1
                    else:
                        yield f"-{char}", None
                    break
                yield f"-{char}", None


def abbreviation(prefix: str, names: Collection[str]) -> str | None:
    """The one name a prefix stands for, as PowerShell parameters and Git or GNU long options resolve; None when
    no name or several start with it."""
    matches = [name for name in names if name.startswith(prefix)]
    return prefix if prefix in names else matches[0] if len(matches) == 1 else None


def find_parts(shell: Shell) -> tuple[bool, list[list[Value] | None], int]:
    """Whether a `find` follows links, its start paths, and where its expression starts."""
    index, follow, starts = 1, False, []
    while (text := shell.text(index)) in ("-H", "-L", "-P", "-E", "-X", "-s", "-x", "-d", "-D", "-f") or (
            text and re.fullmatch(r"-O\d", text)):
        follow = text in ("-H", "-L") or (follow and text != "-P")
        if text == "-f":  # BSD find names a start path with -f.
            starts.append(shell.argv[index + 1] if index + 1 < len(shell.argv) else None)
        index += 2 if text in ("-D", "-f") else 1
    while index < len(shell.argv) and not ((text := shell.text(index)) and text[:1] in ("-", "(", "!", ")")):
        starts.append(shell.argv[index])
        index += 1
    return follow, starts, index
