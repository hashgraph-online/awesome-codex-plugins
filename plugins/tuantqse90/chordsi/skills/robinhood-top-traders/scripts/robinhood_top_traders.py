#!/usr/bin/env python3
"""Robinhood Chain Top Traders (ChordSI): the last 24 hours' most profitable wallets on Robinhood Chain.

Reads Chord's trader board of Robinhood Chain (bots, tokens Chord's scam screen flags and returns over 1,000x left out),
groups the wallets that bought the same best token for the same dollar amount and reads how close together each group's first
buys came. Or finds one wallet's place on the board. Every answer says how much of the window's trading is matched to a wallet
yet: Robinhood Chain matches a swap to its wallet a few hours after it lands.

usage: robinhood_top_traders.py [--sort realized|total|roi] [--limit N] [--min-tokens N] [--groups N] [--wallet ADDRESS]
  --sort        realized (default: cash taken out), total (adds paper gains on what is still held) or roi (profit per dollar of
                cost, wallets whose sold part cost $500 or more)
  --limit       wallets listed, 1 to 100 (default 100)
  --min-tokens  only wallets that traded at least N tokens in the window, 1 to 20 (default 1)
  --groups      same-size groups whose buy timing is read, 0 to 5 (default 3): one call each
  --wallet      one wallet's row and its place in all three orders, instead of the list
"""
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-top-traders"

USAGE = "usage: robinhood_top_traders.py [--sort realized|total|roi] [--limit N] [--min-tokens N] [--groups N] [--wallet ADDRESS]"
EXPLORER = "https://robinhoodchain.blockscout.com/address/"
BOARD_TIMEOUT = 60  # the board takes 5 to 13 s when it is built fresh (cached 5 minutes)
CALL_TIMEOUT = 30
THIN_COVERAGE = 60  # percent of the window's dollars matched to a wallet under which the newest hours are called thin
SORTS = {
    "realized": "realized profit: cash taken out, on what was sold, against what the same wallet paid in the window (the honest order)",
    "total": "realized plus paper gains on what is still held, at the last-hour average price; paper on thin meme tokens can be far "
             "more than selling would return",
    "roi": "realized profit per dollar of cost of what was sold; only wallets whose sold part cost $500 or more are ranked",
}
FIELDS = {
    "rank": "the wallet's place on the board in this order (with a filter, the gaps are wallets left out)",
    "realizedUsd": "profit taken out by selling, last 24 h", "paperUsd": "gain or loss on what it still holds, at the last-hour price",
    "roiPct": "realizedUsd / what the sold part cost", "winRatePct": "tokensWon / (tokensWon + tokensLost): tokens sold at a profit "
    "or a loss; a token only held counts in neither", "best": "the token it made the most on (pnlUsd = realized + paper on it)",
    "boughtUsd / soldUsd": "its dollars bought and sold in the window; sold can be far more than bought when it sold tokens held "
    "from before: only the part its window buys cover is in realized",
    "group": "its same-size group in sameSize.groups", "lastTrade": "its newest counted trade, UTC",
    "leftOutTokens": "tokens it traded that are in none of its figures: flagged by Chord's scam screen, or a return over 1,000x cost",
    "roiUnranked": "the sold part cost under $500, so Chord does not rank its ROI",
    "heldUnmarked": "tokens it holds that traded too thinly in the last hour to price (under 10 transactions or $2,000): their paper "
                    "gain counts as 0",
    "soldWithoutCost": "tokens it sold without buying them in the window: no known cost, left out of its PnL",
}


def utc(t, zone=" UTC"):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(t / 1000 if t > 1e11 else t)) + zone


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def soft(path, params):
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
        return None, "no answer (the API was busy or the network failed)"
    finally:
        sys.stderr = old
    if isinstance(d, dict) and "__http_error__" in d:
        return None, d.get("message") or d.get("error") or f"HTTP {d['__http_error__']}"
    return d, None


def coverage_of(d):
    """walletCoverage → the figures plus what they mean for this answer."""
    wc = d.get("walletCoverage") or {}
    pct = wc.get("pct")
    if not isinstance(pct, (int, float)):
        return {"read": "Chord did not say how much of the window is matched to a wallet: treat the newest hours as missing."}
    out = {"tradeUsd": usd(wc.get("tradeUsd")), "withWalletUsd": usd(wc.get("withWalletUsd")), "pct": pct}
    if pct < THIN_COVERAGE:
        out["read"] = (f"only {pct}% of the window's dollars are matched to a wallet: the newest hours are thin, and these lists "
                       "miss most recent trades. Say so before any figure.")
    else:
        out["read"] = (f"{pct}% of the window's dollars are matched to a wallet; the rest is in no figure. Part of it is the last 2 "
                       "to 3 hours, which Robinhood Chain matches to wallets late, so wallets that traded that recently are missing "
                       "those trades.")
    return out


