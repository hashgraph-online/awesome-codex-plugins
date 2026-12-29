"""The design commands: pictures, prepare, type, look, check and film."""
from __future__ import annotations

import base64
from contextlib import ExitStack, contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import sys
import threading
from typing import Any, BinaryIO, Iterator
from urllib.parse import quote, urlsplit

from ..core import output, storage, wording
from . import browser as _browser
from . import design_plan, installed_browser, site_pages

ADDRESS = re.compile(r"(?:https?|file|data):")


class _Files(SimpleHTTPRequestHandler):
    """Serves a site's folder as a host would, with the types a browser insists on whatever this system registers.

    The pages may not be the user's own, so nothing outside the folder, hidden or merely listed is handed out."""

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript",
                      ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".wasm": "application/wasm",
                      ".woff2": "font/woff2", ".webp": "image/webp", ".avif": "image/avif"}

    def send_head(self):
        self._range: tuple[int, int] | None = None
        if urlsplit(f"//{self.headers.get('Host', '')}").hostname not in (None, "127.0.0.1", "localhost"):  # Another site could call this port by a name of its own, and read the folder.
            self.send_error(404)
            return None
        asked = Path(self.translate_path(self.path))
        try:
            if asked.is_dir():
                asked = next(asked / name for name in ("index.html", "index.htm") if (asked / name).is_file())
            # Neither the name asked for nor the file a link leads to may be hidden or lie outside.
            parts = [*asked.relative_to(self.directory).parts, *self._real(asked).parts]
        except (OSError, ValueError, StopIteration):
            parts = [".outside"]
        if any(part.startswith(".") and part not in (".well-known", ".pnpm") for part in parts):
            self.send_error(404)
            return None
        self.server.serves(asked)
        # A film that the scroll winds is asked for piece by piece.
        part = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if not part or not asked.is_file() or int(part[1]) >= (size := asked.stat().st_size):
            return super().send_head()
        start, end = int(part[1]), min(int(part[2] or size - 1), size - 1)
        if end < start:
            return super().send_head()
        self._range = start, end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(asked)))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        return asked.open("rb")

    def _real(self, asked: Path) -> Path:
        """Where a file lies in the site, whatever links lead there. A worktree often borrows the packages of another checkout by a link."""
        real = asked.resolve()
        for packages in (folder.resolve() for folder in asked.parents if folder.name == "node_modules" and folder.is_relative_to(self.directory)):
            if packages.name == "node_modules" and real.is_relative_to(packages):
                return real.relative_to(packages)
        return real.relative_to(self.server.within)

    def send_error(self, code: int, *_: Any) -> None:
        """The same words for the same number: a page's console tells of a missing file as before, whatever is missing beside it."""
        super().send_error(code)

    def copyfile(self, source: BinaryIO, outputfile: BinaryIO) -> None:
        """Only GET needs the body. An open-ended range can be the whole film."""
        if self._range is None:
            return super().copyfile(source, outputfile)
        start, remaining = self._range
        source.seek(start)
        while remaining and (chunk := source.read(min(remaining, 64 * 1024))):
            outputfile.write(chunk)
            remaining -= len(chunk)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *_: object) -> None:
        """Say nothing: the browser reports what failed to load."""


@contextmanager
def served(target: str, root: str | None = None) -> Iterator[str]:
    """The address of a page: its own when it has one, else a local server's for as long as the block runs."""
    if ADDRESS.match(target):
        yield target
        return
    path = storage.existing_path(target)
    folder = storage.existing_path(root) if root else path.parent
    if not path.is_relative_to(folder):
        raise ValueError(f"{path} is not inside {folder}")
    with _site(folder) as site:
        yield f"{site}/{quote(path.relative_to(folder).as_posix())}"


