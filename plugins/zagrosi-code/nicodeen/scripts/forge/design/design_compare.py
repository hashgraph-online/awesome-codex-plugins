"""The `design compare` command: every screen of a site before and after a change, as a short answer for an agent and a page for a person."""
from __future__ import annotations

from collections.abc import Callable
from functools import partial
import json
import os
from pathlib import Path, PurePosixPath
import re
import time
from typing import Any
from urllib.parse import quote, urlsplit

from ..changes import provenance
from ..core import storage
from . import browser as _browser
from . import compare_page, compare_report, compare_screen, design_plan, held_page, outside_files, site_pages, version_servers
from . import design as _design
from . import design_look as _look
from .compare_report import Look, listed
from .design_versions import UNBUILT, UNKEPT, OutOfReach, Versions, elsewhere, versions
from .site_pages import Place, shown

SHOWN = {".html", ".htm", ".css", ".js", ".mjs", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".woff", ".woff2", ".mp4", ".webm"}  # Files that a page may show.
RIGHT = "words => { try { document.createDocumentFragment().querySelector(words); return true; } catch { return false; } }"  # Whether they are a CSS selector.
NOWHERE = "There is no {}, neither now nor before."
PART = re.compile(r"(?<![:\\]):(?:before|after|first-l(?:ine|etter))\b|::[\w-]+(?:\([^)]*\))?|\[[^\]]*\]", re.IGNORECASE)  # What CSS draws in an element and no selector finds. In brackets the same signs are words.


def compare(args) -> int:
    return _design._answer(_compare, args)


