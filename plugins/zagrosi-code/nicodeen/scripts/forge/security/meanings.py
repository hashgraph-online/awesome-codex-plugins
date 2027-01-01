"""Say which one thing a name stands for at a place of a file, or that the file does not prove it.

A name has a meaning here only where one place gives it one, and where all else that the file does with it stands on the short list of what only uses a name,
such as `list(…)`, `list.all` and `add(list)`. Any other form counts as one that may give it a second meaning, so that also a form which nobody thought of
ends in `Unsure`: whoever asked says then that the code was not found."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable
import functools
import re
import sys
from typing import NamedTuple

from . import constants as _constants
from .scanned_code import Code, Reaches, in_interface, types_only

WHOLE = (0, sys.maxsize)
WORD = re.compile(r"[\w$]+\Z")
AS = re.compile(r"(?:\.\w+)*\s+as\b")
STEP = re.compile(r"[;()\[\]{}]")
CALLED = re.compile(r"\s*(?:<[^(){};=]*>\s*)?\(")
GIVES = re.compile(r"\s*(?:(?:[-+*/%&|^:@]|\*\*|//|&&|\|\||\?\?|<<|>>>?|&\^)?=(?![=>])|\+\+|--)")  # What gives a name another value: `=`, `:=`, `+=`, `++`.

# Scripts
BEGINS = r"(?:\A|[;{}]|(?<!\belse)(?<=[\w$)\]\"'`])[^\S\n]*\n)\s*"  # What stands in front of a statement.
MEMBER = re.compile(r"\s*(?:\?\.|!?\.(?!\.))")
MAKES = re.compile(r"(?<![\w$.])(?:function\s*\*?|class)\Z")
IMPORTS = re.compile(r"(?<![\w$.])import\b(?!\s*[.(])[^;\"'`()=]*\Z")
CLASSED = re.compile(r"(?<![\w$.])class\b[^{};()=]*\Z")
CONTROL = re.compile(r"(?<![\w$.])(?:if|for|while|switch|with|await)\Z")
CATCH = re.compile(r"(?<![\w$.])catch\Z")
RESULT = re.compile(r"(?<=\))\s*:\s*[\w$.]+(?:<[^(){};]*>)?(?:\[\])*\Z")  # `): Promise<void>`
ARROW = re.compile(r"\s*=>")
KEY = re.compile(r"\s*\??:(?!:)")
KEYED = re.compile(r"[{,]\s*(?:[\"']?[\w$]+[\"']?\s*:\s*)?\Z")  # What stands in front of what a pattern takes: `{ list`, `{ all: list`.
TARGET = re.compile(r"\s*(?:=(?![=>])|(?:of|in)\b)")
LOOPS = re.compile(r"\s+(?:of|in)\b")
BODY = re.compile(RESULT.pattern.removesuffix(r"\Z") + r"\s*(?:=>\s*)?\{")  # `): Promise<void> {`, `): void => {`
OPERANDS = frozenset("return default await typeof throw new yield void case instanceof else do in of as extends satisfies export".split())  # What only uses the name behind it.
LITERAL = OPERANDS - {"else", "do"} | {"const", "let", "var"}  # What an object, a list or a pattern can follow, and no block does.

# The routers that a class has, in either language: `this.router = …`, `public router = …`
SELF = ("this", "self")
MEMBERS = r"\b(?:this|self)\s*\.\s*(?P<name>{0})\s*(?::[^=\n]+)?=(?!=)|^[ \t]+(?:(?:public|private|protected|readonly|static)\s+)*(?P<own>{0})\s*(?::[^=\n]+)?=(?!=)"

# Python
DEFINED = re.compile(r"\s*(?:async\s+)?def\s+(?P<name>\w+)")
MAKES_PY = re.compile(r"(?<!\w)(?:def|class)\Z")
TAKES_PY = re.compile(r"(?<!\w)def\s+\w+\s*(?:\[[^\]]*\]\s*)?\Z")
OPERANDS_PY = frozenset("return await in not and or is if elif while else yield raise assert from".split())
BINDS_PY = re.compile(r"(?<!\w)(?:for\b(?:(?!\bin\b)[\s\S])*|lambda\b[^:]*|case\b[^:]*|as\s*)\Z|(?:^|;)\s*(?:(?:del|global|nonlocal)\b|type\s)[^=]*\Z")
TARGET_PY = re.compile(r"[^=:;#]*?(?:[-+*/%&|^@]|//|\*\*|<<|>>)?(?<![=!<>])=(?!=)")
NOTED = re.compile(r"\s*(?!(?:else|try|except|finally)\b)[\w.]+\s*:\s*")  # `orders: Orders = Orders()`
ONWARD = re.compile(r"(?:[^\n\\]|\\[\s\S])*")

# Go
MAKES_GO = re.compile(r"[ \t]*(?:func|type)[ \t]+")
SHORT = re.compile(r"(?:[ \t]*,[ \t]*\w+)*[ \t]*:=")
SHORT_FRONT = re.compile(r"(?:^|[;{]|(?P<header>\b(?:if|for|switch|case)\b))[ \t]*(?:\w+[ \t]*,[ \t]*)*\Z")
VARIABLE = re.compile(r"\b(?:var|const)[ \t]+(?:\w+[ \t]*,[ \t]*)*\Z")
CLAUSE = re.compile(r"(?:^|[;{}])[ \t]*(?P<word>case\b|default[ \t]*:)", re.MULTILINE)
TAKES_GO = re.compile(r"\bfunc\b[^{}\n]*\Z")
TARGET_GO = re.compile(r"(?:[ \t]*,[^\n=;]*)?[ \t]*(?:[-+*/%&|^]|<<|>>|&\^)?(?<![!<>=])=(?!=)")  # `list, b.c = both()`
OPERANDS_GO = frozenset("return case range if for switch go defer else".split())
USED_GO = re.compile(rf"[ \t]*(?:[-+/%^<>|;\n]|&&|[=!]=|:(?!=)|\Z|\[[^\[\]\n]*\](?!{GIVES.pattern}))|\.\.\.\s*\)")  # What follows a name that a line only uses, where nothing gives it a value: `PREFIX + "/list"`.
ONWARD_GO = re.compile(r"[-+*/%&|^<>=!,.:]\s*\Z")

# Rust
USES = re.compile(r"(?<!\w)use\s[^;]*\Z")
MAKES_RS = re.compile(r"(?<!\w)(?:fn|mod)\s+\Z")
LET = re.compile(r"(?<!\w)let\s+(?:mut\s+)?\Z")
TAKES_RS = re.compile(r"(?<!\w)fn\s+\w+\s*(?:<[^(){};]*>\s*)?\Z")
FUNCTION_RS = re.compile(r"(?<!\w)fn\s+\w+[^{};]*\Z")
CALLS_RS = re.compile(r"(?<![\w!])(?!(?:let|for|in|match|if|while|return|mut|ref|move|fn|else|as|box|impl|dyn|where)\b)[a-z_]\w*\Z|\b(?:vec|routes|catchers)!\Z")  # `Some(list)` can be a pattern that gives `list` a value.


class Unsure(Exception):
    """The code does not prove what a name stands for."""


class NoFunction(Unsure):
    """What a name stands for is certainly no function: a text, a number, an object."""


class Given(NamedTuple):
    """A place that gives a name something, or that may do so."""
    how: str  # It is `imported`, `declared` as a function or a class, `assigned` a value, `taken` out of one, `bound` as a parameter, or `unclear`.
    start: int  # Where the name stands there,
    end: int
    first: int = 0  # and from where to where that can reach. This may say too much, and never too little.
    last: int = sys.maxsize
    kept: bool = False  # Whether nothing can give the name another value there, as with an import or `const`.
    own: bool = True  # Whether a name begins here, and not only a new value of one that began elsewhere.
    body: int = -1  # Where the class of Python begins in whose body alone that holds, and not in the functions there.


def before(code: Code, at: int) -> int:
    """Where the blanks begin that stand in front of a place."""
    while at and code.bare[at - 1].isspace():
        at -= 1
    return at


def behind(code: Code, at: int) -> int:
    """Where the blanks end that stand behind a place."""
    while code.bare[at:at + 1].isspace():
        at += 1
    return at


def _word(code: Code, at: int) -> str:
    """The word that ends here, unless it is a member of something."""
    found = WORD.search(code.bare, max(0, at - 40), at)
    return found[0] if found and code.bare[found.start() - 1:found.start()] != "." else ""


def block(code: Code, at: int) -> tuple[int, int]:
    """The braces around a place, or the whole file."""
    opening = next((one for one in code.around(at) if code.bare[one] == "{"), None)
    return WHOLE if opening is None else (opening, code.closing[opening])


def _stop(code: Code, at: int) -> int:
    """Where what goes on here ends at the latest: at the first `;`, or where the bracket around it closes."""
    while step := STEP.search(code.bare, at):
        if step[0] not in "([{":
            return step.start()
        at = code.closing.get(step.start(), sys.maxsize - 1) + 1
    return sys.maxsize


def _function(code: Code, opening: int) -> bool:
    """Whether a brace certainly opens the body of a function or a class, in which no name begins that holds outside."""
    bare = code.bare
    if code.suffix == ".go":
        return next(code.around(opening), None) is None and bare.startswith("func", bare.rfind("\n", 0, opening) + 1)
    if code.suffix == ".rs":
        return bool(FUNCTION_RS.search(bare, max(0, opening - 300), opening))
    at = before(code, opening)
    if bare[at - 2:at] == "=>" or CLASSED.search(bare, max(0, at - 300), at):
        return True
    if typed := RESULT.search(bare, max(0, at - 200), at):
        at = typed.start()
    if bare[at - 1:at] != ")" or "\n" in bare[at:opening] or (takes := code.opening.get(at - 1)) is None:
        return False
    named = before(code, takes)
    return not CONTROL.search(bare, max(0, named - 10), named) and not CATCH.search(bare, max(0, named - 10), named)


def function_around(code: Code, at: int) -> tuple[int, int]:
    """The function around a place whose braces are certain, or the whole file."""
    opening = next((one for one in code.around(at) if code.bare[one] == "{" and _function(code, one)), None)
    return WHOLE if opening is None else (opening, code.closing[opening])


def _elsewhere(code: Code, start: int, at: int | None) -> bool:
    """Whether a place stands in a function that does not hold another place, or the file's top."""
    return any(code.bare[one] == "{" and not (at is not None and one < at <= code.closing[one]) and _function(code, one) for one in code.around(start))


