#!/usr/bin/env python3
"""Robinhood Chain Winning Tokens (ChordSI): where traders made, and lost, the most money on Robinhood Chain in the last 24 hours.

Reads Chord's token PnL board of Robinhood Chain (one PnL rule for every wallet: realized = the part sold that the window's own buys
cover, at average cost; paper = what is still held at the board's mark), shows the tokens whose traders made the most and lost
the most, and flags the rows that read wrong at a glance: profit taken by a few wallets, tokens with no last-hour mark (their
holders count as 0), paper gains bigger than the whole day's trading, and losses that are tiny next to the volume. Then it reads
Chord's per-token PnL of the first flagged winners (at the token's own last price) to show who took the profit. Each row says
whether the token is Robinhood's stock token or only uses one of their tickers, and the answer says how much of the day's trading
is matched to a wallet yet.

usage: robinhood_winning_tokens.py [--sort realized|total] [--limit N] [--detail K]
  --sort    realized (default: cash taken out) or total (realized plus paper gains at the mark)
  --limit   tokens in each list, 1 to 50 (default 10)
  --detail  flagged winning tokens to read in detail, 0 to 5 (default 2). One call each.
"""
import io
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-winning-tokens"

USAGE = "usage: robinhood_winning_tokens.py [--sort realized|total] [--limit N] [--detail K]"
THIN_COVERAGE = 60    # percent of the day's dollars matched to a wallet under which the newest hours are called thin
FEW_PCT = 10          # fewWallets: under this share of traders in profit ...
FEW_USD = 10_000      # ... while their realized profit is at least this many dollars
CHURN_PER_TRADER = 20_000  # smallVsVolume: each trader turned over at least this much ...
CHURN_SHARE = 0.001        # ... for a result under 0.1 % of the volume
PATTERN_SPAN_S = 2 * 3600  # same-size buyers whose first buys span 2 hours or less: a pattern
COMMON_SPAN_S = 6 * 3600   # 6 hours or more: a common size

FLAG_MEANING = {
    "fewWallets": f"under {FEW_PCT} % of the token's traders are in profit, yet they took ${FEW_USD:,} or more: a few wallets made the "
                  "profit, most traders did not. `detail` (or the robinhood-token-pnl skill) shows who.",
    "unmarked": "no mark (marked: false): the token traded fewer than 10 times or under $2,000 in the last hour, so its trading has "
                "thinned or died. Wallets still holding count as 0, only sales count. Their real result is unknown and can be a deep "
                "loss; `flat` is mostly those holders.",
    "paperOverVolume": "the paper gain is larger than all of the token's trading in 24 hours: selling that much would move the price far "
                       "down, so it is a number on paper, not money anyone can take out.",
    "smallVsVolume": f"the result is under {CHURN_SHARE * 100:g} % of the volume, with ${CHURN_PER_TRADER:,} or more traded per trader: "
                     "repeated in-and-out trading, not a price move.",
}


def utc(t):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t / 1000 if t > 1e11 else t))


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def num(v):
    return v if isinstance(v, (int, float)) else 0


def dollars(v):
    """-162077 -> "-$162,077"."""
    v = usd(v) or 0
    return f"-${-v:,}" if v < 0 else f"${v:,}"


def span(s):
    if not isinstance(s, (int, float)):
        return None
    if s < 120:
        return f"{round(s)} seconds"
    if s < 2 * 3600:
        return f"{round(s / 60)} minutes"
    return f"{s / 3600:.1f} hours"


def flags_of(t):
    f = []
    traders = num(t.get("traders"))
    realized, paper, vol = num(t.get("realizedUsd")), num(t.get("unrealizedUsd")), num(t.get("volumeUsd"))
    if realized >= FEW_USD and (t.get("winnersPct") is not None and t["winnersPct"] < FEW_PCT):
        f.append("fewWallets")
    if t.get("marked") is False:
        f.append("unmarked")
    if paper > 0 and vol > 0 and paper > vol:
        f.append("paperOverVolume")
    if traders and vol / traders >= CHURN_PER_TRADER and abs(num(t.get("netUsd"))) < CHURN_SHARE * vol:
        f.append("smallVsVolume")
    return f


def stock_book():
    """Robinhood's stock tokens (GET /v1/rh/stocks, free) → ({address: name}, {TICKER: address}); empty when it did not answer."""
    st, _ = soft("/v1/rh/stocks", None)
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


