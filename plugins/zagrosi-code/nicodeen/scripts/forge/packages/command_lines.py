"""The commands in a build file made plain: without comments, and each on one line as if somebody had typed it."""

from __future__ import annotations

import re

JOINED = "\x1f"  # Stands where a command goes on in the next line, so that lines can still be counted.
COMMENT = re.compile(r"""(?m)(?<!\\)"(?:[^"\\\n]|\\.)*"|'[^'\n]*'|(?:^|[ \t])#.*$""")  # Or a text in quotes, in which a `#` begins none.
# Where a command goes on in the next line, in a Dockerfile also behind a comment and an empty line. PowerShell and batch files have signs of their own for it.
GOES_ON = re.compile(r"(?:\\|(?<=[ \t])[`^])[ \t]*\n(?:[ \t]*\n)*")
# A line of YAML: how deep it stands, in which lists, under which key, and what it says there, which goes on in the deeper lines below.
SAID = re.compile(r"( *)((?:- +)*)([\w./\"'-]+:(?: +|$))?(?:[&!]\S+(?: +|$))*(.*)")
ESCAPED = {"n": ";", '"': '"', "\\": "\\"}  # What stands for a sign in double quotes. The next line is the next command.
# A package manager that a variable names, as in `$(PIP) install`, or that stands at the end of a path in quotes, by what it is told to do.
_THEN = r"(?=(?:[ \t\x1f]+[-$]\S*(?:[ \t\x1f]+[^\s$-]\S*)??){0,4}?[ \t\x1f]+(?:add|c|config|create|dlx|download|exec|i|init|inject|install|pip|run|self|set|tool|wheel|workspace|x)(?![\w.:=/@-]))"
_END = r"""(?:\.exe|\.cmd)?[)}]?["'`)]?"""
_NAME = rf"((?:npx|pnpx|bunx|uvx)(?={_END}[ \t\x1f])|(?:pip[\d.]*|pipx|pipenv|poetry|pdm|uv|npm|pnpm|yarn|bun)(?={_END}{_THEN}))"
CALLED, NAMED = re.compile(rf"""(?i)["']?\$[{{(]?(?:\w*_)?{_NAME}{_END}"""), re.compile(rf"(?<![\w.@-]){_NAME}{_END}")


def plain(text: str, yaml: bool = False) -> str:
    """The text of a file with its commands made plain. `JOINED` stands for each line break inside one."""
    text = COMMENT.sub(lambda match: match[0] if match[0][0] in "\"'" else "", text)
    text = GOES_ON.sub(lambda match: JOINED * match[0].count("\n"), text)
    text = CALLED.sub(lambda match: match[1].lower(), _unfolded(text) if yaml else text)
    text = re.sub(r"(?m)^([ \t]*)(?!--)[@+-]{1,2}(?=[\w./][\w./-]*[ \t])", r"\1", NAMED.sub(r"\1", text))  # How make, just and a batch file are to run a line.
    return re.sub(r"""(["'])([^\s"',]+)\1[ \t]*,[ \t]*(?=["'])""", r"\2 ", text)  # `["pip", "install", "one"]` is a single command.


def _unfolded(text: str) -> str:
    """YAML with each value on one line, as it is read, but for `|` blocks, whose lines stay what they are."""
    found: list[list[str]] = []
    deep, sign = -1, ""  # How far the key is indented whose value the next line may belong to, and what that value begins with.
    for line in text.split("\n"):
        inside = line.strip() and 0 <= deep < len(line) - len(line.lstrip(" "))
        if line.strip() and not inside:
            start, dashes, key, value = SAID.findall(line)[0]
            deep, sign = -1 if not value.strip() else len(start + dashes) if key else len(start) + dashes.rfind("-") if dashes else -1, value[:1]
        if sign == '"':
            line = re.sub(r"\\(.)", lambda match: ESCAPED.get(match[1], " "), line)
        if inside and sign != "|":
            found[-1].append(line)
        else:
            found.append([line])
    return "\n".join(map(JOINED.join, found))
