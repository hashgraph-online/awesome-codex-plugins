"""Where a file that is too big to read at once would split: groups of definitions that use one another more than the rest."""

from __future__ import annotations

import ast
from bisect import bisect_right
from collections import Counter, defaultdict
from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass, field
import heapq
from itertools import accumulate
import math
from pathlib import PurePosixPath
import re
import warnings

from ..changes import changed_file as _changed_file
from ..changes import leftover_comments as _leftover_comments
from ..pull_requests import merge_loss as _merge_loss
from .code_search import STYLES, defined
from .request_words import COMMON, stem, stems

PART = 30_000  # Bytes that a part may hold, so that it stays readable at once with its imports and what it will still grow by.
FEW = 2  # Definitions below which there is nothing to sort.
NAMESAKES = 4  # Definitions of one name that a use of it may mean.
OFTEN = 50  # Definitions past which a word in their names sets none of them apart.
NESTED = .6  # The share of a file in one class from which that class is what has to split.
NAME = re.compile(r"[A-Za-z_$][\w$]*")
OPENS = re.compile(r"\s*(?:[\w@]+\s+)*(?!(?:if|for|while|switch|catch|return|await|new|super|function|import)\b)([A-Za-z_$#][\w$]*)\s*(?:<[^()]*>)?\($")  # Parameters on lines of their own.
# What a class or an object holds in JavaScript: `private save = (…) => {`, `title: string;`, `run: async () => {`.
MEMBER = re.compile(r"\s*(?:(?:private|public|protected|static|readonly|override|declare|accessor)\s+)*([A-Za-z_$#][\w$]*)\s*(?:[?!]\s*)?(?:=(?![=>])|:(?!:))")
SCRIPT = frozenset({".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte"})
HOLDS = re.compile(r"(?:\w+\s+)*(?:impl(?:<[^{]*?>)?\s+(?:[\w:<>', ]+\s+for\s+)?|namespace\s+|extension\s+|record\s+|object\s+|actor\s+|mod\s+|macro_rules!\s*)([A-Za-z_][\w.]*)")
# What holds definitions that could stand elsewhere: a class or the like, or an object. Those inside a function share what it holds.
ENTERED = re.compile(r"\b(?:class|struct|interface|trait|impl|namespace|module|object|extension|actor|record|enum|protocol|mod)\b(?!.*=>)")
OBJECT = re.compile(r"(?:[=(:,]|\bdefault|\breturn)\s*\{\s*$")
# An object that a call is given. A function that takes one apart looks much the same.
GIVEN = re.compile(r"(?<![\w$.])(?<!\bfunction )(?<!\* )(?!(?:async|function)\b)[\w$.]+\s*(?:<[^()]*>)?\((?:[^()]*,)?\s*\{\s*$")
# What stands before a definition and belongs to it: a decorator, an attribute, a comment of SQL, what a template of C++ is for.
MARK = re.compile(r"\s*(?:@[\w.:]+|#!?(?=\[)|(?P<square>)(?=\[)|template\s*(?=<)|--\s[^\n]*)")
SQUARE = frozenset({".cs", ".fs", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".ps1", ".psm1"})  # Languages whose attributes begin with a bracket.
# The head of a definition is read up to its body, and the brackets in it are passed over.
HEAD = re.compile(r"[A-Za-z_$][\w$]*|::|->|=>|[=!]=|[^\s\w]")
OPENING, CLOSING = frozenset("([{<"), frozenset(")]}>")
# Words before a bracket or a body that are no name.
NO_NAMES = frozenset("""if else for foreach while do switch case catch try finally return throw await yield new delete super base import using lock fixed when guard defer repeat
    public private protected internal static final const readonly abstract override virtual sealed async inline extern unsafe default operator required""".split())
NO_DEFINITION = re.compile(r"\s*(?:#\s*(?:if|else|elif|end|ifdef|ifndef|endif|region|endregion|pragma|undef|include|import|nullable|warning|error|line)"
                           r"|use|using|import|include|export|package|friend)\b")
