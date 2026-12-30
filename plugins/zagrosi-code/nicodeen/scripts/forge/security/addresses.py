"""Read the addresses that an argument names, with the texts of the names in them as far as the code proves those."""

from __future__ import annotations

import re

from .constants import value
from .held_members import text_of
from .meanings import Unsure, meaning
from .scanned_code import INLINE, Code

PATH_NAME = re.compile(r"^(?:[A-Z][A-Z\d_]+(?:\.\w+)*|[\w$.]*(?:[pP]ath|[rR]oute|[uU]rl|[eE]ndpoint|[pP]refix)s?(?:\.\w+)*)$")
ADDRESS = re.compile(r"(?:[A-Z]+ )?[/*]")  # Go's own server names the method in front of the path.
PIECE = re.compile(r"\s*(?:(?P<text>[rRfFbB]{0,2}[\"'`])|(?P<name>[A-Za-z_$][\w$]*(?:(?:\.|::)\w+)*))")
FILLED = {"`": re.compile(r"\$\{\s*([\w$.]+)\s*\}"), "f": re.compile(r"\{\{|\}\}|\{\s*([\w.]+)\s*\}")}  # What a template puts in, and a text of Python that is marked with an `f`.

PREFIXED = re.compile(r"\s*(?:(?:url_)?prefix|(?P<path>path))\s*=(?!=)\s*")
SPREAD = re.compile(r"\s*(?:\*\*|\.\.\.)\s*(?P<name>[\w$.]*)")
MAY_BEGIN = re.compile(r"[\"'](?:@koa/|koa|elysia)")  # Express's `Router(options)` takes no address.
TAKES = re.compile(r"(?:\b(?:\w*(?:Router|Blueprint)|Elysia))\s*(?:<[^()]*>\s*)?\Z")  # What takes the address with which it begins; an application takes none.

NOTHING = re.compile(r"\s*(?:None|null|undefined)\s*\Z")
PLACED = re.compile(r"[\"'`]/|\b(?:\w*_)?(?:prefix|path|base|root|script_name|url|mount)\b|(?:Prefix|Path|Base|Root|U[rR][lL]|Mount)\b|(?:PREFIX|PATH|BASE|ROOT|URL)\b")  # What may be an address, or put one in front of a router.

ASSERTED = re.compile(r"(?<=[\w$\"'`)\]])\s*+(?:!|as\s++[\w$.]++)\s*+\Z")  # `PATH as string`, `PATH!`
SETTING = re.compile(r"\b(?:(?:process|import\.meta|Deno|Bun)\.env|env)\b")


def join_address(prefix: str, path: str) -> str:
    return "/" + "/".join(part.strip("/") for part in (prefix, path) if part.strip("/")) if prefix else path


def beginning(code: Code, opening: int) -> str:
    """The address with which a router begins, as the call says that makes it: `new Router({ prefix: "/orders" })`, `Router({ base: "/orders" })`,
    `APIRouter(prefix="/orders")`. What may say one that this file doesn't show, as in `new Router(options)`, stands in it by its name."""
    maker, found = code.bare[max(0, opening - 60):opening], ""
    for span in code.parts(opening):
        if code.python:
            if (key := PREFIXED.match(code.bare, *span)) and not NOTHING.match(code.bare, key.end(), span[1]):
                found = "".join(addresses(code, key.end(), span[1], True)[:1]) if not key["path"] or maker.rstrip().endswith("amespace") else found
            elif (spread := SPREAD.match(code.bare, *span)) and TAKES.search(maker):
                found = f"${{{spread['name'] or 'options'}}}"
        elif code.bare[span[0]] == "{":
            for start, end in code.parts(span[0]):
                if (key := re.compile(r"[\"']?(?:prefix|base)[\"']?\s*(?P<sign>:|\Z)").match(code.text, start, end)) and not NOTHING.match(code.bare, key.end(), end):
                    found = "".join(addresses(code, key.end() if key["sign"] else start, end, True)[:1])
                elif (spread := SPREAD.match(code.bare, start, end)) and TAKES.search(maker):
                    found = f"${{{spread['name'] or 'options'}}}"
        elif TAKES.search(maker) and MAY_BEGIN.search(code.text) and re.fullmatch(r"[\w$.]+", name := code.bare[slice(*span)].strip()):
            text = text_of(code, f"{name}.prefix", span[0])
            found = f"${{{name}.prefix}}" if text is None else text
    return found