def span_words(s):
    if s < 120:
        return f"{round(s)} seconds"
    if s < 7200:
        return f"{round(s / 60)} minutes"
    return f"{s / 3600:.1f} hours"


def span_read(s):
    if s < 1:
        return "pattern: many wallets, one dollar size, first buys all in the same second. Worth noting; it does not show who is behind them."
    if s <= 7200:
        return (f"pattern: many wallets, one dollar size, first buys within {span_words(s)}. Worth noting; it does not show who is "
                "behind them.")
    if s >= 6 * 3600:
        return f"common size: first buys spread over {span_words(s)}, the way many people buy the same round amount."
    return f"first buys spread over {span_words(s)}: neither tight nor spread out."


def left_out_words(board):
    lo = board.get("leftOut") or {}
    x = (board.get("rules") or {}).get("maxReturnX") or 1000
    n_scr, n_odd = lo.get("screenedTokens"), lo.get("over1000x")
    if lo.get("screenMeasured") is False:
        said = ("Chord's scam screen had no reading this time, so tokens it would flag could not be left out: these figures may "
                "include profit on scam or wash tokens. Say so.")
    else:
        said = (f"Every trade in {n_scr} token(s) Chord's scam screen flags (scam or suspect) is in no figure here, and "
                f"{n_odd} position(s) that returned more than {x:,} times their cost were left out too.")
    return {"screenedTokens": n_scr, "screenMeasured": lo.get("screenMeasured"), "over1000x": n_odd, "said": said}


def row(w, sort, gid):
    bt, rk, ss = w.get("bestToken") or {}, w.get("rank") or {}, w.get("sameSize")
    roi = w.get("roiPct")
    r = {
        "rank": rk.get(sort), "wallet": w.get("wallet"),
        "realizedUsd": usd(w.get("realizedUsd")), "paperUsd": usd(w.get("unrealizedUsd")),
        "roiPct": roi, "winRatePct": w.get("winRatePct"), "tokensWon": w.get("tokensWon"), "tokensLost": w.get("tokensLost"),
        "tokens": w.get("tokens"), "trades": w.get("trades"), "boughtUsd": usd(w.get("boughtUsd")), "soldUsd": usd(w.get("soldUsd")),
        "best": {"symbol": bt.get("symbol"), "token": bt.get("address"), "pnlUsd": usd(bt.get("pnlUsd")), "boughtUsd": usd(bt.get("boughtUsd"))}
        if bt.get("address") else None,
        "group": gid.get((bt.get("address"), ss.get("boughtUsd"))) if isinstance(ss, dict) else None,
        "lastTrade": utc(w.get("lastTs"), ""),
        "leftOutTokens": w.get("leftOutTokens") or None,
        "roiUnranked": True if isinstance(roi, (int, float)) and rk.get("roi") is None else None,
        "heldUnmarked": w.get("heldUnmarked") or None,
        "soldWithoutCost": w.get("soldWithoutCost") or None,
        "explorer": EXPLORER + w["wallet"] if w.get("wallet") else None,
    }
    return {k: v for k, v in r.items() if v is not None}


def group_rows(picked, sort, n_groups):
    """Same-size groups among the rows, largest first, the first n_groups timed → (groups, {(token, size): id}, calls)."""
    groups = {}
    for w in picked:
        ss, bt = w.get("sameSize"), w.get("bestToken") or {}
        if not isinstance(ss, dict):
            continue
        g = groups.setdefault((bt.get("address"), ss.get("boughtUsd")), {
            "symbol": bt.get("symbol"), "token": bt.get("address"), "boughtUsd": ss.get("boughtUsd"),
            "walletsOnBoard": ss.get("wallets"), "ranks": [], "realizedUsd": 0.0, "paperUsd": 0.0})
        g["ranks"].append((w.get("rank") or {}).get(sort))
        g["realizedUsd"] += w.get("realizedUsd") or 0
        g["paperUsd"] += w.get("unrealizedUsd") or 0
    ordered = sorted(groups.values(), key=lambda g: (-len(g["ranks"]), -g["realizedUsd"]))
    gid, cache, calls = {}, {}, 0
    for i, g in enumerate(ordered, 1):
        g["id"] = f"G{i}"
        gid[(g["token"], g["boughtUsd"])] = g["id"]
        g["realizedUsd"], g["paperUsd"] = usd(g["realizedUsd"]), usd(g["paperUsd"])
        if i > n_groups:
            g["firstBuys"] = {"read": "not read (pass --groups to read more groups)"}
            continue
        if g["token"] not in cache:
            cache[g["token"]] = soft(f"/v1/rh/token/{g['token']}/pnl", None)
            calls += 1 if cache[g["token"]][0] is not None else 0
        tp, why = cache[g["token"]]
        if tp is None:
            g["firstBuys"] = {"read": f"not read: {why}"}
            continue
        same = tp.get("sameSizeBuyers") or []
        hit = next((s for s in same if s.get("boughtUsd") == g["boughtUsd"]), None) or \
            next((s for s in same if isinstance(s.get("boughtUsd"), (int, float)) and abs(s["boughtUsd"] - g["boughtUsd"]) <= 1), None)
        if not hit or not isinstance(hit.get("firstBuySpanS"), (int, float)):
            g["firstBuys"] = {"read": f"not available: the token's own list of same-size buyers (groups of 5 or more wallets, the "
                                      f"largest 5) has no ${g['boughtUsd']} group"}
            continue
        g["firstBuys"] = {"walletsOnToken": hit.get("wallets"), "groupPnlUsd": usd(hit.get("pnlUsd")),
                          "spanSeconds": hit.get("firstBuySpanS"), "read": span_read(hit["firstBuySpanS"])}
    return ordered, gid, calls


