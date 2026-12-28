#!/usr/bin/env python3
"""Look up SP-API report types and prepare draft request bodies.

Standard library only. Reads ../references/report_types.json.

  report_request.py search sales traffic          # find report types by words
  report_request.py show GET_SALES_AND_TRAFFIC_REPORT
  report_request.py build GET_BRAND_ANALYTICS_SEARCH_QUERY_PERFORMANCE_REPORT \
      --marketplace ATVPDKIKX0DER --start 2026-12-06 --end 2026-12-12 \
      --option reportPeriod=WEEK --asins B012345678,B012345679   # batches the ASIN option
  report_request.py period WEEK --last-complete --today 2026-12-19

build prints JSON: {"bodies": [...], "errors": [...], "warnings": [...], "route": "..."}.
Exit code 2 when there are errors. It never calls Amazon.
"""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CATALOG = Path(__file__).resolve().parent.parent / "references" / "report_types.json"
SCHEDULES = "PT5M PT15M PT30M PT1H PT2H PT4H PT8H PT12H P1D P2D P3D PT84H P7D P14D P15D P18D P30D P1M".split()
PERIOD_OPTIONS = ("reportPeriod", "aggregatedByTimePeriod")
PERIOD_ALIASES = {"MONTHLY": "MONTH", "WEEKLY": "WEEK", "DAILY": "DAY"}


def load() -> dict:
    return json.loads(CATALOG.read_text(encoding="utf-8"))["report_types"]


