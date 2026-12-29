"""Pictures for a page: one shoot whose pictures belong together or lie inside each other, and each of them made ready for the web."""
from __future__ import annotations

import base64
from collections.abc import Collection
from pathlib import Path
import re
import shutil
import struct
import sys
from typing import Any, NamedTuple
from urllib.parse import unquote

from ..core import child_process, storage
from . import browser as _browser

SHAPES = {"wide": ("landscape", 1536, 1024), "tall": ("portrait", 1024, 1536), "square": ("square", 1024, 1024)}
KINDS = {".webp": "webp", ".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png"}
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
OWN = re.compile(r"sheet|joins|lines|frame-.*|.*-2x")  # Files the command writes itself.
KEYS = ("shape", "shows", "from", "like", "clear", "around", "within", "joins", "look", "page")
MIDDLE = 0.2  # How wide a picture lies in the one painted around it: five times the distance.
PARTS = tuple((left, top, 0.56) for top in (0.0, 0.44) for left in (0.0, 0.44))  # Four close takes that overlap where they are joined.
KEPT = 0.35  # Below this likeness a picture has lost what it was painted around.
EACH = 180  # Seconds one picture may take.
CODEX = ["exec", "--ignore-user-config", "--ignore-rules", "--ephemeral", "--sandbox", "workspace-write", "--skip-git-repo-check",
         "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="low"',
         *(part for feature in ("apps", "browser_use", "computer_use", "hooks", "multi_agent") for part in ("--disable", feature))]
CALL = """Use your built-in image generation tool to make the pictures below, one call each, in this order. Do not write code, browse or explain.
Before you edit or follow a picture that is named here, open it with view_image. Copy each finished picture into the current directory
under its name. Then reply with only the names and pixel sizes.
"""
HAND = """Make the pictures below with your image tool, one call each, in this order. Before you edit or follow a picture that is named here, open it.
Save each finished picture in {folder} under its name.
"""
ORDER = """
All of them belong to one shoot and must look it. {look}
No text, logos or watermarks in any picture, unless its own lines below ask for them.
"""


class Shot(NamedTuple):
    name: str
    shape: str
    shows: str
    source: str  # A picture of the shoot that this one edits, seen from the same camera.
    like: str  # A picture of the shoot whose scene or look this one follows.
    clear: bool
    around: dict[str, tuple[float, float, float]]  # Pictures of the shoot this one is painted around, each at a left, top and width.
    within: dict[str, tuple[float, float, float]]  # The picture this one is a close look into, and where in it.
    look: str  # A look of its own, while several are compared.
    joins: tuple[str, ...] = ()  # Two pictures that stand side by side: this one is where they meet, half of each, painted as one.
    page: str = ""  # A page beside the list that draws this picture itself: no image tool is asked.
    traced: bool = False  # The picture it is made from is such a drawing, and this is its photograph.


def _places(rows: dict[str, Any], name: str, key: str) -> dict[str, tuple[float, float, float]]:
    """The pictures one is painted `around` or looks `within`, each with the place where the smaller lies in the larger."""
    given, tall = rows[name].get(key, {}), {shape: high / wide for shape, (_, wide, high) in SHAPES.items()}
    places = {given: None} if isinstance(given, str) and key == "around" else given
    if not isinstance(places, dict) or key in rows[name] and not places or key == "within" and len(places) > 1:
        raise ValueError(f"“{name}” lies `around` another picture, or around several with their left, top and width" if key == "around" else
                         f"“{name}” looks `within` one other picture, at its left, top and width")
    kept = {}
    for other, place in places.items():
        if other not in rows or other == name or not isinstance(rows[other], dict):
            raise ValueError(f"“{name}” is made {key} “{other}”, which is not another picture of the shoot")
        inner, outer = (other, name) if key == "around" else (name, other)
        share = tall.get(rows[inner].get("shape", "wide"), 1) / tall.get(rows[outer].get("shape", "wide"), 1)
        place = place or [0.5 - MIDDLE / 2, 0.5 - MIDDLE * share / 2, MIDDLE]
        whole = isinstance(place, list) and len(place) == 3 and all(isinstance(part, (int, float)) for part in place)
        left, top, width = place if whole else (0, 0, 0)
        if not 0.05 <= width <= 0.6 or min(left, top) < 0 or left + width > 1 or top + width * share > 1:
            raise ValueError(f"“{inner}” lies in “{outer}” at [left, top, width], from 0 to 1, inside the frame and .05 to .6 wide")
        kept[other] = (left, top, width)
    return kept


def load(path: Path) -> tuple[str, list[Shot]]:
    """The look every picture shares, and the pictures, each after the ones it is made from."""
    data = storage.load_json(path)
    rows = data.get("pictures") if isinstance(data, dict) else None
    if not isinstance(rows, dict) or not rows or not isinstance(look := data.get("look"), str) or not look.strip():
        raise ValueError(f"{path}: a shoot has a `look` that all its pictures share, and its `pictures` by name")
    shots: dict[str, Shot] = {}
    for name, row in rows.items():
        if not NAME.fullmatch(name):
            raise ValueError(f"{path}: name a picture in lowercase letters, digits and hyphens, not “{name}”")
        if OWN.fullmatch(name):
            raise ValueError(f"{path}: call “{name}” something else: `design pictures` writes a file of that name itself")
        if not isinstance(row, dict) or row.keys() - KEYS:
            raise ValueError(f"{path}: “{name}” may hold {', '.join(KEYS)}")
        if "page" in row:
            if row.keys() - {"page", "shape", "shows"} or not isinstance(row["page"], str) or not row["page"].strip() or row.get("shape", "wide") not in list(SHAPES):
                raise ValueError(f"{path}: “{name}” is drawn by its `page`, a file beside this list, so it has no more than a `shape`")
            relative = unquote(re.split(r"[?#]", row["page"].strip())[0])
            invalid = f"{path}: “{name}” is drawn by {row['page']}, which is no file beside this list"
            # Reject URLs and rooted paths before asking Windows to stat them as local filenames.
            if relative.startswith(("/", "\\")) or ":" in relative:
                raise ValueError(invalid)
            home = storage.resolve_path(path.parent)
            drawing = storage.resolve_path(home / relative)
            if not drawing.is_relative_to(home) or not drawing.is_file():
                raise ValueError(invalid)
            shots[name] = Shot(name, row.get("shape", "wide"), "", "", "", False, {}, {}, "", page=row["page"].strip())
            continue
        if row.get("shape", "wide") not in list(SHAPES) or not isinstance(row.get("shows"), str) or not row["shows"].strip():
            raise ValueError(f"{path}: “{name}” says what it `shows`, in the `shape` {', '.join(SHAPES)}")
        if not isinstance(row.get("look", ""), str):
            raise ValueError(f"{path}: the `look` of “{name}” is one line of text")
        try:
            around, within = (_places(rows, name, key) for key in ("around", "within"))
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from None
        made = [key for key in ("around", "within", "joins") if key in row]
        if made and len({"from", "like", "clear", *made} & row.keys()) > 1:
            raise ValueError(f"{path}: “{name}” is made with `{made[0]}`, so it has none of `from`, `like`, `clear` and the others")
        joins = row.get("joins", [])
        if "joins" in row and (not isinstance(joins, list) or len(joins) != 2 or name in joins or not all(isinstance(rows.get(other), dict) for other in joins)
                               or len({rows[other].get("shape", "wide") for other in joins} | {row.get("shape", "wide")}) != 1):
            raise ValueError(f"{path}: “{name}” `joins` two other pictures of its own shape, the left one first")
        for key in {"from", "like"} & row.keys():
            if not isinstance(row[key], str) or row[key] not in rows or row[key] == name:
                raise ValueError(f"{path}: “{name}” is made {key} “{row[key]}”, which is not another picture of the shoot")
        shots[name] = Shot(name, row.get("shape", "wide"), " ".join(row["shows"].split()), row.get("from", ""), row.get("like", ""), row.get("clear") is True, around, within, " ".join(row.get("look", "").split()), tuple(joins),
                           traced="page" in rows.get(row.get("from"), {}))
    ready: list[Shot] = []
    while len(ready) < len(shots):
        done = {shot.name for shot in ready}
        able = [shot for shot in shots.values() if shot.name not in done and needs(shot) <= done]
        if not able:
            raise ValueError(f"{path}: some pictures are made from each other in a circle")
        ready += able
    return " ".join(look.split()), ready