APART = frozenset({"private", "protected", "public"})  # What Rails writes above definitions that it moves further in.
# Lines that go on with the statement above them, or close it, though they stand no further in.
GOES_ON = re.compile(r"\s*(?:[)\]}{.,;:?|&+*/=<>-]|(?:end|else|elif|elsif|catch|except|finally|rescue|ensure|when|where|then|do|in)\b)")
BY_WORD = frozenset({".rb", ".ex", ".exs", ".lua"})  # Languages that close a body with a word rather than a bracket.
# What a script is read by, outside of a template string and in one: its code may hold strings, brackets and more templates. A backslash outside of
# strings stands in the text of a page.
IN_CODE = re.compile("|".join((_changed_file._SLASHED, rf"(?P<pattern>{_changed_file._PATTERN.replace('(?<=return)', '(?<=return)|(?<==>)')})", _changed_file._DOUBLE, _changed_file._SINGLE,
                               r"\\.", "[`{}]")), re.DOTALL)
IN_TEXT = re.compile(r"\\.|`|\$\{", re.DOTALL)
OUTDENTED = re.compile(r"\s*(?:[#;,]|(?:public|private|protected|signals|slots)\b[^;{(]*:\s*$)")  # What may stand further out than the class it is in.
# Strings in Rust may go on over many lines and hold code. What else may hold a quote is there to be passed over.
RUST = re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:\\[^\n']{1,10}|[^'\\\n])'|(?P<text>\bb?r(?P<marks>#*)".*?"(?P=marks)|"(?:\\.|[^"\\])*")""", re.DOTALL)


@dataclass(frozen=True)
class Block:
    """A definition with the comments above it: its lines from `first` up to `last`, counted from 0."""
    name: str
    first: int
    last: int


@dataclass
class Part:
    """Definitions that would make a file of their own."""
    about: list[str]
    blocks: list[Block]
    text: str
    uses: dict[int, int] = field(default_factory=dict)  # How often it uses each other part.

    def lines(self) -> list[tuple[int, int]]:
        """Where its definitions stand now, counted from 1, with neighbours taken together."""
        spans: list[tuple[int, int]] = []
        for block in self.blocks:
            if spans and spans[-1][1] == block.first:
                spans[-1] = spans[-1][0], block.last
            else:
                spans.append((block.first + 1, block.last))
        return spans


@dataclass
class Plan:
    parts: list[Part]
    rest: Part  # What stands above, below and between the definitions, or outside the class they are in, and stays where it is.
    inside: str  # The class that holds nearly all of the file, or "".
    shared: list[str]  # What most parts use, and so belongs in a place of its own or stays.
    kept: float  # The share of all uses that stay within a part.
    begins: list[int]  # How many bytes stand before each line of the file.

    def size(self, block: Block) -> int:
        return self.begins[block.last] - self.begins[block.first]

    def find(self, at: int) -> tuple[int, int]:
        """The part, counted from 1, that takes what stands so many bytes into the file, or 0 for the rest, and how far into that part."""
        line = bisect_right(self.begins, at) - 1
        for number, part in enumerate([self.rest, *self.parts]):
            before = 0
            for block in part.blocks:
                if block.first <= line < block.last:
                    return number, before + self.begins[line] - self.begins[block.first]
                before += self.size(block)
        return 0, 0


