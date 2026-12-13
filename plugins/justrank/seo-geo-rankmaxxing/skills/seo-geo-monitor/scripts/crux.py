#!/usr/bin/env python3
"""Chrome UX Report: field Core Web Vitals (75th percentile) and their history.

Needs CRUX_API_KEY.
"""
import argparse
import urllib.parse

import _monitor_common as common

API = "https://chromeuxreport.googleapis.com/v1/records:"
METRICS = {
    "largest_contentful_paint": "lcp_ms",
    "interaction_to_next_paint": "inp_ms",
    "cumulative_layout_shift": "cls",
}


def number(value):
    """CLS arrives as a string, gaps in history as null or "NaN"."""
    if value is None or value == "NaN":
        return None
    value = float(value)
    return int(value) if value.is_integer() and value > 1 else value


def date(parts):
    return "{year:04d}-{month:02d}-{day:02d}".format(**parts)


def parse_record(response):
    record = response["record"]
    result = {"found": True, "period_end": date(record["collectionPeriod"]["lastDate"])}
    for metric, field in METRICS.items():
        percentiles = record["metrics"].get(metric, {}).get("percentiles", {})
        result[field] = number(percentiles.get("p75"))
    return result


def parse_history(response):
    record = response["record"]
    rows = [{"period_end": date(p["lastDate"])} for p in record["collectionPeriods"]]
    for metric, field in METRICS.items():
        values = record["metrics"].get(metric, {}).get("percentilesTimeseries", {}).get("p75s", [])
        for index, row in enumerate(rows):
            row[field] = number(values[index]) if index < len(values) else None
    return {"found": True, "periods": rows}


def target(address):
    """A bare origin asks about the whole site, an address with a path about one page."""
    parts = urllib.parse.urlsplit(address)
    if parts.path in ("", "/") and not parts.query:
        return {"origin": f"{parts.scheme}://{parts.netloc}"}
    return {"url": address}


def query(address, key, form_factor=None, history=False, periods=None, origin=False):
    body = target(address)
    if origin:
        parts = urllib.parse.urlsplit(address)
        body = {"origin": f"{parts.scheme}://{parts.netloc}"}
    subject = dict(body)
    if form_factor:
        body["formFactor"] = form_factor
    if history and periods:
        body["collectionPeriodCount"] = periods
    method = "queryHistoryRecord" if history else "queryRecord"
    try:
        response = common.request_json(API + method + "?" + urllib.parse.urlencode({"key": key}), body)
    except common.ApiError as error:
        if error.status == 404:
            return {"found": False, **subject, "reason": "not enough real visits in the dataset"}
        raise
    parsed = parse_history(response) if history else parse_record(response)
    return {**subject, **parsed}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="page address, or https://example.com for the whole site")
    parser.add_argument("--form-factor", choices=["PHONE", "DESKTOP", "TABLET"])
    parser.add_argument("--origin", action="store_true", help="whole site even if the address has a path")
    parser.add_argument("--history", action="store_true", help="weekly series")
    parser.add_argument("--periods", type=int, choices=range(1, 41), metavar="1-40")
    args = parser.parse_args(argv)
    key = common.require_env("CRUX_API_KEY", "crux.md")
    common.emit(query(args.url, key, args.form_factor, args.history, args.periods, args.origin))
    return 0


if __name__ == "__main__":
    common.run(main)