def declares(code: Code, at: int) -> str:
    """`const`, `let` or `var` where that word declares the name or the pattern which begins here, also as a later one of its list."""
    bare, at, found, passed = code.bare, before(code, at), "", []
    while at > 0 and not found:
        if word := WORD.search(bare, max(0, at - 60), at):
            found = word[0] if word[0] in ("const", "let", "var") and bare[word.start() - 1:word.start()] != "." else ""
            at = word.start() if passed else 0
        elif (sign := bare[at - 1]) == ",":
            at -= 1
            if at in code.listed:  # What stands in front of a comma is the same for all behind it.
                found = code.listed[at]
                break
            passed.append(at)
        elif not passed or sign in "([{;" or sign == "\n" and bare[before(code, at) - 1] not in ",=(?:&|+" and bare[behind(code, at)] != ",":
            break
        else:
            at = code.opening.get(at - 1, 0) if sign in ")]}" else at - 1
    code.listed.update(dict.fromkeys(passed, found))
    return found


def literal(code: Code, start: int) -> tuple[list[int], int | None]:
    """The lists, objects and patterns around a place, the innermost first, and the bracket around these."""
    return ([], None) if (inner := next(code.around(start), None)) is None else _literal(code, inner)


@functools.cache
def _literal(code: Code, inner: int) -> tuple[list[int], int | None]:
    bare, found = code.bare, []
    for opening in (inner, *code.around(inner)):
        at = before(code, opening)
        sign, word = bare[at - 1:at], _word(code, at)
        if bare[opening] == "[" and _constants.controlled(code, at):  # `if (demo) [list] = [open]`
            found.append(opening)
            continue
        if bare[opening] == "(" or bare[opening] == "{" and _function(code, opening) or word and word not in LITERAL and not (bare[opening] == "[" and word in OPERANDS):
            return found, opening
        if not word and (sign in tuple(")]\"'`") if bare[opening] == "[" else sign not in tuple("[({,:=?&|.") or bare[at - 2:at] == "=>"):
            return found, opening
        found.append(opening)
    return found, None


