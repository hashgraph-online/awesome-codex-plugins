"""Read PowerShell and cmd.exe syntax into words and pipelines."""

from __future__ import annotations

import re
from typing import Any, ClassVar

from .shell_words import Command, GuardError, ParseError, Parser, Pipeline, Word, merged_parts

_CMD_TESTS = frozenset({"exist", "defined", "errorlevel", "cmdextversion"})  # `if` tests that take one value.
_CMD_COMPARES = frozenset({"==", "equ", "neq", "lss", "leq", "gtr", "geq"})


class PwshParser(Parser):
    """PowerShell syntax, far enough to find commands, parameters and nested script blocks."""
    dialect = "pwsh"
    BREAK = frozenset(" \t\r\n;|&(){},<>")
    REDIRECT = re.compile(r"(?:[1-6*])?>>?(?:&[12])?|<")
    ESCAPES: ClassVar[dict[str, str]] = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "a": "\a", "b": "\b",
                                         "f": "\f", "v": "\v"}
    CODE = re.compile(r"u\{[0-9A-Fa-f]{1,6}\}")  # PowerShell 7's code point.

    def _escaped(self) -> str:
        """The character the backtick at `self.pos` makes, moving past it: one of ESCAPES or the next character
        itself. Windows PowerShell reads `e and `u{…} as letters and PowerShell 7 as an escape and a code point,
        and programs cut an argument at a NUL, so any of them is a GuardError."""
        text, following = self.text, self.text[self.pos + 1]
        if (match := self.CODE.match(text, self.pos + 1)) or following == "e":
            raise GuardError(f"a PowerShell escape `{match[0] if match else following} reads one way in Windows "
                             "PowerShell and another in PowerShell 7")
        char, self.pos = self.ESCAPES.get(following, following), self.pos + 2
        if char == "\0":
            raise GuardError("a PowerShell escape makes a NUL character, where programs cut an argument")
        return char

    def parse(self, closer: str | None = None) -> list:
        text = self.text
        pipelines: list = []
        pipeline: list = []
        command = Command([], [], self.dialect)
        listed = False  # A comma came last, so the next word is one more element of the argument before it.

        def end_command() -> None:
            nonlocal command, listed
            if command.words or command.redirects:
                pipeline.append(command)
            command, listed = Command([], [], self.dialect), False

        def end_pipeline(operator: str | None = None) -> None:
            nonlocal pipeline
            end_command()
            if pipeline:
                pipelines.append(Pipeline(pipeline, operator))
            pipeline = []

        while True:
            while self.pos < len(text) and (text[self.pos] in " \t\r" or text.startswith("`\n", self.pos)):
                self.pos += 2 if text[self.pos] == "`" else 1
            if self.pos >= len(text):
                if closer:
                    raise ParseError(f"no closing {closer}")
                end_pipeline()
                return pipelines
            char = text[self.pos]
            if closer and char == closer:
                self.pos += 1
                end_pipeline()
                return pipelines
            if text.startswith("<#", self.pos):
                end = text.find("#>", self.pos + 2)
                self.pos = len(text) if end < 0 else end + 2
            elif char == "#":
                newline = text.find("\n", self.pos)
                self.pos = len(text) if newline < 0 else newline
            elif char in "\n;" or text.startswith(("&&", "||"), self.pos):
                operator = None if char in "\n;" else text[self.pos:self.pos + 2]
                self.pos += 1 if operator is None else 2
                end_pipeline(operator)
            elif char == "|":
                self.pos += 1
                end_command()
            elif char == "&":
                self.pos += 1  # The call operator before a command; after one, a background job.
                if command.words:
                    end_pipeline("&")
                else:
                    command.called = True
            elif char == ",":
                self.pos += 1
                listed = bool(command.words)
            elif match := self.REDIRECT.match(text, self.pos):
                self.pos = match.end()
                if not match.group().endswith(("&1", "&2")):
                    while self.pos < len(text) and text[self.pos] in " \t":
                        self.pos += 1
                    target = self._word()
                    if not target.parts:
                        raise ParseError(f"{match.group()} has no target")
                    command.redirects.append((match.group().lstrip("123456*"), target))
            elif char in "({":  # A parenthesis' output fills the argument; a script block is a value.
                self.pos += 1
                command.words.append(Word([("sub", self._nested(")")) if char == "(" else ("block", self._nested("}"))],
                                          listed=listed))
                listed = False
            elif char in ")}":
                raise ParseError(f"unbalanced {char}")
            elif text.startswith("--%", self.pos):
                end = text.find("\n", self.pos)
                rest = text[self.pos + 3:] if end < 0 else text[self.pos + 3:end]
                command.words.extend(Word([("lit", part)]) for part in rest.split())
                self.pos = len(text) if end < 0 else end
            else:
                word = self._word()
                word.listed, listed = listed, False
                command.words.append(word)

    def _read_word(self) -> Word:
        text, parts = self.text, []
        if text.startswith(("@'\n", "@'\r\n", '@"\n', '@"\r\n'), self.pos):
            quote = text[self.pos + 1]
            end = text.find(f"\n{quote}@", self.pos)
            if end < 0:
                raise ParseError("open here-string")
            body = text[text.index("\n", self.pos) + 1:end].removesuffix("\r")
            self.pos = end + 3
            if quote == "'":
                return Word([("lit", body)])
            PwshParser(body, self.depth)._double(parts, heredoc=True)  # A double-quoted here-string expands.
            return Word(merged_parts(parts))
        if text.startswith(("@(", "@{"), self.pos):  # An array's elements are its script's output; a hash is a value.
            self.pos += 2
            return Word([("sub", self._nested(")")) if text[self.pos - 1] == "(" else ("block", self._nested("}"))])
        if match := re.compile(r"@\w+").match(text, self.pos):
            self.pos = match.end()
            return Word([("dyn", match.group())])  # Splatting: arguments only running it knows.
        lead = self.pos if text[self.pos:self.pos + 1] in ("'", '"') else -1
        if text[self.pos:self.pos + 1] in ("–", "—", "―"):
            parts.append(("raw", "-"))  # PowerShell reads an en dash, em dash or bar as a parameter's dash.
            self.pos += 1
        while self.pos < len(text):
            char = text[self.pos]
            if char in self.BREAK:
                break
            if 0 <= lead < self.pos:
                # A word that starts with a quote ends at its closing quote, so `'a'b` is two words. A member access,
                # static member or index there, as in `'a'.Length`, `'a'::b` or `'a'[0]`, makes an expression whose
                # value only running it knows.
                if char not in ".[" and not text.startswith("::", self.pos):
                    break
                parts.append(("dyn", ""))
                lead = -1
            if char == "`":
                if self.pos + 1 < len(text) and text[self.pos + 1] != "\n":
                    parts.append(("lit", self._escaped()))
                else:
                    self.pos += 2
            elif char == "'":
                value, index = [], self.pos + 1
                while True:
                    end = text.find("'", index)
                    if end < 0:
                        raise ParseError("open ' quote")
                    value.append(text[index:end])
                    if not text.startswith("''", end):
                        break
                    value.append("'")
                    index = end + 2
                parts.append(("lit", "".join(value)))
                self.pos = end + 1
            elif char == '"':
                self.pos += 1
                self._double(parts)
            elif char == "$":
                self._dollar(parts)
            else:
                start = self.pos
                while self.pos < len(text) and text[self.pos] not in self.BREAK and text[self.pos] not in "`'\"$":
                    self.pos += 1
                parts.append(("raw", text[start:self.pos]))
        merged = merged_parts(parts)  # PowerShell never splits text at blanks, but an expansion alone may be an array.
        return Word(merged, splits=all(kind not in ("lit", "raw") for kind, _ in merged))

    def _double(self, parts: list[tuple[str, Any]], *, heredoc: bool = False) -> None:
        """A double-quoted string from just inside the quote; with `heredoc`, a whole here-string body."""
        text = self.text
        while True:
            if self.pos >= len(text):
                if heredoc:
                    return
                raise ParseError('open " quote')
            char = text[self.pos]
            if char == '"' and not heredoc:
                if text.startswith('""', self.pos):
                    parts.append(("lit", '"'))
                    self.pos += 2
                    continue
                self.pos += 1
                return
            if char == "`" and self.pos + 1 < len(text):
                parts.append(("lit", self._escaped()))
            elif char == "$":
                self._dollar(parts)
            else:
                start = self.pos
                self.pos += 1
                while self.pos < len(text) and text[self.pos] not in '"`$':
                    self.pos += 1
                parts.append(("lit", text[start:self.pos]))

    def _dollar(self, parts: list[tuple[str, Any]]) -> None:
        text, after = self.text, self.pos + 1
        if text.startswith("(", after):
            self.pos = after + 1
            parts.append(("sub", self._nested(")")))
        elif text.startswith("{", after):
            end = text.find("}", after)
            if end < 0:
                raise ParseError("open ${")
            parts.append(("var", text[after + 1:end]))
            self.pos = end + 1
        elif match := re.compile(r"(?:[A-Za-z_]\w*:)?\w+|[$?^_]").match(text, after):
            parts.append(("var", match.group()))
            self.pos = match.end()
        else:
            parts.append(("lit", "$"))
            self.pos = after


