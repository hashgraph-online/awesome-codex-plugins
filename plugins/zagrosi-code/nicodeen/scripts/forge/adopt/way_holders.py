"""Say how a program comes to a function, what a function calls that which it is given, and how far a name brings it.

`Uses` follows a router with it out of the function that gives it back, into the one that takes it, and to each place of its names."""

from __future__ import annotations

from collections import defaultdict
import functools
import re
from typing import NamedTuple

from ..security import constants as _constants
from ..security import go_names as _go_names
from ..security import meanings as _meanings
from ..security import scanned_code as _scanned_code
from ..security import script_names as _script_names
from ..security.meanings import before, behind

WORD = re.compile(r"[\w$]+\Z")
PROPERTY = re.compile(r"@(?:\w+\.)*(?:cached_)?property\b")
GO = re.compile(r"(?<!\w)func(?:\s+(?P<type>\([^()]*\)\s*)?(?P<name>\w+)\s*(?:\[[^\]\n]*\]\s*)?(?P<open>\()|\s*(?P<inline>\())")
MADE = {".py": re.compile(r"\bdef\s+__init__\s*(?P<open>\()"), "": re.compile(r"(?<![\w$.])constructor\s*(?P<open>\()")}
ALONE = re.compile(r"(?:(?:const|let|var)\s+[\w$]+\s*=\s*)?(?:async\s+)?(?P<name>[\w$]+)\s*=>")  # `app => …`
EXPORTED = re.compile(r"(?<![\w$.])export\s+(?:declare\s+)?(?:const|let|var)\b")
ASKED = re.compile(r"(?<![\w$.])(?:if|while|for(?:\s+await)?)\s*\Z")
WHEN = re.compile(r"(?:case\b[^:]*|default\s*):|(?!(?:return|throw|yield|await|case)\b)(?:[^=,]|(?>(?<=[=!])=|=(?==)))+(?:&&|\|\||\?\??|:)")  # What may stand in front of a value that nobody takes.
MOST = 500_000  # Pairs of a name and what it may have been given that are looked at in one file.
TAKEN = re.compile(r"(?P<marks>(?:(?:public|private|protected|readonly|override)\s+)*)(?P<name>[A-Za-z_$][\w$]*)(?![\w$]|\s*\.)")


class Holder(NamedTuple):
    """What has a value of the program: a `name` of a file, a `member` of a class, what a file hands `out`, a `pattern` that takes the value apart, or the
    function that is `written` where it is used."""
    how: str
    name: str
    start: int
    end: int = 0
    within: tuple[str, ...] = ()  # Under which name an object has the function,
    kind: str = ""  # and which type of Go.
    asked: bool = False  # Whether it gives the value without being called, as a getter does.


def word(code: _scanned_code.Code, at: int) -> str:
    """The word that ends here, unless it is a member of something."""
    found = WORD.search(code.bare, max(0, at - 60), at)
    return found[0] if found and code.bare[found.start() - 1:found.start()] != "." else ""


@functools.cache
def reached(code: _scanned_code.Code, name: str) -> dict[int, list[int]] | None:
    """Where else a name stands to which it can bring what it is given at each place, by that place, and by -1 where nothing in the file gives it anything. None
    for a file with too many of both."""
    found, todo, there, steps = defaultdict(list), sorted(_meanings.mentions(code, name), key=lambda one: -one.first), [], 0
    for start in code.words.get(name, ()):
        while todo and todo[-1].first <= start:
            there.append(todo.pop())
        there = [one for one in there if start < one.last]
        if (steps := steps + len(there)) > MOST:
            return None
        for one in _meanings.near(code, name, start, there) or [None]:
            found[-1 if one is None else one.start].append(start)
    return found


@functools.cache
def exported(code: _scanned_code.Code, start: int) -> bool:
    """Whether a script may hand out the name that it declares here: `export let app;`, `export const { app } = make()`."""
    *_, last = 0, *(one.end() for one in EXPORTED.finditer(code.bare, max(0, start - 4000), start))
    return last > 0 and ";" not in code.bare[last:start]


def _listed(code: _scanned_code.Code, opening: int) -> bool:
    """Whether this brace of Go holds an entry of a list or a map, whose type stands in front of the whole: `[]mount{{users, "/users"}}`."""
    outer = opening
    while code.outer[outer] is not None and code.bare[before(code, outer) - 1] in "{,:":
        outer = code.outer[outer]
    return outer != opening and bool(re.match(r"[\w\]}]", code.bare[outer - 1:outer]))


