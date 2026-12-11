#!/usr/bin/env python3
"""Robinhood Chain Smart Buys (ChordSI): what Robinhood Chain's 100 most profitable wallets of the last 24 hours bought and sold.

Reads Chord's list of the tokens the trader board's top 100 (by realized profit) net bought and net sold in the last 1, 4 or 12
hours, with their biggest buyers and sellers, their board ranks and Chord's scam screen tag of each token. For the three tokens
most of them bought, the red-flag check: the screen's tag when it flags the token, else Chord's security report (one call each).
Says how much of the window's trading is matched to a wallet yet: Robinhood Chain matches a swap to its wallet a few hours after
it lands, so the default window is 12 hours.

usage: robinhood_smart_buys.py [--window 1h|4h|12h] [--limit N] [--no-check]
  --window    how far back to read their trades: 1h, 4h or 12h (default: shorter windows are mostly not matched to wallets yet)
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

c.SKILL = "robinhood-smart-buys"

USAGE = "usage: robinhood_smart_buys.py [--window 1h|4h|12h] [--limit N] [--no-check]"
EXPLORER = "https://robinhoodchain.blockscout.com/address/"
WINDOWS = {"1h": "last hour", "4h": "last 4 hours", "12h": "last 12 hours"}
CHECKS = 3           # red-flag checks: the top 3 bought tokens only
CALL_TIMEOUT = 25    # seconds for one red-flag check
THIN_COVERAGE = 60   # percent of the window's dollars matched to a wallet under which the window is called thin
FIELDS = {
    "summary.tokensBought / tokensSold": "tokens in Chord's two lists (it keeps 30 a side); netBoughtUsd / netSoldUsd add up all of them",
    "buyers / sellers": "how many of the top 100 wallets bought / sold the token in the window (one wallet can do both)",
    "boughtUsd / soldUsd / netUsd": "their dollars in the window; netUsd = bought - sold",
    "stock": "Robinhood's stock token with its company, or a token that only uses one of their tickers; absent = neither",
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
    base = {"symbol": t.get("symbol"), "token": t.get("token"), "explorer": EXPLORER + str(t.get("token"))}
    text, level = screen_of(t)
    if level in ("scam", "suspect"):
        return {**base, "result": "known red flags found", "from": "Chord's scam screen (no security report run)", "screen": text}, False
    if not report:
        return {**base, "result": "not checked (--no-check)", "screen": text}, False
    d, why = soft(f"/v1/security/token/4663/{t.get('token')}")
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
    r = {**base, "result": result, "from": "Chord's security report", "screen": text, "chordVerdict": v,
         "failed": failed or None, "warnings": warned or None,
         "notChecked": unknown or None, "reasons": (d.get("facts") or {}).get("reasons") or None,
         "brokenFigures": {"checks": broken, "said": "these checks state a share above 100 % of supply: the figure cannot be "
                           "right, do not repeat it"} if broken else None,
         "vetted": "a chain anchor or a bridged or listed token: issuer warnings do not lower its verdict" if d.get("vetted") else None,
         "partial": "a source did not answer" if d.get("partial") else None}
    return {k: v for k, v in r.items() if v is not None}, True


def stock_book():
    """Robinhood's stock tokens (GET /v1/rh/stocks, free) → ({address: name}, {TICKER: address}); empty when it did not answer."""
    st, _ = soft("/v1/rh/stocks")
    by_addr, by_sym = {}, {}
    for s in (st or {}).get("stocks") or []:
        a = (s.get("address") or "").lower()
        if a:
            by_addr[a] = (s.get("name") or s.get("symbol") or "").replace(" \u2022 Robinhood Token", "")
            by_sym[(s.get("symbol") or "").upper()] = a
    return by_addr, by_sym


def stock_word(addr, sym, book):
    by_addr, by_sym = book
    a = (addr or "").lower()
    if a in by_addr:
        return f"Robinhood's stock token: {by_addr[a]}"
    other = by_sym.get((sym or "").upper())
    if other and other != a:
        return f"not Robinhood's stock token: it only uses the ticker {sym}, which Robinhood's stock token at {other} also uses"
    return None


