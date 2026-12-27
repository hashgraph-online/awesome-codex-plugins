#!/usr/bin/env python3
"""Find the XML sitemaps of a site, follow sitemap indexes and report problems."""
import argparse
import sys
import xml.etree.ElementTree as ElementTree
from urllib.parse import urlsplit

from _common import emit, is_url, normalise_url, request
from robots_ai import parse as parse_robots

FILE_URL_LIMIT = 50000
MAX_FILES = 200
GUESSES = ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")


def parse(body):
    """Return (kind, locations) where kind is 'index' or 'urlset'."""
    if b"<!DOCTYPE" in body[:4096] or b"<!ENTITY" in body[:4096]:
        raise ValueError("DOCTYPE is not allowed in a sitemap")
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError as error:
        raise ValueError(f"invalid XML: {error}") from error
    kind = root.tag.rsplit("}", 1)[-1]
    if kind not in ("urlset", "sitemapindex"):
        raise ValueError(f"not a sitemap, root element is <{kind}>")
    child = "url" if kind == "urlset" else "sitemap"
    locations = []
    for entry in root:
        if entry.tag.rsplit("}", 1)[-1] != child:
            continue
        for element in entry:
            if element.tag.rsplit("}", 1)[-1] == "loc" and element.text:
                locations.append(element.text.strip())
    return ("index" if kind == "sitemapindex" else "urlset"), locations


def discover(url, errors):
    """Candidate sitemap addresses: robots.txt first, then common paths."""
    parts = urlsplit(url)
    root = f"{parts.scheme}://{parts.netloc}"
    try:
        response = request(f"{root}/robots.txt", accept="text/plain,*/*")
    except OSError as error:
        errors.append(f"{root}/robots.txt: {error}")
        return [], []
    declared = parse_robots(response["text"])["sitemaps"] if response["status"] == 200 else []
    return [u for u in declared if is_url(u)], [root + path for path in GUESSES]


def collect(url):
    url = normalise_url(url)
    errors, urls, files = [], [], []
    if urlsplit(url).path.endswith((".xml", ".xml.gz")):
        declared, guesses = [url], []
    else:
        declared, guesses = discover(url, errors)
    queue, seen = list(declared or guesses), set()
    guessing = not declared
    while queue and len(seen) < MAX_FILES and len(urls) < FILE_URL_LIMIT:
        location = queue.pop(0)
        if location in seen:
            continue
        seen.add(location)
        try:
            response = request(location, accept="application/xml,text/xml,*/*")
            if response["blocked"]:
                errors.append(f"{location}: blocked by WAF ({response['block_reason']})")
                continue
            if response["status"] != 200:
                if not (guessing and location in guesses):
                    errors.append(f"{location}: HTTP {response['status']}")
                continue
            kind, locations = parse(response["body"])
        except (OSError, ValueError) as error:
            if not (guessing and location in guesses):
                errors.append(f"{location}: {error}")
            continue
        files.append(location)
        if guessing:
            queue = [item for item in queue if item not in guesses]
        if len(locations) > FILE_URL_LIMIT:
            errors.append(f"{location}: more than {FILE_URL_LIMIT} entries")
        if kind == "index":
            queue += [item for item in locations if is_url(item)]
        else:
            if not locations:
                errors.append(f"{location}: empty sitemap")
            urls += locations
    urls = list(dict.fromkeys(urls))
    if queue:
        errors.append("stopped early: file or URL limit reached")
    return {"found": bool(files), "sitemaps": files, "total": len(urls), "urls": urls, "errors": errors}


def check_urls(urls, sample):
    """Request an evenly spread sample and report non 200 answers and redirects."""
    step = max(1, len(urls) // sample) if sample else 1
    errors = []
    for url in urls[::step][:sample]:
        if not is_url(url):
            errors.append(f"{url}: not an absolute http(s) URL")
            continue
        try:
            response = request(url)
        except OSError as error:
            errors.append(f"{url}: {error}")
            continue
        if response["blocked"]:
            errors.append(f"{url}: blocked by WAF ({response['block_reason']})")
        elif response["status"] != 200:
            errors.append(f"{url}: HTTP {response['status']}")
        elif response["redirects"]:
            errors.append(f"{url}: redirects to {response['final_url']}")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="site or sitemap URL")
    parser.add_argument("--limit", type=int, default=500, help="most URLs to print")
    parser.add_argument("--check", type=int, default=0, metavar="N", help="request N listed URLs")
    args = parser.parse_args(argv)
    result = collect(args.url)
    if args.check > 0:
        result["errors"] += check_urls(result["urls"], args.check)
    result["urls"] = result["urls"][:args.limit]
    emit(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