def _begins(code: _scanned_code.Code, start: int) -> bool:
    """Whether a statement begins here."""
    bare, at, inner = code.bare, before(code, start), next(code.around(start), None)
    sign, front, parted = bare[at - 1:at], word(code, at), "\n" in bare[at:start]
    if code.python:
        return inner is None and not bare[bare.rfind("\n", 0, start) + 1:start].strip() and sign != "\\"
    if inner is not None and (bare[inner] != "{" or code.suffix == ".go" and _listed(code, inner)):
        return False
    return sign in ("", *";{}") or front in ("else", "do") or parted and sign not in tuple("=([,:?&|+-*/<>%^!~.") and front not in _meanings.OPERANDS


def alone(code: _scanned_code.Code, start: int) -> bool:
    """Whether nothing takes the value of what begins here. A script can say on the same line when it wants it: `if (dev) app.use(log);`, `dev && app.use(log);`."""
    bare, at, inner = code.bare, before(code, start), next(code.around(start), None)
    if _begins(code, start) or not code.script or inner is not None and bare[inner] != "{":
        return _begins(code, start)
    if bare[at - 1] == ")":
        return bool(ASKED.search(bare, max(0, (opening := code.opening.get(at - 1, 0)) - 20), opening))
    first = max(bare.rfind("\n", 0, at), -1 if inner is None else inner) + 1
    ahead = code.flat(first, at)
    begins = behind(code, first + max(ahead.rfind(sign) for sign in ";}") + 1)
    return word(code, at) == "void" or bool(WHEN.fullmatch(ahead, begins - first)) and _begins(code, begins)


def givers(code: _scanned_code.Code, at: int, arrow: int | None = None) -> list[Holder]:
    """What has the function around a place, or the one whose arrow stands at another: none where that is not certain."""
    return _python(code, _constants.block_around(code, at)[0]) if code.python else _go(code, at) if code.suffix == ".go" else _script(code, at, arrow)


def holding(code: _scanned_code.Code, at: int) -> list[Holder]:
    """What has the function that takes something under the name which stands here."""
    bare, opening = code.bare, next((one for one in code.around(at) if code.bare[one] == "("), None)
    if opening is None:
        alone_ = re.compile(r"[\w$]+\s*(?==>)").match(bare, at) if code.script else None
        return _script(code, alone_.end() + 2, alone_.end()) if alone_ else []
    if code.python:
        return _python(code, bare.rfind("\n", 0, opening) + 1)
    last = _meanings.ends(code, opening)
    body = code.opening.get(last - 1 if code.suffix == ".go" else last) if last is not None else None
    if code.suffix == ".go":
        return _go(code, body + 1) if body is not None else []
    after = behind(code, code.closing[opening] + 1)
    arrow = after if bare.startswith("=>", after) else before(code, body) - 2 if body is not None and bare[:body].rstrip().endswith("=>") else None
    return _script(code, body + 1 if body is not None else behind(code, arrow + 2), arrow) if body is not None or arrow is not None else []


def _python(code: _scanned_code.Code, start: int) -> list[Holder]:
    if not (named := _meanings.DEFINED.match(code.bare, start)):
        return []
    held = _constants.block_around(code, named.start("name"))[2].startswith("class")
    return [Holder("member" if held else "name", named["name"], *named.span("name"), asked=held and bool(PROPERTY.search(code.bare, _scanned_code.first_mark(code, start), start)))]


def _go(code: _scanned_code.Code, at: int) -> list[Holder]:
    for opening in (one for one in code.around(at) if code.bare[one] == "{"):
        line = code.bare.rfind("\n", 0, opening) + 1
        while (close := behind(code, line)) in code.opening and code.bare[close] == ")":  # What it takes stands on lines of its own.
            line = code.bare.rfind("\n", 0, code.opening[close]) + 1
        for made in GO.finditer(code.bare, line, opening):
            if _meanings.ends(code, made.start("open" if made["name"] else "inline")) == code.closing[opening] + 1:
                kind = re.search(r"(\w+)\s*(?:\[.*\]\s*)?\)\s*\Z", made["type"] or "")
                return [Holder("member" if made["type"] else "name", made["name"], *made.span("name"), kind=kind[1] if kind else "") if made["name"] else Holder("written", "", made.start(), code.closing[opening] + 1)]
    return []