def _plan(args, home: Path) -> design_plan.Plan | None:
    """The plan that was named, or else the one that is there."""
    if args.plan or args.page:
        if args.plan and args.page:
            raise ValueError("Name the pages to compare, or a --plan that lists them, not both.")
        return design_plan.load(args.plan) if args.plan else None
    names = ["design.json"] if (home / "design.json").is_file() else (provenance.git(home, "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*/design.json", check=False) or "").split("\0")
    plans = []
    for name in names:
        try:
            found = json.loads((home / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(found, dict) and "screens" in found:
            plans.append(name)
    if len(plans) > 1:
        raise ValueError(f"There are several plans here: {listed(plans)}. Name one with --plan, or name the pages.")
    return design_plan.load(str(home / plans[0])) if plans else None


def _planned(plan: design_plan.Plan, chosen: list[str], both: Versions, running: bool) -> list[Place]:
    """The screens and states of a plan, or those of them that were named."""
    if missing := {*chosen} - {name for state in plan.states for name in (state.screen, state.label)}:
        raise ValueError(f"{plan.path} has no screen named {listed(sorted(map(shown, missing)))}.")
    places = []
    for state in plan.states:
        if chosen and not {state.screen, state.label} & {*chosen}:
            continue
        where = state.how["open"]
        if _design.ADDRESS.match(where) and not running:
            raise ValueError(f"“{state.label}” opens an address, which shows one version only. {version_servers.advice(plan.root)}")
        path = both.path_of(where) if _design.ADDRESS.match(where) else f"/{where.lstrip('/')}"
        file = path.split("#")[0].split("?")[0].lstrip("/")
        places.append(Place(state.label, path, state.how, not state.name, state.screen, own=f"{file}index.html" if not file or file.endswith("/") else file))
    return places


def _named(pages: list[str], both: Versions, running: bool, home: str | None) -> list[Place]:
    """The pages that were named, as files or by their address."""
    if running:
        return site_pages.places(both.path_of(page) if _design.ADDRESS.match(page) else f"/{quote(page.lstrip('/'), safe='/?&=#%')}" for page in pages)
    places = []
    for page in pages:
        file = site_pages.file_named(page)
        if not file:
            raise ValueError(NOWHERE.format(shown(page)))
        if not file.is_relative_to(both.now.folder) and any((side.folder / page).is_file() for side in (both.now, both.before)):
            file = both.now.folder / page  # Where --after names a folder.
        if not file.is_relative_to(both.now.folder):
            raise ValueError(f"{shown(page)} is not inside {both.now.folder}. Name the folder of the site with --root.")
        if file.is_dir():
            raise ValueError(f"{page} is a folder. Name the pages in it, or give the folder that the site is served from with --root.")
        name = file.relative_to(both.now.folder).as_posix()
        if not file.is_file() and not (both.before.folder / name).is_file():
            raise ValueError(NOWHERE.format(shown(page)))
        places.append(site_pages.file_place(both.now.folder, name, home))
    return places


def _found(both: Versions, share: Callable[..., list[Any]], running: bool, home: str | None, here: Path) -> list[Place]:
    """The pages to look at when nobody named any."""
    if running:
        with both.open() as (before, now, *_):
            paths, more = site_pages.linked(share, [now, before])
        if more:
            both.notes.append(f"{more} more pages are linked and were not looked at. Name those that matter: design compare / /pricing …")
        return site_pages.places(paths)
    folder, was = both.now.folder, both.before.folder
    names = site_pages.pages([*site_pages.held(folder), *site_pages.held(was)] if both.changed is None else [
        name for name in (*site_pages.kept(folder), *both.changed) if (folder / name).is_relative_to(here)], (folder, was), both.changed or ())
    if not names:
        built = site_pages.pages(site_pages.held(folder), (folder,))
        raise ValueError(f"Found no page in {folder} but {listed(built, 3)}, {UNKEPT}" if built else f"Found no page in {folder} that a browser can open by itself. {version_servers.advice(folder)}")
    if left := names[site_pages.MOST:]:
        both.notes.append(f"Not looked at: {listed(left, 5)}. Name pages to look at those alone.")
    return [site_pages.file_place(folder, name, home) for name in names[:site_pages.MOST]]


def _meant(values: list[str], places: list[Place], share: Callable[..., list[Any]]) -> tuple[set[str], list[str]]:
    """The screens that were meant to change, and the selectors of the elements that were."""
    screens, selectors = set(), []
    for value in values:
        if not value.strip():
            raise ValueError("--meant names nothing. Give a screen or a CSS selector, or the word `nothing` where no screen should change.")
        if fitting := {place.label for place in places if value.casefold() in place.names}:
            screens |= fitting
        elif value != "nothing":
            selectors.append(value)

    def right(browser: _browser.Browser) -> list[bool]:
        page = browser.page()
        try:
            return [page.evaluate(RIGHT, words) for words in selectors]
        finally:
            page.close()

    if selectors:
        for words, fine in zip(selectors, share([right])[0]):
            if not fine:
                raise ValueError(f"--meant {shown(words)} is neither a screen here nor a CSS selector. The screens: {listed(place.label for place in places)}.")
            if (element := PART.sub(lambda part: part[0] if part[0].startswith("[") else "", words)) != words:
                raise ValueError(f"--meant {shown(words)} names what CSS draws in an element, which no selector finds. Name the element itself: {shown(element) or '*'}")
    return screens, selectors


def _files(pages: list[str]) -> list[Path]:
    """The files that some pages are named by, here or not. The others are named by their address, as `/pricing` is, unless a file has that name."""
    named = ((page, site_pages.file_named(page)) for page in pages if not _design.ADDRESS.match(page))
    return [file for page, file in named if file and (file.is_file() or not page.startswith("/"))]


def _root(args, plan: design_plan.Plan | None) -> Path:
    """The folder that was named, or that of the plan or of the pages."""
    if args.root:
        return storage.existing_path(args.root)
    if plan:
        return plan.root
    here, files = storage.resolve_path("."), _files(args.page)
    if all(file.is_relative_to(here) for file in files):
        return here
    return Path(os.path.commonpath([file.parent for file in files]))


def _reach(root: Path, args) -> Path:
    """The folder whose versions are compared. In a folder within a site, the pages take their styles from above it."""
    try:
        repo = provenance.repo_root(root)
    except ValueError:
        return root
    pages = [file for file in _files(args.page) if file.is_file()] if args.page else [root / name for name in site_pages.pages(site_pages.kept(root), (root,))[:site_pages.MOST]]
    return site_pages.reach(root.resolve(), pages, repo)


def _compare(args) -> int:
    sizes = [_look.view(width) for width in args.width] or list(_look.VIEWS)
    if any(not 200 <= size.width <= 3840 for size in sizes):
        raise ValueError("Widths run from 200 to 3840 pixels.")
    if args.after is None and (address := next((page for page in args.page if _design.ADDRESS.match(page)), None)) and not args.serve:
        if not args.before:
            raise ValueError(f"{shown(address)} shows one version only. {version_servers.advice(storage.resolve_path('.'))}")
        if _design.ADDRESS.match(args.before) and urlsplit(args.before).path.strip("/"):
            raise ValueError(f"{shown(args.before)} lies below a path of its server, so say with --after where the new version starts.")
        args.after = f"{urlsplit(address).scheme}://{urlsplit(address).netloc}"
    if args.out:
        compare_page.ready(storage.resolve_path(args.out))
    plan = _plan(args, storage.existing_path(args.root or "."))
    if args.screen and not plan:
        raise ValueError("--screen names a screen of a plan, and there is none here. Name the pages themselves, or the plan with --plan.")
    here, start = _root(args, plan), time.time() * 1000
    root = here if args.root or plan or args.serve or elsewhere(args.before, here) else _reach(here, args)
    with versions(root, args.before, args.after, args.serve) as both, _browser.crew(
            args.browser, make=partial(outside_files.Browser, outside_files.Shelf(side.address for side in (both.before, both.now)), held_page.FLAGS)) as share:
        running = not (both.now.folder and both.before.folder)
        if both.guessed and args.meant:
            raise ValueError(f"{both.guessed} A checkout in CI needs the whole history, which actions/checkout gets with fetch-depth: 0.")
        if both.changed == set() and not both.unkept:
            if built := site_pages.ignored(root, [file.relative_to(root).as_posix() for file in _files(args.page) if file.is_relative_to(root)]):
                raise ValueError(f"Nothing was compared: {built} is a page {UNKEPT}")
            if args.out:
                compare_page.clear(storage.resolve_path(args.out))
            return _design._print({"success": True, "compared_with": both.named, "changed": [], "notes": both.notes}, 0, lambda data: [
                f"Nothing to compare: no file in {root} differs from {data['compared_with']}. Add --before HEAD~1 to compare with an older one.", *data["notes"]])
        home = "" if args.root or plan else None
        places = _planned(plan, args.screen, both, running) if plan else _named(args.page, both, running, home) if args.page else _found(both, share, running, home, here.resolve())
        if running:
            version_servers.warm([side.address + place.path for place in places for side in (both.before, both.now) if side.address])
        screens, selectors = _meant([both.path_of(value) if _design.ADDRESS.match(value) else value for value in args.meant], places, share)
        sharp = compare_page.pictured(len(places) * (len(sizes) + 1)) if args.out else 0

        def look(place: Place, size: _look.View, dark: bool, light: compare_screen.Screen | None, browser: _browser.Browser) -> Look | None:
            files: list[str] | None = None

            def loaded() -> list[str] | None:
                nonlocal files
                files = differing()
                return files

            how = {**place.how, **({"dark": True} if dark else {}), **({"still": True} if args.still else {})}
            try:
                with both.open(place.home) as (before, now, differing, reached):
                    got = compare_screen.compare(browser, before, now, size, how, start, path=place.path, whole=place.whole, meant=selectors, files=loaded, served=running, sharp=sharp, light=light)
                    if got and got.state in ("changed", "same"):
                        reached()
                        both.met(got.asked)
            except OutOfReach as exc:
                got = compare_screen.Screen("unread", str(exc))
            if got and running and (name := _wanting(both, got)):
                got = compare_screen.Screen("unread", f"loads {name}, which Git ignores, so neither copy has it. Have the --serve command build it before it starts the server.")
            if got and got.state == "led" and (args.page or plan):  # Somebody asked for this very page.
                got.state = "unread"
            if size is sizes[-1] and light is None:
                _design._step(place.label, places)
            return got and Look(place.label, size.width, bool(how.get("dark")), got, files, place.own, place.label in screens)

        looks = share([lambda browser, job=(place, size, args.dark, None): look(*job, browser) for place in places for size in sizes])
        # What changed in the light may have changed in the dark too, or there alone, wherever the page has a look for it. A file that no page asks for in the light may be for that look.
        dim = both.changed is None or any(PurePosixPath(name).suffix.lower() in SHOWN - {".html", ".htm"} for name in both.changed - both.loaded)  # Without Git, nobody knows of such a file yet.
        again = [(place, found) for place, found in zip(places, looks[len(sizes) - 1::len(sizes)]) if place.whole and not found.dark and (dim or found.files != []) and found.got.state in ("changed", "same")]
        looks += filter(None, share([lambda browser, job=(place, sizes[-1], True, found.got): look(*job, browser) for place, found in again]))
        for place in places:
            closed = [look for look in looks if look.screen == place.label and look.got.state == "led"]
            if len(closed) == len(sizes) and both.edited(place.own):
                for look in closed:
                    look.got.state, look.got.why = "unread", f"was edited, but leads to {shown(look.got.leads)} in both versions, so nobody saw what that did. Give design.json a state whose steps lead past it."
        if all(look.got.state in (*compare_report.CLOSED, "unread") or look.got.state == "lost" and look.got.failed for look in looks):
            failed, why = any(look.got.failed for look in looks), {look.got.why: [one.screen for one in looks if one.got.why == look.got.why] for look in looks}
            said = "; ".join(f"{listed(dict.fromkeys(screens), 5)} {what.rstrip('.')}" for what, screens in [*why.items()][:3])
            raise (_browser.Unreachable if failed else ValueError)(f"Nothing was compared: {said}{'' if said.endswith('?') else '.'}{both.left or '' if failed else ''}")
        unfit = [words for index, words in enumerate(selectors) if not any(look.got.fits >> index & 1 for look in looks)]
        if not args.page:  # Of a page that somebody named, every width counts.
            looks, narrow = compare_report.narrowed(looks)
            both.notes += narrow
        behind = {name: f"changed, but its old version is out of reach, so both copies have it as it is now: {why}" for name, why in both.submodules.items() if why and both.left}
        data = compare_report.answer(looks, both.named, meant=[*map(shown, args.meant)], unfit=[*map(shown, unfit)], behind=behind, asked={place.label for place in places} if args.page or args.screen else set(), notes=[*both.notes, *_aside(both, looks)])
        if any(look.got.failed for look in looks) and str(both.left or ""):
            data["notes"].append(str(both.left).strip())
        if args.out:
            data["files"] = compare_page.write(storage.resolve_path(args.out), looks, data, both.site, share)
    return _design._print(data, int(not data["success"]), compare_report.lines)


def _wanting(both: Versions, got: compare_screen.Screen) -> str | None:
    """The style or script that a page asked its server for in vain and that Git ignores, without which nobody knows what the page looks like. What else it went without is kept for the notes."""
    ignored = {}
    for asked, vital in sorted(got.missed.items()):
        seen = vital or PurePosixPath(asked).suffix.lower() in SHOWN
        if name := both.left and (both.left.named(asked) or seen and both.left.unmade(asked)):
            ignored[name] = vital
        elif seen and got.state != "new":  # What a new page lacks is wrong with it.
            both.absent.add(asked)
    if both.left and not any(ignored.values()):
        both.left.asked.update(ignored)
    return next((name for name, vital in ignored.items() if vital), None)


def _aside(both: Versions, looks: list[Look]) -> list[str]:
    """What changed and no screen here shows, what a page went without, and what changed while they were looked at."""
    def ours(names: set[str]) -> list[str]:
        """Those that no tool keeps for itself, first what a page may show and last what lies among tests."""
        def aside(path: PurePosixPath) -> bool:
            return path.name.startswith(".") or path.suffix.lower() not in SHOWN | UNBUILT and any(part.startswith(".") and part != ".." for part in path.parts)

        paths = [path for path in map(PurePosixPath, names) if not aside(path)]
        return [path.as_posix() for path in sorted(paths, key=lambda path: (not site_pages.ASIDE.isdisjoint(path.parts), path.suffix.lower() not in SHOWN | UNBUILT, path))]

    left = [name for name in ours((both.changed or set()) - both.loaded - {look.own for look in looks}) if PurePosixPath(name).suffix.lower() in SHOWN]
    lost = sorted(name for name in both.absent if name.startswith("/") or PurePosixPath(name).suffix.lower() in SHOWN)  # A server is asked for a path.
    old = [name for name in both.missing if both.left and name not in both.loaded]
    quiet = [] if any(look.got.state in ("changed", "new", "lost") for look in looks) else ours(both.unseen - {*old, *(name for name, why in both.submodules.items() if why)})
    return [*([f"{listed(quiet, 5)} changed, and only the server knows which screens show {'it' if len(quiet) == 1 else 'them'}. Name those screens, if they are not among the ones here."] if quiet else []),
            *([f"No screen here loads {listed(left, 6)}, which changed too."] if left else []),
            *([f"Neither version has {listed(lost, 4)}, which a page asks for.{'' if lost[0].startswith('/') else ' If they lie elsewhere, name the folder the site is served from with --root.'}"] if lost else []),
            *([f"No old version was there of {listed(old, 4)}, which no page asked for by that name. {both.missing[old[0]]}"] if old else []),
            *version_servers.packed((both.changed or ()) if both.packed else ()),
            *([f"Left out of both copies, as Git ignores it, and so not compared: {listed(sorted(both.left.asked), 4)}."] if both.left and both.left.asked else []),
            *([f"Changed while this ran, so parts of the answer are about the page before and parts about it after: {listed(sorted(both.restless))}. Run it again."] if both.restless else [])]