def coverage_of(b):
    wc = b.get("walletCoverage") or {}
    pct = wc.get("pct")
    if not isinstance(pct, (int, float)):
        return {"read": "Chord did not say how much of the day is matched to a wallet: treat the newest hours as missing."}
    out = {"tradeUsd": usd(wc.get("tradeUsd")), "withWalletUsd": usd(wc.get("withWalletUsd")), "pct": pct}
    if pct < THIN_COVERAGE:
        out["read"] = (f"only {pct}% of the day's traded dollars are matched to a wallet: the newest hours are thin, and these lists "
                       "miss most recent trades. Say so before any figure.")
    else:
        out["read"] = (f"{pct}% of the day's traded dollars are matched to a wallet; the rest is in no figure. Part of it is the "
                       "last 2 to 3 hours, which Robinhood Chain matches to wallets late.")
    return out


def row(i, t, book):
    traders, won, lost = num(t.get("traders")), num(t.get("winners")), num(t.get("losers"))
    f = flags_of(t)
    r = {
        "rank": i, "symbol": t.get("symbol"), "token": t.get("token"), "stock": stock_word(t.get("token"), t.get("symbol"), book),
        "traders": traders, "inProfit": won, "atLoss": lost, "flat": max(0, traders - won - lost), "inProfitPct": t.get("winnersPct"),
        "realizedUsd": usd(t.get("realizedUsd")), "paperUsd": usd(t.get("unrealizedUsd")), "netUsd": usd(t.get("netUsd")),
        "wonUsd": usd(t.get("wonUsd")), "lostUsd": usd(t.get("lostUsd")), "volumeUsd": usd(t.get("volumeUsd")),
        "marked": t.get("marked"), "botsLeftOut": t.get("botsLeftOut"), "soldWithoutCost": t.get("soldWithoutCost"),
        "over1000xLeftOut": t.get("over1000x") or None,
        "flags": f or None,
    }
    if "fewWallets" in f:
        r["fewWalletsLine"] = (f"{won} of {traders} traders ({t.get('winnersPct')} %) are in profit, yet the realized profit is "
                               f"${usd(t.get('realizedUsd')):,}: a few wallets took it.")
    if "paperOverVolume" in f:
        r["paperOverVolumeLine"] = f"paper gain ${usd(t.get('unrealizedUsd')):,} against ${usd(t.get('volumeUsd')):,} traded in 24 h."
    if "smallVsVolume" in f and traders:
        r["smallVsVolumeLine"] = (f"${abs(num(t.get('netUsd'))) / traders:,.2f} per trader on ${num(t.get('volumeUsd')) / traders:,.0f} "
                                  "traded per trader.")
    return {k: v for k, v in r.items() if v is not None}


def soft(path, params):
    """A call whose failure is reported, not fatal. Exit 4 (payment needed) still stops the run."""
    sink, old = io.StringIO(), sys.stderr
    sys.stderr = sink
    try:
        d = c.api(path, params, retries=0, timeout=60)
    except SystemExit as e:
        sys.stderr = old
        if e.code == 4:
            print(sink.getvalue(), file=sys.stderr, end="")
            sys.exit(4)
        st = None
        try:
            st = (json.loads(sink.getvalue().strip().splitlines()[-1]).get("detail") or {}).get("status")
        except (ValueError, IndexError, AttributeError):
            pass
        if st == 429:
            return None, "Chord's API asked to slow down (HTTP 429): run again in a few minutes."
        return None, (f"Chord's API did not answer (HTTP {st}): run again in a minute." if st
                      else "Chord's API did not answer (busy, down or the network failed): run again in a minute.")
    finally:
        sys.stderr = old
    if isinstance(d, dict) and "__http_error__" in d:
        if d.get("error") == "NO_TRADES":
            return None, "no indexed trade of this token in the last 24 hours"
        return None, d.get("message") or d.get("error") or f"HTTP {d['__http_error__']}"
    return d, None


