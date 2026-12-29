"""Small questions about a piece of Python that was read into a tree: what it is called, what it takes, whether it ends its function."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator

DEPENDS = frozenset({"Depends", "Security"})
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
LEAVES = (ast.Return, ast.Raise, ast.Break, ast.Continue)
KINDS = re.compile(r"(?:str|bytes|bytearray|int|float|complex|bool|dict|list|tuple|set|frozenset|type|[A-Z]\w*[a-z]\w*)\Z")  # Built-in types and what a class is called.


def written(node: ast.AST) -> str:
    """The code of this, nothing where it is nested too deep to be put down again."""
    try:
        return ast.unparse(node)
    except RecursionError:
        return ""


def last(node: ast.AST | None) -> str:
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def leaves(body: list[ast.stmt]) -> bool:
    """Whether these statements always leave their function, or their loop."""
    one = body[-1] if body else None
    if isinstance(one, ast.If):
        return leaves(one.body) and leaves(one.orelse)
    if isinstance(one, ast.Try):
        return leaves(one.finalbody) or leaves(one.orelse or one.body) and all(leaves(handler.body) for handler in one.handlers)
    return leaves(one.body) if isinstance(one, (ast.With, ast.AsyncWith)) else isinstance(one, LEAVES)


def holds(kind: type[ast.AST] | tuple[type[ast.AST], ...], body: list[ast.stmt]) -> bool:
    return any(isinstance(one, kind) for part in body for one in ast.walk(part))


def parameters(node: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda) -> Iterator[tuple[ast.arg, ast.expr | None]]:
    """What a function takes, each with what it is where nothing is given."""
    plain = [*node.args.posonlyargs, *node.args.args]
    yield from zip(plain, [*[None] * (len(plain) - len(node.args.defaults)), *node.args.defaults])
    yield from zip(node.args.kwonlyargs, node.args.kw_defaults)


def keyword(call: ast.Call, name: str) -> ast.expr | None:
    return next((key.value for key in call.keywords if key.arg == name), None)


def takes_none(kinds: ast.expr) -> bool | None:
    """Whether `isinstance(None, …)` is true with these behind the comma, `(str, type(None))`. None where a name does not tell, `EMPTY_KINDS`."""
    if isinstance(kinds, (ast.Tuple, ast.BinOp)):
        said = [takes_none(one) for one in (kinds.elts if isinstance(kinds, ast.Tuple) else (kinds.left, kinds.right))]
        return True if True in said else None if None in said else False
    if written(kinds) in ("None", "type(None)", "object") or last(kinds) == "NoneType":
        return True
    return False if KINDS.match(last(kinds)) else None


def needed(call: ast.Call) -> ast.expr | None:
    """What `Depends(…)` is given."""
    return call.args[0] if call.args else keyword(call, "dependency")
