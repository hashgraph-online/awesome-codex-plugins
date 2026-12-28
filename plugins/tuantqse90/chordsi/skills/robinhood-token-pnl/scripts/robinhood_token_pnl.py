#!/usr/bin/env python3
"""Robinhood Chain Token PnL (ChordSI): which side is in profit on one Robinhood Chain token.

Reads Chord's PnL of everyone who traded one Robinhood Chain token in the last 24 hours (or 3 days): wallets in profit against
wallets at a loss, dollars won against dollars lost, holders against their average cost, wallets that sold out and how they
did, winners selling in the last hour, how concentrated the wins are, the biggest winners and losers, and groups of wallets
whose buys came to the same dollar amount. Leads with one verdict sentence built only from those numbers, says how much of the
window's trading is matched to a wallet yet, and whether the token is one of Robinhood's stock tokens or only uses its ticker.

usage: robinhood_token_pnl.py TOKEN [--window 24h|3d] [--top N]
  TOKEN     the token's 0x address (best), or a symbol on Chord's Robinhood Chain token list
  --window  24h (default) or 3d
  --top     biggest winners and biggest losers to show, 1 to 10 each (default 5)
"""
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-token-pnl"

USAGE = ("usage: robinhood_token_pnl.py TOKEN [--window 24h|3d] [--top N]   (TOKEN = a 0x address or a listed symbol; "
         "Robinhood Chain only)")
EXPLORER = "https://robinhoodchain.blockscout.com/address/"
WETH = "0x0bd7d308f8e1639fab988df18a8011f41eacad73"  # ETH trades as WETH on Robinhood Chain's tape
THIN_COVERAGE = 60  # percent of the window's dollars matched to a wallet under which the newest hours are called thin
WINDOWS = {"24h": "in the last 24 h", "3d": "in the last 3 days"}
PATTERN_SPAN_S = 2 * 3600   # same-size first buys within 2 hours: a pattern worth flagging
COMMON_SPAN_S = 6 * 3600    # spread over 6 hours or more: a common size


def utc(t):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(t / 1000 if t > 1e11 else t))


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def r2(v):
    return round(v, 2) if num(v) else None


def sig(v):
    return float(f"{v:.6g}") if num(v) else None


def usd(v):
    if not num(v):
        return "an unknown amount"
    a = abs(v)
    s = f"${a:,.0f}" if a >= 100 else f"${a:,.2f}"
    return ("-" if v < 0 else "") + s


def pc(v):
    return f"{v:.0f} %" if 10 <= abs(v) < 99.5 else f"{v:.1f} %"


def short(w):
    return f"{w[:6]}...{w[-4:]}" if isinstance(w, str) and len(w) > 12 else w


def span(s):
    if not num(s):
        return "an unknown time"
    if s < 120:
        return f"{s:.0f} s"
    if s < 7200:
        return f"{s / 60:.0f} min"
    h = s / 3600
    return f"{h:.0f} h" if h >= 10 else f"{h:.1f} h"


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def soft(path, params=None):
    """A free call whose failure leaves its part out. A payment stop (exit 4) still stops the run."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, params, retries=0, timeout=25)
    except SystemExit as e:
        sys.stderr = old
        if e.code == 4:
            print(buf.getvalue(), file=sys.stderr, end="")
            sys.exit(4)
        return None
    finally:
        sys.stderr = old
    return d if isinstance(d, dict) and "__http_error__" not in d else None


def token_of(pos):
    """TOKEN (optionally after a 'robinhood' / 'rh' chain word) → (address, symbol from the list or None)."""
    if len(pos) == 2 and c.ALIASES.get(pos[0].strip().lower()) == 4663:
        pos = pos[1:]
    if len(pos) == 2 and pos[0].strip().lower() in c.ALIASES:
        c.die("This skill reads Robinhood Chain (4663) only. For another chain use the token-check or holders skills.")
    if len(pos) != 1:
        c.die(USAGE)
    q = pos[0].strip()
    if c.ADDR_RE.match(q):
        return q.lower(), None
    if q.lower().startswith("0x"):
        c.die(f"'{q}' is not a full token address (0x and 40 hex characters). Ask the person for the exact contract address.")
    if q.upper() in ("ETH", "WETH"):
        return WETH, "WETH"  # ETH is the chain's coin; on the tape it trades as WETH
    t = c.resolve_token(4663, q)
    return t["address"].lower(), t.get("symbol")


def stock_of(addr, sym):
    """Robinhood's stock tokens (GET /v1/rh/stocks, free) → what to say about this token, or None."""
    st = soft("/v1/rh/stocks")
    if not st:
        return None
    by_sym = {}
    for s in st.get("stocks") or []:
        a = (s.get("address") or "").lower()
        if a == addr:
            name = (s.get("name") or s.get("symbol") or "").replace(" \u2022 Robinhood Token", "")
            return clean({"isRobinhoodStockToken": True, "name": name, "symbol": s.get("symbol"),
                          "navUsd": sig(s.get("navUsd")), "navSource": s.get("navSource"),
                          "said": f"This is Robinhood's stock token for {name} ({s.get('symbol')})."})
        by_sym[(s.get("symbol") or "").upper()] = a
    other = by_sym.get((sym or "").upper())
    if other:
        return {"isRobinhoodStockToken": False, "realOne": other,
                "said": (f"Not Robinhood's stock token: it only uses the ticker {sym}. Robinhood's {sym} stock token is {other}. "
                         "Say so plainly.")}
    return None