def needs(shot: Shot) -> set[str]:
    """The pictures that must be there before this one can be made."""
    return {shot.source, shot.like, *shot.around, *shot.within, *shot.joins} - {""}


def order(look: str, shots: list[Shot], mend: Collection[str] = (), folder: Path | None = None) -> str:
    """The shoot in the words an image tool needs: for a Codex that is called for it, or for an agent that puts the pictures into a folder itself."""
    lines = [(HAND.format(folder=folder) if folder else CALL) + ORDER.format(look=look)]
    for number, shot in enumerate(shots, 1):
        frame, width, height = SHAPES[shot.shape]
        text = f"{number}. {shot.name}.png, {frame} {width}x{height}{', on a transparent background' if shot.clear else ''}. "
        if shot.name in mend:
            spots = " and ".join(f"from {left:.0%} to {left + width:.0%} of the width around {top + width / 2:.0%} of the height" for left, top, width in shot.around.values())
            text += (f"An edit of frame-{shot.name}.png, from the same locked camera. A small sharp-edged picture was pasted into it, {spots}. Repair the join: across its edges the "
                     f"ground, lines, coasts, shadows and colours run on without a break, and nothing ends at a straight edge. The pasted part keeps its exact place, size and look. {shot.shows}")
        elif shot.around:
            _, (_, _, share) = next(iter(shot.around.items()))
            text += (f"It starts from frame-{shot.name}.png, a photograph of which only {'a small part is' if len(shot.around) == 1 else 'small parts are'} painted yet; the flat grey around "
                     f"is still empty. Open it with view_image first, then make an edit of it that paints all of the grey. The camera has moved back to {round(1 / share)} times the distance, "
                     "along the same line of sight. The painted part keeps its exact place, size, content and light, pixel for pixel, and the new surroundings join it without any seam, "
                     f"border, frame or change of tone, at the same scale, so that everything new is as small as the things in it. Around it: {shot.shows}")
        elif shot.joins:
            text += (f"An edit of frame-{shot.name}.png. That file was pasted together from two photographs, {' and '.join(f'{one}.png' for one in shot.joins)}, that meet at the exact middle of its "
                     "width in one straight cut. Open it with view_image first, then make one photograph of it. Whatever crosses the middle runs through without a break: edges, lines, slabs, cloth, "
                     "ground and shadows meet at one height, one width and one brightness, with their texture running on. Where the light, the weather or the hour differ, they change little by little "
                     f"over the middle half of the frame, never at a line. Away from the middle everything keeps its exact place, size, colour and look, pixel for pixel. {shot.shows}")
        elif shot.within:
            text += (f"An edit of frame-{shot.name}.png. That file is a small part of {next(iter(shot.within))}.png, enlarged, so it is soft. Open it with view_image first, then take this very "
                     "part again from close up, along the same line of sight: every object keeps its exact place, size, colour and light in the frame, and now everything is sharp, with the fine "
                     f"detail, texture and depth a camera sees from this near. Nothing moves, and nothing is added at the edges. {shot.shows}")
        elif shot.traced:
            text += (f"A photograph of exactly what {shot.source}.png draws, taken from the same place through the same lens. That file is a line drawing: open it with view_image first, then make "
                     "an edit of it. Every edge in it stays in its place, to the pixel: outlines, openings, joints, whatever stands in front of what. But nothing looks drawn any more: no black "
                     f"lines, no flat tones, everything is real, with its material, weight, wear and light. {shot.shows}")
        elif shot.source and shot.clear:
            text += (f"Cut out of {shot.source}.png, from the same locked camera. {shot.shows} What stays keeps its exact place, size, light and detail; "
                     "everything else, shadows too, is gone and fully transparent.")
        elif shot.source:
            text += (f"An edit of {shot.source}.png, from the same locked camera. {shot.shows} Keep everything else exactly the same, pixel for pixel "
                     "where possible: the framing, the light and every object not named here.")
        elif shot.like:
            text += f"The scene and look of {shot.like}.png, composed for this frame. {shot.shows}"
        else:
            text += shot.shows
        lines.append(f"{text} Only this picture leaves the shared look; its own is: {shot.look}" if shot.look else text)
    return "\n".join(lines)


def make(browser: _browser.Browser, folder: Path, look: str, shots: list[Shot], model: str | None, mend: Collection[str] = ()) -> dict[str, Any]:
    """Have Codex take the pictures into a folder; what is missing afterwards comes back with what Codex said."""
    codex = shutil.which("codex")
    if not codex:
        raise FileNotFoundError("Codex is not installed here, and nicodeen takes pictures with its image tool. Hand the words `--print` gives "
                                "to an image tool you have, or use the user's own pictures.")
    folder.mkdir(parents=True, exist_ok=True)
    left, said, seconds, notes = list(shots), "", 0.0, []
    while left:  # A picture around or within another one starts from a frame made of it, so it waits for the next call.
        now = batch(left)
        frame(browser, folder, now, mend)
        before = {shot.name: _stamp(folder / f"{shot.name}.png") for shot in now}
        ran = child_process.execute([codex, *CODEX, *(["--model", model] if model else []), "-"], folder, prompt=order(look, now, mend),
                                    timeout=60 + EACH * len(now))
        seconds += ran["seconds"]
        said = "Codex ran out of time." if ran["timed_out"] else (ran["stdout"].strip() or ran["stderr"].strip())[-600:]
        lost = [shot for shot in now if not size(path := folder / f"{shot.name}.png") or _stamp(path) == before[shot.name]]
        left = [shot for shot in left if shot in lost or shot not in now]
        notes += level(browser, folder, [shot for shot in now if shot not in lost])  # Before the next call looks into them.
        if lost:
            break
        print(f"{', '.join(shot.name for shot in now)}: taken in {ran['seconds']:.0f} s{f', {len(left)} to go' if left else ''}", file=sys.stderr, flush=True)
    return {"missing": [shot.name for shot in left], "said": said, "seconds": round(seconds, 1), "notes": notes}


def batch(shots: list[Shot]) -> list[Shot]:
    """The pictures one call can make: those that wait for no frame, in the order given."""
    now: list[Shot] = []
    waiting = {shot.name for shot in shots}
    for shot in shots:
        here = {one.name for one in now}
        if not waiting & {*shot.around, *shot.within, *shot.joins} and needs(shot) & waiting <= here:
            now.append(shot)
    return now