def is_setting(code: Code, name: str, at: int) -> bool:
    """Whether a name stands for a setting of the environment, as `process.env.BASE` and `const base = env("BASE")` do, and not for what a caller gives."""
    if SETTING.match(name):
        return True
    try:
        given = meaning(code, name, at)
    except Unsure:
        return False
    start = value(code, given.end) if given and given.how == "assigned" else None
    return start is not None and bool(SETTING.search(code.bare, start, code.until(start)))


def unwrapped(code: Code, start: int, end: int) -> tuple[int, int]:
    """From where to where an expression goes without the brackets and the types around it, `(PATH as string)` or `PATH!`."""
    while True:
        if asserted := ASSERTED.search(code.bare, start, end) if code.script else None:
            end = asserted.start()
        elif code.bare[start:end][:1] == "(" and code.end(start) == end - 1:
            start, end = (code.parts(start) or [(end, end)])[0]
        else:
            return start, end


def addresses(code: Code, start: int, end: int, loose: bool) -> list[str]:
    """The addresses an argument names: a string, a list of them, a pattern, or parts put together. Unless `loose`, one has to look like a path."""
    start, end = unwrapped(code, start, end)
    if code.bare[start:end][:1] == "[" and code.bare[code.end(start) + 1:end].strip() in ("", ".concat()"):
        parts = code.parts(start)
        loose = loose or code.end(start) != end - 1 or any(code.text.startswith("/", one + 1) and code.bare[one] in "\"'`" for one, _ in parts)  # Beside an address, a name stands for one as well.
        paths = [path for one in parts for path in addresses(code, *one, loose)]
        return paths if code.end(start) == end - 1 else ["".join(paths)]  # `[base, "/orders"].concat()`
    if code.bare[start:end][:1] == "/":
        return [code.text[start:end][:60]]
    def told(name: str) -> str:
        """The text of a name, or the name itself as a part that the program puts in."""
        text = text_of(code, name, start)
        return f"${{{name}}}" if text is None else text

    at, path, named = start, "", False
    while piece := PIECE.match(code.bare, at, end):
        if piece["text"]:
            if not (at := code.bare.find(piece["text"][-1], piece.end(), end) + 1):  # Somebody still types it.
                break
            filled = FILLED.get("`" if piece["text"][-1] == "`" else "f" if "f" in piece["text"].lower() else "")
            written = code.text[piece.end():at - 1]
            path += filled.sub(lambda match: told(match[1]) if match[1] else match[0][0], written) if filled else written
        else:
            at = piece.end()
            path += told(piece["name"])
            named = named or bool(PATH_NAME.match(piece["name"]))
        rest = code.bare[at:end].lstrip()
        if not rest:
            return [path] if loose or named or ADDRESS.match(path) else []
        if rest.startswith(("||", "??")) and not path.startswith("${"):
            return [path]
        if rest.startswith(("||", "??")):
            loose = loose or named
            if piece["name"] and is_setting(code, piece["name"], start):  # `process.env.BASE || "/api"`: what stands there unless someone sets another.
                return addresses(code, end - len(rest[2:].lstrip()), end, loose)
        if beside := piece["text"] and re.match(r"[rRfFbB]{0,2}[\"']", rest):  # `r"^orders/" r"(?P<id>\d+)/$"`
            at = end - len(rest)
        elif rest.startswith("+"):
            at = end - len(rest) + 1
        if not beside and not rest.startswith("+"):
            break
    return ["${" + " ".join(code.text[start:end].split())[:60] + "}"] if loose and not INLINE.search(code.bare[start:end]) else []
