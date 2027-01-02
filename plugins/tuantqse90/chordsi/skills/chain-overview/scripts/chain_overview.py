#!/usr/bin/env python3
"""Chain Overview (ChordSI): a chain's last 24 hours (dollars, trades, wallets, venues, top tokens), or every chain ranked.

usage: chain_overview.py [CHAIN] [--days N] [--limit N]
  CHAIN   monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum or solana. Leave out to rank every chain.
  --days  also the venue share over the last N UTC days, 1 to 30 (one more call; not on Monad or Solana)
  --limit tokens and venues to list (default 10, max 30)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "chain-overview"

USAGE = "usage: chain_overview.py [CHAIN] [--days N] [--limit N]   (CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)"
VENUE_NOTE = "dex is Chord's venue id. v3fork_<8hex> / v2fork_<8hex> = an unnamed Uniswap-style fork, keyed by the first 8 hex of its factory."


def iso(t):
    """A unix time in ms (or in seconds: the Solana box sends seconds) as UTC ISO."""
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t / 1000 if t > 1e11 else t))


def day_of(sec):
    return time.strftime("%Y-%m-%d", time.gmtime(sec)) if isinstance(sec, (int, float)) else None


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def token(t):
    r = {"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "priceUsd": num(t.get("priceUsd"), 8),
         "change24hPct": num(t.get("change24hPct")), "volumeUsd": num(t.get("volumeUsd"), 0), "sharePct": t.get("sharePct"),
         "buySharePct": t.get("buySharePct")}
    if t.get("trades") is not None:
        r["trades"] = t.get("trades")
    return r


def every_chain():
    d = c.ok(c.api("/v1/explore/chains"), "chain list")
    return {
        "window": "last 24 hours", "asOf": iso(d.get("updatedAt")), "totalUsd": num(d.get("totalUsd"), 0), "trades": d.get("trades"),
        "chains": [{
            "chain": x.get("name"), "key": x.get("key"), "volumeUsd": num(x.get("volumeUsd"), 0), "sharePct": x.get("sharePct"),
            "trades": x.get("trades"), "tokens": x.get("tokens"), "venues": x.get("venues"), "walletsLastUtcDay": x.get("walletsDay"),
            "topToken": x.get("top"),
        } for x in d.get("chains") or []],
        "botVolumeLeftOut": d.get("clean") is True,
        "note": "Each chain counts the trades Chord indexes there; null = that chain's index does not count it."
                + (" Volume made by a few wallets, or by the same money bought and sold back, is left out." if d.get("clean") is True else ""),
    }


def overview_path(cid):
    if cid == "solana":
        return "/v1/chains/solana/overview"
    if cid == 4663:
        return "/v1/rh/overview"
    if cid == 5042:
        return "/v1/arc/overview"
    if cid == 143:
        return None
    return f"/v1/chains/{cid}/overview"


def from_overview(cid, limit, why):
    """The chain's own overview, when Explore's view of it is not answering."""
    path = overview_path(cid)
    if not path:
        c.die(f"{c.chain_name(cid)}: {why}, and Monad has no other overview route. Try again in a minute.", 1)
    d = c.ok(c.api(path), f"{c.chain_name(cid)} overview")
    if cid == "solana":
        venues = [{"dex": v.get("dex"), "volumeUsd": num(v.get("volumeUsd"), 0), "trades": v.get("trades"),
                   "sharePct": num((v.get("share") or 0) * 100)} for v in (d.get("venues") or [])[:limit]]
        return {"chain": "Solana", "source": path, "asOf": iso(d.get("updatedAt")), "window": f"last {d.get('windowHours')} hours",
                "volumeUsd": num(d.get("volumeUsd"), 0), "trades": d.get("trades"), "tokens": d.get("tokensTraded"),
                "coverageHours": d.get("coverageHours"), "venues": venues, "venueNote": VENUE_NOTE,
                "note": why + "; these figures come from the chain's own overview"}
    last = d.get("last24h") or {}
    venues = [{"dex": v.get("dex"), "volumeUsd": num(v.get("volUsd"), 0), "trades": v.get("trades"), "sharePct": num(v.get("sharePct"))}
              for v in (d.get("venues24h") or [])[:limit]]
    # Distinct wallets of the last whole UTC day: the chain-keyed overview says it; Robinhood Chain and Arc keep it in `daily`.
    yday = (int(time.time()) // 86400 - 1) * 86400
    wallets_day = (d.get("wallets") or {}).get("yesterday")
    if wallets_day is None:
        wallets_day = next((x.get("wallets") for x in d.get("daily") or [] if x.get("day") == yday), None)
    return {"chain": c.chain_name(cid), "source": path, "asOf": iso(d.get("updatedAt")), "window": "last 24 hours",
            "volumeUsd": num(last.get("volUsd"), 0), "trades": last.get("swaps"), "tokens": last.get("tokens"), "venueCount": last.get("venues"),
            "walletsLastUtcDay": wallets_day, "minTradeUsd": (d.get("ingestFloor") or {}).get("minTradeUsd"),
            "venues": venues, "venueNote": VENUE_NOTE, "note": why + "; these figures come from the chain's own overview"}


def one_chain(cid, limit):
    key = "solana" if cid == "solana" else c.CHAINS[cid]["key"]
    d = c.api(f"/v1/explore/chains/{key}")
    if isinstance(d, dict) and d.get("__http_error__") == 404:
        return from_overview(cid, limit, "Explore does not list this chain right now")
    if isinstance(d, dict) and d.get("__http_error__"):
        c.ok(d, f"{c.chain_name(cid)} overview")
    hot = d.get("hot") or {}
    return {
        "chain": d.get("name"), "key": d.get("key"), "window": "last 24 hours", "asOf": iso(d.get("updatedAt")),
        "volumeUsd": num(d.get("volumeUsd"), 0), "trades": d.get("trades"), "tokens": d.get("tokens"), "venueCount": d.get("venues"),
        "walletsLastUtcDay": d.get("walletsDay"), "minTradeUsd": d.get("minTradeUsd"), "screened": d.get("screened"), "leftOut": d.get("leftOut"),
        "venues": d.get("dexes") or [],
        "venueNote": VENUE_NOTE if d.get("dexes") else "This chain's index has no split by venue.",
        "hourlyUtc": [[iso(h.get("ts")), num(h.get("volumeUsd"), 0)] for h in d.get("hourly") or []],
        "board": d.get("board"), "topTokens": [token(t) for t in (d.get("tiles") or [])[:limit]], "rest": d.get("rest"),
        "signals": [{"lead": s.get("kind"), "symbol": s.get("symbol"), "address": s.get("address"), "buySharePct": s.get("buySharePct"),
                     "volumeUsd": num(s.get("volumeUsd"), 0), "change24hPct": num(s.get("change24hPct"))} for s in d.get("signals") or []],
        "gainers": [token(t) for t in (hot.get("gainers") or [])[:5]],
        "losers": [token(t) for t in (hot.get("losers") or [])[:5]],
    }


def venue_window(cid, days, limit):
    if cid in ("solana", 143):
        return {"days": days, "note": f"{c.chain_name(cid)} has no venue history route; only the last 24 hours above."}
    path = "/v1/rh/venues" if cid == 4663 else "/v1/arc/venues" if cid == 5042 else f"/v1/chains/{cid}/venues"
    d = c.ok(c.api(path, {"days": days}), f"{c.chain_name(cid)} venues over {days} days")
    tot = d.get("totals") or {}
    rows = []
    for i, v in enumerate((d.get("venues") or [])[:limit]):
        r = {"dex": v.get("dex"), "volumeUsd": num(v.get("volUsd"), 0), "trades": v.get("trades"), "sharePct": num(v.get("sharePct"))}
        if i < 5:
            r["dailyUtc"] = [[day_of(s.get("day")), num(s.get("volUsd"), 0)] for s in v.get("series") or []]
        rows.append(r)
    return {"days": d.get("days"), "sinceUtcDay": day_of(d.get("since")), "asOf": iso(d.get("updatedAt")),
            "volumeUsd": num(tot.get("volUsd"), 0), "trades": tot.get("trades"), "venues": rows,
            "note": "UTC days, today included (today is still filling)."}


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) > 1:
        c.die(USAGE)
    try:
        limit = max(1, min(30, int(opt.get("limit", 10))))
        days = int(opt["days"]) if opt.get("days") else None
    except ValueError:
        c.die("--days and --limit must be whole numbers")
    if days is not None and not 1 <= days <= 30:
        c.die("--days must be 1 to 30")
    if not pos:
        if days:
            c.die("--days needs a chain: chain_overview.py base --days 7")
        c.out(every_chain())
        return
    cid = c.chain_id(pos[0], allow_solana=True)
    res = one_chain(cid, limit)
    if days:
        res["venueWindow"] = venue_window(cid, days, limit)
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