def frame(browser: _browser.Browser, folder: Path, shots: list[Shot], mend: Collection[str] = ()) -> None:
    """Lay what a picture is painted around into its empty frame, or back into the picture itself to mend their join; enlarge what another looks into."""
    if not any(shot.around or shot.within or shot.joins for shot in shots):
        return
    page = browser.page()
    try:
        for shot in shots:
            if shot.around:
                parts = [[_read(folder, name), *place] for name, place in shot.around.items()]
                drawn = page.evaluate(FRAME, _read(folder, shot.name) if shot.name in mend else None, *SHAPES[shot.shape][1:], parts)
            elif shot.within:
                (outer, place), = shot.within.items()
                drawn = page.evaluate(CLOSE, _read(folder, outer), *SHAPES[shot.shape][1:], place)
            elif shot.joins:
                drawn = page.evaluate(MEET, *(_read(folder, name) for name in shot.joins), *SHAPES[shot.shape][1:])
            else:
                continue
            storage.write_bytes(folder / f"frame-{shot.name}.png", base64.b64decode(drawn))
    finally:
        page.close()


def sharpen(browser: _browser.Browser, folder: Path, look: str, shot: Shot, model: str | None) -> tuple[Path | None, dict[str, Any]]:
    """Take a finished picture again in four parts from close up, and join them to one of twice its size."""
    parts, close = folder / "parts", [Shot(f"{shot.name}-{number}", shot.shape, f"One quarter of a picture that shows this: {shot.shows}", "", "", shot.clear, {}, {shot.name: place}, shot.look)
                                      for number, place in enumerate(PARTS, 1)]
    storage.write_bytes(parts / f"{shot.name}.png", (folder / f"{shot.name}.png").read_bytes())
    done = make(browser, parts, look, close, model)
    if done["missing"]:
        return None, done
    joins, page = nest(browser, parts, close), browser.page()
    try:
        drawn = page.evaluate(JOIN, _read(parts, shot.name), [[_read(parts, join["name"]), join["spot"]] for join in joins], seconds=90)
    finally:
        page.close()
    storage.write_bytes(out := folder / f"{shot.name}-2x.png", base64.b64decode(drawn), new_mode=0o644)
    return out, done


def drawn(browser: _browser.Browser, site: str, folder: Path, shots: list[Shot]) -> list[str]:
    """Take the pictures that a page of the user's draws itself, exactly as large as a picture, and say what went wrong. A page with a fault leaves no picture, or a photograph would be made from it."""
    said = []
    for shot in shots:
        page = browser.page()
        try:
            page.viewport(*SHAPES[shot.shape][1:])
            page.open(f"{site}/{shot.page}")
            browser.listen(0.5)  # A drawing may need a moment after its scripts have loaded.
            if problems := page.problems():
                said += [f"{shot.name}: {problem}" for problem in problems]
            else:
                storage.write_bytes(folder / f"{shot.name}.png", page.capture(small=True), new_mode=0o644)
        finally:
            page.close()
    return said


def level(browser: _browser.Browser, folder: Path, shots: list[Shot]) -> list[str]:
    """An image tool often moves what it was asked to leave alone. Lay each edit exactly over the picture it was made from, and tell what cannot be."""
    if not (edits := [shot for shot in shots if shot.source and not shot.clear or shot.joins]):
        return []
    page, said = browser.page(), []
    try:
        for shot in edits:
            original = f"frame-{shot.name}" if shot.joins else shot.source
            done = page.evaluate(TRACE if shot.traced else LEVEL, _read(folder, original), _read(folder, shot.name), seconds=60)
            if done["state"] == "laid" and shot.traced:
                storage.write_bytes(folder / f"{shot.name}.png", base64.b64decode(done["saved"]), new_mode=0o644)
                said.append(f"{shot.name} left its drawing by up to {done['far']} px and has been bent onto it: every line lies on its edge.")
            elif shot.traced and done["state"] in ("unlike", "blank"):
                said.append(f"{shot.name} does not follow {original}: take it again with --only {shot.name}." if done["state"] == "unlike" else
                            f"{original} shows almost no lines: open it, repair its page and take it again with --only {original}.")
            elif done["state"] == "laid":
                storage.write_bytes(folder / f"{shot.name}.png", base64.b64decode(done["saved"]), new_mode=0o644)
                said.append(f"{shot.name} came back {done['far']} px out of place and lies exactly over {original} again.")
            elif done["state"] == "torn":
                said.append(f"Part of {shot.name}, {done['across']}% across and {done['down']}% down, moved {done['far']} px against {original}: take it again with --only {shot.name}.")
            elif done["state"] == "unlike":
                said.append(f"{shot.name} looks too unlike {original} to measure whether anything moved: compare them on the sheet.")
    finally:
        page.close()
    return said


def lined(browser: _browser.Browser, folder: Path, shots: list[Shot]) -> list[tuple[str, bytes]]:
    """Each photograph under the lines of the drawing it was taken from: an eye sees at once what no measure of the whole does, such as one screw that is too large."""
    if not (traced := [shot for shot in shots if shot.traced and size(folder / f"{shot.name}.png") and size(folder / f"{shot.source}.png")]):
        return []
    page = browser.page()
    try:
        return [(shot.name, base64.b64decode(page.evaluate(OVER, _read(folder, shot.source), _read(folder, shot.name)))) for shot in traced]
    finally:
        page.close()


def nest(browser: _browser.Browser, folder: Path, shots: list[Shot]) -> list[dict[str, Any]]:
    """Where each picture really lies in the one painted around it, how their tones differ there, and a close look at the join."""
    page, found = browser.page(), []
    try:
        for shot in shots:
            for outer, inner, place in (*((shot.name, name, place) for name, place in shot.around.items()), *((name, shot.name, place) for name, place in shot.within.items())):
                if size(folder / f"{outer}.png") and size(folder / f"{inner}.png"):
                    found.append({"name": inner, "in": outer, **page.evaluate(NEST, _read(folder, outer), _read(folder, inner), place)})
    finally:
        page.close()
    return found


def world(shots: list[Shot], joins: list[dict[str, Any]]) -> str:
    """The places of all pictures as a module for `kit/take.js`: what lies in what, and which picture is another state of one."""
    known = {shot.name: shot for shot in shots}

    apart: set[str] = set()

    def first(shot: Shot) -> str:
        """A state follows its original, unless it has a place of its own in a row."""
        while shot.source and not shot.traced and shot.name not in apart:
            shot = known[shot.source]
        return shot.name

    def row(name: str, previous: dict[str, str]) -> set[str]:
        """The pictures to this point, stopping at the beginning even for a panorama that wraps."""
        seen = {name}
        while name in previous and previous[name] not in seen:
            name = previous[name]
            seen.add(name)
        return seen

    # Find stretches made from another panel in their row before placing any of them.
    # The shoot may list the right-hand join before the left-hand one.
    seams = [shot.joins for shot in shots if shot.joins]
    previous = {right: left for left, right in seams}
    roots = {name: first(shot) for name, shot in known.items()}
    for left, right in seams:
        if right != roots[right] and any(roots[name] == roots[right] for name in row(left, previous) if name != right):
            apart.add(right)

    beside: dict[str, str] = {}
    for left, right in seams:
        start, end = first(known[left]), first(known[right])
        if end not in row(start, beside):
            beside[end] = start
    pairs = [*((join["name"], join["in"]) for join in joins), *((shot.name, *shot.joins) for shot in shots if shot.joins)]
    used, rows = {first(known[name]) for pair in pairs for name in pair}, []
    # A place that was measured on a state is the place of the picture it is a state of; what was measured on that one itself comes last and wins.
    inner = {first(known[join["name"]]): join for join in sorted(joins, key=lambda join: first(known[join["name"]]) == join["name"])}
    for _ in beside:  # A row lies where any of it was measured, counted back to its left end, which places the others.
        for right, left in beside.items():
            if left not in inner and (join := inner.get(right)):
                x, y, width = join["spot"]
                inner[left] = {**join, "spot": [round(x - width, 4), y, width]}
    for shot in shots:
        if shot.clear or shot.page or first(shot) not in used:
            continue
        says = []
        if shot.joins:  # Half on each of the two, and melted into them to the left and the right alone.
            says.append(f"in: '{shot.joins[1]}', spot: [-0.5, 0, 1], cut: [0.14, -0.2, 0.86, 1.2], melt: 0.2")
        elif shot.name in beside:
            says.append(f"beside: '{beside[shot.name]}'")
        elif first(shot) != shot.name:
            says.append(f"over: '{first(shot)}'")
        elif join := inner.get(shot.name):
            says.append(f"in: '{join['in']}', spot: {join['spot']}, tone: {join['tone']}")
        if shot.shape != "wide":
            says.append(f"ratio: {'1.5' if shot.shape == 'tall' else '1'}")
        rows.append(f"  '{shot.name}': {{ {', '.join(says)} }}," if says else f"  '{shot.name}': {{}},")
    return "\n".join(["// Where each picture lies in the next, measured by `design pictures`. Give it to `take()`, with a `src` for each.", "export default {", *rows, "};", ""])


