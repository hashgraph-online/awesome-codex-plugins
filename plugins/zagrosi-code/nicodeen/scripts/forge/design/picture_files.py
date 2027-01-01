"""Whether what the pictures on a page show comes from another file than before, as far as anyone can know."""
from __future__ import annotations

from collections.abc import Collection, Iterable
import re

from .compare_visit import Visit, server_path

FRAMES = {"iframe", "object", "embed"}  # What holds a page of its own.
FILMS = FRAMES | {"canvas", "video"}  # What draws by means that a page's elements do not tell of.
ADDRESS = re.compile(r'url\("([^"]*)"\)')


def _addresses(seen: Visit, names: tuple[str, ...]) -> dict[int, set[str]]:
    """Where each element has its pictures from: its own, those that a drawing takes in, the one before a film starts, the one behind it or around it, or the one before an item of a list."""
    behind, (picture, display, mark) = [names.index(name) for name in ("background-image", "mask-image", "border-image")], map(names.index, ("picture", "display", "list-style-image"))
    found: dict[int, set[str]] = {}
    for rows in (seen.rows, *(stop.rows for stop in seen.stops)):
        for at, row in rows.items():
            tag, drawn = seen.kin[at].tag, row.look[picture].split(" ")
            addresses = [row.words, *drawn[3:]] if tag in FRAMES | {"img", "video"} else drawn[2:] if tag == "svg" else drawn if tag == "input" else []
            behind_it = [*(row.look[one] for one in behind), row.look[mark] if row.look[display] == "list-item" else "", row.words if tag[0] == ":" else ""]
            for address in [*addresses, *ADDRESS.findall(" ".join(behind_it))]:
                if address.partition("#")[0].strip("/"):
                    found.setdefault(at, set()).add(address.partition("#")[0])
    return found


def _other(old: dict[str, int | None], new: dict[str, int | None], address: str) -> bool | None:
    """Whether a program answers this address with another picture now. Another site gives both versions the same one."""
    if "://" in address or address.startswith("data:"):
        return False
    numbers = old.get(address), new.get(address)
    return None if None in numbers else numbers[0] != numbers[1]


def _any(answers: Iterable[bool | None]) -> bool | None:
    every = {*answers}
    return True if True in every else None if None in every else False


def replaced(old: Visit, new: Visit, files: Collection[str] | None, served: bool, redrawn: bool) -> dict[int, bool | None]:
    """For all that show a picture whether that is another one, or None where nobody knows. `files` are those that changed, unless programs have `served` both pages, and None where nobody knows those
    either. A canvas that cannot be read, or a picture that a script made, is the same where scripts have `redrawn` theirs from the same."""
    names, ours = new.every_name, [f"/{file.lstrip('/')}".casefold() for file in files or ()]
    inside = {address for address in old.frames.keys() | new.frames.keys() if old.frames.get(address) != new.frames.get(address)}
    shown = _addresses(new, names)
    stray = inside - set().union(*(addresses for at, addresses in shown.items() if new.kin[at].tag in FRAMES))  # In a page inside one of those.
    found: dict[int, bool | None] = {}
    for at, kin in new.kin.items():
        answers = []
        for address in shown.get(at, ()):
            if address.startswith("blob:"):
                answers.append(False if redrawn else None)
            elif served:
                answers.append(_other(old.pictures, new.pictures, address) if kin.tag not in FRAMES else False)
            elif path := server_path(address).casefold():
                answers.append(any(file.endswith(path) for file in ours))
        if kin.tag in FRAMES:
            answers.append(bool(stray or inside & shown.get(at, set())))
        if kin.tag == "canvas":
            answers.append(False if redrawn or not any(row and row.look[names.index("picture")].endswith("?") for row in (new.rows.get(at), *(stop.rows.get(at) for stop in new.stops))) else None)
        if answers:
            found[at] = None if files is None else _any(answers)
    return found
