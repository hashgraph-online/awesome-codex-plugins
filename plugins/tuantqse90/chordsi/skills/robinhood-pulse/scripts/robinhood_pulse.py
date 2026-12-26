#!/usr/bin/env python3
"""Robinhood Chain Pulse (ChordSI): Robinhood Chain's day in one answer.

Volume, swaps and active wallets against the day before, the venue race over 30 days (Uniswap v4 against Uniswap v3 and the
rest: whose share is rising or falling), how much of the day Robinhood's stock tokens carried, the most traded tokens and the
biggest movers among them.

usage: robinhood_pulse.py [--movers N] [--listed-only]
  --movers       risers and fallers to list, each side (default 5, max 15)
  --listed-only  leave out tokens that are not on Chord's Robinhood Chain list (they have no symbol on the board)
"""
import io
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-pulse"

USAGE = "usage: robinhood_pulse.py [--movers N] [--listed-only]"
TOP_TOKENS = 8
BOARD_ROWS = 100  # movers are picked among the chain's most traded tokens, so a big move on dust volume does not lead
VENUE_ROWS = 8
OUTLIER_X = 4     # a whole day whose dollars are 4 times the window's median day or more is called out
FAMILIES = ("Uniswap v4", "Uniswap v3", "Others")
NAMES = {"uniswap_v4": "Uniswap v4", "uniswap_v3": "Uniswap v3", "ramses_v3": "Ramses v3", "sushiswap_v3": "SushiSwap v3",
         "atlantis": "Atlantis", "robinswap_v3": "RobinSwap v3"}
EXPLORER = "https://robinhoodchain.blockscout.com"


