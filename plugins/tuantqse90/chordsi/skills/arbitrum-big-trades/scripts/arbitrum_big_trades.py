#!/usr/bin/env python3
"""Arbitrum Big Trades (ChordSI): where the big money is going on Arbitrum One right now.

Reads the newest trades of Arbitrum's most traded tokens and the chain-wide ticker, sums each transaction's legs in one token
into one trade (an aggregator splits a big order across pools), sets aside transactions that bought and sold the same token
(arbitrage, or a route passing through it), and groups the big ones by token: buy against sell dollars, count, the largest
trade and the venues. Then the largest single trades with their transaction links.

usage: arbitrum_big_trades.py [--min-usd N] [--limit N] [--tokens K] [--pages P]
  --min-usd  smallest trade counted, in dollars (default 5000, 100 to 10,000,000)
  --limit    rows in the list of largest trades (default 10, max 50)
  --tokens   how many of the chain's most traded tokens to read (default 5, max 10)
  --pages    pages of 200 trades read per token, 1 to 3 (default 1): more pages reach further back. One call per page.
"""
import collections
import concurrent.futures as cf
import io
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "arbitrum-big-trades"

USAGE = "usage: arbitrum_big_trades.py [--min-usd N] [--limit N] [--tokens K] [--pages P]"
CHAIN = "arbitrum"  # chain id 42161, fixed: this skill is Arbitrum One only
CHAIN_ID = 42161
WORKERS = 4
CALL_TIMEOUT = 25
TAPE_ROWS = 200   # the most one read of a token's tape returns
PRINT_ROWS = 50   # the most one read of the chain-wide ticker returns


class ThreadSink(io.TextIOBase):
    """stderr that keeps what each thread wrote apart."""

    def __init__(self):
        self.parts = {}
        self.lock = threading.Lock()

    def write(self, s):
        with self.lock:
            self.parts.setdefault(threading.get_ident(), []).append(s)
        return len(s)

    def take(self):
        with self.lock:
            return "".join(self.parts.pop(threading.get_ident(), []))


def utc(t):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(t / 1000 if t > 1e11 else t))


def secs(t):
    return t / 1000 if isinstance(t, (int, float)) and t > 1e11 else t


def money(v):
    return round(v) if isinstance(v, (int, float)) else None


def fetch(path, params, sink):
    """→ (answer or None, what went wrong or None, helper exit code or None)."""
    try:
        d = c.api(path, params, retries=0, timeout=CALL_TIMEOUT)
    except SystemExit as e:
        said = sink.take()
        if e.code == 4:
            return None, said, 4
        st = None
        try:
            st = (json.loads(said.strip().splitlines()[-1]).get("detail") or {}).get("status")
        except (ValueError, IndexError, AttributeError):
            pass
        return None, (f"HTTP {st}" if st else f"no answer within {CALL_TIMEOUT} s"), e.code
    sink.take()
    if isinstance(d, dict) and "__http_error__" in d:
        return None, d.get("message") or d.get("error") or f"HTTP {d['__http_error__']}", None
    return d, None, None


def read_tape(addr, pages, sink):
    """Up to `pages` pages of one token's tape, newest first → (rows, what went wrong or None, exit code or None, calls)."""
    rows, before, calls = [], None, 0
    for _ in range(pages):
        d, why, code = fetch(f"/v1/chains/{CHAIN}/token/{addr}/trades", {"limit": TAPE_ROWS, "before": before}, sink)
        if d is None:
            return (rows or None), why, code, calls
        calls += 1
        page = d.get("trades") or []
        rows += page
        before = d.get("nextBefore")
        if len(page) < TAPE_ROWS or not before:
            break
    return rows, None, None, calls


