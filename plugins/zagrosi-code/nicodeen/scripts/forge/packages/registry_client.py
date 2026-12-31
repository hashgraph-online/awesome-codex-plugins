"""The one place that asks the internet about packages: npm's registry, PyPI and the OSV database of vulnerabilities, no other host.

A question names a package and nothing else: not who asks, not for which project. What comes back is data, limited in size and time.
"""

from __future__ import annotations

import datetime
import http.client
import json
import ssl
import time
import urllib.error
import urllib.request
import zlib
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Any, NamedTuple, TypeVar
from urllib.parse import quote, urlsplit

ADDRESSES = {"npm": "https://registry.npmjs.org", "pypi": "https://pypi.org", "osv": "https://api.osv.dev"}
WAIT, RUN = 15.0, 75.0  # Seconds for one answer, and for all of them together.
LARGEST = 128 * 1024 * 1024  # Unpacked. npm's longest answers, for packages with ten thousand versions, take 80 MB.
WORKERS = 8
ENOUGH = 3  # Failed connections in a row after which a host is not tried again.
Item = TypeVar("Item")
Result = TypeVar("Result")


class Answer(NamedTuple):
    """`data` is a JSON map. Without one, either the registry says that it has no such name (`missing`), or `why` says what went wrong."""

    data: dict[str, Any] | None = None
    why: str = ""
    missing: bool = False


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args: Any, **_rest: Any) -> None:
        """Nowhere: a redirect could hand the name to another host."""


def _named(body: dict[str, Any] | None) -> list[tuple[str, str]]:
    """The packages that a question to OSV names, whatever its caller says that it is about."""
    asked = [body, *body.get("queries", [])] if body else []
    return [(query["package"]["ecosystem"].lower(), query["package"]["name"]) for query in asked if "package" in query]


