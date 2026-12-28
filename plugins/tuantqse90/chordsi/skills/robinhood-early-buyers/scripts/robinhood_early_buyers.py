#!/usr/bin/env python3
"""Robinhood Chain Early Buyers (ChordSI): the first wallets that bought one Robinhood Chain token, and what each did after.

Reads the first buyers of one Robinhood Chain token from Chord's raw tape (about the last 14 days): when each bought first, how
much, whether it still holds, sold some or sold all, its realized and paper PnL, and which wallets made their first buy in the
same block. Says plainly when the token launched before the tape (the list is then only the first buyers the tape holds), when
the token's trades past the first 200,000 were not read (a buyer's later trades are then missing), and how much of what was
read is matched to a wallet.

usage: robinhood_early_buyers.py TOKEN [--limit N] [--show N]
  TOKEN    the token's 0x address (best), or a symbol on Chord's Robinhood Chain token list
  --limit  first buyers to read, 1 to 100 (default 50); the summary covers all of them
  --show   rows to list, 1 to --limit (default 15)
"""
import collections
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "robinhood-early-buyers"

USAGE = ("usage: robinhood_early_buyers.py TOKEN [--limit N] [--show N]   (TOKEN = a 0x address or a listed symbol; "
         "Robinhood Chain only)")
EXPLORER = "https://robinhoodchain.blockscout.com/address/"
WETH = "0x0bd7d308f8e1639fab988df18a8011f41eacad73"  # ETH trades as WETH on Robinhood Chain's tape
QUIET_S = 6 * 3600  # no new buyer on the list for this long before a shared block: trading restarted there
BOT_TRADES = 150  # the API marks a wallet with more than 150 trades of the token status "bot" (only its first 151 are read)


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
    for x in st.get("stocks") or []:
        a = (x.get("address") or "").lower()
        if a == addr:
            name = (x.get("name") or x.get("symbol") or "").replace(" \u2022 Robinhood Token", "")
            return {"isRobinhoodStockToken": True, "name": name,
                    "said": f"This is Robinhood's stock token for {name} ({x.get('symbol')}): it was issued long before the tape."}
        by_sym[(x.get("symbol") or "").upper()] = a
    other = by_sym.get((sym or "").upper())
    if other:
        return {"isRobinhoodStockToken": False, "realOne": other,
                "said": f"Not Robinhood's stock token: it only uses the ticker {sym}. Robinhood's {sym} stock token is {other}."}
    return None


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
        "link": EXPLORER + b["wallet"] if b.get("wallet") else None,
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
        t0 = rows[0].get("firstBuyTs")
        before = [b.get("firstBuyTs") for b in buyers if num(b.get("firstBuyTs")) and num(t0) and b["firstBuyTs"] < t0]
        quiet = (t0 - max(before)) if before else None
        n = len(rows)
        sizes = collections.Counter(round(b["firstBuyUsd"], 2) for b in rows if num(b.get("firstBuyUsd")))
        common = [{"usd": u, "wallets": k} for u, k in sizes.most_common(3) if k >= 2]
        status = collections.Counter(b.get("status") for b in rows)
        pnl = total(rows, "pnlUsd")
        first = blk == first_block
        if not covers_launch and num(quiet) and quiet >= QUIET_S and n >= 3:
            gap = f"{quiet / 86400:.1f} days" if quiet >= 2 * 86400 else f"{quiet / 3600:.0f} hours"
            reading = (f"pattern worth flagging: {n} wallets made their first buy in the same block after {gap} with no new buyer "
                       "on this list, so trading started up again here. A pattern, not proof that one person runs them.")
        elif not covers_launch:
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
            "quietBeforeHours": round(quiet / 3600, 1) if num(quiet) and quiet >= QUIET_S else None,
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
    addr, list_symbol = token_of(pos)

    d = c.api(f"/v1/rh/token/{addr}/early", {"limit": limit}, timeout=60)
    calls = 1
    if isinstance(d, dict) and "__http_error__" in d:
        if d["__http_error__"] == 404 and d.get("error") == "NO_TRADES":
            c.die(f"No buy of {addr} with a known wallet is in Chord's Robinhood Chain raw tape (about the last 14 days). Check the "
                  "address with the person. A token that launched in the last few hours may have no buyer matched to a wallet yet "
                  "(Robinhood Chain matches swaps to wallets a few hours late): try again later.", 2, apiError="NO_TRADES")
        c.ok(d, "Robinhood Chain early buyers")

    buyers = d.get("buyers") or []
    if not buyers:
        c.die(f"Chord's tape holds no buy of {addr} with a known wallet in about the last 14 days.", 2)
    sym = d.get("symbol") or list_symbol
    name = sym or addr
    covers = d.get("coversLaunch") is True
    capped = d.get("afterCapped") is True
    stock = stock_of(addr, sym)
    wc = d.get("walletCoverage") or {}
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

    if covers:
        tape = (f"The index holds no older trade of {name}: this list starts at its launch on Chord's tape "
                f"(first trade {utc(d.get('firstTradeTs'))}).")
        who = f"Of the first {N} buyers of {name}"
    else:
        tape = (f"{name} was already trading when Chord's raw tape starts ({utc(d.get('rawFromTs'))}): it launched earlier, so these "
                "are only the first buyers the tape holds, not its real first buyers.")
        who = f"Of the first {N} buyers of {name} that Chord's 14-day tape holds (it launched before the tape)"
    line = (f"{who}, {holding} sold none and still hold, {some} sold part, {alls} sold all"
            + (f", {moved} moved it elsewhere" if moved else "")
            + (f" and {bots} are bots (more than {BOT_TRADES} trades of it, no PnL)" if bots else ""))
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
        restart = next((g for g in groups if g.get("quietBeforeHours")), None)
        if restart and not covers:
            q = restart["quietBeforeHours"]
            line += (f". Even so, {restart['wallets']} of them made their first buy in one block ({restart['time']}) after "
                     f"{q / 24:.1f} days with no new buyer on this list: a pattern worth flagging" if q >= 48 else
                     f". Even so, {restart['wallets']} of them made their first buy in one block ({restart['time']}) after "
                     f"{q:.0f} hours with no new buyer on this list: a pattern worth flagging")
    else:
        line += "; none made its first buy in a block shared with another wallet on this list"
    line += "."
    if capped:
        line += (" Only the token's first 200,000 trades in the tape were read: what these wallets did after that is not in "
                 "these figures.")

    capped_line = None
    if capped:
        capped_line = ("Chord read this token's first 200,000 trades in the tape and stopped there: what these buyers did after "
                       "those trades is not in their figures. A wallet shown as holding may have sold later, and its PnL covers "
                       "only that early stretch. Say so plainly.")
    notes = [
        "Robinhood Chain has no minimum trade size: every priced swap is in the tape.",
        "Robinhood Chain matches each swap to its wallet a few hours after it lands, and a buy with no wallet is in no list: "
        "a wallet whose first buy is not matched yet is missing, or shows a later buy as its first. walletCoverage says how "
        "much of what was read is matched.",
        "PnL counts each wallet's trades of this token in the tape: realized = what it sold, against its average buy price; "
        "paper = what it still holds at the token's last price. Past profit says nothing about the next trade.",
        "status: holding = sold none of it, sold some, sold all (the share sold is soldPct), moved out = sold none of it but the wallet no longer holds it (no PnL), bot = more than 150 trades of the "
        "token (only its first 151 are read, so it has no PnL and its dollars are left out of every total).",
        "sameBlock = how many wallets on this list made their first buy in that block (0 = alone). It counts only the wallets read "
        "(--limit): a group at the end of the list can be bigger.",
        "Same block or same size is a pattern worth flagging, never proof that one person or a team runs the wallets.",
    ]
    if not covers:
        notes.append("For a token that launched before the tape, a wallet's earlier buys are unknown: its PnL covers only what it "
                     "bought inside the tape.")
    if capped_line:
        notes.append(capped_line)
    if tax:
        notes.append(tax["meaning"])
    if screen:
        notes.append("screen = Chord's scam screen, a reading of known scam patterns on the tape: a flag, not proof; no flag does "
                     "not mean safe. For the contract's own risks (tax, owner powers, honeypot) run token-check.")

    c.out(clean({
        "chain": "Robinhood Chain", "chainId": 4663, "token": addr, "symbol": sym, "explorer": EXPLORER + addr,
        "priceUsd": sig(d.get("priceUsd")),
        "stock": stock,
        "screen": screen,
        "tape": clean({"coversLaunch": covers, "firstTrade": utc(d.get("firstTradeTs")), "tapeFrom": utc(d.get("rawFromTs")),
                       "meaning": tape, "afterCapped": capped, "afterCappedMeaning": capped_line}),
        "walletCoverage": clean({"tradeUsd": r2(wc.get("tradeUsd")), "withWalletUsd": r2(wc.get("withWalletUsd")), "pct": wc.get("pct"),
                                 "meaning": "the share of the token's traded dollars read here whose wallet Chord knows; a trade with "
                                            "no known wallet is in no figure"}) if wc else None,
        "summaryLine": line,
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
        "billableCalls": calls,
        "notes": notes,
    }))


if __name__ == "__main__":
    main(sys.argv[1:])
