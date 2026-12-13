#!/usr/bin/env python3
"""Core Web Vitals from the free PageSpeed Insights API.

Works without a key, on a small shared quota. Set PAGESPEED_API_KEY for your own free quota.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

from _common import emit, normalise_url

API = "https://pagespeedonline.googleapis.com/pagespeedonline/v5/runPagespeed"


def summarise(payload):
    loading = payload.get("loadingExperience") or {}
    metrics = loading.get("metrics") or {}
    lighthouse = payload.get("lighthouseResult") or {}
    audits = lighthouse.get("audits") or {}
    score = ((lighthouse.get("categories") or {}).get("performance") or {}).get("score")

    def field(name):
        return (metrics.get(name) or {}).get("percentile")

    def lab(name):
        return (audits.get(name) or {}).get("numericValue")

    lcp, inp, cls = (field("LARGEST_CONTENTFUL_PAINT_MS"), field("INTERACTION_TO_NEXT_PAINT"),
                     field("CUMULATIVE_LAYOUT_SHIFT_SCORE"))
    field_data = lcp is not None
    scope = None
    if field_data:
        scope = "origin" if loading.get("origin_fallback") else "page"
        cls = None if cls is None else cls / 100
    else:
        lcp, inp, cls = lab("largest-contentful-paint"), None, lab("cumulative-layout-shift")
    return {
        "lcp_ms": None if lcp is None else round(lcp),
        "inp_ms": inp,
        "cls": None if cls is None else round(cls, 3),
        "field_data": field_data,
        "field_scope": scope,
        "performance_score": None if score is None else round(score * 100),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--strategy", choices=["mobile", "desktop"], default="mobile")
    args = parser.parse_args(argv)
    query = {"url": normalise_url(args.url), "strategy": args.strategy, "category": "performance"}
    if os.environ.get("PAGESPEED_API_KEY"):
        query["key"] = os.environ["PAGESPEED_API_KEY"]
    result = {"url": query["url"], "strategy": args.strategy}
    try:
        with urllib.request.urlopen(f"{API}?{urllib.parse.urlencode(query)}", timeout=120) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as error:
        hint = ("quota used up, retry later or set PAGESPEED_API_KEY" if error.code == 429
                else "PageSpeed Insights could not analyse the page")
        emit({**result, "error": f"HTTP {error.code}: {hint}"})
        return 1
    except (OSError, ValueError) as error:
        emit({**result, "error": str(error)})
        return 1
    emit({**result, **summarise(payload)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
