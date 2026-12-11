#!/usr/bin/env python3
"""Arbitrum Smart Buys (ChordSI): what Arbitrum One's 100 most profitable wallets of the last 24 hours bought and sold lately.

Reads Chord's list of the tokens the trader board's top 100 (by realized profit) net bought and net sold in the last 1, 4 or 12
hours, with their biggest buyers and sellers, their board ranks and Chord's scam screen tag of each token. For the three tokens
most of them bought, the red-flag check: the screen's tag when it flags the token, else Chord's security report (one call each).

usage: arbitrum_smart_buys.py [--window 1h|4h|12h] [--limit N] [--no-check]
  --window    how far back to read their trades: 1h, 4h (default) or 12h
  --limit     tokens per list (bought, sold), 1 to 30 (default 10)
  --no-check  skip the security reports of the top 3 bought tokens (up to 3 calls saved; the screen's tags stay)
"""
import io
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "arbitrum-smart-buys"

USAGE = "usage: arbitrum_smart_buys.py [--window 1h|4h|12h] [--limit N] [--no-check]"
CHAIN = "arbitrum"  # chain id 42161, fixed: this skill is Arbitrum One only
CHAIN_ID = 42161
WINDOWS = {"1h": "last hour", "4h": "last 4 hours", "12h": "last 12 hours"}
CHECKS = 3           # red-flag checks: the top 3 bought tokens only
CALL_TIMEOUT = 25    # seconds for one red-flag check; about 1 to 2 s measured on 03/12
LIST_TIMEOUT = 60    # the lists read the board first; a cold board took 5 to 11 s on 03/12
FIELDS = {
    "summary.tokensBought / tokensSold": "tokens in Chord's two lists (it keeps 30 a side); netBoughtUsd / netSoldUsd add up all of them",
    "buyers / sellers": "how many of the top 100 wallets bought / sold the token in the window (one wallet can do both)",
    "boughtUsd / soldUsd / netUsd": "their dollars in the window; netUsd = bought - sold",
    "screen": "Chord's scam screen of the token, said first: 'flagged scam' or 'flagged suspect' (both left out of every PnL on the "
              "board) or 'flagged warn', with why; 'not flagged' = no tag, which is also what a missing screen reading looks like",
    "topBuyers / topSellers": "the biggest buyers / sellers among them (up to 5): wallet, boardRank (its place by realized profit "
                              "over its own last 24 h), boughtUsd / soldUsd",
    "oneWallet": "true = one top wallet's trade only, not a crowd",
    "lastTrade": "their newest trade of it, UTC",
}


def utc(t, zone=" UTC"):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(t / 1000 if t > 1e11 else t)) + zone


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def coverage(d):
    """walletCoverage → the share of the window's traded dollars whose trader Chord knows, with a line to say."""
    wc = d.get("walletCoverage")
    if not isinstance(wc, dict) or not isinstance(wc.get("pct"), (int, float)):
        return None
    return {"pct": wc["pct"], "tradeUsd": usd(wc.get("tradeUsd")), "withWalletUsd": usd(wc.get("withWalletUsd")),
            "line": f"Wallets known for {wc['pct']:g} % of the traded dollars in the window; trades with no known wallet are in no figure."}


def soft(path, params=None):
    """A call that must not stop the run → (answer or None, what went wrong or None). A payment stop (exit 4) still stops it."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, params, retries=0, timeout=CALL_TIMEOUT)
    except SystemExit as e:
        sys.stderr = old
        if e.code == 4:
            print(buf.getvalue(), file=sys.stderr, end="")
            sys.exit(4)
        if '"status": 429' in buf.getvalue():
            return None, ("Chord's API asked to slow down (HTTP 429; without a key it checks 10 new tokens every 10 minutes): "
                          "run again in a few minutes, or set CHORD_API_KEY")
        return None, f"no answer within {CALL_TIMEOUT} s (or the API was busy): run again in a minute"
    finally:
        sys.stderr = old
    if isinstance(d, dict) and "__http_error__" in d:
        return None, d.get("message") or d.get("error") or f"HTTP {d['__http_error__']}"
    return d, None


def screen_of(t):
    """The scam screen's tag in words → (text, level or None)."""
    sc = t.get("screen")
    if not isinstance(sc, dict) or not sc.get("level"):
        return "not flagged", None
    why = "; ".join(str(x) for x in sc.get("why") or [] if x) or ", ".join(sc.get("reasons") or []) or "no reason given"
    return f"flagged {sc['level']}: {why}", sc["level"]