def _read(folder: Path, name: str) -> str:
    return base64.b64encode((folder / f"{name}.png").read_bytes()).decode()


def _stamp(path: Path) -> tuple[int, int] | None:
    """What tells a new picture from the one it replaces."""
    try:
        return (known := path.stat()).st_mtime_ns, known.st_size
    except OSError:
        return None


def size(path: Path) -> tuple[int, int] | None:
    """A PNG's width and height, or nothing when the file is not one."""
    try:
        with path.open("rb") as file:
            head = file.read(24)
    except OSError:
        return None
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) == 24 else None


# Scripts for a blank page: read a picture, and shrink it in halves, which keeps it sharp.
LOAD = """const load = async data => { const image = new Image(); image.src = `data:image;base64,${data}`; await image.decode(); return image; };
  const pen = (width, height) => { const made = Object.assign(document.createElement("canvas"), {width, height}).getContext("2d", {willReadFrequently: true}); made.imageSmoothingQuality = "high"; return made; };
  const small = (image, width) => { let from = image, now = image.naturalWidth; const tall = image.naturalHeight / now; while (now / 2 > width) { now /= 2; const c = pen(Math.round(now), Math.round(now * tall)); c.drawImage(from, 0, 0, c.canvas.width, c.canvas.height); from = c.canvas; } return from; };"""
FRAME = f"""async (base, wide, high, parts) => {{ {LOAD}
  const out = pen(wide, high); out.fillStyle = "#808080"; out.fillRect(0, 0, wide, high); if (base) out.drawImage(await load(base), 0, 0, wide, high);
  for (const [data, left, top, width] of parts) {{ const image = await load(data), w = Math.round(width * wide); out.drawImage(small(image, w), Math.round(left * wide), Math.round(top * high), w, Math.round(w * image.naturalHeight / image.naturalWidth)); }}
  return out.canvas.toDataURL("image/png").split(",")[1]; }}"""
MEET = f"""async (left, right, wide, high) => {{ {LOAD}
  const [a, b] = await Promise.all([load(left), load(right)]), out = pen(wide, high), half = wide / 2;
  for (const [image, x] of [[a, -half], [b, half]]) out.drawImage(image, x, 0, wide, high);
  return out.canvas.toDataURL("image/png").split(",")[1]; }}"""
CLOSE = f"""async (data, wide, high, [left, top, width]) => {{ {LOAD}
  const image = await load(data), w = width * image.naturalWidth, out = pen(wide, high); out.drawImage(image, left * image.naturalWidth, top * image.naturalHeight, w, w * high / wide, 0, 0, wide, high);
  return out.canvas.toDataURL("image/png").split(",")[1]; }}"""
JOIN = f"""async (base, parts) => {{ {LOAD}
  const whole = await load(base), W = whole.naturalWidth * 2, H = whole.naturalHeight * 2, out = pen(W, H); out.drawImage(whole, 0, 0, W, H);
  for (const [data, [left, top, width]] of parts) {{
    const image = await load(data), w = Math.round(width * W), h = Math.round(w * image.naturalHeight / image.naturalWidth), x = Math.round(left * W), y = Math.round(top * H), part = pen(w, h); part.drawImage(image, 0, 0, w, h);
    // Every take comes back in slightly different tones, which shows on a plain wall. So whatever is coarser than a thirtieth of its width stays the original's; only the finer detail is new.
    const cols = 30, rows = Math.round(cols * h / w), coarse = (from, ...place) => {{ const some = pen(cols * 8, rows * 8), few = pen(cols, rows); some.drawImage(from, ...place, 0, 0, cols * 8, rows * 8); few.drawImage(some.canvas, 0, 0, cols, rows); return few.getImageData(0, 0, cols, rows).data; }};
    const was = coarse(whole, x / 2, y / 2, w / 2, h / 2), is = coarse(part.canvas, 0, 0, w, h), off = (u, v, c) => was[(v * cols + u) * 4 + c] - is[(v * cols + u) * 4 + c];
    const all = part.getImageData(0, 0, w, h), d = all.data, soft = w * .1, joined = [x > 12, y > 12, x + w < W - 12, y + h < H - 12];  // An edge of the picture itself stays hard.
    for (let j = 0, i = 0; j < h; j++) {{ const v = Math.min(rows - 1, Math.max(0, (j + .5) / h * rows - .5)), v0 = Math.min(rows - 2, Math.floor(v)), fv = v - v0;
      for (let k = 0; k < w; k++, i += 4) {{ const u = Math.min(cols - 1, Math.max(0, (k + .5) / w * cols - .5)), u0 = Math.min(cols - 2, Math.floor(u)), fu = u - u0, far = [k, j, w - 1 - k, h - 1 - j]; let a = 1; for (let e = 0; e < 4; e++) if (joined[e]) a = Math.min(a, far[e] / soft);
        for (let c = 0; c < 3; c++) d[i + c] += (off(u0, v0, c) * (1 - fu) + off(u0 + 1, v0, c) * fu) * (1 - fv) + (off(u0, v0 + 1, c) * (1 - fu) + off(u0 + 1, v0 + 1, c) * fu) * fv; d[i + 3] *= a * a * (3 - 2 * a); }} }}
    part.putImageData(all, 0, 0); out.drawImage(part.canvas, x, y); }}
  return out.canvas.toDataURL("image/png").split(",")[1]; }}"""
