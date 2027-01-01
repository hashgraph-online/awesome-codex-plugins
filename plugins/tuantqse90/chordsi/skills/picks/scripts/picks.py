#!/usr/bin/env python3
"""Picks (ChordSI): the tokens whose trading stands out right now on Chord's tape, each with its reasons in plain words.

usage: picks.py [--chain CHAIN] [--limit N] [--coverage]
  --chain       arc, robinhood, base, bnb, avalanche, arbitrum or ethereum (the chains the list covers)
  --limit       rows listed, biggest last hour first (default 10, max 100)
  --coverage    also how many tokens each chain's list looked at, and why the rest were left out
One call: the list is rebuilt every 4 hours and the API filters nothing, so the chain filter runs here.
Since 2026-12-20 there is no side, confidence or track record: the side did no better than the same tokens picked blind.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "picks"
USAGE = "usage: picks.py [--chain CHAIN] [--limit N] [--coverage]"
PICK_CHAINS = {5042, 4663, 8453, 56, 43114, 42161, 1}  # Arc, Robinhood Chain, Base, BNB Chain, Avalanche, Arbitrum, Ethereum
RUN_HOURS = 4


def iso(sec):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(sec)) if isinstance(sec, (int, float)) and sec > 0 else None


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def facts(f):
    out = {
        "buyShare1hPct": f.get("buyShare1h"), "lastHourUsd": f.get("lastHourUsd"), "lastHourTrades": f.get("lastHourTrades"),
        "lastHourVsPriorPct": f.get("lastHourVsPriorPct"), "realBuyerPct": f.get("realBuyerPct"),
        "change24hPct": num(f.get("change24hPct")), "volume24hUsd": f.get("volume24h"), "traders24h": f.get("traders"),
    }
    if f.get("minTradeUsd"):
        out["minTradeUsd"] = f.get("minTradeUsd")
    return out


def main(argv):
    pos, opt = c.args_of(argv, flags=("coverage",))
    if pos:
        c.die(USAGE)
    if opt.get("side") or opt.get("confidence"):
        c.die("Picks has no side or confidence since 2026-12-20: it lists unusual trading with its reasons. " + USAGE)
    chain = None
    if opt.get("chain"):
        chain = c.chain_id(opt["chain"], allow_solana=True)
        if chain not in PICK_CHAINS:
            c.die(f"The list does not cover {c.chain_name(chain)}. It covers Arc, Robinhood Chain, Base, BNB Chain, "
                  "Avalanche, Arbitrum and Ethereum.")
    try:
        limit = max(1, min(100, int(opt.get("limit", 10))))
    except ValueError:
        c.die("--limit must be a whole number")

    d = c.ok(c.api("/v1/ask/picks", timeout=60), "picks")
    if "unusual" not in d:
        c.die("The API answered without the `unusual` list. Try again in a few minutes.")
    board = d.get("unusual") or []
    rows = [p for p in board if chain is None or p.get("chain") == chain]
    computed = d.get("computedAt")
    age_min = round((time.time() - computed) / 60) if isinstance(computed, (int, float)) else None
    res = {
        "list": {
            "builtUtc": iso(computed), "ageMinutes": age_min, "nextRunAboutUtc": iso(computed + RUN_HOURS * 3600) if computed else None,
            "total": len(board), "byChain": {},
        },
        "filters": {"chain": c.chain_name(chain) if chain is not None else None},
        "matched": len(rows),
        "rows": [{
            "chain": c.chain_name(p.get("chain")), "symbol": p.get("symbol"), "name": p.get("name"), "token": p.get("token"),
            "priceUsd": p.get("priceUsd"), "seenUtc": iso(p.get("ts")), "marketCapUsd": p.get("marketCapUsd"),
            "reasons": p.get("reasons") or [], "facts": facts(p.get("facts") or {}),
        } for p in rows[:limit]],
        "method": ("Rule-based reading of each chain's busiest tokens on Chord's own trade tape: a row is listed when buys or sells "
                   "are far over half of the last hour, the last hour trades far above or below the six before it, or bots and "
                   "routers did most of the day's buying. No language model. Tokens under $2k or 15 trades in the last hour are "
                   "not looked at. Facts about trading, not a call on the price and not advice."),
    }
    for p in board:
        name = c.chain_name(p.get("chain"))
        res["list"]["byChain"][name] = res["list"]["byChain"].get(name, 0) + 1
    if not board:
        res["note"] = "The list is empty right now (it is rebuilt every 4 hours). Say so; do not invent tokens."
    elif not rows:
        res["note"] = "No row on this chain in the current list."
    if opt.get("coverage"):
        res["coverage"] = [{
            "chain": c.chain_name(x.get("chain")) if x.get("chain") in c.CHAINS else x.get("chain"),
            "boardRows": x.get("boardRows"), "candidates": x.get("candidates"),
            "leftOut": x.get("skipped"), "minTradeUsd": x.get("minTradeUsd"),
            **({"keptFromUtc": iso(x.get("keptFrom"))} if x.get("keptFrom") else {}),
        } for x in d.get("coverage") or []]
        res["coverageNote"] = ("Covers the chain-keyed lists (Base, BNB Chain, Avalanche, Arbitrum, Ethereum); Arc and Robinhood "
                               "Chain are read on their own lane and have no coverage row. keptFromUtc = the chain's engine was down "
                               "for the whole run, so its rows from the previous run were kept.")
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