def ends(code: Code, opening: int) -> int | None:
    """Where the function of a script or of Go ends at the latest whose parameters stand in these brackets, None where they are no parameters, or have no end."""
    if opening not in code.closing:
        return None
    if code.suffix == ".go":
        return _go_end(code, opening)
    bare, at, named = code.bare, behind(code, code.closing[opening] + 1), before(code, opening)
    if CONTROL.search(bare, max(0, named - 10), named):
        return None
    if bare.startswith("=>", at):
        at = behind(code, at + 2)
        return code.closing.get(at, sys.maxsize) if bare[at:at + 1] == "{" else _stop(code, at)
    if typed := BODY.match(bare, code.closing[opening] + 1):
        return code.closing.get(typed.end() - 1, sys.maxsize)
    if bare[at:at + 1] == ":":  # What it gives back can have braces of its own.
        while (step := STEP.search(bare, at)) and step[0] in "([{":
            at = behind(code, code.closing.get(step.start(), sys.maxsize - 1) + 1)
            if step[0] == "{" and bare[at:at + 1] not in tuple("{>|&[=.,"):
                return at
        return step.start() if step else sys.maxsize
    return code.closing.get(at, sys.maxsize) if bare[at:at + 1] == "{" else None


def _alone(code: Code, at: int, end: int, front: str) -> bool:
    """Whether one of these signs stands in front of a name, and a comma or the end of a bracket behind it."""
    return code.bare[at - 1:at] in tuple(front) and code.bare[behind(code, end):][:1] in tuple(")],}")


