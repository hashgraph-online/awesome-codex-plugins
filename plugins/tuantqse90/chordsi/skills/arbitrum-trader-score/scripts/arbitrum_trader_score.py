#!/usr/bin/env python3
"""Arbitrum Trader Score (ChordSI): a scorecard of one Arbitrum One wallet's trading, with plain bot signs and its rank on today's board.

Reads the wallet's swaps and average-cost PnL over the history Chord holds (raw tape plus data lake, 59 days on 03/12/2026), its
newest trades (pace, round trips, trades per block), whether the address is a plain wallet or a contract, and today's
top-traders board, then prints the numbers a person needs to judge the PnL: realized and paper profit with their window, win
rate over the tokens it sold, best and worst tokens, trade size and pace, open positions, sales with no known cost, and the
signs that it is a program rather than a person.

usage: arbitrum_trader_score.py WALLET [--top N] [--no-rank]
  WALLET     a 0x address on Arbitrum One
  --top      rows in the best, worst and open-position lists, 1 to 10 (default 3)
  --no-rank  skip today's board (saves one or two calls)
"""
import collections
import io
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "arbitrum-trader-score"

USAGE = "usage: arbitrum_trader_score.py WALLET [--top N] [--no-rank]   (WALLET = a 0x address on Arbitrum One)"
CHAIN = "arbitrum"  # chain id 42161, fixed: this skill is Arbitrum One only
CHAIN_ID = 42161
CHAIN_NAME = "Arbitrum One"  # the key of facts.kind in Chord's address report
WALLET_TIMEOUT = 60    # the wallet route reads the data lake; the board took 5 to 11 s cold on 03/12
DAY = 86_400
BOT_TRADES = 150       # the board's line: more than this many trades in 24 h, or in one token, is a bot
PAGE = 200             # newest trades read from the raw tape
MAX_ROWS = 5_000       # the wallet route keeps the newest 5,000 trades
FLAT_USD = 1           # |realized| under $1 is flat
MATCH_PCT = 1.0        # a buy and a sell within 1 % of each other ...
MATCH_S = 600          # ... in the same token within 10 minutes = a round trip
HOUR_BURST = 60        # 60+ trades inside one hour
FAST_BURST = 20        # 20+ trades inside five minutes
SAME_BLOCK = 5         # 5+ separate transactions in one block
MANY_SENT = 50_000     # 50,000+ transactions sent in the address's life
MAX_RETURN_X = 1_000   # the board's line: a position returning more than this many times its cost has a broken cost basis
BEST_SHARE = 50        # check Chord's scam screen on the best token when it made this share of realized gains or more ...
BEST_MIN_USD = 1_000   # ... and the gains are at least this many dollars
SMALL_USD = 100        # lines about shares and paper are skipped under this many dollars
KINDS = {"eoa": "plain wallet", "delegated": "wallet running delegated code (EIP-7702)", "contract": "contract"}
CHURN_VOLUME = 100_000  # $100,000+ traded ...
CHURN_SHARE = 0.001     # ... for a result under 0.1 % of it


def utc(t):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t / 1000 if t > 1e11 else t))


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def num(v):
    return v if isinstance(v, (int, float)) else 0


def dollars(v):
    v = usd(v) or 0
    return f"-${-v:,}" if v < 0 else f"${v:,}"


def soft(path, params=None, retries=1, timeout=40):
    """A call whose failure is reported, not fatal. Exit 4 (payment needed) still stops the run."""
    sink, old = io.StringIO(), sys.stderr
    sys.stderr = sink
    try:
        d = c.api(path, params, retries=retries, timeout=timeout)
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
            return None, "NO_TRADES"
        return None, d.get("message") or d.get("error") or f"HTTP {d['__http_error__']}"
    return d, None


def wallet_coverage(b):
    """The board's walletCoverage → its share of traded dollars with a known wallet, with a line to say."""
    wc = b.get("walletCoverage")
    if not isinstance(wc, dict) or not isinstance(wc.get("pct"), (int, float)):
        return None
    return {"pct": wc["pct"], "tradeUsd": usd(wc.get("tradeUsd")), "withWalletUsd": usd(wc.get("withWalletUsd")),
            "line": f"Wallets known for {wc['pct']:g} % of the chain's traded dollars in the board's 24 hours."}