def _python(text: str) -> Iterator[tuple[int, int, str]]:
    """Each statement of a Python file, or of a class in it, with its line, its indentation and the name it defines, or ""."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(text)
    bodies = [tree.body]
    while bodies:
        for node in bodies.pop():
            first, name = node.lineno, ""
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first, name = min([node.lineno, *(item.lineno for item in node.decorator_list)]), node.name
                if isinstance(node, ast.ClassDef):
                    bodies.append(node.body)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                target = node.targets[0] if isinstance(node, ast.Assign) else node.target
                target = target.elts[0] if isinstance(target, ast.Tuple) and target.elts else target
                name = target.id if isinstance(target, ast.Name) else ""
            yield first - 1, node.col_offset, name


def _others(bare: list[str], quoted: set[int], script: bool) -> Iterator[tuple[int, int, str]]:
    """The definitions in a language that is read by its lines, in the same way."""
    for number, line in enumerate(bare):
        if number + 1 in quoted or not line.strip():
            continue
        opens = HOLDS.match(line) or OPENS.fullmatch(line.rstrip()) or (script and MEMBER.match(line)) if len(line) < _merge_loss.LONG else None
        name = defined(line)[0] or (opens[1] if opens else "")
        if name in ("const", "var", "type"):  # In Go, a group that is called after the first thing it holds.
            name = next((found[0] for below in bare[number + 1:number + 20] if (found := NAME.search(below))), name)
        if name:
            yield number, len(line) - len(line.lstrip()), name


def _balance(line: str) -> int:
    """How many more brackets a line opens than it closes."""
    return sum(map(line.count, "([{")) - sum(map(line.count, ")]}"))


def _even(bare: list[str]) -> Iterator[str]:
    """The lines of a Ruby file with those further in below a `private` moved back to where the definitions above it stand."""
    at = step = None
    for line in bare:
        inward = len(line) - len(line.lstrip())
        if line.strip() in APART:
            at, step = inward, None
        elif line.strip() and at is not None:
            if inward < at:
                at = step = None
            elif step is None:  # The first definition below it tells. Most people write none further in.
                step = inward - at
        yield line[min(step or 0, inward):]


def _marks(statement: str, suffix: str) -> int:
    """Where the decorators, attributes and the like end that a statement begins with."""
    at = 0
    while (found := MARK.match(statement, at)) and (found["square"] is None or suffix in SQUARE):
        at = found.end()
        while statement[at:at + 1] in ("(", "[", "<"):
            pair, depth = ("<", ">") if statement[at] == "<" else ("([{", ")]}"), 0
            for at in range(at, len(statement)):
                depth += (statement[at] in pair[0]) - (statement[at] in pair[1])
                if not depth:
                    break
            at += 1
    return at


def _called(statement: str, member: bool, suffix: str) -> str:
    """The name that a definition gives whose first line alone does not tell, such as a method with its parameters on many lines, or "".

    Outside of a class it needs a body, or a value of many lines as in `app.use = function (…) {`, because a call looks the same otherwise.
    """
    name = last = ""
    depth = dots = 0
    if NO_DEFINITION.match(statement):
        return ""
    for found in HEAD.finditer(statement, _marks(statement, suffix)):
        token = found[0]
        if not depth:
            if token in {"{", "=>", "=", ";"}:
                member = member or token in {"{", "=>"} and bool(name) or token == "=" and dots > 0 and last != "exports" and "\n" in statement.strip()
                break
            if token == "(":
                name = name or last
            elif NAME.fullmatch(token) and not name:
                last = "" if token in NO_NAMES else token.lstrip("$")
            dots += token == "."
        depth += (token in OPENING) - (token in CLOSING)
    return (name or last) if member else ""


def _statements(bare: list[str], quoted: set[int], named: Mapping[int, str], span: range, depth: int, by_word: bool) -> Iterator[tuple[int, str]]:
    """What stands as far in as the `named` definitions, with its line and its name, or "" where the line does not tell it."""
    held, body = 0, False
    for number in span:
        line = bare[number]
        if number in named:
            yield number, named[number]
            held, body = 0, False
        elif held <= 0 and line.strip() and number + 1 not in quoted:
            if len(line) - len(line.lstrip()) > depth:
                body = by_word
            elif GOES_ON.match(line):
                body = False
            elif not body:
                yield number, ""
        held = max(0, held + _balance(line))


def _closes(bare: list[str], quoted: set[int], first: int, last: int, depth: int) -> int:
    """The line after the last one of a class whose members stand so far in, from the `first` of them on."""
    held = 0
    for number in range(first, last):
        line = bare[number]
        if held <= 0 and line.strip() and number + 1 not in quoted and len(line) - len(line.lstrip()) < depth and not OUTDENTED.match(line):
            return number
        held = max(0, held + _balance(line))
    return last


def _goes_with(statement: str, name: str, names: Collection[str]) -> bool:
    """Whether a statement below a definition only exports it, or sets something on it as in `Desk.title = "Desk"`. Of the `names` defined there it holds no other."""
    return bool(re.match(rf"\s*(?:export\b|(?:module\.)?exports\b|{re.escape(name)}\.[\w.]+\s*=(?!=))", statement)) and {*NAME.findall(statement)} & {*names} == {name}


def _cut(items: list[tuple[int, str]], bare: list[str], notes: Mapping[int, _changed_file.Note], start: int, end: int, suffix: str) -> Iterator[tuple[Block, int]]:
    """The definitions among the statements of a level, each from the comments above it to the next statement that is not a part of it, with its own line."""
    names = {name for _, name in items if name}
    tops = [*(above(bare, notes, first, start, suffix) for first, _ in items), end]
    at = 0
    while at < len(items):
        first, name = items[at]
        after = at + 1
        while name and after < len(items) and not items[after][1] and _goes_with("\n".join(bare[items[after][0]:tops[after + 1]]), name, names):
            after += 1
        if name:
            yield Block(name, tops[at], tops[after]), first
        at = after


def _first(bare: list[str], quoted: set[int], line: int, last: int, by_word: bool) -> int:
    """The line of the first member of the class on a line, or `last` where it has none."""
    opened = line if by_word else next((at for at in range(line, last) if "{" in bare[at]), last)
    return next((at for at in range(opened + 1, last) if bare[at].strip() and at + 1 not in quoted and not GOES_ON.match(bare[at]) and not OUTDENTED.match(bare[at])), last)


def _enters(bare: list[str], line: int, last: int) -> bool:
    """Whether what begins on a line holds definitions that could stand elsewhere: a class or an object, but not a function that takes one apart."""
    if ENTERED.search(bare[line]):
        return True
    if not OBJECT.search(bare[line]):
        return False
    closing = next((text.strip() for text in reversed(bare[line:last]) if text.strip()), "")
    return _balance(bare[line]) < 2 or bool(GIVEN.search(bare[line])) and closing.startswith("})")


def _blank(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def _plain_script(text: str) -> str:
    """A script with a blank for each letter in its template strings and patterns."""
    open_: list[int] = []  # For each one that has begun, how many brackets are open in its code, or -1 in its text.
    parts, done, at, begins = [], 0, 0, 0
    while found := (IN_TEXT if open_ and open_[-1] < 0 else IN_CODE).search(text, at):
        held, at = found[0], found.end()
        if held == "${":
            open_[-1] = 0
        elif held == "`" and open_ and open_[-1] < 0:
            open_.pop()
            if not open_:
                parts += [text[done:begins], _blank(text[begins:at - 1])]
                done = at - 1
        elif held == "`":
            begins = begins if open_ else at
            open_.append(-1)
        elif open_ and held in "{}":
            open_[-1] += 1 if held == "{" else -1
        elif not open_ and (found["pattern"] or held[0] == "\\"):
            held = held.lstrip()  # A pattern may stand on the next line.
            parts += [text[done:at - len(held)], _blank(held) if held[0] == "\\" else f"/{_blank(held[1:-1])}/"]
            done = at
    return "".join(parts) + text[done:]


def blocks(path: str, text: str) -> tuple[list[Block], list[str], str]:
    """The definitions that share a file or the one class that fills it, the file's bare code, and that class."""
    suffix = PurePosixPath(path).suffix.lower()
    if suffix == ".rs":
        text = RUST.sub(lambda found: _blank(found[0]) if found["text"] else found[0], text)
    elif suffix in SCRIPT:
        text = _plain_script(text)
    lines = text.split("\n")
    bare, notes, quoted = _changed_file.lex_lines(lines, suffix)
    # A line with a whole string in it says what it defines, unlike one that a string goes on into.
    quoted = {number for number in quoted if not bare[number - 1][len(lines[number - 1]) - len(lines[number - 1].lstrip()):][:1].strip()}
    bare = [*_even(bare)] if suffix == ".rb" else bare
    parsed, by_word = suffix in _changed_file.PYTHON, suffix in BY_WORD
    if suffix in STYLES:
        return [], bare, ""
    try:
        found = sorted(_python(text)) if parsed else [*_others(bare, quoted, suffix in SCRIPT)]
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        found, parsed = [*_others(bare, quoted, False)], False

    def cut(level: int, start: int, begins: int, end: int, member: bool) -> list[tuple[Block, int]]:
        items = [(first, name) for first, depth, name in found if begins <= first < end and depth == level]
        if not parsed:
            items = [*_statements(bare, quoted, dict(items), range(begins, end), level, by_word)]
        if not parsed and not by_word:
            ends = [*(first for first, _ in items[1:]), end]
            items = [(first, name or _called("\n".join(bare[first:last]), member, suffix)) for (first, name), last in zip(items, ends)]
        return [*_cut(items, bare, notes, start, end, suffix)]

    start, end, inside = 0, len(bare), ""
    level = min((depth for _, depth, name in found if name), default=0)
    chosen = here = cut(level, start, start, end, False)
    while here:
        widest, line = max(here, key=lambda item: item[0].last - item[0].first)
        if widest.last - widest.first <= NESTED * (end - start) or not _enters(bare, line, widest.last):
            break
        deeper = [(first, depth) for first, depth, name in found if line < first < widest.last and depth > level and (name or parsed)]
        first = deeper[0][0] if parsed and deeper else _first(bare, quoted, line, widest.last, by_word)
        if first == widest.last:
            break
        level = min([len(bare[first]) - len(bare[first].lstrip()), *(depth for _, depth in deeper)])
        start, end = line + 1, _closes(bare, quoted, first, widest.last, level)
        here = cut(level, start, first, end, True)
        if len(here) >= FEW:  # Else it may be a namespace around the class.
            chosen, inside = here, widest.name
    return [block for block, _ in chosen], bare, inside


