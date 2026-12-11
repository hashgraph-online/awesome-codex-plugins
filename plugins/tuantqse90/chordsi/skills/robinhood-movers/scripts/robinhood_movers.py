#!/usr/bin/env python3
"""Robinhood Chain Movers Screen (ChordSI): today's biggest movers on Robinhood Chain, each with Chord's safety verdict.

usage: robinhood_movers.py [--sort change|trades|volume] [--limit N] [--min-volume USD] [--all] [--listed-only]
  --sort         change (default: the biggest 24h risers with $10,000 or more of volume), trades or volume
  --limit        tokens to list and check, 1 to 15 (default 8). Each checked token is one billable call.
  --min-volume   only tokens with at least this many dollars traded in 24 hours (with change: at least $10,000)
  --all          also list tokens Chord's scam screen hides from its boards
  --listed-only  leave out tokens that are not on Chord's Robinhood Chain list
"""
import concurrent.futures as cf
import io
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-movers"

USAGE = "usage: robinhood_movers.py [--sort change|trades|volume] [--limit N] [--min-volume USD] [--all] [--listed-only]"
EXPLORER = "https://robinhoodchain.blockscout.com/address/"
WORKERS = 4         # security reports run four at a time
CALL_TIMEOUT = 25   # seconds for one report
CHANGE_FLOOR = 10_000  # the change order ranks tokens with this many dollars of 24 h volume or more
FACTS = ("buyTaxPct", "sellTaxPct", "transferTaxPct", "honeypot", "owner", "ownerRenounced", "mintable", "blacklist", "pausable",
         "proxy", "verifiedSource", "holders", "top10Pct", "lpLockedPct", "creatorPct")
VERDICT_NOTE = ("verdict is Chord's word, decided by code from the checks: avoid = it could not be sold, a sell tax of 30% or more, a scam "
                "reading of Chord's tape screen, or a copied ticker; caution = a tax of 5 to 30%, owner powers (mint, blacklist, pause, "
                "upgrade), liquidity one provider can pull, top 10 holders over 60%, unverified source, or another warning; ok = none of "
                "that, two or more sources answered and a sell test passed; unknown = too few sources, or nothing could test a sale "
                "(on Robinhood Chain often because Chord has no route to buy the token with USDG). A vetted token (Robinhood's stock "
                "tokens, bridged tokens, the chain's anchors) can show issuer warnings that do not lower its verdict. The checks look "
                "for known red flags: ok is not proof a token is safe, and an unknown check is not a pass.")


class ThreadSink(io.TextIOBase):
    """stderr that keeps what each thread wrote apart, so a failed report can be told from the others."""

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


def price(v):
    return float(f"{v:.6g}") if isinstance(v, (int, float)) else None


def num(v, dp=2):
    return round(v, dp) if isinstance(v, (int, float)) else None


def soft(path, params=None):
    """A call whose failure leaves its part out instead of stopping the run. A payment stop (exit 4) still stops it."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, params, retries=0, timeout=CALL_TIMEOUT)
    except SystemExit as e:
        sys.stderr = old
        if e.code == 4:
            print(buf.getvalue(), file=sys.stderr, end="")
            sys.exit(4)
        return None
    finally:
        sys.stderr = old
    return d if isinstance(d, dict) and "__http_error__" not in d else None


def stock_book():
    """Robinhood's stock tokens (GET /v1/rh/stocks, free) → ({address: name}, {TICKER: address}). Empty when it did not answer."""
    st = soft("/v1/rh/stocks") or {}
    by_addr, by_sym = {}, {}
    for s in st.get("stocks") or []:
        a = (s.get("address") or "").lower()
        if a:
            by_addr[a] = (s.get("name") or s.get("symbol") or "").replace(" • Robinhood Token", "")
            by_sym[(s.get("symbol") or "").upper()] = a
    return by_addr, by_sym


def stock_word(addr, sym, book):
    by_addr, by_sym = book
    a = (addr or "").lower()
    if a in by_addr:
        return f"Robinhood's stock token: {by_addr[a]}"
    other = by_sym.get((sym or "").upper())
    if other and other != a:
        return (f"not Robinhood's stock token: it only uses the ticker {sym}, which Robinhood's stock token at {other} also uses")
    return None


