"""Which pages of a site to look at, and from which folder: those that were named, those of a plan, those Git keeps, or those the start page leads to."""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator, Sequence
import errno
from functools import partial
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any, NamedTuple
from urllib.parse import SplitResult, parse_qsl, quote, unquote, urlsplit

from ..changes import provenance
from ..core import redaction, storage
from . import browser as _browser
from . import design_look as _look

MOST = 24  # Pages that are looked at when nobody named any.
ALIKE = 3  # Of the pages in one folder of a running site, such as the articles of a blog.
ASIDE = {"node_modules", "vendor", "bower_components", "test", "tests", "__tests__", "spec", "e2e", "fixtures", "__fixtures__", "coverage"}  # Folders whose pages no visitor sees.
REPORT = '<meta name="generator" content="nicodeen design compare">'  # In the page that `--out` writes, which is no page of the site.
PAGE = re.compile(r"<(?:!doctype html|html|head|body)\b", re.IGNORECASE)
TEMPLATE = re.compile(r"\{%|<%|<\?(?!xml)")  # A server fills these in first.
NAMED = re.compile(r"""\s(?:href|src|poster)\s*=\s*["']?(?![a-z]+:|//|#)([^"'\s>#?]+)""", re.IGNORECASE)  # Files of the same site.
ASKED = re.compile(r"([?&#;][^=&#;]*=)([^&#;]*)")  # One of the things that an address asks for.
SPARE = re.compile(r"(?:/index)?(?:\.(?:html?|php|aspx?))?/*$", re.IGNORECASE)  # What servers add to the path of a page or leave out of it, which makes it no other page.
LOCALE = re.compile(r"(?:/[a-z]{2}(?:[-_][a-z\d]{2,4})?)*(?=/)")  # A language, or a country and a language, before the path of a page.
LOOPBACK = {"127.0.0.1", "0.0.0.0", "::1"}  # What servers call this computer besides `localhost`.
LONG = re.compile(r"\w{12}")
MIXED = re.compile(r"\b(?=\w*\d\w*[A-Za-z]\w*\d)\w{16,}|\b[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}\b", re.IGNORECASE)  # No word that a person chose.
# Where the links of a page lead on the same site. Those that end a visit or delete something are left alone.
LINKS = r"""() => [...document.querySelectorAll("a[href]")].filter(a => a.origin === location.origin && !a.hasAttribute("download") && !/\b(?:log|sign)-?out\b|\b(?:delete|remove|unsubscribe)\b/i.test(a.href)
  && !/\.(?!html?$|php$|aspx?$)[a-z]\w{1,4}$/i.test(a.pathname)).map(a => a.pathname + a.search)"""


class Place(NamedTuple):
    """One page, or one state of a screen."""
    label: str
    path: str  # What follows the address of a version.
    how: dict[str, Any] = {}
    whole: bool = True  # A later state is one screen, and all of its page is looked at as it opens.
    screen: str = ""  # Whose state it is.
    home: str = ""  # The folder it is served from, by its path from the versions' folder.
    own: str | None = None  # Its file, by the same path.

    @property
    def names(self) -> set[str]:
        """What a person may call it: its label, its file or address, or in short `pricing` for pricing.html, pricing/index.html and /pricing/."""
        file = self.own or self.path.split("#")[0].split("?")[0].strip("/")
        parts = [part for part in PurePosixPath(PurePosixPath(file).with_suffix("") if file else "index").parts]
        short = parts[-2:-1] or ["index", "home"] if parts[-1] == "index" else parts[-1:]
        return {name.casefold() for name in (self.label, self.screen, self.path, file, *short) if name}


def unasked(words: str) -> str:
    """Words that may hold an address, without what may be a key among the things it asks for."""
    return redaction.redact(ASKED.sub(lambda one: f"{one[1]}…" if LONG.search(one[2]) or redaction.secret_name(one[1].strip("?&#;=")) else one[0], words))


def shown(words: str) -> str:
    """An address, or whatever else somebody named a page or an element by, as an answer may hold it: without what may be a key in it. That is of no use to a reader either."""
    where, *asks = re.split(r"(?=[?#])", words, maxsplit=1) if words.startswith("/") or "?" in words or "://" in words else [words]
    return redaction.redact("".join([MIXED.sub(lambda one: f"{one[0][:4]}…", where), *map(unasked, asks)]))


