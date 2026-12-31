"""Small mistakes for changed Python lines: operator, constant, condition and return swaps, then statement mutants.

A statement mutant drops a call, deletes a statement, empties a loop or swaps two statements. Edits are made in the
source text at AST and token positions, so formatting and line numbers survive. Listing mutants is cheap; `build` makes
one mutated file and reports whether it still compiles.
"""

from __future__ import annotations

import ast
import bisect
import io
import re
import tokenize
from itertools import pairwise

COMPARE: dict[type[ast.cmpop], str] = {ast.Lt: "<=", ast.LtE: "<", ast.Gt: ">=", ast.GtE: ">", ast.Eq: "!=", ast.NotEq: "==",
           ast.Is: "is not", ast.IsNot: "is", ast.In: "not in", ast.NotIn: "in"}
ARITHMETIC: dict[type[ast.operator], str] = {ast.Add: "-", ast.Sub: "+", ast.Mult: "/", ast.Div: "*", ast.FloorDiv: "/", ast.Mod: "//"}
OPERATOR_WORDS = {"<", "<=", ">", ">=", "==", "!=", "is", "not", "in", "+", "-", "*", "/", "//", "%", "and", "or"}
SMALL_INTEGER = 1024
LINE = re.compile(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+\Z")
BREAK = re.compile(r"\r\n|\r|\n")
NOT_KEYWORD = re.compile(r"not[ \t]*")
BUILTIN = "forge-builtin"  # the tool name records of these mutants carry
# Statement operators come after the others, so adding them kept every earlier mutant's place.
STATEMENT_OPERATORS = frozenset({"call", "statement", "swap", "loop"})
DELETED = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete, ast.Raise, ast.Break)
SWAPPED = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Delete)
NESTED = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
CONSTRUCTORS = frozenset({"__init__", "__new__", "__post_init__"})
RECORDING = frozenset({"add", "append", "appendleft", "extend", "extendleft", "insert", "setdefault", "update", "discard"})
LOGGING = frozenset({"debug", "info", "warning", "warn", "error", "exception", "critical", "fatal", "log"})
LOGGER = re.compile(r"(?:\w*_)?(?:log|logger|logging)", re.IGNORECASE)
LOGGER_FACTORIES = frozenset({"getLogger", "get_logger"})


def split_lines(text: str, *, keepends: bool = False) -> list[str]:
    """Lines broken only at \\n, \\r\\n or \\r, as Python's parser counts them; str.splitlines also breaks at \\f."""
    lines = LINE.findall(text)
    return lines if keepends else [line.rstrip("\r\n") for line in lines]


class _Source:
    def __init__(self, text: str):
        self.text = text
        self.lines = split_lines(text, keepends=True)
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line))
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
        except tokenize.TokenError as exc:
            raise SyntaxError(str(exc)) from exc
        self.tokens = [(self.offset(*token.start, chars=True), self.offset(*token.end, chars=True))
                       for token in tokens if token.string in OPERATOR_WORDS]
        self.token_starts = [start for start, _ in self.tokens]

    def offset(self, line: int, column: int, *, chars: bool = False) -> int:
        """Absolute character offset; AST columns count UTF-8 bytes, token columns count characters."""
        if line > len(self.lines):
            return len(self.text)
        if not chars:
            column = len(self.lines[line - 1].encode()[:column].decode(errors="ignore"))
        return self.starts[line - 1] + column

    def span(self, node: ast.expr | ast.stmt) -> tuple[int, int]:
        end_line = node.lineno if node.end_lineno is None else node.end_lineno
        end_column = node.col_offset if node.end_col_offset is None else node.end_col_offset
        return self.offset(node.lineno, node.col_offset), self.offset(end_line, end_column)

    def line(self, offset: int) -> int:
        return min(bisect.bisect_right(self.starts, offset), len(self.lines))

    def operator(self, left: ast.expr, right: ast.expr) -> tuple[int, int] | None:
        """Span of the operator tokens between two operands, ignoring brackets."""
        low, high = self.span(left)[1], self.span(right)[0]
        found = []
        for start, end in self.tokens[bisect.bisect_left(self.token_starts, low):]:
            if end > high:
                break
            found.append((start, end))
        return (found[0][0], found[-1][1]) if found else None


