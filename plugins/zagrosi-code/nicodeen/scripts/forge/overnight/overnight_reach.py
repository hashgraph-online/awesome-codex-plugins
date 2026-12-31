"""Tell whether a command that looks harmless by its name runs another program, or writes a file, in a way of its own.

Many take an option for it, `sed` and `awk` do it from their scripts, Git from its settings, and most from a variable. Each
is read just far enough to know: a script or a setting that cannot be read here does not pass.
"""
from __future__ import annotations

from collections.abc import Collection, Iterator, Sequence
import re

# Options by which a program writes a file or runs another one.
OPTIONS = {name: re.compile(pattern, re.S) for name, pattern in {
    "base64": r"-[a-zA-Z]*o.*|--o.*", "find": r"-fprint(?:0|f)?|-fls", "hash": r"-[a-z]*p.*|[^-].*=.*",
    "less": r"-[a-zA-Z]*[oO].*|--(?:log|LOG).*", "rg": r"--pre(?:=.*)?|--hostname-bin.*", "sort": r"-[a-zA-Z]*o.*|--(?:o|comp).*",
    "tree": r"-[a-zA-Z]*[oR].*", "yq": r"-[a-zA-Z]*i[a-zA-Z]*|--inplace.*|-s|--split-exp.*|--security.*",
    "git": r"--exec-path=.*|--ou(?:t|tp|tpu|tput)?(?:=.*)?"}.items()}
GIT_OPTIONS = {name: re.compile(pattern, re.S) for name, pattern in {
    "grep": r"-[a-zA-Z]*O.*|--op.*", "apply": r"--(?:uns|bu).*", "clone": r"-[uc].*|--(?:u|conf|te).*", "fetch": r"--upl.*",
    "ls-remote": r"--[ue].*", "pull": r"--upl.*", "push": r"--(?:rece|e).*"}.items()}
VALUED = {"uniq": ("-f", "-s", "-w"), "xxd": ("-c", "-g", "-l", "-n", "-o", "-R", "-s")}  # Their second file is the one they write.
# Variables that make a program load code, run another one than its name or its arguments say, or write a file.
LOADERS = re.compile(r"(?:LD|DYLD)_\w+|PATH|BASH_ENV|ENV|HOME|XDG_CONFIG_HOME|ZDOTDIR")
_LESS = r"LESS\w*"
_GIT = (r"EDITOR|VISUAL|SSH_ASKPASS|GIT_(?:ASKPASS|CONFIG\w*|(?:SEQUENCE_)?EDITOR|EXEC_PATH|EXTERNAL_DIFF|PROXY_COMMAND|REDIRECT_\w+"
        r"|SSH\w*|TRACE\w*)")
# The helper is the only Python program that needs no yes of its own. It starts Git, here and nowhere else, and a browser.
_PYTHON = (rf"PYTHON(?!DONTWRITEBYTECODE|HASHSEED|IOENCODING|UNBUFFERED|UTF8)\w+|{_GIT}|GIT_\w*(?:DIR|TREE|FILE|DIRECTOR(?:Y|IES))"
           r"|NICODEEN_BROWSER|CHROME_PATH|PLAYWRIGHT_BROWSERS_PATH|(?:LOCAL)?APPDATA|PROGRAMFILES\S*|SYSTEMROOT|COMSPEC")
OWN_LOADERS = {name: re.compile(pattern) for name, pattern in {
    "less": _LESS, "more": _LESS, "python": _PYTHON, "python3": _PYTHON, "py": _PYTHON, "rg": "RIPGREP_CONFIG_PATH", "git": _GIT}.items()}
# Parts of the shell itself, which such a variable does not change.
BUILTIN = frozenset(": [ [[ break cd continue declare echo exit export false local popd printf pushd pwd read readonly return set shift "
                    "test true type typeset unset wait".split())
# Git's settings that only change what it shows and who commits. Many others name a program to run.
SETTINGS = re.compile(r"(?:advice|blame|color|column|grep|i18n|log|pager|status|user)\..*|diff\.(?!external|(?:gui)?tool)\w+(?:=.*)?"
                      r"|core\.(?:abbrev|autocrlf|eol|filemode|longpaths|pager|quotepath|safecrlf|whitespace)(?:=.*)?", re.S | re.I)
_AWK = re.compile(r"""(?P<blank>(?:[^\S\n]|\\\r?\n)+|\#[^\n]*)
                      |(?P<value>"(?:[^"\\\n]|\\.)*+"|0[xX][\da-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)
                      |(?P<name>[A-Za-z_]\w*)|(?P<sign>\|\||&&|>>|\+\+|--|[-+*/%^<>=!]=|[^"])""", re.X | re.S | re.A)
