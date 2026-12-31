"""Find every place where a request reaches a web project's code, and whether that place asks who is calling.

It reads the code and never runs it: each language's routes in its own module, such as `script_routes` or `python_routes`. What none of them can
read, `unread_routes` names, so that no way in goes missing in silence."""

from __future__ import annotations

from pathlib import PurePosixPath
import re

from .caller_checks import Door
from .go_routes import go_doors
from .project_code import Sources
from .python_routes import DJANGO_FILE, python_doors
from .route_files import JS, METHODS, is_addressed
from .rust_routes import rust_doors
from .script_routes import script_doors

READERS = {".py": python_doors, ".go": go_doors, ".rs": rust_doors, **dict.fromkeys(JS, script_doors)}
HINTS = {".py": re.compile(r"@[\w.]*(?:route|get|post|put|patch|delete|websocket|on_request|on_call)\s*\(|\badd_\w+\(|\b(?:WebSocket|API)?Route\(|\bweb\.|\.register\(|" + DJANGO_FILE.pattern), ".go": re.compile(r"\.\s*(?:(?:GET|POST|PUT|PATCH|DELETE|Any|Get|Post|Put|Patch|Delete|Handle\w*|Method\w*)\(|All\(\s*[\"\[]|Match\(\s*[\w\"\[]|Add\(\s*(?:\w+\.Method|\"[A-Z]))"),
         ".rs": re.compile(r"\b(?:api_)?route(?:_with_tsr)?\b|\bresource\(|#\[(?:\w+::)?(?:get|post|put|patch|delete)\(|\b(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[ \t]+\"/"),
         **dict.fromkeys(JS, re.compile(rf"\.\s*(?:{'|'.join(METHODS)}|route|on|openapi|use)\s*[(<]|\bmethod\s*:\s*[\[\"'](?=[\s\S]{{0,600}}?\b(?:path|url)\s*:)|\b(?:path|url)\s*:\s*[\"'](?=[\s\S]{{0,600}}?\bmethod\s*:)|use server|rocedure\b|\bon(?:Request|Call)\b|\bdefineAction\b|\bcreateServerFn\b|@(?:\w*Controller|Route|Resolver|WebSocketGateway)\b"))}


def doors(sources: Sources) -> list[Door]:
    """Every place a request can reach: first those that ask nobody and change something."""
    found: dict[tuple[str, int, str, str], Door] = {}
    for name, text in sources.code.items():
        suffix = PurePosixPath(name).suffix.lower()
        by_place = is_addressed(name, sources.settings, sources.others) or name in sources.listed or re.search(r"(?:^|/)convex/|\.remote\.", name)
        if (reader := READERS.get(suffix) or by_place and script_doors) and (by_place or HINTS[suffix].search(text)):
            for door in reader(sources, name, sources.read(name)):
                if (first := found.setdefault((name, door.line, door.name, door.fingerprint), door)) is not door:
                    first.hung += door.hung  # Its router hangs under the same address in two places.
    return sorted(found.values(), key=lambda door: (door.check is not None, door.owner, not door.changes, not door.takes_id, door.file, door.line))