def detail(t, board_row):
    d, why = soft(f"/v1/rh/token/{t['token']}/pnl", {"window": "24h"})
    base = {"symbol": t.get("symbol"), "token": t.get("token"), "flags": board_row.get("flags")}
    if d is None:
        return {**base, "read": False, "reason": why}, False
    wins = num(d.get("wonUsd"))
    top = d.get("topWinners") or []
    h = d.get("holders") or {}
    ex = d.get("exited") or {}
    out = {
        **base, "read": True,
        "priceUsd": float(f"{d['priceUsd']:.6g}") if isinstance(d.get("priceUsd"), (int, float)) else None,
        "priceNote": "the token's own last price on its main venue (not the board's mark)",
        "traders": d.get("traders"), "inProfit": d.get("inProfit"), "atLoss": d.get("atLoss"), "flat": d.get("flat"),
        "realizedUsd": usd(d.get("realizedUsd")), "paperUsd": usd(d.get("unrealizedUsd")), "netUsd": usd(d.get("netUsd")),
        "wonUsd": usd(d.get("wonUsd")), "lostUsd": usd(d.get("lostUsd")),
        "holders": {"wallets": h.get("wallets"), "aboveCost": h.get("aboveCost"), "belowCost": h.get("belowCost"),
                    "priceVsTheirCostPct": h.get("priceVsCostPct"), "paperUsd": usd(h.get("unrealizedUsd"))},
        "soldEverything": {"wallets": ex.get("wallets"), "won": ex.get("won"), "lost": ex.get("lost"), "realizedUsd": usd(ex.get("realizedUsd"))},
        "top10ShareOfWinsPct": d.get("top10ShareOfWinsPct"),
        "biggestWinnerShareOfWinsPct": round(num(top[0].get("pnlUsd")) / wins * 100, 1) if top and wins > 0 else None,
        "topWinners": [{"wallet": w.get("wallet"), "pnlUsd": usd(w.get("pnlUsd")), "realizedUsd": usd(w.get("realizedUsd")),
                        "boughtUsd": usd(w.get("boughtUsd")), "soldUsd": usd(w.get("soldUsd")), "buys": w.get("buys"), "sells": w.get("sells"),
                        "first": utc(w.get("firstTs")), "last": utc(w.get("lastTs"))} for w in top[:3]],
        "winnersSellingLastHour": d.get("winnersSellingLastHour"),
        "over1000xLeftOut": d.get("over1000xLeftOut") or None,
        "screen": ({"level": d["screen"].get("level"), "why": d["screen"].get("why") or d["screen"].get("reasons")}
                   if isinstance(d.get("screen"), dict) else None),
        "fullExitPct": d.get("fullExitPct"),
        "sameSizeBuyers": [{
            "boughtUsd": g.get("boughtUsd"), "wallets": g.get("wallets"), "pnlUsd": usd(g.get("pnlUsd")),
            "firstBuysSpan": span(g.get("firstBuySpanS")),
            "reading": ("close together in time: a pattern worth a look, not proof" if num(g.get("firstBuySpanS")) <= PATTERN_SPAN_S
                        else "spread over hours: most likely a common size" if num(g.get("firstBuySpanS")) >= COMMON_SPAN_S
                        else "a few hours apart: unclear"),
        } for g in (d.get("sameSizeBuyers") or [])[:4]] or None,
    }
    if board_row.get("marked") is False and isinstance(d.get("netUsd"), (int, float)):
        out["boardVsOwnPrice"] = (f"the board counts its holders as 0 and shows net {dollars(t.get('netUsd'))}; at the token's own last price "
                                  f"its traders are net {dollars(d.get('netUsd'))}, {d.get('atLoss')} of {d.get('traders')} at a loss. "
                                  "That last price is where trading stopped, not a price anyone may pay now.")
    if isinstance(d.get("fullExitPct"), (int, float)):
        out["fullExitMeaning"] = (f"a taxed token: a wallet that sold everything it bought shows {d['fullExitPct']} % sold, so the rest it "
                                  "seems to hold is the tax, not a position.")
    if top and wins > 0 and num(top[0].get("realizedUsd")) <= 0 and num(top[0].get("pnlUsd")) >= 0.5 * wins:
        out["biggestWinnerIsPaper"] = (f"the biggest winner never took profit out: its {dollars(top[0].get('pnlUsd'))} is a paper gain at the "
                                       f"last price, {out['biggestWinnerShareOfWinsPct']} % of everything won on this token.")
    return {k: v for k, v in out.items() if v is not None}, True