def _script(code: Code, start: int, end: int) -> Given | None:
    """What a place of a script does to the name on it, None where it only uses it."""
    bare, at, inner = code.bare, before(code, start), next(code.around(start), None)
    given = GIVES.match(bare, end)
    if MEMBER.match(bare, end):
        return None
    if given and bare[at - 1:at] == "=":  # `add = list = open`
        return Given("unclear", start, end, own=False)
    if kind := declares(code, start):
        return Given("unclear" if _constants.value(code, end) is None else "assigned", start, end, *(function_around if kind == "var" else block)(code, start), kept=kind == "const")
    if made := MAKES.search(bare, max(0, at - 20), at):
        return Given("declared", start, end, *(block if made[0] == "class" else function_around)(code, start))
    if IMPORTS.search(bare, max(0, start - 4000), start):
        return None if AS.match(bare, end) else Given("imported", start, end, kept=True)
    if CALLED.match(bare, end):
        return None
    if arrow := ARROW.match(bare, end):
        last = behind(code, arrow.end())
        return Given("bound", start, end, start, code.closing.get(last, sys.maxsize) if bare[last:last + 1] == "{" else _stop(code, last))
    held = bare[inner] if inner is not None else ""
    if bare[at - 1:at] == "=" or held in ("", "{") and KEY.match(bare, end):
        return None  # `{ list: add }` names an entry.
    written, around = literal(code, start)
    if held == "{" and CLASSED.search(bare, max(0, inner - 300), inner):
        return None  # A member of a class.
    if written and (kind := declares(code, written[-1])):
        plain = len(written) == 1 and held == "{" and KEYED.search(bare, inner, start) and _alone(code, at, end, "{,:") and taken_from(code, start)
        return Given("taken" if plain else "unclear", start, end, *(function_around if kind == "var" else block)(code, written[-1]), kept=kind == "const")
    if around is not None and bare[around] == "(" and (last := ends(code, around)) is not None:
        front = code.flat(next((first for first, behind in code.parts(around) if first <= start < behind), start), start).replace("=>", "")
        return None if ":" in front and "=" not in front else Given("bound", start, end, around, last)  # `orders: Orders`, `{ orders }: { orders: Orders }`
    word, line = _word(code, at), bare.rfind("\n", 0, start) + 1
    if given or LOOPS.match(bare, end) or any(TARGET.match(bare, code.closing[one] + 1) for one in written) or bare[at - 2:at] in ("++", "--"):
        plain = given and given[0].strip() == "=" and not written and not bare[line:start].strip()
        return Given("assigned" if plain else "unclear", start, end, own=False)
    if word in OPERANDS or at < line or not word and bare[at - 1:at] in ("", *"=!~+-*/%^&|?:<>([{},;.)"):
        return None
    return Given("unclear", start, end, own=False)


