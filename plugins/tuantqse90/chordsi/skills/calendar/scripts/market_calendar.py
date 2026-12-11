#!/usr/bin/env python3
"""Market Calendar (ChordSI): earnings, Fed decisions, data releases and market days off ahead.

usage: market_calendar.py [--days N] [--kind macro,fomc,hours,earnings] [--symbol T] [--tradable] [--limit N]
                          [--impact high|medium|all] [--currency USD]
  --days      1 to 31 days from today, New York time (default 7)
  --kind      keep only these kinds (comma list)
  --symbol    keep only earnings of these tickers (comma list), plus every non-earnings event
  --tradable  keep only earnings of companies Chord has a stock token for (Robinhood Chain)
  --limit     at most this many earnings rows (default 40); macro, Fed and market-hours rows are always kept
  --impact    also read the full economic-release list at this impact (one more call)
  --currency  with --impact: only releases of this currency (USD, EUR, ...)
"""
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "calendar"

KINDS = ("macro", "fomc", "hours", "earnings")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000)) if isinstance(ms, (int, float)) and ms > 0 else None


def weekday(date):
    try:
        return WEEKDAYS[datetime.date.fromisoformat(date).weekday()]
    except (TypeError, ValueError):
        return None


def add_days(date, n):
    return (datetime.date.fromisoformat(date) + datetime.timedelta(days=n)).isoformat()


def row(e, now_ms):
    k = e.get("kind")
    r = {"kind": k, "title": e.get("title")}
    if not e.get("allDay"):
        r["timeUtc"] = iso(e.get("ts"))
    if isinstance(e.get("ts"), (int, float)) and e["ts"] < now_ms and k != "hours":
        r["past"] = True
    if k == "macro":
        r.update({"currency": e.get("currency"), "impact": e.get("impact"), "forecast": e.get("forecast"), "previous": e.get("previous")})
    elif k == "fomc":
        r.update({"impact": e.get("impact")})
    elif k == "hours":
        r.update({"holiday": e.get("detail")})
    elif k == "earnings":
        r.update({"symbol": e.get("symbol"), "company": e.get("detail"), "when": e.get("when"), "epsForecast": e.get("forecast"),
                  "onChord": {"chain": "Robinhood Chain", "address": e.get("address")} if e.get("address") else None})
    return r


def main(argv):
    pos, opt = c.args_of(argv, flags=("tradable",))
    if pos:
        c.die("usage: market_calendar.py [--days N] [--kind macro,fomc,hours,earnings] [--symbol T] [--tradable] [--limit N] [--impact high|medium|all] [--currency USD]")
    try:
        days = int(opt.get("days", 7))
        limit = max(1, min(400, int(opt.get("limit", 40))))
    except ValueError:
        c.die("--days and --limit must be whole numbers")
    if not 1 <= days <= 31:
        c.die("--days must be 1 to 31")
    kinds = set(KINDS)
    if opt.get("kind"):
        kinds = {k.strip().lower() for k in str(opt["kind"]).split(",") if k.strip()}
        bad = kinds - set(KINDS)
        if bad:
            c.die(f"unknown kind {', '.join(sorted(bad))}. Use: {', '.join(KINDS)}")
    symbols = {s.strip().upper().lstrip("$") for s in str(opt.get("symbol", "")).split(",") if s.strip()}
    impact = str(opt["impact"]).lower() if opt.get("impact") else None
    if impact and impact not in ("high", "medium", "all"):
        c.die("--impact must be high, medium or all")
    currency = str(opt["currency"]).upper() if opt.get("currency") else None

    # The route serves 7 to 31 days; a shorter span is cut here.
    d = c.ok(c.api("/v1/explore/calendar", {"days": max(7, days)}), "market calendar")
    start = d.get("from")
    end = add_days(start, days - 1) if start else d.get("to")
    events = [e for e in (d.get("events") or []) if e.get("kind") in kinds and (not end or (e.get("date") or "") <= end)]
    if currency:
        events = [e for e in events if e.get("kind") != "macro" or e.get("currency") == currency]
    if symbols:
        events = [e for e in events if e.get("kind") != "earnings" or (e.get("symbol") or "").upper() in symbols]
    if opt.get("tradable"):
        events = [e for e in events if e.get("kind") != "earnings" or e.get("address")]
    earnings = [e for e in events if e.get("kind") == "earnings"]
    cut = max(0, len(earnings) - limit)
    if cut:
        keep = {id(e) for e in earnings[:limit]}
        events = [e for e in events if e.get("kind") != "earnings" or id(e) in keep]

    now_ms = time.time() * 1000
    by_day = {}
    for e in events:
        by_day.setdefault(e.get("date"), []).append(row(e, now_ms))
    counts = {k: sum(1 for e in events if e.get("kind") == k) for k in sorted(kinds)}
    res = {
        "from": start, "to": end, "dates": "New York calendar days (YYYY-MM-DD); timeUtc is UTC", "asOf": iso(d.get("updatedAt")),
        "counts": counts, "days": [{"date": day, "weekday": weekday(day), "events": rows} for day, rows in sorted(by_day.items())],
    }
    if cut:
        res["earningsLeftOut"] = cut
        res["note"] = f"{cut} more earnings rows; narrow with --symbol or --tradable, or raise --limit."

    if impact:
        r = c.ok(c.api("/v1/news/calendar", {"days": min(days, 14), "impact": impact, "currency": currency}), "economic releases")
        res["releases"] = {
            "source": r.get("source"), "impact": impact, "currency": currency, "asOf": iso(r.get("updatedAt")),
            "events": [{"timeUtc": iso(x.get("ts")), "title": x.get("title"), "currency": x.get("currency"), "impact": x.get("impact"),
                        "forecast": x.get("forecast"), "previous": x.get("previous")} for x in (r.get("events") or [])],
        }
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
