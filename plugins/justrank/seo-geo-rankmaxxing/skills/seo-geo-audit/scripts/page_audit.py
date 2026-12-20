#!/usr/bin/env python3
"""Report the on-page SEO, rendering and agent readiness facts of one page (URL or HTML file)."""
import argparse
import re
import sys
from urllib.parse import urldefrag, urljoin, urlsplit

from _common import USER_AGENTS, run_on_html
from _html import Page

JS_ONLY_TEXT = 200
MAX_LIST = 200


def host(url):
    return urlsplit(url).netloc.lower().removeprefix("www.")


def unique(items):
    return list(dict.fromkeys(items))


def audit_html(html, base, headers=None):
    headers = headers or {}
    page = Page(html)
    root = urljoin(base, page.base) if base and page.base else base

    def absolute(link):
        return urljoin(root, link) if root and link else link

    def rel(link):
        return link.get("rel", "").lower().split()

    text = page.text
    js_only = len(text) < JS_ONLY_TEXT and page.scripts > 0
    canonical = next((absolute(link.get("href")) for link in page.links if "canonical" in rel(link)), None)
    hreflang = [{"lang": link["hreflang"], "href": absolute(link.get("href"))}
                for link in page.links if "alternate" in rel(link) and link.get("hreflang")]
    markdown = next((absolute(link.get("href")) for link in page.links
                     if link.get("type", "").lower() == "text/markdown"), None)
    internal = []
    if base:
        for anchor in page.anchors:
            target = urldefrag(absolute(anchor["href"])).url
            if urlsplit(target).scheme in ("http", "https") and host(target) == host(base):
                internal.append(target)
    hrefs = [anchor["href"] for anchor in page.anchors]
    mixed = []
    if base and base.startswith("https://"):
        mixed = unique(url for url in page.resources if url.lower().startswith("http://"))
    result = {
        "url": base,
        "lang": page.lang,
        "title": page.title,
        "meta_description": page.meta.get("description"),
        "h1": [value for level, value in page.headings if level == 1],
        "headings": [{"level": level, "text": value} for level, value in page.headings][:MAX_LIST],
        "canonical": canonical,
        "robots_meta": page.meta.get("robots"),
        "googlebot_meta": page.meta.get("googlebot"),
        "x_robots_tag": headers.get("x-robots-tag"),
        "hreflang": hreflang,
        "images_without_alt": unique(absolute(image.get("src", "")) for image in page.images
                                     if "alt" not in image)[:MAX_LIST],
        "images": {
            "total": len(page.images),
            "without_dimensions": sum(not (i.get("width") and i.get("height")) for i in page.images),
            "lazy": sum(i.get("loading") == "lazy" for i in page.images),
            "legacy_format": sum(bool(re.search(r"\.(jpe?g|png|gif)(\?|$)", i.get("src", ""), re.I))
                                 for i in page.images),
        },
        "js_only": js_only,
        "word_count": len(re.findall(r"\w+", text)),
        "text_sample": text[:800],
        "internal_links": unique(internal)[:MAX_LIST],
        "open_graph": {key: value for key, value in page.meta.items() if key.startswith("og:")},
        "viewport": page.meta.get("viewport"),
        "author": page.meta.get("author"),
        "dates": unique([page.meta[key] for key in ("article:published_time", "article:modified_time")
                         if key in page.meta] + page.times)[:10],
        "markdown_alternate": markdown,
        "mixed_content": mixed[:MAX_LIST],
        "contact": {
            "phones": unique(h[4:] for h in hrefs if h.lower().startswith("tel:"))[:10],
            "emails": unique(h[7:].split("?")[0] for h in hrefs if h.lower().startswith("mailto:"))[:10],
        },
        "agent_readiness": {
            "landmarks": sorted(page.landmarks),
            "unnamed_links": sum(not anchor["name"] for anchor in page.anchors),
            "unnamed_buttons": sum(not name for name in page.buttons),
            "unlabelled_fields": sum(not (f["labelled"] or f["id"] in page.label_targets)
                                     for f in page.fields),
        },
        "notes": [],
    }
    if js_only:
        result["notes"].append(
            "content invisible without JavaScript: do not judge headings, text, links or images")
        for key in ("h1", "headings", "images_without_alt", "internal_links", "images", "agent_readiness"):
            result[key] = None
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="URL or local HTML file")
    parser.add_argument("--as", dest="agent", choices=sorted(USER_AGENTS), default="browser")
    args = parser.parse_args(argv)
    return run_on_html(args.target, args.agent, audit_html)


if __name__ == "__main__":
    sys.exit(main())