def over_100(detail):
    """True when a check's detail states a share above 100 %: a figure that cannot be right (a source misread the supply)."""
    return any(float(x) > 100 for x in re.findall(r"(\d+(?:\.\d+)?(?:e[+-]?\d+)?)%", str(detail or "")))


def red_flags(t, report):
    """Known red flags found / none found for one token, never a word about safety → (entry, billable call made)."""
    base = {"symbol": t.get("symbol"), "token": t.get("token"), "explorer": f"https://arbiscan.io/token/{t.get('token')}"}
    text, level = screen_of(t)
    if level in ("scam", "suspect"):
        return {**base, "result": "known red flags found", "from": "Chord's scam screen (no security report run)", "screen": text}, False
    if not report:
        return {**base, "result": "not checked (--no-check)", "screen": text}, False
    d, why = soft(f"/v1/security/token/{CHAIN_ID}/{t.get('token')}")
    if d is None:
        return {**base, "result": f"not checked: {why}", "screen": text}, False
    checks = d.get("checks") or []
    pick = lambda st: [{"check": x.get("label"), "detail": x.get("detail")} for x in checks if x.get("status") == st]
    failed, warned = pick("fail"), pick("warn")
    unknown = [x.get("label") for x in checks if x.get("status") == "unknown"]
    broken = [x["check"] for x in failed + warned if over_100(x.get("detail"))]
    v = d.get("verdict")
    if not failed and warned and len(broken) == len(warned) and v in ("avoid", "caution"):
        result = (f"unclear: Chord's verdict is {v} only because of a share above 100 % of supply, which cannot be right "
                  "(a source misread the token); no other red flag found")
    elif failed or v in ("avoid", "caution"):
        result = "known red flags found"
    elif v == "ok":
        result = "none found"
    else:
        result = "no red flag found, but too few checks could be run to say more"
    facts = d.get("facts") or {}
    r = {**base, "result": result, "from": "Chord's security report", "screen": text, "chordVerdict": v,
         "failed": failed or None, "warnings": warned or None,
         "notChecked": unknown or None, "reasons": facts.get("reasons") or None,
         "brokenFigures": {"checks": broken, "said": "these checks state a share above 100 % of supply: the figure cannot be "
                           "right, do not repeat it"} if broken else None,
         "vetted": "a chain anchor or a bridged or listed token: issuer warnings do not lower its verdict" if d.get("vetted") else None,
         "partial": (f"a source did not answer ({', '.join(facts.get('missing') or []) or 'unnamed'})") if d.get("partial") else None}
    return {k: v for k, v in r.items() if v is not None}, True


def people(xs, key):
    return [{"wallet": x.get("wallet"), "boardRank": x.get("rank") or None, key: usd(x.get(key))} for x in xs or []]


def row(t):
    r = {
        "symbol": t.get("symbol"), "token": t.get("token"), "screen": screen_of(t)[0],
        "buyers": t.get("buyers"), "sellers": t.get("sellers"),
        "boughtUsd": usd(t.get("boughtUsd")), "soldUsd": usd(t.get("soldUsd")), "netUsd": usd(t.get("netUsd")),
        "trades": t.get("trades"), "lastTrade": utc(t.get("lastTs"), ""),
        "topBuyers": people(t.get("topBuyers"), "boughtUsd") or None,
        "topSellers": people(t.get("topSellers"), "soldUsd") or None,
        "oneWallet": True if t.get("buyers") == 1 and (t.get("netUsd") or 0) > 0 or t.get("sellers") == 1 and (t.get("netUsd") or 0) < 0 else None,
    }
    return {k: v for k, v in r.items() if v is not None}


