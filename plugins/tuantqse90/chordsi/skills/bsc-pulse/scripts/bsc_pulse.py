#!/usr/bin/env python3
"""BSC Pulse (ChordSI): BNB Chain's day in one answer.

Volume, swaps and active wallets against the day before, the venue race over 30 days (PancakeSwap v3, Infinity and v2
against Uniswap and the rest: whose share is rising or falling), the most traded tokens, the biggest movers among them,
and the largest of the newest prints.

usage: bsc_pulse.py [--movers N] [--prints N]
  --movers  risers and fallers to list, each side (default 5, max 15)
  --prints  largest recent prints to list (default 5, max 20)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "bsc-pulse"

USAGE = "usage: bsc_pulse.py [--movers N] [--prints N]"
CHAIN = "bnb"  # chain id 56, fixed: this skill is BNB Chain only
TOP_TOKENS = 8
BOARD_ROWS = 100  # movers are picked among the chain's most traded tokens, so a big move on dust volume does not lead
VENUE_ROWS = 8
NAMES = {
    "pancake_v3": "PancakeSwap v3", "pancake_infinity_cl": "PancakeSwap Infinity (concentrated)",
    "pancake_infinity_bin": "PancakeSwap Infinity (bins)", "pancake_v2": "PancakeSwap v2", "pancake_v1": "PancakeSwap v1",
    "uniswap_v4": "Uniswap v4", "uniswap_v3": "Uniswap v3", "uniswap_v2": "Uniswap v2",
    "flap": "Flap (a launchpad bonding curve)", "thena_v3": "Thena v3", "thena_fusion": "Thena Fusion",
}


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
    if dex.startswith("pancake_"):
        return "PancakeSwap"
    if dex.startswith("uniswap_"):
        return "Uniswap"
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


def activity(ov):
    daily = sorted((d for d in ov.get("daily") or [] if isinstance(d.get("day"), (int, float))), key=lambda d: d["day"])
    today = (ov.get("wallets") or {}).get("day") or (int(ov.get("updatedAt", time.time() * 1000) / 1000) // 86400) * 86400
    whole = [d for d in daily if d["day"] < today]
    now_day = next((d for d in daily if d["day"] == today), None)
    last = ov.get("last24h") or {}

    def day_row(d):
        return {"day": day_of(d["day"]), "volumeUsd": num(d.get("volUsd"), 0), "swaps": d.get("swaps"), "wallets": d.get("wallets"),
                "tokensTraded": d.get("tokens")} if d else None

    out = {"last24h": {"volumeUsd": num(last.get("volUsd"), 0), "swaps": last.get("swaps"), "tokensTraded": last.get("tokens"),
                       "venues": last.get("venues")}}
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
    if now_day:
        hours = (int(ov.get("updatedAt", 0) / 1000) - today) / 3600 if ov.get("updatedAt") else None
        out["todaySoFar"] = {"day": day_of(today), "hoursElapsed": num(hours, 1), "volumeUsd": num(now_day.get("volUsd"), 0),
                             "swaps": now_day.get("swaps"), "wallets": now_day.get("wallets")}
    return out, today


def venue_race(ven, ov, today):
    venues = ven.get("venues") or []
    per = {}
    total = {}
    for v in venues:
        s = {x["day"]: x.get("volUsd") or 0 for x in v.get("series") or [] if isinstance(x.get("day"), (int, float))}
        per[v.get("dex")] = s
        for d, usd in s.items():
            total[d] = total.get(d, 0) + usd
    days = sorted(d for d in total if d < today)  # whole UTC days only: today is still filling
    if len(days) < 14:
        return {"note": f"Only {len(days)} whole days of venue history came back; no trend computed."}
    first7, prev7, last7, yday = days[:7], days[-14:-7], days[-7:], days[-1]

    def share(vols, ds):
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

    def row(name, vols, s24):
        a, p, l = share(vols, first7), share(vols, prev7), share(vols, last7)
        return {"last24hSharePct": num(s24), "yesterdaySharePct": share(vols, [yday]), "last7dSharePct": l, "prior7dSharePct": p,
                "first7dSharePct": a, "trendWeekOnWeek": trend(p, l), "trend30d": trend(a, l),
                "change30dPts": round(l - a, 2) if a is not None and l is not None else None}

    families = [{"family": f, **row(f, fams.get(f, {}), fam24.get(f))} for f in ("PancakeSwap", "Uniswap", "Others")]
    top = sorted(venues, key=lambda v: -(v.get("volUsd") or 0))[:VENUE_ROWS]
    rows = []
    for v in top:
        dex = v.get("dex")
        r = {"dex": dex, "name": NAMES.get(dex), "family": family(dex), "volume30dUsd": num(v.get("volUsd"), 0), "trades30d": v.get("trades"),
             "share30dPct": num(v.get("sharePct")), **row(dex, per.get(dex, {}), last24.get(dex))}
        rows.append({k: x for k, x in r.items() if x is not None})
    daily = [[day_of(d)] + [share(fams.get(f, {}), [d]) for f in ("PancakeSwap", "Uniswap", "Others")] for d in days]
    return {
        "window": {"from": day_of(days[0]), "to": day_of(days[-1]), "wholeDays": len(days), "first7d": [day_of(first7[0]), day_of(first7[-1])],
                   "prior7d": [day_of(prev7[0]), day_of(prev7[-1])], "last7d": [day_of(last7[0]), day_of(last7[-1])]},
        "volume30dUsd": num((ven.get("totals") or {}).get("volUsd"), 0), "trades30d": (ven.get("totals") or {}).get("trades"),
        "venuesSeen30d": len(venues), "families": families, "venues": rows,
        "familyDailySharePct": {"columns": ["day", "PancakeSwap", "Uniswap", "Others"], "rows": daily},
    }


def token_row(t, chain_vol):
    vol = t.get("volume24h") or 0
    buy, sell = t.get("buyVolume24h") or 0, t.get("sellVolume24h") or 0
    r = {"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "priceUsd": price(t.get("priceUsd")),
         "change24hPct": num(t.get("change24hPct")), "volume24hUsd": num(vol, 0),
         "shareOfChainPct": round(vol / chain_vol * 100, 2) if chain_vol else None,
         "buySharePct": round(buy / (buy + sell) * 100, 1) if buy + sell > 0 else None, "trades24h": t.get("trades24h"),
         "dominantDex": t.get("dominantDex")}
    if isinstance(t.get("screen"), dict):
        r["screen"] = {"level": t["screen"].get("level"), "why": t["screen"].get("why")}
    return {k: v for k, v in r.items() if v is not None}


def prints_block(pr, n):
    rows = [p for p in pr.get("prints") or [] if isinstance(p.get("usd"), (int, float))]
    ts = [p["ts"] for p in rows if isinstance(p.get("ts"), (int, float))]
    span = (max(ts) - min(ts)) / (1000 if max(ts) > 1e11 else 1) if ts else None
    top = sorted(rows, key=lambda p: -p["usd"])[:n]
    return {
        "printsRead": len(rows), "newest": utc(max(ts)) if ts else None, "oldest": utc(min(ts)) if ts else None,
        "secondsCovered": round(span) if span is not None else None,
        "largest": [{"time": utc(p.get("ts")), "symbol": p.get("symbol"), "token": p.get("token"), "side": p.get("side"),
                     "usd": num(p.get("usd"), 0), "priceUsd": price(p.get("priceUsd")), "dex": p.get("dex"), "tx": p.get("tx"),
                     "link": f"https://bscscan.com/tx/{p.get('tx')}" if p.get("tx") else None} for p in top],
        "note": "A ticker, not the day's biggest trades: the newest prints of tokens on the chain's 24h board, at most three per "
                "token, trades under $100 not indexed, and no wallet. For the big trades of the last minutes use bsc-big-trades.",
    }


def main(argv):
    pos, opt = c.args_of(argv)
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 56):
        c.die(USAGE + "   (this skill is BNB Chain only: no chain argument)")
    try:
        movers = int(opt.get("movers", 5))
        n_prints = int(opt.get("prints", 5))
    except ValueError:
        c.die("--movers and --prints must be whole numbers")
    if not 1 <= movers <= 15:
        c.die("--movers must be 1 to 15")
    if not 1 <= n_prints <= 20:
        c.die("--prints must be 1 to 20")

    ov = c.ok(c.api(f"/v1/chains/{CHAIN}/overview"), "BNB Chain overview")
    ven = c.ok(c.api(f"/v1/chains/{CHAIN}/venues", {"days": 30}), "BNB Chain venues")
    board = c.ok(c.api(f"/v1/chains/{CHAIN}/tokens", {"limit": BOARD_ROWS, "sort": "volume"}), "BNB Chain token board")
    pr = c.ok(c.api(f"/v1/chains/{CHAIN}/prints", {"limit": 50}), "BNB Chain prints")

    act, today = activity(ov)
    chain_vol = (ov.get("last24h") or {}).get("volUsd") or 0
    rows = board.get("tokens") or []
    # ranksByChange False = one of the last two days hardly traded: Chord ranks such a token nowhere by its change.
    moved = [t for t in rows if isinstance(t.get("change24hPct"), (int, float)) and t["change24hPct"] != 0 and t.get("ranksByChange") is not False]
    floor = min((t.get("volume24h") or 0 for t in rows), default=0)
    notes = []
    if (ov.get("coverage") or {}).get("stale"):
        notes.append("Chord's BNB Chain index reports itself behind right now: the latest figures may be missing the last minutes.")
    notes.append("Totals count every swap Chord indexed on BNB Chain; trades under $"
                 + f"{(ov.get('ingestFloor') or {}).get('minTradeUsd', 100):,}" + " are not indexed.")
    notes.append("dex is Chord's venue id. v2fork_<8hex> / v3fork_<8hex> = an unnamed Uniswap-style fork, keyed by its factory.")
    c.out({
        "chain": "BNB Chain", "chainId": 56, "asOf": utc(ov.get("updatedAt")),
        "activity": act,
        "venueRace": venue_race(ven, ov, today),
        "topTokens": [token_row(t, chain_vol) for t in rows[:TOP_TOKENS]],
        "movers": {
            "among": f"the {len(rows)} most traded tokens of the last 24 hours (each ${floor:,.0f} or more)",
            "risers": [token_row(t, chain_vol) for t in sorted((t for t in moved if t["change24hPct"] > 0), key=lambda t: -t["change24hPct"])[:movers]],
            "fallers": [token_row(t, chain_vol) for t in sorted((t for t in moved if t["change24hPct"] < 0), key=lambda t: t["change24hPct"])[:movers]],
        },
        "recentPrints": prints_block(pr, n_prints),
        "screenedOut": (board.get("screened") or {}).get("tokens"),
        "billableCalls": 4,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