class _Server(ThreadingHTTPServer):
    """Four browsers ask for a page's files at the same moment, and the usual line of five waiting callers turns some of them away."""

    daemon_threads = True
    request_queue_size = 128

    def __init__(self, folder: Path, within: Path | None) -> None:
        super().__init__(("127.0.0.1", 0), partial(_Files, directory=str(folder)))
        self.address = f"http://127.0.0.1:{self.server_port}"
        self.within = (within or folder).resolve()  # Where the links in it may lead.
        self.seen: dict[Path, tuple[int, int] | None] = {}  # What was asked for, and None for a file that isn't there.
        self.changed: set[str] = set()

    def handle_error(self, request: Any, client_address: Any) -> None:
        if not isinstance(sys.exc_info()[1], ConnectionError):  # A browser that goes to another page hangs up in the middle of a file.
            super().handle_error(request, client_address)

    def serves(self, path: Path) -> None:
        """A look or a check opens a page many times over some minutes. Remember a file that is no longer the one served before."""
        try:
            now = (known := path.stat()).st_mtime_ns, known.st_size
        except OSError:
            now = None
        if self.seen.setdefault(path, now) != now:
            self.changed.add(path.name)


@contextmanager
def _served(folder: Path, within: Path | None = None) -> Iterator[_Server]:
    """A local server for one folder, on a port of its own. Links in it may lead to what lies `within` a larger one."""
    installed_browser.confined()
    server = _Server(folder, within)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


@contextmanager
def _site(folder: Path) -> Iterator[str]:
    """The address of a folder that is served for as long as the block runs, which then tells of files that changed meanwhile."""
    with _served(folder) as server:
        try:
            yield server.address
        finally:
            if server.changed:
                print(f"Changed while this ran, so parts of the answer are about the page before and parts about it after: {wording.printable_text(', '.join(sorted(server.changed)))}. Run it again.", file=sys.stderr, flush=True)


def _answer(work, args) -> int:
    try:
        return work(args)
    except _browser.BrowserError as exc:
        # 126 is no verdict on the page, so a receipt never takes a missing browser or server for a failed check.
        code = "page-unreachable" if isinstance(exc, _browser.Unreachable) else "browser-unavailable"
        return output.print_json({"success": False, "error_code": code, "error": str(exc)}, 126)
    except (ValueError, OSError) as exc:
        said = site_pages.unasked(str(exc)) if isinstance(exc, OSError) else str(exc)  # The system names a file as somebody typed it.
        return output.print_json({"success": False, "error": said}, 2)
    except KeyboardInterrupt:  # All that was started has ended by now.
        print("Stopped.", file=sys.stderr)
        return 130


def _print(payload: dict, exit_code: int, lines) -> int:
    """The answer as JSON or as lines. Pages choose some of the words, so control characters show as text."""
    return output.print_json(payload, exit_code, text=lambda data: wording.printable_lines(lines(data)))


def _stems(labels: list[str]) -> list[str]:
    """A file name for each page or planned state, and no two the same."""
    stems: list[str] = []
    for label in labels:
        path = Path(urlsplit(label).path if ADDRESS.match(label) else label)
        name = path.parent.name if path.stem in ("", "index") else path.stem
        stem = re.sub(r"[^\w-]+", "-", name).strip("-").lower() or "page"
        stems.append(next(name for name in (stem, *(f"{stem}-{number}" for number in range(2, len(labels) + 1))) if name not in stems))
    return stems


@contextmanager
def _pages(args) -> Iterator[tuple[list[tuple[str, str, dict, bool]], design_plan.Plan | None]]:
    """What to look at: each page or planned state with its label, its address, how to reach it, and whether it opens its screen."""
    if bool(args.page) == bool(args.plan):
        raise ValueError("Name the pages to look at, or a --plan that lists them.")
    if not args.plan:
        with ExitStack() as stack:
            yield [(page, stack.enter_context(served(page, args.root)), {}, True) for page in args.page], None
        return
    plan = design_plan.load(args.plan)
    chosen = [state for state in plan.states if not args.screen or {state.screen, state.label} & set(args.screen)]
    if missing := set(args.screen) - {name for state in plan.states for name in (state.screen, state.label)}:
        raise ValueError(f"{plan.path} has no screen named {', '.join(sorted(missing))}")
    with _site(plan.root) as site:
        yield [(state.label, state.how["open"] if ADDRESS.match(state.how["open"]) else f"{site}/{state.how['open'].lstrip('/')}",
                state.how, not state.name) for state in chosen], plan