_AWK_PATTERN = re.compile(r"/(?>[^\\/\n\[]|\\.|\[\^?\]?(?>\[:[a-z]+:\]|[^\]\\\n]|\\.)*+\])*+/", re.S)
_AWK_OPTION = re.compile(r"-[Fv].+|-[bPSV]|--(?:csv|help|posix|re-interval|sandbox|version)|-version", re.S)
_TO_SCREEN = re.compile(r'\s*"/dev/std(?:out|err)"[^\S\n]*(?=[;}#\n]|\Z)')


def reaches_out(program: str | None, words: Sequence[str | None], variables: Collection[str]) -> str | None:
    """What makes this command run a program or write a file that the guard would not see, or None."""
    program = program or ""
    own = OWN_LOADERS.get(program, LOADERS)
    for name in () if program in BUILTIN else sorted(variables):
        if LOADERS.fullmatch(name) or own.fullmatch(name):
            return f"{name}, which can make `{program}` run another program or write a file"
    if program == "sed" and not all(map(_only_edits, _sed_scripts(words[1:]))) or (
            program == "sed" and any(map(_writes_away, _sed_scripts(words[1:], mac=True)))):
        return "a `sed` script that can run a program or write a file, or that cannot be read here"
    if program == "awk" and not _only_prints(_awk_script(words[1:])):
        return "an `awk` program that can run others or write a file, or that cannot be read here"
    if pattern := OPTIONS.get(program):
        if word := next((word for word in words[1:] if word and pattern.fullmatch(word)), None):
            return f"`{word}`, by which `{program}` writes a file or runs a program"
    if valued := VALUED.get(program):
        files = [word for before, word in zip(words, words[1:], strict=False) if before not in valued and not (word or "").startswith("-")]
        if len(files) > 1:
            return f"a second file, which `{program}` writes"
    return None


def git_reaches_out(settings: Sequence[str], command: str | None, words: Sequence[str | None]) -> str | None:
    """The same for a Git command: its settings and options before the command, given in pairs, and the words after it."""
    for name, value in zip(settings[::2], settings[1::2], strict=True):
        if name == "--config-env" or name == "-c" and not SETTINGS.fullmatch(value):
            return f"`{name} {value.partition('=')[0]}`, a setting that can make Git run a program or leave out a check"
    if pattern := GIT_OPTIONS.get(command or ""):
        if word := next((word for word in words if word and pattern.fullmatch(word)), None):
            return f"`{word}`, by which `git {command}` runs a program or writes elsewhere"
    return None


def _sed_scripts(words: Sequence[str | None], mac: bool = False) -> Iterator[str | None]:
    """What a `sed` call takes for its script, with None for one that nobody can read here. On a `mac`, the word after `-i`
    ends the names of the copies it keeps, and nothing after the first other word is an option."""
    rest = iter(words)
    given: list[str | None] = []
    others: list[str | None] = []
    for word in rest:
        if word is None or not word.startswith("-") or word == "-" or mac and others:
            others.append(word)
            continue
        if word == "--":
            others += rest
        elif word.startswith("--"):
            name, equals, value = word.partition("=")
            if name.startswith("--e"):
                given.append(value if equals else next(rest, None))
            elif name.startswith("--f") and not name.startswith("--fo") or name.startswith("--i") and "/" in value:
                given.append(None)
            elif name.startswith("--l") and not equals:
                next(rest, None)
        elif flag := re.match(r"-[^efiIl]*([efiIl])(.*)", word, re.S):
            letter, value = flag[1], flag[2]
            if letter == "e":
                given.append(value or next(rest, None))
            elif letter == "f" or letter in "iI" and "/" in value:  # `-i` can keep its copies in another folder.
                given.append(None)
            elif not value and (letter == "l" and not mac or letter in "iI" and mac):
                next(rest, None)
        if given and others:
            yield others.pop()  # Some take this one, and what follows for files.
    if given:  # On a Mac, a text that goes on after a backslash ends with the part it stands in, and the next one is a command.
        unclear = None in given or any(part and part.endswith("\\") for part in given[:-1])
        yield None if unclear else "\n".join(filter(None, given))
    else:
        yield from others[:1]