def token_row(t, holds=False):
    r = {
        "symbol": t.get("symbol"), "token": t.get("token"),
        "realizedUsd": usd(t.get("realizedUsd")), "paperUsd": usd(t.get("unrealizedUsd")),
        "boughtUsd": usd(t.get("boughtUsd")), "soldUsd": usd(t.get("soldUsd")), "buys": t.get("buys"), "sells": t.get("sells"),
        "soldWithoutCostUsd": usd(t.get("soldWithoutBasisUsd")) or None,
        "over1000x": True if over_x(t) else None,
    }
    if holds or num(t.get("holdsTokens")) > 0:
        priced = isinstance(t.get("lastPriceUsd"), (int, float))
        r["stillHeld"] = {"valueUsd": usd(t.get("holdsUsd")) if priced else None,
                          "costUsd": usd(num(t.get("holdsTokens")) * num(t.get("avgCostUsd"))),
                          "priced": priced}
    return {k: v for k, v in r.items() if v is not None}


def over_x(t):
    """The board's line: realized over MAX_RETURN_X x the cost of what was sold, or paper over MAX_RETURN_X x the cost of what is held."""
    sold_cost = num(t.get("soldUsd")) - num(t.get("soldWithoutBasisUsd")) - num(t.get("realizedUsd"))
    held_cost = num(t.get("holdsTokens")) * num(t.get("avgCostUsd"))
    return ((sold_cost > 0 and num(t.get("realizedUsd")) > MAX_RETURN_X * sold_cost)
            or (held_cost > 0 and num(t.get("unrealizedUsd")) > MAX_RETURN_X * held_cost))


def round_trips(rows):
    """Buy then sell (or sell then buy) of one token, same dollars within MATCH_PCT, within MATCH_S -> number of pairs."""
    by = collections.defaultdict(list)
    for x in sorted(rows, key=lambda x: (num(x.get("ts")), num(x.get("block")), num(x.get("logIndex")))):
        by[x.get("token")].append(x)
    pairs = 0
    for seq in by.values():
        i = 0
        while i < len(seq) - 1:
            a, b = seq[i], seq[i + 1]
            ua, ub = num(a.get("usd")), num(b.get("usd"))
            if (a.get("side") != b.get("side") and max(ua, ub) > 0 and abs(ua - ub) <= MATCH_PCT / 100 * max(ua, ub)
                    and num(b.get("ts")) - num(a.get("ts")) <= MATCH_S):
                pairs += 1
                i += 2
            else:
                i += 1
    return pairs


def busiest(ts, secs):
    """Most trades inside any `secs` seconds."""
    ts = sorted(ts)
    best, j = 0, 0
    for i in range(len(ts)):
        while ts[i] - ts[j] > secs:
            j += 1
        best = max(best, i - j + 1)
    return best


def pace_of(page, now):
    """What the newest trades say about pace. Exact counts only where the page holds every trade of the span."""
    rows = page.get("trades") or []
    complete = not page.get("nextBefore")
    ts = [num(x.get("ts")) for x in rows if x.get("ts")]
    day_ago = now - DAY
    last24 = [x for x in rows if num(x.get("ts")) >= day_ago]
    covers_day = complete or (ts and min(ts) < day_ago)  # the page reaches past 24 h, so every trade of the last 24 h is in it
    per_tok = collections.Counter(x.get("token") for x in last24)
    blocks = collections.defaultdict(set)
    for x in rows:
        blocks[x.get("block")].add(x.get("tx"))
    span_h = (max(ts) - min(ts)) / 3600 if len(ts) > 1 else None
    raw = page.get("window") or {}
    return {
        "rows": rows, "complete": complete,
        "rawFrom": raw.get("fromTs"),
        "last24h": len(last24), "last24hExact": bool(covers_day),
        "maxOneToken24h": max(per_tok.values()) if per_tok else 0,
        "maxOneToken24hSymbol": next((x.get("symbol") for x in last24 if per_tok and x.get("token") == per_tok.most_common(1)[0][0]), None),
        "busiestHour": busiest(ts, 3600) if ts else 0,
        "busiest5min": busiest(ts, 300) if ts else 0,
        "pairs": round_trips(rows),
        "maxTxsOneBlock": max((len(v) for v in blocks.values()), default=0),
        "distinctTxs": len({x.get("tx") for x in rows}),
        "spanHours": span_h,
        "tokens": len({x.get("token") for x in rows}),
    }


