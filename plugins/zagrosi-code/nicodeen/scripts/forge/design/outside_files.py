"""What pages load from other sites, such as typefaces, fetched once and given to both versions of a page.

A font service answers the same address with another file now and then, and a service of random pictures does so every time.
Two versions that got different ones would seem to differ.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from . import browser as _browser

ELSEWHERE, KINDS = "https://*", ("Stylesheet", "Font", "Image", "Script")  # What `design compare` serves itself comes without encryption.
ROOM = 128 << 20  # Characters kept in all. What comes once they are used up is fetched on each visit.
MOVED = {301, 302, 303, 307, 308}
WRAPPING = {"content-encoding", "content-length", "transfer-encoding"}  # A body is handed on unpacked and in one piece.


class File(NamedTuple):
    status: int
    headers: tuple[tuple[str, str], ...]
    body: str  # In base64.


class Shelf:
    """The files by their addresses, for all browsers of one comparison. The first that came from an address stands for all."""

    def __init__(self, own: Iterable[str] = ()) -> None:
        self.own = {urlsplit(address).netloc for address in own if address}  # Where the versions themselves lie. Each has its own files.
        self.files: dict[str, File] = {}
        self.room = ROOM

    def keep(self, address: str, file: File) -> File:
        """The file to use for this address: the one that was there before, if any."""
        if address not in self.files:
            if self.room < len(file.body):
                return file
            self.room -= len(file.body)
        return self.files.setdefault(address, file)


class Browser(_browser.Browser):
    """A browser that takes from the shelf what is there, and puts there what it is the first to fetch."""

    def __init__(self, shelf: Shelf, more: Iterable[str] = (), explicit: str | None = None) -> None:
        self._shelf = shelf
        self._coming: dict[int, dict[str, Any]] = {}  # Requests whose file we asked for, by the number of the question.
        super().__init__(explicit, more)
        try:
            self.call("Fetch.enable", {"patterns": [{"urlPattern": ELSEWHERE, "resourceType": kind} for kind in KINDS]})
        except BaseException:
            self.close()
            raise

    def _receive(self, deadline: float) -> dict[str, Any]:
        message = super()._receive(deadline)
        if asked := self._coming.pop(message.get("id", 0), None):
            self._came(asked, message)
        elif message.get("method") == "Fetch.requestPaused" and "sessionId" not in message:
            self._pass(message["params"])
        return message

    def _pass(self, paused: dict[str, Any]) -> None:
        """A request on its way out, or its answer on the way in."""
        address, status = paused["request"]["url"], paused.get("responseStatusCode")
        if status is None and "responseErrorReason" not in paused:
            if file := self._shelf.files.get(address):
                self._hand(paused, file)
            else:
                self._go(paused, interceptResponse=paused["request"]["method"] == "GET" and urlsplit(address).netloc not in self._shelf.own)
        elif status == 200:
            self._coming[self._send("Fetch.getResponseBody", {"requestId": paused["requestId"]}, None)] = paused
        elif status in MOVED:
            self._hand(paused, self._shelf.keep(address, File(status, _headers(paused), "")))
        else:  # One that failed may come next time.
            self._go(paused)

    def _came(self, paused: dict[str, Any], message: dict[str, Any]) -> None:
        if (got := message.get("result")) is None:  # The page went to another address in the meantime.
            self._go(paused)
        else:
            self._hand(paused, self._shelf.keep(paused["request"]["url"], File(200, _headers(paused), got["body"])))

    def _go(self, paused: dict[str, Any], **more: Any) -> None:
        self._send("Fetch.continueRequest", {"requestId": paused["requestId"], **more}, None)

    def _hand(self, paused: dict[str, Any], file: File) -> None:
        # Some services allow the very page that asked, by its name.
        asking = next((value for name, value in paused["request"].get("headers", {}).items() if name.lower() == "origin"), None)
        self._send("Fetch.fulfillRequest", {"requestId": paused["requestId"], "responseCode": file.status, "body": file.body, "responseHeaders": [
            {"name": name, "value": asking if asking and name.lower() == "access-control-allow-origin" and value != "*" else value} for name, value in file.headers]}, None)


def _headers(paused: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    return tuple((one["name"], one["value"]) for one in paused.get("responseHeaders", ()) if one["name"].lower() not in WRAPPING)