def check(addr, sink):
    """One security report → (report or None, reason or None, exit code of the helper or None)."""
    t0 = time.time()
    try:
        d = c.api(f"/v1/security/token/4663/{addr}", retries=0, timeout=CALL_TIMEOUT)
    except SystemExit as e:
        said = sink.take()
        if e.code == 4:
            return None, said, 4
        detail = None
        try:
            detail = (json.loads(said.strip().splitlines()[-1]).get("detail") or {})
        except (ValueError, IndexError, AttributeError):
            pass
        st = detail.get("status") if isinstance(detail, dict) else None
        if st == 429:
            why = ("Chord's API asked to slow down (HTTP 429; without a key one address builds at most 10 new reports every 10 "
                   "minutes): run again later, or set CHORD_API_KEY.")
        elif isinstance(st, int):
            why = f"the safety report did not answer (HTTP {st}): run again in a minute."
        else:
            why = f"no answer within {CALL_TIMEOUT} s (or the network failed): run again in a minute."
        return None, why, e.code
    sink.take()
    if isinstance(d, dict) and "__http_error__" in d:
        return None, f"the safety report refused this token: {d.get('message') or d.get('error')}", None
    d["_seconds"] = round(time.time() - t0, 1)
    return d, None, None


def safety(d):
    checks = d.get("checks") or []
    pick = lambda st: [{"check": x.get("label"), "detail": x.get("detail"), "source": x.get("source")} for x in checks if x.get("status") == st]
    facts = d.get("facts") or {}
    sim = facts.get("simulation") if isinstance(facts.get("simulation"), dict) else None
    f = {k: facts.get(k) for k in FACTS if facts.get(k) is not None}
    if sim:
        f["simulation"] = {k: sim.get(k) for k in ("status", "usd", "anchor", "buyTaxPct", "sellTaxPct", "roundTripLossPct", "returnedUsd")
                           if sim.get(k) is not None}
    r = {"verdict": d.get("verdict"), "score": d.get("score"), "partial": d.get("partial"), "vetted": d.get("vetted"),
         "reasons": facts.get("reasons") or None, "failed": pick("fail"), "warnings": pick("warn"),
         "unknown": [x.get("label") for x in checks if x.get("status") == "unknown"],
         "passedCount": sum(1 for x in checks if x.get("status") == "pass"), "facts": f,
         "explorer": EXPLORER + d["address"] if d.get("address") else None, "seconds": d.get("_seconds")}
    return {k: v for k, v in r.items() if v is not None}


