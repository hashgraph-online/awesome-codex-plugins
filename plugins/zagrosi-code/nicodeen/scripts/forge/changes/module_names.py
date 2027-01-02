"""The names that a module offers to others and those it takes, read from its text alone."""
from __future__ import annotations

import ast
import re
import sys
import warnings
from collections import deque
from collections.abc import Iterable, Iterator
from functools import cache
from itertools import chain
from operator import itemgetter

SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
UNPARSED = (SyntaxError, ValueError, RecursionError, MemoryError)  # What Python raises for a text that it cannot parse.
IDENTIFIER = r"[\w$]++"
COMMENT = r"//[^\n]*|/\*(?:[\s\S]*?\*/|[\s\S]*)"  # One that never ends takes the rest.
ASIDE = r"//[^\n]*|/\*[\s\S]{0,4096}?\*/"  # A comment within a declaration, where one that never ends must not cost much.
_BLOCK = r"/\*(?:[\s\S]*?\*/|(?P<open>))|"  # One that never ends is none, such as src/*.ts in the text of a page.
# A quote behind a backslash opens no text, as it stands in one: `No ${name ? `such \`${name}\`` : "name"}`.
_TEMPLATE = r"`(?<!\\`)(?:[^`\\]|\\[\s\S])*`"
# A value in one, which may hold others, as in `${name ? `${name}'s` : "Your"} cart`. The bounds keep one that never ends cheap.
_CODE = rf"[^`{{}}]++|{_TEMPLATE}"
_VALUE = rf"\$\{{(?>{_CODE}|\{{(?>{_CODE}){{0,400}}+\}}){{0,400}}+\}}"
QUOTED = (r""""(?<!\\")(?:[^"\\\n]|\\[\s\S])*"|'(?<!\\')(?:[^'\\\n]|\\[\s\S])*'|"""
          rf"`(?<!\\`)(?>[^`\\$]++|\\[\s\S]|\$(?!\{{)|{_VALUE}){{0,100}}+`|{_TEMPLATE}")
# A regular expression, whose quotes and slashes would open a text or a comment. After a value, a slash divides.
PATTERN = "|".join(before + r"\s*/(?![/*])(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.){0,400}+\])++/" for before in (r"[(,=:\[!&|?{;]>?", "return"))
_ASIDES = rf"\s*(?>(?:{ASIDE})\s*)*+"
_AHEAD = rf"\({_ASIDES}"
# Comments and literals match before declarations, so that a quoted example creates no dependency. The grammar of a named list
# leaves out arbitrary expressions on purpose.
SCRIPT = re.compile(
    rf"{_BLOCK}//[^\n]*|{QUOTED}|{PATTERN}|(?<![\w$])(?:"
    rf"""export\s+default\s+(?:(?:abstract\s+|async\s+)?(?:class|function|interface)\b\s*\*?\s*)?(?P<default>(?!from\s*['"]){IDENTIFIER})"""
    r"|(?P<action>import|export)(?:\s+(?:(?:type(?:of)?|defer)\s+(?!from\b))?|(?=[{*]))"
    rf"(?P<items>(?:{IDENTIFIER}\s*,\s*)?(?:\{{(?>[^{{}}/]+|{ASIDE}|/)*+\}}|\*(?:\s*as\s+{IDENTIFIER})?|{IDENTIFIER}))"
    rf"""(?:\s*from{_ASIDES}['"](?P<module>[^'"\n]+)['"])?"""
    # The list of AMD, as in `define(['./orders'], …)`.
    rf"""|(?:define\s*{_AHEAD}(?:(?:{QUOTED})\s*,\s*)?|require\s*{_AHEAD})\[(?P<listed>[^\]]*+)"""
    # What is loaded: a whole text, or the beginning of one that goes on with a value, or neither. Here (?!(?=…)) is a (?!…)
    # that stays where it was. Without the inner one, early releases of Python 3.11 end the repeat around it a character too late.
    rf"""|(?P<load>(?:(?:jest|vi)\.)?(?:import(?:Actual|\.meta\.resolve)?|require(?:Actual|\.resolve)?)\s*{_AHEAD}(?:(?P<quote>['"`])(?P<dynamic>(?:(?!(?=(?P=quote)|\$\{{))[^\\\n])*+)"""
    r"""(?:(?P<whole>(?P=quote)(?!\s*\+))|(?:\$\{(?:(?!(?=(?P=quote)))[^\\]|\\[\s\S])*+)?(?P=quote))?)?)"""
    rf"""|(?P<folder>(?:import\.meta\.glob\w*\s*(?:<[^()]{{0,400}}>\s*)?|require\.context\s*){_AHEAD}"""
    rf"""(?P<globs>\[(?>[^\]'"`(]{{1,400}}|{QUOTED}){{0,400}}+\]|{QUOTED})?)"""
    rf"""|new\s+URL\s*{_AHEAD}['"`](?P<url>[^'"`\n$]+)['"`]\s*,\s*import\.meta\.url"""
    r"""|import\s*['"](?P<bare>[^'"\n]+)['"]"""
    rf"|(?P<namespace>{IDENTIFIER})\s*[?!]?\.\s*(?P<member>{IDENTIFIER}))"
)
# What a comment takes from a module: the types that JSDoc names, and a file that TypeScript reads first. An example loads it by await or then.
NOTED = re.compile(r"""(?:import(?<!await import)(?<!=> import)\(\s*|@import\s[^'"@]*|<reference\s+path\s*=\s*)['"](?P<module>[^'"\n]+)['"](?!\s*\)\s*\.\s*then\b)""")
_LINE = r"^[^\S\n]*"  # Up to the first sign of a line.
_START = rf"(?:{_LINE}|(?:[;}}]|\*/)[^\S\n]*)"  # Up to the first sign of a statement.
_EXPORT = re.compile(rf"{_START}export\s+(?:default\s+)?(?:declare\s+)?(?:abstract\s+|async\s+)?"
                     r"(?:(?:class|interface|type|(?P<several>const|let|var)(?:\s+enum)?|enum|namespace)\s+|function(?:\s*\*\s*|\s+))(?P<name>[\w$]+)", re.MULTILINE)
