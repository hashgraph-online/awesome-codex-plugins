#!/usr/bin/env python3
"""Optional client download to an encrypted destination. Read a fresh URL from stdin.

Pass the URL directly from getReportDocument through a private pipe. Never put it
in command arguments. This helper relies on the destination's encryption at rest.
It does not configure storage, log URLs, extract archives or print report rows.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def document_url(value: str) -> str:
    url = value.strip().replace("&amp;", "&")
    parts = urlsplit(url)
    host = parts.hostname or ""
    if (
        parts.scheme != "https"
        or not host.endswith((".amazonaws.com", ".amazonaws.com.cn"))
        or parts.port not in (None, 443)
        or parts.username is not None
        or parts.fragment
        or not parts.query
        or any(c.isspace() for c in url)
    ):
        raise ValueError("Expected a signed Amazon document URL.")
    return url


def sniff(head: bytes) -> str:
    if head.startswith(b"PK\x03\x04"):
        return "zip"  # Office workbooks are also ZIP containers.
    if head.startswith(b"%PDF"):
        return "pdf"
    if head[257:262] == b"ustar":
        return "tar"
    head = head.removeprefix(b"\xef\xbb\xbf").lstrip()
    if not head:
        return "empty"
    if head.startswith((b"{", b"[")):
        return "json"
    if head.startswith(b"<"):
        return "xml"
    first = head.split(b"\n", 1)[0]
    if b"\t" in first:
        return "tsv"
    if b"," in first:
        return "csv"
    return "unknown"


@contextmanager
def new_destination(path: Path):
    # Exclusive creation avoids overwrites, including through a destination symlink.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as target:
            yield target
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def save(response, out: Path) -> dict:
    # The volume protects the output at rest. No plaintext staging files.
    prefix = response.read(2)
    compressed = prefix == b"\x1f\x8b"
    expected = response.headers.get("Content-Length")
    with new_destination(out) as target:
        if compressed:
            # The response may be non-seekable. Put the consumed signature back.
            stream = PrefixedReader(prefix, response)
            with gzip.GzipFile(fileobj=stream, mode="rb") as decoded:
                shutil.copyfileobj(decoded, target)
            received = stream.consumed
        else:
            target.write(prefix)
            shutil.copyfileobj(response, target)
            received = target.tell()
        if expected is not None and received != int(expected):
            raise EOFError("Incomplete document")

    with out.open("rb") as saved:
        head = saved.read(4096)
    fmt = sniff(head)
    charset = response.headers.get_content_charset()
    summary = {
        "saved_to": str(out),
        "bytes": out.stat().st_size,
        "was_gzip": compressed,
        "format_hint": fmt,
    }
    if fmt in ("csv", "tsv"):
        encoding = "utf-8-sig" if head.startswith(b"\xef\xbb\xbf") else charset or "utf-8"
        try:
            with out.open(encoding=encoding, newline="") as text:
                rows = csv.reader(text, delimiter="\t" if fmt == "tsv" else ",", strict=True)
                header = next(rows, [])
                count = sum(1 for row in rows if row)
            summary.update(encoding=encoding, column_count=len(header), rows_after_header=count)
        except (LookupError, UnicodeError, csv.Error):
            summary["warning"] = (
                "File saved. Verify the encoding or delimiter before counting rows."
            )
    return summary


class PrefixedReader:
    """Read a prefix and an HTTP body as one stream, counting wire bytes."""

    def __init__(self, prefix, source):
        self.prefix = io.BytesIO(prefix)
        self.source = source
        self.consumed = 0

    def read(self, size=-1):
        prefix = self.prefix.read(size)
        remaining = size - len(prefix) if size >= 0 else -1
        chunk = prefix + (self.source.read(remaining) if remaining else b"")
        self.consumed += len(chunk)
        return chunk


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New file on encrypted storage")
    args = parser.parse_args()
    # Settle the destination first, so a bad path doesn't use up a five-minute link.
    if not args.out.parent.is_dir():
        print("Destination folder not found. The link was not used.", file=sys.stderr)
        return 2
    if os.path.lexists(args.out):
        print("Destination exists. Choose a new file.", file=sys.stderr)
        return 2
    host = "the document host"
    try:
        url = document_url(sys.stdin.readline())
        host = urlsplit(url).hostname or host
        with urllib.request.build_opener(NoRedirect()).open(url, timeout=120) as response:
            if response.status != 200:
                raise ValueError("Unexpected response")
            summary = save(response, args.out)
    except FileExistsError:
        print("Destination exists. Choose a new file.", file=sys.stderr)
        return 2
    except urllib.error.HTTPError as exc:
        print(f"Document HTTP status {exc.code}. Check access and URL expiry.", file=sys.stderr)
        return 2
    except urllib.error.URLError:
        # The host name is safe to show. The rest of the URL is a credential.
        print(f"Could not reach {host}. Check network or sandbox access.", file=sys.stderr)
        return 2
    except PermissionError:
        print("Destination is not writable. Choose another folder.", file=sys.stderr)
        return 2
    except Exception:
        # Network and parsing exceptions can contain a signed URL or report data.
        print("Download failed. Check the Amazon URL and response, then request a fresh link.", file=sys.stderr)
        return 2
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