def file_named(name: str) -> Path | None:
    """The file or folder that somebody named, there or not, or None where nothing can have that name: Windows takes no `?` in one, and no system one that is too long."""
    try:
        return storage.resolve_path(name)
    except OSError as exc:
        if exc.errno in (errno.EINVAL, errno.ENAMETOOLONG):
            return None
        raise


def places(paths: Iterable[str]) -> list[Place]:
    """Pages of a running site by their addresses, each under a name of its own."""
    found, times = [], Counter()
    for path in dict.fromkeys(paths):
        times[label := shown(path)] += 1
        found.append(Place(label if times[label] == 1 else f"{label} ({times[label]})", path))
    return found


def path_of(address: str) -> str:
    """What follows the host in an address, so that a page can be opened in both versions."""
    parts = urlsplit(address)
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "") + (f"#{parts.fragment}" if parts.fragment else "")


def _route(address: SplitResult) -> str:
    """What follows the `#`, where a script tells the pages of a site apart by it."""
    return f"#{address.fragment}" if address.fragment.startswith(("/", "!/")) else ""


def _plain(address: SplitResult) -> str:
    """Which page of its server an address names, however that writes it."""
    return "".join(SPARE.sub("", unquote(part)) for part in (address.path, _route(address).lstrip("#!"))).casefold()


def _server(address: SplitResult) -> tuple[str | None, int | None]:
    """The host and its port. An address that leads on to its encrypted twin stays where it is."""
    return "localhost" if address.hostname in LOOPBACK else address.hostname, None if address.port in (80, 443) else address.port


def led(asked: str, landed: str, base: str = "") -> str:
    """Where a page had gone once it was open, if that is another one: by its path below the `base` of its version, or by its whole address."""
    was, now = urlsplit(asked), urlsplit(landed)
    if not now.scheme.startswith("http"):  # The browser shows a page of its own.
        return "an address where nobody answers"
    if _server(was) != _server(now) or not f"{now.path}/".startswith(f"{base}/"):
        return f"{now.scheme}://{now.netloc.rpartition('@')[2]}{now.path}"
    path, asks = now.path[len(base):] or "/", parse_qsl(now.query.casefold())
    if _plain(was) != _plain(now):
        return f"{path}{_route(now)}"
    # A server may add to what was asked or drop it. Another value of the same is another page.
    return "" if all(ask in asks or ask[0] not in dict(asks) for ask in parse_qsl(was.query.casefold())) else f"{path}?{now.query}"


def itself(path: str, landed: str) -> bool:
    """Whether a page that leads on is still the one that was asked for: a start page, wherever its site or its script has it, or any other with or without a language before its path."""
    asked, there = urlsplit(path), urlsplit(landed)
    was, now = _plain(asked), _plain(there if _route(asked) else there._replace(fragment=""))
    return landed.startswith("/") and "?" not in landed and (not was or LOCALE.sub("", was, count=1) == LOCALE.sub("", now, count=1))


def file_place(folder: Path, name: str, home: str | None = None) -> Place:
    """A page that is a file in `folder`, served from its `home` or from where its own links say that the site begins."""
    page = folder / name
    if home is None:
        home = _home(folder, page)
    inside = PurePosixPath(name).relative_to(home).as_posix()
    return Place(name, f"/{quote(inside)}", home=home, own=name)


def _home(folder: Path, page: Path) -> str:
    """The folder a site is served from: the lowest that holds all a page names, and the one where its absolute addresses lead somewhere."""
    try:
        names = NAMED.findall(page.read_text(encoding="utf-8", errors="replace"))
    except OSError:  # It is gone now.
        names = []
    near = [Path(os.path.normpath(page.parent / name)) for name in names if not name.startswith("/")]
    base = Path(os.path.commonpath([page.parent, *(path.parent for path in near if path.is_relative_to(folder) and path.is_file())]))
    homes = [home for home in (base, *base.parents) if home.is_relative_to(folder)]
    found = Counter({home: sum((home / name.lstrip("/")).exists() for name in names if name.strip("/") and name.startswith("/")) for home in homes})
    best = max(homes, key=lambda home: (found[home], len(home.parts)))
    return "" if best == folder else best.relative_to(folder).as_posix()