def _main_guard(test: ast.AST) -> bool:
    if not (isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)):
        return False
    sides = (test.left, test.comparators[0])
    return (any(isinstance(side, ast.Name) and side.id == "__name__" for side in sides)
            and any(isinstance(side, ast.Constant) and side.value == "__main__" for side in sides))


def _skipped(tree: ast.AST) -> set[int]:
    """Nodes whose mutants mislead: f-string parts (unreliable spans), annotations (equivalent mutants)
    and `__name__ == "__main__"` guards (flipping one runs a script on import)."""
    roots: list[ast.AST] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            roots.append(node)
        elif isinstance(node, ast.arg) and node.annotation:
            roots.append(node.annotation)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns:
            roots.append(node.returns)
        elif isinstance(node, ast.AnnAssign):
            roots.append(node.annotation)
        elif isinstance(node, ast.If) and _main_guard(node.test):
            roots.append(node.test)
    return {id(child) for root in roots for child in ast.walk(root)}


def _edits(source: _Source, tree: ast.AST):
    """(start, end, replacement, operator) edits outside the skipped nodes."""
    skipped = _skipped(tree)
    for node in ast.walk(tree):
        if id(node) in skipped:
            continue
        if isinstance(node, ast.Compare):
            for index, operator in enumerate(node.ops):
                left = node.left if index == 0 else node.comparators[index - 1]
                if span := source.operator(left, node.comparators[index]):
                    yield *span, COMPARE[type(operator)], "compare"
        elif isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
            if span := source.operator(node.left, node.right):
                yield *span, ARITHMETIC[type(node.op)], "arithmetic"
        elif isinstance(node, ast.BoolOp):
            replacement = "or" if isinstance(node.op, ast.And) else "and"
            for left, right in zip(node.values, node.values[1:]):
                if span := source.operator(left, right):
                    yield *span, replacement, "boolean"
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            start = source.span(node)[0]
            if keyword := NOT_KEYWORD.match(source.text, start):
                yield start, keyword.end(), "", "not"
        elif isinstance(node, ast.Constant) and type(node.value) is bool:
            yield *source.span(node), str(not node.value), "constant"
        elif isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) <= SMALL_INTEGER:
            yield *source.span(node), str(node.value + 1), "constant"
        elif isinstance(node, (ast.If, ast.While)) and id(node.test) not in skipped:
            start, end = source.span(node.test)
            yield start, end, f"not ({source.text[start:end]})", "condition"
        elif isinstance(node, ast.Return) and node.value is not None and not (
                isinstance(node.value, ast.Constant) and node.value.value is None):
            yield *source.span(node.value), "None", "return"


def _root(node: ast.AST) -> str | None:
    """The name an attribute, subscript or call chain starts from, if any."""
    while isinstance(node, (ast.Attribute, ast.Subscript, ast.Call)):
        node = node.func if isinstance(node, ast.Call) else node.value
    return node.id if isinstance(node, ast.Name) else None


def _named(node: ast.expr) -> str:
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def _logging(call: ast.Call) -> bool:
    """A logging method called on something named like a logger, such as `log`, `self._logger` or `audit_log`, or
    on what `getLogger(...)` returns."""
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr in LOGGING):
        return False
    owner = func.value
    if isinstance(owner, ast.Call):
        return _named(owner.func) in LOGGER_FACTORIES
    return LOGGER.fullmatch(_named(owner)) is not None


