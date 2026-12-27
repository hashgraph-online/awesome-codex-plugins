#!/usr/bin/env python3
"""Robinhood Chain Trader Score (ChordSI): a scorecard of one Robinhood Chain wallet's trading, with plain bot signs and its
rank on today's board.

Reads the wallet's average-cost PnL per token over every swap Chord holds for it on Robinhood Chain, whether the address is a
plain wallet or a contract and how many transactions it has sent, and today's top-traders board, then prints the numbers a
person needs to judge the PnL: realized and paper profit, win rate over the tokens it sold, best and worst tokens, open
positions, tokens that arrived by transfer or left without a sale, and the signs that it is a program rather than a person.
The wallet's own trade list is not read (that route is slow on Robinhood Chain), so pace signs are not part of this answer.

usage: robinhood_trader_score.py WALLET [--top N] [--no-rank]
  WALLET     a 0x address on Robinhood Chain
  --top      rows in the best, worst and open-position lists, 1 to 10 (default 3)
  --no-rank  skip today's board (saves one or two calls)
"""
import io
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-trader-score"

USAGE = "usage: robinhood_trader_score.py WALLET [--top N] [--no-rank]   (WALLET = a 0x address on Robinhood Chain)"
EXPLORER = "https://robinhoodchain.blockscout.com/address/"
BOT_TRADES = 150       # the board's line: more than this many trades in 24 h, or in one token, is a bot
FLAT_USD = 1           # |realized| under $1 is flat
MANY_SENT = 50_000     # 50,000+ transactions sent in the address's life
MAX_RETURN_X = 1_000   # the board's line: a position returning more than this many times its cost has a broken cost basis
BEST_SHARE = 50        # check Chord's scam screen on the best token when it made this share of realized gains or more ...
BEST_MIN_USD = 1_000   # ... and the gains are at least this many dollars
SMALL_USD = 100        # lines about shares and paper are skipped under this many dollars
STALE_MIN = 15         # an answer older than this many minutes is called out
KINDS = {"eoa": "plain wallet", "delegated": "wallet running delegated code (EIP-7702)", "contract": "contract"}


def utc(t):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t / 1000 if t > 1e11 else t))


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def dollars(v):
    v = usd(v) or 0
    return f"-${-v:,}" if v < 0 else f"${v:,}"


def soft(path, params=None, retries=1, timeout=30):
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
            return None, ("Chord's API asked to slow down (HTTP 429; without a key one IP address runs at most 10 checks every 10 "
                          "minutes): run again later, or set CHORD_API_KEY.")
        return None, (f"Chord's API did not answer (HTTP {st}): run again in a minute." if st
                      else "Chord's API did not answer (busy, down or the network failed): run again in a minute.")
    finally:
        sys.stderr = old
    if isinstance(d, dict) and "__http_error__" in d:
        if d.get("error") == "NO_TRADES":
            return None, "NO_TRADES"
        return None, d.get("message") or d.get("error") or f"HTTP {d['__http_error__']}"
    return d, None


def over_x(t):
    """The board's line: a position whose result is more than MAX_RETURN_X times its cost (roiPct is result / cost x 100)."""
    return num(t.get("roiPct")) > (MAX_RETURN_X - 1) * 100


def bought_value(t):
    """What the part it bought on the tape is worth now: the balance's value minus what arrived by transfer."""
    return max(0.0, num(t.get("curValue")) - num(t.get("untrackedValue")))


def token_row(t, holds=False):
    r = {
        "symbol": t.get("symbol"), "token": t.get("token"),
        "realizedUsd": usd(t.get("realizedUsd")), "paperUsd": usd(t.get("unrealizedUsd")), "totalUsd": usd(t.get("totalUsd")),
        "roiPct": round(t["roiPct"], 1) if isinstance(t.get("roiPct"), (int, float)) else None,
        "over1000x": True if over_x(t) else None,
    }
    if holds or num(t.get("curAmount")) > 0:
        priced = num(t.get("curValue")) > 0
        r["stillHeld"] = {"valueUsd": usd(bought_value(t)) if priced else None, "costUsd": usd(t.get("costRemaining")),
                          "priced": priced}
    if num(t.get("untrackedAmount")) > 0:
        r["arrivedByTransferUsd"] = usd(t.get("untrackedValue"))
    return {k: v for k, v in r.items() if v is not None}