def main(argv):
    pos, opt = c.args_of(argv)
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == CHAIN_ID):
        c.die(USAGE + "   (this skill is Arbitrum One only: no chain argument)")
    try:
        min_usd = float(opt.get("min-usd", 5000))
        limit = int(opt.get("limit", 10))
        k = int(opt.get("tokens", 5))
        pages = int(opt.get("pages", 1))
    except ValueError:
        c.die("--min-usd must be a number of dollars; --limit, --tokens and --pages whole numbers")
    if not 100 <= min_usd <= 10_000_000:
        c.die("--min-usd must be 100 to 10,000,000")
    if not 1 <= limit <= 50:
        c.die("--limit must be 1 to 50")
    if not 1 <= k <= 10:
        c.die("--tokens must be 1 to 10 (each token read is one billable call)")
    if not 1 <= pages <= 3:
        c.die("--pages must be 1 to 3 (each page of a token is one billable call)")

    board = c.ok(c.api(f"/v1/chains/{CHAIN}/tokens", {"sort": "volume", "limit": k}), "Arbitrum token board")
    top = board.get("tokens") or []
    if not top:
        c.die("Chord's Arbitrum board came back empty: try again in a minute.", 1)

    sink, old = ThreadSink(), sys.stderr
    sys.stderr = sink
    try:
        with cf.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            tapes = [pool.submit(read_tape, t["address"], pages, sink) for t in top]
            ticker_job = pool.submit(fetch, f"/v1/chains/{CHAIN}/prints", {"limit": PRINT_ROWS}, sink)
            tapes = [f.result() for f in tapes]
            pr, pr_why, pr_code = ticker_job.result()
    finally:
        sys.stderr = old
    paid = next((r for r in tapes if r[2] == 4), None) or (("", pr_why, 4) if pr_code == 4 else None)
    if paid:
        print(paid[1], file=sys.stderr, end="")
        sys.exit(4)

    calls = 1 + sum(r[3] for r in tapes) + (1 if pr is not None else 0)
    floor = (board.get("ingestFloor") or {}).get("minTradeUsd")
    floor = floor if isinstance(floor, (int, float)) and floor > 0 else None
    legs, seen = [], set()
    coverage, not_read = [], []
    for t, (rows, why, _, _) in zip(top, tapes):
        if rows is None:
            not_read.append({"symbol": t.get("symbol"), "token": t.get("address"), "reason": why})
            continue
        ts = [secs(r.get("ts")) for r in rows if isinstance(r.get("ts"), (int, float))]
        coverage.append({"symbol": t.get("symbol"), "token": t.get("address"), "tradesRead": len(rows), "from": utc(min(ts)) if ts else None,
                         "to": utc(max(ts)) if ts else None, "minutes": round((max(ts) - min(ts)) / 60, 1) if ts else None,
                         **({"screen": t["screen"].get("why")} if isinstance(t.get("screen"), dict) else {}),
                         **({"partial": f"a later page failed ({why})"} if why else {})})
        for r in rows:
            key = (r.get("tx"), r.get("logIndex"), t["address"])
            if key in seen:
                continue
            seen.add(key)
            legs.append({**r, "token": t["address"], "symbol": t.get("symbol"), "source": "tape"})
    ticker = None
    if pr is not None:
        prints = pr.get("prints") or []
        ts = [secs(p.get("ts")) for p in prints if isinstance(p.get("ts"), (int, float))]
        ticker = {"printsRead": len(prints), "from": utc(min(ts)) if ts else None, "to": utc(max(ts)) if ts else None,
                  "seconds": round(max(ts) - min(ts)) if ts else None}
        for p in prints:
            key = (p.get("tx"), p.get("logIndex"), p.get("token"))
            if key in seen:
                continue
            seen.add(key)
            legs.append({**p, "wallet": None, "source": "ticker"})
    if not legs:
        c.die("No Arbitrum trade could be read right now" + (f" ({pr_why})" if pr_why else "") + ": try again in a minute.", 1)

    # One transaction's legs in one token = one trade. Legs on both sides = in and out (arbitrage, or a route through it).
    by_tx = collections.OrderedDict()
    for g in legs:
        if g.get("side") not in ("buy", "sell") or not isinstance(g.get("usd"), (int, float)):
            continue
        a = by_tx.setdefault((g.get("tx"), g["token"]), {"tx": g.get("tx"), "token": g["token"], "symbol": g.get("symbol"), "buy": 0.0, "sell": 0.0,
                                                          "legs": 0, "dex": collections.Counter(), "ts": 0, "wallet": None, "source": g["source"]})
        a["buy" if g["side"] == "buy" else "sell"] += g["usd"]
        a["legs"] += 1
        a["dex"][g.get("dex")] += g["usd"]
        a["ts"] = max(a["ts"], secs(g.get("ts")) or 0)
        a["wallet"] = a["wallet"] or g.get("wallet")
    trades, in_out = [], []
    for a in by_tx.values():
        if a["buy"] > 0 and a["sell"] > 0:
            in_out.append(a)
            continue
        side = "buy" if a["buy"] > 0 else "sell"
        trades.append({**a, "side": side, "usd": a["buy"] or a["sell"]})
    big = sorted((t for t in trades if t["usd"] >= min_usd), key=lambda t: -t["usd"])
    big_in_out = [a for a in in_out if max(a["buy"], a["sell"]) >= min_usd]

    groups = {}
    for t in big:
        g = groups.setdefault(t["token"], {"symbol": t["symbol"], "token": t["token"], "buys": 0, "sells": 0, "buyUsd": 0.0, "sellUsd": 0.0,
                                           "largest": None, "dex": collections.Counter(), "source": t["source"]})
        g["buys" if t["side"] == "buy" else "sells"] += 1
        g["buyUsd" if t["side"] == "buy" else "sellUsd"] += t["usd"]
        g["dex"].update(t["dex"])
        if g["largest"] is None or t["usd"] > g["largest"]["usd"]:
            g["largest"] = t
    cov = {x["token"]: x for x in coverage}
    by_token = []
    for g in sorted(groups.values(), key=lambda g: -(g["buyUsd"] + g["sellUsd"])):
        tot = g["buyUsd"] + g["sellUsd"]
        share = g["buyUsd"] / tot * 100 if tot else None
        lg = g["largest"]
        by_token.append({
            "symbol": g["symbol"], "token": g["token"], "trades": g["buys"] + g["sells"], "buys": g["buys"], "sells": g["sells"],
            "buyUsd": money(g["buyUsd"]), "sellUsd": money(g["sellUsd"]), "netUsd": money(g["buyUsd"] - g["sellUsd"]),
            "buySharePct": round(share, 1) if share is not None else None,
            "lean": "buying" if share is not None and share >= 65 else "selling" if share is not None and share <= 35 else "mixed",
            "largest": {"side": lg["side"], "usd": money(lg["usd"]), "time": utc(lg["ts"]), "tx": lg["tx"], "link": f"https://arbiscan.io/tx/{lg['tx']}"},
            "dexes": [{"dex": d, "usd": money(u)} for d, u in g["dex"].most_common(3)],
            "readFrom": "token tape" if g["source"] == "tape" else "chain-wide ticker",
            "window": ({"from": cov[g["token"]]["from"], "to": cov[g["token"]]["to"], "minutes": cov[g["token"]]["minutes"]} if g["token"] in cov
                       else ({"from": ticker["from"], "to": ticker["to"], "seconds": ticker["seconds"]} if ticker else None)),
        })
    largest = [{
        "time": utc(t["ts"]), "symbol": t["symbol"], "token": t["token"], "side": t["side"], "usd": money(t["usd"]), "legs": t["legs"],
        "dex": [d for d, _ in t["dex"].most_common()], "wallet": t["wallet"], "tx": t["tx"], "link": f"https://arbiscan.io/tx/{t['tx']}",
    } for t in big[:limit]]

    buy_usd = sum(t["usd"] for t in big if t["side"] == "buy")
    sell_usd = sum(t["usd"] for t in big if t["side"] == "sell")
    notes = [
        f"Each token read: its newest {TAPE_ROWS * pages} trades only, so the busiest tokens cover a few minutes a page and quieter "
        "ones longer (see coverage). This is what is trading now, not the day's total.",
        "A trade = every leg of one transaction in one token, summed: an aggregator often splits one big order across several pools.",
        "wallet = the address Chord attributes the swap to (the account that received it, or the transaction's sender); null = not attributed. "
        "Ticker rows never carry a wallet; none is guessed.",
        "WETH and WBTC are on the board and are read like any token; USDC, USDT0 and USDC.e are the other side of most swaps and are not "
        "read. A dollar token on the board (USDG on 03/12) is read too: its big trades are mostly swaps between dollars.",
    ]
    if floor:
        notes.append(f"Arbitrum trades under ${floor:,} are not indexed.")
    if ticker:
        notes.append(f"The chain-wide ticker adds other tokens, but it is thin: the newest {ticker['printsRead']} prints, at most three per token, "
                     f"covering {ticker['seconds']} seconds.")
    if not_read:
        notes.append("Some tokens could not be read (see notRead): their big trades are missing from this answer.")
    if pr is None:
        notes.append(f"The chain-wide ticker did not answer ({pr_why}): only the tokens in coverage were read.")
    c.out({
        "chain": "Arbitrum One", "chainId": CHAIN_ID, "asOf": utc(time.time()), "minUsd": min_usd,
        "summary": {"bigTrades": len(big), "buys": sum(1 for t in big if t["side"] == "buy"), "sells": sum(1 for t in big if t["side"] == "sell"),
                    "buyUsd": money(buy_usd), "sellUsd": money(sell_usd), "netUsd": money(buy_usd - sell_usd),
                    "buySharePct": round(buy_usd / (buy_usd + sell_usd) * 100, 1) if buy_usd + sell_usd else None,
                    "tradesRead": len(trades) + len(in_out)},
        "byToken": by_token,
        "largestTrades": largest,
        "inAndOutSetAside": {"transactions": len(big_in_out), "grossUsd": money(sum(max(a["buy"], a["sell"]) for a in big_in_out)),
                             "meaning": "transactions that bought and sold the same token (arbitrage bots, or a route passing through it), "
                                        "left out of the flow"},
        "coverage": coverage, "ticker": ticker, "notRead": not_read or None,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
