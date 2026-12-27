#!/usr/bin/env python3
"""Build hreflang link tags for the language versions of one page.

Usage: gen_hreflang.py versions.json

versions.json maps a language (or language-region) code to the absolute URL of that version:
{"pl": "https://example.com/pl/", "en-GB": "https://example.com/en/"}
An "x-default" key is optional; without it the English version is used, else the first one.
Every listed version must carry the same set of tags, itself included.
"""
import json
import re
import sys
from html import escape
from urllib.parse import urlsplit

CODE = re.compile(r"([a-z]{2,3})(?:-([a-z]{4}))?(?:-([a-z]{2}|\d{3}))?", re.IGNORECASE)
MISTAKES = {"en-UK": "en-GB"}


def normalise(code):
    match = CODE.fullmatch(code)
    if not match:
        raise ValueError(f"'{code}' is not a language or language-region code")
    language, script, region = match.groups()
    parts = [language.lower(), script and script.title(), region and region.upper()]
    result = "-".join(part for part in parts if part)
    if result in MISTAKES:
        raise ValueError(f"'{code}' is not a valid code, use {MISTAKES[result]}")
    return result


def build(versions):
    if not isinstance(versions, dict) or not versions:
        raise ValueError("input must be an object of code: URL")
    pairs, default = {}, None
    for code, url in versions.items():
        split = urlsplit(str(url))
        if split.scheme not in ("http", "https") or not split.netloc:
            raise ValueError(f"'{code}': the URL must be absolute")
        if code.lower() == "x-default":
            default = url
        else:
            pairs[normalise(code)] = url
    if not pairs:
        raise ValueError("no language versions")
    if not default:
        english = [url for code, url in pairs.items() if code.split("-")[0] == "en"]
        default = english[0] if english else next(iter(pairs.values()))
    pairs["x-default"] = default
    return [f'<link rel="alternate" hreflang="{code}" href="{escape(url)}">' for code, url in pairs.items()]


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: gen_hreflang.py versions.json (- for stdin)", file=sys.stderr)
        return 2
    try:
        if args[0] == "-":
            data = json.load(sys.stdin)
        else:
            with open(args[0], encoding="utf-8") as handle:
                data = json.load(handle)
        print("\n".join(build(data)))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