class CmdParser(Parser):
    """cmd.exe syntax, as `cmd /c` reads its command line."""
    dialect = "cmd"
    BREAK = frozenset(" \t\r\n&|<>()")
    REDIRECT = re.compile(r"\d?>>?(?:&\d)?|\d?<")

    def parse(self, closer: str | None = None) -> list:
        text = self.text
        pipelines: list = []
        pipeline: list = []
        command = Command([], [], self.dialect)
        # What an `if`, `else` or a for's `do` runs may not run: the rest of its line, from `inline` parentheses deep,
        # or the parentheses that follow it, `groups` deep.
        depth, inline, groups, pending = 0, None, [], False

        def end_command() -> None:
            nonlocal command, inline, pending
            if command.words:
                conditional = False
                while command.words:  # As in `else if exist x …` or `do if …`.
                    command.words, found = _cmd_body(command.words)
                    if not found:
                        break
                    conditional = True
                pending = conditional and not command.words
                inline = depth if conditional and command.words and inline is None else inline
            if command.words or command.redirects:
                pipeline.append(command)
            command = Command([], [], self.dialect)

        while self.pos <= len(text):
            while self.pos < len(text) and text[self.pos] in " \t\r":
                self.pos += 1
            if self.pos >= len(text) or text[self.pos] in "\n&()" or text.startswith("||", self.pos):
                operator = text[self.pos:self.pos + 2] if text.startswith(("&&", "||"), self.pos) else None
                char = text[self.pos] if self.pos < len(text) else "\n"
                self.pos += 2 if operator else 1  # A single & runs the next command after this one.
                end_command()
                if pipeline:
                    pipelines.append(Pipeline(pipeline, operator, certain=inline is None and not groups))
                pipeline = []
                if char == "(":
                    depth += 1
                    groups += [depth] if pending else []
                elif char == ")":
                    groups = [group for group in groups if group < depth]
                    inline = None if inline is not None and inline >= depth else inline
                    depth = max(depth - 1, 0)
                elif char == "\n" and inline is not None and inline >= depth:
                    inline = None
                pending = pending and char not in "()\n"
            elif text[self.pos] == "|":
                self.pos += 1
                end_command()
            elif match := self.REDIRECT.match(text, self.pos):
                self.pos = match.end()
                if not re.search(r"&\d$", match.group()):
                    while self.pos < len(text) and text[self.pos] in " \t":
                        self.pos += 1
                    command.redirects.append((match.group().lstrip("0123456789"), self._word()))
            else:
                command.words.append(self._word())
        return pipelines

    def _read_word(self) -> Word:
        text, parts, quoted = self.text, [], False
        while self.pos < len(text):
            char = text[self.pos]
            if char == '"':
                quoted = not quoted
                self.pos += 1
            elif not quoted and char in self.BREAK:
                break
            elif char == "^" and not quoted and self.pos + 1 < len(text):
                parts.append(("lit", text[self.pos + 1]))
                self.pos += 2
            elif char == "%" and (match := re.compile(r"%([A-Za-z_][\w()]*)%").match(text, self.pos)):
                parts.append(("var", match[1]))
                self.pos = match.end()
            elif char == "%" and (match := re.compile(r"%~?[\w$:]+").match(text, self.pos)):
                parts.append(("dyn", match.group()))
                self.pos = match.end()
            elif char == "!" and (match := re.compile(r"![^!\s]+!").match(text, self.pos)):
                parts.append(("dyn", match.group()))  # Delayed expansion, which `cmd /v:on` turns on.
                self.pos = match.end()
            else:
                parts.append(("lit" if quoted else "raw", char))
                self.pos += 1
        return Word(merged_parts(parts))


def _cmd_body(words: list[Word]) -> tuple[list[Word], bool]:
    """The command an `if`, an `else` or a for's `do` runs, past the condition, and whether it is one of those."""
    # Each word's text, with \0 for what only cmd knows, so that `%A%==` still ends with `==`.
    texts = ["".join(value if kind in ("lit", "raw") else "\0" for kind, value in word.parts).lower() for word in words]
    if texts[0] in ("else", "do"):
        return words[1:], True
    if texts[0] != "if":
        return words, False
    index = 1 + (texts[1:2] == ["/i"])
    index += texts[index:index + 1] == ["not"]
    if texts[index:index + 1] and texts[index] in _CMD_TESTS:
        index += 2
    elif texts[index + 1:index + 2] and texts[index + 1] in _CMD_COMPARES:
        index += 3
    elif texts[index:index + 1] and texts[index].endswith("==") or texts[index + 1:index + 2] and texts[
            index + 1].startswith("=="):
        index += 2
    else:
        index += 1  # As in `a==b`, one word.
    return words[index:], True