def header(board, sort):
    win, upd = board.get("window") or {}, board.get("updatedAt")
    traders, inp, atl = board.get("traders"), board.get("inProfit"), board.get("atLoss")
    return {
        "chain": "Robinhood Chain", "chainId": 4663, "window": "last 24 hours",
        "from": utc(win.get("fromTs")), "to": utc(win.get("toTs")),
        "boardAsOf": utc(upd), "boardAgeMinutes": round((time.time() * 1000 - upd) / 60000, 1) if isinstance(upd, (int, float)) else None,
        "walletCoverage": coverage_of(board),
        "sort": sort, "sortMeaning": SORTS[sort],
        "board": {"traders": traders, "inProfit": inp, "atLoss": atl,
                  "evenOrUnpriced": traders - inp - atl if all(isinstance(x, int) for x in (traders, inp, atl)) else None,
                  "evenOrUnpricedMeaning": "within $1 of even (a wallet that only bought a token with no last-hour price counts as 0)",
                  "botsLeftOut": board.get("botsLeftOut")},
        "leftOut": left_out_words(board),
    }


def notes_of(board, sort, grouped):
    rules = board.get("rules") or {}
    notes = [
        "Past profit says nothing about the next trade. This list shows who made money in the last 24 hours; it is not advice to copy "
        "any wallet or to buy or sell anything.",
        "PnL rule: realized = the amount sold that the window's own buys cover x (average sell price - average buy price); paper = what "
        "is still held x (last-hour price - average buy price). A token sold with no buy in the window has no known cost and is left "
        "out (soldWithoutCost).",
        "Robinhood Chain matches each swap to its wallet a few hours after it lands, and a trade with no wallet yet is in no figure: "
        "see walletCoverage. A wallet that traded in the last 2 to 3 hours is missing those trades, or is not on the board yet.",
        f"Held tokens are marked at {rules.get('mark') or 'the last-hour average price over 10+ transactions and $2,000+'}. A token "
        "whose trading died in the last hour has no mark: its holders count 0 paper on it (heldUnmarked).",
        "Robinhood Chain has no minimum trade size: every priced swap is counted.",
        f"Bots (more than {rules.get('botTrades', 150)} trades in the window, or in one token) are left out of the board.",
        "Symbols are copied on Robinhood Chain (several tokens named QI or NVDA traded on 03/12/2026): name a best token by its address.",
    ]
    if sort == "total":
        notes.append("Paper gains are marked at the last-hour average price; on thin meme tokens, selling would return far less. Lead "
                     "with realized.")
    if grouped:
        notes.append("Same dollar size is not proof of one owner: round amounts are what many people type. Read firstBuys: first buys "
                     "within minutes is a pattern worth noting, spread over many hours is a common size.")
    return notes


def board_call(params):
    return c.ok(c.api("/v1/rh/traders", params, timeout=BOARD_TIMEOUT), "Robinhood Chain trader board")


