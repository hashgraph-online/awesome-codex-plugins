#!/usr/bin/env python3
"""Bing Webmaster Tools, JSON API (read only).

Needs BING_WEBMASTER_API_KEY.
"""
import argparse
import datetime
import re
import urllib.parse

import _monitor_common as common

API = "https://ssl.bing.com/webmaster/api.svc/json/"
METHODS = {
    "sites": "GetUserSites",
    "traffic": "GetRankAndTrafficStats",
    "queries": "GetQueryStats",
    "pages": "GetPageStats",
    "crawl": "GetCrawlStats",
    "sitemaps": "GetFeeds",
    "quota": "GetUrlSubmissionQuota",
}


def readable(value):
    """Replace the /Date(milliseconds-offset)/ format with YYYY-MM-DD and drop type tags."""
    if isinstance(value, dict):
        return {k: readable(v) for k, v in value.items() if k != "__type"}
    if isinstance(value, list):
        return [readable(v) for v in value]
    if isinstance(value, str):
        match = re.fullmatch(r"/Date\((-?\d+)([+-]\d{4})?\)/", value)
        if match:
            offset = match.group(2) or "+0000"
            minutes = int(offset[1:3]) * 60 + int(offset[3:])
            shift = datetime.timedelta(minutes=-minutes if offset[0] == "-" else minutes)
            epoch = datetime.datetime(1970, 1, 1)
            moment = epoch + datetime.timedelta(milliseconds=int(match.group(1))) + shift
            return moment.date().isoformat()
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=sorted(METHODS))
    parser.add_argument("--site", help="site address exactly as shown by the 'sites' command")
    args = parser.parse_args(argv)
    if args.command != "sites" and not args.site:
        parser.error("--site is required")
    key = common.require_env("BING_WEBMASTER_API_KEY", "bing-webmaster.md")
    parameters = {"apikey": key}
    if args.command != "sites":
        parameters["siteUrl"] = args.site
    url = API + METHODS[args.command] + "?" + urllib.parse.urlencode(parameters)
    try:
        response = common.request_json(url)
    except common.ApiError as error:
        raise common.ApiError(str(error).replace(key, "***"), error.status) from None
    common.emit(readable(response.get("d", response)))
    return 0


if __name__ == "__main__":
    common.run(main)
