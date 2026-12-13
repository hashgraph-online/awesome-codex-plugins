#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing and others) that addresses changed."""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

import _monitor_common as common

ENDPOINT = "https://api.indexnow.org/indexnow"
MAX_URLS = 10000
MEANING = {
    200: "submitted",
    202: "received, the key file is still being checked",
    400: "bad request",
    403: "key not valid: the key file is missing or has a different content",
    422: "addresses do not belong to the host, or the key does not match",
    429: "too many requests, wait before sending again",
}


def payloads(key, host, urls, key_location=None):
    """Validate the input and split it into request bodies of at most 10 000 addresses."""
    if not re.fullmatch(r"[A-Za-z0-9-]{8,128}", key):
        raise ValueError("the key must be 8 to 128 characters: letters, digits, dashes")
    foreign = [u for u in urls if (urllib.parse.urlsplit(u).netloc or "").lower() != host.lower()
               or urllib.parse.urlsplit(u).scheme not in ("http", "https")]
    if foreign:
        raise ValueError(f"not an address on {host}: {foreign[0]}")
    bodies = []
    for start in range(0, len(urls), MAX_URLS):
        body = {"host": host, "key": key, "urlList": urls[start:start + MAX_URLS]}
        if key_location:
            body["keyLocation"] = key_location
        bodies.append(body)
    return bodies


def send(body):
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=common.TIMEOUT) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, OSError) as error:
        raise common.ApiError(f"request failed: {getattr(error, 'reason', error)}") from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--key", required=True)
    parser.add_argument("--host", required=True, help="example.com, without https://")
    parser.add_argument("--key-location", help="address of the key file when it is not /<key>.txt")
    args = parser.parse_args(argv)
    try:
        bodies = payloads(args.key, args.host, args.urls, args.key_location)
    except ValueError as error:
        print(error, file=sys.stderr)
        return common.EXIT_USAGE
    results, failed = [], False
    for body in bodies:
        status = send(body)
        failed = failed or status not in (200, 202)
        results.append({"urls": len(body["urlList"]), "status": status,
                        "meaning": MEANING.get(status, "unexpected response")})
    common.emit(results)
    return common.EXIT_FAILED if failed else 0


if __name__ == "__main__":
    common.run(main)