def one_wallet(raw, sort, n_groups):
    w = c.wallet(raw).lower()
    board = board_call({"sort": sort, "wallet": w})
    rows = board.get("wallets") or []
    out = header(board, sort)
    if not rows:
        out["wallet"] = {"address": w, "onBoard": False, "explorer": EXPLORER + w,
                         "meaning": "not on the board: it keeps the top 300 wallets of each order (realized, total, roi) over the last "
                                    "24 hours. A wallet is also off it when it is a bot, made no counted trade (only tokens the scam "
                                    "screen flags), its trades are not matched to it yet (the last 2 to 3 hours), or it did not make "
                                    "money in any order. For a fuller read of one wallet use robinhood-trader-score."}
        out.update({"billableCalls": 1, "notes": notes_of(board, sort, False)})
        c.out(out)
        return
    ordered, gid, calls = group_rows(rows, sort, n_groups)
    r = row(rows[0], sort, gid)
    r.pop("rank", None)
    w0, rk = rows[0], rows[0].get("rank") or {}
    ranks = {"realized": rk.get("realized") if (w0.get("realizedUsd") or 0) > 0 else None,
             "total": rk.get("total") if (w0.get("pnlUsd") or 0) > 0 else None, "roi": rk.get("roi")}
    out["wallet"] = {"onBoard": True, "ranks": ranks,
                     "ranksMeaning": "its place in each order over the last 24 hours; null = not ranked there: no realized profit "
                                     "(realized), no profit with paper counted (total), or its sold part cost under $500 (roi)",
                     **r}
    if ordered:
        out["sameSize"] = {"meaning": "3 or more board wallets whose best token is the same and whose buy in it rounds to the same "
                                      "dollar amount", "groups": ordered}
    out.update({"fields": FIELDS, "billableCalls": 1 + calls, "notes": notes_of(board, sort, bool(ordered))})
    c.out(out)


def main(argv):
    pos, opt = c.args_of(argv)
    if pos and not (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 4663):
        c.die(USAGE + "   (this skill is Robinhood Chain only: no chain argument)")
    sort = str(opt.get("sort", "realized")).lower()
    if sort not in SORTS:
        c.die("--sort must be realized, total or roi")
    try:
        limit = int(opt.get("limit", 100))
        min_tokens = int(opt.get("min-tokens", 1))
        n_groups = int(opt.get("groups", 3))
    except ValueError:
        c.die("--limit, --min-tokens and --groups must be whole numbers")
    if not 1 <= limit <= 100:
        c.die("--limit must be 1 to 100 (Chord's board lists the 100 best of each order)")
    if not 1 <= min_tokens <= 20:
        c.die("--min-tokens must be 1 to 20")
    if not 0 <= n_groups <= 5:
        c.die("--groups must be 0 to 5 (each group read is one billable call)")
    if opt.get("wallet"):
        one_wallet(opt["wallet"], sort, n_groups)
        return

    board = board_call({"sort": sort, "limit": 100 if min_tokens > 1 else limit})
    rows = board.get("wallets") or []
    if not rows:
        c.die("Chord's Robinhood Chain trader board came back empty: try again in a few minutes.", 1)
    picked = [w for w in rows if (w.get("tokens") or 0) >= min_tokens]
    fewer = len(rows) - len(picked)
    picked = picked[:limit]
    if not picked:
        c.die("No wallet on the board traded that many tokens: lower --min-tokens.", 2)

    ordered, gid, calls = group_rows(picked, sort, n_groups)
    out_rows = [row(w, sort, gid) for w in picked]
    best_tokens = {}
    for w in picked:
        bt = w.get("bestToken") or {}
        if not bt.get("address"):
            continue
        b = best_tokens.setdefault(bt["address"], {"symbol": bt.get("symbol"), "token": bt["address"], "wallets": 0, "pnlUsdOnIt": 0.0})
        b["wallets"] += 1
        b["pnlUsdOnIt"] += bt.get("pnlUsd") or 0
    in_groups = sum(len(g["ranks"]) for g in ordered)
    out = header(board, sort)
    out.update({
        "listed": len(out_rows),
        "filters": {"minTokens": min_tokens, "leftOut": fewer} if min_tokens > 1 else None,
        "listTotals": {"realizedUsd": usd(sum(w.get("realizedUsd") or 0 for w in picked)),
                       "paperUsd": usd(sum(w.get("unrealizedUsd") or 0 for w in picked)),
                       "walletsWithLeftOutTokens": sum(1 for w in picked if w.get("leftOutTokens")),
                       "walletsHoldingUnmarked": sum(1 for w in picked if w.get("heldUnmarked"))},
        "sameSize": {
            "summary": (f"{in_groups} of the {len(out_rows)} wallets carry a same-size tag, in {len(ordered)} group(s)" if ordered
                        else f"none of the {len(out_rows)} wallets shares a same-size tag"),
            "meaning": "3 or more board wallets whose best token is the same and whose buy in it rounds to the same dollar amount; "
                       "walletsOnBoard counts them on Chord's whole board (the top 300 of each order), ranks are the ones in this list",
            "groups": ordered,
        },
        "bestTokens": sorted(({**b, "pnlUsdOnIt": usd(b["pnlUsdOnIt"])} for b in best_tokens.values()),
                             key=lambda b: (-b["wallets"], -(b["pnlUsdOnIt"] or 0)))[:10],
        "fields": FIELDS,
        "wallets": out_rows,
        "billableCalls": 1 + calls,
        "notes": notes_of(board, sort, bool(ordered)),
    })
    c.out({k: v for k, v in out.items() if v is not None})


if __name__ == "__main__":
    main(sys.argv[1:])
