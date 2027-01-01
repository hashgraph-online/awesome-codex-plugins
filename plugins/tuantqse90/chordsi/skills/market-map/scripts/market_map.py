#!/usr/bin/env python3
"""Market Map (ChordSI): where money moved today, stocks and crypto.

usage: market_map.py [MARKET] [--limit N]
  MARKET  stocks, crypto or all (default all)
  --limit how many assets to list per map (default 12, max 40)

Both maps are Chord's own trade tape: what traded on the chains Chord indexes, in the last 24 hours.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "market-map"

USAGE = "usage: market_map.py [stocks|crypto|all] [--limit N]"


def iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000)) if isinstance(ms, (int, float)) and ms > 0 else None


def chain_label(ch):
    if ch == "solana":
        return "Solana"
    return c.CHAINS[ch]["name"] if ch in c.CHAINS else str(ch)


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def fetch(path, market, what):
    d = c.api(path, {"market": market})
    if isinstance(d, dict) and d.get("__http_error__") == 404:
        c.die(f"{what}: this API does not serve {path} (404).", 1)
    return c.ok(d, what)


def tape(market, limit):
    d = fetch("/v1/explore/map", market, f"Chord map of {market}")
    top = [{
        "symbol": t.get("symbol"), "name": t.get("name"), "chain": chain_label(t.get("chain")), "address": t.get("address"),
        "priceUsd": num(t.get("priceUsd"), 6), "change24hPct": num(t.get("change24hPct")), "volumeUsd": num(t.get("volumeUsd"), 0),
        "sharePct": t.get("sharePct"), "buySharePct": t.get("buySharePct"),
    } for t in (d.get("tiles") or [])[:limit]]
    signals = [{
        "lead": s.get("kind"), "symbol": s.get("symbol"), "chain": chain_label(s.get("chain")), "address": s.get("address"),
        "buySharePct": s.get("buySharePct"), "volumeUsd": num(s.get("volumeUsd"), 0), "change24hPct": num(s.get("change24hPct")),
    } for s in (d.get("signals") or [])]
    return {
        "market": market, "view": "chord", "asOf": iso(d.get("updatedAt")), "window": "last 24 hours",
        "totalUsd": num(d.get("totalUsd"), 0), "trades": d.get("trades"), "tokens": d.get("tokens"), "up": d.get("up"), "down": d.get("down"),
        "buySharePct": d.get("buySharePct"), "top": top, "rest": d.get("rest"), "signals": signals,
    }


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) > 1:
        c.die(USAGE)
    market = (pos[0] if pos else "all").strip().lower()
    if market not in ("stocks", "crypto", "all"):
        c.die(f"market must be stocks, crypto or all. {USAGE}")
    # Until version 1.2 the skill also had a "world" view of the whole crypto market.
    if str(opt.get("view", "chord")).lower() != "chord":
        c.die("the whole-market view is on getchord.xyz/ask/explore only; this skill maps what traded on the chains Chord indexes.")
    try:
        limit = max(1, min(40, int(opt.get("limit", 12))))
    except ValueError:
        c.die("--limit must be a whole number")
    markets = ["stocks", "crypto"] if market == "all" else [market]
    c.out({"maps": [tape(m, limit) for m in markets]})


if __name__ == "__main__":
    main(sys.argv[1:])
