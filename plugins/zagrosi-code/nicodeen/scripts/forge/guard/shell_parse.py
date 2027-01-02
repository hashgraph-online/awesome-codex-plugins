"""Read shell text into pipelines of commands: `parse`, for any dialect, and POSIX syntax as bash, zsh and dash have it."""

from __future__ import annotations

import re
from typing import Any

from .shell_globs import wild
from .shell_words import (CASE_ENDS, NAME, NESTING_LIMIT, Command, Group, GuardError, ParseError, Parser, Pipeline,
                          Word, merged_parts)

_ARRAY = re.compile(r"[A-Za-z_]\w*\+?=")  # What `(` makes an array's assignment, as in `NAME=(…)`.
_SCOPE_WORDS = frozenset({"if", "then", "elif", "else", "fi", "while", "until", "do", "done", "{", "}"})

_ANSI_C = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "v": "\v",
           "\\": "\\", "'": "'", '"': '"', "?": "?"}  # The escapes bash and zsh both read in `$'…'`.
_ANSI_C_CODE = re.compile(r"x([0-9A-Fa-f]{1,2})|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|([0-7]{1,3})")
_REPARSES = 32  # How often `parse` reads the text again after a line it cannot read.
_SPECIAL = {"posix": "$'\"`\\", "pwsh": "$'\"`@", "cmd": "%\"^!"}  # Characters that quote or expand.


def _ansi_c(text: str, start: int) -> tuple[str, int]:
    """The value of `$'…'` from just inside the quote, and the index after it. Bash and zsh read `\\x`, `\\u`, `\\U`
    and octal codes of ASCII characters alike, octal ones cut to a byte. A backslash before another character bash
    keeps and zsh drops, reading `\\C-` and `\\M-` itself; shells read a code past ASCII by version and locale; and
    bash cuts the quote at a NUL that zsh keeps; so a quote holding any of them is a GuardError."""
    value, index = [], start
    while index < len(text):
        char = text[index]
        if char == "'":
            if "\0" in (found := "".join(value)):
                raise GuardError("a $'…' quote makes a NUL character, where bash and zsh cut the word apart")
            return found, index + 1
        if char == "\\" and index + 1 < len(text):
            if (following := text[index + 1]) in _ANSI_C:
                value.append(_ANSI_C[following])
                index += 2
                continue
            if not (match := _ANSI_C_CODE.match(text, index + 1)):
                raise GuardError(f"a $'…' quote holds \\{following}, which bash and zsh read differently")
            code = int(match[4], 8) & 0xFF if match[4] else int(match[1] or match[2] or match[3], 16)
            if code > 0x7F:
                raise GuardError(f"a $'…' quote holds \\{match[0]}, a code past ASCII, which shells read by version "
                                 "and locale")
            value.append(chr(code))
            index = match.end()
            continue
        value.append(char)
        index += 1
    raise ParseError("open $' quote")


