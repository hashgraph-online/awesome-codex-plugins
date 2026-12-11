#!/usr/bin/env python3
"""Arbitrum Movers Screen (ChordSI): today's biggest movers on Arbitrum One, each with Chord's safety verdict.

usage: arbitrum_movers.py [--sort change|trades|volume] [--limit N] [--min-volume USD] [--all]
  --sort        change (default: the biggest 24h risers with $10,000 or more of volume that rose 1 % or more), trades or volume
  --limit       tokens to list and check, 1 to 15 (default 8). Each checked token is one billable call.
  --min-volume  only tokens with at least this many dollars traded in 24 hours (default: the board's own floor)
  --all         also list tokens Chord's scam screen hides from its boards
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

c.SKILL = "arbitrum-movers"

USAGE = "usage: arbitrum_movers.py [--sort change|trades|volume] [--limit N] [--min-volume USD] [--all]"
CHAIN = "arbitrum"  # chain id 42161, fixed: this skill is Arbitrum One only
CHAIN_ID = 42161
WORKERS = 4        # security reports run four at a time
CALL_TIMEOUT = 25  # seconds for one report; 0.2 to 1.7 s measured on 03/12
MIN_RISE_PCT = 1   # with --sort change, a token must have risen at least this much to count as a riser
FACTS = ("buyTaxPct", "sellTaxPct", "transferTaxPct", "honeypot", "owner", "ownerRenounced", "mintable", "blacklist", "pausable",
         "proxy", "verifiedSource", "holders", "top10Pct", "lpLockedPct", "creatorPct")
VERDICT_NOTE = ("verdict is Chord's word, decided by code from the checks: avoid = it could not be sold, a sell tax of 30% or more, a scam "
                "reading of Chord's tape screen, or a copied ticker; caution = a tax of 5 to 30%, owner powers (mint, blacklist, pause, "
                "upgrade), liquidity one provider can pull, top 10 holders over 60%, unverified source, or another warning; ok = none of "
                "that, two or more sources answered and a sell test passed; unknown = too few sources, or nothing could test a sale. "
                "A vetted token (a chain anchor or a bridged or listed token) can show issuer warnings that do not lower its verdict. "
                "The checks look for known red flags: ok is not proof a token is safe, and an unknown check is not a pass.")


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


def check(addr, sink):
    """One security report → (report or None, reason or None, exit code of the helper or None)."""
    t0 = time.time()
    try:
        d = c.api(f"/v1/security/token/{CHAIN_ID}/{addr}", retries=0, timeout=CALL_TIMEOUT)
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
            why = ("Chord's API asked to slow down (HTTP 429; without a key it checks 10 new tokens every 10 minutes): run again "
                   "in a few minutes, or set CHORD_API_KEY.")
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
         "missingSources": facts.get("missing") or None,
         "reasons": facts.get("reasons") or None, "failed": pick("fail"), "warnings": pick("warn"),
         "unknown": [x.get("label") for x in checks if x.get("status") == "unknown"],
         "passedCount": sum(1 for x in checks if x.get("status") == "pass"), "facts": f,
         "explorer": f"https://arbiscan.io/token/{d.get('address')}" if d.get("address") else None, "seconds": d.get("_seconds")}
    return {k: v for k, v in r.items() if v is not None}


def main(argv):
    pos, opt = c.args_of(argv, flags=("all",))
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == CHAIN_ID):
        c.die(USAGE + "   (this skill is Arbitrum One only: no chain argument)")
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

    params = {"sort": sort, "limit": 200 if min_vol else max(limit, 30) if sort == "change" else limit}
    if show_all:
        params["all"] = 1
    board = c.ok(c.api(f"/v1/chains/{CHAIN}/tokens", params), "Arbitrum token board")
    rows = [t for t in board.get("tokens") or [] if (t.get("volume24h") or 0) >= min_vol]
    risers = None
    if sort == "change":
        # On a calm day the change board runs on into dollar tokens at +0.0x %: those are not movers.
        rows = [t for t in rows if isinstance(t.get("change24hPct"), (int, float)) and t["change24hPct"] >= MIN_RISE_PCT]
        risers = len(rows)
    rows = rows[:limit]
    if not rows:
        c.die("No Arbitrum token matched" + (f" (none with $10,000+ of volume rose {MIN_RISE_PCT} % or more)" if sort == "change" else "")
              + ": lower --min-volume, or try --sort volume.", 2)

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
        r = {"rank": i, "symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "priceUsd": price(t.get("priceUsd")),
             "change24hPct": num(t.get("change24hPct")), "volume24hUsd": num(t.get("volume24h"), 0), "trades24h": t.get("trades24h"),
             "buySharePct": round(buy / (buy + sell) * 100, 1) if buy + sell > 0 else None, "dominantDex": t.get("dominantDex")}
        if isinstance(t.get("screen"), dict):
            s = t["screen"]
            r["boardScreen"] = {"level": s.get("level"), "why": s.get("why"),
                                "meaning": {"scam": "hidden from Chord's boards as a likely scam",
                                            "suspect": "hidden from Chord's rankings (wash trading or a launch sniped by a wallet fleet)"}
                                .get(s.get("level"), "shown on the board with a warning")}
        if d:
            r["safety"] = safety(d)
            v = d.get("verdict")
            by[v if v in by else "notChecked"].append(f"{t.get('symbol')} {t.get('address')}")
        else:
            r["safety"] = {"checked": False, "reason": why}
            by["notChecked"].append(f"{t.get('symbol')} {t.get('address')}")
        tokens.append({k: v for k, v in r.items() if v is not None})

    checked = sum(1 for _, (d, _, _) in zip(rows, results) if d)
    secs = sorted(d["_seconds"] for d, _, _ in results if d)
    notes = []
    if sort == "change":
        notes.append(f"change ranks the biggest 24h risers among tokens with $10,000 or more of volume; only tokens that rose {MIN_RISE_PCT} % or "
                     f"more are listed ({risers} did on this read). A big rise on thin volume is easy to make.")
    if not show_all:
        sc = (board.get("screened") or {}).get("tokens")
        notes.append(f"Chord's scam screen hid {sc} Arbitrum tokens from this board; pass --all to list them too." if sc
                     else "Tokens Chord's scam screen hides are left out; pass --all to list them too.")
    notes.append("The same symbol can be used by several tokens on Arbitrum: name a token by its full address.")
    if any((d or {}).get("partial") for d, _, _ in results):
        notes.append("partial = a source of the report did not answer (missingSources names it): fewer checks ran, so say so.")
    if by["notChecked"]:
        notes.append("Some tokens were not checked (see safety.reason): say so, and never treat them as passing.")
    c.out({
        "chain": "Arbitrum One", "chainId": CHAIN_ID, "sort": sort, "window": "last 24 hours", "asOf": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "minVolumeUsd": min_vol or None, "includesHidden": show_all,
        "summary": {"listed": len(rows), "checked": checked, **{k: v for k, v in by.items() if v}},
        "verdictNote": VERDICT_NOTE,
        "tokens": tokens,
        "billableCalls": 1 + checked,
        "slowestReportSeconds": secs[-1] if secs else None,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
