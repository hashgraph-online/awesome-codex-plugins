#!/usr/bin/env python3
"""Robinhood Chain Big Trades (ChordSI): where the big money is going on Robinhood Chain right now.

Reads the newest trades of Robinhood Chain's most traded tokens, sums each transaction's legs in one token into one trade (an
aggregator splits a big order across pools), sets aside transactions that bought and sold the same token (arbitrage, or a route
passing through it), and groups the big ones by token: buy against sell dollars, count, the largest trade and the venues. Then
the largest single trades with their transaction links, each token marked as Robinhood's stock token or not.

usage: robinhood_big_trades.py [--min-usd N] [--limit N] [--tokens K] [--pages P]
  --min-usd  smallest trade counted, in dollars (default 1000)
  --limit    rows in the list of largest trades (default 10, max 50)
  --tokens   how many of the chain's most traded tokens to read (default 5, max 10)
  --pages    pages of 100 trades read per token, 1 to 5 (default 2): more pages reach further back. One call per page.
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

c.SKILL = "robinhood-big-trades"

USAGE = "usage: robinhood_big_trades.py [--min-usd N] [--limit N] [--tokens K] [--pages P]"
TX_LINK = "https://robinhoodchain.blockscout.com/tx/"
WORKERS = 4
CALL_TIMEOUT = 25
TAPE_ROWS = 100   # the most one read of a token's tape returns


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
    rows, calls = [], 0
    for p in range(1, pages + 1):
        # chain=4663 is not read by the route today (it reads the token's own tape by address); it is sent so the call
        # stays right if the route ever serves the same address on two chains.
        d, why, code = fetch(f"/v1/tokens/trades/{addr}", {"chain": 4663, "limit": TAPE_ROWS, "page": p}, sink)
        if d is None:
            return (rows or None), why, code, calls
        calls += 1
        page = d.get("trades") or []
        rows += page
        if len(page) < TAPE_ROWS:
            break
    return rows, None, None, calls


def stock_book(sink):
    """Robinhood's stock tokens (GET /v1/rh/stocks, free) → (({address: name}, {TICKER: address}), payment stop text or None).
    Empty maps when it did not answer."""
    d, said, code = fetch("/v1/rh/stocks", None, sink)
    if code == 4:
        return ({}, {}), said
    by_addr, by_sym = {}, {}
    for s in (d or {}).get("stocks") or []:
        a = (s.get("address") or "").lower()
        if a:
            by_addr[a] = (s.get("name") or s.get("symbol") or "").replace(" • Robinhood Token", "")
            by_sym[(s.get("symbol") or "").upper()] = a
    return (by_addr, by_sym), None


def stock_word(addr, sym, book):
    by_addr, by_sym = book
    a = (addr or "").lower()
    if a in by_addr:
        return f"Robinhood's stock token: {by_addr[a]}"
    other = by_sym.get((sym or "").upper())
    if other and other != a:
        return f"not Robinhood's stock token: it only uses the ticker {sym}, which Robinhood's stock token at {other} also uses"
    return None


def main(argv):
    pos, opt = c.args_of(argv)
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 4663):
        c.die(USAGE + "   (this skill is Robinhood Chain only: no chain argument)")
    try:
        min_usd = float(opt.get("min-usd", 1000))
        limit = int(opt.get("limit", 10))
        k = int(opt.get("tokens", 5))
        pages = int(opt.get("pages", 2))
    except ValueError:
        c.die("--min-usd must be a number of dollars; --limit, --tokens and --pages whole numbers")
    if not 10 <= min_usd <= 10_000_000:
        c.die("--min-usd must be 10 to 10,000,000")
    if not 1 <= limit <= 50:
        c.die("--limit must be 1 to 50")
    if not 1 <= k <= 10:
        c.die("--tokens must be 1 to 10 (each page of a token read is one billable call)")
    if not 1 <= pages <= 5:
        c.die("--pages must be 1 to 5 (each page of a token is one billable call)")

    board = c.ok(c.api("/v1/rh/tokens", {"sort": "volume", "limit": k, "includeUnlisted": 1}), "Robinhood Chain token board")
    top = board.get("tokens") or []
    if not top:
        c.die("Chord's Robinhood Chain board came back empty: try again in a minute.", 1)

    sink, old = ThreadSink(), sys.stderr
    sys.stderr = sink
    try:
        with cf.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            jobs = [pool.submit(read_tape, t["address"], pages, sink) for t in top]
            book_job = pool.submit(stock_book, sink)
            tapes = [f.result() for f in jobs]
            book, book_paid = book_job.result()
    finally:
        sys.stderr = old
    paid = next((r[1] for r in tapes if r[2] == 4), None) or book_paid
    if paid:
        print(paid, file=sys.stderr, end="")
        sys.exit(4)

    calls = 1 + sum(r[3] for r in tapes)
    legs, seen = [], set()
    coverage, not_read = [], []
    for t, (rows, why, _, _) in zip(top, tapes):
        sym = t.get("symbol") or ((t.get("screen") or {}).get("symbol") if isinstance(t.get("screen"), dict) else None)
        if rows is None:
            not_read.append({"symbol": sym, "token": t.get("address"), "reason": why})
            continue
        ts = [secs(r.get("ts")) for r in rows if isinstance(r.get("ts"), (int, float))]
        coverage.append({"symbol": sym, "token": t.get("address"), "stock": stock_word(t.get("address"), sym, book),
                         "tradesRead": len(rows), "withWallet": sum(1 for r in rows if r.get("wallet")),
                         "from": utc(min(ts)) if ts else None, "to": utc(max(ts)) if ts else None,
                         "minutes": round((max(ts) - min(ts)) / 60, 1) if ts else None,
                         **({"partial": f"a later page failed ({why})"} if why else {})})
        for r in rows:
            key = (r.get("tx"), r.get("logIndex"), t["address"])
            if key in seen:
                continue
            seen.add(key)
            legs.append({**r, "token": t["address"], "symbol": sym})
    if not legs:
        c.die("No Robinhood Chain trade could be read right now: try again in a minute.", 1)

    # One transaction's legs in one token = one trade. Legs on both sides = in and out (arbitrage, or a route through it).
    by_tx = collections.OrderedDict()
    for g in legs:
        if g.get("side") not in ("buy", "sell") or not isinstance(g.get("usd"), (int, float)):
            continue
        a = by_tx.setdefault((g.get("tx"), g["token"]), {"tx": g.get("tx"), "token": g["token"], "symbol": g.get("symbol"), "buy": 0.0, "sell": 0.0,
                                                          "legs": 0, "dex": collections.Counter(), "ts": 0, "wallet": None})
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
                                           "largest": None, "dex": collections.Counter()})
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
        r = {
            "symbol": g["symbol"], "token": g["token"], "stock": stock_word(g["token"], g["symbol"], book),
            "trades": g["buys"] + g["sells"], "buys": g["buys"], "sells": g["sells"],
            "buyUsd": money(g["buyUsd"]), "sellUsd": money(g["sellUsd"]), "netUsd": money(g["buyUsd"] - g["sellUsd"]),
            "buySharePct": round(share, 1) if share is not None else None,
            "lean": "buying" if share is not None and share >= 65 else "selling" if share is not None and share <= 35 else "mixed",
            "largest": {"side": lg["side"], "usd": money(lg["usd"]), "time": utc(lg["ts"]), "tx": lg["tx"], "link": TX_LINK + str(lg["tx"])},
            "dexes": [{"dex": d, "usd": money(u)} for d, u in g["dex"].most_common(3)],
            "window": ({"from": cov[g["token"]]["from"], "to": cov[g["token"]]["to"], "minutes": cov[g["token"]]["minutes"]}
                       if g["token"] in cov else None),
        }
        by_token.append({k2: v for k2, v in r.items() if v is not None})
    largest = [{k2: v for k2, v in {
        "time": utc(t["ts"]), "symbol": t["symbol"], "token": t["token"], "stock": stock_word(t["token"], t["symbol"], book),
        "side": t["side"], "usd": money(t["usd"]), "legs": t["legs"], "dex": [d for d, _ in t["dex"].most_common()],
        "wallet": t["wallet"], "tx": t["tx"], "link": TX_LINK + str(t["tx"]),
    }.items() if v is not None or k2 == "wallet"} for t in big[:limit]]

    buy_usd = sum(t["usd"] for t in big if t["side"] == "buy")
    sell_usd = sum(t["usd"] for t in big if t["side"] == "sell")
    read_n = sum(x["tradesRead"] for x in coverage)
    with_w = sum(x["withWallet"] for x in coverage)
    notes = [
        f"Each token read: its newest {TAPE_ROWS * pages} trades only, so the busiest tokens (WETH, Robinhood's NVDA) cover a minute or "
        "less a page and quieter ones longer (see coverage). This is what is trading now, not the day's total.",
        "A trade = every leg of one transaction in one token, summed: an aggregator often splits one big order across several pools.",
        "Robinhood Chain has no minimum trade size: every priced swap is on the tape.",
        f"wallet = the address Chord matched the swap to; null = not matched yet. Robinhood Chain matches a swap to its wallet a few "
        f"hours after it lands, so the newest trades rarely carry one ({with_w} of the {read_n} trades read did). None is guessed.",
        "Several tokens use one ticker on Robinhood Chain, including Robinhood's stock tickers: name each by its address and read `stock`.",
    ]
    if not_read:
        notes.append("Some tokens could not be read (see notRead): their big trades are missing from this answer.")
    c.out({
        "chain": "Robinhood Chain", "chainId": 4663, "asOf": utc(time.time()), "minUsd": min_usd,
        "summary": {"bigTrades": len(big), "buys": sum(1 for t in big if t["side"] == "buy"), "sells": sum(1 for t in big if t["side"] == "sell"),
                    "buyUsd": money(buy_usd), "sellUsd": money(sell_usd), "netUsd": money(buy_usd - sell_usd),
                    "buySharePct": round(buy_usd / (buy_usd + sell_usd) * 100, 1) if buy_usd + sell_usd else None,
                    "tradesRead": len(trades) + len(in_out), "legsRead": read_n},
        "byToken": by_token,
        "largestTrades": largest,
        "inAndOutSetAside": {"transactions": len(big_in_out), "grossUsd": money(sum(max(a["buy"], a["sell"]) for a in big_in_out)),
                             "meaning": "transactions that bought and sold the same token (arbitrage bots, or a route passing through it), "
                                        "left out of the flow"},
        "coverage": coverage, "notRead": not_read or None,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