def coverage_of(d):
    wc = d.get("walletCoverage") or {}
    pct = wc.get("pct")
    if not num(pct):
        return {"read": "Chord did not say how much of the window is matched to a wallet: treat the newest hours as missing."}
    out = {"tradeUsd": r2(wc.get("tradeUsd")), "withWalletUsd": r2(wc.get("withWalletUsd")), "pct": pct}
    if pct < THIN_COVERAGE:
        out["read"] = (f"only {pct}% of this token's traded dollars in the window are matched to a wallet: every figure here misses "
                       "the rest. The newest hours are always thin (Robinhood Chain matches swaps to wallets a few hours late); a "
                       "share this low over a whole day or 3 days means older trades of this token have no wallet either (seen on "
                       "Robinhood's stock tokens, about half matched). Say so before any figure.")
    elif pct < 95:
        out["read"] = (f"{pct}% of this token's traded dollars in the window are matched to a wallet; the rest is in no figure. Part "
                       "of it is the last 2 to 3 hours, which Robinhood Chain matches to wallets late.")
    else:
        out["read"] = f"{pct}% of this token's traded dollars in the window are matched to a wallet: the figures cover nearly all of it."
    return out


def row(w):
    bought_tokens = w["boughtUsd"] / w["avgBuyUsd"] if num(w.get("boughtUsd")) and num(w.get("avgBuyUsd")) and w["avgBuyUsd"] > 0 else None
    held = w.get("holdsTokens")
    sold_pct = None
    if bought_tokens and num(held):
        sold_pct = round(max(0.0, min(100.0, (1 - held / bought_tokens) * 100)), 1)
    return clean({
        "wallet": w.get("wallet"), "pnlUsd": r2(w.get("pnlUsd")), "realizedUsd": r2(w.get("realizedUsd")),
        "paperUsd": r2(w.get("unrealizedUsd")), "boughtUsd": r2(w.get("boughtUsd")), "soldUsd": r2(w.get("soldUsd")),
        "avgBuyUsd": sig(w.get("avgBuyUsd")), "avgSellUsd": sig(w.get("avgSellUsd")),
        "soldPct": sold_pct,
        "buys": w.get("buys"), "sells": w.get("sells"), "firstTrade": utc(w.get("firstTs")), "lastTrade": utc(w.get("lastTs")),
        "link": EXPLORER + w["wallet"] if w.get("wallet") else None,
    })


def screen_of(d):
    """Chord's scam screen on the token → (what to show, the sentence to lead with or None)."""
    sc = d.get("screen")
    if not isinstance(sc, dict) or not sc.get("level"):
        return None, None
    why = [w for w in sc.get("why") or [] if isinstance(w, str) and w.strip()]
    line = None
    if sc["level"] in ("scam", "suspect"):
        line = f"Chord's scam screen flags this token as {sc['level']}" + (": " + "; ".join(why) if why else "") + "."
    return clean({"level": sc["level"], "why": why, "reasons": sc.get("reasons"), "line": line}), line


def tax_of(d):
    fx = d.get("fullExitPct")
    if not num(fx):
        return None
    return {"fullExitPct": fx,
            "meaning": (f"This token takes a cut on each buy and sell: a wallet that sold everything shows {fx} % sold, and Chord "
                        "counts it as exited (holding nothing, its whole cost realized).")}