# How far each part of an edit lies from the same part of its original, by their outlines, which survive a change of light. One shift and
# scale for all parts is undone; parts that disagree have moved by themselves.
LEVEL = f"""async (before, after) => {{ {LOAD}
  const [A, B] = await Promise.all([load(before), load(after)]), W = A.naturalWidth, H = A.naturalHeight, middle = list => list.sort((a, b) => a - b)[list.length >> 1];
  const lines = (image, q) => {{ const w = Math.round(W * q), h = Math.round(H * q), c = pen(w, h); c.drawImage(image, 0, 0, w, h); const d = c.getImageData(0, 0, w, h).data, g = new Float32Array(w * h), grey = i => Math.sqrt(d[i] * .3 + d[i + 1] * .59 + d[i + 2] * .11);
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {{ const i = (y * w + x) * 4; g[y * w + x] = Math.min(3, Math.hypot(grey(i + 4) - grey(i - 4), grey(i + w * 4) - grey(i - w * 4))); }} return {{w, h, g}}; }};
  const match = (a, b, [x, y, w, h], [nx, ny], reach) => {{ let best = [-1, nx, ny]; for (let dy = ny - reach; dy <= ny + reach; dy++) for (let dx = nx - reach; dx <= nx + reach; dx++) {{ let n = 0, ma = 0, mb = 0, aa = 0, bb = 0, ab = 0;
      for (let j = Math.max(y, 1, 1 - dy); j < Math.min(y + h, a.h - 1, a.h - 1 - dy); j += 2) for (let i = Math.max(x, 1, 1 - dx); i < Math.min(x + w, a.w - 1, a.w - 1 - dx); i += 2) {{ const u = a.g[j * a.w + i], v = b.g[(j + dy) * a.w + i + dx]; n++; ma += u; mb += v; aa += u * u; bb += v * v; ab += u * v; }}
      const like = (ab - ma * mb / n) / Math.sqrt((aa - ma * ma / n) * (bb - mb * mb / n) + 1e-6); if (n > w * h / 12 && like > best[0]) best = [like, dx, dy]; }} return best; }};
  const q = 384 / W, rough = [A, B].map(one => lines(one, q)), full = [A, B].map(one => lines(one, 1)), parts = [];
  for (let j = 0; j < 3; j++) for (let i = 0; i < 4; i++) {{ const box = [i / 4 * W, j / 3 * H, W / 4, H / 3].map(Math.round); let some = 0; for (let y = box[1]; y < box[1] + box[3]; y += 4) for (let x = box[0]; x < box[0] + box[2]; x += 4) some += full[0].g[y * W + x] > .5; if (some < box[2] * box[3] / 16 * .01) continue;
    const [, dx, dy] = match(...rough, box.map(v => Math.round(v * q)), [0, 0], 20), [like, x, y] = match(...full, box, [Math.round(dx / q), Math.round(dy / q)], 4); parts.push({{x: box[0] + box[2] / 2, y: box[1] + box[3] / 2, dx: x, dy: y, like}}); }}
  const known = parts.filter(part => part.like > .45); if (known.length < Math.max(2, parts.length / 3)) return {{state: parts.length ? "unlike" : "same"}};
  // One scale and shift for all parts, by the middle of what each pair of them says.
  const grown = []; for (const a of known) for (const b of known) if (Math.hypot(a.x - b.x, a.y - b.y) > W / 3) grown.push(((a.x + a.dx - b.x - b.dx) * (a.x - b.x) + (a.y + a.dy - b.y - b.dy) * (a.y - b.y)) / ((a.x - b.x) ** 2 + (a.y - b.y) ** 2)); const s = grown.length ? middle(grown) : 1;
  const tx = middle(known.map(part => part.x + part.dx - s * part.x)), ty = middle(known.map(part => part.y + part.dy - s * part.y)), off = part => Math.hypot(part.x + part.dx - s * part.x - tx, part.y + part.dy - s * part.y - ty), far = part => Math.hypot(part.dx, part.dy);
  const loose = known.reduce((most, part) => off(part) > off(most) ? part : most), most = Math.round(Math.max(...known.map(far)));
  if (off(loose) > 4) {{ const worst = known.reduce((a, b) => far(b) > far(a) ? b : a); return {{state: "torn", far: Math.round(far(worst)), across: Math.round(worst.x / W * 100), down: Math.round(worst.y / H * 100)}}; }}
  if (most < 2) return {{state: "same"}};
  const out = pen(W, H); out.drawImage(B, 0, 0, W, H); out.drawImage(B, -tx / s, -ty / s, W / s, H / s); return {{state: "laid", far: most, saved: out.canvas.toDataURL("image/png").split(",")[1]}}; }}"""