def soft(path, params=None):
    """A call whose failure leaves its block out instead of stopping the run. A payment stop (exit 4) still stops it."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, params, retries=0, timeout=25)
    except SystemExit as e:
        sys.stderr = old
        if e.code == 4:
            print(buf.getvalue(), file=sys.stderr, end="")
            sys.exit(4)
        return None
    finally:
        sys.stderr = old
    return d if isinstance(d, dict) and "__http_error__" not in d else None


def utc(t):
    """Unix seconds or ms as 'YYYY-MM-DD HH:MM:SS UTC'."""
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(t / 1000 if t > 1e11 else t))


def day_of(sec):
    return time.strftime("%Y-%m-%d", time.gmtime(sec))


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def price(v):
    """A price to 6 significant digits (meme prices are far below a cent)."""
    return float(f"{v:.6g}") if isinstance(v, (int, float)) else None


def pct_change(new, old):
    if not isinstance(new, (int, float)) or not isinstance(old, (int, float)) or old == 0:
        return None
    return round((new - old) / old * 100, 1)


def family(dex):
    if dex == "uniswap_v4":
        return "Uniswap v4"
    if dex == "uniswap_v3":
        return "Uniswap v3"
    return "Others"


def trend(before, after):
    """Share in percent before and after → rising / falling / flat. A move of 1 point, or of a quarter of a small share, counts."""
    if before is None or after is None:
        return None
    d = after - before
    rel = d / before if before > 0 else None
    if abs(d) >= 1 or (rel is not None and abs(rel) >= 0.25 and max(before, after) >= 0.1):
        return "rising" if d > 0 else "falling"
    return "flat"


def outliers(rows, key="volUsd"):
    """Whole days whose dollars are OUTLIER_X times the median day or more → [(day, usd, median)]."""
    vals = [r.get(key) or 0 for r in rows]
    if len(vals) < 7:
        return []
    med = statistics.median(vals)
    return [(r["day"], r.get(key) or 0, med) for r in rows if med > 0 and (r.get(key) or 0) >= OUTLIER_X * med]


def activity(ov):
    daily = sorted((d for d in ov.get("daily") or [] if isinstance(d.get("day"), (int, float))), key=lambda d: d["day"])
    today = (int((ov.get("updatedAt") or time.time() * 1000) / 1000) // 86400) * 86400
    whole = [d for d in daily if d["day"] < today]
    now_day = next((d for d in daily if d["day"] == today), None)
    last = ov.get("last24h") or {}

    def day_row(d):
        return {"day": day_of(d["day"]), "volumeUsd": num(d.get("volUsd"), 0), "swaps": d.get("swaps"), "wallets": d.get("wallets"),
                "tokensTraded": d.get("tokens"), "venues": d.get("venues")} if d else None

    out = {"last24h": {"volumeUsd": num(last.get("volUsd"), 0), "swaps": last.get("swaps"), "tokensTraded": last.get("tokens"),
                       "since": utc(last.get("sinceHour"))}}
    odd = {d for d, _, _ in outliers(whole)}
    if len(whole) >= 2:
        y, b = whole[-1], whole[-2]
        out["yesterday"] = day_row(y)
        out["dayBefore"] = day_row(b)
        out["yesterdayVsDayBeforePct"] = {k: pct_change(y.get(f), b.get(f)) for k, f in (("volume", "volUsd"), ("swaps", "swaps"), ("wallets", "wallets"))}
        week = whole[-8:-1]
        if len(week) == 7:
            avg = {f: sum(d.get(f) or 0 for d in week) / 7 for f in ("volUsd", "swaps", "wallets")}
            out["sevenDaysBeforeAvg"] = {"from": day_of(week[0]["day"]), "to": day_of(week[-1]["day"]), "volumeUsd": num(avg["volUsd"], 0),
                                         "swaps": round(avg["swaps"]), "wallets": round(avg["wallets"])}
            out["yesterdayVs7DayAvgPct"] = {k: pct_change(y.get(f), avg[f]) for k, f in (("volume", "volUsd"), ("swaps", "swaps"), ("wallets", "wallets"))}
            hit = [day_of(d["day"]) for d in week if d["day"] in odd]
            if hit:
                out["sevenDaysBeforeAvg"]["skewedBy"] = (f"{', '.join(hit)}: a day with {OUTLIER_X} times the dollars of a normal day or more "
                                                         "(see venueRace.outlierDays); the volume average and its change are skewed by it")
    if now_day:
        hours = (int(ov.get("updatedAt", 0) / 1000) - today) / 3600 if ov.get("updatedAt") else None
        out["todaySoFar"] = {"day": day_of(today), "hoursElapsed": num(hours, 1), "volumeUsd": num(now_day.get("volUsd"), 0),
                             "swaps": now_day.get("swaps"), "wallets": now_day.get("wallets"),
                             "walletsNote": "a floor: Robinhood Chain matches swaps to their wallets a few hours after they land, so "
                                            "today's wallet count fills in late"}
    return out, today


def venue_race(ven, ov, today):
    venues = ven.get("venues") or []
    per, trades, total = {}, {}, {}
    for v in venues:
        s = {x["day"]: x.get("volUsd") or 0 for x in v.get("series") or [] if isinstance(x.get("day"), (int, float))}
        per[v.get("dex")] = s
        trades[v.get("dex")] = {x["day"]: x.get("trades") or 0 for x in v.get("series") or [] if isinstance(x.get("day"), (int, float))}
        for d, usd in s.items():
            total[d] = total.get(d, 0) + usd
    days = sorted(d for d in total if d < today)  # whole UTC days only: today is still filling
    if len(days) < 14:
        return {"note": f"Only {len(days)} whole days of venue history came back; no trend computed."}
    first7, prev7, last7, yday = days[:7], days[-14:-7], days[-7:], days[-1]

    # A day whose dollars jump far above the rest while its trade count does not is most likely a few mispriced trades: it is
    # called out, and left out of the week shares so one bad print does not decide a trend.
    t_med = statistics.median([sum(t.get(x, 0) for t in trades.values()) for x in days])
    odd, skip = [], set()
    for d, usd, med in outliers([{"day": d, "volUsd": total[d]} for d in days]):
        lead = max(per, key=lambda k: per[k].get(d, 0))
        t_day = sum(t.get(d, 0) for t in trades.values())
        mispriced = t_day < 2 * t_med
        if mispriced:
            skip.add(d)
        window = "first7d" if d in first7 else "prior7d" if d in prev7 else "last7d" if d in last7 else None
        odd.append({"day": day_of(d), "volumeUsd": round(usd), "medianDayUsd": round(med), "timesMedian": round(usd / med, 1),
                    "mostlyOn": lead, "venueUsd": round(per[lead].get(d, 0)), "trades": t_day, "medianDayTrades": round(t_med),
                    "inWindow": window,
                    "read": (f"its trade count is normal while its dollars are not: most likely a few trades priced far too high. It is "
                             f"left out of the week shares and trends ({window or 'its window'} is read over its other days), but it is "
                             f"still inside volume30dUsd and share30dPct, which it skews toward {lead}." if mispriced else
                             "trades rose with the dollars: a real busy day, kept in every figure")})

    def share(vols, ds, keep=False):
        ds = [d for d in ds if keep or d not in skip]
        t = sum(total.get(d, 0) for d in ds)
        return round(sum(vols.get(d, 0) for d in ds) / t * 100, 2) if t else None

    fams = {}
    for dex, s in per.items():
        f = fams.setdefault(family(dex), {})
        for d, usd in s.items():
            f[d] = f.get(d, 0) + usd
    last24 = {v.get("dex"): v.get("sharePct") for v in ov.get("venues24h") or []}
    fam24 = {}
    for dex, sh in last24.items():
        fam24[family(dex)] = fam24.get(family(dex), 0) + (sh or 0)

    def row(vols, s24):
        a, p, l = share(vols, first7), share(vols, prev7), share(vols, last7)
        return {"last24hSharePct": num(s24), "yesterdaySharePct": share(vols, [yday], keep=True), "last7dSharePct": l, "prior7dSharePct": p,
                "first7dSharePct": a, "trendWeekOnWeek": trend(p, l), "trend30d": trend(a, l),
                "change30dPts": round(l - a, 2) if a is not None and l is not None else None}

    families = [{"family": f, **row(fams.get(f, {}), fam24.get(f))} for f in FAMILIES]
    top = sorted(venues, key=lambda v: -(v.get("volUsd") or 0))[:VENUE_ROWS]
    rows = []
    for v in top:
        dex = v.get("dex")
        r = {"dex": dex, "name": NAMES.get(dex), "family": family(dex), "volume30dUsd": num(v.get("volUsd"), 0), "trades30d": v.get("trades"),
             "share30dPct": num(v.get("sharePct")), **row(per.get(dex, {}), last24.get(dex))}
        rows.append({k: x for k, x in r.items() if x is not None})
    daily = [[day_of(d)] + [share(fams.get(f, {}), [d], keep=True) for f in FAMILIES] for d in days]

    out = {
        "window": {"from": day_of(days[0]), "to": day_of(days[-1]), "wholeDays": len(days), "first7d": [day_of(first7[0]), day_of(first7[-1])],
                   "prior7d": [day_of(prev7[0]), day_of(prev7[-1])], "last7d": [day_of(last7[0]), day_of(last7[-1])]},
        "volume30dUsd": num((ven.get("totals") or {}).get("volUsd"), 0), "trades30d": (ven.get("totals") or {}).get("trades"),
        "venuesSeen30d": len(venues), "families": families, "venues": rows,
        "familyDailySharePct": {"columns": ["day", *FAMILIES], "rows": daily},
    }
    if odd:
        out["outlierDays"] = odd
    return out


def token_row(t, chain_vol, stock_names):
    vol = t.get("volume24h") or 0
    buy, sell = t.get("buyVolume24h") or 0, t.get("sellVolume24h") or 0
    sc = t.get("screen") if isinstance(t.get("screen"), dict) else None
    a = (t.get("address") or "").lower()
    r = {"symbol": t.get("symbol") or (sc or {}).get("symbol"), "name": t.get("name"), "address": t.get("address"),
         "listed": t.get("listed"),
         "stock": f"Robinhood's stock token: {stock_names[a]}" if a in stock_names else None,
         "priceUsd": price(t.get("priceUsd")), "change24hPct": num(t.get("change24hPct")), "volume24hUsd": num(vol, 0),
         "shareOfChainPct": round(vol / chain_vol * 100, 2) if chain_vol else None,
         "buySharePct": round(buy / (buy + sell) * 100, 1) if buy + sell > 0 else None, "trades24h": t.get("trades24h"),
         "traders": t.get("traders")}
    if not t.get("listed"):
        r["unlisted"] = "not on Chord's Robinhood Chain list: the board has no symbol or name for it; name it by its address"
    if sc:
        r["screen"] = {"level": sc.get("level"), "why": sc.get("why")}
    return {k: v for k, v in r.items() if v is not None}


def stocks_block(st, chain_vol):
    rows = [s for s in st.get("stocks") or [] if isinstance(s.get("volume24h"), (int, float))]
    if not rows:
        return None
    vol = sum(s["volume24h"] for s in rows)
    traded = [s for s in rows if s["volume24h"] > 0]
    moved = [s for s in traded if isinstance(s.get("change24hPct"), (int, float)) and s["volume24h"] >= 10_000 and s.get("ranksByChange") is not False]

    def slim(s):
        return {"symbol": s.get("symbol"), "name": (s.get("name") or "").replace(" • Robinhood Token", "") or None, "address": s.get("address"),
                "priceUsd": price(s.get("priceUsd")), "change24hPct": num(s.get("change24hPct")), "volume24hUsd": num(s.get("volume24h"), 0)}
    return {
        "listed": len(rows), "tradedLast24h": len(traded), "volume24hUsd": round(vol),
        "shareOfChainPct": round(vol / chain_vol * 100, 1) if chain_vol else None,
        "mostTraded": [slim(s) for s in sorted(traded, key=lambda s: -s["volume24h"])[:3]],
        "biggestRise": slim(max(moved, key=lambda s: s["change24hPct"])) if moved else None,
        "biggestFall": slim(min(moved, key=lambda s: s["change24hPct"])) if moved else None,
        "meaning": "Robinhood's stock tokens (tokenized shares and ETFs) as Chord's /rh/stocks lists them; a rise or fall is the "
                   "token's own 24 h move on chain, among stock tokens with $10,000 or more traded",
    }


def main(argv):
    pos, opt = c.args_of(argv, flags=("listed-only",))
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 4663):
        c.die(USAGE + "   (this skill is Robinhood Chain only: no chain argument)")
    try:
        movers = int(opt.get("movers", 5))
    except ValueError:
        c.die("--movers must be a whole number")
    if not 1 <= movers <= 15:
        c.die("--movers must be 1 to 15")
    listed_only = bool(opt.get("listed-only"))

    ov = c.ok(c.api("/v1/rh/overview"), "Robinhood Chain overview")
    ven = c.ok(c.api("/v1/rh/venues", {"days": 30}), "Robinhood Chain venues")
    params = {"limit": BOARD_ROWS, "sort": "volume"}
    if not listed_only:
        params["includeUnlisted"] = 1
    board = c.ok(c.api("/v1/rh/tokens", params), "Robinhood Chain token board")
    st = soft("/v1/rh/stocks") or {}  # free; the stock block is left out when it does not answer
    stock_names = {(s.get("address") or "").lower(): (s.get("name") or s.get("symbol") or "").replace(" • Robinhood Token", "")
                   for s in st.get("stocks") or []}

    act, today = activity(ov)
    chain_vol = (ov.get("last24h") or {}).get("volUsd") or 0
    rows = board.get("tokens") or []
    # ranksByChange False = one of the last two days hardly traded: Chord ranks such a token nowhere by its change.
    moved = [t for t in rows if isinstance(t.get("change24hPct"), (int, float)) and t["change24hPct"] != 0 and t.get("ranksByChange") is not False]
    floor = min((t.get("volume24h") or 0 for t in rows), default=0)
    new = sum(1 for t in rows if t.get("change24hPct") is None)
    notes = []
    if (ov.get("coverage") or {}).get("stale"):
        notes.append("Chord's Robinhood Chain rollup reports itself behind right now: the latest figures may be missing the last minutes.")
    notes.append("Totals count every swap Chord indexed on Robinhood Chain: there is no minimum trade size on this chain.")
    notes.append("dex is Chord's venue id. Uniswap v4 and Uniswap v3 are the chain's two big venue families; the rest are counted as Others.")
    if new:
        notes.append(f"{new} of the {len(rows)} most traded tokens have no 24 h change (no price 24 hours ago, usually a launch of the "
                     "last day): they can never show up as movers. topTokens shows them by volume.")
    if not listed_only:
        notes.append("Tokens not on Chord's Robinhood Chain list are included (most memes are not on it); the board names them only by "
                     "address. Pass --listed-only to leave them out.")
    notes.append("Symbols collide on Robinhood Chain (two different QI and two different NVDA on 03/12): always give the address, and "
                 "say whether a token is Robinhood's stock token (`stock`) or only uses the ticker.")
    c.out({
        "chain": "Robinhood Chain", "chainId": 4663, "asOf": utc(ov.get("updatedAt")),
        "activity": act,
        "venueRace": venue_race(ven, ov, today),
        "stockTokens": stocks_block(st, chain_vol),
        "topTokens": [token_row(t, chain_vol, stock_names) for t in rows[:TOP_TOKENS]],
        "movers": {
            "among": f"the {len(rows)} most traded tokens of the last 24 hours (each ${floor:,.0f} or more)"
                     + (", listed tokens only" if listed_only else ""),
            "risers": [token_row(t, chain_vol, stock_names) for t in sorted((t for t in moved if t["change24hPct"] > 0), key=lambda t: -t["change24hPct"])[:movers]],
            "fallers": [token_row(t, chain_vol, stock_names) for t in sorted((t for t in moved if t["change24hPct"] < 0), key=lambda t: t["change24hPct"])[:movers]],
        },
        "screenedOut": (board.get("screened") or {}).get("tokens"),
        "explorer": EXPLORER,
        "billableCalls": 3,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