def above(bare: list[str], notes: Mapping[int, _changed_file.Note], first: int, start: int, suffix: str) -> int:
    """Where the comments and decorators above a definition begin, some of which go over several lines. A decorator may also stand before another one."""
    while first > start:
        at, depth = first - 1, 0
        if note := notes.get(first):
            if not note.whole:
                break
        else:
            while (depth := depth - _balance(bare[at])) > 0 and at > start:
                at -= 1
            statement = "\n".join(bare[at:first]).rstrip()
            if depth or not statement or _marks(statement, suffix) < len(statement):
                break
        first = at
    return first


def _uses(found: list[Block], bare: list[str]) -> tuple[Counter[tuple[int, int]], set[int]]:
    """How often each definition uses each other one, and those that so many use that they tie nothing together."""
    owners: dict[str, list[int]] = defaultdict(list)
    for index, block in enumerate(found):
        owners[block.name].append(index)
    uses: Counter[tuple[int, int]] = Counter()
    for index, block in enumerate(found):
        for name, times in Counter(NAME.findall("\n".join(bare[block.first:block.last]))).items():
            for owner in owners.get(name, ())[:NAMESAKES] if name != block.name else ():
                uses[index, owner] += times
    users = Counter(owner for _, owner in uses)
    return uses, {owner for owner, times in users.items() if times >= max(6, .2 * len(found))}


