"""What echo and printf of known words print, for the text a script pipes into a shell."""

from __future__ import annotations

import re
from collections.abc import Iterator

from .shell_words import GuardError

PRINTED_LIMIT = 1024 * 1024  # Characters printf may pipe into a shell for the guard to read.

_ESCAPES = {"\\": "\\", "a": "\a", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v"}
_CONVERSION = re.compile(r"%[-+ #0]*(?:\*|\d*)(?:\.(?:\*|\d*))?.?", re.DOTALL)
_INTEGER = re.compile(r"%([-+ 0]*)(\d{0,4})(?:\.(\d{0,4}))?([diu])")


def _piped(reason: str) -> GuardError:
    """Why the guard cannot read the text echo or printf pipes into a shell, and what to do instead."""
    return GuardError(f"{reason}; write the command directly")


def echo_output(words: list[str]) -> list[str]:
    """What echo of known words prints, once for each way shells print it: bash takes leading `-n`, `-e` and `-E`
    options and reads escapes after `-e`; zsh takes those and a lone `-` and reads escapes unless `-E`; dash
    takes only a first `-n`, and a POSIX sh such as macOS's none, both reading escapes."""
    printed: dict[str, None] = {}
    for shell in ("bash", "zsh", "dash", "sh"):
        index, escapes = 0, shell != "bash"
        while shell in ("bash", "zsh") and index < len(words):
            if shell == "zsh" and words[index] == "-":
                index += 1
                break
            if not re.fullmatch(r"-[neE]+", words[index]):
                break
            if switches := words[index][1:].replace("n", ""):
                escapes = switches[-1] == "e"
            index += 1
        if shell == "dash" and words[:1] == ["-n"]:
            index = 1
        text = " ".join(words[index:])
        printed[_unescaped(text, argument=True)[0] if escapes else text] = None
    return list(printed)


def printf_output(words: list[str]) -> str:
    """What printf of known words prints, for formats bash, zsh and dash print alike: escapes, `%%` and the
    conversions `_converted` reads, the format repeated while arguments remain. An option is a GuardError."""
    if words[:1] == ["--"]:
        words = words[1:]
    elif words[:1] and words[0].startswith("-"):
        raise _piped(f"printf takes {words[0]} before text it pipes into a shell, which shells read differently")
    template, arguments = (words[0], words[1:]) if words else ("", [])
    parts, text, start = [], "", 0  # Each conversion and the text before it.
    for found in _CONVERSION.finditer(template):
        text += _unescaped(template[start:found.start()], argument=False)[0]
        start = found.end()
        if found[0] == "%%":
            text += "%"
        else:
            parts.append((text, found[0]))
            text = ""
    out, size = [], 0
    for piece in _formatted(parts, text + _unescaped(template[start:], argument=False)[0], arguments):
        if (size := size + len(piece)) > PRINTED_LIMIT:
            raise _piped(f"printf pipes over {PRINTED_LIMIT} characters into a shell, more than the guard reads")
        out.append(piece)
    return "".join(out)


def _formatted(parts: list[tuple[str, str]], tail: str, arguments: list[str]) -> Iterator[str]:
    """The pieces printf prints: each conversion after the text before it, then the format's tail, the format
    repeated while arguments remain, until `\\c` in a `%b` argument ends the output."""
    used = 0
    while True:
        before = used
        for text, conversion in parts:
            argument = arguments[used] if used < len(arguments) else ""
            used = min(used + 1, len(arguments))
            printed, stopped = _converted(conversion, argument)
            yield from (text, printed)
            if stopped:
                return
        yield tail
        if used in (before, len(arguments)):
            return


def _converted(conversion: str, argument: str) -> tuple[str, bool]:
    """What one printf conversion prints of its argument, as bash, zsh and dash all print it, and whether `\\c` in
    a `%b` argument ends the output: `%s` with a width or precision, `%b`, `%c` and `%d`, `%i` or `%u`. Another
    conversion or argument is a GuardError."""
    if conversion == "%b":
        return _unescaped(argument, argument=True)
    if re.fullmatch(r"%-?\d{0,4}(?:\.\d{0,4})?s", conversion):
        return conversion % argument, False
    if re.fullmatch(r"%-?\d{0,4}c", conversion):
        if not argument or not argument[0].isascii():  # zsh and dash print a NUL for none; each prints one byte.
            raise _piped(f"printf pipes {conversion} of an empty or non-ASCII argument into a shell, which the guard "
                         "does not read")
        return f"{conversion[:-1]}s" % argument[0], False
    if found := _INTEGER.fullmatch(conversion):
        return _integer(*found.groups(), argument), False
    raise _piped(f"printf pipes text into a shell with {conversion}, which the guard does not read")


def _integer(flags: str, width: str, precision: str | None, kind: str, argument: str) -> str:
    """A plain decimal number as C's printf, and so each shell, prints it: a precision pads its digits with zeros
    and turns the 0 flag off, a zero one prints no digit of 0, `%u` takes no sign, and no argument reads as 0.
    Another argument, which zsh reads in decimal and the others in octal or hex, or not at all, is a GuardError."""
    if not re.fullmatch(r"\+?(?:0|[1-9]\d{0,17})" if kind == "u" else r"[-+]?(?:0|[1-9]\d{0,17})", argument or "0"):
        raise _piped(f"printf pipes {argument!r} through %{kind} into a shell, which shells read differently")
    value, places = int(argument or "0"), int(precision or "0")
    digits = "" if precision is not None and not places and not value else str(abs(value)).zfill(places)
    sign = "-" if value < 0 else "" if kind == "u" else "+" if "+" in flags else " " if " " in flags else ""
    size = int(width or "0")
    if "-" in flags:
        return (sign + digits).ljust(size)
    if "0" in flags and precision is None:
        return sign + digits.zfill(size - len(sign))
    return (sign + digits).rjust(size)


def _unescaped(text: str, *, argument: bool) -> tuple[str, bool]:
    """`text` with the backslash escapes bash, zsh and dash print alike replaced, and whether `\\c` ends the output
    in it. In printf's format 1 to 3 octal digits follow the backslash; in echo's text or a `%b` argument `\\0`
    leads 0 to 3, and `\\c` ends the output. Other letters keep their backslash, but one those shells print
    differently, or a NUL character, which they read differently, is a GuardError."""
    out, index = [], 0
    while index < len(text):
        char, after = text[index], text[index + 1:index + 2]
        index += 1
        if char != "\\" or not after:
            out.append(char)
        elif after in _ESCAPES:
            out.append(_ESCAPES[after])
            index += 1
        elif after == "c" and argument:
            return "".join(out), True
        elif found := re.match(r"0([0-7]{0,3})" if argument else r"([0-7]{1,3})", text[index:]):
            if not (value := int(found[1] or "0", 8) & 0xFF):
                raise _piped("echo or printf pipes a NUL character into a shell, which shells read differently")
            out.append(chr(value))
            index += found.end()
        elif after in "1234567cxuUeE'\"?":
            raise _piped(f"echo or printf pipes \\{after} into a shell, which shells print differently")
        else:
            out.append(char)  # The backslash stays, and the next character reads as usual.
    return "".join(out), False