def main(argv):
    pos, opt = c.args_of(argv, flags=("no-rank",))
    if len(pos) == 2 and c.ALIASES.get(pos[1].strip().lower()) == CHAIN_ID:
        pos = pos[:1]
    if len(pos) != 1:
        c.die(USAGE)
    raw = pos[0].strip()
    if "." in raw:
        c.die(f"'{raw}' looks like a name, not an address. This skill does not resolve names: ask for the 0x address.")
    w = c.wallet(raw).lower()
    try:
        top = int(opt.get("top", 3))
    except ValueError:
        c.die("--top must be a whole number")
    if not 1 <= top <= 10:
        c.die("--top must be 1 to 10")
    no_rank = bool(opt.get("no-rank"))

    d = c.ok(c.api(f"/v1/chains/{CHAIN}/wallet/{w}", timeout=WALLET_TIMEOUT), "Arbitrum wallet")
    calls = 1
    now = time.time()
    trades = num(d.get("trades"))
    floor = (d.get("ingestFloor") or {}).get("minTradeUsd")
    floor = floor if isinstance(floor, (int, float)) and floor > 0 else None  # Arbitrum had none on 03/12: trades of any size
    win = d.get("window") or {}
    days = win.get("days") or None
    truncated = bool(d.get("truncated"))
    history = d.get("history")
    toks = d.get("tokens") or []

    if not trades:
        c.out({
            "wallet": w, "chain": CHAIN_NAME, "chainId": CHAIN_ID,
            "window": {"from": utc(win.get("fromTs")), "to": utc(win.get("toTs")), "days": days, "history": history},
            "trades": 0,
            "note": (f"No swap{f' of ${floor:,} or more' if floor else ''} by this wallet in Chord's Arbitrum index over this window, so "
                     "there is nothing to score. Transfers, holding, staking and lending are not counted"
                     f"{f', nor swaps under ${floor:,}' if floor else ''}. For what it holds use wallet-xray."),
            "billableCalls": calls,
        })
        return

    if d.get("tradesThroughContract"):
        c.out({"wallet": w, "chain": CHAIN_NAME, "chainId": CHAIN_ID, "trades": trades, "volumeUsd": usd(d.get("volumeUsd")), "tradesThroughContract": True,
               "note": "This wallet trades through a contract: Chord may see only part of its trades, so there is no profit to score.", "billableCalls": calls})
        return

    page, page_why = soft(f"/v1/chains/{CHAIN}/wallet/{w}/trades", {"limit": PAGE})
    calls += 1 if page is not None else 0
    addr, addr_why = soft(f"/v1/security/address/{CHAIN}/{w}", retries=0)
    calls += 1 if addr is not None else 0
    p = pace_of(page, now) if page is not None else None
    pace_day = (len(p["rows"]) / p["spanHours"] * 24) if p is not None and not p["complete"] and p["spanHours"] else None
    span_days = ((num(win.get("toTs")) - num(win.get("fromTs"))) / DAY) if win.get("fromTs") else None
    per_day = trades / max(span_days, 1 / 24) if span_days is not None else None

    # The scorecard over the wallet route's window.
    sold = [t for t in toks if num(t.get("sells")) > 0 and abs(num(t.get("realizedUsd"))) >= FLAT_USD]
    won = [t for t in sold if num(t.get("realizedUsd")) > 0]
    lost = [t for t in sold if num(t.get("realizedUsd")) < 0]
    # A balance that could not be read is null: that token is neither held nor closed. Coins that left without a sale are no exit either.
    unread = [t for t in toks if "holdsTokens" in t and t["holdsTokens"] is None]
    # Under 1 % of what was bought is a crumb (a fee taken in the token), not coins moved away: that position is closed.
    moved = [t for t in toks if isinstance(t.get("leftWithoutSale"), dict) and num(t["leftWithoutSale"].get("costUsd")) > 0.01 * num(t.get("boughtUsd"))]
    exited = [t for t in toks if num(t.get("sells")) > 0 and t.get("holdsTokens") == 0 and t not in moved]
    never_sold = [t for t in toks if num(t.get("sells")) == 0]
    open_pos = [t for t in toks if num(t.get("holdsTokens")) > 0]
    gains = sum(num(t.get("realizedUsd")) for t in won)
    best = sorted(won, key=lambda t: -num(t.get("realizedUsd")))[:top]
    worst = sorted(lost, key=lambda t: num(t.get("realizedUsd")))[:top]
    buys = sum(num(t.get("buys")) for t in toks)
    sells = sum(num(t.get("sells")) for t in toks)
    bought = sum(num(t.get("boughtUsd")) for t in toks)
    sold_usd = sum(num(t.get("soldUsd")) for t in toks)
    no_cost = num(d.get("soldWithoutBasisUsd"))
    vol = num(d.get("volumeUsd"))
    total = d.get("totalUsd") if isinstance(d.get("totalUsd"), (int, float)) else None
    priced_open = [t for t in open_pos if isinstance(t.get("lastPriceUsd"), (int, float))]
    unpriced_open = [t for t in open_pos if not isinstance(t.get("lastPriceUsd"), (int, float))]
    open_sorted = sorted(open_pos, key=lambda t: -num(t.get("holdsTokens")) * num(t.get("avgCostUsd")))[:top]
    max_tok = max(toks, key=lambda t: num(t.get("buys")) + num(t.get("sells")), default=None)
    odd = [t for t in toks if over_x(t)]

    window = {
        "from": utc(win.get("fromTs")), "to": utc(win.get("toTs")), "days": days, "profitFrom": utc((d.get("profit") or {}).get("fromTs")), "history": history,
        "historyMeaning": {"raw+lake": "Chord's raw tape plus its data lake: every day from `from` to now",
                           "raw": "the raw tape alone (it starts 2026-10-29 on Arbitrum)",
                           "raw (lake unavailable)": "the raw tape alone: the older history did not answer, so the window is short"}.get(history),
    }
    if truncated:
        window["truncated"] = (f"more than {MAX_ROWS:,} trades: only the newest {MAX_ROWS:,} are counted and `from` is the oldest of them. "
                               "Buys before it are missing, so their sales land in soldWithoutCostUsd.")

    score = {
        "realizedUsd": usd(d.get("realizedUsd")), "paperUsd": usd(d.get("unrealizedUsd")), "totalUsd": usd(total),
        "volumeUsd": usd(vol), "trades": trades, "buys": buys, "sells": sells,
        "avgTradeUsd": usd(vol / trades) if trades else None,
        "avgBuyUsd": usd(bought / buys) if buys else None, "avgSellUsd": usd(sold_usd / sells) if sells else None,
        "tradesPerDayOverWindow": round(per_day, 1) if per_day is not None else None,
        "tokensTraded": len(toks),
        "winRate": {
            "over": "tokens it sold with a known cost (closed all or part of the position)",
            "tokensSold": len(sold), "won": len(won), "lost": len(lost),
            "pct": round(len(won) / len(sold) * 100, 1) if sold else None,
        },
        "fullyExited": len(exited), "neverSold": len(never_sold),
        "bestTokenShareOfGainsPct": round(num(best[0].get("realizedUsd")) / gains * 100, 1) if best and gains > 0 else None,
        "soldWithoutCostUsd": usd(no_cost),
        "soldWithoutCostPctOfSales": round(no_cost / sold_usd * 100, 1) if sold_usd > 0 else None,
    }
    if odd:
        score["over1000x"] = {
            "tokens": [f"{t.get('symbol')} {t.get('token')}" for t in odd],
            "realizedUsd": usd(sum(num(t.get("realizedUsd")) for t in odd)), "paperUsd": usd(sum(num(t.get("unrealizedUsd")) for t in odd)),
            "realizedWithoutThemUsd": usd(num(d.get("realizedUsd")) - sum(num(t.get("realizedUsd")) for t in odd)),
            "meaning": f"positions returning more than {MAX_RETURN_X:,}x their cost: a broken cost basis (one huge buy at a near-zero price "
                       "makes every sale look like profit). The board leaves them out of every figure.",
        }
    lines = []
    if unread:
        why = (d.get("balances") or {}).get("reason")
        score["balancesUnread"] = {"tokens": len(unread), "reason": why}
        lines.append(f"The balance of {len(unread)} token{'s' if len(unread) != 1 else ''} could not be read{f' ({why})' if why else ''}: "
                     "counted neither as held nor as closed, and not in the paper figure.")
    if moved:
        moved_cost = sum(num(t["leftWithoutSale"].get("costUsd")) for t in moved)
        score["leftWithoutSale"] = {"tokens": len(moved), "costUsd": usd(moved_cost)}
        lines.append(f"{len(moved)} token{'s' if len(moved) != 1 else ''} it bought ({dollars(moved_cost)}) left the wallet without a sale "
                     "(sent away, deposited, or held by a contract it signs for): in no profit figure.")
    if sold and len(sold) < 5:
        lines.append(f"Only {len(sold)} token{'s' if len(sold) != 1 else ''} sold in the window: too few to call the win rate a pattern.")
    if score["bestTokenShareOfGainsPct"] and score["bestTokenShareOfGainsPct"] >= 80 and gains >= SMALL_USD:
        lines.append(f"{score['bestTokenShareOfGainsPct']} % of its realized gains came from one token "
                     f"({best[0].get('symbol') or best[0].get('token')}).")
    if score["soldWithoutCostPctOfSales"] and score["soldWithoutCostPctOfSales"] >= 25:
        lines.append(f"{score['soldWithoutCostPctOfSales']} % of what it sold ({dollars(no_cost)}) has no known cost in the window "
                     f"(bought before it{', before the 5,000-trade cap' if truncated else ''} or received by transfer): that part is not in "
                     "the PnL either way.")
    if abs(num(d.get("unrealizedUsd"))) >= SMALL_USD and abs(num(d.get("unrealizedUsd"))) > abs(num(d.get("realizedUsd"))):
        lines.append("Most of the result is paper (still held at the last price), not cash taken out.")
    if odd:
        lines.append(f"{len(odd)} position{'s' if len(odd) != 1 else ''} return more than {MAX_RETURN_X:,}x {'their' if len(odd) != 1 else 'its'} "
                     f"cost (a broken cost basis): realized without {'them' if len(odd) != 1 else 'it'} is "
                     f"{dollars(score['over1000x']['realizedWithoutThemUsd'])}.")

    # Chord's scam screen on the token that made most of the profit (the board leaves flagged tokens out of every figure).
    best_check = None
    if best and gains >= BEST_MIN_USD and num(best[0].get("realizedUsd")) / gains * 100 >= BEST_SHARE:
        bt = best[0]
        tp, why = soft(f"/v1/chains/{CHAIN}/token/{bt.get('token')}/pnl", {"window": "3d"})
        best_check = {"symbol": bt.get("symbol"), "token": bt.get("token"), "shareOfGainsPct": score["bestTokenShareOfGainsPct"]}
        if tp is None:
            best_check.update({"read": False, "reason": "no indexed trade of it in the last 3 days, so the screen was not read"
                               if why == "NO_TRADES" else why})
        else:
            calls += 1
            sc = tp.get("screen")
            best_check.update({
                "read": True,
                "screen": ({"level": sc.get("level"), "why": sc.get("why") or sc.get("reasons")} if isinstance(sc, dict) else "not flagged"),
                "fullExitPct": tp.get("fullExitPct"),
            })
            if isinstance(sc, dict):
                lines.append(f"Its best token ({bt.get('symbol') or bt.get('token')}, {score['bestTokenShareOfGainsPct']} % of its realized gains) "
                             f"is flagged {sc.get('level')} by Chord's scam screen: the board leaves that token out of every PnL figure.")
            if isinstance(tp.get("fullExitPct"), (int, float)):
                best_check["fullExitMeaning"] = (f"a taxed token: a wallet that sold everything it bought shows {tp['fullExitPct']} % sold, so "
                                                 "the rest it seems to hold is the tax, not a position.")

    open_block = {
        "tokens": len(open_pos), "priced": len(priced_open), "unpriced": len(unpriced_open),
        "pricedValueUsd": usd(sum(num(t.get("holdsUsd")) for t in priced_open)),
        "pricedCostUsd": usd(sum(num(t.get("holdsTokens")) * num(t.get("avgCostUsd")) for t in priced_open)),
        "paperUsd": usd(sum(num(t.get("unrealizedUsd")) for t in priced_open)),
        "unpricedCostUsd": usd(sum(num(t.get("holdsTokens")) * num(t.get("avgCostUsd")) for t in unpriced_open)),
        "largest": [token_row(t, holds=True) for t in open_sorted],
        "meaning": ("held = what the wallet holds now of the tokens it traded"
                    + (f"; sales under ${floor:,} are not indexed" if floor else "")
                    + ". Unpriced = no price in Chord's index in the last 7 days: value and paper count as 0."),
    }

    # Bot signs.
    signs = []
    if p is not None:
        if p["last24h"] > BOT_TRADES:
            signs.append({"sign": "over150In24h", "value": p["last24h"],
                          "line": f"{p['last24h']}{'' if p['last24hExact'] else '+'} trades in the last 24 hours: over the board's bot line "
                                  f"({BOT_TRADES})."})
        if p["maxOneToken24h"] > BOT_TRADES:
            signs.append({"sign": "over150OneToken24h", "value": p["maxOneToken24h"],
                          "line": f"{p['maxOneToken24h']} trades in one token ({p['maxOneToken24hSymbol']}) in 24 hours."})
        if p["busiest5min"] >= FAST_BURST:
            signs.append({"sign": "fastBurst", "value": p["busiest5min"],
                          "line": f"{p['busiest5min']} trades inside five minutes."})
        if p["busiestHour"] >= HOUR_BURST:
            signs.append({"sign": "burst", "value": p["busiestHour"],
                          "line": f"{p['busiestHour']} trades inside one hour (one a minute or faster)."})
        if p["pairs"] >= 5 and 2 * p["pairs"] >= 0.3 * len(p["rows"]):
            signs.append({"sign": "matchedSizes", "value": p["pairs"],
                          "line": f"{2 * p['pairs']} of its newest {len(p['rows'])} trades are buy and sell pairs of the same dollar size "
                                  f"(within {MATCH_PCT:g} %) in one token within 10 minutes: round trips, not position taking."})
        if p["maxTxsOneBlock"] >= SAME_BLOCK:
            signs.append({"sign": "sameBlock", "value": p["maxTxsOneBlock"],
                          "line": f"{p['maxTxsOneBlock']} separate transactions of it landed in one block."})
    if max_tok and span_days and num(max_tok.get("buys")) + num(max_tok.get("sells")) > BOT_TRADES * max(span_days, 1):
        n = num(max_tok.get("buys")) + num(max_tok.get("sells"))
        signs.append({"sign": "oneTokenAllDay", "value": n,
                      "line": f"{n:,} trades in one token ({max_tok.get('symbol')}) over {span_days:.1f} days: more than {BOT_TRADES} a day "
                              "on average."})
    if truncated:
        signs.append({"sign": "over5000", "value": trades, "line": f"more than {MAX_ROWS:,} trades in the window."})
    if total is not None and vol >= CHURN_VOLUME and abs(total) < CHURN_SHARE * vol:
        signs.append({"sign": "tinyResultHugeVolume", "value": usd(total),
                      "line": f"{dollars(vol)} traded for a result of {dollars(total)}: in-and-out trading, not position taking."})
    facts = (addr or {}).get("facts") or {}
    kinds = facts.get("kind") or {}
    kind = kinds.get(CHAIN_NAME) or next(iter(kinds.values()), None) if isinstance(kinds, dict) else None
    sent = facts.get("transactionsSent")
    if kind == "contract":
        signs.append({"sign": "contract", "value": kind, "line": "the address is a contract, not a plain wallet."})
    if isinstance(sent, int) and sent >= MANY_SENT:
        signs.append({"sign": "manyTxsSent", "value": sent,
                      "line": f"it has sent {sent:,} transactions in its life: far past what a person sends by hand."})
    if p is not None and isinstance(sent, int) and p["distinctTxs"] > sent:
        signs.append({"sign": "moreSwapsThanSent", "value": p["distinctTxs"],
                      "line": f"credited with at least {p['distinctTxs']} swap transactions but it has sent only {sent:,} in its life: other "
                              "addresses send the swaps it receives."})
    is_bot = p is not None and (p["last24h"] > BOT_TRADES or p["maxOneToken24h"] > BOT_TRADES)

    # Today's board.
    board = None
    if no_rank:
        board = {"read": False, "reason": "skipped (--no-rank)"}
    elif is_bot:
        board = {"onBoard": False, "reason": f"over {BOT_TRADES} trades in the last 24 hours (in all, or in one token): the board leaves "
                                             "wallets like this out as bots, so it has no rank."}
    elif p is not None and p["last24h"] == 0:
        board = {"onBoard": False, "reason": "no indexed trade in the last 24 hours, so it cannot be on today's board."}
    else:
        b, why = soft(f"/v1/chains/{CHAIN}/traders", {"wallet": w}, timeout=WALLET_TIMEOUT)
        if b is None:
            board = {"read": False, "reason": why}
        else:
            calls += 1
            bw = b.get("window") or {}
            lo = b.get("leftOut") or {}
            base = {"window": {"hours": bw.get("hours"), "from": utc(bw.get("fromTs")), "to": utc(bw.get("toTs"))},
                    "boardUpdated": utc(b.get("updatedAt")), "tradersCounted": b.get("traders"),
                    "inProfit": b.get("inProfit"), "atLoss": b.get("atLoss"), "botsLeftOut": b.get("botsLeftOut"),
                    "walletCoverage": wallet_coverage(b),
                    "leftOut": (f"{lo.get('screenedTokens')} tokens Chord's scam screen flags (scam or suspect) and "
                                f"{lo.get('over1000x')} positions returning more than {MAX_RETURN_X:,}x their cost are in no figure"
                                + ("" if lo.get("screenMeasured", True) else "; the screen could not be read this time, so flagged tokens may "
                                   "be counted") + ".")}
            found = next((x for x in b.get("wallets") or [] if (x.get("wallet") or "").lower() == w), None)
            if found:
                rk = found.get("rank") or {}
                bt = found.get("bestToken") or {}
                board = {**base, "onBoard": True,
                         "rank": {"realized": rk.get("realized"), "total": rk.get("total"), "roi": rk.get("roi")},
                         "rankLine": f"#{rk.get('realized')} by realized profit and #{rk.get('total')} by total of "
                                     f"{num(b.get('traders')):,} wallets counted in the last 24 hours"
                                     + (f", #{rk.get('roi')} by return" if rk.get("roi") else ""),
                         "today": {"realizedUsd": usd(found.get("realizedUsd")), "paperUsd": usd(found.get("unrealizedUsd")),
                                   "pnlUsd": usd(found.get("pnlUsd")), "roiPct": found.get("roiPct"), "trades": found.get("trades"),
                                   "tokens": found.get("tokens"), "tokensWon": found.get("tokensWon"), "tokensLost": found.get("tokensLost"),
                                   "heldUnmarked": found.get("heldUnmarked"), "soldWithoutCost": found.get("soldWithoutCost"),
                                   "leftOutTokens": found.get("leftOutTokens") or None,
                                   "bestToken": {"symbol": bt.get("symbol"), "token": bt.get("address"), "pnlUsd": usd(bt.get("pnlUsd")),
                                                 "boughtUsd": usd(bt.get("boughtUsd"))},
                                   "lastTrade": utc(found.get("lastTs"))},
                         }
                if found.get("sameSize"):
                    sz = found["sameSize"]
                    board["sameSize"] = (f"{sz.get('wallets')} wallets on today's board bought its best token for the same "
                                         f"${sz.get('boughtUsd'):,}: a pattern worth a look (the arbitrum-early-buyers skill shows whether "
                                         "they bought in the same block).")
            else:
                board = {**base, "onBoard": False,
                         "reason": "not in today's top 300 of any order (realized, total or return): the board keeps 300 wallets of each. "
                                   "Its 24-hour profit, after screened tokens and positions over 1,000x are left out, is below that line."}

    notes = [
        "One PnL rule: each sale is set against what the wallet held before it, at average cost; paper = what it holds now x the last price, "
        "minus its cost. Tokens moved in count from their price at arrival. A sale with no known purchase is left out of the PnL and shown "
        "as soldWithoutCostUsd.",
        "The PnL counts trades since `window.profitFrom`, which can be later than `window.from`: sales before it are in the volume, not in "
        "the PnL and not in soldWithoutCostUsd.",
        "The scorecard covers `window` (59 days on 03/12 when history is raw+lake) and counts every token; today's board covers the last "
        "24 hours with its own mark (the last-hour VWAP over 5+ wallets and $2,000+) and leaves out tokens Chord's scam screen flags and "
        "positions over 1,000x their cost, so the two sets of numbers differ.",
        "Past profit says nothing about the next trade. These are numbers about what the wallet did, not advice to copy it, buy or sell.",
    ]
    if floor:
        notes.insert(1, f"Arbitrum trades under ${floor:,} are not indexed: small trades are missing, so coins sold in pieces under "
                        f"${floor:,} read as gone from the wallet without a sale.")
    if page is None:
        notes.append(f"The newest-trades read did not answer ({page_why}): pace and round-trip signs are missing, not clean.")
    if addr is None:
        notes.append(f"The address check did not answer ({addr_why}): wallet or contract is unknown.")
    c.out({
        "wallet": w, "chain": CHAIN_NAME, "chainId": CHAIN_ID, "explorer": f"https://arbiscan.io/address/{w}",
        "window": window,
        "score": score,
        "scoreLines": lines or None,
        "bestTokens": [token_row(t) for t in best],
        "bestTokenCheck": best_check,
        "worstTokens": [token_row(t) for t in worst],
        "openPositions": open_block,
        "newestTrades": ({"read": len(p["rows"]), "allOfRawTape": p["complete"], "rawTapeFrom": utc(p["rawFrom"]),
                          "last24h": p["last24h"], "last24hIsMinimum": not p["last24hExact"] or None, "tokens": p["tokens"],
                          "spanHours": round(p["spanHours"], 2) if p["spanHours"] is not None else None,
                          "perDayAtThisPace": round(pace_day) if pace_day else None,
                          "busiestHour": p["busiestHour"], "busiest5min": p["busiest5min"], "roundTripPairs": p["pairs"], "maxTxsInOneBlock": p["maxTxsOneBlock"]}
                         if p is not None else {"read": False, "reason": page_why}),
        "address": ({"kind": KINDS.get(kind, kind), "transactionsSent": sent,
                     "goplusFlags": facts.get("goplusFlags") or [],
                     "meaning": "GoPlus flags = a known scam, theft or sanctions record; none is not proof of anything."}
                    if addr is not None else {"read": False, "reason": addr_why}),
        "botSigns": signs,
        "botReading": (f"{len(signs)} bot sign{'s' if len(signs) != 1 else ''} in these numbers: signs, not proof." if signs
                       else "no bot sign in these numbers (that does not prove a person trades it)."),
        "board": board,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
