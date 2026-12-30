#!/usr/bin/env python3
"""Arbitrum Early Buyers (ChordSI): the first wallets that bought one Arbitrum One token, and what each did after.

Reads the first buyers of one Arbitrum token from Chord's raw tape of the chain (from 2026-10-29, about five weeks, on 03/12/2026): when each
bought first, how much, whether it still holds, sold some or sold all, its realized and paper PnL, and which wallets made their
first buy in the same block. Says plainly when the token launched before the tape, so the list is only the first buyers the tape
holds, and when the read stopped at the token's first 50,000 trades, so later trades are not in a buyer's figures.

usage: arbitrum_early_buyers.py TOKEN [--limit N] [--show N]
  TOKEN    the token's 0x address (best), or a symbol on Chord's Arbitrum token list
  --limit  first buyers to read, 1 to 100 (default 50); the summary covers all of them
  --show   rows to list, 1 to --limit (default 15)
"""
import collections
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "arbitrum-early-buyers"

USAGE = "usage: arbitrum_early_buyers.py TOKEN [--limit N] [--show N]   (TOKEN = a 0x address or a listed symbol; Arbitrum One only)"
CHAIN = "arbitrum"  # chain id 42161, fixed: this skill is Arbitrum One only
CHAIN_ID = 42161
BOT_TRADES = 150   # the API marks a wallet with more than 150 trades of the token status "bot" (only its first 151 are read)
CAP_TRADES = 50_000  # on Arbitrum the API reads at most the token's first 50,000 trades since rawFromTs (afterCapped)
CALL_TIMEOUT = 90  # a cold read took 9 to 15 s on 03/12 (the chain's data node reads cold pages); give it room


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


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def fetch(path, params):
    """One API call with a long timeout, asked once more if the route says the chain is not served (on this route that answer
    has meant a slow query timing out, and the same call answered in seconds right after). → (answer, calls)."""
    d = c.api(path, params, timeout=CALL_TIMEOUT)
    if isinstance(d, dict) and d.get("__http_error__") == 400 and d.get("error") == "UNSUPPORTED_CHAIN":
        return c.api(path, params, timeout=CALL_TIMEOUT), 2
    return d, 1


def token_of(pos):
    """TOKEN (optionally after an 'arbitrum' / 'arb' chain word) → (address, symbol from the list or None, calls used)."""
    if len(pos) == 2 and c.ALIASES.get(pos[0].strip().lower()) == CHAIN_ID:
        pos = pos[1:]
    if len(pos) == 2 and pos[0].strip().lower() in c.ALIASES:
        c.die("This skill reads Arbitrum One (42161) only. For another chain use the token-check or holders skills.")
    if len(pos) != 1:
        c.die(USAGE)
    q = pos[0].strip()
    if c.ADDR_RE.match(q):
        return q.lower(), None, 0
    if q.lower().startswith("0x"):
        c.die(f"'{q}' is not a full token address (0x and 40 hex characters). Ask the person for the exact contract address.")
    if q.upper() == "ETH":
        q = "WETH"  # ETH itself is the chain's coin; on the tape it trades as WETH
    t = c.resolve_token(CHAIN_ID, q)
    if (t.get("address") or "").lower() == c.ZERO:
        c.die("ETH is the chain's coin, not a token with its own buyers: ask about WETH or another token address.")
    return t["address"].lower(), t.get("symbol"), 1


def is_bot(b):
    return b.get("status") == "bot"


