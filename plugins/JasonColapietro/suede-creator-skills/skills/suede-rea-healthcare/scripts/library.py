#!/usr/bin/env python3
"""Measure a healthcare site's public article library from its sitemap.

library.py SITEMAP_URL --match /articles/ [--limit 2000] [--out library.json]
"""
import argparse, collections, gzip, json, re, sys, time, urllib.error, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from urllib.parse import urlparse

AGENT = "library-read"  # the name robots.txt rules are matched against
UA = f"Mozilla/5.0 (compatible; {AGENT}/0.1)"


def get(url):
    if urlparse(url).scheme not in ("http", "https"):  # sitemap entries are untrusted
        raise ValueError("not an http(s) url")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
        b = r.read(6_000_000)
    return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf8", "ignore")


def load_robots(origin):
    """No robots.txt means no rules. A refusal or a server error means stop."""
    robots = urllib.robotparser.RobotFileParser()
    try:
        robots.parse(get(f"{origin}/robots.txt").splitlines())
    except urllib.error.HTTPError as e:
        if e.code not in (404, 410):
            sys.exit(f"robots.txt returned {e.code}, so stop and choose another subject")
        robots.parse([])
    return robots


def site(url):
    return (urlparse(url).hostname or "").removeprefix("www.")


def urls(sitemap, seen):
    if sitemap in seen or len(seen) > 60:
        return []
    seen.add(sitemap)
    xml = get(sitemap)
    locs = [unescape(u.strip()) for u in re.findall(r"<loc>(.*?)</loc>", xml, re.S)]
    return [u for s in locs for u in urls(s, seen)] if "<sitemapindex" in xml else locs


def article(url):
    time.sleep(.3)
    try:
        h = get(url)
    except Exception as e:
        return {"url": url, "error": str(e)[:80]}
    one = lambda p: (re.findall(p, h) or [""])[0]
    text = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|svg).*?</\1>", "", h))
    return {"url": url, "title": unescape(one(r"<title[^>]*>([^<]*)")), "published": one(r'"datePublished"\s*:\s*"([^"]+)')[:10],
            "modified": one(r'"dateModified"\s*:\s*"([^"]+)')[:10], "words": len(text.split()),
            "clinical review line": bool(re.search(r"(?i)(medically |clinically |expert )?reviewed by|reviewed by our clinical", text)),
            "video": bool(re.search(r'(?i)<video|videoobject|player\.vimeo|youtube\.com/embed|wistia', h)),
            "references": bool(re.search(r"(?i)>\s*references\s*<", h)), "FAQ schema": "FAQPage" in h}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sitemap"); ap.add_argument("--match", default="/"); ap.add_argument("--limit", type=int, default=2000); ap.add_argument("--out", default="library.json")
    a = ap.parse_args()
    p = urlparse(a.sitemap)
    if p.scheme not in ("http", "https"):
        sys.exit("the sitemap must be an http(s) url")
    robots = load_robots(f"{p.scheme}://{p.netloc}")
    # robots.txt was read for this host only, so pages on other hosts are left out
    found = [u for u in dict.fromkeys(urls(a.sitemap, set())) if a.match in u and site(u) == site(a.sitemap)]
    todo = [u for u in found if robots.can_fetch(AGENT, u)][:a.limit]
    if not todo:
        sys.exit("no matching pages that robots.txt allows")
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(article, todo))
    json.dump(rows, open(a.out, "w"), ensure_ascii=False, indent=1)
    ok = [r for r in rows if "error" not in r]
    print(f"{len(found)} matching pages, {len(ok)} read, {len(rows) - len(ok)} failed")
    for k in ("clinical review line", "video", "references", "FAQ schema"):
        n = sum(r[k] for r in ok)
        print(f"  {k:22}{n:6}  {100 * n / max(1, len(ok)):.0f}%")
    total = 0
    for y, n in sorted(collections.Counter(r["published"][:4] or "no date" for r in ok).items()):
        total += n
        print(f"  {y}  +{n}  total {total}")


if __name__ == "__main__":
    main()
