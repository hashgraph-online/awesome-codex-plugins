"""Read what a class or an object has under a name, and whether its file can give it another value there.

`orders.list` is certain only where all that the file does with `orders` stands on the short list of what leaves it alone: it is made, read, called, frozen or
handed out. Any other use, such as `demo(orders)` or `const all = orders`, may change it, also in a way that nobody thought of."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
import re
import sys

from . import constants as _constants
from . import meanings as _meanings
from .meanings import Unsure, before, behind
from .scanned_code import Code, first_mark

Words = tuple[str, ...]
WORD = re.compile(r"[A-Za-z_$][\w$]*")
ALONG = re.compile(r"(?:\s*[?!]?\.\s*[A-Za-z_$][\w$]*)*")
BLANK = re.compile(r"\s*")
FUNCTION = re.compile(r"(?:async\b\s*)?(?:function\b|\([^()]*(?:\([^()]*\)[^()]*)*\)\s*(?::[^={}]*)?(?:=>|\{)|[\w$]+\s*=>)|lambda\b")
KIND = re.compile(r"\s*[?!]?\s*:\s*(?P<kind>[A-Z][\w$]*)(?=\s*(?:[,;)=\n]|\Z))")
KEPT = re.compile(r"(?<![\w$.])(?:(?:private|public|protected|readonly|override)\s+)+\Z")  # A parameter that is a member as well.
FIELD = re.compile(r"(?:^|[;{}\n])\s*(?:@[\w$.]+\s*(?:\(\s*\))?\s*)*(?P<marks>(?:(?:private|public|protected|readonly|static|declare|override|async|abstract|accessor|get|set)\s+|\*\s*)*)\Z")
VALUED = re.compile(r"[=:|&<?>(,.+*/%-]\Z")  # What stands in front of a name in a member's value or type.
OWN = re.compile(r"(?<![\w$.])(?:this|self|cls)\s*[?!]?\.\s*\Z")
LISTED = re.compile(r"[\[,(]\s*\Z")
ANYTHING = re.compile(r"\bthis\s*\[[^\]\n]*\]\s*=(?!=)|\bassign\(\s*this\b|\bsetattr\(\s*self\b|\bself\s*\.\s*__dict__\b|\b__getattribute__\b")  # What can give a class a member of any name.
NAMED = re.compile(r"(?:export\s+)?(?:(?:const|let|var)\s+|(?:module\s*\.\s*)?exports\s*\.\s*)?[\w$]+")
ALONE = re.compile(r"(?:async\s+)?([\w$]+)\s*=>")  # `next => …`
HEAD = re.compile(r"(?:(?:export|default|async|unsafe|static|public|private|protected|override|pub(?:\([^)\n]*\))?)\b\s*)*"
                  r"(?:function\b\s*\*?\s*[\w$]*|(?:def|fn)\s+\w+|func(?:\s*\([^()]*\))?\s+\w+|[\w$]*)\s*(?:[<\[][^(){};]*[>\]]\s*)?(?=\()")
OPENS = re.compile(r"\s*(?::[^={};]*)?(?:=>|\{)")  # What stands behind the names that a function of a script takes.
TAKEN_AS = re.compile(r"\s*(?:\.\.\.|\*{1,2}|&)?\s*(?:mut\s+)?([\w$]+)")
PROPERTY = re.compile(r"@(?:\w+\.)*(?:property|cached_property|overload|\w+\.setter)\b")

# What leaves an object alone: it hands it out, asks what it is, or makes another one of it.
HANDED = re.compile(r"(?:(?<![\w$.])(?:module\s*\.\s*)?exports(?:\s*\.\s*[\w$]+)*\s*=|(?<![\w$.])(?:return|default|typeof|new|extends|implements|instanceof|satisfies|as|is)|\.\.\.)\Z")
SAFE = re.compile(r"(?:(?<![\w$.])(?:Object\s*\.\s*(?:freeze|keys|values|entries)|typeof|isinstance|issubclass|super)|\.\s*bind)\s*\Z")
TAKEN = re.compile(r"[ \t]*(?:from|import)\b")
OUTWARD = re.compile(r"(?:(?<![\w$.])(?:module\s*\.\s*)?exports(?:\s*\.\s*[\w$]+)*\s*=|(?<![\w$.])(?:export|default|return))\s*\Z")  # What stands in front of `{ orders, users }`.
COMPARED = re.compile(r"\s*(?:&&|[=!]==?|(?:instanceof|is)\b)")
TYPED = re.compile(r"(?:[:|&<]|->)\Z")


def body_of(code: Code, at: int) -> int | None:
    """Where the body of a class of a script opens whose name and bases end here. The braces of a type stand behind a sign: `extends Base<{ id: string }> {`."""
    while (opening := code.bare.find("{", at)) >= 0:
        if opening not in code.closing or ";" in code.bare[at:opening]:
            return None
        if code.bare[(end := before(code, opening)) - 1:end] not in tuple("<,|&:=([") and code.bare[end - 2:end] != "=>":
            return opening
        at = code.closing[opening] + 1
    return None


def _leaves(code: Code, start: int, end: int, typed: bool) -> bool:
    """Whether what stands here is an object of which its file only makes use, so that nothing can change what is in it. A class can be `typed`."""
    bare, at, inner = code.bare, before(code, start), next(code.around(start), None)
    front = bare[max(0, at - 80):at]
    if _meanings.CALLED.match(bare, end) or COMPARED.match(bare, end) or HANDED.search(front):
        return True
    if inner is not None and bare[inner] == "(" and SAFE.search(bare, max(0, inner - 40), inner):
        return True
    if inner is not None and at == inner + 1 and code.script and re.compile(r"\s+as\b[^()]*\Z").match(bare, end, code.closing[inner]):  # `(orders as any).list`
        return (along := ALONG.match(bare, code.closing[inner] + 1).end()) > code.closing[inner] + 1 and not _meanings.READERS[code.suffix](code, inner, along)
    if inner is not None and bare[inner] == "{" and bare[at - 1:at] in tuple("{,:") and OUTWARD.search(bare, max(0, inner - 80), inner):
        return True
    if not typed:
        return False
    if code.python and inner is not None:
        return bool(re.search(r"(?<!\w)class\s+\w+\s*(?:\[[^\]]*\]\s*)?\Z" if bare[inner] == "(" else r"\w\Z", bare[max(0, inner - 80):inner])) or bare[inner] == "(" and bool(TYPED.search(front))
    return bool(TYPED.search(front)) and not (bare[at - 1:at] == ":" and _meanings.literal(code, start)[0])


def changes(code: Code, name: str, given: int, typed: bool = False) -> tuple[set[Words], set[Words]]:
    """What a file may give another value behind a name which it gets at a place: `list` with `orders.list = open`, all of it, (), with `orders[name] = open`.
    And what is passed on there to code that may do so: () with `demo(orders)`."""
    gives, passes = set(), set()
    read, bare, places = _meanings.READERS[code.suffix], code.bare, code.words.get(name, ())
    said = _meanings.mentions(code, name)
    number = bisect_left(said, given, key=lambda one: one.start)
    ours = next((one for one in said[number:number + 1] if one.start == given), None)
    first, last = (ours.first, ours.last) if ours else (0, sys.maxsize)  # Other functions have names of their own,
    inner = iter(said.own[bisect_right(said.own, (first, sys.maxsize)):bisect_left(said.own, (last, 0))] if ours else ())  # also those within this one.
    hidden, until = next(inner, None), 0
    for start in places[bisect_left(places, first):bisect_left(places, last)]:
        while hidden and hidden[0] <= start:
            hidden, until = next(inner, None), max(until, hidden[1])
        at, end = before(code, start), start + len(name)
        if start == given or start < until or bare[at - 1:at] == "." and bare[at - 3:at] != "...":
            continue
        if names_entry(code, start, end) or code.python and TAKEN.match(bare, bare.rfind("\n", 0, start) + 1):
            continue
        along = ALONG.match(bare, end)
        words, end = tuple(WORD.findall(along[0])), along.end()
        if (index := behind(code, end)) in code.closing and bare[index] == "[" and "\n" not in bare[end:index]:
            if read(code, start, code.closing[index] + 1):
                gives.add(words)
        elif read(code, start, end) or _meanings._word(code, at) in ("delete", "del"):
            gives.add(words)
        elif not _leaves(code, start, end, typed and not words):
            passes.add(words)
    return gives, passes


def names_entry(code: Code, start: int, end: int) -> bool:
    """Whether a word only says what is given: `{ orders: list }`, `add(orders=list)`."""
    inner, at = next(code.around(start), None), before(code, start)
    if inner is None or code.bare[at - 1:at] not in tuple("{,("):
        return False
    return bool(code.bare[inner] == "{" and _meanings.KEY.match(code.bare, end) or code.python and code.bare[inner] == "(" and re.compile(r"\s*=(?!=)").match(code.bare, end))


def text_of(code: Code, name: str, at: int | None = None) -> str | None:
    """The text of a name as `constants.text_of` reads it, None where the file may give the object that holds it another one."""
    found, (head, *rest) = _constants.text_of(code, name, at), re.split(r"\.|::", name)
    if found is not None and code.suffix == ".go" and all((one.first, one.last) == _meanings.WHOLE for one in _meanings.near(code, head, at)) and code.elsewhere(head):
        return None  # `flag.StringVar(&prefix, …)` in another file of the package.
    if found is None or not rest or head in _constants.OWN or not (code.script or code.python) or re.search(rf"\benum\s+{re.escape(head)}\b", code.bare):
        return found
    try:
        given = _meanings.meaning(code, head, at)
    except _meanings.Unsure:
        return None
    if not given:
        return found
    value = _constants.value(code, given.end) if given.how == "assigned" else None
    if value is not None and (code.bare.startswith("Object.freeze", value) or code.bare[value] == "{" and re.compile(r"\s*as\s+const\b").match(code.bare, code.end(value) + 1)):
        return found
    gives, passes = changes(code, head, given.start, given.how == "declared")
    return None if any(rest[:len(one)] == list(one) for one in (*gives, *passes)) else found


def handed_out(code: Code, name: str) -> str | None:
    """The text that a file gives others under a name, as `constants.handed_out` reads it, None where the file may give it another one."""
    text = text_of(code, name)
    return text if text is not None or _constants.text_of(code, name) is not None else _constants.handed_out(code, name)


def members(code: Code, begins: int, end: int, name: str) -> list[tuple[str, int]]:
    """What a class gives a name in it: a `method`, a `value`, a `kind` or a parameter that is a member, `given`, each with where that begins. "" stands for
    whatever else the class does with the name than to use it."""
    found = []
    for start in (one for one in code.words.get(name, ()) if begins < one < end):
        if own := OWN.search(code.bare, max(0, start - 20), start):
            found.append(_own(code, own.start(), start, start + len(name)))
        elif code.bare[before(code, start) - 1] != ".":
            found.append((_python if code.python else _script)(code, begins, start, start + len(name)))
    return [one for one in found if one]


def _own(code: Code, front: int, start: int, after: int) -> tuple[str, int] | None:
    """What a class does with `this.list`."""
    value = _constants.value(code, after)
    if value is not None and re.compile(rf"this\s*\.\s*{re.escape(code.bare[start:after])}\s*\.\s*bind\(\s*this\s*\)").match(code.bare, value):
        return None
    if value is not None and not LISTED.search(code.bare, max(0, front - 40), front):
        return "value", value
    return ("", start) if _meanings.READERS[code.suffix](code, front, after) or _meanings._word(code, before(code, front)) in ("delete", "del") else None


def _python(code: Code, begins: int, start: int, after: int) -> tuple[str, int] | None:
    """What the body of a class of Python does with a name."""
    line, first = code.bare.rfind("\n", 0, start) + 1, code.bare.rfind("\n", 0, begins) + 1
    if _constants.block_around(code, start)[0] != first or not (given := _meanings.READERS[".py"](code, start, after)):
        return None
    if _deeper(code, line, first) or given.how == "declared" and PROPERTY.search(code.bare, first_mark(code, line), line):
        return "", start
    if given.how == "declared" and re.fullmatch(r"\s*(?:async\s+)?def\s+", code.bare[line:start]):
        return "method", line + len(BLANK.match(code.bare, line)[0])
    if given.how == "assigned" and (value := _constants.value(code, after)) is not None:
        return "value", value
    return ("kind", after) if not code.bare[line:start].strip() and _meanings.KEY.match(code.bare, after) else ("", start)


def _deeper(code: Code, line: int, first: int) -> bool:
    """Whether a line of a class stands in an `if` or the like, and not in its body itself."""
    below = code.margins[bisect_right(code.margins, (first, sys.maxsize)):]
    return len(BLANK.match(code.bare, line)[0]) > next((indent for at, indent in below if next(code.around(at), -1) < first), 0)


def _script(code: Code, begins: int, start: int, after: int) -> tuple[str, int] | None:
    """What the body of a class of a script does with a name."""
    bare, at = code.bare, before(code, start)
    if next(code.around(start), None) != begins:
        kept = KEPT.search(bare, max(0, start - 60), start)
        return ("given", after) if kept and next((one for one in code.around(start) if bare[one] == "{"), None) == begins else None
    front = start
    while front > begins + 1 and start - front < 2000 and (sign := bare[front - 1]) not in ";{}":
        front = code.opening.get(front - 1, front - 1) if sign in ")]" else front - 1
    if not (marks := FIELD.search(f";{code.flat(front, start)}")):
        return None if VALUED.search(bare, max(0, at - 1), at) or _meanings._word(code, at) in _meanings.OPERANDS else ("", start)
    value = _constants.value(code, after)
    if re.search(r"\b(?:get|set|abstract)\b", marks["marks"]):
        return "", start
    if re.compile(r"\s*\??\s*(?:<[^();]*>\s*)?\(").match(code.flat(after, min(len(bare), after + 600))):
        return "method", start
    return ("value", value) if value is not None else ("kind", after) if re.compile(r"\s*[?!]?\s*(?:[:;}]|\n)").match(bare, after) else ("", start)


def takes(code: Code, at: int) -> list[str]:
    """The names of what the function takes that begins here, without `self`. None of them where that is not clear."""
    named = NAMED.match(code.bare, at) if code.script else None
    start = at if not named or (value := _constants.value(code, named.end())) is None else value
    if alone := ALONE.match(code.bare, start):
        return [alone[1]]
    head = HEAD.match(code.bare, start)
    close = code.closing.get(head.end()) if head else None
    if close is None or code.script and not OPENS.match(code.bare, close + 1):
        return []
    found = [TAKEN_AS.match(code.bare, *span) for span in code.parts(head.end())]
    return [] if None in found else [one[1] for one in found if one[1] not in ("self", "cls")]


def leaves_out(code: Code, at: int, number: int) -> bool:
    """Whether the function that begins here makes nothing of what it is given in this place: `func list(find Finder) gin.HandlerFunc { return open }`."""
    own, end = takes(code, at)[number:number + 1], at + len(code.block(at))
    return bool(own) and sum(at <= one < end for one in (*code.words.get(own[0], ()), *(code.words.get("arguments", ()) if code.script else ()))) < 2


def replaces(code: Code, at: int, called: bool) -> bool:
    """Whether a decorator of Python that begins here makes nothing of the function below it: `def instead(other): return lambda view: other`."""
    head = HEAD.match(code.bare, at)
    if not called or not head or head.end() not in code.closing:
        return bool(head) and leaves_out(code, at, 0)
    begins, end = code.closing[head.end()], min(_meanings.python_block(code, code.bare.rfind("\n", 0, at) + 1, at), len(code.bare))
    given = [re.compile(r"lambda\b\s*(?P<takes>\w+)|(?P<name>\w+)\s*$", re.MULTILINE).match(code.bare, *span) for span in gives_back(code, at)]
    inner = given[0] and (given[0] if given[0]["takes"] else re.compile(rf"(?<![\w.])def\s+{given[0]['name']}\s*\(\s*(?P<takes>\w+)").search(code.bare, begins, end)) if len(given) == 1 else None
    return bool(inner) and sum(at <= one < end for one in code.words.get(inner["takes"], ())) < 2


def gives_back(code: Code, at: int) -> list[tuple[int, int]]:
    """From where to where each expression goes that the function which begins here gives back, without those of the functions in it."""
    named = None if FUNCTION.match(code.bare, at) or code.bare.startswith("async def", at) else re.compile(r"(?:(?:const|let|var)\s+)?[\w$]+").match(code.bare, at)
    start = at if not named or (given := _constants.value(code, named.end())) is None else given
    if arrow := re.compile(r"(?:async\s*)?(?:[\w$]+|\((?:[^()]|\([^()]*\))*\)\s*(?::[^={}]*)?)\s*=>\s*(?!\{)").match(code.bare, start):
        if code.bare[arrow.end():arrow.end() + 1] != "(" or FUNCTION.match(code.bare, arrow.end()):
            return [(arrow.end(), code.until(arrow.end()))]
        return [(arrow.end() + 1, code.end(arrow.end()))]
    if code.python:
        body = code.bare.rfind("\n", 0, start) + 1
        end = _meanings.python_block(code, body, start)
    elif (opening := _body(code, start)) is None:
        raise Unsure(code.bare[at:at + 40])
    else:
        body, end = opening, code.end(opening)
    found = [BLANK.match(code.bare, match.end()).end() for match in re.compile(r"(?<![\w$.])(?:return|yield)\b").finditer(code.bare, body, min(end, len(code.bare)))
             if (_constants.block_around(code, match.start())[0] if code.python else _meanings.function_around(code, match.start())[0]) == body]
    return [(begins, code.until(begins)) for begins in found]


def _body(code: Code, start: int) -> int | None:
    """Where the body of the function opens that begins here."""
    if alone := re.compile(r"(?:async\s+)?[\w$]+\s*=>\s*(?=\{)").match(code.bare, start):
        return alone.end() if alone.end() in code.closing else None
    takes = re.compile(r"(?:async\s+)?(?:function\b\s*\*?\s*)?[\w$]*\s*(?:<[^(){};]*>\s*)?(?=\()").match(code.bare, start)
    at = behind(code, code.closing[takes.end()] + 1) if takes and takes.end() in code.closing else -1
    while at >= 0 and (step := re.compile(r"[;{(\[]").search(code.bare, at)) and step[0] != ";":
        after = behind(code, code.closing.get(step.start(), len(code.bare)) + 1)
        if step[0] == "{" and code.bare[after:after + 1] not in tuple("{>|&[="):
            return step.start()
        at = after
    return None
