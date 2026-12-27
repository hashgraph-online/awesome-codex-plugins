#!/usr/bin/env python3
"""Google Search Console: performance, URL inspection and sitemaps (read only).

Needs GSC_ACCESS_TOKEN. Optional GSC_QUOTA_PROJECT (Google Cloud project id).
"""
import argparse
import datetime
import os
import urllib.parse

import _monitor_common as common

API = "https://www.googleapis.com/webmasters/v3"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
DATA_DELAY_DAYS = 3


def periods(days, end=None, today=None):
    """Return the (start, end) pair of the period and of the one right before it."""
    today = today or datetime.date.today()
    end = end or today - datetime.timedelta(days=DATA_DELAY_DAYS)
    start = end - datetime.timedelta(days=days - 1)
    previous_end = start - datetime.timedelta(days=1)
    previous_start = previous_end - datetime.timedelta(days=days - 1)
    return (start, end), (previous_start, previous_end)


def query_body(start, end, dimensions, limit, generative_ai=False):
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "rowLimit": limit}
    if dimensions:
        body["dimensions"] = dimensions
    if generative_ai:
        body["scope"] = "generativeAi"
    return body


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sites", help="list properties you can read")
    performance = commands.add_parser("performance", help="clicks, impressions, CTR, position")
    performance.add_argument("--site", required=True, help="https://example.com/ or sc-domain:example.com")
    performance.add_argument("--days", type=int, default=28)
    performance.add_argument("--end", type=datetime.date.fromisoformat)
    performance.add_argument("--dimensions", default="", help="comma separated: query,page,country,device,date")
    performance.add_argument("--limit", type=int, default=100)
    performance.add_argument("--compare", action="store_true", help="add the previous period")
    performance.add_argument("--generative-ai", action="store_true",
                             help="only generative AI features in Google Search")
    inspect = commands.add_parser("inspect", help="index status of one address")
    inspect.add_argument("url")
    inspect.add_argument("--site", required=True)
    sitemaps = commands.add_parser("sitemaps", help="submitted sitemaps and their errors")
    sitemaps.add_argument("--site", required=True)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    headers = {"Authorization": "Bearer " + common.require_env("GSC_ACCESS_TOKEN", "search-console.md")}
    project = os.environ.get("GSC_QUOTA_PROJECT", "").strip()
    if project:
        headers["x-goog-user-project"] = project

    if args.command == "sites":
        common.emit(common.request_json(f"{API}/sites", headers=headers))
    elif args.command == "inspect":
        body = {"inspectionUrl": args.url, "siteUrl": args.site}
        common.emit(common.request_json(INSPECT, body, headers))
    else:
        base = f"{API}/sites/{urllib.parse.quote(args.site, safe='')}"
        if args.command == "sitemaps":
            common.emit(common.request_json(f"{base}/sitemaps", headers=headers))
            return 0
        current, previous = periods(args.days, args.end)
        dimensions = [d for d in args.dimensions.split(",") if d]
        wanted = {"current": current, "previous": previous} if args.compare else {"current": current}
        result = {}
        for label, (start, end) in wanted.items():
            body = query_body(start, end, dimensions, args.limit, args.generative_ai)
            rows = common.request_json(f"{base}/searchAnalytics/query", body, headers).get("rows", [])
            result[label] = {"start": start.isoformat(), "end": end.isoformat(), "rows": rows}
        common.emit(result)
    return 0


if __name__ == "__main__":
    common.run(main)
