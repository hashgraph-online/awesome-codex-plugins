#!/usr/bin/env python3
"""Calls on X (ChordSI): what tracked traders called over the last 7 days, graded by the price since.

usage: x_calls.py MARKET [--source wallets|posts|both] [--symbol T] [--limit N]
  MARKET    stocks or crypto
  --source  wallets = trades by wallets with a booked profit record (Robinhood Chain, Arc, Monad)
            posts   = posts on X by the accounts Chord tracks, read by a model (US stocks only so far)
            both    = the two (default; one call each)
  --symbol  keep only calls on these symbols or tickers (comma list)
  --limit   calls to list per source (default 15, max 100)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "x-calls"


def iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000)) if isinstance(ms, (int, float)) and ms > 0 else None


def chain_label(ch):
    if ch == "solana":
        return "Solana"
    return c.CHAINS[ch]["name"] if ch in c.CHAINS else str(ch)


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def on_chord(tok):
    return {"chain": chain_label(tok.get("chain")), "address": tok.get("address"), "symbol": tok.get("symbol")} if tok else None


def get(path, market, what):
    d = c.api(path, {"market": market})
    if isinstance(d, dict) and d.get("__http_error__") == 404:
        c.die(f"This API does not serve {path} (404).", 1)
    return c.ok(d, what)


def wallets(market, symbols, limit):
    # 503 WARMING = the worker has not written this market's calls yet: the helper prints the API's message and exits 1.
    d = get("/v1/explore/calls", market, f"wallet calls for {market}")
    want = lambda s: not symbols or (s or "").upper() in symbols
    calls = [x for x in (d.get("calls") or []) if want(x.get("symbol"))]
    rows = [{
        "timeUtc": iso(x.get("ts")), "chain": chain_label(x.get("chain")), "wallet": x.get("wallet"), "side": x.get("side"),
        "symbol": x.get("symbol"), "address": x.get("address"), "usd": x.get("usd"), "entryUsd": num(x.get("entryUsd"), 6),
        "priceUsd": num(x.get("priceUsd"), 6), "movePct": x.get("movePct"), "held": x.get("held"), "trades": x.get("trades"),
        "tx": x.get("tx"), "record": x.get("record"), "after48h": x.get("after48h"), "streak": x.get("streak"),
    } for x in calls[:limit]]
    standouts = [{
        "symbol": s.get("symbol"), "chain": chain_label(s.get("chain")), "address": s.get("address"),
        "priceUsd": num(s.get("priceUsd"), 6), "change24hPct": num(s.get("change24hPct")), "buyers": s.get("buyers"), "sellers": s.get("sellers"),
    } for s in (d.get("standouts") or []) if want(s.get("symbol"))]
    res = {
        "source": "wallets", "market": market, "asOf": iso(d.get("updatedAt")), "windowHours": d.get("windowHours"),
        "chains": [chain_label(x) for x in d.get("chains") or []], "wallets": d.get("wallets"), "totals": d.get("totals"),
        "standouts": standouts, "calls": rows, "callsMatched": len(calls),
    }
    if d.get("reading") is False:
        res["note"] = d.get("note") or f"Chord is not reading wallets' {market} calls at the moment, so nothing is listed."
    return res


def posts(market, symbols, limit):
    d = get("/v1/explore/calls/posts", market, f"calls from posts for {market}")
    want = lambda s: not symbols or (s or "").upper() in symbols
    calls = [x for x in (d.get("calls") or []) if want(x.get("ticker"))]
    rows = [{
        "postedUtc": iso(x.get("postTs")), "readUtc": iso(x.get("readTs")), "handle": x.get("handle"), "name": x.get("name"),
        "side": x.get("side"), "ticker": x.get("ticker"), "quote": x.get("quote"), "url": x.get("url"),
        "entryUsd": num(x.get("entryUsd"), 6), "priceUsd": num(x.get("priceUsd"), 6), "movePct": x.get("movePct"),
        "onChord": on_chord(x.get("token")), "after48h": x.get("after48h"), "streak": x.get("streak"),
    } for x in calls[:limit]]
    standouts = [{
        "ticker": s.get("ticker"), "priceUsd": num(s.get("priceUsd"), 6), "change24hPct": num(s.get("change24hPct")),
        "long": s.get("long"), "short": s.get("short"), "onChord": on_chord(s.get("token")),
    } for s in (d.get("standouts") or []) if want(s.get("ticker"))]
    res = {
        "source": "posts", "market": market, "asOf": iso(d.get("updatedAt")), "windowHours": d.get("windowHours"),
        "trackedAccounts": d.get("tracked"), "authors": d.get("authors"), "totals": d.get("totals"),
        "standouts": standouts, "calls": rows, "callsMatched": len(calls),
    }
    if not d.get("tracked"):
        res["note"] = f"Chord tracks no X accounts for {market} yet, so there are no calls from posts here."
    return res


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 1 or pos[0].lower() not in ("stocks", "crypto"):
        c.die("usage: x_calls.py stocks|crypto [--source wallets|posts|both] [--symbol T] [--limit N]")
    market = pos[0].lower()
    source = str(opt.get("source", "both")).lower()
    if source not in ("wallets", "posts", "both"):
        c.die("--source must be wallets, posts or both")
    try:
        limit = max(1, min(100, int(opt.get("limit", 15))))
    except ValueError:
        c.die("--limit must be a whole number")
    symbols = {s.strip().upper().lstrip("$") for s in str(opt.get("symbol", "")).split(",") if s.strip()}
    out = []
    if source in ("wallets", "both"):
        out.append(wallets(market, symbols, limit))
    if source in ("posts", "both"):
        out.append(posts(market, symbols, limit))
    c.out({"calls": out, "read": "movePct = price now against the entry. A wallet buy or a long post is right when it is above 0, a sell or a short when below."})


if __name__ == "__main__":
    main(sys.argv[1:])