def _save(path: Path, data: bytes) -> None:
    """Pictures and films are made to be served, often by a web server that runs as another user."""
    storage.write_bytes(path, data, new_mode=0o644)


def _step(label: str, pages: list) -> None:
    """With several pages a look takes minutes, so say how far it is; the answer itself goes to standard output."""
    if len(pages) > 1:
        print(f"{wording.printable_text(label)}: done", file=sys.stderr, flush=True)


def _together(opened: list, browser: _browser.Browser) -> bytes:
    from . import design_look

    return design_look.sheet(browser, opened, columns=3 if len(opened) > 4 else 2)


def _listed(item: dict) -> str:
    """One kind of picture on a line: its file, or the first and last of several, and what they show."""
    last = Path(item["files"][-1]).name
    return f"{item['files'][0]}{f' to {last}' if len(item['files']) > 1 else ''}: {item['shows']}"


def look(args) -> int:
    def work(args) -> int:
        from . import design_look

        out = storage.resolve_path(args.out)
        sizes = [design_look.view(width) for width in args.width] or list(design_look.VIEWS)
        if any(not 200 <= size.width <= 3840 for size in sizes) or not 0 <= args.wait <= 60:
            raise ValueError("Widths run from 200 to 3840 pixels, and a wait up to 60 seconds.")
        if any(place < 0 for place in args.at):
            raise ValueError("A place on the page is a share from 0 to 1, or pixels from the top.")
        pictures, notes, opened, lost = [], [], [], []
        with _pages(args) as (pages, _), _browser.crew(args.browser) as share:
            stems = _stems([page[0] for page in pages])
            for (label, url, how, first), stem in zip(pages, stems):
                how = {**how, **({"dark": True} if args.dark else {}), **({"still": True} if args.still else {})}
                if args.wait:
                    how["do"] = [{"wait": args.wait * 1000}, *how.get("do", [])]
                try:
                    done = design_look.look(share, url, out, sizes, how, f"{stem}-" if len(pages) > 1 else "", arrives=first, places=args.at, brief=not first and not args.at and not args.screen)
                except design_plan.LostStep as exc:
                    lost.append(f"{label}: {exc}")
                    continue
                pictures += done["pictures"]
                notes += [f"{label}: {note}" for note in done["notes"]]
                opened.append(done["first"]._replace(label=label))
                _step(label, pages)
            if len(opened) > 1:
                groups = [opened[start:start + 9] for start in range(0, len(opened), 9)]
                files = [out / f"screens{f'-{number}' if len(groups) > 1 else ''}.png" for number in range(1, len(groups) + 1)]
                for path, data in zip(files, share([partial(_together, group) for group in groups])):
                    _save(path, data)
                pictures.append({"files": [str(path) for path in files], "shows": "every screen and state side by side"})
        if not opened:
            raise ValueError(" ".join(lost))
        ask = {name: question for name, question in design_look.QUESTIONS.items() if (name == "sheets" if args.at else name != "screens" or len(opened) > 1)}
        return _print({"success": not lost, "pictures": pictures, "notes": [*lost, *notes], "ask": ask}, int(bool(lost)), lambda data: [
            *map(_listed, data["pictures"] if len(opened) == 1 else [item for item in data["pictures"] if "film" in Path(item["files"][0]).stem or item is data["pictures"][-1]]),
            *([f"{out}/{'' if args.at else 'NAME-first.png, NAME-squint.png and '}NAME-{'at-' if args.at else ''}WIDTH-1.png and on, where NAME is one of: {', '.join(stems)}"
               + ("" if args.at or args.screen else ". A later state has NAME-first.png alone: name it with --screen to see all of it")] if len(opened) > 1 else []), *data["notes"],
            "Open them and answer, as a stranger would:", *(f"- {name}: {question}" for name, question in data["ask"].items())])

    return _answer(work, args)