class PosixParser(Parser):
    """POSIX shell syntax, as bash, zsh and dash read it."""
    dialect = "posix"
    BREAK = frozenset(" \t\n;&|()<>")
    SKIPPED = frozenset({"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "time",
                         "function", "coproc"})
    REDIRECT = re.compile(r"(?:\d+|&)?(?:<<<|<<-|<<|<>|<&|>>!|>>|>&|>\||>!|>|<)")  # zsh's >! and >>! clobber.
    OPERATORS = ("&&", "||", ";;&", ";;", ";&", "|&", ";", "&", "|")
    # A compound command after `coproc`, perhaps after the name bash then gives the coprocess.
    COPROCESS = re.compile(r"[ \t]*(?:\w+[ \t]*)?"
                           r"(?:\(|(?:\{|\[\[)(?=\s)|(?:if|while|until|for|case|select)(?![^\s;&|()<>]))")

    def __init__(self, text: str, depth: int, spans: bool = False, start: int = 0, ansi_c: bool = True):
        super().__init__(text, depth, spans, start, ansi_c)
        self.heredocs: list[tuple[Command, str, bool, bool]] = []

    def parse(self, closer: str | None = None) -> list:
        text = self.text
        pipelines: list = []
        pipeline: list = []
        command = Command([], [], self.dialect)
        cases, patterns, skipped = 0, False, ""  # Open `case`s, a case pattern being read, the keyword just skipped.
        keywords: list[str] = []  # Compound keywords read since the last pipeline.
        negated = coprocess = False  # A `!` or `coproc` starts the pipeline.

        def end_command() -> None:
            nonlocal command
            if command.words or command.redirects or command.stdin is not None or command.nested:
                pipeline.append(command)
            command = Command([], [], self.dialect)

        def end_pipeline(operator: str | None = None) -> None:
            nonlocal pipeline, negated, coprocess
            end_command()
            if pipeline:
                pipelines.append(Pipeline(pipeline, operator, keywords, negated=negated, coprocess=coprocess))
                keywords.clear()
            pipeline, negated, coprocess = [], False, False

        def finish() -> list:
            end_pipeline()
            if keywords:  # Keywords after the last command, such as a closing `done`, still close their scope.
                pipelines.append(Pipeline((), None, keywords))
            return pipelines

        while True:
            while self.pos < len(text) and (text[self.pos] in " \t" or text.startswith("\\\n", self.pos)):
                self.pos += 2 if text[self.pos] == "\\" else 1
            if self.pos >= len(text):
                if closer:
                    raise ParseError(f"no closing {closer}")
                return finish()
            char = text[self.pos]
            if char == ")" and patterns:
                self.pos += 1  # A case pattern ends; its words were no command, but their substitutions run.
                command, patterns = Command([], [], self.dialect, nested=list(command.scripts())), False
                keywords.append(")")
                continue
            if closer and char == closer:
                self.pos += 1
                return finish()
            if char == "#":
                newline = text.find("\n", self.pos)
                self.pos = len(text) if newline < 0 else newline
                continue
            if char == "\n":
                self.pos += 1
                end_pipeline()
                self._heredoc_bodies()
                if closer is None:
                    self.complete = (list(pipelines), self.pos)
                continue
            if text.startswith(("<(", ">("), self.pos):
                self.pos += 2
                command.words.append(Word([("block", self._nested(")"))]))
                continue
            if match := self.REDIRECT.match(text, self.pos):
                self.pos = match.end()
                self._redirect(command, match.group().lstrip("0123456789"))
                continue
            if operator := next((op for op in self.OPERATORS if text.startswith(op, self.pos)), None):
                self.pos += len(operator)
                if operator in ("|", "|&"):
                    end_command()
                    continue
                end_pipeline(operator if operator in ("&&", "||", "&") else None)
                if cases > 0 and operator in CASE_ENDS:  # A case branch ends; the next pattern follows.
                    patterns = True
                    keywords.append(operator)
                continue
            if char == "(":
                self.pos += 1
                if command.words or skipped == "name":  # `name()` or `function name()` declares a function.
                    while self.pos < len(text) and text[self.pos] in " \t":
                        self.pos += 1
                    if not text.startswith(")", self.pos):
                        raise ParseError("unexpected (")
                    self.pos += 1
                    if command.words:
                        name = command.words[0].plain() if len(command.words) == 1 else None
                        keywords.append(f"function {name or ''}")
                    command, skipped = Command([], [], self.dialect), ""
                    continue
                pipeline.append(Group(self._nested(")")))
                continue
            if char == ")":
                raise ParseError("unbalanced )")
            word = self._word()
            plain = word.plain()
            if not command.words and not command.redirects:
                if skipped == "function":  # `function name`: the name is no command.
                    keywords.append(f"function {plain or ''}")
                    skipped = "name"
                    continue
                if plain in self.SKIPPED or (skipped == "time" and plain == "-p"):
                    skipped = plain or ""
                    negated ^= plain == "!"
                    if plain == "coproc":
                        if self.COPROCESS.match(text, self.pos):  # Its body would run beside the shell.
                            raise GuardError("coproc runs a compound command, which the guard does not follow")
                        coprocess = True
                    if plain in _SCOPE_WORDS:
                        keywords.append(plain)
                    continue
            skipped = ""
            if not command.words and plain in ("case", "esac"):
                cases += 1 if plain == "case" else -1
                patterns = False
                keywords.append(plain)
            elif plain == "in" and len(command.words) == 2 and command.words[0].plain() == "case":
                patterns = True  # Patterns follow `case WORD in`, each ending at `)`.
            command.words.append(word)

    def _arithmetic(self, index: int) -> int | None:
        """The index after `((…))` at `index` when bash reads it as arithmetic: the parenthesis closing the inner
        one comes right before the one closing the outer. Otherwise it is a subshell inside parentheses."""
        if not self.text.startswith("((", index):
            return None
        inner, end = self._match(index + 1, "(", ")"), self._match(index, "(", ")")
        return end + 1 if end == inner + 1 else None

    def _redirect(self, command: Command, operator: str) -> None:
        while self.pos < len(self.text) and self.text[self.pos] in " \t":
            self.pos += 1
        if self.text.startswith(("<(", ">("), self.pos):  # A process substitution: the file is its pipe.
            self.pos += 2
            command.nested.append(self._nested(")"))
            return
        target = self._word()
        if not target.parts:
            raise ParseError(f"{operator} has no target")
        if operator in ("<<", "<<-"):
            delimiter = target.plain()
            if not delimiter:
                raise ParseError("a here-document needs a plain delimiter")
            expands = all(kind == "raw" for kind, _ in target.parts)  # A quoted delimiter keeps the body literal.
            self.heredocs.append((command, delimiter, operator == "<<-", expands))
        elif operator == "<<<":
            command.stdin = target
        elif not (operator in ("<&", ">&") and re.fullmatch(r"\d*-?", target.plain() or "x")):
            command.redirects.append((operator, target))  # Duplicating a descriptor names no file.

    def _heredoc_bodies(self) -> None:
        text = self.text
        for command, delimiter, strip_tabs, expands in self.heredocs:
            lines = []
            while self.pos < len(text):
                end = text.find("\n", self.pos)
                line = text[self.pos:] if end < 0 else text[self.pos:end]
                self.pos = len(text) if end < 0 else end + 1
                if strip_tabs:
                    line = line.lstrip("\t")
                if line == delimiter:
                    break
                lines.append(line)
            body = "\n".join(lines) + "\n"
            command.stdin = Word([("lit", body)])
            command.stdin_expands = expands and any(char in body for char in "$`\\")
            if expands:  # The shell expands the body, running its command substitutions whoever reads it.
                parts: list[tuple[str, Any]] = []
                PosixParser(body, self.depth, ansi_c=self.ansi_c)._double(parts, heredoc=True)
                command.nested.extend(Word(parts).scripts())
        self.heredocs = []

    def _read_word(self) -> Word:
        """One word; it splits when an expansion outside double quotes, a wildcard or braces may make several."""
        text, parts, splits = self.text, [], False
        while self.pos < len(text):
            char = text[self.pos]
            if char == "(" and len(parts) == 1 and parts[0][0] == "raw" and _ARRAY.fullmatch(parts[0][1]):
                self.pos += 1
                parts.append(("block", self._nested(")")))  # Its words may be a command that `"${NAME[@]}"` runs.
                break
            if char in self.BREAK:
                break
            if char == "\\":
                if self.pos + 1 < len(text) and text[self.pos + 1] != "\n":
                    parts.append(("lit", text[self.pos + 1]))
                self.pos += 2
            elif char == "'":
                end = text.find("'", self.pos + 1)
                if end < 0:
                    raise ParseError("open ' quote")
                parts.append(("lit", text[self.pos + 1:end]))
                self.pos = end + 1
            elif char == '"':
                self.pos += 1
                self._double(parts)
            elif char == "$":
                count = len(parts)
                self._dollar(parts, quoted=False)
                splits = splits or any(kind != "lit" for kind, _ in parts[count:])
            elif char == "`":
                parts.append(("usub", self._backtick()))
                splits = True
            else:
                start = self.pos
                while self.pos < len(text) and text[self.pos] not in self.BREAK and text[self.pos] not in "\\'\"$`":
                    self.pos += 1
                parts.append(("raw", text[start:self.pos]))
                splits = splits or wild(parts[-1][1]) or "{" in parts[-1][1]
        return Word(merged_parts(parts), splits=splits)

    def _double(self, parts: list[tuple[str, Any]], *, heredoc: bool = False) -> None:
        """A double-quoted string from just inside the quote; with `heredoc`, a whole here-document body, where
        quotes are plain text."""
        text = self.text
        escapes, stops = ('$`\\\n', '\\$`') if heredoc else ('$`"\\\n', '"\\$`')
        while True:
            if self.pos >= len(text):
                if heredoc:
                    return
                raise ParseError('open " quote')
            char = text[self.pos]
            if char == '"' and not heredoc:
                self.pos += 1
                return
            if char == "\\" and self.pos + 1 < len(text) and text[self.pos + 1] in escapes:
                if text[self.pos + 1] != "\n":
                    parts.append(("lit", text[self.pos + 1]))
                self.pos += 2
            elif char == "$":
                self._dollar(parts, quoted=True)
            elif char == "`":
                parts.append(("sub", self._backtick()))
            else:
                start = self.pos
                self.pos += 1
                while self.pos < len(text) and text[self.pos] not in stops:
                    self.pos += 1
                parts.append(("lit", text[start:self.pos]))

    def _inner(self, inner: str) -> list[tuple[str, Any]]:
        """The command substitutions inside a `${…}` or `$((…))`, which run however the rest expands."""
        parts: list[tuple[str, Any]] = []
        PosixParser(inner, self.depth, ansi_c=self.ansi_c)._double(parts, heredoc=True)
        return [("block", value) for kind, value in parts if kind in ("sub", "block")]

    def _dollar(self, parts: list[tuple[str, Any]], *, quoted: bool) -> None:
        text, start = self.text, self.pos
        after = start + 1
        if end := self._arithmetic(after):
            parts.append(("dyn", text[start:end]))
            parts.extend(self._inner(text[after + 2:end - 2]))
            self.pos = end
        elif text.startswith("(", after):
            self.pos = after + 1
            parts.append(("sub" if quoted else "usub", self._nested(")")))
        elif text.startswith("{", after):
            end = self._match(after, "{", "}")
            inner = text[after + 1:end]
            if NAME.fullmatch(inner):
                parts.append(("var" if quoted else "uvar", inner))
            else:
                parts.append(("dyn", text[start:end + 1]))
                parts.extend(self._inner(inner))
            self.pos = end + 1
        elif not quoted and text.startswith("'", after):
            if not self.ansi_c:
                raise GuardError("a sh script holds a $'…' quote, which dash, a sh without them, reads as $ and a "
                                 "plain quote")
            value, self.pos = _ansi_c(text, after + 1)
            parts.append(("lit", value))
        elif not quoted and text.startswith('"', after):
            raise GuardError('a $"…" quote reads as its translation in bash, which expands what the locale\'s '
                             "message catalog holds, and as $ and a quote in zsh and dash")
        elif match := NAME.match(text, after):
            parts.append(("var" if quoted else "uvar", match.group()))
            self.pos = match.end()
        elif after < len(text) and text[after] in "@*#?$!-0123456789":
            parts.append(("dyn", text[start:after + 1]))
            self.pos = after + 1
        else:
            parts.append(("lit", "$"))
            self.pos = after

    def _backtick(self) -> list:
        text, index, chars = self.text, self.pos + 1, []
        while index < len(text) and text[index] != "`":
            if text[index] == "\\" and index + 1 < len(text) and text[index + 1] in "`\\$":
                index += 1
            chars.append(text[index])
            index += 1
        if index >= len(text):
            raise ParseError("open ` quote")
        self.pos = index + 1
        return parse("".join(chars), self.dialect, self.depth + 1, ansi_c=self.ansi_c)


