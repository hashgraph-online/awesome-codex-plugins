#!/usr/bin/env python3
"""Prediction Odds (ChordSI): what Polymarket prices for the assets leading today's money map.

usage: odds.py [MARKET]
  MARKET  stocks, crypto or all (default all: one call a market)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "odds"


def iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000)) if isinstance(ms, (int, float)) and ms > 0 else None


def chain_label(ch):
    if ch == "solana":
        return "Solana"
    return c.CHAINS[ch]["name"] if ch in c.CHAINS else str(ch)


def odds(market):
    d = c.api("/v1/explore/odds", {"market": market})
    if isinstance(d, dict) and d.get("__http_error__") == 404:
        c.die("This API does not serve /v1/explore/odds (404).", 1)
    d = c.ok(d, f"odds for {market}")
    cards = []
    for card in d.get("cards") or []:
        e = card.get("event") or {}
        cards.append({
            "asset": card.get("symbol"), "chain": chain_label(card.get("chain")), "address": card.get("address"),
            "searchedAs": card.get("term"), "question": e.get("title"), "url": e.get("url"),
            "volumeUsd": e.get("volumeUsd"), "closesUtc": iso(e.get("endTs")), "answers": e.get("markets"),
            "outcomes": e.get("outcomes") or [],
        })
    return {"market": market, "venue": d.get("venue"), "asOf": iso(d.get("updatedAt")), "cards": cards,
            **({"note": "No open event on the venue names the leading assets right now."} if not cards else {})}


def main(argv):
    pos, _ = c.args_of(argv)
    if len(pos) > 1:
        c.die("usage: odds.py [stocks|crypto|all]")
    market = (pos[0] if pos else "all").strip().lower()
    if market not in ("stocks", "crypto", "all"):
        c.die("market must be stocks, crypto or all")
    markets = ["stocks", "crypto"] if market == "all" else [market]
    c.out({"markets": [odds(m) for m in markets],
           "read": "pct is the price of Yes in percent. For a question with several answers, each answer's Yes is listed, likeliest first (top 3)."})


if __name__ == "__main__":
    main(sys.argv[1:])