def main(argv):
    pos, opt = c.args_of(argv, flags=("all", "listed-only"))
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 4663):
        c.die(USAGE + "   (this skill is Robinhood Chain only: no chain argument)")
    sort = opt.get("sort", "change")
    if sort not in ("change", "trades", "volume"):
        c.die("--sort must be change, trades or volume")
    try:
        limit = int(opt.get("limit", 8))
        min_vol = float(opt.get("min-volume", 0))
    except ValueError:
        c.die("--limit must be a whole number and --min-volume a number of dollars")
    if not 1 <= limit <= 15:
        c.die("--limit must be 1 to 15 (each checked token is one billable call)")
    if min_vol < 0:
        c.die("--min-volume must be 0 or more")
    show_all = bool(opt.get("all"))
    listed_only = bool(opt.get("listed-only"))

    # The change order on Robinhood Chain has no volume floor of its own (dust launches lead it with moves of a billion
    # percent), so the script reads the 200 biggest moves and keeps those with $10,000 or more traded.
    floor = max(min_vol, CHANGE_FLOOR) if sort == "change" else min_vol
    params = {"sort": sort, "limit": 200 if (floor or sort == "change") else limit}
    if not listed_only:
        params["includeUnlisted"] = 1
    if show_all:
        params["all"] = 1
    board = c.ok(c.api("/v1/rh/tokens", params), "Robinhood Chain token board")
    rows = [t for t in board.get("tokens") or [] if (t.get("volume24h") or 0) >= floor]
    if sort == "change":
        rows = [t for t in rows if isinstance(t.get("change24hPct"), (int, float)) and t["change24hPct"] > 0]
    rows = rows[:limit]
    if not rows:
        c.die("No Robinhood Chain token matched: lower --min-volume, or try --sort volume.", 2)
    book = stock_book()

    sink, old = ThreadSink(), sys.stderr
    sys.stderr = sink
    try:
        with cf.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            results = list(pool.map(lambda t: check(t["address"], sink), rows))
    finally:
        sys.stderr = old
    paid = next((r for r in results if r[2] == 4), None)
    if paid:
        print(paid[1], file=sys.stderr, end="")
        sys.exit(4)

    tokens, by = [], {"avoid": [], "caution": [], "unknown": [], "ok": [], "notChecked": []}
    for i, (t, (d, why, _)) in enumerate(zip(rows, results), 1):
        buy, sell = t.get("buyVolume24h") or 0, t.get("sellVolume24h") or 0
        sc = t.get("screen") if isinstance(t.get("screen"), dict) else None
        sym = t.get("symbol") or (d or {}).get("symbol") or (sc or {}).get("symbol")
        r = {"rank": i, "symbol": sym, "name": t.get("name") or (d or {}).get("name"), "address": t.get("address"),
             "listed": t.get("listed"), "stock": stock_word(t.get("address"), sym, book),
             "priceUsd": price(t.get("priceUsd")), "change24hPct": num(t.get("change24hPct")), "volume24hUsd": num(t.get("volume24h"), 0),
             "trades24h": t.get("trades24h"), "traders": t.get("traders"),
             "buySharePct": round(buy / (buy + sell) * 100, 1) if buy + sell > 0 else None}
        if not t.get("listed"):
            r["unlisted"] = "not on Chord's Robinhood Chain list" + ("" if sym else ": no symbol known; name it by its address")
        if sc:
            r["boardScreen"] = {"level": sc.get("level"), "why": sc.get("why"),
                                "meaning": "hidden from Chord's boards as a likely scam" if sc.get("level") == "scam" else
                                           "hidden from rankings" if sc.get("level") == "suspect" else "shown with a warning"}
        name = f"{sym or 'unnamed'} {t.get('address')}"
        if d:
            r["safety"] = safety(d)
            v = d.get("verdict")
            by[v if v in by else "notChecked"].append(name)
        else:
            r["safety"] = {"checked": False, "reason": why}
            by["notChecked"].append(name)
        tokens.append({k: v for k, v in r.items() if v is not None})

    checked = sum(1 for _, (d, _, _) in zip(rows, results) if d)
    secs = sorted(d["_seconds"] for d, _, _ in results if d)
    notes = []
    if sort == "change":
        notes.append(f"change ranks the biggest 24h risers among tokens with ${floor:,.0f} or more of volume; a big rise on thin volume is "
                     "easy to make. A token launched in the last 24 hours has no 24 h change and cannot show up here: use --sort volume.")
    if not show_all:
        sc = (board.get("screened") or {}).get("tokens")
        notes.append(f"Chord's scam screen hid {sc} Robinhood Chain tokens from this board; pass --all to list them too." if sc
                     else "Tokens Chord's scam screen hides are left out; pass --all to list them too.")
    if not listed_only:
        notes.append("Tokens not on Chord's Robinhood Chain list are included (most memes are not on it); their symbol comes from the "
                     "security report.")
    notes.append("The same symbol is often used by several tokens on Robinhood Chain, including Robinhood's stock tickers: name a token "
                 "by its full address and say whether it is Robinhood's stock token (`stock`).")
    notes.append("traders counts the wallets the index has matched so far: Robinhood Chain matches swaps to their wallets a few hours "
                 "after they land, so the newest hours are missing from it.")
    if by["notChecked"]:
        notes.append("Some tokens were not checked (see safety.reason): say so, and never treat them as passing.")
    c.out({
        "chain": "Robinhood Chain", "chainId": 4663, "sort": sort, "window": "last 24 hours",
        "asOf": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "minVolumeUsd": floor or None, "includesHidden": show_all, "includesUnlisted": not listed_only,
        "summary": {"listed": len(rows), "checked": checked, **{k: v for k, v in by.items() if v}},
        "verdictNote": VERDICT_NOTE,
        "tokens": tokens,
        "billableCalls": 1 + checked,
        "slowestReportSeconds": secs[-1] if secs else None,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
