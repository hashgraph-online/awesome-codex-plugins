#!/usr/bin/env python3
"""Daily Brief (ChordSI): the day's market stories, each with the assets it touches and the headlines behind it.

usage: daily_brief.py [MARKET] [--ticker T] [--q WORDS] [--kind K] [--hours H] [--limit N] [--headlines N]
  MARKET       stocks, crypto or all (default all: one call a market)
  --headlines  headlines shown under each story (default 3, max 6)
  News search (one more call, for a ticker or a topic the stories may not cover):
  --ticker     a ticker (NVDA, BTC); also keeps only the stories that touch it
  --q          words to search in headlines
  --kind       stock, fx, macro, filing, cb or crypto
  --hours      how far back, 1 to 720 (default 72)
  --limit      headlines to return (default 15, max 100)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "daily-brief"

NEWS_KINDS = ("stock", "fx", "macro", "filing", "cb", "crypto")
USAGE = "usage: daily_brief.py [stocks|crypto|all] [--ticker T] [--q WORDS] [--kind K] [--hours H] [--limit N] [--headlines N]"


def iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000)) if isinstance(ms, (int, float)) and ms > 0 else None


def chain_label(ch):
    if ch == "solana":
        return "Solana"
    return c.CHAINS[ch]["name"] if ch in c.CHAINS else str(ch)


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def stories(market, ticker, per_story):
    d = c.api("/v1/explore/stories", {"market": market})
    if isinstance(d, dict) and d.get("__http_error__") == 404:
        c.die("This API does not serve /v1/explore/stories (404).", 1)
    # 503 WARMING ("Today's stories are not written yet.") is printed by the helper with exit 1.
    d = c.ok(d, f"stories for {market}")
    out = []
    for s in d.get("stories") or []:
        tickers = [t.upper() for t in s.get("tickers") or []]
        if ticker and ticker not in tickers:
            continue
        out.append({
            "title": s.get("title"), "summary": s.get("summary"), "tickers": s.get("tickers"),
            "assets": [{
                "ticker": a.get("ticker"), "name": a.get("name"),
                # Stored with the story: the price when it was written (writtenAt), not now.
                "priceUsdAtWriting": num(a.get("priceUsd"), 6), "change24hPctAtWriting": num(a.get("change24hPct")),
                "onChord": {"chain": chain_label(a.get("chain")), "address": a.get("address"), "symbol": a.get("symbol")} if a.get("address") else None,
            } for a in s.get("assets") or []],
            "headlines": [{"source": h.get("source"), "title": h.get("title"), "url": h.get("url"), "timeUtc": iso(h.get("ts"))}
                          for h in (s.get("items") or [])[:per_story]],
            "headlineCount": len(s.get("items") or []),
            "fromUtc": iso(s.get("fromTs")), "toUtc": iso(s.get("toTs")),
        })
    res = {"market": market, "day": d.get("day"), "writtenAt": iso(d.get("updatedAt")), "windowHours": d.get("windowHours"),
           "headlinesRead": d.get("read"), "stories": out}
    if ticker and not out:
        res["note"] = f"No story of this market touches {ticker}; see news below."
    return res


def news(ticker, q, kind, hours, limit):
    d = c.ok(c.api("/v1/news", {"ticker": ticker, "q": q, "kind": kind, "hours": hours, "limit": limit}), "news search")
    return {
        "ticker": ticker, "q": q, "kind": kind, "hours": hours, "asOf": iso(d.get("updatedAt")),
        "items": [{"timeUtc": iso(i.get("ts")), "source": i.get("source"), "kind": i.get("kind"), "title": i.get("title"), "url": i.get("url"),
                   "tickers": i.get("tickers")} for i in d.get("items") or []],
    }


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) > 1:
        c.die(USAGE)
    market = (pos[0] if pos else "all").strip().lower()
    if market not in ("stocks", "crypto", "all"):
        c.die(f"market must be stocks, crypto or all. {USAGE}")
    try:
        per_story = max(1, min(6, int(opt.get("headlines", 3))))
        hours = max(1, min(720, int(opt.get("hours", 72))))
        limit = max(1, min(100, int(opt.get("limit", 15))))
    except ValueError:
        c.die("--headlines, --hours and --limit must be whole numbers")
    ticker = str(opt["ticker"]).strip().upper().lstrip("$") if opt.get("ticker") else None
    q = str(opt["q"]).strip()[:80] if opt.get("q") else None
    kind = str(opt["kind"]).lower() if opt.get("kind") else None
    if kind and kind not in NEWS_KINDS:
        c.die(f"--kind must be one of {', '.join(NEWS_KINDS)}")
    markets = ["stocks", "crypto"] if market == "all" else [market]
    res = {"briefs": [stories(m, ticker, per_story) for m in markets]}
    if ticker or q or kind:
        res["news"] = news(ticker, q, kind, hours, limit)
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
