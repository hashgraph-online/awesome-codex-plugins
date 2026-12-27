#!/usr/bin/env python3
"""Build sitemap XML from a list of URLs.

Usage: gen_sitemap.py urls.txt --base https://example.com [--out DIR]

urls.txt holds one URL or path per line, optionally followed by a lastmod date (YYYY-MM-DD).
Give a lastmod only when the date of the last real change is known. Without --out the sitemap
goes to stdout. More than 50 000 URLs need --out: DIR then gets sitemap.xml (the index) and
sitemap-1.xml, sitemap-2.xml, ...
"""
import argparse
import datetime
import sys
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from xml.sax.saxutils import escape

LIMIT = 50000
XMLNS = "http://www.sitemaps.org/schemas/sitemap/0.9"
HEADER = '<?xml version="1.0" encoding="UTF-8"?>\n'


def parse(lines, base):
    """Return [(url, lastmod or None)] without duplicates."""
    host = urlsplit(base).netloc.lower()
    entries, seen = [], set()
    for number, line in enumerate(lines, 1):
        parts = line.split()
        if not parts or parts[0].startswith("#"):
            continue
        url = quote(urljoin(base, parts[0]), safe=":/?&=%#+,;@!$'()*-._~[]")
        split = urlsplit(url)
        if split.scheme not in ("http", "https") or split.netloc.lower() != host:
            raise ValueError(f"line {number}: {parts[0]} is not on {host}")
        if split.fragment:
            raise ValueError(f"line {number}: a sitemap URL cannot contain #")
        lastmod = parts[1] if len(parts) > 1 else None
        if lastmod:
            datetime.date.fromisoformat(lastmod[:10])
        if url not in seen:
            seen.add(url)
            entries.append((url, lastmod))
    if not entries:
        raise ValueError("no URLs in the input")
    return entries


def urlset(entries):
    rows = []
    for url, lastmod in entries:
        stamp = f"<lastmod>{escape(lastmod)}</lastmod>" if lastmod else ""
        rows.append(f"  <url><loc>{escape(url)}</loc>{stamp}</url>\n")
    return f'{HEADER}<urlset xmlns="{XMLNS}">\n{"".join(rows)}</urlset>\n'


def index(urls):
    rows = "".join(f"  <sitemap><loc>{escape(url)}</loc></sitemap>\n" for url in urls)
    return f'{HEADER}<sitemapindex xmlns="{XMLNS}">\n{rows}</sitemapindex>\n'


def build(entries, base):
    """Return {file name: XML}; "sitemap.xml" is always the one to submit."""
    if len(entries) <= LIMIT:
        return {"sitemap.xml": urlset(entries)}
    files = {f"sitemap-{number}.xml": urlset(entries[start:start + LIMIT])
             for number, start in enumerate(range(0, len(entries), LIMIT), 1)}
    files["sitemap.xml"] = index([urljoin(base, name) for name in files])
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build sitemap XML.")
    parser.add_argument("urls", help="text file with one URL per line")
    parser.add_argument("--base", required=True, help="public address of the site")
    parser.add_argument("--out", help="directory to write the files to")
    args = parser.parse_args(argv)
    base = args.base.rstrip("/") + "/"
    try:
        lines = Path(args.urls).read_text(encoding="utf-8-sig").splitlines()
        files = build(parse(lines, base), base)
        if args.out:
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            for name, text in files.items():
                (out / name).write_text(text, encoding="utf-8")
                print(out / name)
        elif len(files) > 1:
            raise ValueError(f"more than {LIMIT} URLs make several files: add --out DIR")
        else:
            sys.stdout.write(files["sitemap.xml"])
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