def main(argv):
    pos, opt = c.args_of(argv, flags=("no-check",))
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == CHAIN_ID):
        c.die(USAGE + "   (this skill is Arbitrum One only: no chain argument)")
    window = str(opt.get("window", "4h")).lower()
    if window not in WINDOWS:
        c.die("--window must be 1h, 4h or 12h")
    try:
        limit = int(opt.get("limit", 10))
    except ValueError:
        c.die("--limit must be a whole number")
    if not 1 <= limit <= 30:
        c.die("--limit must be 1 to 30")
    check = not opt.get("no-check")

    d = c.ok(c.api(f"/v1/chains/{CHAIN}/traders/buys", {"window": window}, timeout=LIST_TIMEOUT), "Arbitrum top traders' buys")
    calls = 1
    buying, selling = d.get("buying") or [], d.get("selling") or []
    src, win = d.get("from") or {}, d.get("window") or {}

    flags = []
    for t in buying[:CHECKS]:
        f, counted = red_flags(t, check)
        flags.append(f)
        calls += 1 if counted else 0

    one = sum(1 for t in buying[:limit] if t.get("buyers") == 1)
    one_sold = sum(1 for t in selling[:limit] if t.get("sellers") == 1)
    tagged = lambda xs: sum(1 for t in xs[:limit] if screen_of(t)[1] in ("scam", "suspect"))
    # The same few wallets can be the buyers of many rows: a buyer count is wallets per token, not a crowd across tokens.
    seen, rank_of = {}, {}
    for t in buying[:limit]:
        for b in t.get("topBuyers") or []:
            seen.setdefault(b.get("wallet"), []).append(t.get("symbol"))
            rank_of[b.get("wallet")] = b.get("rank") or None
    repeat = sorted(({"wallet": w, "boardRank": rank_of[w], "rows": len(v), "tokens": v} for w, v in seen.items() if len(v) >= 3),
                    key=lambda x: (-x["rows"], x["boardRank"] or 999))
    floor = (d.get("ingestFloor") or {}).get("minTradeUsd")
    floor = floor if isinstance(floor, (int, float)) and floor > 0 else None
    cov = coverage(d)
    notes = [
        "Past profit says nothing about the next trade. These wallets made the most in the last 24 hours; what they buy now is not a "
        "signal to copy and not advice to buy or sell anything.",
        f"The wallets: the trader board's top {src.get('wallets', 100)} by realized profit over their own last 24 hours (bots and wash "
        "pools left out). The trades: theirs in the window, wash pools left out.",
        "WETH, USDC, USDT0 and USDC.e are left out (a swap into them is ETH or cash, not a position); WBTC, cbBTC, wstETH, ARB and "
        "other dollar tokens such as USDG are not, so they can show up.",
        "buying = tokens they net bought, most buyers first; selling = tokens they net sold, most sellers first. A row can have both "
        "buyers and sellers: netUsd says which way the money went.",
        "The wallets' board profit leaves out tokens Chord's scam screen flags (scam or suspect) and returns over 1,000x cost; their "
        "trades in such tokens still show here, tagged in screen.",
        "redFlags covers the top 3 bought tokens: a token the scam screen flags scam or suspect is 'known red flags found' with its "
        "why, no further call; any other gets Chord's security report (a sell simulation, owner powers, GoPlus, the tape screen). "
        "'known red flags found' = verdict avoid or caution, or a check failed; 'none found' = verdict ok (warnings can still be "
        "listed) and is not proof a token is safe; 'unclear' = the verdict rests only on a share above 100 % of supply "
        "(brokenFigures), which cannot be right; notChecked = checks no source could answer, never a pass.",
    ]
    if cov:
        notes.append(cov["line"])
    if floor:
        notes.append(f"Arbitrum indexes only trades of ${floor:,} or more here: small trades are missing, so a wallet that sold in "
                     f"pieces under ${floor:,} looks like it still holds.")
    c.out({
        "chain": "Arbitrum One", "chainId": CHAIN_ID, "window": WINDOWS[window],
        "from": utc(win.get("fromTs")), "to": utc(win.get("toTs")),
        "followed": {"wallets": src.get("wallets"), "picked": "the trader board's top wallets by realized profit over their own last 24 hours",
                     "boardAsOf": utc(src.get("boardUpdatedAt")), "activeInWindow": d.get("activeWallets")},
        "walletCoverage": cov,
        "summary": {k: v for k, v in {
            "tokensBought": len(buying), "tokensSold": len(selling),
            "netBoughtUsd": usd(sum(t.get("netUsd") or 0 for t in buying)), "netSoldUsd": usd(-sum(t.get("netUsd") or 0 for t in selling)),
            "boughtByOneWalletOnly": f"{one} of the {min(limit, len(buying))} bought tokens shown" if buying else None,
            "soldByOneWalletOnly": f"{one_sold} of the {min(limit, len(selling))} sold tokens shown" if selling else None,
            "screenFlagged": f"{tagged(buying)} bought and {tagged(selling)} sold tokens shown are flagged scam or suspect",
            "sameBuyersOnManyRows": {
                "said": f"{len(repeat)} wallet(s) are among the top buyers of 3 or more of the bought tokens shown: those rows' "
                        "buyer counts are largely the same wallets, not separate crowds",
                "wallets": repeat} if repeat else None,
        }.items() if v is not None},
        "fields": FIELDS,
        "buying": [row(t) for t in buying[:limit]],
        "selling": [row(t) for t in selling[:limit]],
        "redFlags": flags or None,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
