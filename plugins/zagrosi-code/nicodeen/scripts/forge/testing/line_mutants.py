"""Small mistakes in languages nicodeen has no parser for, made on one line of text, outside comments and strings.

One that does not compile fails the tests and so counts as noticed. That can hide a gap in the tests, never invent one."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import re

from .code_marks import KEPT, MARKUP, QUOTED, marks

BARE = frozenset({".go", ".rs", ".swift", ".rb"})  # A condition stands there without brackets.
LONGEST = 400  # Characters of a line; longer ones are generated or data.
Mistake = tuple[str, tuple[int, int, str]]  # What is then the case, and where in the text it starts, where it ends and what stands there instead.

_TEMPLATE = re.compile(r"\s*(?:<[A-Za-z!]|@[a-z]|\{\{|\{!!)")  # How a page begins that holds no `<?php`, such as Laravel's.

_KEYWORDS = ("await|case|catch|class|const|constructor|def|do|else|elsif|for|fn|foreach|fun|func|function|guard|if|import|let|lock|match|new|package|private|"
             "protected|public|require|return|static|super|switch|synchronized|unless|until|use|using|val|var|when|while")
_NAME = r"[\w$]+(?:(?:\?\.|\.|::|->|&\.)[\w$]+|\[[^\]]*\]|\([^()]*\))*"
DROPPED = re.compile(rf"(?:(?:await|defer|go|yield)\s+)?(?!(?:{_KEYWORDS})\b){_NAME}[!?]?\(.*\)\??;?"  # A call whose result goes unused,
                     r"|(?:throw|raise)\b.*"  # an error that is raised,
                     r"|(?:@?[\w$]+(?:(?:\.|::|->)[\w$]+|\[[^\]]*\])+|@\w+)\s*(?:[-+*/%|&^]|\|\||&&|\?\?|<<|>>)?=(?![=>~]).*")  # or a value that is stored.
LOGS = re.compile(r"(?:await\s+)?(?:console|log|logger|logging|slog|tracing|fmt\.Print\w*|System\.(?:out|err)|e?println!?|print|puts|p|debug|dbg!|var_dump|error_log)\b", re.IGNORECASE)
NOTHING = {".rb": "nil", ".swift": "_ = 0"}  # What stands in for a line that is gone; elsewhere a semicolon.
RUNS_ON = re.compile(r"(?:[(,\[=+\-*/%&?<.:]|=>|\|\||\s\||\breturn|\bawait)$")  # The line before one that is only part of a statement.
CASE = re.compile(r"(?:case\b.*|default\s*):$")
GOES_ON = re.compile(r"[)\],.?:&|+*/%=]|->")  # How the line after such a part begins.
BRACKETED = re.compile(r"\b(?:else)?(?:if|while)\s*\(")
CONDITION = re.compile(r"(?:^|\s)(?:els)?(?:if|unless|while|until|guard)\s+")
CONDITION_ENDS = re.compile(r"\{|=>|(?:else\s*\{|then\b|do\s*$)")
NAMES_IT = re.compile(r"(?:let|var|case)\b")  # A condition that takes a value apart cannot be turned around.
PYTHON_IF = re.compile(r"[ \t]*(?:el)?if\b[ \t]*(.+?)[ \t]*:(?!.*:)")
LEAVES = re.compile(r"(?:return|throw|raise|abort\w*|panic|continue|break|exit|die|halt|redirect\w*|fail\w*|reject|next|(?:res|reply|response|ctx|c|w|http)\.\w+)\b")
NEVER = "the check never stops anything"
RETURNED = re.compile(r"return\s+(?!(?:null|undefined|nil)\b)([^\s;].*?);?$")
OPPOSITES = {"===": "!==", "!==": "===", "==": "!=", "!=": "==", "<": "<=", "<=": "<", ">": ">=", ">=": ">", "&&": "||", "||": "&&",
             "true": "false", "false": "true", "+": "-", "-": "+", "*": "/", "/": "*"}
SWAPPED = tuple(map(re.compile, (r"(?<![=!<>])[=!]==?(?![=>])", r"(?<=\s)[<>]=?(?=\s)", r"&&|\|\|", r"\b(?:true|false)\b",
                                 r"(?<=[\w)\]\"'`] )[-+*/](?= [\w($\"'`])")))
NO_SUM = re.compile(r"class\b[^{]*$|(?:import|export)\s*\*")  # `class A < B` and `import * as x` hold no operators.
NUMBER = re.compile(r"(?<=[<>=+\-*/%] )\d{1,4}(?![\w.])|(?<=\[)\d{1,3}(?=\])")  # One that is compared, counted with or picks a place.

# Where a file that mixes code with a page or a style holds its code.
_SCRIPT = r"<script\b(?![^>]*\btype\s*=\s*[\"'](?!module|text/javascript))[^>]*>([\s\S]*?)</script>"
PARTS = {**dict.fromkeys((".vue", ".svelte"), re.compile(_SCRIPT, re.IGNORECASE)), ".astro": re.compile(rf"\A\s*---[^\n]*\n([\s\S]*?)^---|{_SCRIPT}", re.IGNORECASE | re.MULTILINE)}
PHP, _HELD = re.compile(r"<\?(?:php\b|=|(?!xml\b))", re.IGNORECASE), re.compile(r"[\"'`#/]|<<<")  # What opens it, and what begins a string or a comment there
PAGES = frozenset({".js", ".jsx", ".tsx"})
PAGE_TEXT = re.compile(r"(?<=[^=\-\s]>)[^<>{}=;()]+(?=<[/\w>]|\{)")  # Between two tags.
HANDLER = re.compile(r"(?<![\w$.-])(on[A-Z]\w*)=\{")  # What an element does on a click.
SHOWN = re.compile(rf"(?P<begins>^\s*)?(?(begins)|(?:(?<=[^=\-\s])>|\}})\s*)(?P<value>\{{)(?=\s*(?!(?:{_KEYWORDS})\b)[\w$(!`\[])")  # {total} between two tags.
TYPED = frozenset({".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte", ".astro"})
TYPE = re.compile(r"^[ \t]*(?:export\s+)?(?:declare\b|type\s+[\w$]+\s*(?=[<=])|interface\s+[\w$]+)", re.MULTILINE)
TYPE_RUNS_ON = re.compile(r"(?:[=|&,?:]|\bextends)\s*$")
TYPE_GOES_ON = re.compile(r"\s*(?:[|&?:={]|extends\b)")
SCRIPTS = TYPED | {".js", ".jsx", ".mjs", ".cjs"}
ONE_OF = re.compile(rf"(?!(?:{_KEYWORDS}|null|undefined|true|false)\b)[A-Za-z_$][\w$]*(?:\.[\w$]+)*(?:\([^()]*\))?,?")  # A name in a list, such as what a route asks first.
HOLDS = re.compile(r"\[$|(?<!\bif)(?<!\bfor)(?<!\bwhile)(?<!\bswitch)[\w$)\]>]\s*\($|(?:[=(:,\[?]|=>|&&|\|\||\breturn)\s*\{$")  # What opens a list of values: no import, no parameters.
DEFINES = re.compile(r"\b(?:function|import|export|enum|constructor)\b[^=]*$")
CHOICE = re.compile(r"(?<!\?)\?(?![?.])|(?<!:):(?![:\w])|(?<=[\w)\]]):(?!:)")  # The signs of `a ? b : c`, where `:b` may be a symbol of Ruby.
AT_ONCE = 12  # Lines of a statement that is taken out as one,
FAR = 200  # and of a part of a page.
SIGNS = re.compile(r"[(\[{)\]}]|=>|(?<![=!<>])=(?![=>])")
DECLARED = re.compile(r"\s*(?:export\s+)?(?:declare|let|const|var|private|protected|public|readonly|static|abstract)\b")  # Without a value, such a line gives a type.
NO_VALUE = re.compile(r"\{|(?:null|undefined|void|never|any|unknown|string|number|boolean|[A-Z][\w.]*(?:<.*>)?(?:\[\])?)\s*(?:[,;)=]|$)")  # A block, nothing, or the name of a type.


def _blank(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def _covered(text: str, suffix: str, strings: bool) -> str:
    at = depth = 0

    def cover(match: re.Match[str]) -> str:
        nonlocal at, depth
        found = match[0]
        if suffix == ".py":
            between, at = text[at:match.start()], match.end()
            depth += sum(map(between.count, "([{")) - sum(map(between.count, ")]}"))
        if match["kept"]:
            return found
        if match["comment"] is not None and (suffix != ".py" or found.lstrip()[:1] == "#" or depth <= 0 and not between.rstrip().endswith("\\")):
            return _blank(found)
        if match["tag"]:  # Code goes on behind the tag, in the same line.
            begin, end = match.end("tag") - match.start() + bool(match["quote"]), found.index("\n")
            return found[:begin] + marks(suffix).sub(cover, found[begin:end]) + (found[end:] if strings else re.sub(r"[^\n]", "_", found[end:]))
        if strings:
            return found
        begin = (len(match["sign"] or "") or len(found) - len(found.lstrip().lstrip("rRuU"))) + 1  # A text in brackets is an argument, however it stands there.
        end = len(found.rstrip("#") if match["sign"] else found) - 1
        if found[begin - 1] == "%":  # Of Ruby's %w[…] both brackets stay.
            begin += 1 + found[begin].isalpha()
        elif found[begin - 1] == "?":  # One letter
            end += 1
        return found[:begin] + re.sub(r"[^\n]", "_", found[begin:end]) + found[end:]

    return marks(suffix).sub(cover, text)


def _php(text: str) -> Iterator[tuple[int, int, int]]:
    """The pieces of PHP in a page: where the tag of each stands, where its code begins and where that ends, which is not at a `?>` in a string."""
    at = 0
    while opened := PHP.search(text, at):
        at, end = opened.end(), text.find("?>", opened.end())
        while (begins := _HELD.search(text, at, max(end, 0))) and (held := marks(".php").search(text, begins.start())) and held.start() < end:
            at = held.end()
            if at > end:
                end = text.find("?>", at)
        at = end if end >= 0 else len(text)
        yield opened.start(), opened.end(), at


def code(text: str, suffix: str, strings: bool = False) -> str:
    """The text with comments blanked and, unless `strings` stay, the inside of strings covered, every character in its place."""
    held = list(_php(text)) if suffix == ".php" else []
    if not held and (suffix != ".php" or not _TEMPLATE.match(text)):
        return _covered(text, suffix, strings)
    pieces, at = [], 0  # A page around pieces of code
    for start, _, end in held:
        pieces += _covered(text[at:start], ".html", strings), _covered(text[start:end], suffix, strings)
        at = end
    return "".join([*pieces, _covered(text[at:], ".html", strings)])


def long_strings(text: str, suffix: str) -> list[tuple[int, int]]:
    """Where strings begin and end that go over several lines, in a text without its comments."""
    return [match.span() for match in marks(suffix).finditer(text) if "\n" in match[0]]


def _declared(text: str, start: int) -> int:
    """Where a declaration of types that begins there ends."""
    depth = 0
    for at in range(start, len(text)):
        depth += (text[at] in "{([<") - (text[at] in "})]" or text[at] == ">" and text[at - 1] != "=")
        if depth <= 0 and (text[at] == ";" or text[at] == "\n" and not TYPE_RUNS_ON.search(text[max(start, at - 40):at]) and not TYPE_GOES_ON.match(text[at:at + 200])):
            return at
    return len(text)


def _hide(text: str, spans: Iterable[tuple[int, int]]) -> str:
    """The text with these parts of it blanked."""
    pieces, at = [], 0
    for start, end in spans:
        pieces += text[at:start], _blank(text[start:end])
        at = end
    return "".join([*pieces, text[at:]])


def _around(text: str, spans: list[tuple[int, int]]) -> str:
    """The text with all but these parts of it blanked."""
    return _hide(text, zip([0, *(end for _, end in spans)], [*(start for start, _ in spans), len(text)]))


def _types(text: str) -> Iterator[tuple[int, int]]:
    at = 0
    while match := TYPE.search(text, at):
        at = _declared(text, match.end())
        yield match.start(), at


def running(text: str, suffix: str) -> str:
    """The covered text without what never runs: the markup around scripts, the words of a page and declarations of types."""
    if suffix in MARKUP:
        text = _hide(text, (match.span() for match in re.finditer(r"<!--[\s\S]*?-->", text)))
    spans = [match.span(match.lastindex or 0) for match in PARTS[suffix].finditer(text)] if suffix in PARTS else []
    held = [(start, end) for _, start, end in _php(text)] if suffix == ".php" else []  # A few lines of PHP may come without their opening tag.
    text = _around(code(_around(text, spans) if suffix in PARTS else text, suffix), held or [(0, len(text))])
    if suffix in KEPT:
        text = _hide(text, (match.span() for match in KEPT[suffix].finditer(text)))
    if suffix in PAGES:
        text = _hide(text, (match.span() for match in PAGE_TEXT.finditer(text)))
    return _hide(text, _types(text)) if suffix in TYPED else text


def _condition(row: str, suffix: str) -> tuple[int, int] | None:
    """Where the condition of an `if` or a loop stands, when this line holds all of it."""
    bare = suffix in BARE
    if (found := (CONDITION if bare else BRACKETED).search(row)) is None:
        return None
    start, depth = found.end(), 0
    for end in range(start, len(row)):
        if not depth and (CONDITION_ENDS.match(row, end) or row[end] == "," and suffix == ".swift" if bare else row[end] == ")"):
            break
        depth += (row[end] in "([") - (row[end] in ")]")
        if bare and not depth and row[end] == ";":  # Go sets a value first: if err := f(); err != nil {
            start = end + 1
    else:
        if depth or not bare:
            return None
        end = len(row)
    start, end = start + len(row[start:end]) - len(row[start:end].lstrip()), start + len(row[start:end].rstrip())
    return (start, end) if start < end and not NAMES_IT.match(row, start) else None


def refusal(rows: list[str], index: int, suffix: str) -> tuple[int, int, str] | None:
    """The condition on which the code leaves at once, as in `if (!user) return`, and what keeps it from leaving."""
    row = rows[index]
    if suffix == ".py":
        span = found.span(1) if (found := PYTHON_IF.match(row)) else None
    else:
        span = _condition(row, suffix)
    if not span or suffix == ".go" and row[slice(*span)] == "err != nil":  # Go refuses a value that nothing reads.
        return None
    asked = row[:span[0]].split()[-1:]
    first = row[:span[0]].strip().rpartition(" ")[0] if suffix == ".rb" else ""  # raise Denied unless admin?
    if not LEAVES.match(first or re.sub(r"^[\s){:]*(?:else\b|then\b)?[\s{]*", "", row[span[1]:]) or _near(rows, index, 1)):
        return None
    stays = asked in (["unless"], ["guard"])
    return *span, str(stays) if suffix == ".py" else str(stays).lower()


def stops(rows: list[str], index: int, suffix: str) -> tuple[int, int, str] | None:
    """What `refusal` finds, unless the line below can be taken out for the same: if (!user) { and then only a throw."""
    found = refusal(rows, index, suffix)
    below = found and not rows[index][found[1]:].strip(" \t){:") and _near(rows, index, 1)
    return None if below and DROPPED.fullmatch(below) else found


def _answer(row: str, before: str) -> int | None:
    """Where the expression begins that an arrow function returns, when it begins on this line and outside brackets."""
    at = 0
    if not before.endswith("=>"):
        depth, stored, arrows = 0, -1, []
        for match in SIGNS.finditer(row):
            if match[0] in "([{":
                depth += 1
            elif match[0] in ")]}":
                depth = max(0, depth - 1)
            elif not depth and match[0] == "=>":
                arrows.append(match.end())
            elif not depth and stored < 0:
                stored = match.end()
        later = [end for end in arrows if end > stored >= 0]
        if not (found := later or ([] if DECLARED.match(row) else arrows)):
            return None
        at = found[0]
    at += len(row[at:]) - len(row[at:].lstrip())
    return at if row[at:] and not NO_VALUE.match(row, at) else None


def _expression(rows: list[str], index: int, at: int) -> int:
    """Where the expression that begins there ends, counted from the start of its line: before a bracket, comma, semicolon
    or colon of a condition that is not its own, or where nothing goes on."""
    depth, asked, above, end = 0, 0, 0, at
    for number in range(index, len(rows)):
        row = rows[number]
        for place in range(at if number == index else 0, len(row)):
            if not depth and row[place] in ")]},;":
                return end
            if not depth and (sign := CHOICE.match(row, place)):
                asked += 1 if sign[0] == "?" else -1
                if asked < 0:
                    return end
            depth += (row[place] in "([{") - (row[place] in ")]}")
            if not row[place].isspace():
                end = above + place + 1
        if row.strip() and not depth and not RUNS_ON.search(row.rstrip()) and not GOES_ON.match(_near(rows, number, 1)):
            break
        above += len(row) + 1
    return end


def _closed(rows: list[str], index: int, at: int) -> int | None:
    """Where the braces end around an expression that begins there, counted from the start of its line."""
    found = re.compile(r"\s*\}").match("\n".join(rows[index:index + FAR]), _expression(rows, index, at))
    return found.end() if found else None


def _statement(rows: list[str], index: int, first: int) -> int | None:
    """Where a call, a stored value or an error ends that begins on this line and goes on below, counted from its start."""
    end = _expression(rows, index, first)
    text = "\n".join(rows[index:index + AT_ONCE])
    if end > len(text) or text[end:end + 1] in tuple(",)]}"):
        return None
    said = re.sub(r"\s+(?=\??\.)", "", " ".join(text[first:end].split()))
    return end if DROPPED.fullmatch(said) and not LOGS.match(said) else None


def _listed(rows: list[str], index: int) -> bool:
    """Whether the bracket that is open around this line holds values, such as the arguments of a call."""
    depth = 0
    for number in range(index - 1, max(-1, index - 41), -1):
        for place in range(len(rows[number]) - 1, -1, -1):
            depth += (rows[number][place] in ")]}") - (rows[number][place] in "([{")
            if depth < 0:
                head = rows[number][:place + 1]
                return bool(HOLDS.search(head)) and not DEFINES.search(head[:-1])
    return False


def _near(rows: list[str], index: int, step: int) -> str:
    """The next line in one direction that holds code."""
    while 0 <= (index := index + step) < len(rows):
        if found := rows[index].strip():
            return found
    return ""


def _line(text: str, rows: list[str], index: int, start: int, suffix: str) -> Iterator[tuple[str, int, int, str]]:
    """(what is then the case, start, end, replacement) for one line, the grossest mistake first."""
    row = rows[index]
    body = row.strip()
    first, last = len(row) - len(row.lstrip()), len(row.rstrip())
    before, after = _near(rows, index, -1), _near(rows, index, 1)
    begins = not RUNS_ON.search(before) or CASE.match(before)
    whole = all(body.count(left) == body.count(right) for left, right in ("()", "[]", "{}")) and begins and not GOES_ON.match(after)
    if whole and DROPPED.fullmatch(body) and not LOGS.match(body):
        yield "this line is gone", first, last, NOTHING.get(suffix, ";")
    elif begins and not whole and (end := _statement(rows, index, first)):
        yield "this statement is gone", first, end, NOTHING.get(suffix, ";")
    elif suffix in SCRIPTS and before[-1:] in tuple("([{,") and ONE_OF.fullmatch(body) and (body[-1] == "," or after[:1] in tuple(")]}")) and _listed(rows, index):
        yield "this line is gone", first, last, ""
    for found in HANDLER.finditer(row) if suffix in PAGES else ():
        if end := _closed(rows, index, found.end()):
            yield f"without “{found[1]}”", found.start(), end, ""
    for found in SHOWN.finditer(row) if suffix in PAGES else ():
        if (found["begins"] is None or before[-1:] in (">", "}") and not before.endswith("=>")) and (end := _closed(rows, index, found.end())):
            yield "this value is not shown", found.start("value"), end, "{null}"
    if span := _condition(row, suffix):
        yield "the condition is turned around", *span, f"!({text[start + span[0]:start + span[1]]})"
        if stopped := stops(rows, index, suffix):
            yield NEVER, *stopped
    if whole and suffix in QUOTED and (found := RETURNED.match(body)):
        nothing = "nil" if suffix == ".rb" else "null"
        yield f"it returns {nothing}", first + found.start(1), first + found.end(1), nothing
    if suffix in SCRIPTS and not (before.endswith("=>") and HANDLER.search(before)) and (at := _answer(row, before)) is not None:
        yield "it returns null", at, _expression(rows, index, at), "null"
    for pattern in SWAPPED if not NO_SUM.match(body) else ():
        for found in pattern.finditer(row):
            yield f"“{found[0]}” is “{OPPOSITES[found[0]]}”", *found.span(), OPPOSITES[found[0]]
    for found in NUMBER.finditer(row):
        yield f"“{found[0]}” is “{int(found[0]) + 1}”", *found.span(), str(int(found[0]) + 1)


def mistakes(text: str, suffix: str, lines: set[int]) -> dict[int, list[Mistake]]:
    """For each of the lines, the mistakes to try in order."""
    rows = running(text, suffix).split("\n")
    found, start = {}, 0
    for index, row in enumerate(rows):
        if index + 1 in lines and row.strip() and len(row) <= LONGEST:
            made = [(what, (start + at, start + end, new)) for what, at, end, new in _line(text, rows, index, start, suffix)]
            if made:
                found[index + 1] = made
        start += len(row) + 1
    return found