# What stands between the names of `export const a = 1, b = 2`, and what ends it.
_BETWEEN = re.compile(rf"{ASIDE}|{QUOTED}|{PATTERN}|[(\[{{]|(?P<close>[)\]}}])|(?P<next>{_LINE}export\b)"
                      rf"|(?P<end>;|{_LINE}(?:import|const|let|var|function|class|interface|type|enum)\b)"
                      rf"|,\s*(?>(?:{ASIDE})\s*)*+(?P<name>{IDENTIFIER})(?=\s*(?:!?\s*:|=(?![=>])|[,;]|$))", re.MULTILINE)
_WILD = re.compile(r"[*?{\[(!]")
# Offers names that are not listed one by one.
_UNLISTED = re.compile(rf"{_START}export\s*(?:(?:type\s+)?\*(?!\s*as\b)|(?:const|let|var)\s*[\[{{])", re.MULTILINE)
_UNLISTED_PYTHON = re.compile(rf"{_LINE}from\s+[\w.]+\s+import\s+\*|^def\s+__getattr__\b|\bglobals\(\)|\bsys\.modules\[__name__\]", re.MULTILINE)


def scan(text: str, start: int = 0, end: int = sys.maxsize) -> Iterator[re.Match[str]]:
    """What SCRIPT finds in a text. After a comment that never ends no other one does, so none is looked for: each look would go up to the end."""
    for found in SCRIPT.finditer(text, start, end):
        if found["open"] is not None:
            yield from re.compile(SCRIPT.pattern.removeprefix(_BLOCK)).finditer(text, found.end(), end)
            return
        yield found


def numbered(text: str, matches: Iterable[re.Match[str]]) -> Iterator[tuple[re.Match[str], int]]:
    """Each match in a text with the number of line breaks before it, counted on from the last one."""
    above = previous = 0
    for found in matches:
        above += text.count("\n", previous, found.start())
        previous = found.start()
        yield found, above


def items(spec: str) -> Iterator[tuple[str, str]]:
    """Each name of an import or export with the name it goes by here, or by for others."""
    default, opening, names = spec.partition("{")
    if opening:
        if default.strip():
            yield "default", default.strip(" ,\n\t")
        for name in re.sub(COMMENT, " ", names).rstrip("}").split(","):
            parts = name.strip().split()
            if parts[:1] in (["type"], ["typeof"]) and len(parts) > 1:
                parts.pop(0)
            if parts:
                yield parts[0], parts[-1]
    elif "*" in spec:
        prefix, _, alias = spec.partition("*")
        if prefix:
            yield "default", prefix.strip(" ,\n\t")
        yield "*", alias.split()[-1] if alias else "*"
    else:
        yield "default", spec


def folders(call: str, globs: str) -> list[str]:
    """Where the paths begin that `import.meta.glob` or `require.context` loads."""
    texts = [text[1:-1] for text in re.findall(QUOTED, globs)]
    return [_WILD.split(text)[0] + "/" * call.startswith("require") for text in texts if not text.startswith("!")]


