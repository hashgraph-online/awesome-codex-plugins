"""The shell reader's third layer: expand variables, `~`, braces and the few substitutions it can know."""

from __future__ import annotations

import glob
import os
import re
from itertools import takewhile
from typing import Any

from .shell_globs import CANDIDATES, bash_brackets, brace_words, wild
from .shell_paths import TEMP_VARIABLES
from .shell_state import Shell, State, Value, named_program
from .shell_targets import ShellTargets
from .shell_words import NAME, Command, GuardError, Word, read_assignment

_DECLARATIONS = frozenset({"export", "declare", "typeset", "local", "readonly"})
_FOREACH = frozenset({"foreach-object", "%", "foreach"})
_PARAMETER = re.compile(r"\$(?:([0-9@*])|\{([0-9@*])\})")  # A positional parameter, `$@` or `$*`.
_FALLBACK = re.compile(r"\$\{([A-Za-z_]\w*)(:?)-([\w./:@%+,=-]*)\}")  # `${NAME:-text}` and `${NAME-text}`, with plain text.
_ITEM_PATH = re.compile(r"\.(?:FullName|PSPath)", re.IGNORECASE)  # The properties holding an item's path.
GIT_ENVIRONMENT = re.compile(  # Variables that move Git to another repository or configuration.
    r"GIT_(?:DIR|WORK_TREE|COMMON_DIR|INDEX_FILE|NAMESPACE|CEILING_DIRECTORIES|OBJECT_DIRECTORY"
    r"|ALTERNATE_OBJECT_DIRECTORIES|DISCOVERY_ACROSS_FILESYSTEM|CONFIG\w*)|HOME|XDG_CONFIG_HOME", re.IGNORECASE)


def _tail(word: Word) -> str | None:
    """The plain text after the last slash of a word that stays one word."""
    *folders, name = re.split(r"[\\/]", "".join(value if kind in ("lit", "raw") else "\0" for kind, value in word.parts))
    return name if folders and name and "\0" not in name and not word.splits else None