# An image tool turns a drawing into a photograph and keeps its lines almost where they were. A net over the photograph is pulled until every line of the drawing
# lies on an edge again. Its threads may lean but hate to bend, so that a straight wall stays straight and only creases, where a wall meets the ground.
TRACE = f"""async (before, after) => {{ {LOAD}
  const [A, B] = await Promise.all([load(before), load(after)]), W = A.naturalWidth, H = A.naturalHeight, clamp = (v, low, high) => Math.min(high, Math.max(low, v));
  const grey = image => {{ const c = pen(W, H); c.drawImage(image, 0, 0, W, H); const d = c.getImageData(0, 0, W, H).data, g = new Float32Array(W * H); for (let i = 0; i < g.length; i++) g[i] = d[i * 4] * .3 + d[i * 4 + 1] * .59 + d[i * 4 + 2] * .11; return g; }};
  const blur = (g, r) => {{ for (let pass = 0; pass < 3; pass++) for (const [n, m, step, line] of [[W, H, 1, W], [H, W, W, 1]]) {{ const o = new Float32Array(g.length); for (let j = 0; j < m; j++) {{ const at = i => g[j * line + clamp(i, 0, n - 1) * step]; let sum = 0; for (let i = -r; i <= r; i++) sum += at(i); for (let i = 0; i < n; i++) {{ o[j * line + i * step] = sum / (2 * r + 1); sum += at(i + r + 1) - at(i - r); }} }} g = o; }} return g; }};
  // The ink of the drawing, its upright lines apart from its level ones, and the photograph's edges in both directions, evened out so that a brick wall does not outshout a roof line.
  const a = grey(A), b = grey(B), ink = [[], []], edges = [new Float32Array(W * H), new Float32Array(W * H)];
  for (let y = 3; y < H - 3; y++) for (let x = 3; x < W - 3; x++) {{ const i = y * W + x, across = Math.min(a[i - 2], a[i + 2]) - a[i], down = Math.min(a[i - 2 * W], a[i + 2 * W]) - a[i]; if (Math.max(across, down) > 50) ink[+(down >= across)].push([x, y]);
    edges[0][i] = Math.abs(b[i + 1 - W] + 2 * b[i + 1] + b[i + 1 + W] - b[i - 1 - W] - 2 * b[i - 1] - b[i - 1 + W]); edges[1][i] = Math.abs(b[i + W - 1] + 2 * b[i + W] + b[i + W + 1] - b[i - W - 1] - 2 * b[i - W] - b[i - W + 1]); }}
  if (ink[0].length + ink[1].length < 1500) return {{state: "blank"}};
  for (const e of edges) {{ const round = blur(e, 14); for (let i = 0; i < e.length; i++) e[i] = Math.min(1, e[i] / (round[i] * 3 + 32)); }}
  const cols = Math.round(W / 96), rows = Math.round(H / 96), across = cols + 1, all = across * (rows + 1), band = 2 * across + 2, net = [new Float64Array(all), new Float64Array(all)];
  const corners = (x, y) => {{ const u = x / W * cols, v = y / H * rows, i = Math.min(cols - 1, u | 0), j = Math.min(rows - 1, v | 0), n = j * across + i, s = u - i, t = v - j; return [[n, (1 - s) * (1 - t)], [n + 1, s * (1 - t)], [n + across, (1 - s) * t], [n + across + 1, s * t]]; }};
  const pull = (one, list) => {{ let sum = 0; for (const [n, share] of list) sum += one[n] * share; return sum; }}, value = (map, x, y) => map[clamp(Math.round(y), 0, H - 1) * W + clamp(Math.round(x), 0, W - 1)];
  const some = ink.map(list => list.filter((_, i) => !(i % Math.max(1, Math.round(list.length / 24000)))).map(([x, y]) => [x, y, corners(x, y)])), bends = [];
  for (let j = 0; j <= rows; j++) for (let i = 0; i <= cols; i++) {{ const n = j * across + i; if (i && i < cols) bends.push([[n - 1, 1], [n, -2], [n + 1, 1]]); if (j && j < rows) bends.push([[n - across, 1], [n, -2], [n + across, 1]]); if (i < cols && j < rows) bends.push([[n, 1], [n + 1, -1], [n + across, -1], [n + across + 1, 1]]); }}
  const solve = (M, r) => {{ for (let i = 0; i < all; i++) for (let j = i + 1; j < Math.min(all, i + band); j++) {{ const f = M[j][i] / M[i][i]; if (!f) continue; for (let k = i; k < Math.min(all, i + band); k++) M[j][k] -= f * M[i][k]; r[j] -= f * r[i]; }} for (let i = all - 1; i >= 0; i--) {{ for (let k = i + 1; k < Math.min(all, i + band); k++) r[i] -= M[i][k] * r[k]; r[i] /= M[i][i]; }} return r; }};
  // Every dot of ink looks across its line for the nearest strong edge, first far and roughly, then near and finely. Half way the threads take the shape they have found and give a little more.
  let rest = net.map(one => one.slice());
  for (const [reach, soft] of [[30, 8], [26, 6], [16, 4], [9, 2], [5, 1], [4, 1], [9, 2], [5, 1], [4, 1]]) {{ if (reach === 9) rest = net.map(one => one.slice()); for (const c of [0, 1]) {{ const map = blur(edges[c], soft), pulls = some[c].map(([x, y, own]) => {{ const px = x + pull(net[0], own), py = y + pull(net[1], own), now = pull(net[c], own); let best = 0, off = 0; for (let o = -reach; o <= reach; o++) {{ const e = value(map, px + (c ? 0 : o), py + (c ? o : 0)) * (1 - .35 * Math.abs(o) / reach); if (e > best) {{ best = e; off = o; }} }} return [own, now + off, best]; }});
    for (let round = 0; round < 4; round++) {{ const M = Array.from({{length: all}}, () => new Float64Array(all)), r = new Float64Array(all);
      for (const [own, to, sure] of pulls) {{ const w = sure / (1 + ((pull(net[c], own) - to) / (reach / 4 + 1)) ** 2); for (const [n, s] of own) {{ r[n] += w * s * to; for (const [m, z] of own) M[n][m] += w * s * z; }} }}
      for (const list of bends) {{ const was = pull(rest[c], list), w = 25 / (Math.abs(pull(net[c], list) - was) + .25); for (const [n, s] of list) {{ r[n] += w * s * was; for (const [m, z] of list) M[n][m] += w * s * z; }} }}
      for (let n = 0; n < all; n++) M[n][n] += .02; net[c].set(solve(M, r)); }} }} }}
  // How much more often its lines lie on edges than any place does by chance.
  const maps = edges.map(e => blur(e, 1)), hit = maps.reduce((sum, e, k) => some[k].reduce((sum, [x, y, own]) => sum + value(e, x + pull(net[0], own), y + pull(net[1], own)), sum), 0), chance = maps.reduce((sum, e, k) => sum + e.reduce((x, y) => x + y, 0) / e.length * some[k].length, 0), like = hit / chance;
  const moved = some.flat().map(([, , own]) => Math.hypot(pull(net[0], own), pull(net[1], own))).sort((a, b) => a - b), far = Math.round(moved.at(-1)); if (like < 1.5) return {{state: "unlike"}}; if (moved[Math.floor(moved.length * .95)] < 2) return {{state: "same"}};
  const w = B.naturalWidth, h = B.naturalHeight, k = w / W, c = pen(w, h); c.drawImage(B, 0, 0); const from = c.getImageData(0, 0, w, h).data, to = new ImageData(w, h), back = (v, most) => {{ v = Math.abs(v); return v > most ? 2 * most - v : v; }};  // Beyond an edge the picture is mirrored.
  for (let y = 0, o = 0; y < h; y++) for (let x = 0; x < w; x++) {{ const own = corners(x / k, y / k), px = back(x + pull(net[0], own) * k, w - 1.001), py = back(y + pull(net[1], own) * k, h - 1.001), i = ((py | 0) * w + (px | 0)) * 4, s = px % 1, t = py % 1; for (let z = 0; z < 4; z++, o++) to.data[o] = (from[i + z] * (1 - s) + from[i + 4 + z] * s) * (1 - t) + (from[i + w * 4 + z] * (1 - s) + from[i + w * 4 + 4 + z] * s) * t; }}
  c.putImageData(to, 0, 0); return {{state: "laid", far, saved: c.canvas.toDataURL("image/png").split(",")[1]}}; }}"""
OVER = f"""async (before, after) => {{ {LOAD}
  const [A, B] = await Promise.all([load(before), load(after)]), W = A.naturalWidth, H = A.naturalHeight, c = pen(W, H), over = pen(W, H); c.drawImage(A, 0, 0); over.drawImage(B, 0, 0, W, H); over.fillStyle = "#00e5ff";
  const d = c.getImageData(0, 0, W, H).data, a = new Float32Array(W * H); for (let i = 0; i < a.length; i++) a[i] = d[i * 4] * .3 + d[i * 4 + 1] * .59 + d[i * 4 + 2] * .11;
  for (let y = 3; y < H - 3; y++) for (let x = 3; x < W - 3; x++) {{ const i = y * W + x; if (Math.max(Math.min(a[i - 2], a[i + 2]), Math.min(a[i - 2 * W], a[i + 2 * W])) - a[i] > 50) over.fillRect(x - 1, y - 1, 2, 2); }}
  return over.canvas.toDataURL("image/webp", .9).split(",")[1]; }}"""