def _scope(function: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[set[str], set[str]]:
    """Names the function binds in its own scope, less parameters and global or nonlocal names, and the names nested
    functions declare nonlocal. A constructor's object counts as local: no caller sees it before the constructor
    returns."""
    arguments = function.args
    positional = [*arguments.posonlyargs, *arguments.args]
    parameters = {argument.arg for argument in (*positional, *arguments.kwonlyargs, arguments.vararg, arguments.kwarg)
                  if argument}
    bound, declared, captured, pending = set(), set(), set(), list(function.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            declared.update(node.names)
        elif isinstance(node, NESTED):
            if not isinstance(node, ast.Lambda):
                bound.add(node.name)
                captured.update(name for inner in ast.walk(node) if isinstance(inner, ast.Nonlocal) for name in inner.names)
            continue
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            bound.add(node.id)
        elif isinstance(node, ast.alias):
            bound.add((node.asname or node.name).partition(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bound.add(node.name)
        pending.extend(ast.iter_child_nodes(node))
    local = bound - parameters - declared
    if function.name in CONSTRUCTORS and positional:
        local.add(positional[0].arg)
    return local, captured


def _blocks(tree: ast.AST):
    """Each statement list with the scope of the function it runs in; module and class bodies have empty scopes."""
    empty: tuple[set[str], set[str]] = (set(), set())
    pending: list[tuple[ast.AST, tuple[set[str], set[str]]]] = [(tree, empty)]
    while pending:
        node, scope = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scope = _scope(node)
        elif isinstance(node, ast.ClassDef):
            scope = empty
        for _, value in ast.iter_fields(node):
            if isinstance(value, list) and value and all(isinstance(item, ast.stmt) for item in value):
                yield value, scope
        pending.extend((child, scope) for child in ast.iter_child_nodes(node))


def _names(statement: ast.AST) -> tuple[set[str], set[str]]:
    """Names the statement or expression binds and names it reads."""
    binds, uses = set(), set()
    for node in ast.walk(statement):
        if isinstance(node, ast.Name):
            (uses if isinstance(node.ctx, ast.Load) else binds).add(node.id)
    if isinstance(statement, ast.AugAssign) and isinstance(statement.target, ast.Name):
        uses.add(statement.target.id)
    return binds, uses


def _recording(call: ast.Call) -> ast.expr | None:
    """The object a recording method such as `add` or `append` is called on."""
    return call.func.value if isinstance(call.func, ast.Attribute) and call.func.attr in RECORDING else None


def _evaluated(statement: ast.stmt):
    """The nodes a statement evaluates when it runs: a lambda's defaults, not its body."""
    pending: list[ast.AST] = [statement]
    while pending:
        node = pending.pop()
        yield node
        if isinstance(node, ast.Lambda):
            pending.extend(default for default in (*node.args.defaults, *node.args.kw_defaults) if default)
        else:
            pending.extend(ast.iter_child_nodes(node))


def _fails(statement: ast.stmt) -> bool:
    """Whether the statement may raise or suspend: a call other than logging or a recording method, await or yield."""
    return any(isinstance(node, (ast.Await, ast.Yield, ast.YieldFrom))
               or isinstance(node, ast.Call) and not _logging(node) and _recording(node) is None
               for node in _evaluated(statement))


def _records(statement: ast.stmt, local: set[str]) -> bool:
    """Whether the statement records state that outlives the function: a store, delete or recording call on
    something other than a local."""
    for node in _evaluated(statement):
        if isinstance(node, (ast.Attribute, ast.Subscript)) and not isinstance(node.ctx, ast.Load):
            owner = node.value
        elif not (isinstance(node, ast.Call) and (owner := _recording(node)) is not None):
            continue
        if _root(owner) not in local:
            return True
    return False


def _swappable(first: ast.stmt, second: ast.stmt, local: set[str]) -> bool:
    """Adjacent simple statements sharing no binding, one that may fail beside one that records lasting state:
    swapped, they model recording an action before it succeeds, or acting before recording it."""
    if not (isinstance(first, SWAPPED) and isinstance(second, SWAPPED)):
        return False
    (binds, uses), (later_binds, later_uses) = _names(first), _names(second)
    if binds & (later_uses | later_binds) or later_binds & uses:
        return False
    return (_fails(first) and _records(second, local)) or (_records(first, local) and _fails(second))


def _short(text: str, limit: int) -> str:
    return " ".join(text.split())[:limit]


def _deletable(statement: ast.stmt, value: ast.expr | None) -> bool:
    """A store, delete, raise, break, await or yield: deleting one models a forgotten step. An annotation without a
    value does nothing to delete."""
    return (isinstance(statement, DELETED) and not (isinstance(statement, ast.AnnAssign) and statement.value is None)
            or isinstance(value, (ast.Yield, ast.YieldFrom, ast.Await)))


def _statement_edits(source: _Source, tree: ast.AST):
    """(start, end, replacement, operator, description) edits of whole statements: drop a call, delete a statement,
    empty a loop's iterable, or swap two adjacent statements. Logging calls, return, continue, assert, imports,
    pass, docstrings, compound statements and bindings a nested function declares nonlocal (removing one would not
    compile) get none."""
    for block, (local, captured) in _blocks(tree):
        for statement in block:
            start, end = source.span(statement)
            value = statement.value if isinstance(statement, ast.Expr) else None
            called = value.value if isinstance(value, ast.Await) else value
            if isinstance(called, ast.Call):
                if not _logging(called) and not _names(statement)[0] & captured:
                    yield start, end, "pass", "call", ""
            elif _deletable(statement, value) and not _names(statement)[0] & captured:
                yield start, end, "pass", "statement", ""
            elif (isinstance(statement, ast.For) and not _names(statement.iter)[0] & captured
                  and not (isinstance(statement.iter, (ast.Tuple, ast.List)) and not statement.iter.elts)):
                yield *source.span(statement.iter), "()", "loop", ""
        for first, second in pairwise(block):
            (start, end), (after, last) = source.span(first), source.span(second)
            before, later = source.text[start:end], source.text[after:last]
            if before != later and _swappable(first, second, local):
                yield start, last, later + source.text[end:after] + before, "swap", f"{_short(before, 40)} <-> {_short(later, 40)}"


def mutants(text: str, lines: set[int]) -> list[dict]:
    """Mutants that touch one of the given 1-based lines, before any is built: the operator, constant, condition and
    return mutants in source order, then the statement mutants in source order.

    Each carries the review-map fields line, end_line, operator, description and the original
    text of those lines; `edit` holds the (start, end, replacement) that `build` applies.
    Raises SyntaxError when the text does not parse with this interpreter.
    """
    tree = ast.parse(text)
    source = _Source(text)
    current = split_lines(text)
    results = []
    edits = [(*edit, "") for edit in sorted(set(_edits(source, tree)))] + sorted(set(_statement_edits(source, tree)))
    for start, end, replacement, operator, description in edits:
        line, end_line = source.line(start), source.line(max(start, end - 1))
        if lines.intersection(range(line, end_line + 1)):
            results.append({"line": line, "end_line": end_line, "operator": operator,
                            "description": description or ("negate condition" if operator == "condition"
                                                           else f"{_short(text[start:end], 60)} -> {replacement or '(removed)'}"),
                            "original": "\n".join(current[line - 1:end_line]), "edit": (start, end, replacement)})
    return results


def compiles(text: str) -> bool:
    """Whether the text compiles as Python."""
    try:
        compile(text, "<mutant>", "exec")
    except (SyntaxError, ValueError, RecursionError):
        return False
    return True


def build(text: str, mutant: dict) -> tuple[str, str, bool]:
    """The mutated file, the mutant's lines in it, and whether the file still compiles."""
    start, end, replacement = mutant["edit"]
    mutated = text[:start] + replacement + text[end:]
    shift = len(BREAK.findall(replacement)) - len(BREAK.findall(text[start:end]))
    return mutated, "\n".join(split_lines(mutated)[mutant["line"] - 1:mutant["end_line"] + shift]), compiles(mutated)