def row(b):
    bot = is_bot(b)
    return clean({
        "order": b.get("order"), "wallet": b.get("wallet"), "firstBuy": utc(b.get("firstBuyTs")), "block": b.get("firstBuyBlock"),
        "firstBuyUsd": r2(b.get("firstBuyUsd")), "status": b.get("status"),
        # a bot's dollars cover only its first 151 trades: left out rather than shown as if whole
        "boughtUsd": None if bot else r2(b.get("boughtUsd")), "soldUsd": None if bot else r2(b.get("soldUsd")),
        "buys": None if bot else b.get("buys"), "sells": None if bot else b.get("sells"), "soldPct": b.get("soldPct"),
        "realizedUsd": r2(b.get("realizedUsd")), "paperUsd": r2(b.get("unrealizedUsd")), "pnlUsd": r2(b.get("pnlUsd")),
        "sameBlock": b.get("sameBlock"), "lastTrade": utc(b.get("lastTs")),
        "botNote": f"more than {BOT_TRADES} trades of this token: only its first 151 are read, so no PnL" if bot else None,
        "link": f"https://arbiscan.io/address/{b.get('wallet')}" if b.get("wallet") else None,
    })


def total(rows, key):
    return r2(sum(b.get(key) or 0 for b in rows if not is_bot(b)))


def groups_of(buyers, covers_launch):
    by = collections.OrderedDict()
    for b in buyers:
        if (b.get("sameBlock") or 0) >= 2 and b.get("firstBuyBlock") is not None:
            by.setdefault(b["firstBuyBlock"], []).append(b)
    first_block = min((b["firstBuyBlock"] for b in buyers if b.get("firstBuyBlock") is not None), default=None)
    out = []
    for blk, rows in by.items():
        n = len(rows)
        sizes = collections.Counter(round(b["firstBuyUsd"], 2) for b in rows if num(b.get("firstBuyUsd")))
        common = [{"usd": u, "wallets": k} for u, k in sizes.most_common(3) if k >= 2]
        status = collections.Counter(b.get("status") for b in rows)
        pnl = total(rows, "pnlUsd")
        first = blk == first_block
        if not covers_launch:
            reading = ("the token was already trading before the tape: first buys sharing a block are common on a busy token "
                       "and say little here")
        elif n >= 3:
            reading = (f"pattern worth flagging: {n} wallets made their first buy in the same block"
                       + (" (the first block of buys Chord saw)" if first else "")
                       + (f", {common[0]['wallets']} of them for exactly {usd(common[0]['usd'])}" if common and common[0]["wallets"] >= 3 else "")
                       + ". A pattern, not proof that one person runs them.")
        else:
            reading = "two wallets in one block: on a busy launch this can be chance"
        out.append(clean({
            "block": blk, "time": utc(rows[0].get("firstBuyTs")), "wallets": n, "firstBlockSeen": first or None,
            "sameFirstBuy": common or None,
            "boughtUsd": total(rows, "boughtUsd"), "soldUsd": total(rows, "soldUsd"),
            "realizedUsd": total(rows, "realizedUsd"), "paperUsd": total(rows, "unrealizedUsd"),
            "pnlUsd": pnl, "inProfit": sum(1 for b in rows if (b.get("pnlUsd") or 0) > 0),
            "atLoss": sum(1 for b in rows if (b.get("pnlUsd") or 0) < 0),
            "holding": status.get("holding", 0), "soldSome": status.get("sold some", 0), "soldAll": status.get("sold all", 0),
            "movedOut": status.get("moved out") or None,
            "bots": status.get("bot") or None,
            "reading": reading,
        }))
    out.sort(key=lambda g: -g["wallets"])
    return out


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
                        "counts it as sold all.")}