def taken_from(code: Code, start: int) -> tuple[int, str] | None:
    """Where the value begins out of which `const { all: list } = orders` takes the name at a place, and what that is called there."""
    opening = next(code.around(start), None)
    value = _constants.value(code, code.closing[opening] + 1) if opening is not None else None
    if value is None:
        return None
    named = re.compile(r"([\w$]+)[\"']?\s*:\s*\Z").search(code.text, opening, start)
    return value, named[1] if named else re.compile(r"[\w$]+").match(code.bare, start)[0]


@functools.cache
def picked(code: Code, name: str) -> list[tuple[int, int]]:
    """The patterns of a script that take a member of this name out of a value, `const { app: list } = orders`, and where the value begins. The pattern itself
    stands for one that is not seen there: `({ app }) =>`, `for (const { app } of all)`."""
    found, begins = [], functools.cache(lambda around: frozenset(one[0] for one in code.parts(around)))
    for start in code.words.get(name, ()):
        written, around = literal(code, start)
        if written and code.bare[written[0]] == "{" and code.bare[before(code, start) - 1] in "{,":
            outer = written[-1]
            if declares(code, outer) or TARGET.match(code.bare, code.closing[outer] + 1) or around is not None and ends(code, around) is not None and outer in begins(around):
                value = _constants.value(code, code.closing[outer] + 1)
                found.append((written[0], outer if value is None else value))
    return found


def python_block(code: Code, first: int, at: int) -> int:
    """Where the block of Python ends whose first line begins at one place and goes on at another."""
    depth = code.margins[bisect_right(code.margins, (first, sys.maxsize)) - 1][1]
    after = code.margins[bisect_right(code.margins, (max(first, at), sys.maxsize)):]
    return next((line for line, indent in after if indent <= depth and next(code.around(line), None) in (None, *code.around(first))), sys.maxsize)


def _python(code: Code, start: int, end: int) -> Given | None:
    """What a place of Python code does to the name on it, None where it only uses it."""
    bare, at, brackets = code.bare, before(code, start), list(code.around(start))
    outer, inner = (brackets[-1], brackets[0]) if brackets else (None, None)
    line = code.margins[bisect_right(code.margins, (start if outer is None else outer, sys.maxsize)) - 1][0]
    head, sign = bare[line:start], bare[at - 1:at]
    first, _, header = _constants.block_around(code, start if outer is None else outer)
    reach = (first, python_block(code, first, first)) if header else WHOLE
    body = first if header.startswith("class") else -1
    if re.match(r"\s*(?:from|import)\b", head):
        return None if re.fullmatch(r"\s*from\s+[\w.]*", head) or AS.match(bare, end) else Given("imported", start, end, *reach, kept=True, body=body)
    if MAKES_PY.search(bare, line, at):
        return Given("declared", start, end, *reach, kept=True, body=body)
    if re.compile(r"[ \t]*[.(\[]").match(bare, end) or outer is None and NOTED.fullmatch(head):
        return None
    given = GIVES.match(bare, end)
    if inner is not None and bare[inner] == "(" and TAKES_PY.search(bare, line, inner):
        return None if sign in tuple(":=") else Given("bound", start, end, line, python_block(code, line, code.closing[inner] + 1), kept=True)
    if outer is None and not head.strip() and (given or KEY.match(bare, end)):
        return Given("unclear" if sign == "\\" or _constants.value(code, end) is None else "assigned", start, end, *reach, kept=True, body=body)
    if inner is not None and given and given[0].strip() == "=" and bare[inner] == "(" and sign in tuple("(,") and re.search(r"[\w)\]]\Z", bare[max(0, inner - 1):inner]):
        return None  # `add(list=orders)`
    held, binds = start, False
    for opening in (*brackets, line - 1):
        binds, held = binds or bool(BINDS_PY.search(code.flat(opening + 1, held))), opening
    used = outer is not None and re.search(r"[\w)\]\"']\Z", bare[line:outer]) and _word(code, outer) not in OPERANDS_PY  # `add(list)`, `orders[list]`
    after = end if outer is None else code.closing[outer] + 1
    if given or binds or not used and TARGET_PY.match(code.flat(after, ONWARD.match(bare, after).end())):
        return Given("unclear", start, end, *reach, kept=True, body=body)
    known = _word(code, at) in OPERANDS_PY or sign in ("", *"=!~+-*/%^&|:<>([{,;") or not head.strip() and sign != "\\"
    return None if known else Given("unclear", start, end, *reach, kept=True, body=body)