def coverage_of(d, window):
    wc = d.get("walletCoverage") or {}
    pct = wc.get("pct")
    if not isinstance(pct, (int, float)):
        return {"read": "Chord did not say how much of the window is matched to a wallet: treat the newest hours as missing."}
    out = {"tradeUsd": usd(wc.get("tradeUsd")), "withWalletUsd": usd(wc.get("withWalletUsd")), "pct": pct}
    if pct < THIN_COVERAGE:
        out["read"] = (f"only {pct}% of the {WINDOWS[window]}' traded dollars are matched to a wallet yet: this window is thin, and "
                       "the lists miss most of what these wallets did in it. Say so first"
                       + (", and suggest --window 12h." if window != "12h" else "."))
    else:
        out["read"] = (f"{pct}% of the {WINDOWS[window]}' traded dollars are matched to a wallet; the rest is in no figure. Part of "
                       "it is the last 2 to 3 hours, which Robinhood Chain matches to wallets late.")
    return out


def people(xs, key):
    return [{"wallet": x.get("wallet"), "boardRank": x.get("rank") or None, key: usd(x.get(key))} for x in xs or []]


def row(t, book):
    r = {
        "symbol": t.get("symbol"), "token": t.get("token"), "stock": stock_word(t.get("token"), t.get("symbol"), book),
        "screen": screen_of(t)[0],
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
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 4663):
        c.die(USAGE + "   (this skill is Robinhood Chain only: no chain argument)")
    window = str(opt.get("window", "12h")).lower()
    if window not in WINDOWS:
        c.die("--window must be 1h, 4h or 12h")
    try:
        limit = int(opt.get("limit", 10))
    except ValueError:
        c.die("--limit must be a whole number")
    if not 1 <= limit <= 30:
        c.die("--limit must be 1 to 30")
    check = not opt.get("no-check")

    d = c.ok(c.api("/v1/rh/traders/buys", {"window": window}, timeout=60), "Robinhood Chain top traders' buys")
    calls = 1
    book = stock_book()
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
    notes = [
        "Past profit says nothing about the next trade. These wallets made the most in the last 24 hours; what they buy now is not a "
        "signal to copy and not advice to buy or sell anything.",
        f"The wallets: the trader board's top {src.get('wallets', 100)} by realized profit over their own last 24 hours (bots left "
        "out). The trades: theirs in the window.",
        "Robinhood Chain matches each swap to its wallet a few hours after it lands, and a trade with no wallet yet is in no list here: "
        "see walletCoverage. The last 2 to 3 hours are mostly missing, which is why 12h is the default.",
        "WETH and the stablecoins are left out (a swap into them is cash, not a position); Robinhood's stock tokens are not, so they "
        "can show up (see stock).",
        "buying = tokens they net bought, most buyers first; selling = tokens they net sold, most sellers first. A row can have both "
        "buyers and sellers: netUsd says which way the money went.",
        "Robinhood Chain has no minimum trade size: every priced swap is counted. Symbols are copied on this chain: name a token by "
        "its address.",
        "The wallets' board profit leaves out tokens Chord's scam screen flags (scam or suspect) and returns over 1,000x cost; their "
        "trades in such tokens still show here, tagged in screen.",
        "redFlags covers the top 3 bought tokens: a token the scam screen flags scam or suspect is 'known red flags found' with its "
        "why, no further call; any other gets Chord's security report (a sell simulation, owner powers, GoPlus, the tape screen). "
        "'known red flags found' = verdict avoid or caution, or a check failed; 'none found' = verdict ok (warnings can still be "
        "listed) and is not proof a token is safe; 'unclear' = the verdict rests only on a share above 100 % of supply "
        "(brokenFigures), which cannot be right; notChecked = checks no source could answer, never a pass.",
    ]
    c.out({
        "chain": "Robinhood Chain", "chainId": 4663, "window": WINDOWS[window],
        "from": utc(win.get("fromTs")), "to": utc(win.get("toTs")),
        "walletCoverage": coverage_of(d, window),
        "followed": {"wallets": src.get("wallets"), "picked": "the trader board's top wallets by realized profit over their own last 24 hours",
                     "boardAsOf": utc(src.get("boardUpdatedAt")), "activeInWindow": d.get("activeWallets")},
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
        "buying": [row(t, book) for t in buying[:limit]],
        "selling": [row(t, book) for t in selling[:limit]],
        "redFlags": flags or None,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