def _sed_patterns(closing: str, label: str) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """One command of a script that only edits what passes through, so not `e`, which runs a program; and one that writes a
    file, perhaps `away` from here. `closing` ends a set like `[a/]`, where a slash is a letter; `label` is a place to go to."""
    letters = rf"\[\^?\]?(?>\[:[^\n]*?:\]|\[\.[^\n]*?\.\]|\[=[^\n]*?=\]|(?!{closing})[^\n])*+{closing}"

    def mark(name: str) -> str:
        return rf"(?P<{name}>[^\\\n\w\s\[\]]|_)"

    def pattern(name: str) -> str:
        return rf"(?>{letters}|\\.|(?!(?P={name}))[^\\\n\[])*+(?P={name})"

    def text(name: str) -> str:
        return rf"(?>\\.|(?!(?P={name}))[^\\\n])*+(?P={name})"

    def line(name: str) -> str:
        return rf"(?:\d+(?:~\d+)?|\$|(?:(?=/)|\\){mark(name)}{pattern(name)}[IM]*)"

    where = rf"[\s;]*+(?:{line('a')}(?:\s*+,\s*+(?:[+~]\d+|{line('b')}))?)?[\s!]*+"  # Blanks given back would be tried in every split.
    screen = r"w[^\S\n]*/dev/std(?:out|err)(?=\n|\Z)"
    return re.compile(rf"{where}(?:[{{}}=dDgGhHnNpPxzF]|[lLqQ][^\S\n]*\d*|v[^\S\n]*[\d.]*(?=[\s;}}]|\Z)|[:btT][^\S\n]*{label}|[rR#][^\n]*"
                      rf"|[aic](?>[^\\\n]|\\.)*+|{screen}|s{mark('s')}{pattern('s')}{text('s')}[gpIiMm\d]*(?:{screen})?"
                      rf"|y{mark('y')}{text('y')}{text('y')})", re.S | re.A), re.compile(rf"{where}w[^\S\n]*(?P<away>[./])?", re.S | re.A)


# To a Mac's `sed`, a backslash before the end of a set makes that a letter, and a label takes the rest of its line.
_SED = [_sed_patterns(r"\]", r"[^\s;}]*"), _sed_patterns(r"(?<!\\)\]", r"[^\n]*")]


def _sed_read(script: str, edits: re.Pattern[str], writes: re.Pattern[str]) -> tuple[str, re.Match[str] | None]:
    """What of a script comes after the commands that only edit, and the one there that writes a file."""
    at = 0
    while found := edits.match(script, at):
        at = found.end()
    return script[at:].strip("; \t\r\n"), writes.match(script, at)


def _only_edits(script: str | None) -> bool:
    if script is None:
        return False
    (rest, _), (_, writes) = (_sed_read(script, *patterns) for patterns in _SED)
    return not rest and not writes


def _writes_away(script: str | None) -> bool:
    return script is not None and any(found and found["away"] for _, found in (_sed_read(script, *patterns) for patterns in _SED))


def _awk_script(words: Sequence[str | None]) -> str | None:
    """The program that an `awk` call names, or None where it comes from elsewhere or nobody can read it here."""
    rest = iter(words)
    for word in rest:
        if word in ("-F", "-v"):
            next(rest, None)
        elif word == "--":
            return next(rest, "")
        elif word is None or not word.startswith("-"):
            return word
        elif not _AWK_OPTION.fullmatch(word):
            return None
    return ""


def _only_prints(program: str | None) -> bool:
    """Whether an `awk` program neither runs others, through a pipe, `system` or a name put together, nor prints into a file."""
    if program is None:
        return False
    at, last = 0, ""
    value = False  # Whether a value stands before: then a slash divides, else it begins a pattern.
    opened: list[bool] = []  # For each bracket that is open here, whether a statement follows it.
    printing: int | None = None  # How many were open at the `print` that this is part of: there, `>` names a file.
    while at < len(program):
        found = (_AWK if value or program[at] != "/" else _AWK_PATTERN).match(program, at)
        if not found:
            return False
        at, token, kind = found.end(), found[0], found.lastgroup
        if kind == "blank":
            continue
        if token in ("system", "extension", "@", "|") or token.startswith('"/inet') or (
                token in (">", ">>") and printing == len(opened) and not _TO_SCREEN.match(program, at)):
            return False
        value = kind in ("value", None) or kind == "name" and token not in (
            "case", "do", "else", "exit", "in", "print", "printf", "return") or token in ("++", "--") and value
        if token in ("print", "printf"):
            printing = len(opened)
        elif token in (";", "{", "}") or token == "\n" and last not in (",", "&&", "||", "?", ":"):
            printing = None
        elif token in ("(", "["):
            opened.append(last in ("for", "if", "switch", "while"))
        elif token in (")", "]"):
            value = not (opened and opened.pop())
        last = token
    return True