def _parser(dialect: str) -> type[Parser]:
    """A dialect's parser. Those for Windows load when a call needs one."""
    if dialect == "posix":
        return PosixParser
    from .shell_windows import CmdParser, PwshParser

    return PwshParser if dialect == "pwsh" else CmdParser


def parse(text: str, dialect: str, depth: int, *, spans: bool = False, ansi_c: bool = True) -> list:
    """Pipelines of commands; with `spans`, each word records where it stands in `text`. From the first line no
    parser reads, the text is also split on blanks and operators, where a word holding a quote or an expansion
    stays unknown, and the lines after each line it cannot read are parsed again, so a quoted script there counts."""
    if depth > NESTING_LIMIT:
        raise GuardError(f"commands nest deeper than {NESTING_LIMIT} levels")
    found: list = []
    start = 0
    for attempt in range(_REPARSES):
        parser = _parser(dialect)(text, depth, spans, start, ansi_c)
        try:
            return found + parser.parse()
        except ParseError:
            pipelines, end = parser.complete  # The whole lines before the one it cannot read stand as parsed.
            found += pipelines + (_fallback(text[end:], dialect) if attempt == 0 else [])
            start = text.find("\n", end) + 1
            if not start:
                break
    return found


def _fallback(text: str, dialect: str) -> list:
    """Text no parser reads, split on blanks and operators: a word holding a quote or an expansion stays unknown,
    POSIX keywords that open or close a block are skipped, and `<`, `>` and `>>` read as redirections."""
    pipelines = []
    for segment in re.split(r"[;&|()\n`]+", text):
        command, operator = Command([], [], dialect), ""
        for item in segment.split():
            if match := PosixParser.REDIRECT.match(item):
                operator, item = match.group().lstrip("0123456789"), item[match.end():]
                if not item:
                    continue
            word = Word([("dyn" if any(char in _SPECIAL[dialect] for char in item) else "raw", item)])
            if operator:
                if operator not in ("<<", "<<-", "<<<") and not (
                        operator in ("<&", ">&") and re.fullmatch(r"\d*-?", item)):
                    command.redirects.append((operator, word))
                operator = ""
            elif command.words or dialect != "posix" or item not in PosixParser.SKIPPED:
                command.words.append(word)
        if command.words or command.redirects:
            pipelines.append(Pipeline([command], certain=False))
    return pipelines
