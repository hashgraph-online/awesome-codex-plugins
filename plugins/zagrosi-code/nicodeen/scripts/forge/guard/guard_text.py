"""Which commands leave every file but their own repository's records alone, and a call's text without its commit messages."""

from __future__ import annotations

import re

from .guard_context import Context
from .guard_git_options import commit_pairs
from .shell_state import Shell

# Commands that read, print or move about, and `mkdir`, which changes no file.
PLAIN_READERS = frozenset({"cat", "bat", "batcat", "less", "more", "head", "tail", "strings", "od", "grep", "egrep",
                           "fgrep", "rg", "jq", "wc", "get-content", "gc", "type", "select-string", "sls", "findstr",
                           "echo", "printf", "ls", "dir", "stat", "test", "[", "file", "diff", "cmp", "cd", "chdir",
                           "pushd", "popd", "set-location", "sl", "push-location", "pop-location", "pwd",
                           "get-location", "true", "false", "write-output", "write-host", "test-path", "get-item",
                           "get-childitem", "gci", "realpath", "readlink", "basename", "dirname", "mkdir", "md",
                           "[[", "for", "select", "case", "esac", "read", "shift", ":", "sleep", "wait", "unset",
                           "where", "which", "get-command", "gcm"})
# Bash evaluates an array subscript, running any `$(…)` or backquote in it, where these take a name or number.
_SUBSCRIPTED = frozenset({"[[", "[", "test", "printf", "read", "unset", "wait", "shift"})
# Git commands that read, stage or commit: they change no file of the work tree. Not `difftool`, which runs a program.
_HARMLESS_GIT = frozenset({"status", "diff", "log", "show", "blame", "add", "commit", "ls-files", "ls-tree",
                           "check-ignore", "grep", "rev-parse"})
WRITES = re.compile(r"&?>>?[|&!]?|<>")  # Redirections that write a file: >, >>, >|, >!, >&, &>, &>> and <>.
_PLAIN_VARIABLES = re.compile(r"LC_\w+|LANG|LANGUAGE|TZ|TERM|COLUMNS|LINES|NO_COLOR|CLICOLOR(?:_FORCE)?|FORCE_COLOR"
                              r"|GREP_COLORS?", re.IGNORECASE)  # Set on a reader, they make it run no program.
_READER_PROGRAMS = {"rg": ("--pre",), "bat": ("--pager",), "batcat": ("--pager",), "less": ("+",)}  # Options that do.
CLI_FLAGS = ("--pretty", "--full-output")  # The helper's CLI drops them wherever they stand.

_HEX_CODE = r"\\(?:[xu]\{([0-9A-Fa-f]{1,8})\}|x([0-9A-Fa-f]{1,2})|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|"
_CODE_READINGS = (re.compile(_HEX_CODE + r"0([0-7]{0,3}))"), re.compile(_HEX_CODE + r"([0-7]{1,3}))"))


def harmless(context: Context, shell: Shell) -> bool:
    """A plain reader, or Git reading or staging in its own repository, without settings, options or variables that
    run a program or write a file: a variable such as PATH, PAGER or GIT_EXTERNAL_DIFF can make a reader run one, and
    a word holding `$(` can run in an array subscript bash evaluates. Variables that a sourced file may set don't count:
    it could run that program itself."""
    if any(not _PLAIN_VARIABLES.fullmatch(name) for name in shell.environment - {"*"}):
        return False
    if not shell.argv:
        return True  # Redirections alone run nothing; the write check reads them.
    if shell.program in _SUBSCRIPTED and any(values is None or any("$(" in value.text or "`" in value.text
                                                                   for value in values) for values in shell.argv[1:]):
        return False
    texts = [shell.text(index) for index in range(1, len(shell.argv))]
    if shell.program == "find":  # A find that wraps runs its -exec and -ok commands as commands of their own.
        acts = ("-delete", "-fprint", "-fls") if shell.wrapper else ("-delete", "-exec", "-ok", "-fprint", "-fls")
        return not any(text and text.startswith(acts) for text in texts)
    if prefixes := _READER_PROGRAMS.get(shell.program or ""):
        return not any(text and text.startswith(prefixes) for text in texts)
    call = context.git_call(shell)
    if call is None:
        return shell.program in PLAIN_READERS
    moved = {"-c", "--config-env", "--git-dir", "--work-tree"} & set(call.options[::2])
    return (call.command in _HARMLESS_GIT and not moved
            and not any(text and (text.startswith(("--output", "--ext-diff")) or call.command == "grep" and re.match(r"-\w*O|--op", text))
                        for text in call.texts()))  # `git grep -O` opens what it finds in a program.


def cli_words(shell: Shell) -> list[str | None]:
    """A command's words, lowercased, without the flags the helper's CLI drops. A word only the shell knows, a
    wildcard among them, is None, unless it stays one word starting `--name=`, all the CLI reads of an option: then
    that start."""
    words = []
    for index, values in enumerate(shell.argv):
        if values and len(values) == 1 and values[0].feed is None and values[0].pattern is None:
            word: str | None = values[0].text
        else:
            head = shell.heads[index] if index < len(shell.heads) else None
            word = head if head and re.match(r"--[^=]+=", head) else None
        if word not in CLI_FLAGS:
            words.append(None if word is None else word.lower())
    return words


def _message_spans(context: Context) -> set[tuple[int, int]]:
    """Where the call's text holds a `git commit` message, as every shell the host may use reads it."""
    found: dict[str, set[tuple[int, int]]] = {}
    for shell in context.commands:
        call = context.git_call(shell)
        if call is not None and call.command == "commit":
            found.setdefault(shell.reading, set()).update(
                value.span for option, values in commit_pairs(call) if option in ("-m", "--message")
                for value in values or [] if value.span)
    return set.intersection(*(found.get(dialect, set()) for dialect in context.dialects))


def outside_messages(context: Context) -> list[str]:
    """The call's text, lowercased, with each commit message blanked: Git stores it as text and runs nothing from
    it. Then the same text with its backslash codes of characters written out, as `$'…'`, echo, printf and most
    interpreters read them, octal ones once as echo reads them and once as printf does, so a name a command writes
    in codes, as in `cat "$(printf '\\x2eenv')"`, counts as named."""
    text = context.command_text
    for start, end in _message_spans(context):
        text = text[:start] + " " * (end - start) + text[end:]
    return list(dict.fromkeys(item.lower() for item in (text, *(code.sub(_coded, text) for code in _CODE_READINGS))))


def _coded(match: re.Match[str]) -> str:
    """The character a backslash code names, an octal one cut to a byte as shells cut it; a code no character
    has stays as written."""
    *digits, octal = match.groups()
    if octal is not None:
        return chr(int(octal or "0", 8) & 0xFF)
    value = int(next(hexes for hexes in digits if hexes is not None), 16)
    return chr(value) if value < 0xD800 or 0xE000 <= value <= 0x10FFFF else match[0]