def check(args) -> int:
    def work(args) -> int:
        from . import design_check

        with _pages(args) as (pages, plan), _browser.crew(args.browser) as share:
            files = [storage.existing_path(name) for name in args.facts] or (plan.facts if plan else [])
            sources = "\n".join(storage.read_text(path) for path in files) if files else None
            here = [Path(name) for name in args.page] if not plan else [plan.root / state.how["open"].split("#")[0].split("?")[0] for state in plan.states if not ADDRESS.match(state.how["open"])]
            served_only = any(path.is_file() and re.search(rb"<script[^>]+type=[\"']?module", path.read_bytes()) for path in {*here})
            found = design_check.measure(share, [page[1:] for page in pages], sources=sources, told=lambda number: _step(pages[number][0], pages))
            reports = [{"page": page[0], **report} for page, report in zip(pages, found)]
        unused = plan.accept if plan else []
        for screen, name in plan.missing if plan else []:
            if report := next((report for report in reports if report["page"] == screen), None):
                report["findings"].append({"rule": "missing-state", "at": name, "note": f"“{screen}” neither shows “{name}” nor says why it cannot happen",
                                           "widths": [design_check.LAPTOP], "box": None})
        opened = {label: report["system"] for (label, _, _, first), report in zip(pages, reports) if first and report["system"]}
        for row in design_check.drift(opened):
            next(report for report in reports if report["page"] == row["at"])["findings"].append(row)
        screens = {state.label: state.screen for state in plan.states} if plan else {}
        for report in reports:
            asked = [item for item in (plan.accept if plan else []) if item.get("screen", report["page"]) in (report["page"], screens.get(report["page"]))]
            report["findings"], left = design_check.accepted(report["findings"], asked)
            unused = [item for item in unused if item in left or item not in asked]
        failed = any(design_check.RULES[row["rule"]].level == "fail" for report in reports for row in report["findings"])
        return _print({"success": not failed, "pages": reports, "unused_accept": [] if args.screen else unused, "needs_server": served_only}, int(failed), lambda data: [
            *(line for report in data["pages"] for line in (*([f"== {report['page']}"] if len(data["pages"]) > 1 else []),
                                                            *design_check.lines(report))),
            *(f"Nothing needs the plan's exception for {item['rule']} at {item['at']}: remove it." for item in data["unused_accept"]),
            *(["Opened as a file it runs none of its modules: give people an address, or `python3 -m http.server`."] if data["needs_server"] else [])])

    return _answer(work, args)


def film(args) -> int:
    def work(args) -> int:
        from . import design_look

        out, size = storage.resolve_path(args.out), design_look.view(args.width)
        kind = out.suffix.lower().lstrip(".")
        if kind not in ("mp4", "webm"):
            raise ValueError("Write an .mp4 or .webm film.")
        if not 200 <= size.width <= 1920 or not 5 <= args.fps <= 60 or args.seconds is not None and not 4 <= args.seconds <= 120:
            raise ValueError("A film is 200 to 1920 pixels wide, runs 4 to 120 seconds and shows 5 to 60 frames a second.")
        with served(args.page, args.root) as url, _browser.crew(args.browser) as share:
            data, seconds = design_look.film(share, url, size, {"dark": True} if args.dark else {}, seconds=args.seconds, fps=args.fps, kind=kind)
        _save(out, data)
        return _print({"success": True, "film": str(out), "bytes": len(data), "seconds": round(seconds, 1)}, 0, lambda data: [
            f"{data['film']}: {data['seconds']:g} seconds, {data['bytes'] // 1024} KB"])

    return _answer(work, args)


def cast(args) -> int:
    def work(args) -> int:
        from . import design_type

        faces = design_type.chosen(args.kind, args.face)
        out, over = storage.resolve_path(args.out), storage.existing_path(args.over) if args.over else None
        if out.suffix.lower() != ".png":
            raise ValueError("The sheet of typefaces is a .png.")
        if args.size is not None and not 8 <= args.size <= 200:
            raise ValueError("A --size runs from 8 to 200 pixels.")
        with _browser.Browser(args.browser) as browser:
            sheets, lost = design_type.specimen(browser, faces, args.text, args.body or args.text, over=over, ground=args.ground, ink=args.ink, exact=args.size)
        files = [out.with_stem(f"{out.stem}-{number}") if len(sheets) > 1 else out for number in range(1, len(sheets) + 1)]
        for path, data in zip(files, sheets):
            _save(path, data)
        return _print({"success": not lost, "pictures": [str(path) for path in files], "faces": {face: design_type.link(face) for face in faces if face not in lost},
                                  "missing": lost}, int(bool(lost)), lambda data: [
            f"{', '.join(data['pictures'])}: {', '.join(data['faces'])}", *(f"{face} is not on Google Fonts, or did not load" for face in data["missing"])])

    return _answer(work, args)


