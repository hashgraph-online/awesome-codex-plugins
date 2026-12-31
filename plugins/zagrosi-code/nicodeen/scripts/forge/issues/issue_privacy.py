"""Find what a draft may not carry to where it goes: a secret, the home folder, and what not everyone there can read.

A draft is read as it is written and as GitHub's page shows it, for names and folders also with its links decoded. What is
certain is refused, and what may be a folder on somebody's computer is pointed at, for the user to see.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterator
from itertools import accumulate, chain, zip_longest
import os
from pathlib import Path
import re
from typing import Any
from urllib.parse import unquote

from ..core import redaction as _redaction
from ..core import wording as _wording
from ..pull_requests import pull_requests as _pull_requests
from . import issue_reader as _issue_reader
from . import issue_shelf as _issue_shelf
from . import issue_text as _issue_text

COPIED = range(8, 17)  # Half words in a row that show a copy: all of a short text, or eight words of a longer one.
SIGN = re.compile("[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]")  # Half a word: its script puts no space between two.
WORD = re.compile(rf"{SIGN.pattern}|(?:(?!{SIGN.pattern})\w)+")
# Names on GitHub are of plain letters, and with these flags `\w` means only such. Right before one may stand Japanese, which puts no space there, a
# Russian word cut short by a dot, two dashes or dots, a dash of its own or up to three underscores, and right behind one an underscore: marks of Markdown.
# What may start in so many places has an end, or each would read all the rest.
FLAGS, END = re.IGNORECASE | re.ASCII, r"(?!_*[a-z\d]|-\w)"
FREE = r"(?:(?<![\w.-])|(?<=--)|(?<=\.\.)|(?<=(?<![\w.-])[-_])|(?<=(?<![\w.-])__)|(?<=(?<![\w.-])___)|(?<=[^\x00-\x7f]\.))"
NAME = re.compile(rf"{FREE}(?<!/)([a-z\d][\w.-]{{0,99}}+/[\w.-]++)(?:#\d+|@[0-9a-f]{{7,40}}){END}", FLAGS)  # What GitHub makes a link of.
# An address on a GitHub server that leads to a repository. What can be nothing else has a way of its own before the name, or more after it.
PORT = r"(?::\d+)?/+"
PUBLIC = (rf"(?P<sure>(?:api|uploads)\.github\.com{PORT}repos|(?:codeload|(?:docker|maven)\.pkg)\.github\.com|raw\.github(?:usercontent)?\.com(?:{PORT}wiki)?"
          rf"|(?:media\.githubusercontent\.com{PORT}media|patch-diff\.githubusercontent\.com{PORT}raw))"
          r"|(?:(?:www|redirect|ssh)\.)?github\.com|github\.dev|codespaces\.new|vscode\.dev/github")
COMPANY = (rf"(?P<sure>(?:api|uploads)\.SERVER{PORT}repos|(?:codeload|docker|maven|media)\.SERVER|SERVER{PORT}(?:api/(?:uploads|v3)/repos|codeload|media|_registry/maven)"
           rf"|(?:raw\.SERVER|SERVER{PORT}raw)(?:{PORT}wiki)?)|(?:(?:www|redirect|ssh)\.)?SERVER")
REPOSITORY = (r"(?::\d+)?[/:]/*(?P<name>(?!(?:api|orgs|users)/)[\w.-]+/[\w.-]*[\w-])"
              r"(?P<inside>/(?:actions|archive|blame|blob|commits?|compare|discussions|issues|milestones?|projects|pulls?|raw|releases|security|tags|tree|wiki)\b)?")
HOST = re.compile(FREE + r"(?=(?:(?:api|codeload|docker|maven|media|raw|redirect|ssh|uploads|www)\.)?((?:[\w-]{1,63}+\.){1,9}[a-z][\w-]{0,62}+|(?:\d{1,3}\.){3}\d{1,3}"
                  r"|(?:(?<=://)|(?<=\w@))[a-z][\w-]{0,62}+)(?::\d+)?[/:]/*[\w.-]+/)", FLAGS)  # May be one. The version in next@14.2.0/node_modules/next is none.
SERVERS = 100  # Asked `gh` about for one text, which takes some seconds.
# What leads to a home folder from the top of the disk, as shells, systems, containers, compilers and editors write it: C:\Users\ada, /mnt/c/Users/ada,
# /host_mnt/Users/ada, /var/home/ada, -I/home/ada/include, vscode://file/Users/ada; in a log also right behind a colour or a written line break.
START = r"(?a:(?<![\w.\\/])|(?<=\\[nrt])|(?<=[\[\d;][mK])|(?<![\w.\\/-])-{1,2}\w+)"
DRIVE = rf"{START}(?:(?:/cygdrive|(?:/run/desktop)?/mnt(?:/host)?)?//?[A-Za-z]|(?<=(?<!\w)[A-Za-z]:))"  # Of Windows, which takes users for Users.
DISK = rf"(?:{START}(?:/host_mnt|[\\/]+wsl(?:\$|\.localhost)[\\/]+[^\\/\s]+|/var|/System/Volumes/Data)?|://(?:file|[\w-]+\+[^\\/\s]+)|/@fs)"
ANYONE = r"(?:Users|home)[\\/]+[^\\/\s\"'`<>|:;,()${}%*]*[^\\/\s\"'`<>|:;,()${}%*.]"


class Gate:
    """Checks texts on their way to one repository, whose `reach` says who will read them there."""

    def __init__(self, root: Path, place: _issue_reader.Place, about: dict[str, Any]) -> None:
        self.server, self.reach = place[0], about["reach"]
        self.own = {name.lower() for name in ("/".join(place[1:]), about["nameWithOwner"])}
        self.kept = _issue_shelf.held_back(root) if self.reach else {}
        self.copies: dict[tuple[str, ...], list[tuple[str, str]]] = {}  # The issues that each run of words gives away.
        for issue, told in self.kept.items():
            for run in {run for text in told for said in {text, _issue_text.plain(text)} for run in _runs(said)}:
                self.copies.setdefault(run, []).append(issue)
        self.known: dict[tuple[str, str], str | None] = {(self.server, name): self.reach for name in self.own}

    def unfit(self, text: str) -> Iterator[str]:
        """Why a text without a `secret` may not go there."""
        said, home = _followed(text), _own()
        if any(re.search(rf"{_top(home)}|\.\.[\\/]+\.\.[\\/]+{home}", one) for one in said):
            yield "names your home folder: write the path from the project's own folder"
        if _issue_text.INVISIBLE.search(text):
            yield "has invisible characters, which nobody sees here: take them out"
        if self.reach and (how := next(chain.from_iterable(chain(self._named(one), self._given_away(one)) for one in said), None)):
            yield how

    def _named(self, text: str) -> Iterator[str]:
        """The repositories that a text names and that not everyone there can read. An address that leads into none, such as github.com/features/actions,
        may be no repository at all, and beside a company's server `gh` may not be signed in to github.com: there only what is known counts."""
        named = [(self.server, match[1], True) for match in NAME.finditer(text)]
        servers = dict.fromkeys((self.server, _issue_reader.EVERYONE, *(server for server, _ in self.kept)))
        others = {host.lower() for host in HOST.findall(text)} - servers.keys()
        if len(others) > SERVERS:
            yield f"names {len(others)} servers, too many to look each of them up: leave most of them out"
            return
        servers |= dict.fromkeys(host for host in others if _pull_requests.signed_in(host))
        for server in servers:
            start = PUBLIC if server == _issue_reader.EVERYONE else COMPANY.replace("SERVER", re.escape(server))
            for match in re.finditer(rf"{FREE}(?:{start}){REPOSITORY}", text, FLAGS):
                for whole in dict.fromkeys((match["name"], re.sub(r"(?<=\w)-+$", "", match["name"]))):  # A dash may follow a name or end it.
                    name = re.sub(r"(?:\.wiki)?(?:\.git)?$", "", whole)
                    sure = match["sure"] or match["inside"] or name != whole
                    named.append((server, name, sure and (server == self.server or server != _issue_reader.EVERYONE)))
        for server, name, sure in named:
            reach = self._reach(server, name)
            if _issue_reader.wider(self.reach, reach) and (reach is not None or sure and not self._marked(server, name)):
                yield f"names {name}, which " + ("this account cannot read" if reach is None else "not everyone there can read")

    def _marked(self, server: str, name: str) -> bool:
        """Whether a name that nobody can read is only what is left of a public one whose own underscore was taken for a mark: `automattic/s` of `automattic/_s`."""
        return any(there == server and reach and _issue_text.plain(other) == name.lower() for (there, other), reach in self.known.items())

    def _given_away(self, text: str) -> Iterator[str]:
        """How a text names or repeats an issue that not everyone there could read when it was read here: they may by now."""
        for server, repository in dict.fromkeys((server, name.partition("#")[0]) for server, name in self.kept):
            ways = "|".join(re.escape(name).replace("/", r"[\\/]+") for name in {repository, _issue_text.plain(repository)})
            if repository.lower() not in self.own and re.search(rf"{FREE}(?:{ways}){END}(?!\.(?!(?:git|wiki)\b)\w)", text, FLAGS) and self._closed(server, repository):
                yield f"names {repository}, which not everyone there can read"
        for run in (run for room in COPIED if self.copies for run in _runs(text, room)):
            for server, name in self.copies.get(run, ()):
                if self._closed(server, name.partition("#")[0]):
                    yield f"repeats {name}, which not everyone there can read: “{' '.join(run)}”"

    def _closed(self, server: str, name: str) -> bool:
        return server != self.server or _issue_reader.wider(self.reach, self._reach(server, name))

    def _reach(self, server: str, name: str) -> str | None:
        """Whom a repository reaches, asked for once."""
        key = (server, name.lower())
        if key not in self.known:
            self.known[key] = _issue_reader.reach((server, *name.split("/", 1)))
        return self.known[key]