# The image tool keeps what it paints around, but often moves it a little. Look for it near its place, ever finer, and compare the tones along its edge.
# Stripes and grids look alike in many places: the one nearest to where the picture was put wins, and the answer says that it is not sure.
NEST = f"""async (outer, inner, [left, top, width], far = 72) => {{ {LOAD}
  const [P, C] = await Promise.all([load(outer), load(inner)]), W = P.naturalWidth, H = P.naturalHeight, w = width * W, h = w * C.naturalHeight / C.naturalWidth, X = left * W, Y = top * H, m = far + 24, tiny = small(C, w);
  const grey = context => {{ const {{width, height, data}} = context.getImageData(0, 0, context.canvas.width, context.canvas.height), g = new Float32Array(width * height); for (let i = 0; i < g.length; i++) g[i] = data[i * 4] * .3 + data[i * 4 + 1] * .59 + data[i * 4 + 2] * .11; return g; }};
  const search = (q, sizes, reach, step, [nx, ny]) => {{ const bw = Math.round((w + 2 * m) * q), bh = Math.round((h + 2 * m) * q), b = pen(bw, bh); b.drawImage(P, X - m, Y - m, w + 2 * m, h + 2 * m, 0, 0, bw, bh); const B = grey(b), tried = []; let best = [-2, 1, 0, 0], most = -2;
    for (const s of sizes) {{ const cw = Math.round(w * s * q), ch = Math.round(h * s * q), c = pen(cw, ch); c.drawImage(tiny, 0, 0, cw, ch); const A = grey(c);
      for (let dy = ny - reach; dy <= ny + reach; dy += step) for (let dx = nx - reach; dx <= nx + reach; dx += step) {{
        const x0 = Math.round(((w - w * s) / 2 + m + dx) * q), y0 = Math.round(((h - h * s) / 2 + m + dy) * q); if (x0 < 0 || y0 < 0 || x0 + cw > bw || y0 + ch > bh) continue; let ma = 0, mb = 0, n = 0, aa = 0, bb = 0, ab = 0;
        for (let y = 0; y < ch; y += 2) for (let x = 0; x < cw; x += 2) {{ ma += A[y * cw + x]; mb += B[(y0 + y) * bw + x0 + x]; n++; }} ma /= n; mb /= n;
        for (let y = 0; y < ch; y += 2) for (let x = 0; x < cw; x += 2) {{ const u = A[y * cw + x] - ma, v = B[(y0 + y) * bw + x0 + x] - mb; aa += u * u; bb += v * v; ab += u * v; }}
        const like = ab / Math.sqrt(aa * bb + 1e-9), worth = like - .05 * Math.hypot(dx, dy) / far - .1 * Math.abs(s - 1); tried.push([like, dx, dy]); if (worth > most) {{ most = worth; best = [like, s, dx, dy]; }} }} }}
    return [...best, !tried.some(([like, dx, dy]) => like > best[0] - .02 && Math.hypot(dx - best[2], dy - best[3]) > 14)]; }};
  const range = (a, b, n) => Array.from({{length: n}}, (_, i) => a + (b - a) * i / (n - 1));
  let [like, s, dx, dy, sure] = search(.34, range(.8, 1.36, 23), far, 6, [0, 0]); [like, s, dx, dy] = search(.6, range(s - .02, s + .02, 9), 6, 2, [dx, dy]); [like, s, dx, dy] = search(1, range(s - .005, s + .005, 5), 2, 1, [dx, dy]);
  const ww = w * s, hh = h * s, x = X + (w - ww) / 2 + dx, y = Y + (h - hh) / 2 + dy, one = pen(120, 80), two = pen(120, 80); one.drawImage(P, x, y, ww, hh, 0, 0, 120, 80); two.drawImage(small(C, 240), 0, 0, 120, 80);
  const rim = context => {{ const d = context.getImageData(0, 0, 120, 80).data; return [0, 1, 2].map(c => {{ let sum = 0, n = 0; for (let j = 0; j < 80; j++) for (let i = 0; i < 120; i++) if (i < 12 || j < 10 || i > 107 || j > 69) {{ sum += d[(j * 120 + i) * 4 + c]; n++; }} return sum / n; }}); }}, a = rim(one), b = rim(two), tone = a.map((v, i) => +(v / Math.max(1, b[i])).toFixed(3));
  // The join as the page will show it: the inner picture in the outer one's tones, melted in at its edges.
  const see = pen(600, Math.round(600 * hh / ww)), sw = 200, sh = Math.round(200 * hh / ww); see.drawImage(P, x - ww, y - hh, ww * 3, hh * 3, 0, 0, see.canvas.width, see.canvas.height);
  const patch = pen(sw, sh); patch.drawImage(small(C, 400), 0, 0, sw, sh); const pixels = patch.getImageData(0, 0, sw, sh), d = pixels.data; for (let i = 0; i < d.length; i += 4) {{ const px = i / 4 % sw, py = i / 4 / sw | 0, near = Math.min(1, Math.min(px, sw - 1 - px, py, sh - 1 - py) / 10); for (let c = 0; c < 3; c++) d[i + c] *= tone[c]; d[i + 3] = 255 * near * near * (3 - 2 * near); }}
  patch.putImageData(pixels, 0, 0); see.drawImage(patch.canvas, sw, sh);
  return {{like: +like.toFixed(2), sure, spot: [x / W, y / H, ww / W].map(v => +v.toFixed(4)), tone, look: see.canvas.toDataURL("image/webp", .9).split(",")[1], tall: see.canvas.height}}; }}"""
