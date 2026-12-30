"""Tell what Go's `http.Handler` can do to the address of a request, as a router of Go is one: a function can wrap it, and a type can stand for it."""

from __future__ import annotations

import re

from ..security import go_names as _go_names
from ..security import meanings as _meanings
from ..security import project_code as _project_code
from ..security import scanned_code as _scanned_code

CHANGED = re.compile(r"\.\s*(?:URL|Path|RawPath|RequestURI)\s*=(?!=)")
PLACES = re.compile(r"\bStripPrefix\s*(?P<strips>\()|\.\s*(?:Mount|Handle|HandleFunc|Route|Group|PathPrefix)\s*\(")  # What hangs up a handler.
INSIDE = re.compile(r"\bfunc[ \t]*\([^{};\n]*\Z")  # What stands in front of a function that has no name.
LEAVES = re.compile(r"\bgo-chi/chi\b|\bgofiber/fiber\b")  # Whose `Mount` leaves the address of a request as it is, and tells their own routers what is left to look at.
HELD = re.compile(r"^\s*(?:\w+\s+)?\*?(?P<type>(?:\w+\.)?\w*(?:Router|Mux|Engine|Echo|App))\s*(?:_*`[^`\n]*`)?\s*$", re.MULTILINE)  # The router that a type has in it.
RETURNED = re.compile(r"\breturn\b[ \t]*(?P<what>func\b|[\w.]*)")


def returned(code: _scanned_code.Code, opening: int) -> list[re.Match[str]]:
    """What a function gives back whose body opens here, without what the functions in it do."""
    return [match for match in RETURNED.finditer(code.bare, opening, code.end(opening)) if not any(INSIDE.search(code.bare, opening, one) for one in code.around(match.start()) if one > opening)]


def wraps(code: _scanned_code.Code, at: int, number: int) -> bool:
    """Whether the function written here gives the handler back that it takes at this place, with each request as it came, whatever it does before:
    `func logging(next http.Handler) http.Handler { return http.HandlerFunc(func(…) { …; next.ServeHTTP(w, r) }) }`."""
    head = _go_names.FUNCTION.match(code.bare, at)
    spans = code.parts(head.start("open")) if head else []
    if number >= len(spans) or not (own := re.compile(r"(\w+)(?:\s+http\.Handler)?\s*\Z").match(code.bare, *spans[number])):
        return False
    close = code.end(head.start("open"))
    opening = code.bare.find("{", close)
    if code.bare[close + 1:opening].strip() != "http.Handler" or CHANGED.search(code.bare, opening, code.end(opening)) or PLACES.search(code.bare, opening, code.end(opening)):
        return False
    uses = [one for one in code.words.get(own[1], ()) if opening < one < code.end(opening)]
    asked = [one for one in uses if code.bare.startswith(".ServeHTTP(", one + len(own[1]))]
    given = returned(code, opening)
    return bool(uses) and {one["what"] for one in given} <= {own[1], "http.HandlerFunc"} and len(uses) == len(asked) + sum(one["what"] == own[1] for one in given) and len(_meanings.near(code, own[1], uses[0])) == 1


def rests(sources: _project_code.Sources, kind: _go_names.Kind | None, steps: int = 4) -> bool | None:
    """Whether a router of this type looks at what the last `Mount` left of an address, as those of chi and Fiber do. None where that is not known."""
    if not kind or not steps or not kind.own:
        return LEAVES.search(kind.package) is not None if kind and steps and "/" in kind.package else None
    file, held = sources.go.structs(kind.package).get(kind.name, ("", ""))
    within = [rests(sources, sources.go.named(one["type"], file), steps - 1) for one in HELD.finditer(held)]
    return within[0] if len(set(within)) == 1 else None


def mounts(sources: _project_code.Sources, kind: _go_names.Kind | None, steps: int = 4) -> str:
    """What the `Mount` of a router of this type calls to take the address off: that of chi or `StripPrefix`, "" where that is not known."""
    if not kind or not steps or not kind.own:
        return "Mount" if rests(sources, kind, steps) else ""
    if places := sources.go.method(kind, "Mount"):
        code = sources.read(places[0][0])
        body = code.bare[(opening := code.bare.find("{", places[0][1])):code.end(opening)]
        return next((one for one in ("StripPrefix", "Mount") if re.search(rf"\.\s*{one}\s*\(", body)), "") if len(places) == 1 else ""
    file, held = sources.go.structs(kind.package).get(kind.name, ("", ""))
    within = {found for one in _go_names.EMBEDDED.finditer(held) if (found := mounts(sources, sources.go.named(one["type"], file), steps - 1))}
    return within.pop() if len(within) == 1 else ""
