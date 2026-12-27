#!/usr/bin/env python3
"""Build llms.txt text from a description of the site.

Usage: gen_llms_txt.py --site https://example.com --pages pages.json

pages.json:
{"name": "...", "description": "one or two sentences",
 "pages": [{"url": "/menu", "title": "Menu", "description": "...", "section": "Offer"}]}
"name" defaults to the host and "section" to "Pages". A section called "Optional" goes last.
"""
import argparse
import json
import sys
from urllib.parse import urljoin, urlsplit


def clean(text):
    """One line, without the brackets that would break a Markdown link."""
    return " ".join(str(text or "").split()).replace("[", "(").replace("]", ")")


def build(site, data):
    description = clean(data.get("description"))
    if not description:
        raise ValueError("missing description")
    if not data.get("pages"):
        raise ValueError("missing pages")
    sections = {}
    for number, page in enumerate(data["pages"], 1):
        title, url = clean(page.get("title")), page.get("url")
        if not title or not url:
            raise ValueError(f"pages[{number}]: missing title or url")
        url = urljoin(site.rstrip("/") + "/", url).replace(" ", "%20").replace(")", "%29")
        note = clean(page.get("description"))
        line = f"- [{title}]({url})" + (f": {note}" if note else "")
        sections.setdefault(clean(page.get("section")) or "Pages", []).append(line)
    order = sorted(sections, key=lambda name: name.lower() == "optional")
    blocks = [f"# {clean(data.get('name')) or urlsplit(site).netloc}", f"> {description}"]
    for name in order:
        blocks += [f"## {name}", "\n".join(sections[name])]
    return "\n\n".join(blocks) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build llms.txt.")
    parser.add_argument("--site", required=True, help="public address of the site")
    parser.add_argument("--pages", required=True, help="JSON file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.pages == "-":
            data = json.load(sys.stdin)
        else:
            with open(args.pages, encoding="utf-8") as handle:
                data = json.load(handle)
        sys.stdout.write(build(args.site, data))
    except (OSError, ValueError, AttributeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