def reach(folder: Path, pages: Iterable[Path], within: Path) -> Path:
    """The folder that holds some pages and all that they name, as far as `within`: a page may take its styles from above the folder one works in."""
    return Path(os.path.commonpath([folder, *(within / _home(within, page) for page in pages)]))


def git_names(folder: Path, *args: str) -> list[str]:
    """The files that Git names when it is asked with -z."""
    return [name for name in (provenance.git(folder, *args) or "").split("\0") if name]


def kept(folder: Path) -> list[str]:
    """The files that Git keeps in a folder, or would."""
    return git_names(folder, "ls-files", "--cached", "--others", "--exclude-standard", "-z")


def ignored(folder: Path, names: Iterable[str]) -> str | None:
    """The first of some files, here or not, that Git would ignore there, as it does what a build makes."""
    found = provenance.git_bytes(folder, "check-ignore", "-z", "--stdin", data="\0".join(names).encode(), check=False)
    return found.decode("utf-8", "replace").split("\0")[0] if found else None


def held(folder: Path) -> Iterator[str]:
    """The files in a folder that Git knows nothing of."""
    for home, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if name.lower() not in ASIDE and not name.startswith(".")]
        yield from (Path(home, name).relative_to(folder).as_posix() for name in files)


def pages(names: Iterable[str], folders: Sequence[Path], changed: Collection[str] = ()) -> list[str]:
    """Those files that are pages a browser can open by itself, in the first of the folders that has them: the changed ones first, then the ones nearest to the top."""
    def page(name: str) -> bool:
        parts = PurePosixPath(name.lower()).parts
        if not parts[-1].endswith((".html", ".htm")) or not ASIDE.isdisjoint(parts[:-1]) or ".." in parts:
            return False
        file = next((folder / name for folder in folders if (folder / name).is_file()), None)
        text = file.read_text(encoding="utf-8", errors="replace") if file else ""
        return bool(PAGE.search(text)) and not TEMPLATE.search(text) and REPORT not in text

    return sorted(filter(page, {*names}), key=lambda name: (name not in changed, name.count("/"), not name.endswith("index.html"), name))


def _linked(site: str, path: str, browser: _browser.Browser) -> tuple[str, list[str]]:
    """Where a page leads in the same version by itself, if it does, and by its links. One may lie below a path of its own, beside the other."""
    base = urlsplit(site).path
    try:
        with _look.shown(browser, f"{site}{path}", _look.VIEWS[-1], {}, settle=False) as page:
            landed = led(f"{site}{path}", page.evaluate("() => location.href"), base)
            if landed and not landed.startswith("/"):
                return "", []
            return "" if itself(path, landed) else landed, [link[len(base):] or "/" for link in page.evaluate(LINKS) if link == base or link.startswith(f"{base}/")]
    except _browser.BrowserError:  # The comparison itself says what is wrong with it.
        return "", []


def linked(share: Callable[..., list[Any]], sites: Iterable[str]) -> tuple[list[str], int]:
    """The pages a visitor reaches from the start page of either version, the nearest first, and how many more there are."""
    sites, found, more, near = list(sites), ["/"], set(), Counter()
    level = found
    while level:
        steps = share([partial(_linked, site, path) for path in level for site in sites])
        level, stands = [], {landed for landed, _ in steps if landed}  # For the page that led there, which counts already.
        for path in dict.fromkeys([*filter(None, (landed for landed, _ in steps)), *(link for _, links in steps for link in links)]):
            folder = path.split("?")[0] if "?" in path else path.rstrip("/").rpartition("/")[0]
            if path in found or path.rstrip("/") in found or f"{path}/" in found or path in more - stands:
                continue
            if len(found) >= MOST or path not in stands and folder and near[folder] >= ALIKE:
                more.add(path)
                continue
            near[folder] += path not in stands
            more.discard(path)
            found.append(path)
            level.append(path)
    return found, len(more)
