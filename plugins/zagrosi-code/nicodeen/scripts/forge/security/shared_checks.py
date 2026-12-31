"""Find the checks that stand in front of several doors: middleware, guards, hooks and layouts."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Any

from ..testing import line_mutants as _line_mutants
from .addresses import addresses
from .caller_checks import CHECK, CHECK_TEXT, OPTIONAL, PUBLIC, blank, settings
from .project_code import NO_NAME, WORD, Sources, told
from .python_strangers import strangers_of
from .route_files import ROUTE_CALL
from .scanned_code import blanked, hashed, short_code
from .script_strangers import MODE, asking_guards, goes_on

# What stands in front of several doors: a call, an entry or a file.
IN_FRONT = re.compile(r"\.(?:use|Use|addHook|useGlobalGuards|layer|route_layer|wrap|add_middleware|onBeforeHandle|(?P<default>auth\.default)|(?P<given>include_router))\s*(?P<open>\()|\b(?P<made>APIRouter|FastAPI|NinjaAPI|Router)(?P<call>\()"
                      r"|\bAPP_GUARD\b(?P<set>[^}]*)|\bDEFAULT_PERMISSION_CLASSES\b(?P<classes>[^\])]*)|\b(?P<django>LoginRequiredMiddleware)\b|@[\w.]+\.(?P<before>before_request|before_app_request|before_serving)\b")
BEFORE_PAGES = re.compile(r"(?:^|/)(?:middleware|proxy|hooks\.server|\+layout\.server)\.[jt]s$|(?:^|/)server/middleware/.+\.[jt]s$|(?:^|/)app/(?:.*/)?layout\.[jt]sx?$")
NEXT = re.compile(r"next/server|next-auth|astro:middleware|\bmatcher\b|clerkMiddleware|\bhandle\b|EventHandler\b|\bload\b|\blayout\b|/layout\.")
HANDED_ON = re.compile(r"(?P<told>\bauth\s+as\s+(?:middleware|proxy|default)\b|\bdefault\s+auth\b)|next-auth/middleware")  # A middleware in one line.
AUTHORIZED = re.compile(r"\b(?:(?P<made>NextAuth\s*\()|authorized\s*[(:,}])")  # Where the project makes Auth.js, only this callback has the first of them turn anybody away.
READS_ONLY = re.compile(r"\b(?:clerk|authkit)(?:Middleware|Proxy)\b")  # Its import is no check where its call is none.


def shared(sources: Sources) -> list[dict[str, Any]]:
    """Checks that stand in front of several doors, so a door without its own may still be covered."""
    rows = []

    def row(name: str, at: int, text: str, note: str = "", under: str | None = None, whole: str | None = None) -> bool:
        plain = PUBLIC.sub("", text)
        found = CHECK.search(_line_mutants.code(plain, PurePosixPath(name).suffix.lower())) or CHECK_TEXT.search(plain)
        if found:
            shown = short_code(plain[slice(*found.span())]) + note
            rows.append({"file": name, "line": sources.line(name, at), "text": shown, **({} if under is None else {"under": under}), "fingerprint": hashed(shown, text if whole is None else whole)})
        return bool(found)

    for name, text in sources.code.items():
        front = BEFORE_PAGES.search(name) and (NEXT.search(f"{text}\n/{name}") or HANDED_ON.search(text))
        if not front and not IN_FRONT.search(text):
            continue
        code = sources.read(name)
        if front:
            note = ", before the addresses it is set for"
            whole = "" if re.search(r"layout[\w.]*$", name) else code.text  # A middleware says anywhere in it whom it lets through and where, and a layout mostly draws.
            bare = PUBLIC.sub(blank, code.bare)
            if found := CHECK.search(READS_ONLY.sub(blank, bare) if any(READS_ONLY.match(match[0]) for match in PUBLIC.finditer(code.bare)) else bare) or CHECK_TEXT.search(code.text):
                row(name, found.start(), code.text[found.start():found.start() + 200], note, whole=whole)
            elif (found := HANDED_ON.search(code.text)) and (not found["told"] or {bool(one["made"]) for text in sources.code.values() for one in AUTHORIZED.finditer(text)} != {True}):
                rows.append({"file": name, "line": sources.line(name, found.start()), "text": f"{found[0]}{note}", "fingerprint": hashed(found[0], whole)})
            else:
                row(name, 0, "\n".join(sources.definition(word, name, at).text for word, at in {match[0]: match.start() for match in WORD.finditer(code.bare)}.items() if word not in NO_NAME), note, whole=whole)
            continue
        for match in IN_FRONT.finditer(code.text):
            opening = match.start("open") if match["open"] else match.start("call") if match["call"] else None
            if opening is not None and code.bare[opening] != "(" or match["default"] and not code.script:  # It stands in a string, or is `google.auth.default()`.
                continue
            if match["before"]:
                row(name, match.start(), code.block(match.start()), under="")
            elif opening is None:
                row(name, match.start(), asking_guards(sources, name, match["set"], match.start()) if match["set"] else match["classes"] or match["django"] or "")
            elif match["default"]:  # hapi's, for each route that says nothing else.
                said = code.text[opening:code.end(opening) + 1]
                (mode := MODE.search(said)) and mode["open"] or row(name, match.start() + 1, match["default"], short_code(said), whole=said)
            elif match["given"] or match["made"]:
                if asks := re.search(r"\b(?:dependencies|auth)\s*=[\s\S]*", code.text[opening:code.end(opening)]):
                    row(name, match.start(), strangers_of(sources).in_front(name, match.start(), asks[0]), whole=f"{asks[0]}\n{sources.in_front(asks[0], name, opening)}")
            else:
                spans = code.parts(opening)
                under = (addresses(code, *spans[0], False) or [""])[0].rstrip("/*") if spans else ""
                # A bare `auth` in a list of arguments is a check, unless it is the router for /auth.
                call = f",{told(code, opening + 1, code.text[opening + 1:code.end(opening)])}" + ("" if under.endswith("auth") else ",")
                for start, end, _, sure in settings(call, ".ts") if code.script else ():
                    call = blanked(call, start, end) if sure else call
                call = asking_guards(sources, name, OPTIONAL.sub(lambda match: " " * len(match[0]), call), opening)  # It lets everyone through.
                note = f", for {under}" if under else ""
                behind = sources.follow(name, code, spans)
                own, first = "" if spans and OPTIONAL.match(code.text, spans[-1][0]) else behind.text, behind.front
                for word, said in (*behind.ahead, *([(code.text[slice(*spans[-1])], behind.text)] if spans else [])):
                    if goes_on(said):  # So does this one.
                        call, first, own = re.sub(rf"(?<![\w$.]){re.escape(word)}(?![\w$])", "", call), first.replace(said, ""), own.replace(said, "")
                whole = "\n".join([call, first, "" if ROUTE_CALL.search(own) else own])  # The routes it stands in front of are no part of a check.
                row(name, match.start() + 1, call, note, under, whole) or row(name, match.start() + 1, f"{own}\n{first}", note, under, whole)
    return rows