def same_size(groups, won):
    out = []
    for g in groups or []:
        s = g.get("firstBuySpanS")
        b, n = g.get("boughtUsd"), g.get("wallets")
        if num(s) and s <= PATTERN_SPAN_S:
            reading = (f"pattern worth flagging: {n} wallets each bought {usd(b)} in total, their first buys within {span(s)}. "
                       "A pattern, not proof that one person runs them; robinhood-early-buyers shows whether they bought in the same "
                       "block.")
        elif num(s) and s < COMMON_SPAN_S:
            reading = (f"unclear: {n} wallets each bought {usd(b)}, first buys spread over {span(s)}. "
                       "robinhood-early-buyers shows whether any bought in the same block.")
        else:
            reading = (f"common size: {n} wallets each bought {usd(b)}, first buys spread over {span(s)}: a size many unrelated "
                       "people type (round dollar or ETH amounts), not a sign of one group.")
        pnl = g.get("pnlUsd")
        out.append(clean({
            "boughtUsd": b, "wallets": n, "pnlUsd": r2(pnl),
            "pnlVsAllWonPct": round(pnl / won * 100, 1) if num(pnl) and num(won) and won > 0 and pnl / won >= 0.01 else None,
            "firstBuySpan": span(s), "firstBuySpanS": s, "reading": reading,
        }))
    return out


def verdict(d, name, when):
    tr, wp, wl, fl = d.get("traders") or 0, d.get("inProfit") or 0, d.get("atLoss") or 0, d.get("flat") or 0
    if tr == 0:
        return (f"No wallet with a known cost traded {name} {when}: bots and wallets that sold without a buy in the window "
                "are left out of the count.")
    if wl > wp:
        lead = (f"Most traders of {name} are at a loss {when}: {wl:,} of {tr:,} wallets" if wl * 2 > tr else
                f"More traders of {name} are at a loss than in profit {when}: {wl:,} at a loss, {wp:,} in profit, {fl:,} even, of {tr:,} wallets")
    elif wp > wl:
        lead = (f"Most traders of {name} are in profit {when}: {wp:,} of {tr:,} wallets" if wp * 2 > tr else
                f"More traders of {name} are in profit than at a loss {when}: {wp:,} in profit, {wl:,} at a loss, {fl:,} even, of {tr:,} wallets")
    else:
        lead = f"Traders of {name} are split {when}: {wp:,} in profit, {wl:,} at a loss, {fl:,} even, of {tr:,} wallets"
    parts = [lead]
    h = d.get("holders") or {}
    p = h.get("priceVsCostPct")
    if (h.get("wallets") or 0) > 0 and num(p) and num(d.get("priceUsd")):
        parts.append(f"holders are {pc(-p)} under their average cost" if p < 0 else
                     f"holders are {pc(p)} above their average cost" if p > 0 else "holders are at their average cost")
    won, lost = d.get("wonUsd"), d.get("lostUsd")
    if num(won) and num(lost):
        if wl > wp and won > lost:
            parts.append(f"yet the winners' {usd(won)} outweighs the losers' {usd(lost)}")
        elif wp > wl and lost > won:
            parts.append(f"yet the losers' {usd(lost)} outweighs the winners' {usd(won)}")
    return ", ".join(parts) + "."