def main(argv):
    pos, opt = c.args_of(argv, flags=("no-rank",))
    if len(pos) == 2 and c.ALIASES.get(pos[1].strip().lower()) == 4663:
        pos = pos[:1]
    if len(pos) == 2 and c.ALIASES.get(pos[0].strip().lower()) == 4663:
        pos = pos[1:]
    if len(pos) == 2 and (pos[1].strip().lower() in c.ALIASES or pos[0].strip().lower() in c.ALIASES):
        c.die("This skill reads Robinhood Chain (4663) only. For another chain use wallet-pnl or bsc-trader-score.")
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

    d = c.ok(c.api(f"/v1/portfolio/{w}/pnl", {"chain": "4663"}, timeout=60), "Robinhood Chain wallet PnL")
    calls = 1
    toks = [t for t in d.get("tokens") or [] if isinstance(t, dict)]
    upd = d.get("updatedAt")
    age_min = round((time.time() * 1000 - upd) / 60000, 1) if isinstance(upd, (int, float)) else None

    if d.get("tradesThroughContract"):
        c.out({"wallet": w, "chain": "Robinhood Chain", "chainId": 4663, "explorer": EXPLORER + w, "tradesThroughContract": True,
               "note": "This wallet trades through a contract: Chord may see only part of its trades, so there is no profit to score.", "billableCalls": calls})
        return

    if not toks:
        c.out({
            "wallet": w, "chain": "Robinhood Chain", "chainId": 4663, "explorer": EXPLORER + w,
            "tokens": 0,
            "note": ("No swap by this wallet on Robinhood Chain in Chord's index, so there is nothing to score. Two other reasons look "
                     "the same: Robinhood Chain matches a swap to its wallet a few hours after it lands, so a wallet that only traded "
                     "in the last hours shows nothing yet; and this route answers an empty list when its read fails, so run it again "
                     "in a minute before saying the wallet never traded. Transfers and holding are not counted; for what it holds use "
                     "wallet-xray."),
            "billableCalls": calls,
        })
        return

    addr, addr_why = soft(f"/v1/security/address/robinhood/{w}", retries=0)
    calls += 1 if addr is not None else 0

    # The scorecard over every swap Chord holds for the wallet on Robinhood Chain.
    sold = [t for t in toks if abs(num(t.get("realizedUsd"))) >= FLAT_USD]
    won = [t for t in sold if num(t.get("realizedUsd")) > 0]
    lost = [t for t in sold if num(t.get("realizedUsd")) < 0]
    open_pos = [t for t in toks if num(t.get("curAmount")) > 0 and num(t.get("costRemaining")) > 0]
    priced_open = [t for t in open_pos if num(t.get("curValue")) > 0]
    unpriced_open = [t for t in open_pos if num(t.get("curValue")) <= 0]
    gains = sum(num(t.get("realizedUsd")) for t in won)
    best = sorted(won, key=lambda t: -num(t.get("realizedUsd")))[:top]
    worst = sorted(lost, key=lambda t: num(t.get("realizedUsd")))[:top]
    untracked = [t for t in toks if num(t.get("untrackedAmount")) > 0]
    odd = [t for t in toks if over_x(t)]
    realized, paper, total = num(d.get("realized")), num(d.get("unrealized")), num(d.get("total"))
    unread = d.get("realized") is not None and d.get("total", 0) is None  # some balances did not come: what is open is unknown, not 0
    ews = d.get("exitedWithoutSale") if isinstance(d.get("exitedWithoutSale"), dict) else None

    score = {
        "realizedUsd": usd(realized), "paperUsd": None if unread else usd(paper), "totalUsd": None if unread else usd(total),
        "tokensTraded": len(toks),
        "winRate": {
            "over": "tokens it sold (all or part) with a realized result of $1 or more either way",
            "tokensSold": len(sold), "won": len(won), "lost": len(lost),
            "pct": round(len(won) / len(sold) * 100, 1) if sold else None,
        },
        "neverSold": len(toks) - len(sold),
        "bestTokenShareOfGainsPct": round(num(best[0].get("realizedUsd")) / gains * 100, 1) if best and gains > 0 else None,
        "lossesUsd": usd(sum(num(t.get("realizedUsd")) for t in lost)),
    }
    if odd:
        score["over1000x"] = {
            "tokens": [f"{t.get('symbol')} {t.get('token')}" for t in odd],
            "realizedUsd": usd(sum(num(t.get("realizedUsd")) for t in odd)), "paperUsd": usd(sum(num(t.get("unrealizedUsd")) for t in odd)),
            "realizedWithoutThemUsd": usd(realized - sum(num(t.get("realizedUsd")) for t in odd)),
            "meaning": f"positions whose result is more than {MAX_RETURN_X:,}x their cost. On a meme that ran this can be real, but it is "
                       "also what a broken cost basis looks like (a tiny buy at a near-zero price), and Chord's 24-hour boards leave "
                       "such positions out of every figure.",
        }
    lines = []
    if unread:
        lines.append("Some of its balances could not be read: its paper profit and its total are unknown, not zero. The realized figure stands.")
    if sold and len(sold) < 5:
        lines.append(f"Only {len(sold)} token{'s' if len(sold) != 1 else ''} sold: too few to call the win rate a pattern.")
    if len(won) >= 20 and not lost:
        lines.append(f"It sold {len(won)} tokens at a profit and none at a loss: an unusual record. Past profit says nothing about "
                     "the next trade.")
    if score["bestTokenShareOfGainsPct"] and score["bestTokenShareOfGainsPct"] >= 80 and gains >= SMALL_USD:
        lines.append(f"{score['bestTokenShareOfGainsPct']} % of its realized gains came from one token "
                     f"({best[0].get('symbol') or ''} {best[0].get('token')}).")
    if abs(paper) >= SMALL_USD and abs(paper) > abs(realized):
        lines.append("Most of the result is paper (still held, at the last price), not cash taken out.")
    if odd:
        lines.append(f"{len(odd)} position{'s return' if len(odd) != 1 else ' returns'} more than {MAX_RETURN_X:,}x {'their' if len(odd) != 1 else 'its'} "
                     f"cost: realized without {'them' if len(odd) != 1 else 'it'} is {dollars(score['over1000x']['realizedWithoutThemUsd'])}.")
    if ews and num(ews.get("tokens")) > 0 and num(ews.get("costUsd")) >= SMALL_USD:
        lines.append(f"{ews['tokens']} token{'s' if ews['tokens'] != 1 else ''} bought for {dollars(ews.get('costUsd'))} left the wallet "
                     "with no sale on the tape (sent away, or sold through a contract the tape credits to another address): that "
                     "cost is in no PnL figure.")
    if unpriced_open and sum(num(t.get("costRemaining")) for t in unpriced_open) >= SMALL_USD:
        lines.append(f"{len(unpriced_open)} held token{'s' if len(unpriced_open) != 1 else ''} with no price "
                     f"(cost {dollars(sum(num(t.get('costRemaining')) for t in unpriced_open))}) count as 0 paper: unknown, not a loss.")

    # Chord's scam screen on the token that made most of the profit (the board leaves flagged tokens out of every figure).
    best_check = None
    if best and gains >= BEST_MIN_USD and num(best[0].get("realizedUsd")) / gains * 100 >= BEST_SHARE:
        bt = best[0]
        tp, why = soft(f"/v1/rh/token/{bt.get('token')}/pnl", {"window": "3d"}, timeout=60)
        best_check = {"symbol": bt.get("symbol"), "token": bt.get("token"), "shareOfGainsPct": score["bestTokenShareOfGainsPct"]}
        if tp is None:
            best_check.update({"read": False, "reason": "no trade of it with a known wallet in the last 3 days, so the screen was not "
                               "read" if why == "NO_TRADES" else why})
        else:
            calls += 1
            sc = tp.get("screen")
            best_check.update({
                "read": True,
                "screen": ({"level": sc.get("level"), "why": sc.get("why") or sc.get("reasons")} if isinstance(sc, dict) else "not flagged"),
                "fullExitPct": tp.get("fullExitPct"),
            })
            if isinstance(sc, dict) and sc.get("level") in ("scam", "suspect"):
                lines.append(f"Its best token ({bt.get('symbol') or bt.get('token')}, {score['bestTokenShareOfGainsPct']} % of its realized "
                             f"gains) is flagged {sc.get('level')} by Chord's scam screen: the board leaves that token out of every PnL figure.")
            if isinstance(tp.get("fullExitPct"), (int, float)):
                best_check["fullExitMeaning"] = (f"a taxed token: a wallet that sold everything it bought shows {tp['fullExitPct']} % sold, "
                                                 "so the rest it seems to hold is the tax, not a position.")

    open_sorted = sorted(open_pos, key=lambda t: -num(t.get("costRemaining")))[:top]
    open_block = {
        "tokens": len(open_pos), "priced": len(priced_open), "unpriced": len(unpriced_open),
        "pricedValueUsd": usd(sum(bought_value(t) for t in priced_open)),
        "pricedCostUsd": usd(sum(num(t.get("costRemaining")) for t in priced_open)),
        "paperUsd": usd(sum(num(t.get("unrealizedUsd")) for t in priced_open)),
        "unpricedCostUsd": usd(sum(num(t.get("costRemaining")) for t in unpriced_open)),
        "largest": [token_row(t, holds=True) for t in open_sorted],
        "meaning": ("held = what it bought on the tape and still has on chain, valued at the last price Chord has (tokens that "
                    "arrived by transfer are apart, in arrivedByTransfer); cost = what that part cost on average. Unpriced = no "
                    "recent price: value and paper count as 0, which is unknown, not a loss."),
    }

    # Bot signs: only the ones these reads can show.
    signs = []
    facts = (addr or {}).get("facts") or {}
    kind = (facts.get("kind") or {}).get("Robinhood Chain")
    sent = facts.get("transactionsSent")
    if kind == "contract":
        signs.append({"sign": "contract", "value": kind, "line": "the address is a contract, not a plain wallet."})
    if isinstance(sent, int) and sent < len(toks):
        signs.append({"sign": "moreSwapsThanSent", "value": sent,
                      "line": f"credited with swaps in {len(toks)} tokens but it has sent only {sent:,} transaction"
                              f"{'s' if sent != 1 else ''} itself: other addresses send the swaps it receives (a router, a contract, "
                              "or an address that only receives, such as a burn address). Its PnL is not one trader's."})
    if isinstance(sent, int) and sent >= MANY_SENT:
        signs.append({"sign": "manyTxsSent", "value": sent,
                      "line": f"it has sent {sent:,} transactions in its life: far past what a person sends by hand."})

    # Today's board.
    board, board_row = None, None
    if no_rank:
        board = {"read": False, "reason": "skipped (--no-rank)"}
    else:
        b, why = soft("/v1/rh/traders", {"wallet": w}, timeout=60)
        if b is None:
            board = {"read": False, "reason": why}
        else:
            calls += 1
            bw = b.get("window") or {}
            lo = b.get("leftOut") or {}
            wc = b.get("walletCoverage") or {}
            base = {"window": {"hours": bw.get("hours"), "from": utc(bw.get("fromTs")), "to": utc(bw.get("toTs"))},
                    "boardUpdated": utc(b.get("updatedAt")), "tradersCounted": b.get("traders"),
                    "inProfit": b.get("inProfit"), "atLoss": b.get("atLoss"), "botsLeftOut": b.get("botsLeftOut"),
                    "walletCoverage": {"pct": wc.get("pct"), "meaning": "share of the last 24 hours' traded dollars matched to a "
                                       "wallet; the rest (mostly the last 2 to 3 hours) is in no board figure yet"} if wc else None,
                    "leftOut": (f"{lo.get('screenedTokens')} tokens Chord's scam screen flags (scam or suspect) and "
                                f"{lo.get('over1000x')} positions returning more than {MAX_RETURN_X:,}x their cost are in no figure"
                                + ("" if lo.get("screenMeasured", True) else "; the screen could not be read this time, so flagged tokens may "
                                   "be counted") + ".")}
            found = next((x for x in b.get("wallets") or [] if (x.get("wallet") or "").lower() == w), None)
            if found:
                board_row = found
                rk = found.get("rank") or {}
                bt = found.get("bestToken") or {}
                board = {**base, "onBoard": True,
                         "rank": {"realized": rk.get("realized"), "total": rk.get("total"), "roi": rk.get("roi")},
                         "rankLine": f"#{rk.get('realized')} by realized profit and #{rk.get('total')} by total of "
                                     f"{num(b.get('traders')):,} wallets counted in the last 24 hours"
                                     + (f", #{rk.get('roi')} by return" if rk.get("roi") else ""),
                         "today": {k: v for k, v in {
                             "realizedUsd": usd(found.get("realizedUsd")), "paperUsd": usd(found.get("unrealizedUsd")),
                             "pnlUsd": usd(found.get("pnlUsd")), "roiPct": found.get("roiPct"), "trades": found.get("trades"),
                             "boughtUsd": usd(found.get("boughtUsd")), "soldUsd": usd(found.get("soldUsd")),
                             "tokens": found.get("tokens"), "tokensWon": found.get("tokensWon"), "tokensLost": found.get("tokensLost"),
                             "heldUnmarked": found.get("heldUnmarked"), "soldWithoutCost": found.get("soldWithoutCost"),
                             "leftOutTokens": found.get("leftOutTokens") or None,
                             "bestToken": {"symbol": bt.get("symbol"), "token": bt.get("address"), "pnlUsd": usd(bt.get("pnlUsd")),
                                           "boughtUsd": usd(bt.get("boughtUsd"))},
                             "lastTrade": utc(found.get("lastTs"))}.items() if v is not None},
                         "notABot": f"on the board, so {BOT_TRADES} trades or fewer in the last 24 hours, in all and in any one token "
                                    "(the board's bot line), counting the trades matched to it so far",
                         }
                if found.get("sameSize"):
                    sz = found["sameSize"]
                    board["sameSize"] = (f"{sz.get('wallets')} wallets on today's board bought its best token for the same "
                                         f"${sz.get('boughtUsd'):,}: a pattern worth a look (the robinhood-early-buyers skill shows "
                                         "whether they bought in the same block).")
            else:
                board = {**base, "onBoard": False,
                         "reason": "not in today's top 300 of any order (realized, total or return). That can mean its 24-hour profit "
                                   "(screened tokens and positions over 1,000x left out) is below that line, that it did not trade in "
                                   "the last 24 hours, that its newest trades are not matched to it yet, or that it is a bot (more than "
                                   f"{BOT_TRADES} trades in 24 hours, or in one token): the board does not say which."
                                   + (f" Its {odd[0].get('symbol') or odd[0].get('token')} position returns more than {MAX_RETURN_X:,}x "
                                      "its cost, and the board leaves such positions out of every figure: that alone can keep it off."
                                      if odd else "")}

    window = {
        "covers": "every swap Chord holds for this wallet on Robinhood Chain (its whole tape there), not a fixed window",
        "lag": "Robinhood Chain matches a swap to its wallet a few hours after it lands: the last 2 to 3 hours of trades are mostly "
               "not in these figures yet",
        "asOf": utc(upd), "ageMinutes": age_min,
        "stale": (f"this answer was built {age_min:.0f} minutes ago and served from cache (the route keeps an older answer rather "
                  "than none): run again for a fresh one" if age_min is not None and age_min >= STALE_MIN else None),
    }
    window = {k: v for k, v in window.items() if v is not None}

    notes = [
        "One PnL rule: realized = what it sold against its average buy price; paper = what it still holds x (the last price - its "
        "average buy price). Tokens that arrived by transfer count from the last price before the hour they came; with none they are out of the PnL (arrivedByTransferUsd); tokens that "
        "left with no sale are counted in exitedWithoutSale.",
        "Robinhood Chain has no minimum trade size: every priced swap is counted.",
        "The scorecard covers every swap Chord holds for the wallet and counts every token; today's board covers the last 24 hours with "
        "its own mark (the last-hour average price over 10+ transactions and $2,000+) and leaves out tokens Chord's scam screen flags "
        "and positions over 1,000x their cost, so the two sets of numbers differ.",
        "Pace signs (trades per hour, buy and sell round trips, many transactions in one block) are not read: this skill does not read "
        "the wallet's trade list. botSigns holds only what the address check and the board can show; no sign is not proof that a "
        "person trades it.",
        "Symbols are copied on Robinhood Chain: name each token by its address.",
        "Past profit says nothing about the next trade. These are numbers about what the wallet did, not advice to copy it, buy or sell.",
    ]
    if addr is None:
        notes.append(f"The address check did not answer ({addr_why}): wallet or contract is unknown.")

    trades_line = None
    if board_row is not None:
        trades_line = f"{board_row.get('trades')} trades matched to it in the last 24 hours (the board's count)."
    c.out({
        "wallet": w, "chain": "Robinhood Chain", "chainId": 4663, "explorer": EXPLORER + w,
        "window": window,
        "score": score,
        "scoreLines": lines or None,
        "bestTokens": [token_row(t) for t in best],
        "bestTokenCheck": best_check,
        "worstTokens": [token_row(t) for t in worst],
        "openPositions": open_block,
        "arrivedByTransfer": ({"tokens": len(untracked), "valueUsd": usd(sum(num(t.get("untrackedValue")) for t in untracked)),
                               "list": [f"{t.get('symbol')} {t.get('token')}" for t in untracked[:top]],
                               "meaning": "tokens it holds that came by transfer, not a swap: no cost, so out of every PnL figure"}
                              if untracked else None),
        "exitedWithoutSale": ({**ews, "costUsd": usd(ews.get("costUsd")),
                               "meaning": "tokens it bought that left the wallet with no sale on the tape (sent away, or sold through a "
                                          "contract the tape credits to another address): their outcome is unknown and out of the PnL"}
                              if ews and num(ews.get("tokens")) > 0 else None),
        "address": ({"kind": KINDS.get(kind, kind), "transactionsSent": sent,
                     "goplusFlags": facts.get("goplusFlags") or [],
                     "meaning": "GoPlus flags = a known scam, theft or sanctions record; none is not proof of anything. Many "
                                "ordinary wallets run delegated code (EIP-7702) for their app: that alone is not a bot sign."}
                    if addr is not None else {"read": False, "reason": addr_why}),
        "botSigns": signs,
        "botReading": (f"{len(signs)} bot sign{'s' if len(signs) != 1 else ''} in these numbers: signs, not proof." if signs
                       else "no bot sign in what was read (the address and today's board); pace was not read, so that does not prove a "
                            "person trades it."),
        "todayTrades": trades_line,
        "board": board,
        "billableCalls": calls,
        "notes": notes,
    })


if __name__ == "__main__":
    main(sys.argv[1:])
