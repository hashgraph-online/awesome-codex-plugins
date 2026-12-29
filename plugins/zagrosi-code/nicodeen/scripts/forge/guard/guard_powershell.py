"""PowerShell's cmdlets for files: their parameters, and the items one hands to the next through a pipe."""

from __future__ import annotations

from dataclasses import replace

from .shell_options import abbreviation
from .shell_reader import ShellReader
from .shell_state import Shell, Value
from .shell_targets import Target

PWSH_COMMON = ("erroraction", "warningaction", "informationaction", "progressaction", "errorvariable",
               "warningvariable", "informationvariable", "outvariable", "outbuffer", "pipelinevariable", "ea", "wa",
               "infa", "proga", "ev", "wv", "iv", "ov", "ob", "pv")  # Common parameters taking a value, and aliases.
PWSH_SWITCHES = ("whatif", "confirm", "verbose", "debug", "wi", "cf", "vb", "db")
PWSH_PATHS = ("path", "literalpath", "lp", "pspath")
ITEM_VALUES = (*PWSH_PATHS, "filter", "include", "exclude", "credential", "stream", *PWSH_COMMON)
REMOVE_ITEM = (*ITEM_VALUES, "recurse", "force", *PWSH_SWITCHES)
_GET_ITEM = (*ITEM_VALUES, "force", *PWSH_SWITCHES)
_CHILD_FILTERS = ("filter", "include", "exclude", "attributes", "directory", "file", "hidden", "readonly", "system")
GET_CHILD_ITEM_VALUES = (*PWSH_PATHS, "filter", "include", "exclude", "attributes", "depth", *PWSH_COMMON)
GET_CHILD_ITEM = (*GET_CHILD_ITEM_VALUES, "directory", "file", "hidden", "readonly", "system", "recurse", "force",
                  "name", "followsymlink", *PWSH_SWITCHES)
PWSH_COPIERS = frozenset({"copy-item", "cpi", "copy", "move-item", "mi", "move"})
COPY_ITEM_VALUES = (*PWSH_PATHS, "destination", "filter", "include", "exclude", "credential", "tosession",
                    "fromsession", *PWSH_COMMON)
COPY_ITEM = (*COPY_ITEM_VALUES, "container", "force", "recurse", "passthru", *PWSH_SWITCHES)
GET_CONTENT_VALUES = (*PWSH_PATHS, "readcount", "totalcount", "first", "head", "tail", "last", "delimiter",
                      "encoding", "filter", "include", "exclude", "credential", "stream", *PWSH_COMMON)
GET_CONTENT = (*GET_CONTENT_VALUES, "raw", "wait", "force", "asbytestream", *PWSH_SWITCHES)
SELECT_STRING_VALUES = ("pattern", *PWSH_PATHS, "encoding", "context", "exclude", "include", "culture",
                        *PWSH_COMMON)
SELECT_STRING = (*SELECT_STRING_VALUES, "simplematch", "casesensitive", "quiet", "list", "notmatch", "allmatches",
                 "raw", "noemphasis", *PWSH_SWITCHES)
ITEM_CHANGERS = frozenset({"remove-item", "ri", "move-item", "mi", "rename-item", "rni", "set-content", "sc",
                           "add-content", "ac", "clear-content", "clc", "clear-item", "cli", "set-item", "si"})
WEB_CMDLETS = frozenset({"invoke-webrequest", "iwr", "invoke-restmethod", "irm"})
WINDOWS_CHANGERS = frozenset({"rm", "del", "erase", "rd", "rmdir", "mv", "move", "ren"})  # Aliases on Windows.


def piped_items(context: ShellReader, feed: Shell) -> list[Target]:
    """What a lister hands on, through a pipe or as the output that fills a word: what find visits, the items
    Get-Item names, or those Get-ChildItem lists, which stand for their folder as a lone `*` does unless a filter
    picks among them; anything else is input the guard cannot resolve."""
    name = feed.program
    if not context.lister(feed):
        return [Target(None, "piped input")]
    if name == "find":
        return context.find_targets(feed)[1]
    if name in ("get-item", "gi"):
        paths = pwsh_sources(context, feed, _GET_ITEM, ITEM_VALUES, first=True)
        return [target for values in paths for target in context.targets(values, feed.cwd)]
    if context.lists_children(feed):
        named, _ = pwsh_arguments(context, feed, GET_CHILD_ITEM, GET_CHILD_ITEM_VALUES)
        if "name" not in named:  # -Name hands over names relative to the folder it lists.
            filtered = any(key in named for key in _CHILD_FILTERS)
            paths = pwsh_sources(context, feed, GET_CHILD_ITEM, GET_CHILD_ITEM_VALUES, first=True)
            return [replace(target, contents=filtered) for values in paths or [[Value(".")]]
                    for target in context.targets(values, feed.cwd)]
    return [Target(None, "piped input")]


def pwsh_arguments(context: ShellReader, shell: Shell, names: tuple[str, ...], takes: tuple[str, ...]
                   ) -> tuple[dict[str, list[list[Value] | None]], list[list[Value] | None]]:
    """A cmdlet's arguments as PowerShell binds them: each named parameter, cut to a unique prefix of one in `names`
    or not, with its values, then the positional arguments. Parameters in `takes` take a value, after `:` or in the
    next argument; the file system provider reads a leading `~` in an attached path as the home folder. Elements a
    comma lists after an argument join it as values it may hold."""
    named: dict[str, list[list[Value] | None]] = {}
    positional: list[list[Value] | None] = []
    joins: list[list[Value] | None] | None = None  # Where the argument before went.
    index = 1
    while index < len(shell.argv):
        values, text = shell.argv[index], shell.text(index)
        index += 1
        if index - 1 in shell.listed and joins:
            joins[-1] = None if joins[-1] is None or values is None else [*joins[-1], *values]
            continue
        if text == "--":
            positional.extend(shell.argv[index:])
            break
        if text is None or len(text) < 2 or text[0] != "-":
            positional.append(values)
            joins = positional
            continue
        parameter, _, attached = text[1:].partition(":")
        name = abbreviation(parameter.lower(), names) or parameter.lower()
        entries = named.setdefault(name, [])
        joins = None
        if name in takes:
            entries.append([Value(context.expand_home(attached))] if attached else (
                shell.argv[index] if index < len(shell.argv) else None))
            index += 0 if attached else 1
            joins = entries
    return named, positional


def pwsh_sources(context: ShellReader, shell: Shell, names: tuple[str, ...], takes: tuple[str, ...],
                 first: bool) -> list[list[Value] | None]:
    """The paths a cmdlet reads: its named paths, then its first positional argument, or every one."""
    named, positional = pwsh_arguments(context, shell, names, takes)
    paths = [values for key in PWSH_PATHS for values in named.get(key, [])]
    return paths + (positional[:0 if paths else 1] if first else positional)


def changer_feed(context: ShellReader, shell: Shell) -> Shell | None:
    """What a PowerShell command that changes the items a pipeline hands it reads them from, if it is one, past
    Where-Object and Sort-Object."""
    changer = shell.program in ITEM_CHANGERS or (context.nt and shell.program in WINDOWS_CHANGERS)
    return context.items_source(shell.feed) if shell.dialect == "pwsh" and changer else None