def _go(code: Code, start: int, end: int) -> Given | None:
    """What a place of Go code does to the name on it, None where it only uses it. The names of packages stand in no such place."""
    bare, at, inner = code.bare, before(code, start), next(code.around(start), None)
    begins = bare.rfind("\n", 0, start) + 1
    line, front = bare[begins:start], bare[max(0, inner - 20):inner] if inner is not None else ""
    if MAKES_GO.fullmatch(line):
        return Given("declared", start, end, *block(code, start), kept=True)
    if in_interface(code, start):
        return None  # What the methods of an interface take has names for the reader alone.
    if re.compile(r"\s*\.(?!\.)|[({]").match(bare, end) or re.search(r"\bpackage\s+\Z", line) or re.search(r"\bstruct\s*\Z", front):
        return None
    if line.strip() in ("", "import") and re.compile(r"[ \t]+[\"`]").match(bare, end):
        return None
    if SHORT.match(bare, end) and (short := SHORT_FRONT.search(line)):
        return Given("assigned", start, end, start if short["header"] else _go_until(code, end), _go_last(code, start, short["header"] or ""))  # Until its statement ends, the name stands for what it did before.
    if VARIABLE.search(line) or re.search(r"\b(?:var|const)\s*\Z", front) and re.fullmatch(r"[ \t]*(?:\w+[ \t]*,[ \t]*)*", line):
        first, last = block(code, start)
        return Given("assigned" if re.compile(r"[^=\n]*=(?!=)").match(bare, end) else "bound", start, end, first and _go_until(code, end), _go_last(code, start) if first else last)
    if (takes := next((one for one in code.around(start) if bare[one] == "(" and TAKES_GO.search(bare, bare.rfind("\n", 0, one) + 1, one)), None)) is not None:
        first = bare.rfind("\n", 0, takes) + 1
        return Given("bound", start, end, first if bare.startswith("func", first) else takes, _go_end(code, takes)) if not types_only(code, takes) else Given("bound", start, end, takes, code.end(takes))
    listed = inner is not None and bare[inner] in "(["
    given = GIVES.match(bare, end) or not listed and TARGET_GO.match(bare, end)
    if not given and (bare[at - 1:at] in tuple("=!<>+-/%|^") or bare[at - 2:at] == "&&" or _word(code, at) in OPERANDS_GO or bare[at - 1:at] != "&" and USED_GO.match(bare, end)
                      or inner is not None and _alone(code, at, end, "([{,:")):
        return None
    return Given("assigned" if given and given[0].strip() == "=" and not line.strip() else "unclear", start, end, own=False)


def _go_last(code: Code, start: int, header: str = "") -> int:
    """Where a name of Go is gone that begins here: behind the braces around it, before the next `case` of a `switch`, or behind the `if`, `for` or `switch`
    with its `else` in whose `header` it stands."""
    around, last = block(code, start)
    if not header or header == "case":
        clauses = (one.start("word") for one in CLAUSE.finditer(code.bare, start, min(last, len(code.bare))) if next(code.around(one.start("word")), None) == around)
        return next(clauses, last)
    at = start
    while step := re.compile(r"[({\[]").search(code.bare, at):
        at = code.closing.get(step.start(), sys.maxsize - 1) + 1
        if step[0] == "{" and not re.compile(r"[ \t]*(?:else\b|[^\s})])").match(code.bare, at):
            return at  # What follows a function that is written in the header, `func() error {…}(); err != nil {`, stands on its line.
    return last