def _more(text: str, start: int) -> Iterator[str]:
    """The names after the first of `export const a = 1, b = 2`, from the end of the first one on."""
    depth = 0
    for found in _BETWEEN.finditer(text, start):
        depth += found[0].startswith(("(", "[", "{")) - bool(found["close"])
        if depth < 0 or found["next"] or depth == 0 and found["end"]:
            return
        if depth == 0 and found["name"]:
            yield found["name"]


def inserted(text: str) -> Iterator[tuple[str, int]]:
    """Each member that the values in a template name, as `${money.shown(sum)}` does, with the line breaks before it."""
    values = (scan(text, value.start() + 2, value.end()) for value in re.finditer(_VALUE, text))
    for found, above in numbered(text, chain.from_iterable(values)):
        if found["namespace"]:
            yield f"{found['namespace']}.{found['member']}", above
        elif found[0].startswith("`"):
            yield from ((name, above + more) for name, more in inserted(found[0]))


def exported(source: str) -> list[str]:
    """The names that a JavaScript or TypeScript module exports, in its own order for each way to do so."""
    names = []
    for match in _EXPORT.finditer(source):
        names += [match["name"], *(_more(source, match.end()) if match["several"] else ())]
    for match in scan(source):  # Through a local alias or a named re-export.
        if match["action"] == "export" and match["items"].startswith(("{", "*")) and match["items"] != "*":
            names += [alias for _, alias in items(match["items"])]
    return list(dict.fromkeys(names))


def parsed(source: str) -> ast.Module:
    """The syntax tree of a Python file, without Python's warnings about the code, which would stand among nicodeen's own words."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ast.parse(source.removeprefix("\ufeff"))


def _statements(source: str, *kinds: type[ast.AST]) -> Iterator[tuple[ast.AST, bool]]:
    """The statements of these kinds in the order of `ast.walk`, which would look at each expression too, and whether each stands for
    the whole module, outside functions and classes."""
    pending = deque((node, True) for node in parsed(source).body)
    while pending:
        node, top = pending.popleft()
        if isinstance(node, kinds):
            yield node, top
        top = top and not isinstance(node, SCOPES)
        for block in ("body", "handlers", "orelse", "finalbody", "cases"):
            pending.extend((child, top) for child in getattr(node, block, ()))


@cache  # Both sides of a diff hold most files unchanged.
def imports(source: str) -> list[tuple[ast.Import | ast.ImportFrom, bool]] | None:
    """A Python file's import statements, and whether each names something for the whole module. None where the file does not parse."""
    try:
        return [*_statements(source, ast.Import, ast.ImportFrom)]
    except UNPARSED:
        return None


@cache
def members(source: str) -> dict[str, int]:
    """The line where a Python file that parses first names each member, such as `store.load`; negative for a `getattr`."""
    found: dict[str, int] = {}
    for node in ast.walk(parsed(source)):
        if isinstance(node, ast.Attribute):
            name, parent = node.attr, node.value
            while isinstance(parent, ast.Attribute):
                name, parent = parent.attr + "." + name, parent.value
            if isinstance(parent, ast.Name):
                found.setdefault(parent.id + "." + name, node.lineno)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr"
              and len(node.args) >= 2 and isinstance(node.args[0], ast.Name)
              and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)):
            found.setdefault(node.args[0].id + "." + node.args[1].value, -node.lineno)
    return found


def _bound(node: ast.stmt, own: bool) -> Iterator[str]:
    """The names that one statement gives a module, with those taken from another one unless only its `own` are wanted."""
    if isinstance(node, SCOPES):
        yield node.name
    elif isinstance(node, ast.ImportFrom):
        yield from () if own else (alias.asname or alias.name for alias in node.names if alias.name != "*")
    elif not isinstance(node, ast.Import):
        for target in (*getattr(node, "targets", ()), getattr(node, "target", None), getattr(node, "name", None),
                       *(item.optional_vars for item in getattr(node, "items", ()))):
            if isinstance(target, ast.AST):  # The name of an exception is a text, and gone after its block.
                yield from (part.id for part in ast.walk(target) if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store))


def offered(path: str, source: str, *, own: bool = False) -> list[str]:
    """What a module offers others, in its own order: also what it took from another, or else only its `own`. Python that does not parse raises."""
    if not path.endswith(".py"):
        return exported(source)
    found = sorted(((node.lineno, name) for node, top in _statements(source, ast.stmt) if top for name in _bound(node, own)), key=itemgetter(0))
    return [name for name in dict.fromkeys(name for _, name in found) if not name.startswith("_")]


def hides_names(path: str, source: str) -> bool:
    """Whether a module may offer more than the names that `offered` finds, as with a wildcard."""
    return bool((_UNLISTED_PYTHON if path.endswith(".py") else _UNLISTED).search(source))