def main(argv):
    pos, opt = c.args_of(argv)
    try:
        limit = int(opt.get("limit", 50))
        show = int(opt.get("show", min(15, limit)))
    except ValueError:
        c.die("--limit and --show must be whole numbers")
    if not 1 <= limit <= 100:
        c.die("--limit must be 1 to 100")
    if not 1 <= show <= limit:
        c.die("--show must be 1 to --limit")
    addr, list_symbol, calls = token_of(pos)

    t0 = time.time()
    d, n = fetch(f"/v1/chains/{CHAIN}/token/{addr}/early", {"limit": limit})
    seconds = round(time.time() - t0, 1)
    calls += n
    if isinstance(d, dict) and "__http_error__" in d:
        if d["__http_error__"] == 404 and d.get("error") == "NO_TRADES":
            c.die(f"No trade of {addr} on Arbitrum One is in Chord's raw tape. Check the address with the person, or the token has "
                  "not traded since the tape starts.", 2, apiError="NO_TRADES")
        if d.get("error") == "UNSUPPORTED_CHAIN":
            c.die("Chord's early-buyers query did not answer (the API said Arbitrum is not served, which on this route has meant "
                  "a slow query timing out): run it again in a minute.", 1)
        c.ok(d, "Arbitrum early buyers")

    buyers = d.get("buyers") or []
    if not buyers:
        c.die(f"Chord's raw tape holds no buy of {addr} since {utc(d.get('rawFromTs')) or 'the tape starts'}.", 2)
    sym = d.get("symbol") or list_symbol
    name = sym or addr
    covers = d.get("coversLaunch") is True
    capped = d.get("afterCapped") is True
    s = d.get("summary") or {}
    N = len(buyers)
    holding, some, alls, moved = s.get("holding", 0), s.get("soldSome", 0), s.get("soldAll", 0), s.get("movedOut", 0)
    bots = s.get("bots")
    if not num(bots):
        bots = sum(1 for b in buyers if is_bot(b))
    groups = groups_of(buyers, covers)
    sbw = s.get("sameBlockWallets", sum(g["wallets"] for g in groups))
    grp_pnl = sum(g.get("pnlUsd") or 0 for g in groups)
    grp_profit = sum(g.get("inProfit") or 0 for g in groups)
    grp_rows = [b for b in buyers if (b.get("sameBlock") or 0) >= 2 and not is_bot(b)]
    grp_won = sum(b.get("pnlUsd") or 0 for b in grp_rows if (b.get("pnlUsd") or 0) > 0)
    grp_top = max(grp_rows, key=lambda b: b.get("pnlUsd") or 0, default=None)
    tax = tax_of(d)
    screen, _ = screen_of(d)
    wc = d.get("walletCoverage") if isinstance(d.get("walletCoverage"), dict) else None
    floor = (d.get("ingestFloor") or {}).get("minTradeUsd")
    floor = floor if num(floor) and floor > 0 else None

    if covers:
        tape = (f"The index holds no older trade of {name}: this list starts at its launch on Chord's tape "
                f"(first trade {utc(d.get('firstTradeTs'))}).")
        who = f"Of the first {N} buyers of {name}"
    else:
        tape = (f"{name} was already trading when Chord's raw tape starts ({utc(d.get('rawFromTs'))}): it launched earlier, so these "
                "are only the first buyers the tape holds, not its real first buyers.")
        who = f"Of the first {N} buyers of {name} that Chord's raw tape holds (it launched before the tape)"
    line = (f"{who}, {holding} sold none and still hold, {some} sold part, {alls} sold all"
            + (f", {moved} moved it elsewhere" if moved else "")
            + ((f" and {bots} {'is a bot' if bots == 1 else 'are bots'} (more than {BOT_TRADES} trades of it, no PnL)") if bots else ""))
    if groups:
        made = f"made {usd(grp_pnl)}" if grp_pnl >= 0 else f"lost {usd(-grp_pnl)}"
        line += (f"; {sbw} made their first buy in a block shared with others on this list ({len(groups)} "
                 f"{'group' if len(groups) == 1 else 'groups'}{'' if covers else ', common on a busy token'}), and those wallets "
                 f"{made} together, {grp_profit} of them in profit"
                 + (" (bots not counted)" if any(g.get("bots") for g in groups) else ""))
        if grp_top and (grp_top.get("pnlUsd") or 0) > 0 and grp_won and grp_top["pnlUsd"] >= 0.5 * grp_won:
            w = grp_top.get("wallet") or ""
            line += (f"; one wallet among them, {w[:6]}...{w[-4:]}, made {usd(grp_top['pnlUsd'])} on its own"
                     if len(grp_rows) > 1 else "")
    else:
        line += "; none made its first buy in a block shared with another wallet on this list"
    line += "."
    capped_line = None
    if capped:
        capped_line = (f"Chord read only the first {CAP_TRADES:,} trades of {name} since {utc(d.get('rawFromTs'))}: each buyer's later "
                       "trades are not in its figures, so holding, sold and PnL describe that stretch only, not today.")
        line = line[:-1] + f". These figures cover only the token's first {CAP_TRADES:,} trades in the tape (afterCapped)."

    notes = [
        "PnL counts each wallet's trades of this token in the tape: realized = what it sold, against its average buy price; "
        "paper = what it still holds at the token's last price. Past profit says nothing about the next trade.",
        "status: holding = sold none of it, sold some, sold all (the share sold is soldPct), moved out = sold none of it but the wallet no longer holds it (no PnL), bot = more than 150 trades of the "
        "token (only its first 151 are read, so it has no PnL and its dollars are left out of every total).",
        "sameBlock = how many wallets on this list made their first buy in that block (0 = alone). It counts only the wallets read "
        "(--limit): a group at the end of the list can be bigger. Arbitrum blocks are about a quarter of a second apart, so a "
        "shared block is a tighter match than on slower chains.",
        "Same block or same size is a pattern worth flagging, never proof that one person or a team runs the wallets.",
    ]
    if capped_line:
        notes.insert(0, capped_line)
    if wc and num(wc.get("pct")):
        notes.append(f"Wallets known for {wc['pct']:g} % of the token's traded dollars {'in the trades read' if capped else 'since the tape starts'}"
                     "; trades with no known wallet are not on this list.")
    if floor:
        notes.append(f"Arbitrum trades under ${floor:,} are not indexed here: a first buy under ${floor:,} is not seen.")
    if not covers:
        notes.append("For a token that launched before the tape, a wallet's earlier buys are unknown: its PnL covers only what it "
                     "bought inside the tape.")
    if tax:
        notes.append(tax["meaning"])
    if screen:
        notes.append("screen = Chord's scam screen, a reading of known scam patterns on the tape: a flag, not proof; no flag does "
                     "not mean safe. For the contract's own risks (tax, owner powers, honeypot) run token-check.")

    c.out(clean({
        "chain": "Arbitrum One", "chainId": CHAIN_ID, "token": addr, "symbol": sym, "explorer": f"https://arbiscan.io/token/{addr}",
        "priceUsd": sig(d.get("priceUsd")),
        "screen": screen,
        "tape": clean({"coversLaunch": covers, "firstTrade": utc(d.get("firstTradeTs")), "tapeFrom": utc(d.get("rawFromTs")), "meaning": tape,
                       "afterCapped": capped, "cappedMeaning": capped_line}),
        "summaryLine": line,
        "walletCoverage": ({"pct": wc.get("pct"), "tradeUsd": r2(wc.get("tradeUsd")), "withWalletUsd": r2(wc.get("withWalletUsd")),
                            "over": "the trades read" if capped else "the token's trades since the tape starts"} if wc else None),
        "summary": clean({
            "firstBuyersRead": N, "holding": holding, "soldSome": some, "soldAll": alls, "movedOut": moved or None, "sold": some + alls,
            "bots": bots, "inProfit": s.get("inProfit"), "atLoss": s.get("atLoss"),
            "sameBlockGroups": s.get("sameBlockGroups", len(groups)), "sameBlockWallets": sbw,
            "boughtUsd": total(buyers, "boughtUsd"), "soldUsd": total(buyers, "soldUsd"),
            "realizedUsd": total(buyers, "realizedUsd"), "paperUsd": total(buyers, "unrealizedUsd"), "pnlUsd": total(buyers, "pnlUsd"),
            "dollarsCover": "every wallet but the bots" if bots else None,
        }),
        "sameBlockGroups": groups,
        "tax": tax,
        "buyers": [row(b) for b in buyers[:show]],
        "shown": min(show, N),
        "updatedAt": utc(d.get("updatedAt")),
        "secondsToAnswer": seconds,
        "billableCalls": calls,
        "notes": notes,
    }))


if __name__ == "__main__":
    main(sys.argv[1:])