def pictures(args) -> int:
    def work(args) -> int:
        from . import design_pictures as pictures, design_look

        look, rows = pictures.load(storage.existing_path(args.list))
        named, folder = {shot.name: shot for shot in rows}, storage.resolve_path(args.out)
        if unknown := {*args.only, *args.mend, *args.sharpen} - named.keys():
            raise ValueError(f"The shoot has no picture named {', '.join(sorted(unknown))}")
        there = {shot.name for shot in rows if pictures.size(folder / f"{shot.name}.png")}
        if bad := [name for name in args.mend if not named[name].around or name not in there or not there.issuperset(named[name].around)]:
            raise ValueError(f"Only a finished picture `around` finished others has joins to mend, not {', '.join(bad)}.")
        if args.sharpen:
            if bad := sorted({*args.sharpen} - there):
                raise ValueError(f"Take {', '.join(bad)} first: a picture is sharpened once it is right.")
            if args.only or args.mend or args.print:
                raise ValueError("Use --sharpen by itself.")
            made, lost, said = [], [], ""
            with _browser.Browser(args.browser) as browser:
                for name in dict.fromkeys(args.sharpen):
                    try:
                        out, done = pictures.sharpen(browser, folder, look, named[name], args.model)
                    except FileNotFoundError as exc:
                        return output.print_json({"success": False, "error_code": "image-tool-unavailable", "error": str(exc)}, 126)
                    (made if out else lost).append(str(out or name))
                    said = said if out else done["said"]
            return _print({"success": not lost, "pictures": made, "missing": lost, "said": said}, int(bool(lost)), lambda data: [
                *(f"{path}: twice the size, joined from four close takes" for path in data["pictures"]), *([f"Missing: {', '.join(lost)}. {said}"] if lost else [])])
        wanted = [shot for shot in rows if (shot.name in {*args.only, *args.mend} if args.only or args.mend else shot.name not in there)]
        if lost := {name for shot in wanted for name in pictures.needs(shot)} - {shot.name for shot in wanted} - there:
            raise ValueError(f"Take {', '.join(sorted(lost))} first: another picture is made from it.")
        own, wanted = [shot for shot in wanted if shot.page], [shot for shot in wanted if not shot.page]
        with _browser.Browser(args.browser) as browser:
            if own:  # The page draws these itself, and photographs may be made from them next.
                with _site(storage.existing_path(args.list).parent) as site:
                    faults = pictures.drawn(browser, site, folder, own)
                if faults:
                    raise ValueError(f"A page that draws a picture has a fault, so nothing was taken. {' '.join(faults)}")
            if args.print:
                now = pictures.batch(wanted)
                pictures.frame(browser, folder, now, args.mend)
                later = [shot.name for shot in wanted if shot not in now]
                return _print({"success": True, "order": pictures.order(look, now, args.mend, folder), "later": later}, 0, lambda data: [
                    *data["order"].splitlines(), f"Then run this again{' for ' + ', '.join(later) if later else ' without --print, for the sheet of all pictures and the measure of their joins'}."])
            if wanted:
                try:
                    done = pictures.make(browser, folder, look, wanted, args.model, args.mend)
                except FileNotFoundError as exc:
                    return output.print_json({"success": False, "error_code": "image-tool-unavailable", "error": str(exc)}, 126)
            else:
                # Pictures made elsewhere may have no frame to measure a join against. Rebuild it from the two originals.
                finished = [shot for shot in rows if {shot.name, *pictures.needs(shot)} <= there]
                pictures.frame(browser, folder, [shot for shot in finished if shot.joins and not pictures.size(folder / f"frame-{shot.name}.png")])
                done = {"missing": [], "said": "", "seconds": 0, "notes": pictures.level(browser, folder, finished)}
            taken = [(shot.name, size) for shot in rows if (size := pictures.size(folder / f"{shot.name}.png"))]
            if taken:
                _save(folder / "sheet.png", design_look.sheet(browser, [
                    design_look.Picture((folder / f"{name}.png").read_bytes(), *size, name) for name, size in taken], columns=3))
            if lines := pictures.lined(browser, folder, rows):
                _save(folder / "lines.png", design_look.sheet(browser, [design_look.Picture(data, *pictures.size(folder / f"{name}.png"), name) for name, data in lines], columns=2))
            if joins := pictures.nest(browser, folder, rows):
                _save(folder / "joins.png", design_look.sheet(browser, [
                    design_look.Picture(base64.b64decode(join.pop("look")), 600, join.pop("tall"), f"{join['name']} in {join['in']}") for join in joins], columns=3))
            # A street of pictures side by side is a world too, though none of them lies in another.
            if world := joins or [shot for shot in rows if shot.joins and {shot.name, *shot.joins} <= {name for name, _ in taken}]:
                _save(folder / "nest.js", pictures.world(rows, joins).encode())
        torn, alike = ([f"{join['name']} in {join['in']}" for join in joins if bad(join)] for bad in (lambda join: join["like"] < pictures.KEPT, lambda join: join["like"] >= pictures.KEPT and not join["sure"]))
        return _print({"success": not done["missing"], "folder": str(folder), "taken": [name for name, _ in taken], "joins": joins, **done}, int(bool(done["missing"])), lambda data: [
            f"{data['folder']}: {', '.join(data['taken']) or 'nothing yet'}", *([f"All of them on one sheet: {folder / 'sheet.png'}"] if data["taken"] else []),
            *([f"Each photograph under the lines of its drawing: {folder / 'lines.png'}. Where a line runs beside its edge, order that thing more exactly and take it again."] if lines else []),
            *([f"Each picture where it lies in the next: {folder / 'joins.png'}"] if joins else []), *([f"Their places for kit/take.js: {folder / 'nest.js'}"] if world else []),
            *data["notes"],
            *([f"Could lie in several places, as its pattern repeats: {', '.join(alike)}. Look at the join and correct the spot by hand if it is off."] if alike else []),
            *([f"Not kept well: {', '.join(torn)}. Look at the join, then take the outer one again with --only or repair it with --mend."] if torn else []),
            *([f"Missing: {', '.join(data['missing'])}. {data['said']}"] if data["missing"] else [])])

    return _answer(work, args)