def _go_until(code: Code, at: int) -> int:
    """Where a statement of Go ends at the latest that goes on here: at the end of a line that no bracket or sign carries on."""
    while step := re.compile(r"[({\[\n;)}\]]").search(code.bare, at):
        if step[0] in "([{":
            at = code.closing.get(step.start(), sys.maxsize - 1) + 1
        elif step[0] == "\n" and ONWARD_GO.search(code.bare, max(0, step.start() - 40), step.start()):
            at = step.end()
        else:
            return step.start()
    return sys.maxsize


def _go_end(code: Code, opening: int) -> int:
    """Where the function of Go ends whose parameters open here. Braces that another one follows on their line, as in `interface{} {`, belong to its type."""
    at = code.closing[opening] + 1
    while (step := re.compile(r"[({\[\n]").search(code.bare, at)) and step[0] != "\n":
        at = code.closing.get(step.start(), sys.maxsize - 1) + 1
        if step[0] == "{" and not re.compile(r"[ \t]*\{").match(code.bare, at):
            return at
    return step.start() if step else sys.maxsize


def _rust(code: Code, start: int, end: int) -> Given | None:
    """What a place of Rust code does to the name on it, None where it only uses it."""
    bare, at, inner = code.bare, before(code, start), next(code.around(start), None)
    if used := USES.search(bare, max(0, start - 2000), start):
        return None if AS.match(bare, end) or bare.startswith("::", end) else Given("imported", start, end, *block(code, used.start()), kept=True)
    if re.compile(r"\s*(?:::|\.(?!\.)|!(?!=))").match(bare, end):
        return None
    if MAKES_RS.search(bare, max(0, start - 20), start):
        return Given("declared", start, end, *block(code, start), kept=True)
    if (let := LET.search(bare, max(0, start - 20), start)) and bare[before(code, let.start()) - 1] in ";{}]":  # Until its statement ends, the name stands for what it did before.
        return Given("unclear" if _constants.value(code, end) is None else "assigned", start, end, _stop(code, end), block(code, start)[1])
    if CALLED.match(bare, end):
        return None
    if inner is not None and bare[inner] == "(" and TAKES_RS.search(bare, max(0, inner - 200), inner):
        body = re.compile(r"[^{};]*(?=\{)").match(bare, code.closing[inner] + 1)
        return Given("bound", start, end, inner, code.closing.get(body.end(), sys.maxsize) if body else sys.maxsize)
    if inner is not None and bare[at - 1:at] in tuple("({,") and re.compile(rf"\s*:\s*{bare[start:end]}\s*[,)}}]").match(bare, end):
        return None  # What `route!(GET "/orders", action: list, list: list)` may call so is this one.
    given = GIVES.match(bare, end)
    named = inner is not None and bare[inner] in "([" and CALLS_RS.search(bare, max(0, inner - 60), before(code, inner)) and "|" not in code.flat(inner + 1, start)
    ends = bare[at - 1:at] in (";", "}") and bare.startswith("}", behind(code, end))  # What a block gives back, `let app = Router::new(); app }`
    if not given and (bare[at - 1:at] == "=" or ends or _word(code, at) == "return" or named and _alone(code, at, end, "([,")):
        return None
    return Given("assigned" if given and given[0].strip() == "=" and bare[at - 1:at] in tuple(";{}") else "unclear", start, end, own=False)


GLOBALS = re.compile(r"(?<![\w.])globals\(\)\s*(?:\[[^\]\n]*\]\s*=(?!=)|\.\s*(?:update|setdefault|pop)\s*\()")  # What gives a file of Python names that it doesn't write.
READERS: dict[str, Callable[[Code, int, int], Given | None]] = {**dict.fromkeys(_constants.SCRIPTS, _script), ".py": _python, ".go": _go, ".rs": _rust}