class Client:
    """Asks for one run. `public` decides about every name before it is sent; a caller that would send another one has a bug."""

    def __init__(self, public: Callable[[str, str], bool], *, addresses: dict[str, str] | None = None, wait: float = WAIT, run: float = RUN,
                 pause: float = 1.0, largest: int = LARGEST, now: datetime.datetime | None = None) -> None:
        self.public, self.addresses, self.wait, self.pause, self.largest = public, addresses or ADDRESSES, wait, pause, largest
        self.now = now or datetime.datetime.now(datetime.timezone.utc)
        self.run, self.until = run, time.monotonic() + run
        self.failed = dict.fromkeys(self.addresses, 0)
        self.unanswered: list[str] = []  # Why, for each question of this run that got no answer.
        context = ssl.create_default_context()
        self.opener = urllib.request.build_opener(_NoRedirects, urllib.request.HTTPSHandler(context=context))

    def ask(self, place: str, path: str, about: Sequence[tuple[str, str]], *, body: dict[str, Any] | None = None, accept: str = "application/json",
            bare: bool = False) -> Answer:
        """One question to one of the three hosts. One that gets no answer is counted, so that no report can pass over it in silence."""
        if any(not self.public(ecosystem, name) for ecosystem, name in [*about, *_named(body)]):
            raise RuntimeError("a name that is not known to be public was about to be looked up")
        answer = self._twice(place, path, body, accept, bare=bare)
        if answer.why:
            self.unanswered.append(answer.why)
        return answer

    def shows(self, name: str) -> Answer:
        """Whether npm shows a package to everybody: with `data` it does, and with `missing` it says that it does not. Only the headers are asked for."""
        return self.ask("npm", "/" + quote(name, safe="@"), [("npm", name)], bare=True)

    def read(self, place: str, reader: Callable[..., Result], *data: Any) -> tuple[Result | None, str]:
        """What a reader makes of an answer. One whose parts are not of the usual kind, as from a proxy, tells nothing, and that is counted too."""
        try:
            return reader(*data), ""
        except (AttributeError, KeyError, TypeError, ValueError):
            self.unanswered.append(f"{urlsplit(self.addresses[place]).hostname} sent an answer in a form that nobody knows")
            return None, self.unanswered[-1]

    def gaps(self) -> list[str]:
        """What this run could not find out, one line for each cause."""
        return [f"{count} look-up{'s' * (count > 1)} got no answer, so what hangs on {'them' if count > 1 else 'it'} is missing here: {why}" for why, count in Counter(self.unanswered).most_common()]

    def _twice(self, place: str, path: str, body: dict[str, Any] | None, accept: str, *, bare: bool = False) -> Answer:
        """An answer, asked for a second time when the host is busy or the connection breaks."""
        host, answer = urlsplit(self.addresses[place]).hostname, Answer()
        for last in (False, True):
            if self.failed[place] >= ENOUGH:
                return Answer(why=f"{host} could not be reached")
            left = self.until - time.monotonic()
            if left <= 0:
                return Answer(why=f"the {self.run:.0f} seconds for look-ups were over; another run goes on from here")
            answer, again = self._once(place, path, body, accept, min(self.wait, left), bare=bare)
            if last or not again:
                break
            time.sleep(min(self.pause, left))
        return answer

    def _once(self, place: str, path: str, body: dict[str, Any] | None, accept: str, wait: float, *, bare: bool = False) -> tuple[Answer, bool]:
        """The answer, or with `bare` only whether there is one, and whether asking again could give a better one."""
        host = urlsplit(self.addresses[place]).hostname
        headers = {"User-Agent": "nicodeen", "Accept": accept, "Accept-Encoding": "gzip"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.addresses[place] + path, None if body is None else json.dumps(body).encode(), headers, method="HEAD" if bare else None)
        try:
            with self.opener.open(request, timeout=wait) as response:
                data = {} if bare else self._read(response, time.monotonic() + wait)
            self.failed[place] = 0
            return Answer(data), False
        except urllib.error.HTTPError as exc:
            self.failed[place] = 0
            with exc:
                if exc.code == 404 and self._says_missing(exc, wait, bare=bare):
                    return Answer(missing=True), False
            return Answer(why=f"{host} answered {exc.code}"), exc.code == 429 or exc.code >= 500
        except (OSError, http.client.HTTPException) as exc:
            self.failed[place] += 1
            cause = exc.reason if isinstance(exc, urllib.error.URLError) else exc
            if isinstance(cause, ssl.SSLCertVerificationError):
                return Answer(why=f"the certificate of {host} could not be verified"), False
            if isinstance(cause, TimeoutError):
                return Answer(why=f"{host} took longer than {wait:.0f} seconds"), False
            return Answer(why=f"{host} could not be reached"), True
        except (ValueError, RecursionError, zlib.error) as exc:
            own = type(exc) is ValueError  # Else the connection may have broken halfway.
            return Answer(why=f"{host} sent an answer that {exc if own else 'is no JSON'}"), not own

    def _read(self, response: Any, until: float) -> dict[str, Any]:
        unpack = zlib.decompressobj(31) if response.headers.get("Content-Encoding", "").lower() == "gzip" else None
        parts, size = [], 0
        while chunk := response.read1(1024 * 1024):
            part = unpack.decompress(chunk, self.largest + 1 - size) if unpack else chunk
            parts.append(part)
            size += len(part)
            if size > self.largest:
                raise ValueError(f"is larger than {self.largest // 1024 // 1024} MB")
            if time.monotonic() > until:
                raise TimeoutError
        data = json.loads(b"".join(parts))
        if not isinstance(data, dict):
            raise ValueError("holds no map")
        return data

    def _says_missing(self, response: Any, wait: float, *, bare: bool) -> bool:
        """Whether the registry itself says so. A proxy or a hotel's sign-in page also answers 404, but not in JSON. With `bare` there is nothing but its name to go by."""
        if bare:
            return response.headers.get_content_type() == "application/json"
        try:
            return bool(self._read(response, time.monotonic() + wait))
        except (OSError, ValueError, RecursionError, zlib.error, http.client.HTTPException):
            return False

    def each(self, work: Callable[[Item], Result], items: Iterable[Item]) -> list[Result]:
        """The results of one piece of work for every item, several at a time."""
        with ThreadPoolExecutor(WORKERS) as pool:
            return list(pool.map(work, items))
