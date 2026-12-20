#!/usr/bin/env python3
"""JustRank REST signature v1: print the four signature headers for one request.

    python3 sign.py --secret "$SECRET" --body body.json --url https://example.com/articles

The signed string is six lines joined with "\\n", with no trailing newline:
v1, timestamp, nonce, METHOD, path (no host, no query), sha256 hex of the raw body.
"""
import argparse
import hashlib
import hmac
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "v1"


def path_of(url):
    """The signed path: no scheme, host or query; "/" when the URL has none."""
    return urlsplit(url).path or "/"


def headers(secret, body, method="POST", path="/", timestamp=None, nonce=None):
    """Return the signature headers. `body` is the exact bytes that will be sent."""
    timestamp = int(time.time()) if timestamp is None else int(timestamp)
    nonce = nonce or secrets.token_hex(16)
    canonical = "\n".join(
        [VERSION, str(timestamp), nonce, method.upper(), path, hashlib.sha256(body).hexdigest()]
    )
    signature = hmac.new(secret.encode(), canonical.encode(), hashlib.sha256).hexdigest()
    return {
        "X-Signature-Version": VERSION,
        "X-Timestamp": str(timestamp),
        "X-Nonce": nonce,
        "X-Signature": signature,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print JustRank REST v1 signature headers.")
    parser.add_argument("--secret", required=True)
    parser.add_argument("--body", required=True, help="file with the raw body, or - for stdin")
    parser.add_argument("--url", required=True, help="receiver URL; only its path is signed")
    parser.add_argument("--method", default="POST")
    parser.add_argument("--timestamp", type=int)
    parser.add_argument("--nonce")
    args = parser.parse_args(argv)
    body = sys.stdin.buffer.read() if args.body == "-" else Path(args.body).read_bytes()
    signed = headers(args.secret, body, args.method, path_of(args.url), args.timestamp, args.nonce)
    for name, value in signed.items():
        print(f"{name}: {value}")


if __name__ == "__main__":
    main()
