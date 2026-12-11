#!/usr/bin/env python3
"""Market Map (ChordSI): where money moved today, stocks and crypto.

usage: market_map.py [MARKET] [--view world|chord|both] [--limit N]
  MARKET  stocks, crypto or all (default all)
  --view  world = the whole market (Nasdaq for US stocks, CoinMarketCap for crypto), default
          chord = only what traded on the chains Chord indexes (its own trade tape)
          both  = the two views (two calls a market)
  --limit how many assets to list per view (default 12, max 40)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "market-map"

USAGE = "usage: market_map.py [stocks|crypto|all] [--view world|chord|both] [--limit N]"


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


def world(market, limit):
    d = fetch("/v1/explore/world", market, f"world map of {market}")
    tiles = d.get("tiles") or []
    top = []
    for t in tiles[:limit]:
        tok = t.get("token")
        top.append({
            "symbol": t.get("symbol"), "name": t.get("name"), "sector": t.get("sector"),
            "priceUsd": num(t.get("priceUsd"), 6), "change24hPct": num(t.get("change24hPct")),
            "volumeUsd": num(t.get("volumeUsd"), 0), "sharePct": t.get("sharePct"),
            "marketCapUsd": num(t.get("marketCapUsd"), 0),
            "onChord": {"chain": chain_label(tok.get("chain")), "address": tok.get("address"), "symbol": tok.get("symbol")} if tok else None,
        })
    res = {
        "market": market, "view": "world", "source": d.get("source"), "asOf": iso(d.get("updatedAt")),
        "totalUsd": num(d.get("totalUsd"), 0), "assets": d.get("assets"), "up": d.get("up"), "down": d.get("down"),
        "tradableOnChord": d.get("tradable"), "top": top, "rest": d.get("rest"),
    }
    # Sectors: only US stocks carry one, and only the listed tiles (the largest by dollars) are grouped.
    if any(t.get("sector") for t in tiles):
        groups = {}
        for t in tiles:
            s = t.get("sector") or "Unknown"
            g = groups.setdefault(s, {"sector": s, "volumeUsd": 0.0, "sharePct": 0.0, "weighted": 0.0, "symbols": []})
            vol = t.get("volumeUsd") or 0
            g["volumeUsd"] += vol
            g["sharePct"] += t.get("sharePct") or 0
            g["weighted"] += vol * (t.get("change24hPct") or 0)
            g["symbols"].append(t.get("symbol"))
        sectors = []
        for g in sorted(groups.values(), key=lambda x: -x["volumeUsd"]):
            sectors.append({"sector": g["sector"], "volumeUsd": round(g["volumeUsd"]), "sharePct": round(g["sharePct"], 2),
                            "avgChange24hPct": round(g["weighted"] / g["volumeUsd"], 2) if g["volumeUsd"] else None, "symbols": g["symbols"]})
        res["sectors"] = sectors
        res["sectorsCover"] = {"assets": len(tiles), "sharePct": round(sum(t.get("sharePct") or 0 for t in tiles), 2),
                               "note": "Sectors group the most traded assets only; avgChange24hPct is weighted by dollars traded."}
    return res


def chord(market, limit):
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
    view = str(opt.get("view", "world")).lower()
    if view not in ("world", "chord", "both"):
        c.die(f"--view must be world, chord or both. {USAGE}")
    try:
        limit = max(1, min(40, int(opt.get("limit", 12))))
    except ValueError:
        c.die("--limit must be a whole number")
    markets = ["stocks", "crypto"] if market == "all" else [market]
    maps = []
    for m in markets:
        if view in ("world", "both"):
            maps.append(world(m, limit))
        if view in ("chord", "both"):
            maps.append(chord(m, limit))
    c.out({"maps": maps})


if __name__ == "__main__":
    main(sys.argv[1:])