def main(argv):
    pos, opt = c.args_of(argv)
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 4663):
        c.die(USAGE + "   (this skill is Robinhood Chain only: no chain argument)")
    sort = str(opt.get("sort", "realized")).lower()
    if sort not in ("realized", "total"):
        c.die("--sort must be realized (cash taken out) or total (realized plus paper gains)")
    try:
        limit = int(opt.get("limit", 10))
        k = int(opt.get("detail", 2))
    except ValueError:
        c.die("--limit and --detail must be whole numbers")
    if not 1 <= limit <= 50:
        c.die("--limit must be 1 to 50")
    if not 0 <= k <= 5:
        c.die("--detail must be 0 to 5 (each token read in detail is one billable call)")

    b = c.ok(c.api("/v1/rh/tokens/pnl", {"sort": sort, "limit": limit}, timeout=60), "Robinhood Chain token PnL board")
    win_raw, lose_raw = b.get("winning") or [], b.get("losing") or []
    if not win_raw and not lose_raw:
        c.die("Chord's Robinhood Chain token PnL board came back empty: try again in a few minutes.", 1)
    book = stock_book()
    winning = [row(i, t, book) for i, t in enumerate(win_raw, 1)]
    losing = [row(i, t, book) for i, t in enumerate(lose_raw, 1)]

    order = {"fewWallets": 0, "unmarked": 1, "paperOverVolume": 2}
    picks = sorted([(min(order[f] for f in r["flags"] if f in order), r["rank"]) for r in winning
                    if any(f in order for f in r.get("flags") or [])])[:k]
    details, calls = [], 1
    for _, rank in picks:
        dt, ok = detail(win_raw[rank - 1], winning[rank - 1])
        details.append(dt)
        calls += 1 if ok else 0

    w = b.get("window") or {}
    upd = b.get("updatedAt")
    counts = {f: [f"{r.get('symbol')} {r.get('token')}" for r in winning + losing if f in (r.get("flags") or [])] for f in FLAG_MEANING}
    notes = [
        "Window: the last 24 hours, every number. The board refreshes every 5 minutes.",
        "One PnL rule: realized = the quantity sold that the window's own buys cover x (average sell price - average buy price); paper = "
        "what is still held x (the board's mark - average buy price). A wallet that sold with no buy in the window has no known cost: it is "
        "left out and counted in soldWithoutCost. Wallets with more than 150 trades in the token are bots, left out and counted in "
        "botsLeftOut. Anchors (WETH and the stablecoins) are not listed; Robinhood's stock tokens are (see stock).",
        "The board's mark is the last-hour average price over 10+ transactions and $2,000+, every trade counted, wallet known or not. "
        "A token below that has marked: false and its holders count 0 paper.",
        "Robinhood Chain matches each swap to its wallet a few hours after it lands, and a trade with no wallet yet is in no figure: "
        "see walletCoverage. Robinhood Chain has no minimum trade size: every priced swap is counted.",
        "Paper profit here is bought minus sold; coins a wallet moved elsewhere are still in it. Ask for the coin itself to get the "
        "checked figure.",
        "Lead with realized dollars (cash taken out). Paper gains on thin meme tokens can be far larger than what selling would return.",
        "Several Robinhood Chain tokens share one symbol, including Robinhood's stock tickers (one list can hold two NVDA or two QI): "
        "name each by its full address and read stock.",
        "Past profit on a token says nothing about the next trade. This is a record of what happened, not advice to buy, sell or copy anyone.",
    ]
    lo = b.get("leftOut") or {}
    left_line = (f"Left out of both lists and of every figure: {lo.get('screenedTokens', 0)} tokens Chord's scam screen flags as scam or "
                 f"suspect (a fake ledger's amounts are not money), and {lo.get('over1000x', 0)} positions returning more than "
                 f"{(b.get('rules') or {}).get('maxReturnX', 1000):,}x their cost (a broken cost basis: one huge buy at a near-zero price "
                 "makes every sale look like profit).")
    if lo and lo.get("screenMeasured") is False:
        left_line += " The scam screen could not be read this time, so flagged tokens may be in the lists: say so."
    if k and not picks:
        notes.append("No winning token in this list carried a flag, so no token was read in detail.")
    c.out({
        "chain": "Robinhood Chain", "chainId": 4663, "sort": sort,
        "sortMeaning": ("realized: ranked by cash traders took out (sales against their own buys)" if sort == "realized"
                        else "total: ranked by realized plus paper gains at the mark (paper can be far more than selling would return)"),
        "window": {"hours": w.get("hours"), "from": utc(w.get("fromTs")), "to": utc(w.get("toTs"))},
        "boardUpdated": utc(upd), "boardAgeMinutes": round((time.time() * 1000 - upd) / 60000, 1) if isinstance(upd, (int, float)) else None,
        "walletCoverage": coverage_of(b),
        "tokensCounted": b.get("tokensCounted"),
        "rules": b.get("rules"),
        "leftOut": {"screenedTokens": lo.get("screenedTokens"), "screenMeasured": lo.get("screenMeasured"),
                    "over1000xPositions": lo.get("over1000x"), "line": left_line} if lo else None,
        "winning": winning, "losing": losing,
        "flagged": {f: v for f, v in counts.items() if v} or None,
        "flagMeaning": FLAG_MEANING,
        "detail": details or None,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
