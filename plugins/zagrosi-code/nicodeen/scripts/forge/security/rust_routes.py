"""Read the routes of Rust: Axum, Actix and Rocket."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import replace

from . import constants as _constants
from . import meanings as _meanings
from .addresses import addresses, join_address
from .caller_checks import Door
from .project_code import Sources
from .scanned_code import Code

# Axum's and Actix's calls, and the attributes of Actix and Rocket.
RUST_ROUTE = re.compile(r"(?:\.(?:api_)?route(?:_service|_with_tsr)?|\bweb::resource)(?P<open>\()")
RUST_VERB = re.compile(r"\b(?P<verb>get|post|put|patch|delete|any|to)(?:_service|_with)?(?P<open>\()")
RUST_FIRST = re.compile(r"(?:\w+::)*(?:get|post|put|patch|delete|any)(?:_service|_with)?\(")  # `.route(ORDERS, get(list))`
RUST_GUARD = re.compile(r"\bguard::(?:Method\((?:\w+::)*)?(?P<verb>get|post|put|patch|delete|head|options)\b", re.IGNORECASE)  # `web::route().guard(guard::Get()).to(list)`
RUST_PREFIX = re.compile(r"\.nest(?P<nest>\()|\bweb::scope(?P<scope>\()")
RUST_ATTRIBUTE = re.compile(r"^[ \t]*#\[(?:\w+::)?(?P<verb>get|post|put|patch|delete|route)(?P<open>\()", re.MULTILINE)


RUST_HUNG = re.compile(r"(?:\w+::)*(?P<own>\w+)\b(?!\s*::)")
RUST_ON = re.compile(r"(\w+)\s*\.(?!\.)")
RUST_MAKES = re.compile(r"\b(?:let\s+(?:mut\s+)?|fn\s+)\Z")
RUST_OWN = re.compile(r"(?:^|(?<=[({\[,;]))[ \t]*(?P<verb>GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[ \t]+(?P<open>\")_*\"", re.MULTILINE)
RUST_ENTRY = re.compile(r"\s*\w+\s*:(?!:)")


def made_at(code: Code, name: str, at: int) -> list[int]:
    """Where a file makes what a name stands for at a place, and where it adds to that: each function has names of its own, a new `let` hides the one before, and
    `let routes = routes.route(…)` goes on with that one."""
    asked, found = [(name, at)], []
    for name, at in asked:
        for one in _meanings.near(code, name, at):
            made = RUST_MAKES.search(code.bare, max(0, one.start - 20), one.start)
            if (start := made.start() if made else one.start) not in found and one.how in ("declared", "assigned"):
                found.append(start)
                value = _constants.value(code, one.end) if one.how == "assigned" else None
                asked += [(before[1], value)] if value is not None and (before := RUST_ON.match(code.bare, value)) else []
    return found


def rust_scopes(code: Code) -> dict[tuple[int, int], list[tuple[str, int]]]:
    """The parts of a file whose routes hang under an address there, each with those addresses and the calls that give it them, the outermost part first."""
    bare, found = code.bare, defaultdict(list)
    for match in RUST_PREFIX.finditer(bare):  # `.nest("/api", …)` holds its routes, and those of `web::scope("/api")` follow it.
        opening = match.start("nest" if match["nest"] else "scope")
        links = [(match.start(), opening), *((at, opened) for _, at, opened in (() if match["nest"] else code.links(code.end(opening) + 1)))]
        if spans := code.parts(opening):
            prefix = "".join(addresses(code, *spans[0], True)[:1])
            found[match.start(), code.end(links[-1][1])].append((prefix, opening))
            if (held := RUST_HUNG.match(bare, *spans[-1])) and "::" not in held[0]:
                for start in made_at(code, held[0], spans[-1][0]):
                    found[start, start + len(code.block(start))].append((prefix, opening))
    return dict(sorted(found.items(), key=lambda part: part[0][0] - part[0][1]))


def _guarded(text: str) -> str:
    """The methods that guards of Actix let pass."""
    return "" if "Not(" in text else "|".join(dict.fromkeys(guard["verb"].upper() for guard in RUST_GUARD.finditer(text)))


def rust_doors(sources: Sources, name: str, code: Code) -> Iterator[Door]:
    text, bare, scopes = code.text, code.bare, rust_scopes(code)
    for match in RUST_ROUTE.finditer(bare):
        spans, resource = code.parts(match.start("open")), "resource" in match[0]
        owns = addresses(code, *spans[0], True) or [""] if spans else []
        if not spans or text[spans[0][0]] != '"' and not (RUST_FIRST.match(bare, *spans[1]) if len(spans) > 1 else all(own.startswith("/") for own in owns)):
            continue
        paths = [("", ())]
        for some in (some for (start, end), some in scopes.items() if start < match.start() < end):
            paths = [(join_address(path, prefix) + "/" * (path != "" and prefix.endswith("/")), (*hung, call)) for path, hung in paths for prefix, call in some]
        paths = [(path if own == "/" and path.endswith("/") else join_address(path, own), hung) for path, hung in paths for own in owns]  # "/" below `.nest("/api/", …)` answers at "/api/" alone.
        # `web::resource("/x")` names its handlers in the calls that follow it.
        links = [(link, at, code.end(opening) + 1) for link, at, opening in code.links(code.end(match.start("open")) + 1)] if resource else []
        guarded = _guarded(" ".join(bare[at:end] for link, at, end in links if link == "guard"))
        for start, end in spans[1:2] or [(at, end) for link, at, end in links if link in ("to", "route")]:
            at, verb = start, _guarded(bare[start:end]) or guarded or "ALL"
            while found := RUST_VERB.search(bare, at, end):
                at = close = code.end(found.start("open")) + 1
                verb = verb if found["verb"] == "to" else found["verb"].upper().replace("ANY", "ALL")
                given = code.parts(found.start("open"))
                if not given:
                    continue  # `web::delete().to(handler)`
                behind = sources.follow(name, code, given)
                yield from (Door(verb, path, name, sources.line(name, spans[0][0]), f"{code.settled(found.start(), close, idle=behind.idle)}\n{behind.text}", behind.front, behind.missing, opening=found.start("open"), hung=hung) for path, hung in paths)
    own = [match for match in RUST_OWN.finditer(bare) if text.startswith("/", match.end("open"))]
    for match, after in zip(own, [*own[1:], None]):  # A macro that the project made itself, `route!(POST "/orders", serve: create)`, names last what answers.
        opening = next(code.around(match.start("verb")), len(bare))
        within, macro = code.end(opening), re.search(r"(\w+)!\s*\Z", bare[max(0, opening - 80):opening])
        said = text[match.start("verb"):min(within, after.start()) if after else within]
        flat = code.flat(match.end(), match.start("verb") + len(said)).rstrip(" \t\n,;")
        if not flat:
            continue  # `log!(GET "/orders")` names nothing that answers.
        at = match.end() + max(flat.rfind(",") + 1, flat.rfind("=>") + 2)
        told = flat[:max(flat.rfind(","), flat.rfind("=>"), 0)].strip(" \t\n,")
        behind = sources.follow(name, code, [(entry.end() if (entry := RUST_ENTRY.match(bare, at)) else at, match.end() + len(flat))])
        door = Door(match["verb"], text[match.end("open"):match.end() - 1], name, sources.line(name, match.start("verb")), f"{said}\n{behind.text}", behind.front, behind.missing)
        yield replace(door, missing=f"{macro[1]}!") if told and macro and not (door.check or door.missing) else door  # Only the macro knows what `scopes: ORDERS_WRITE` asks for.
    for match in RUST_ATTRIBUTE.finditer(bare):
        given = text[match.start("open"):code.end(match.start("open"))]
        if path := re.search(r"\"([^\"]*)\"", given):
            verbs = re.findall(r"method\s*=\s*\"(\w+)\"", given) or [match["verb"].upper().replace("ROUTE", "ALL")]
            yield Door("|".join(verbs), path[1], name, sources.line(name, match.start("open")), code.block(match.start()))