def parse_day(value: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Use YYYY-MM-DD for UTC days. Build exact timestamps separately.")
    return date.fromisoformat(value)


def period_bounds(period: str, day: date) -> tuple[date, date]:
    """First and last day of the period containing `day`."""
    p = PERIOD_ALIASES.get(period, period)
    if p == "DAY":
        return day, day
    if p == "WEEK":  # Amazon weeks run Sunday to Saturday
        start = day - timedelta(days=(day.weekday() + 1) % 7)
        return start, start + timedelta(days=6)
    if p == "MONTH":
        return day.replace(day=1), day.replace(day=calendar.monthrange(day.year, day.month)[1])
    if p == "QUARTER":
        q0 = 3 * ((day.month - 1) // 3) + 1
        end_m = q0 + 2
        return date(day.year, q0, 1), date(day.year, end_m, calendar.monthrange(day.year, end_m)[1])
    if p == "YEAR":
        return date(day.year, 1, 1), date(day.year, 12, 31)
    raise ValueError(f"unknown period {period}")


def last_complete(period: str, today: date) -> tuple[date, date]:
    start, _ = period_bounds(period, today)
    return period_bounds(period, start - timedelta(days=1))


def offset(day: date, duration: str, direction: int = 1) -> date:
    """Use calendar boundaries for monthly, quarterly and annual limits."""
    match = re.fullmatch(r"(one|[0-9]+) (day|week|month|quarter|year)s?", duration)
    if not match:
        raise ValueError(f"Check duration manually: {duration}")
    number, unit = match.groups()
    n = direction * (1 if number == "one" else int(number))
    if unit in ("day", "week"):
        return day + timedelta(days=n * (7 if unit == "week" else 1))
    months = n * {"month": 1, "quarter": 3, "year": 12}[unit]
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def span_limit(d: dict) -> str | None:
    limit = d.get("max_span") or d.get("span")
    return None if limit in ("multiple", "single") else limit


def count_periods(period: str, start: date, end: date) -> int:
    n, cur = 0, start
    while cur <= end:
        n += 1
        cur = period_bounds(period, cur)[1] + timedelta(days=1)
    return n


def batch_asins(asins: list[str], limit: int) -> list[str]:
    groups, cur = [], []
    for a in asins:
        if cur and len(" ".join(cur + [a])) > limit:
            groups.append(" ".join(cur))
            cur = []
        cur.append(a)
    if cur:
        groups.append(" ".join(cur))
    return groups


def build(rt: str, entry: dict, args) -> dict:
    errors, warnings = [], []
    req = entry["request"]
    route = "createReport"
    if req == "auto":
        route = "getReports"
        errors.append(
            "Amazon generates this report automatically. Find it with getReports (reportTypes filter); do not call createReport."
        )
    elif req == "seller_central":
        route = "getReports"
        errors.append(
            "The seller must generate this in Seller Central first; then find it with getReports."
        )
    elif req == "scheduled" and not args.schedule:
        route = "getReports"
        errors.append(
            "Schedule-only report type: use createReportSchedule (a write; confirm with the user), then find runs with getReports."
        )
    elif req == "requested" and args.schedule:
        errors.append("This report type cannot be scheduled.")
    elif req == "unknown":
        errors.append("Verify delivery mode with Amazon before requesting this type.")
    if args.schedule is not None:
        if req in ("scheduled", "both"):
            route = "createReportSchedule"
        if args.schedule not in SCHEDULES:
            errors.append("Unsupported schedule period")
        if args.start or args.end or args.split:
            errors.append("Schedules do not accept report date windows")
        warnings.append(
            "Preview only. Inspect existing schedules and confirm changes before submitting."
        )
    if args.account and entry["availability"] not in ("both", args.account):
        errors.append("Account type does not match this report")

    if entry["status"] in ("deprecated", "legacy"):
        errors.append(f"Report type is {entry['status']}. " + " ".join(entry["notes"]))
    if entry["availability"] == "vendor":
        warnings.append("Vendor-only report type; a seller identity will be refused.")
    if entry["availability"] == "seller":
        warnings.append("Seller-only report type; a vendor identity will be refused.")
    if entry.get("marketplaces"):
        warnings.append("Only available in: " + ", ".join(entry["marketplaces"]))
    if entry["restricted"]:
        warnings.append(
            "Restricted report: getReportDocument needs a Restricted Data Token for this document's path, and the file holds customer PII."
        )
    if entry["roles"]:
        warnings.append("Needs one of these roles: " + ", ".join(entry["roles"]))

    # options
    opts: dict[str, str] = {}
    for item in args.option or []:
        if "=" not in item:
            errors.append(f"--option {item!r} must be name=value")
            continue
        k, v = item.split("=", 1)
        if k in opts or not v.strip():
            errors.append(f"Duplicate or empty option: {k}")
        opts[k] = v
    spec = entry["options"]
    for k in opts:
        if k not in spec:
            errors.append(
                f"Unknown reportOption {k!r} for {rt}. Known: {', '.join(spec) or 'none'}"
            )
    for k, s in spec.items():
        required = s.get("required")
        if required is True and k not in opts and not (k in ("asin", "asins") and args.asins):
            errors.append(
                f"Missing required reportOption {k}"
                + (f" ({'/'.join(s['values'])})" if s.get("values") else "")
            )
        if isinstance(required, str):
            if not args.account:
                errors.append("Choose --account seller or vendor for conditional options")
            elif (args.account == required) != (k in opts):
                errors.append(f"{k} is required only for {required} accounts")
        if k in opts and s.get("type") == "boolean" and opts[k] not in ("true", "false"):
            errors.append(f"{k} must be true or false")
        if k in opts and s.get("type") == "datetime":
            value = datetime.fromisoformat(opts[k].replace("Z", "+00:00"))
            if value.tzinfo is None:
                errors.append(f"{k} requires an ISO timestamp with timezone")
        if k in opts and s.get("type") == "asin_list":
            if args.asins or not re.fullmatch(r"[A-Z0-9]{10}( [A-Z0-9]{10})*", opts[k]):
                errors.append("Provide ASINs once, as space-separated ten-character identifiers")
        if k in opts and s.get("values") and opts[k] not in s["values"]:
            errors.append(f"{k}={opts[k]!r} not in {s['values']}")
    if opts.get("MarketplaceId", args.marketplace) != args.marketplace:
        errors.append("MarketplaceId option conflicts with --marketplace")
    for prefix in ("promotionStartDate", "couponStartDate", "campaignStartDate"):
        lower, upper = opts.get(prefix + "From"), opts.get(prefix + "To")
        if lower and upper and not errors:
            if datetime.fromisoformat(lower.replace("Z", "+00:00")) > datetime.fromisoformat(
                upper.replace("Z", "+00:00")
            ):
                errors.append(f"{prefix} range is reversed")
    if "orderIds" in opts and "shipmentIds" in opts:
        errors.append("orderIds and shipmentIds are mutually exclusive")
    for k, v in opts.items():
        lim = spec.get(k, {}).get("max_chars")
        if lim and len(v) > lim:
            errors.append(f"{k} is {len(v)} characters; limit {lim}")

    # dates
    d = entry["dates"]
    today = parse_day(args.today) if args.today else datetime.now(timezone.utc).date()
    start = parse_day(args.start) if args.start else None
    end = parse_day(args.end) if args.end else None
    if start and end and start > end:
        errors.append("start is after end")
    if (start and start > today) or (end and end > today):
        errors.append("Dates must be at or before now")
    period_key = d.get("period_option") or next((p for p in PERIOD_OPTIONS if p in spec), None)
    period = opts.get(period_key, spec[period_key].get("default")) if period_key else None
    if d.get("period_aligned"):
        if not (start and end):
            errors.append("This report needs dataStartTime and dataEndTime aligned to the period")
        elif period:
            ps, _ = period_bounds(period, start)
            _, pe = period_bounds(period, end)
            if ps != start or pe != end:
                errors.append(
                    f"Dates must align to {PERIOD_ALIASES.get(period, period)} boundaries: start {ps}, end {pe}"
                    + (
                        " (weeks run Sunday-Saturday)"
                        if PERIOD_ALIASES.get(period, period) == "WEEK"
                        else ""
                    )
                )
            n = count_periods(PERIOD_ALIASES.get(period, period), start, end)
            if d.get("span") == "single" and n > 1:
                errors.append(
                    f"This report covers one {period} per request; you asked for {n}. Make one request per period."
                )
            mp = (d.get("max_periods") or {}).get(PERIOD_ALIASES.get(period, period))
            if mp and n > mp:
                errors.append(f"At most {mp} {period} periods per request; asked for {n}")
    limit = span_limit(d)
    # Amazon treats an omitted dataEndTime as now, so check the window it will really use.
    if start and limit and (end or today) >= offset(start, limit):
        errors.append(f"Window exceeds {limit}")
    lb = d.get("lookback")
    if isinstance(lb, dict):
        lb = lb.get(period)
    if start and lb and start < offset(today, lb, -1):
        errors.append(f"Start date is older than the {lb} lookback")
    if rt == "GET_FBA_ESTIMATED_FBA_FEES_TXT_DATA":
        if start is None or (today - start).days < 3 or end not in (None, today):
            errors.append("Fee preview needs a start at least 72 hours ago and an end of now")
    for rule in ("start_rule", "end_rule", "note", "window", "expands"):
        if d.get(rule):
            warnings.append(f"Date rule: {d[rule]}")
    if rt == "GET_VAT_TRANSACTION_DATA" and end and (today - end).days < 3:
        errors.append("dataEndTime must be at least 3 days before the request date")

    for n in entry["notes"]:
        if not n.startswith("Report type is"):
            warnings.append(n)

    # bodies
    base = {"reportType": rt, "marketplaceIds": [args.marketplace] if args.marketplace else []}
    if not args.marketplace:
        errors.append("--marketplace is required")
    elif not re.fullmatch(r"[A-Z0-9]{10,20}", args.marketplace):
        errors.append("--marketplace takes one marketplace ID. Build one request per store.")
    if start:
        base["dataStartTime"] = f"{start.isoformat()}T00:00:00Z"
    if end and end < today:
        base["dataEndTime"] = f"{end.isoformat()}T23:59:59Z"
    if end == today:
        warnings.append("Today is partial. Omitted dataEndTime so Amazon defaults to now.")
    if args.schedule:
        base["period"] = args.schedule
        base.pop("dataStartTime", None)
        base.pop("dataEndTime", None)
    bodies = []
    asin_key = next((k for k in ("asin", "asins") if k in spec), None)
    if args.asins is not None and not args.asins.strip():
        errors.append("An explicit ASIN list cannot be empty")
    if args.asins and not asin_key:
        errors.append("This report type takes no ASIN list")
    if args.asins and asin_key:
        asins = [a.strip() for a in re.split(r"[,\s]+", args.asins) if a.strip()]
        asins = list(dict.fromkeys(asins))
        if not asins or any(not re.fullmatch(r"[A-Z0-9]{10}", a) for a in asins):
            errors.append("Supply one or more ten-character ASINs")
        # Conservative local packing for catalog searches, mandatory limit for SQP.
        limit = spec[asin_key].get("max_chars", 200)
        for g in batch_asins(asins, limit):
            bodies.append({**base, "reportOptions": {**opts, asin_key: g}})
        warnings.append(
            f"{len(asins)} ASINs packed into {len(bodies)} request(s) of up to {limit} characters"
        )
    else:
        bodies.append({**base, **({"reportOptions": opts} if opts else {})})
    return {
        "reportType": rt,
        "route": route,
        "bodies": bodies if not errors else [],
        "errors": errors,
        "warnings": warnings,
    }


def split_windows(
    entry: dict, start: date, end: date, period: str | None
) -> list[tuple[date, date]]:
    """Partition complete periods or bounded day windows before validating each."""
    if end < start:
        raise ValueError("Start is after end")
    d = entry["dates"]
    limit = span_limit(d)
    cap = 1 if d.get("span") == "single" else d.get("max_periods", {}).get(period)
    if not (cap and period) and not limit:
        return [(start, end)]
    out, cur = [], start
    while cur <= end:
        if cap and period:
            stop = cur
            for _ in range(cap):
                stop = period_bounds(period, stop)[1] + timedelta(days=1)
        else:
            stop = offset(cur, limit)
        out.append((cur, min(end, stop - timedelta(days=1))))
        cur = stop
    return out


def build_split(rt: str, entry: dict, args) -> dict:
    opts = dict(o.split("=", 1) for o in (args.option or []) if "=" in o)
    period_key = entry["dates"].get("period_option") or next(
        (p for p in PERIOD_OPTIONS if p in entry["options"]), None
    )
    windows = split_windows(
        entry,
        parse_day(args.start),
        parse_day(args.end),
        opts.get(period_key) if period_key else None,
    )
    merged = {
        "reportType": rt,
        "route": None,
        "windows": [],
        "bodies": [],
        "errors": [],
        "warnings": [],
    }
    for s, e in windows:
        sub = argparse.Namespace(**{**vars(args), "start": s.isoformat(), "end": e.isoformat()})
        r = build(rt, entry, sub)
        merged["route"] = r["route"]
        merged["windows"].append([s.isoformat(), e.isoformat()])
        merged["bodies"] += r["bodies"]
        merged["errors"] += [f"{s}..{e}: {x}" for x in r["errors"]]
        merged["warnings"] = sorted(set(merged["warnings"]) | set(r["warnings"]))
    if merged["errors"]:
        merged["bodies"] = []
    merged["warnings"].append(
        f"Split into {len(windows)} window(s); combine the files and de-duplicate rows that span a boundary"
    )
    return merged


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("words", nargs="+")
    sh = sub.add_parser("show")
    sh.add_argument("report_type")
    b = sub.add_parser("build")
    b.add_argument("report_type")
    b.add_argument("--account", choices=["seller", "vendor"])
    b.add_argument("--marketplace")
    b.add_argument("--start")
    b.add_argument("--end")
    b.add_argument("--option", action="append", help="name=value, repeatable")
    b.add_argument("--asins", help="comma- or space-separated ASINs to batch into the ASIN option")
    b.add_argument("--schedule", help="ISO 8601 period for createReportSchedule, e.g. P1D")
    b.add_argument("--today", help="override today's date (YYYY-MM-DD) for checks")
    b.add_argument(
        "--split",
        action="store_true",
        help="cut a long window into the windows or periods this type allows",
    )
    p = sub.add_parser("period")
    p.add_argument("period")
    p.add_argument("--date")
    p.add_argument("--last-complete", action="store_true")
    p.add_argument("--today")
    args = ap.parse_args()

    cat = load()
    if args.cmd == "search":
        words = [w.lower() for w in args.words]
        hits = [
            (k, v)
            for k, v in cat.items()
            if all(
                w
                in (k + " " + v["title"] + " " + v["category"] + " " + " ".join(v["notes"])).lower()
                for w in words
            )
        ]
        for k, v in hits:
            print(
                f"{k}\t{v['category']}\t{v['title']}\t{v['availability']}\t{v['request']}\t{v['format']}"
            )
        if not hits:
            print(
                "no match; try fewer words or a category: "
                + ", ".join(sorted({v["category"] for v in cat.values()}))
            )
        return 0
    if args.cmd == "period":
        today = parse_day(args.today) if args.today else datetime.now(timezone.utc).date()
        s_, e_ = (
            last_complete(args.period, today)
            if args.last_complete
            else period_bounds(args.period, parse_day(args.date) if args.date else today)
        )
        print(json.dumps({"period": args.period, "start": s_.isoformat(), "end": e_.isoformat()}))
        return 0
    rt = args.report_type
    if rt not in cat:
        close = [k for k in cat if rt.upper().replace("-", "_") in k]
        print(json.dumps({"error": f"Unknown report type {rt}", "did_you_mean": close[:5]}))
        return 2
    if args.cmd == "show":
        print(json.dumps({rt: cat[rt]}, indent=1))
        return 0
    if args.split and not (args.start and args.end):
        raise ValueError("--split requires both --start and --end")
    if args.split:
        result = build_split(rt, cat[rt], args)
    else:
        result = build(rt, cat[rt], args)
    print(json.dumps(result, indent=1))
    return 2 if result["errors"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OverflowError) as exc:
        print(json.dumps({"errors": [str(exc)], "bodies": []}))
        sys.exit(2)