def secret(text: str) -> int | None:
    """The first line of a text that looks like a secret, as it is written or as GitHub's page shows it."""
    for said in (text, _issue_text.plain(text)):
        for number, (line, safe) in enumerate(zip_longest(said.split("\n"), _redaction.redact(said, note=True).split("\n")), 1):
            if line != safe:
                return number
    return None


def folders(text: str) -> str:
    """The home folders that a text may name, the user's own first: that is seen behind another word too, where it may as well be the project's src/Users/ada."""
    said = _followed(text)
    found = [match[0] for one in said if (match := re.search(rf"(?a:(?<![\\/])[\\/]+|\b){_own()}", one))]
    found += [match["path"] for one in said for match in re.finditer(_top(ANYONE), one)]
    return _wording.brief(", ".join(dict.fromkeys(re.sub(r"[\\/]+([\\/])", r"\1", path) for path in found)), 160)


def _followed(text: str) -> tuple[str, ...]:
    """A text as it is written, and as GitHub's page has it with its links decoded: with the signs that an address writes by a code, such as %2F."""
    return tuple(dict.fromkeys((text, unquote(_issue_text.plain(text)))))


def _own() -> str:
    """The user's own home folder, as a pattern: Users/ada, but not Users/ada.lovelace, nor a file such as Users/ada.cs."""
    names = Path(os.path.expanduser("~")).parts[1:]
    names = names[1:] if names[:1] == ("var",) else names
    if len(names) < 2:  # /root names nobody.
        return "(?!)"
    return r"[\\/]+".join(re.escape(name).replace(r"\ ", r"\\?\ ") for name in names) + r"(?a:(?![.-]?\w))"


def _top(folder: str) -> str:
    """A pattern for that folder in a path from the top of the disk."""
    return rf"(?:(?P<drive>{DRIVE})|{DISK})(?P<path>[\\/]+(?(drive)(?i:{folder})|(?:{folder})))"


def _runs(text: str, room: int | None = None) -> Iterator[tuple[str, ...]]:
    """Every run of words that fills this much room, in half words; by default what shows a copy of the text."""
    words = WORD.findall(text.lower())
    sums = [*accumulate((1 if SIGN.fullmatch(word) else 2 for word in words), initial=0)]
    room = room or min(COPIED[-1], sums[-1])
    ends = ((at, bisect_left(sums, start + room)) for at, start in enumerate(sums)) if room in COPIED else ()
    return (tuple(words[at:end]) for at, end in ends if end < len(sums))
