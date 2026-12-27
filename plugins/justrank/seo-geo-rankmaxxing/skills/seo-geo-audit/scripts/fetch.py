#!/usr/bin/env python3
"""Fetch a URL as a browser or as a search or AI crawler and describe the response."""
import argparse
import sys

from _common import USER_AGENTS, emit, normalise_url, request
from _html import Page


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--as", dest="agent", choices=sorted(USER_AGENTS), default="browser")
    parser.add_argument("--accept", help="Accept header, for example text/markdown")
    args = parser.parse_args(argv)
    try:
        response = request(args.url, args.agent, accept=args.accept)
    except OSError as error:
        emit({"url": normalise_url(args.url), "status": None, "blocked": False, "error": str(error)})
        return 1
    emit({
        "status": response["status"],
        "final_url": response["final_url"],
        "redirects": response["redirects"],
        "headers": response["headers"],
        "html_len": len(response["text"]),
        "text_len": len(Page(response["text"]).text),
        "blocked": response["blocked"],
        "block_reason": response["block_reason"],
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
