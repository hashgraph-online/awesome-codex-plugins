"""Make the small mistakes that cost most: nobody asks who may do it, a query finds every row, a value stays as it came.

Names tell where one can be made, such as `requireAdmin`, `.where(…)` or `hash(…)`. So they are few, and come before
the mistakes that any line has room for."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterator
from functools import lru_cache
import re

from . import code_marks as _code_marks
from . import line_mutants as _line_mutants
from .line_mutants import Mistake

MOST = 3  # On one line.
FAR = 2_000  # Characters in which a bracket has to close.
NEAR = 200  # Characters before a call that say what it is for.
NAMED = 60  # Characters of a condition that is named.
CHECKED = _code_marks.SUFFIXES - _code_marks.QUOTED  # A compiler there refuses a value of another type.
WORDED = (".py", ".rb")  # Languages that write `and` and `or`.
WORD = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")
# Words of code that asks who may do something, or how often;
ASKS = (r"auth(?!ors?$)\w*|login|logged|permi\w*|roles?|guard\w*|secur\w*|csrf|xsrf|throttl\w*|limit\w*|polic\w*|admins?|staff|superuser|owner|access|grant\w*|allow\w*|"
        r"den(?:y|ied)|protect\w*|restrict\w*|requir\w*|valid\w*")
MARKED = re.compile(rf"{ASKS}|transaction\w*|atomic|passes")  # what may stand above a definition, also that all is kept or nothing;
WHOSE = re.compile(rf"{ASKS}|users?|me|own\w*|authors?|creator|tenants?|org\w*|teams?|members?|accounts?|customers?|sessions?|tokens?|passw\w*|expir\w*|scopes?|active|verified|"
                   r"confirmed|ban(?:ned)?|block\w*|disabled|public|private|visib\w*|hidden|published|draft|deleted|archived|paid")  # what a condition asks about;
ANSWERS = re.compile(rf"{ASKS}|verif\w*|check|compare")  # what a call is named that says yes, no or what is wrong;
CHANGES = re.compile(rf"{ANSWERS.pattern}|passw\w*|hash\w*|encrypt\w*|encod\w*|saniti\w*|escap\w*|clean|normali\w*|mask\w*|redact\w*|round|floor|ceil|digest")  # and what a value goes through.
_MARK = r"^[ \t]*({})([\w.\\]+)"
_AT = re.compile(_MARK.format("@"), re.MULTILINE)
MARK = {**dict.fromkeys((*_line_mutants.SCRIPTS, ".py", ".java", ".kt", ".kts", ".scala", ".groovy", ".dart"), _AT), ".cs": re.compile(_MARK.format(r"\["), re.MULTILINE),
        ".php": re.compile(_MARK.format(r"#\["), re.MULTILINE), ".rb": re.compile(r"^[ \t]*()((?:prepend_)?before_action|before_filter|authorize\w*|load_and_authorize_resource|protect_from_forgery|has_secure_password|validates?\w*)\b[^\n]*", re.MULTILINE)}
CLASS = re.compile(r"^[ \t]*class\s+\w+\(", re.MULTILINE)
ROUTE = re.compile(r"\.(?:get|post|put|patch|delete|all|use|head|options|GET|POST|PUT|PATCH|DELETE|Any|Handle)\(\s*([\"'`])[^\"'`\n]*\1\s*,")
ONE = r"[A-Za-z_$][\w$]*(?:\.[\w$]+)*(?:\([^()]*(?:\([^()]*\)[^()]*)*\))?"  # A name or a call.
NEXT = re.compile(rf"\s*({ONE})\s*,")
ARRAYS = re.compile(r"(?<![\w.])(?:np|numpy|jnp|cp|torch|tf|mx)$")  # Their `where` picks between two values.
STEP = re.compile(r"(?:\?\.|\.|->|(?P<static>::))\s*(?P<name>(?P<rows>(?:and_?)?where(?!\w)|filter(?:_by)?)|eq|middleware|(?:route_)?layer|requireauthorization|tofixed)\(", re.IGNORECASE)
# How a query says which rows it wants: where its conditions begin, and how one of them does.
_KEY = r"\w+\s*=(?!=)"
FINDS = {".py": (re.compile(r"(?:(?:objects|manager|query\w*|qs|\))\.a?get|\.(?:filter|exclude|filter_by|get_or_create)|\bget_(?:object|list)_or_404)\("), re.compile(_KEY)),
         ".rb": (re.compile(r"\.(?:find_by!?|where|exists\?)\("), re.compile(r"\w+:\s")), **dict.fromkeys(_line_mutants.SCRIPTS, (re.compile(r"(?<![\w$.])where\s*:\s*\{"), re.compile(r"[\w$\[]")))}
BRACKET = re.compile(r"[(\[{]|([)\]}])")
CALL = re.compile(r"(?<![\w$.])(?<!::)(?<!->)(?P<name>[A-Za-z_$][\w$]*(?:(?:\.|::|->)[A-Za-z_$][\w$]*)*[!?]?)\(")
OTHER = re.compile(r"(?:.*(?:\.|::|->))?(?:get|set|require$|new)", re.IGNORECASE)  # Calls that give something else than what they are given.
INSIDE = re.compile(r"(?:(?!\.|->|::)[^\w$\s]|\b(?:return|await|in|and|or|not|if|elif|elsif|unless|while|until|else|case|when|then|yield|assert|is|echo|puts|print|match))[ \t]*$")  # Before a call that gives a value.
ALONE = re.compile(r"\s*(?:(?:await|yield|defer|go)\s+)?$")
DEFINES = re.compile(r"\s*(?:\{|(?::\s*|->\s*)\w[\w<>\[\]|., ]*\{|throws\b)")  # What follows the parameters of a function.
VALUE = re.compile(r"[A-Za-z_$@][^=<>{}:;\n]*")
_ENDS = r"=>|(?<![=!<>])=(?![=~>])|(?<!\|)\|(?!\|)|[,;]|\?(?![.?]|->)|\b(?:if|elif|elsif|unless|while|until|guard|for|return|assert|when|else|then|do)\b"  # Between two conditions.
_SIGNS = r"(?P<open>[(\[{{])|(?P<close>[)\]}}])|(?P<join>{join})|(?P<line>\n\s*)|{ends}|{colon}"
_WORDS = r"&&|\|\||\b(?:and|or)\b"
SIGNS = re.compile(_SIGNS.format(join=r"&&|\|\|", ends=_ENDS, colon="(?<!:):(?!:)"))
OTHER_SIGNS = {".py": re.compile(_SIGNS.format(join=_WORDS, ends=_ENDS, colon=":")), ".rb": re.compile(_SIGNS.format(join=_WORDS, ends=_ENDS, colon=r":(?=\s)")),
               **dict.fromkeys((".java", ".kt", ".kts", ".scala", ".groovy", ".swift"), re.compile(_SIGNS.format(join=r"&&|\|\|", ends=f"{_ENDS}|->", colon="(?<!:):(?!:)")))}
GOES_ON = re.compile(r"\s*(?:&&|\|\||(?:and|or)\b|\??\.\w)")
SOMEBODY = re.compile(r"\W*(?:(?:and|or|not)\s+)*[\w$]+\s*(?:(?:[!=]==?|is(?:\s+not)?)\s*(?:null|nil|None|undefined))?\W*(?:and|or)?\s*")  # A condition that only asks whether there is one.
Edit = tuple[int, int, int, str, str]  # Where it is seen, where the edit starts and ends, what stands there instead, and what is then the case.


@lru_cache(maxsize=1)
def _closed(bare: str) -> dict[int, int]:
    """For each bracket that opens, where it has closed."""
    held, closed = [], {}
    for sign in BRACKET.finditer(bare):
        if not sign[1]:
            held.append(sign.start())
        elif held:
            closed[held.pop()] = sign.end()
    return closed


def _close(bare: str, at: int) -> int | None:
    """Where the bracket that opens there has closed, unless that is far away."""
    end = _closed(bare).get(at)
    return end if end and end - at <= FAR else None


def _trimmed(bare: str, start: int, stop: int) -> tuple[int, int]:
    held = bare[start:stop]
    return start + len(held) - len(held.lstrip()), max(start, stop - len(held) + len(held.rstrip()))


def _parts(bare: str, at: int, end: int) -> list[tuple[int, int]]:
    """What stands between two brackets, as the commas part it."""
    depth, begin, parts = 0, at + 1, []
    for place in range(at + 1, end):
        if not depth and bare[place] == "," or place == end - 1:
            parts.append(_trimmed(bare, begin, place))
            begin = place + 1
        depth += (bare[place] in "([{") - (bare[place] in ")]}")
    return [(start, stop) for start, stop in parts if start < stop]


def _dropped(bare: str, parts: list[tuple[int, int]], index: int) -> tuple[int, int]:
    """One of several parts with the comma after it or, for the last one on a line, before it."""
    start, stop = parts[index]
    if index + 1 < len(parts) and "\n" not in bare[stop:parts[index + 1][0]]:
        return start, parts[index + 1][0]
    if follows := re.compile(r"\s*,").match(bare, stop):
        return start, follows.end()
    return parts[index - 1][1] if index and "\n" not in bare[parts[index - 1][1]:start] else start, stop


def _says(name: str, words: re.Pattern[str]) -> bool:
    """Whether the last part of a name has one of these words, as `requireAdmin` and `is_admin` do."""
    return any(words.fullmatch(word.lower()) for word in WORD.findall(re.split(r"\.|::|->|\\", name)[-1]))


def _about(code: str, words: re.Pattern[str]) -> bool:
    return any(words.fullmatch(word.lower()) for word in WORD.findall(code))


def _without(name: str) -> str:
    name = " ".join(name.split())
    return f"without “{name if len(name) <= NAMED else f'{name[:NAMED - 1]}…'}”"


def _marks(text: str, bare: str, suffix: str) -> Iterator[Edit]:
    """What stands above a definition, alone in a class or among those it is made of."""
    for match in MARK[suffix].finditer(bare) if suffix in MARK else ():
        sign, name = match.groups()
        start = match.start(1)
        end = match.end() if suffix == ".rb" else _close(bare, match.end(1) - 1) if sign != "@" else _close(bare, match.end()) if bare[match.end():match.end() + 1] == "(" else match.end()
        asks = _says(name, MARKED) or end and name.endswith("method_decorator") and _about(bare[match.end():end], MARKED)
        if end and (suffix == ".rb" or asks and "exempt" not in name):
            yield start, start, end, "", _without(f"@{name}" if sign == "@" else name)
    for match in CLASS.finditer(bare) if suffix == ".py" else ():
        parts = _parts(bare, match.end() - 1, end) if (end := _close(bare, match.end() - 1)) else []
        for index, (start, stop) in enumerate(parts):
            if _says(bare[start:stop], MARKED) and "mixin" in bare[start:stop].lower():
                yield start, *_dropped(bare, parts, index), "", _without(bare[start:stop])


def _asked_first(text: str, bare: str, suffix: str) -> Iterator[Edit]:
    """What a route calls before the function that answers."""
    for match in ROUTE.finditer(bare) if suffix != ".py" else ():
        opened = bare.index("(", match.start())
        parts = _parts(bare, opened, end)[1:] if (end := _close(bare, opened)) else []
        if not end:  # The function that answers goes on for long.
            at = match.end()
            while found := NEXT.match(bare, at):
                parts, at = [*parts, found.span(1)], found.end()
            parts.append(_trimmed(bare, at, at + 1 + len(bare[at:]) - len(bare[at:].lstrip())))
        for index, (start, stop) in enumerate(parts[:-1]):
            if re.fullmatch(ONE, bare[start:stop]):
                yield start, *_dropped(bare, parts, index), "", _without(bare[start:stop].partition("(")[0])


def _rows(text: str, bare: str, suffix: str) -> Iterator[Edit]:
    """What a chain of calls does on its way, such as which rows it takes or who may pass, and what a query asks for."""
    begins, one = FINDS.get(suffix, (None, None))
    apart = set()  # Where conditions stand that can go one at a time.
    for match in begins.finditer(bare) if begins else ():
        parts = _parts(bare, match.end() - 1, end) if (end := _close(bare, match.end() - 1)) else []
        for index, (start, stop) in enumerate(parts):
            if len(parts) > 1 and one.match(bare, start):
                apart.add(match.end())
                yield start, *_dropped(bare, parts, index), "", _without(text[start:stop])
        if suffix in _line_mutants.SCRIPTS and end and match.end() not in apart:
            yield match.start(), match.start(), end + (bare[end:end + 1] == ","), "", _without("where")
    for match in STEP.finditer(bare):
        end = _close(bare, match.end() - 1)
        if not end or match.end() in apart or not match["rows"] and suffix in WORDED or suffix == ".py" and end == match.end() + 1 or match["static"] and suffix != ".php" or match["name"] == "eq" and suffix not in _line_mutants.SCRIPTS:
            continue
        if suffix == ".py" and ARRAYS.search(bare, max(0, match.start() - 10), match.start()):
            continue
        new = f".{match['name']}()" if suffix == ".py" else (".all" if match["name"] == "where" else ".itself") if suffix == ".rb" else "::query()" if match["static"] else ""
        yield match.start("name"), match.start(), end, new, _without(f".{match['name']}")


def _joined(bare: str, suffix: str) -> Iterator[list[tuple[int, int]]]:
    """The conditions that `and` or `or` joins to one."""
    held: list[tuple[str, int, list[tuple[int, int]]]] = []
    kind, begin, parts = "", 0, []

    def ended(at: int) -> Iterator[list[tuple[int, int]]]:
        whole = [_trimmed(bare, *span) for span in (*parts, (begin, at))] if parts else []
        if whole and all(start < stop for start, stop in whole):
            yield whole

    for sign in OTHER_SIGNS.get(suffix, SIGNS).finditer(bare):
        if sign["open"]:
            if sign[0] == "{" and suffix in _line_mutants.BARE and suffix != ".rb":  # if a && b {
                yield from ended(sign.start())
                begin, parts = sign.start(), []
            held.append((kind, begin, parts))
            kind, begin, parts = sign[0], sign.end(), []
        elif sign["close"]:
            yield from ended(sign.start())
            kind, begin, parts = held.pop() if held else ("", sign.end(), [])
        elif sign["join"]:
            parts.append((begin, sign.start()))
            begin = sign.end()
        elif sign["line"] and (kind in ("(", "[") or kind == "{" and suffix == ".py" or parts and not bare[begin:sign.start()].strip() or GOES_ON.match(bare, sign.end())):
            continue  # The condition goes on below.
        else:
            yield from ended(sign.start())
            begin, parts = sign.end(), []
    yield from ended(len(bare))


def _conditions(text: str, bare: str, suffix: str) -> Iterator[Edit]:
    """A part of a condition that asks whose it is or who may see it."""
    for parts in _joined(bare, suffix):
        for index, (start, stop) in enumerate(parts):
            if _about(bare[start:stop], WHOSE) and bare[start:stop].lstrip("( \n\t")[:1] != "<":  # Which is no condition but what a page shows.
                yield start, *((start, parts[1][0]) if not index else (parts[index - 1][1], stop)), "", _without(text[start:stop])


def _refusals(text: str, bare: str, suffix: str) -> Iterator[Edit]:
    """A check on who it is after which the code leaves."""
    rows, at = bare.split("\n"), 0
    for index, row in enumerate(rows):
        if (found := _line_mutants.refusal(rows, index, suffix)) and _about(row[found[0]:found[1]], WHOSE):
            yield at + found[0], at + found[0], at + found[1], found[2], _line_mutants.NEVER
        at += len(row) + 1


def _values(text: str, bare: str, suffix: str) -> Iterator[Edit]:
    """A value that a call would have checked or changed, as it came."""
    for match in CALL.finditer(bare):
        before = bare[max(0, match.start() - NEAR):match.start()].rpartition("\n")[2]
        if not _says(match["name"], CHANGES) or suffix in CHECKED and _says(match["name"], ANSWERS) or OTHER.match(match["name"]) or before.strip() and not INSIDE.search(before) or before.strip() in ("@", "[", "#["):
            continue
        if suffix == ".go" and re.search(r"^func\b|,\s*\w+\s*:?=\s*$", before):  # Where it begins a function or gives two values.
            continue
        if not (end := _close(bare, match.end() - 1)) or bare[end:end + 1] in tuple(".?-[(") or suffix != ".py" and DEFINES.match(bare, end):
            continue
        if ALONE.match(before) and re.match(r";|\s*$", bare[end:end + 80], re.MULTILINE):  # Without it the line is gone.
            continue
        parts = _parts(bare, match.end() - 1, end)
        if parts and VALUE.fullmatch(bare, *parts[0]) and not (suffix in CHECKED and len(parts) > 1):
            yield match.start(), match.start(), end, text[slice(*parts[0])], _without(match["name"])


def mistakes(text: str, suffix: str, lines: set[int]) -> dict[int, list[Mistake]]:
    """For each of the lines, the mistakes of this kind to try, first those that are about who may do or see something."""
    bare = _line_mutants.running(text, suffix)
    starts = [0, *(match.end() for match in re.finditer("\n", text))]
    found: dict[int, list[Mistake]] = {}
    edits = {edit for kind in (_marks, _asked_first, _rows, _conditions, _refusals, _values) for edit in kind(text, bare, suffix)}

    def rank(edit: Edit) -> tuple[int, Edit]:
        gone = text[edit[1]:edit[2]]
        return 2 if edit[4] == _line_mutants.NEVER else int(not _about(gone, WHOSE) or SOMEBODY.fullmatch(gone) is not None), edit

    for at, start, end, new, what in sorted(edits, key=rank):
        if (line := bisect_right(starts, at)) in lines and len(found.setdefault(line, [])) < MOST:
            found[line].append((what, (start, end, new)))
    return {line: made for line, made in found.items() if made}