# Grade, scale and save one picture. With a ground, its backdrop becomes exactly that colour, so that the subject stands on the page itself.
# A cut-out can lose its empty margin, or come apart into the separate things on it.
PREPARE = """async (data, width, tone, ground, kind, quality, cut) => {
  const image = new Image(); image.src = `data:image;base64,${data}`;
  try { await image.decode(); } catch { return {error: "This is not a picture a browser can read"}; }
  const w = Math.min(!cut && width || image.naturalWidth, image.naturalWidth), h = Math.round(w * image.naturalHeight / image.naturalWidth), hex = c => "#" + c.map(v => Math.round(v).toString(16).padStart(2, "0")).join("");
  const canvas = Object.assign(document.createElement("canvas"), {width: w, height: h}), pen = canvas.getContext("2d", {willReadFrequently: true}); pen.imageSmoothingQuality = "high";
  if (tone) { pen.filter = tone; if (pen.filter === "none") return {error: `Not a CSS filter: ${tone}`}; } pen.drawImage(image, 0, 0, w, h); pen.filter = "none";
  const all = pen.getImageData(0, 0, w, h), d = all.data;
  const mean = (x, y, r = 24) => { const sum = [0, 0, 0]; let n = 0; for (let j = Math.max(0, y - r); j < Math.min(h, y + r); j += 3) for (let i = Math.max(0, x - r); i < Math.min(w, x + r); i += 3, n++) for (let c = 0; c < 3; c++) sum[c] += d[(j * w + i) * 4 + c]; return sum.map(v => v / n); };
  if (ground) {
    // The backdrop is a soft surface through what lies along the four edges. Hands, sleeves or a shadow that cross an edge do not fit it and are left out.
    const want = [1, 3, 5].map(i => parseInt(ground.slice(i, i + 2), 16)), rim = [], terms = (u, v) => [1, u, v, u * u, v * v, u * v], at = (surface, of) => surface.reduce((sum, k, i) => sum + k * of[i], 0);
    for (let i = 0; i <= 24; i++) for (const [u, v] of i % 2 ? [[i / 24, 0], [i / 24, 1], [0, i / 24], [1, i / 24]] : [[i / 24, 0], [i / 24, 1]]) rim.push({of: terms(u, v), rgb: mean(Math.round(u * (w - 1)), Math.round(v * (h - 1)), 12)});
    const solve = (rows, c) => { const m = terms(0, 0).map((_, i) => [...terms(0, 0).map((_, j) => rows.reduce((sum, r) => sum + r.of[i] * r.of[j], i === j ? 1e-4 : 0)), rows.reduce((sum, r) => sum + r.of[i] * r.rgb[c], 0)]);
      for (let i = 0; i < 6; i++) { const best = m.slice(i).reduce((top, row, k) => Math.abs(row[i]) > Math.abs(m[top][i]) ? k + i : top, i); [m[i], m[best]] = [m[best], m[i]]; for (let j = 0; j < 6; j++) if (j !== i) { const k = m[j][i] / m[i][i]; for (let x = i; x < 7; x++) m[j][x] -= k * m[i][x]; } } return m.map((row, i) => row[6] / row[i]); };
    let surface = [0, 1, 2].map(c => [rim.map(r => r.rgb[c]).sort((a, b) => a - b)[rim.length >> 1], 0, 0, 0, 0, 0]), fits;
    for (const most of [40, 25, 14, 9]) { fits = rim.filter(r => surface.every((one, c) => Math.abs(at(one, r.of) - r.rgb[c]) <= most)); if (fits.length < rim.length / 2) return {error: "Only a picture on one plain backdrop can take the page's colour"}; surface = [0, 1, 2].map(c => solve(fits, c)); }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const of = terms(x / (w - 1), y / (h - 1)), i = (y * w + x) * 4; let far = 0;
      // Measure against the original backdrop before preserving the subject's blacks and whites. The backdrop itself may be black or white.
      for (let c = 0; c < 3; c++) {
        const back = Math.min(254, Math.max(1, at(surface[c], of))), v = d[i + c];
        far = Math.max(far, Math.abs(v - back));
        d[i + c] = v < back ? v * want[c] / back : 255 - (255 - v) * (255 - want[c]) / (255 - back);
      }
      const stay = Math.min(1, Math.max(0, (far - 3) / 5)); for (let c = 0; c < 3; c++) d[i + c] = want[c] + (d[i + c] - want[c]) * stay;
    }
    pen.putImageData(all, 0, 0);
  }
  // The few colours the picture is made of, by share, for the page to borrow.
  const dots = []; for (let i = 0; i < d.length; i += 4 * Math.max(1, Math.round(w * h / 4000))) if (d[i + 3] > 200) dots.push([d[i], d[i + 1], d[i + 2]]);
  dots.sort((a, b) => a[0] + a[1] + a[2] - b[0] - b[1] - b[2]); let means = [0, 1, 2, 3, 4, 5].map(i => dots[Math.floor((i + .5) / 6 * dots.length)]), held;
  for (let round = 0; dots.length && round < 12; round++) { held = means.map(() => [0, 0, 0, 0]); for (const p of dots) { let best = 0, near = 1e9; means.forEach((m, i) => { const far = (m[0] - p[0]) ** 2 + (m[1] - p[1]) ** 2 + (m[2] - p[2]) ** 2; if (far < near) { near = far; best = i; } }); p.forEach((v, c) => held[best][c] += v); held[best][3]++; } means = held.map((s, i) => s[3] ? s.slice(0, 3).map(v => v / s[3]) : means[i]); }
  const save = async from => { const blob = await new Promise(done => from.toBlob(done, `image/${kind}`, quality)); return new Promise(done => { const reader = new FileReader(); reader.onload = () => done(reader.result.split(",")[1]); reader.readAsDataURL(blob); }); };
  if (cut) {
    // Image tools leave a haze around a cut-out and thin spots inside it. What is nearly gone goes, and what is nearly solid, away from the outline, becomes so.
    const solid = new Uint8Array(w * h), deep = new Uint8Array(w * h), Q = 4, cw = Math.ceil(w / Q), ch = Math.ceil(h / Q), cells = new Int32Array(cw * ch), reach = 3; let clear = 0;
    for (let i = 0; i < solid.length; i++) { solid[i] = +(d[i * 4 + 3] >= 110); clear += d[i * 4 + 3] < 26; } if (clear < w * h / 100) return {error: "Nothing around its subject is transparent, so there is nothing to cut along: take it with `clear`"};
    for (let y = reach; y < h - reach; y++) for (let x = reach; x < w - reach; x++) { const i = y * w + x; if (solid[i]) { let all = 1; for (let r = 1; all && r <= reach; r++) all = solid[i - r] & solid[i + r] & solid[i - r * w] & solid[i + r * w]; deep[i] = all; } }
    for (let i = 0; i < solid.length; i++) { const a = d[i * 4 + 3]; d[i * 4 + 3] = deep[i] ? 255 : Math.min(255, Math.max(0, (a - 26) * 1.24)); if (d[i * 4 + 3] > 90) cells[(i / w / Q | 0) * cw + (i % w / Q | 0)] = -1; }
    // One thing is what hangs together, across gaps of a few pixels.
    let things = []; for (let start = 0; start < cells.length; start++) if (cells[start] === -1) { const n = things.length + 1, todo = [start], box = [cw, ch, 0, 0]; let count = 0; cells[start] = n;
      while (todo.length) { const at = todo.pop(), x = at % cw, y = at / cw | 0; count++; box[0] = Math.min(box[0], x); box[1] = Math.min(box[1], y); box[2] = Math.max(box[2], x + 1); box[3] = Math.max(box[3], y + 1); for (let j = Math.max(0, y - 2); j <= Math.min(ch - 1, y + 2); j++) for (let i = Math.max(0, x - 2); i <= Math.min(cw - 1, x + 2); i++) if (cells[j * cw + i] === -1) { cells[j * cw + i] = n; todo.push(j * cw + i); } }
      things.push({n: [n], count, box}); }
    things = things.filter(one => one.count > cells.length * .0015); if (!things.length) return {error: "It holds nothing but haze"};
    if (cut === "trim") things = [{n: things.flatMap(one => one.n), box: [0, 1, 2, 3].map(k => Math[k < 2 ? "min" : "max"](...things.map(one => one.box[k])))}];
    else { const rows = []; for (const one of things.sort((a, b) => a.box[1] - b.box[1])) { const middle = (one.box[1] + one.box[3]) / 2, row = rows.find(row => middle < row[0].box[3] && middle > row[0].box[1]); if (row) row.push(one); else rows.push([one]); } things = rows.flatMap(row => row.sort((a, b) => a.box[0] - b.box[0])); }
    const pieces = []; for (const {n, box} of things) { const own = new Set(n), x = Math.max(0, box[0] * Q - 1), y = Math.max(0, box[1] * Q - 1), pw = Math.min(w, box[2] * Q + 1) - x, ph = Math.min(h, box[3] * Q + 1) - y, piece = new ImageData(pw, ph), p = piece.data;
      for (let j = 0; j < ph; j++) for (let i = 0; i < pw; i++) { const cell = ((y + j) / Q | 0) * cw + ((x + i) / Q | 0), from = ((y + j) * w + x + i) * 4, to = (j * pw + i) * 4, near = own.has(cells[cell]) || own.has(cells[cell + 1]) || own.has(cells[cell - 1]) || own.has(cells[cell + cw]) || own.has(cells[cell - cw]); if (near) for (let c = 0; c < 4; c++) p[to + c] = d[from + c]; }
      let sheet = Object.assign(document.createElement("canvas"), {width: pw, height: ph}); sheet.getContext("2d").putImageData(piece, 0, 0);
      if (width && width < pw) { const small = Object.assign(document.createElement("canvas"), {width, height: Math.round(ph * width / pw)}), to = small.getContext("2d"); to.imageSmoothingQuality = "high"; to.drawImage(sheet, 0, 0, small.width, small.height); sheet = small; }
      pieces.push({saved: await save(sheet), width: sheet.width, height: sheet.height}); }
    return {pieces};
  }
  const saved = await save(canvas);
  return {saved, width: w, height: h, edges: {top: hex(mean(w >> 1, 0)), right: hex(mean(w - 1, h >> 1)), bottom: hex(mean(w >> 1, h - 1)), left: hex(mean(0, h >> 1))},
    colours: dots.length ? means.map((m, i) => [hex(m), held[i][3]]).filter(row => row[1]).sort((a, b) => b[1] - a[1]).map(row => row[0]) : []};
}"""


def prepare(page: _browser.Page, source: Path, out: Path, *, width: int | None, tone: str | None, ground: str | None,
            quality: float, cut: str = "") -> list[dict[str, Any]]:
    """Write a picture for the page, and say its size, the colours at its edges and the ones it is made of. A cut-out is trimmed, or split into its things."""
    done = page.evaluate(PREPARE, base64.b64encode(source.read_bytes()).decode(), width, tone, ground, KINDS[out.suffix.lower()], quality, cut, seconds=60)
    if "error" in done:
        raise ValueError(f"{source}: {done['error']}.")
    rows = []
    for number, piece in enumerate(done.get("pieces", [done]), 1):
        path = out.with_name(f"{out.stem}-{number}{out.suffix}") if cut == "split" else out
        storage.write_bytes(path, data := base64.b64decode(piece.pop("saved")), new_mode=0o644)  # A web server may run as another user.
        rows.append({"picture": str(path), "bytes": len(data), **piece})
    return rows