def prepare(args) -> int:
    def work(args) -> int:
        from . import design_pictures as pictures

        folder = storage.resolve_path(args.out)
        if args.ground and not re.fullmatch(r"#[0-9a-fA-F]{6}", args.ground) or not 0.1 <= args.quality <= 1 or args.width is not None and not 16 <= args.width <= 8000:
            raise ValueError("Give --ground as #RRGGBB, --quality from 0.1 to 1 and --width from 16 to 8000 pixels.")
        if args.cut and (args.ground or args.kind == "jpg"):
            raise ValueError("A cut-out keeps its transparent ground: leave out --ground, and save it as webp or png.")
        made = {source: folder / f"{source.stem}.{args.kind}" for source in map(storage.existing_path, args.picture)}
        finished = [str(out).casefold() for out in made.values()]  # Many disks take two spellings of a name for one file.
        if clash := next((source for source, out in made.items() if str(out).casefold() in {str(path).casefold() for path in made} or args.cut and source.parent == folder
                          or finished.count(str(out).casefold()) > 1), None):
            raise ValueError(f"{clash} would be written over one of the pictures you gave: use another --out folder or --kind.")
        with _browser.Browser(args.browser) as browser:
            page = browser.page()
            rows = [row for source, out in made.items()
                    for row in pictures.prepare(page, source, out, width=args.width, tone=args.tone, ground=args.ground, quality=args.quality, cut=args.cut)]
        return _print({"success": True, "pictures": rows}, 0, lambda data: [
            line for row in data["pictures"] for line in (
                f"{row['picture']}: {row['width']} × {row['height']}, {row['bytes'] // 1024} KB",
                *([f"  made of {' '.join(row['colours'])}; edges {', '.join(f'{side} {colour}' for side, colour in row['edges'].items())}"] if "edges" in row else []))])

    return _answer(work, args)
