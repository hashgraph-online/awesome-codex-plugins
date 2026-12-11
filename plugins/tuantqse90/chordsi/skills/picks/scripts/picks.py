#!/usr/bin/env python3
"""Picks (ChordSI): Chord's bullish / bearish token signals with the reasons for and against, and their measured track record.

usage: picks.py [--side bullish|bearish] [--chain CHAIN] [--confidence low|medium|high] [--limit N] [--coverage]
  --side        only bullish or only bearish signals
  --chain       arc, robinhood, base, bnb, avalanche, arbitrum or ethereum (the chains the board scores)
  --confidence  only signals at this confidence or higher
  --limit       signals listed, strongest first (default 10, max 100)
  --coverage    also how many tokens each chain's board looked at, scored, and why the rest were left out
One call: the board is rebuilt every 4 hours and the API filters nothing, so the filters run here.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "picks"
USAGE = "usage: picks.py [--side bullish|bearish] [--chain CHAIN] [--confidence low|medium|high] [--limit N] [--coverage]"
PICK_CHAINS = {5042, 4663, 8453, 56, 43114, 42161, 1}  # Arc, Robinhood Chain, Base, BNB Chain, Avalanche, Arbitrum, Ethereum
CONF = {"low": 1, "medium": 2, "high": 3}
RUN_HOURS = 4
GRADE_CAP = 120  # the record grades at most the newest 120 distinct picks of the 7 days
HORIZON_H = 48


def iso(sec):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(sec)) if isinstance(sec, (int, float)) and sec > 0 else None


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def chain_of(p):
    """A pick without `chain` is an Arc pick (the board's first chain)."""
    return p.get("chain") if p.get("chain") is not None else 5042


def facts(f):
    out = {
        "change24hPct": num(f.get("change24hPct")), "buyShare1hPct": f.get("buyShare1h"), "buyShare24hPct": f.get("buyShare24h"),
        "realBuyerPct": f.get("realBuyerPct"), "top10HoldersPct": f.get("top10Pct"), "vsVwapPct": f.get("vsVwapPct"),
        "lastHourVsPriorPct": f.get("lastHourVsPriorPct"), "lastHourUsd": f.get("lastHourUsd"), "lastHourTrades": f.get("lastHourTrades"),
        "volume24hUsd": f.get("volume24h"), "traders24h": f.get("traders"),
    }
    if f.get("minTradeUsd"):
        out["minTradeUsd"] = f.get("minTradeUsd")
    return out


def record_view(rec, board_size):
    if not rec:
        return {"note": "No track record could be read right now. Present the picks as ungraded signals."}
    graded, still_open = rec.get("graded") or 0, rec.get("open") or 0
    out = {
        "picksGraded": graded, "stillOpen": still_open, "rightWayPct": rec.get("rightWayPct"), "avgMovePct": rec.get("avgMovePct"),
        "read": ("rightWayPct = of the graded picks with prices since, the share whose price moved the pick's way (up for "
                 "bullish, down for bearish) from the pick price to the latest hourly close, at most 48 hours on. avgMovePct = "
                 "the average of that move, signed so that positive = the pick's way. stillOpen = picks under 48 hours old whose "
                 "move is not final yet."),
    }
    notes = []
    if graded >= GRADE_CAP and board_size:
        hours = round(GRADE_CAP / board_size * RUN_HOURS)
        notes.append(f"The record grades at most the newest {GRADE_CAP} picks. With about {board_size} picks a run every "
                     f"{RUN_HOURS} hours, that is roughly the last {hours} hours, not the full 7 days the field name suggests.")
    if graded and still_open / graded >= 0.5:
        notes.append(f"{still_open} of {graded} graded picks are under 48 hours old, so most moves are partial: the rate can "
                     "change a lot before they close.")
    if notes:
        out["caveats"] = notes
    return out


def main(argv):
    pos, opt = c.args_of(argv, flags=("coverage",))
    if pos:
        c.die(USAGE)
    side = str(opt.get("side", "")).lower() or None
    if side not in (None, "bullish", "bearish"):
        c.die("--side must be bullish or bearish")
    conf = str(opt.get("confidence", "")).lower() or None
    if conf not in (None, *CONF):
        c.die("--confidence must be low, medium or high")
    chain = None
    if opt.get("chain"):
        chain = c.chain_id(opt["chain"], allow_solana=True)
        if chain not in PICK_CHAINS:
            c.die(f"The picks board does not score {c.chain_name(chain)}. It covers Arc, Robinhood Chain, Base, BNB Chain, "
                  "Avalanche, Arbitrum and Ethereum.")
    try:
        limit = max(1, min(100, int(opt.get("limit", 10))))
    except ValueError:
        c.die("--limit must be a whole number")

    d = c.ok(c.api("/v1/ask/picks", timeout=60), "picks")
    board = d.get("picks") or []
    rows = [p for p in board
            if (not side or p.get("side") == side)
            and (chain is None or chain_of(p) == chain)
            and (not conf or CONF.get(p.get("confidence"), 0) >= CONF[conf])]
    computed = d.get("computedAt")
    age_min = round((time.time() - computed) / 60) if isinstance(computed, (int, float)) else None
    res = {
        "trackRecord": record_view(d.get("trackRecord7d"), len(board)),
        "board": {
            "builtUtc": iso(computed), "ageMinutes": age_min, "nextRunAboutUtc": iso(computed + RUN_HOURS * 3600) if computed else None,
            "total": len(board), "bullish": sum(1 for p in board if p.get("side") == "bullish"),
            "bearish": sum(1 for p in board if p.get("side") == "bearish"),
            "byChain": {},
        },
        "filters": {"side": side, "chain": c.chain_name(chain) if chain is not None else None, "minConfidence": conf},
        "matched": len(rows),
        "picks": [{
            "chain": c.chain_name(chain_of(p)), "symbol": p.get("symbol"), "name": p.get("name"), "token": p.get("token"),
            "side": p.get("side"), "confidence": p.get("confidence"), "score": p.get("score"),
            "priceAtPickUsd": p.get("priceUsd"), "pickedUtc": iso(p.get("ts")), "marketCapUsd": p.get("marketCapUsd"),
            "why": p.get("why") or [], "against": p.get("against") or [], "facts": facts(p.get("facts") or {}),
        } for p in rows[:limit]],
        "method": ("Rule-based scoring of each chain's busiest tokens on Chord's own trade tape: momentum, buy share, share of "
                   "buying from wallets that are not bots or routers, holder spread, distance to the day's VWAP, thin-tape and risk "
                   "penalties. No language model. score: sign = side, size = strength. Tokens under $2k or 15 trades in the last "
                   "hour are not scored. A signal with a measured hit rate, not a forecast and not advice."),
    }
    for p in board:
        name = c.chain_name(chain_of(p))
        res["board"]["byChain"][name] = res["board"]["byChain"].get(name, 0) + 1
    if not board:
        res["note"] = "The board is empty right now (it is rebuilt every 4 hours). Say so; do not invent picks."
    elif not rows:
        res["note"] = "No pick matches these filters on the current board."
    if opt.get("coverage"):
        res["coverage"] = [{
            "chain": c.chain_name(x.get("chain")) if x.get("chain") in c.CHAINS else x.get("chain"),
            "boardRows": x.get("boardRows"), "candidates": x.get("candidates"), "scored": x.get("scored"), "picks": x.get("picks"),
            "leftOut": x.get("skipped"), "minTradeUsd": x.get("minTradeUsd"),
            **({"keptFromUtc": iso(x.get("keptFrom"))} if x.get("keptFrom") else {}),
        } for x in d.get("coverage") or []]
        res["coverageNote"] = ("Covers the chain-keyed boards (Base, BNB Chain, Avalanche, Arbitrum, Ethereum); Arc and Robinhood "
                               "Chain are scored on their own lane and have no coverage row. keptFromUtc = the chain's engine was down "
                               "for the whole run, so its picks from the previous run were kept.")
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