class ShellExpansion(ShellTargets):
    """A command's words as the values they can take, from the variables and folder a script has set by then."""

    def __init__(self, event: dict[str, Any], target_dir: str | os.PathLike[str], host: str | None = None):
        super().__init__(event, target_dir, host)
        self._fed: dict[str, Shell] = {}  # The value standing for each item a lister hands a loop: see `_sentinel`.

    def expand(self, command: Command, state: State, feed: Shell | None) -> Shell | None:
        """The command with its words expanded; assignments alone change `state` and run nothing."""
        words, prefixed = list(command.words), set()
        if command.dialect == "posix":
            for name, operator in command.defaulted():  # `${NAME:=…}` assigns NAME while it is unset or empty.
                found = self.variable(name, state, "posix")
                if operator == "::=" or found is None or (operator == ":=" and not all(found)):
                    state.variables[name] = None
            assignments = []
            while words and (assignment := read_assignment(words[0])):
                assignments.append(assignment)
                words.pop(0)
            if not words:
                for name, value in assignments:
                    self._set(name, value, state)
                if not command.redirects:
                    return None
            prefixed = {name for name, _ in assignments}
            if words and (builtin := words[0].plain()) in _DECLARATIONS:
                # Their assignments expand as assignments do, so a leading ~ is the home folder.
                options = [plain for word in words[1:] if (plain := word.plain() or "").startswith("-")]
                if builtin != "export" and any("n" in option for option in options):
                    raise GuardError(f"{builtin} -n declares a name reference, which the guard does not follow")
                exports = builtin == "export" or any(re.fullmatch(r"-\w*x\w*", option) for option in options)
                functions = any(re.fullmatch(r"-\w*f\w*", option) for option in options)
                for word in words[1:]:
                    assignment, before = read_assignment(word), dict(state.variables)
                    if assignment:
                        self._set(*assignment, state)
                    name = assignment[0] if assignment else self._declared(word, builtin, state)
                    if not NAME.fullmatch(name):  # An option.
                        continue
                    if state.locals is not None and builtin in ("local", "declare", "typeset"):
                        if not any("g" in option for option in options):
                            state.locals.setdefault(name, (before[name],) if name in before else ())
                        elif name in state.locals:  # It sets the one that the function's own hides.
                            state.locals[name], state.variables[name] = (state.variables[name],), before.get(name)
                    if exports:
                        state.exported.add(f"function {name}" if functions else name)
        elif (command.dialect == "pwsh" and len(words) >= 2 and words[1].plain() == "="
              and len(words[0].parts) == 1 and words[0].parts[0][0] == "var"):
            values = self.values(words[2], state, "pwsh") if len(words) == 3 else None
            self.assign(words[0].parts[0][1], [item.text for item in values] if values else None, state, "pwsh")
            return None
        redirects = [(operator, self.values(target, state, command.dialect)) for operator, target in command.redirects]
        argv: list[list[Value] | None] = []
        heads: list[str | None] = []
        listed: set[int] = set()
        for word in words:
            items = self._handed(word, state, command.dialect) if argv else None  # An argument, not the name.
            fields = [items] if items else self.fields(word, state, command.dialect)
            head = self._head(word, state, command.dialect) if None in fields else None
            if word.listed and fields:
                listed.add(len(argv))
            argv.extend(fields)
            heads.extend(head if values is None else None for values in fields)
        # The kernel finds a POSIX command's paths from the physical folder, while PowerShell's own commands and
        # Windows fold `..` against the folder's name first, so past a link their relative paths are unknown.
        cwd = state.cwd if state.pwd == (state.cwd,) or command.dialect == "posix" and not self.nt else None
        return Shell(argv, redirects, cwd, command.dialect, feed,
                     self.values(command.stdin, state, command.dialect) if command.stdin else None,
                     environment=frozenset(prefixed | state.exported), heads=tuple(heads),
                     tail=_tail(words[0]) if argv and argv[0] is None else None, prefixed=frozenset(prefixed),
                     listed=frozenset(listed), pwd=state.place[1])

    def _declared(self, word: Word, builtin: str, state: State) -> str:
        """The name a declaration's word other than a plain assignment gives. A quoted or expanded NAME=value
        assigns its text, and local, declare or typeset NAME leaves NAME unknown: unset, in a function."""
        found = self.values(word, state, "posix")
        if found is None or len(found) != 1:
            raise GuardError(f"{builtin} names a variable only the shell knows")
        name, equals, value = found[0].text.partition("=")
        if equals and NAME.fullmatch(base := name.removesuffix("+")):
            state.variables[base] = None if name.endswith("+") else [value]
            self._inherited(base, state)
            return base
        if builtin in ("local", "declare", "typeset") and NAME.fullmatch(name):
            state.variables[name] = None
        return name

    def _head(self, word: Word, state: State, dialect: str) -> str | None:
        """The text an unknown word surely starts with while it stays one word: the value of its text before the
        first expansion."""
        if word.splits:
            return None
        values = self.values(Word(list(takewhile(lambda part: part[0] in ("lit", "raw"), word.parts))), state, dialect)
        return values[0].text if values and len(values) == 1 and values[0].pattern is None else None

    def _set(self, name: str, value: Word | None, state: State) -> None:
        """A POSIX assignment; `NAME+=…` leaves the value unknown."""
        values = self.values(value, state, "posix") if value is not None else None
        state.variables[name] = [item.text for item in values] if values else None
        self._inherited(name, state)

    def _inherited(self, name: str, state: State) -> None:
        """A variable the shell got from its environment stays exported when it is set, so later commands get it."""
        if (name.upper() if self.nt else name) in self.env:
            state.exported.add(name)

    def values(self, word: Word, state: State, dialect: str) -> list[Value] | None:
        """The values a word can take, or None when any part is unknown."""
        found = self._expanded(word, state, dialect, split=False)
        return None if found is None else [Value(text, pattern if wild else None, span=word.span)
                                           for text, pattern, wild in found]

    def fields(self, word: Word, state: State, dialect: str) -> list[list[Value] | None]:
        """The arguments a word makes. An unquoted expansion splits at blanks, and one that comes to nothing
        leaves no argument; a word that would split differently for different values is one unknown argument."""
        if dialect != "posix" or not any(kind in ("uvar", "usub") for kind, _ in word.parts):
            return [self.values(word, state, dialect)]
        found = self._expanded(word, state, dialect, split=True)
        if found is None:
            return [None]
        quoted = any(kind == "lit" for kind, _ in word.parts)
        if not any("\0" in text for text, _, _ in found):
            if not quoted and all(text == "" for text, _, _ in found):
                return []  # It comes to nothing, so it makes no argument.
            return [[Value(text, pattern if wild else None, span=word.span) for text, pattern, wild in found]]
        if len(found) > 1:
            return [None]
        text, pattern, _ = found[0]
        fields: list[list[Value] | None] = [
            [Value(piece, piece_pattern if piece_pattern != glob.escape(piece) else None)]
            for piece, piece_pattern in zip(text.split("\0"), pattern.split("\0"), strict=True) if piece]
        return fields or ([[Value("")]] if quoted else [])

    def _expanded(self, word: Word, state: State, dialect: str, *, split: bool) -> list[tuple[str, str, bool]] | None:
        """(text, glob pattern, holds an unquoted wildcard) for each value of a word, braces expanded first across
        its parts; None when any part is unknown. With `split`, a NUL marks each run of blanks in an unquoted
        expansion, where the shell splits the word."""
        found: list[tuple[str, str, bool]] = []
        for parts in brace_words(word.parts) if dialect == "posix" else [word.parts]:
            results = [("", "", False)]
            for index, (kind, value) in enumerate(parts):
                if kind == "lit":
                    pieces = [(value, glob.escape(value), False)]
                elif kind == "raw":
                    pieces = self._raw(value, index == 0, state, dialect)
                elif kind in ("var", "uvar", "sub", "usub"):
                    texts = (self.variable(value, state, dialect) if kind in ("var", "uvar")
                             else self._substitution(value, state))
                    expanded = [] if texts is None else [
                        (text, glob.escape(text), False) if kind in ("var", "sub") else self._unquoted(text, state, split)
                        for text in texts]
                    pieces = [piece for piece in expanded if piece is not None]
                    pieces = None if texts is None or len(pieces) < len(expanded) else pieces
                elif kind == "dyn" and dialect == "posix" and (match := _FALLBACK.fullmatch(value)):
                    texts = self._fallback(match[1], bool(match[2]), match[3], state)
                    pieces = None if texts is None else [(text, glob.escape(text), False) for text in texts]
                else:
                    pieces = None
                if pieces is None:
                    return None
                results = [(text + piece, pattern + piece_pattern, wild or piece_wild)
                           for text, pattern, wild in results for piece, piece_pattern, piece_wild in pieces]
                if len(results) > CANDIDATES:
                    return None
            found.extend((text, bash_brackets(pattern), wild) if dialect == "posix" else (text, pattern, wild)
                         for text, pattern, wild in results)
            if len(found) > CANDIDATES:
                return None
        return found

    @staticmethod
    def _unquoted(text: str, state: State, split: bool) -> tuple[str, str, bool] | None:
        """An unquoted expansion's value, whose wildcards glob. With `split`, a NUL marks each run of blanks, and
        a field separator the call sets leaves it unknown."""
        if split:
            if state.variables.get("IFS", [" \t\n"]) != [" \t\n"]:
                return None
            text = re.sub(r"[ \t\n]+", "\0", text)
        return text, text, wild(text)

    def _raw(self, text: str, first: bool, state: State, dialect: str) -> list[tuple[str, str, bool]] | None:
        if self.nt and "%" in text:
            found = {name: self._cmd_variable(name, state) for name in re.findall(r"%([A-Za-z_][\w()]*)%", text)}
            if None in found.values():
                return None
            text = re.sub(r"%([A-Za-z_][\w()]*)%", lambda match: found[match[1]] or "", text)
        heads: list[str] | None = [""]
        if first and dialect in ("posix", "pwsh") and text.startswith("~"):
            if re.match(r"~(?:$|/)" if not self.nt else r"~(?:$|[/\\])", text):
                home = self._home(state)
                heads, text = None if home is None else [self._posix(home) if dialect == "posix" else home], text[1:]
            elif dialect == "posix" and re.match(r"~\+(?:$|/)", text):
                heads, text = self.variable("PWD", state, "posix"), text[2:]
            elif dialect == "posix":
                return None  # ~user and ~- name folders the guard cannot know.
        if not heads:
            return None
        return [(head + text, glob.escape(head) + text, wild(text)) for head in heads]

    def variable(self, name: str, state: State, dialect: str) -> list[str] | None:
        return self._plain(self._variable(name, state, dialect))

    def _variable(self, name: str, state: State, dialect: str) -> list[str] | None:
        if dialect == "pwsh":
            lowered = name.lower()
            if lowered.startswith("env:"):
                if lowered in state.variables:
                    return state.variables[lowered]
                found = None if state.opaque else self.env.get(name[4:].upper() if self.nt else name[4:])
                return None if found is None else [found]
            key = "pwsh:" + lowered.split(":", 1)[-1]
            if key in state.variables:
                return state.variables[key]
            return {"pwsh:home": [self.home] if self.home else None,
                    "pwsh:pwd": list(state.place[1]) or None}.get(key)
        if name in state.variables:
            return state.variables[name]
        if name == "PWD":
            return [self._posix(path) for path in state.place[1]] or None
        found = None if state.opaque else self.env.get(name.upper() if self.nt else name)
        if found is None and name == "HOME" and self.nt:
            found = self._home(state)  # Git Bash sets it where Windows does not.
        return None if found is None else [self._posix(found) if name in ("HOME", *TEMP_VARIABLES) else found]

    def _posix(self, path: str) -> str:
        """A folder as a POSIX shell on Windows names it, so that a script it is written into reads no escapes in it."""
        return path.replace("\\", "/") if self.nt else path

    def _fallback(self, name: str, empty: bool, text: str, state: State) -> list[str] | None:
        """What `${NAME-text}` gives: NAME's value, or the text when it has none and, with `empty`, when that is
        empty. Only a temp folder's variable surely has none where the hook gets none."""
        unset = name in TEMP_VARIABLES and name not in state.variables and name not in self.env and not state.opaque
        found = [text] if unset else self.variable(name, state, "posix")
        values = None if found is None else [value or text if empty else value for value in found]
        return values if values and all(value and not re.search(r"\s", value) and not wild(value) for value in values) else None

    def _cmd_variable(self, name: str, state: State) -> str | None:
        """A `%NAME%` value: as the shell that started cmd exported it, or from the environment, since cmd expands
        a line before its own `set` runs."""
        if (key := "env:" + name.lower()) in state.variables:
            found = state.variables[key]
            return found[0] if found and len(found) == 1 else None
        return None if state.opaque else self.env.get(name.upper())

    def _home(self, state: State) -> str | None:
        """The folder `~` names: HOME as the command set it, or as the guard found it."""
        if "HOME" in state.variables:
            found = self._plain(state.variables["HOME"])
            return found[0] if found and len(found) == 1 else None
        return None if state.opaque else self.home

    def _exported(self, name: str, state: State) -> list[str] | None:
        """The value a shell passes on for a variable it exports: as it set it, in whichever dialect, or as it got
        it."""
        wanted = {name.lower(), "env:" + name.lower()} if self.nt else {name, "env:" + name.lower()}
        found = [self._plain(value) for key, value in state.variables.items()
                 if (key.lower() if self.nt else key) in wanted]
        if found:
            return found[0] if all(value == found[0] for value in found) else None
        value = None if state.opaque else self.env.get(name.upper() if self.nt else name)
        return None if value is None else [value]

    @staticmethod
    def assign(name: str, values: list[str] | None, state: State, dialect: str) -> None:
        if dialect == "pwsh":
            lowered = name.lower()
            if lowered.startswith("env:"):
                state.exported.add(name[4:])
            name = lowered if lowered.startswith("env:") else "pwsh:" + lowered.split(":", 1)[-1]
        state.variables[name] = values

    def _substitution(self, script: list, state: State) -> list[str] | None:
        """`$(pwd)` gives each name the shell may give its folder; `$(git rev-parse --show-toplevel)` the project
        root, when Git finds it from the current folder and the command exports no variable that moves Git; `$(mktemp)`
        a new path; and `$(cat <<'EOF' … EOF)` gives a here-document or here-string that expands nothing, trailing
        newlines cut. Other output is unknown."""
        if len(script) == 1 and len(script[0]) == 1 and isinstance(script[0][0], Command):
            command = script[0][0]
            words = [word.plain() for word in command.words]
            if len(words) == 1 and words[0] and named_program(words[0]) in ("pwd", "get-location", "gl"):
                return [self._posix(path) for path in state.place[1]] or None
            if (words == ["git", "rev-parse", "--show-toplevel"] and not command.redirects and not command.stdin
                    and state.cwd and not state.opaque
                    and not any(name == "*" or GIT_ENVIRONMENT.fullmatch(name) for name in state.exported)
                    and (top := self.toplevel(state.cwd)) and self.key(top) == self.key(self.target)):
                return [self.target]  # A nested repository or submodule stays unknown.
            if words[:1] == ["mktemp"]:
                return self._fresh(command.words[1:], state)
            stdin = command.stdin.parts if command.stdin else []
            if (words == ["cat"] and not command.redirects and not command.stdin_expands and len(stdin) == 1
                    and stdin[0][0] == "lit"):
                return [stdin[0][1].rstrip("\n")]
        return None

    def toplevel(self, cwd: str) -> str | None:
        """The top of the Git work tree holding `cwd`, as Git reports it; None when the reader runs no Git."""
        return None

    def _fresh(self, words: list[Word], state: State) -> list[str] | None:
        """What mktemp prints: a new path in the temp folder, or the template it is given, with the X's it replaces.
        It prints nothing where that folder is missing, which `rm -rf "$T"/*` takes for the root."""
        while words and re.fullmatch(r"-[dq]+|--directory|--quiet", words[0].plain() or ""):
            words = words[1:]
        if not words and not state.opaque and "TMPDIR" not in state.variables and self.temps():
            made = self.path.join(self.temps()[0], "tmp.XXXXXXXXXX")
        else:
            found = self.values(words[0], state, "posix") if len(words) == 1 else None
            made = found[0].text if found and len(found) == 1 and re.search(r"(?<!^)XXX[^/]*$", found[0].text) else None
        placed = made and self.resolve(made, state.cwd)
        return [made] if made and placed and os.path.isdir(self.path.dirname(placed)) else None

    def _sentinel(self, feed: Shell) -> str:
        """The value of a variable a loop or `sh -c` sets to each file `feed` lists in turn. No shell value holds a
        NUL, and every reader of variables but `_handed` takes it as unknown."""
        text = next((text for text, shell in self._fed.items() if shell is feed), f"\0{len(self._fed)}\0")
        self._fed[text] = feed
        return text

    def _plain(self, found: list[str] | None) -> list[str] | None:
        """A variable's values; None while it stands for the files a lister finds."""
        return None if found is None or any(text in self._fed for text in found) else found

    def _handed(self, word: Word, state: State, dialect: str) -> list[Value] | None:
        """The files a lister finds, for a word that is all of its output: a whole `$(find …)`, backquoted find or
        PowerShell `(Get-ChildItem …)`, or a variable a loop or `sh -c` sets to each of them in turn, or such an
        item's FullName or PSPath. None for any other word."""
        parts = word.parts
        if len(parts) == 1 and parts[0][0] in ("sub", "usub"):
            script = parts[0][1]
            if len(script) == 1 and len(script[0]) == 1 and isinstance(script[0][0], Command):
                shell = self.expand(script[0][0], state.copy(), None)
                if shell is not None and self.lister(shell):
                    return [Value("{}", feed=shell)]
            return None
        key = None
        if dialect == "posix" and len(parts) == 1 and parts[0][0] in ("var", "uvar"):
            key = parts[0][1]
        elif dialect == "posix" and len(parts) == 1 and parts[0][0] == "dyn":
            key = (match[1] or match[2]) if (match := _PARAMETER.fullmatch(parts[0][1])) else None
        elif dialect == "pwsh" and parts and parts[0][0] == "var" and (
                len(parts) == 1 or (len(parts) == 2 and parts[1][0] == "raw" and _ITEM_PATH.fullmatch(parts[1][1]))):
            lowered = parts[0][1].lower()
            key = None if lowered.startswith("env:") else "pwsh:" + lowered.split(":", 1)[-1]
        found = state.variables.get(key) if key else None
        return [Value("{}", feed=self._fed[found[0]])] if found and len(found) == 1 and found[0] in self._fed else None

    def _each_item(self, command: Command, feed: Shell | None, state: State) -> dict[str, list[str]]:
        """The variables a PowerShell command's script blocks see set to each file a lister finds: ForEach-Object's
        `$_` and `$PSItem` after a lister, and the variable of `foreach ($NAME in …)` over a lister."""
        name = (command.words[0].plain() or "").lower() if command.dialect == "pwsh" and command.words else ""
        if name not in _FOREACH:
            return {}
        if (source := self.items_source(feed)) is not None:
            return dict.fromkeys(("pwsh:_", "pwsh:psitem"), [self._sentinel(source)]) if self.lister(source) else {}
        header = command.words[1].parts if name == "foreach" and len(command.words) == 3 else []
        script = header[0][1] if len(header) == 1 and header[0][0] == "sub" else []
        words = script[0][0].words if len(script) == 1 and len(script[0]) == 1 and isinstance(
            script[0][0], Command) else []
        if (len(words) < 3 or (words[1].plain() or "").lower() != "in" or len(words[0].parts) != 1
                or words[0].parts[0][0] != "var" or ":" in words[0].parts[0][1]):
            return {}
        listed = self._handed(words[2], state, "pwsh") if len(words) == 3 else None
        shell = listed[0].feed if listed else self.expand(Command(words[2:], [], "pwsh"), state.copy(), None)
        if shell is None or not self.lister(shell):
            return {}
        return {"pwsh:" + words[0].parts[0][1].lower(): [self._sentinel(shell)]}