def main(argv):
    pos, opt = c.args_of(argv)
    window = str(opt.get("window", "24h")).lower()
    if window in ("24", "1d", "day"):
        window = "24h"
    if window in ("3", "72h", "3days"):
        window = "3d"
    if window not in WINDOWS:
        c.die("--window must be 24h or 3d")
    try:
        top = int(opt.get("top", 5))
    except ValueError:
        c.die("--top must be a whole number, 1 to 10")
    if not 1 <= top <= 10:
        c.die("--top must be 1 to 10 (the API returns the 10 biggest winners and losers)")
    addr, list_symbol = token_of(pos)
    when = WINDOWS[window]

    d = c.api(f"/v1/rh/token/{addr}/pnl", {"window": window}, timeout=60)
    calls = 1
    if isinstance(d, dict) and "__http_error__" in d:
        if d["__http_error__"] == 404 and d.get("error") == "NO_TRADES":
            c.die(f"No trade of {addr} with a known wallet is indexed on Robinhood Chain {when}. Robinhood Chain matches a swap to its "
                  "wallet a few hours after it lands, so a token that only started trading in the last hours shows nothing yet."
                  + (" Try --window 3d, or again later." if window == "24h" else " Check the address with the person."), 2,
                  apiError="NO_TRADES")
        c.ok(d, "Robinhood Chain token PnL")

    sym = d.get("symbol") or list_symbol
    name = sym or addr
    stock = stock_of(addr, sym)
    coverage = coverage_of(d)
    tr = d.get("traders") or 0
    wp, wl, fl = d.get("inProfit") or 0, d.get("atLoss") or 0, d.get("flat") or 0
    won, lost = d.get("wonUsd"), d.get("lostUsd")
    price = d.get("priceUsd")
    h = d.get("holders") or {}
    ex = d.get("exited") or {}
    ws = d.get("winnersSellingLastHour") or {}
    t10 = d.get("top10ShareOfWinsPct")
    win = d.get("window") or {}

    tw = (d.get("topWinners") or [{}])[0]
    top1 = tw.get("pnlUsd")
    top1_share = round(top1 / won * 100, 1) if num(top1) and top1 > 0 and num(won) and won > 0 else None
    if wp == 0:
        conc = "no wallet is in profit, so there are no wins to share"
    elif top1_share is not None and top1_share >= 50:
        conc = (f"one wallet ({short(tw.get('wallet'))}) took {top1_share} % of all dollars won ({usd(top1)} of {usd(won)}): "
                "the profit on this token is that wallet's, not the crowd's")
    elif wp <= 10:
        conc = f"only {wp} wallets are in profit, so the 10 biggest winners are all of them"
    elif num(t10) and t10 >= 80:
        conc = f"the 10 biggest winners took {t10} % of all dollars won: a few wallets made almost all of it"
    elif num(t10) and t10 >= 50:
        conc = f"the 10 biggest winners took {t10} % of all dollars won: most of it went to a few wallets"
    elif num(t10):
        conc = f"the wins are spread out: the 10 biggest winners took {t10} % of all dollars won"
    else:
        conc = None

    winners = [row(w) for w in d.get("topWinners") or []]
    losers = [row(w) for w in d.get("topLosers") or []]
    tax = tax_of(d)
    screen, screen_line = screen_of(d)

    paper = d.get("unrealizedUsd")
    traded = (d.get("buyUsd") or 0) + (d.get("sellUsd") or 0)
    notes = [
        f"Window: the last {'24 hours' if window == '24h' else '3 days'}, {utc(win.get('fromTs'))} to {utc(win.get('toTs'))}. "
        "Every number here is for that window only.",
        "PnL rule: realized = the tokens sold that the window's own buys cover, times (average sell price - average buy price); "
        "paper = what is still held, times (the token's last price on its main venue - average buy price). Lead with realized: it "
        "is cash taken out.",
        "Robinhood Chain matches each swap to its wallet a few hours after it lands, and a trade with no wallet yet is in no figure "
        "here: quote walletCoverage with any total.",
        "The mark here is the token's own last price, even when its trading has died. Chord's chain-wide boards (top traders, "
        "winning tokens) mark at the last-hour average price over 10+ transactions and $2,000+ and count 0 paper on a token below "
        "that, so the same holders can show paper here and none there.",
        "Robinhood Chain has no minimum trade size: every priced swap is counted.",
        "holders = wallets still holding part of what they bought in this window, not every holder of the token; "
        "exited = wallets that sold all they bought in it.",
        "Past profit says nothing about the next trade: a list of winners is not a list of wallets to follow.",
    ]
    if d.get("soldWithoutCost"):
        notes.append(f"{d['soldWithoutCost']:,} wallets sold with no buy in the window: their cost is unknown, so they are left out of "
                     "the PnL and counted apart (soldWithoutCost).")
    if d.get("botsLeftOut"):
        notes.append(f"{d['botsLeftOut']:,} bots (more than 150 trades in the window, or in one token) are left out.")
    if d.get("over1000xLeftOut"):
        n1k = d["over1000xLeftOut"]
        notes.append(f"{n1k:,} {'wallet that returned more than 1,000 times its cost is' if n1k == 1 else 'wallets that returned more than 1,000 times their cost are'} "
                     "left out of the PnL.")
    if tax:
        notes.append(tax["meaning"])
    if screen:
        notes.append("screen = Chord's scam screen, a reading of known scam patterns on the tape: a flag, not proof; no flag does "
                     "not mean safe. For the contract's own risks (tax, owner powers, honeypot) run token-check.")
    bal = d.get("balances") or {}
    if num(bal.get("wallets")) and num(bal.get("read")) and bal["read"] < bal["wallets"]:
        notes.append(f"Balances read on the chain: {bal['read']:,} of the {bal['wallets']:,} wallets with coins left. The others count as bought "
                     "minus sold, so coins they moved elsewhere are still in the sums.")
    if d.get("walletsCapped"):
        notes.append("The API capped the number of wallets it counted for this token: the totals may not cover every trader.")
    if not num(price):
        notes.append("Chord has no trustworthy price for this token right now: holders' paper PnL counts 0 and only sales count.")
    if num(paper) and paper > 0 and traded and paper > traded:
        notes.append(f"Paper gains of {usd(paper)} are larger than every dollar bought and sold in the window ({usd(traded)}): on a thin "
                     "token, selling would return far less. Say they are paper, at the last price.")
    elif num(paper) and paper > 0 and paper > abs(d.get("realizedUsd") or 0):
        notes.append("Paper gains are larger than realized profit: they are worth what the last price says only until someone sells.")
    if tr and tr < 20:
        notes.append(f"Only {tr} wallets traded it in the window: too few to say much about which side is winning.")

    c.out(clean({
        "chain": "Robinhood Chain", "chainId": 4663, "token": addr, "symbol": sym,
        "explorer": EXPLORER + addr, "priceUsd": sig(price),
        "window": {"name": window, "hours": win.get("hours"), "from": utc(win.get("fromTs")), "to": utc(win.get("toTs"))},
        "stock": stock,
        "walletCoverage": coverage,
        "screen": screen,
        "verdict": verdict(d, name, when),
        "wallets": clean({"counted": tr, "inProfit": wp, "atLoss": wl, "even": fl,
                          "inProfitPct": round(wp / tr * 100, 1) if tr else None,
                          "atLossPct": round(wl / tr * 100, 1) if tr else None}),
        "dollars": clean({"wonUsd": r2(won), "lostUsd": r2(lost), "netUsd": r2(d.get("netUsd")), "realizedUsd": r2(d.get("realizedUsd")),
                          "paperUsd": r2(paper), "boughtUsd": r2(d.get("buyUsd")), "soldUsd": r2(d.get("sellUsd"))}),
        "holders": clean({"wallets": h.get("wallets"), "aboveCost": h.get("aboveCost"), "belowCost": h.get("belowCost"),
                          "avgCostUsd": sig(h.get("avgCostUsd")), "priceUsd": sig(price), "priceVsCostPct": h.get("priceVsCostPct"),
                          "paperUsd": r2(h.get("unrealizedUsd"))}),
        "exited": clean({"wallets": ex.get("wallets"), "won": ex.get("won"), "lost": ex.get("lost"),
                         "even": (ex["wallets"] - (ex.get("won") or 0) - (ex.get("lost") or 0)) if num(ex.get("wallets")) else None,
                         "realizedUsd": r2(ex.get("realizedUsd"))}),
        "winnersSellingLastHour": {"wallets": ws.get("wallets"), "soldUsd": r2(ws.get("soldUsd"))},
        "concentration": clean({"top10ShareOfWinsPct": t10, "topWinnerSharePct": top1_share, "reading": conc}),
        "leftOut": {"botsLeftOut": d.get("botsLeftOut"), "soldWithoutCost": d.get("soldWithoutCost"),
                    "over1000xLeftOut": d.get("over1000xLeftOut"), "walletsCapped": bool(d.get("walletsCapped"))},
        "balances": d.get("balances"),
        "topWinners": [r for r in winners if (r.get("pnlUsd") or 0) > 0][:top],
        "topLosers": [r for r in losers if (r.get("pnlUsd") or 0) < 0][:top],
        "sameSizeBuyers": same_size(d.get("sameSizeBuyers"), won),
        "tax": tax,
        "updatedAt": utc(d.get("updatedAt")),
        "billableCalls": calls,
        "notes": notes,
    }))


if __name__ == "__main__":
    main(sys.argv[1:])