def mentions(code: Code, name: str) -> Reaches:
    """Each place of a file that gives a name something, and each that is not known to only use it."""
    if name not in code.meant:
        read, found = READERS[code.suffix], []
        for start in code.words.get(name, ()):
            at = before(code, start)
            member = code.bare[at - 1:at] == "." and code.bare[at - 3:at] != "..." or code.suffix == ".rs" and code.bare[at - 2:at] == "::" and not USES.search(code.bare, max(0, at - 2000), at)
            if not member and (one := read(code, start, start + len(name))):
                found.append(one)
        if code.python and re.search(rf"(?<!\w)(?:global|nonlocal)\s[^\n]*(?<!\w){re.escape(name)}(?!\w)", code.bare):
            found = [one._replace(first=0, last=sys.maxsize, kept=False, body=-1) for one in found]
        if code.python and "globals()" in code.bare and GLOBALS.search(code.bare):
            found = [one._replace(how="unclear") if (one.first, one.last) == WHOLE else one for one in found]
        if code.suffix in (".go", ".rs"):  # A new value reaches as far as the name that gets it: `r = r.WithContext(ctx)` in a handler leaves the router `r` as it is.
            own = Reaches(one for one in found if one.own)
            nearest = [one if one.own else max((its for its in own.over(one.start) if its.first <= one.start < its.last), key=lambda its: its.first, default=one) for one in found]
            found = [one._replace(first=its.first, last=its.last) for one, its in zip(found, nearest)]
        code.meant[name] = Reaches(found)
    return code.meant[name]


def near(code: Code, name: str, at: int | None = None, among: list[Given] | None = None) -> list[Given]:
    """All that gives a name something at a place of a file, or at the file's top, or that may do so, or those of these."""
    if code.suffix not in READERS:
        raise Unsure(name)
    held = [one for one in (among if among is not None else mentions(code, name) if at is None else mentions(code, name).over(at)) if one.start != at and (one.first <= at < one.last and (one.body < 0 or _constants.block_around(code, at)[0] == one.body) if at is not None
                                                                        else (one.first, one.last) == WHOLE)]
    own = [one for one in held if one.own]
    if code.suffix in (".go", ".rs") and (hides := max((one for one in own if not one.kept), key=lambda one: one.first, default=None)):
        return [one for one in held if one.first >= hides.first]  # A new `let` or `:=`, or what a function takes, hides all that had its name before.
    if len(own) == 1 and own[0].kept:  # What another function does there with a name cannot change this one.
        held = [one for one in held if one.own or not _elsewhere(code, one.start, at)]
    return held


def meaning(code: Code, name: str, at: int | None = None) -> Given | None:
    """The one place that gives a name what it stands for at a place of a file, or at the file's top. None where nothing in the file does."""
    held = near(code, name, at)
    if len(held) > 1 or held and held[0].how == "unclear":
        raise Unsure(name)
    return held[0] if held else None


def nearest(code: Code, held: list[Given]) -> Given | None:
    """The one of these places that gives a name what it stands for. What a function takes, or a name of its own in Python, hides what has that name outside of
    it. None where that is not certain."""
    first = max((one.first for one in held), default=0)
    inner = [one for one in held if one.first == first]
    if inner and (inner[0].how == "bound" or code.python and DEFINED.match(code.bare, first)) and not any(one not in inner and first <= one.start < inner[0].last for one in held):
        held = inner
    return held[0] if len(held) == 1 and held[0].how != "unclear" else None


def giver(code: Code, word: str, at: int | None = None) -> Given | None:
    """The one place that gives a router the name by which a file calls it at a place, or at its top: a name, or a member such as `this.router`. None where that
    is not certain."""
    head, *rest = re.split(r"\s*\??\.\s*", word)
    if not rest:
        return nearest(code, near(code, head, at))
    found = [Given("assigned", *one.span("name" if one["name"] else "own")) for one in re.finditer(MEMBERS.format(re.escape(rest[0])), code.bare, re.MULTILINE)] if head in SELF and len(rest) == 1 else []
    return found[0] if len(found) == 1 else None


def place(code: Code, word: str, at: int | None = None) -> int:
    """Where that one place is, -1 where it is not certain."""
    return found.start if (found := giver(code, word, at)) else -1