def _script(code: _scanned_code.Code, at: int, arrow: int | None) -> list[Holder]:
    bare, tail = code.bare, arrow
    if arrow is not None:
        body = behind(code, arrow + 2)
        last = code.closing[body] + 1 if bare[body:body + 1] == "{" and body in code.closing else code.until(body)
    else:
        opening, close = _meanings.function_around(code, at)
        if (opening, close) == _meanings.WHOLE:
            return []
        tail, last = before(code, opening), close + 1
        tail = arrow = tail - 2 if bare[tail - 2:tail] == "=>" else None
        tail = before(code, opening) if arrow is None else arrow
    tail = before(code, tail)
    if typed := _meanings.RESULT.search(bare, max(0, tail - 200), tail):
        tail = typed.start()
    one = WORD.search(bare, max(0, tail - 60), tail)
    takes = code.opening.get(tail - 1) if bare[tail - 1] == ")" else one.start() if one and arrow is not None else None
    if takes is None:
        return []
    front = before(code, takes)
    if arrow is not None:
        return [Holder("written", "", front - 5 if word(code, front) == "async" else takes, last)]
    if not (named := WORD.search(bare, max(0, front - 80), front)) or bare[named.start() - 1:named.start()] == "#":
        return []
    if named[0] == "constructor":  # Whoever makes one of the class calls it.
        around = next(code.around(named.start()), 0)
        kind = re.compile(r"class(?:\s+(?!extends\b|implements\b)(?P<name>[\w$]+))?").search(bare, made.start() if (made := _meanings.CLASSED.search(bare, max(0, around - 300), around)) else around, around)
        return _written(code, kind.start(), kind if kind["name"] else None, code.closing[around] + 1) if kind else []
    begins = named.start()
    if named[0] != "function":
        begins = before(code, begins)
        begins = before(code, begins - 1) if bare[begins - 1:begins] == "*" else begins
        if word(code, begins) != "function":
            return _method(code, named)
        begins -= len("function")
    ahead = before(code, begins)
    return _written(code, ahead - 5 if word(code, ahead) == "async" else begins, re.compile(r"(?P<name>[\w$]+)").match(bare, named.start()) if named[0] != "function" else None, last)


def _written(code: _scanned_code.Code, begins: int, named: re.Match[str] | None, last: int) -> list[Holder]:
    """What has a function or a class of a script that begins here, with the name that it may have."""
    lead = word(code, before(code, begins))
    found = [Holder("out", "default", begins)] if lead == "default" else []
    if named and (lead in ("export", "default") or _begins(code, begins)):
        return [*found, Holder("name", named["name"], *named.span("name")), *([Holder("out", named["name"], begins)] if lead == "export" else [])]
    return found or [Holder("written", "", begins, last)]


def _method(code: _scanned_code.Code, named: re.Match[str]) -> list[Holder]:
    """A method of a class or of an object: `create() { … return app; }`."""
    inner = next(code.around(named.start()), None)
    if inner is None or code.bare[inner] != "{":
        return []
    asked = word(code, before(code, named.start())) == "get"
    if _meanings.CLASSED.search(code.bare, max(0, inner - 300), inner):
        return [Holder("member", named[0], *named.span(), asked=asked)]
    return [Holder("written", "", inner, code.closing[inner] + 1, (named[0],), asked)] if inner in _meanings.literal(code, inner + 1)[0] else []


def takers(code: _scanned_code.Code, at: int, number: int, key: str) -> list[Holder]:
    """What the function or the class that is written here calls the argument of a number, or of a name: none where that is not certain."""
    bare, opening = code.bare, bare_open(code, at)
    if opening is None:
        lone = ALONE.match(bare, at)
        return [Holder("name", lone["name"], *lone.span("name"))] if lone and not number else []
    spans = code.parts(opening)
    spans = spans[1:] if code.python and spans and re.fullmatch(r"(?:self|cls)", bare[slice(*spans[0])]) else spans
    if key:
        number = next((place for place, one in enumerate(spans) if re.compile(rf"{key}\b").match(bare, one[0])), len(spans))
    if number >= len(spans):
        return []
    start, end = spans[number]
    if bare[start] == "{" and code.script:
        return [Holder("pattern", "", start)]
    if not (named := TAKEN.match(bare, start, end)):
        return []
    return [Holder("name", named["name"], *named.span("name")), *([Holder("member", named["name"], *named.span("name"))] if named["marks"] else [])]


def bare_open(code: _scanned_code.Code, at: int) -> int | None:
    """Where the parameters open of the function or the class that is written here, None where it has none in brackets."""
    if code.suffix == ".go":
        made = _go_names.FUNCTION.match(code.bare, at)
        opening = made.start("open") if made else code.bare.find("(", at)
    elif kind := _script_names.CLASS.match(code.bare, at):
        made = MADE[".py" if code.python else ""].search(code.bare, kind.end(), at + len(code.block(at)))
        opening = made.start("open") if made else -1
    else:
        opening = -1 if ALONE.match(code.bare, at) else code.bare.find("(", at)
    return opening if opening in code.closing else None