def _grouped(found: list[Block], sizes: list[int], uses: Counter[tuple[int, int]], shared: set[int], most: int) -> list[list[int]]:
    """Join the two groups that hang together most, again and again, while the result stays small enough."""
    users = Counter(owner for _, owner in uses)
    ties: dict[int, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    said = [{word for word in stems(block.name) if word not in COMMON} for block in found]
    holds: dict[str, list[int]] = defaultdict(list)  # The definitions that have a word in their names.
    for index, words in enumerate(said):
        for word in words:
            holds[word].append(index)
    for one, other in uses:
        if one not in shared and other not in shared:
            weight = 1 / math.log2(1 + users[other])
            ties[one][other] += weight
            ties[other][one] += weight
    groups = {index: [index] for index in range(len(found))}
    home, size = [*groups], dict(enumerate(sizes))  # The group that each definition is in.

    def join(one: int, other: int) -> None:
        for member in groups[other]:
            home[member] = one
        groups[one] += groups.pop(other)
        size[one] += size.pop(other)
        said[one] |= said[other]
        for third, weight in ties.pop(other, {}).items():
            ties[third].pop(other, None)
            if third != one:
                ties[one][third] += weight
                ties[third][one] = ties[one][third]

    def pull(one: int, other: int) -> tuple[float, int, int]:
        return -ties[one][other] / math.sqrt(len(groups[one]) * len(groups[other])), one, other

    pairs = [pull(one, other) for one, row in ties.items() for other in row if one < other]
    heapq.heapify(pairs)
    while pairs:
        pair = _, one, other = heapq.heappop(pairs)
        # A pair that was joined with others since is there again with what holds it now, and one that is too big never fits again.
        if one in groups and other in groups and size[one] + size[other] <= most and pair == pull(one, other):
            join(one, other)
            for third in ties[one]:
                heapq.heappush(pairs, pull(min(one, third), max(one, third)))

    def fits(one: int, other: int) -> bool:
        return one != other and size[one] + size[other] <= most

    # What nothing ties goes by its name, and else to what stands next to it.
    for index in sorted(groups, key=lambda index: (size[index], index)):
        if size[index] >= most / 5:
            continue
        alike: dict[int, float] = defaultdict(float)
        near: dict[int, int] = {}  # How far away the next definition is that shares a word.
        for word in sorted(word for word in said[index] if len(holds[word]) <= OFTEN):
            for other in {home[at] for at in holds[word]}:
                alike[other] += fits(index, other) / len(holds[word])
            for at in holds[word]:
                near[home[at]] = min(abs(at - index), near.get(home[at], len(home)))
        beside = ([home[at] for at in (index - step, index + step) if 0 <= at < len(home) and fits(index, home[at])] for step in range(1, len(home)))
        best = max(alike, key=lambda other: (alike[other], -near[other], -other)) if any(alike.values()) else min(next(filter(None, beside), []), default=None)
        if best is not None:
            join(best, index)
    return [sorted(group) for group in groups.values()]


def _about(group: list[int], found: list[Block], everywhere: Counter[str]) -> list[str]:
    """The words that set the names in a group apart from those `everywhere` in the file."""
    here = Counter(word for index in group for word in {*stems(found[index].name)} - COMMON)
    spelled: dict[str, Counter[str]] = defaultdict(Counter)
    for index in group:
        for part in _leftover_comments.WORD.findall(found[index].name):
            spelled[stem(part.lower())][part.lower()] += 1
    ranked = sorted(here.keys() & spelled.keys(), key=lambda word: (-here[word] * math.log(1 + len(found) / everywhere[word]), word))
    return list(dict.fromkeys(spelled[word].most_common(1)[0][0] for word in ranked[:3]))


def plan(path: str, text: str, most: int = PART) -> Plan | None:
    """How a file would split into parts that can be read at once, or None where its definitions do not say."""
    found, bare, inside = blocks(path, text)
    if len(found) < FEW:
        return None
    lines = text.split("\n")
    texts = ["\n".join(lines[block.first:block.last]) + "\n" for block in found]
    uses, shared = _uses(found, bare)
    groups = sorted(_grouped(found, [len(item.encode()) for item in texts], uses, shared, most))
    if sum(sum(len(texts[index].encode()) for index in group) >= most / 5 for group in groups) < 2:
        return None
    home = {index: number for number, group in enumerate(groups) for index in group}
    everywhere = Counter(word for block in found for word in {*stems(block.name)})
    parts = [Part(_about(group, found, everywhere), [found[index] for index in group], "".join(texts[index] for index in group)) for group in groups]
    inner = 0
    for (user, owner), times in uses.items():
        if home[user] == home[owner]:
            inner += times
        elif owner not in shared:
            row = parts[home[user]].uses
            row[home[owner]] = row.get(home[owner], 0) + times
    counted = inner + sum(sum(part.uses.values()) for part in parts)
    begins = [*accumulate((len(line.encode()) + 1 for line in lines), initial=0)]
    edges = [0, *(edge for block in found for edge in (block.first, block.last)), len(lines)]
    around = [Block("", first, last) for first, last in zip(edges[::2], edges[1::2]) if first < last]
    rest = Part([], around, "".join("\n".join(lines[block.first:block.last]) + "\n" for block in around))
    return Plan(parts, rest, inside, [found[index].name for index in sorted(shared)], inner / counted if counted else 1., begins)
