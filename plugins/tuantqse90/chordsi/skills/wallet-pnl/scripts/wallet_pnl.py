#!/usr/bin/env python3
"""Wallet PnL (ChordSI): realized and open profit of a wallet, token by token and day by day, from its own swaps.
usage: wallet_pnl.py WALLET [--view summary|tokens|calendar|trades|all] [--chains LIST] [--sol SOLANA_ADDRESS]
                     [--limit N] [--days N] [--sol-days N]"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "wallet-pnl"


USAGE = ("usage: wallet_pnl.py WALLET [--view summary|tokens|calendar|trades|all] [--chains LIST] [--sol SOLANA_ADDRESS] "
         "[--limit N] [--days N] [--sol-days N]\n"
         "  WALLET: a 0x address (eight EVM chains, plus Solana with --sol) or a Solana address alone.")
VIEWS = ("summary", "tokens", "calendar", "trades", "all")
EVM_ORDER = (143, 4663, 5042, 43114, 8453, 56, 42161, 1)
TAPE_CHAINS = (143, 4663, 5042)  # /v1/portfolio/{wallet}/pnl: Chord's full index of the chain, all its history
EXPLORERS = {143: "https://monadscan.com", 4663: "https://robinhoodchain.blockscout.com", 5042: "https://explorer.arc.io",
             43114: "https://snowtrace.io", 8453: "https://basescan.org", 56: "https://bscscan.com", 42161: "https://arbiscan.io",
             1: "https://etherscan.io", "solana": "https://solscan.io"}


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def day(ts):
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d")


def r2(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else None


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def label(ch):
    return c.chain_name(ch)


def sym(s, token):
    """The API falls back to the address's first 8 characters when a token has no symbol: show no symbol instead."""
    if not s or (token and s.lower() == str(token)[:8].lower()):
        return None
    return s


def tx_link(ch, tx):
    return f"{EXPLORERS[ch]}/tx/{tx}" if tx else None


def call(path, params, what):
    """One chain's call. A failed chain is reported, not fatal; a payment stop (exit 4) still stops the run."""
    try:
        d = c.api(path, params)
    except SystemExit as e:
        if e.code == 4:
            raise
        return None, "the API did not answer"
    if isinstance(d, dict) and "__http_error__" in d:
        return None, f"{what}: {d.get('message') or d.get('error') or 'refused'}"
    return d, None


# Monad, Robinhood Chain, Arc: /v1/portfolio/{wallet}/pnl (every swap Chord indexed on the chain, in time order)

def tape_token(ch, t):
    return clean({
        "chain": label(ch), "symbol": sym(t.get("symbol"), t.get("token")), "token": t.get("token"),
        "realizedUsd": r2(t.get("realizedUsd")), "openUsd": r2(t.get("unrealizedUsd")), "totalUsd": r2(t.get("totalUsd")),
        "heldUsd": r2(t.get("curValue")), "amount": sig(t.get("curAmount")), "avgBuyUsd": sig(t.get("avgCost")),
        "openRoiPct": r2(t.get("roiPct")), "costLeftUsd": r2(t.get("costRemaining")),
        "arrivedByTransferUsd": r2(t.get("untrackedValue")) or None,
    })


def tape_chain(ch, d):
    rows = d.get("tokens") or []
    toks = [tape_token(ch, t) for t in rows]
    ex = d.get("exitedWithoutSale")
    return clean({
        "chain": label(ch), "status": "ok" if rows or d.get("realized") or d.get("tradesThroughContract") else "no swaps seen",
        "counts": "every swap Chord indexed on this chain (all venues, all history it holds)",
        "realizedUsd": r2(d.get("realized")), "openUsd": r2(d.get("unrealized")), "totalUsd": r2(d.get("total")),
        "heldUsd": None if d.get("realized") is not None and d.get("total", 0) is None else r2(sum(t.get("curValue") or 0 for t in rows)),
        "openUnread": "some balances could not be read" if d.get("realized") is not None and d.get("total", 0) is None else None,
        "notes": d.get("notes") or None,
        "leftWithoutSale": clean({"tokens": ex.get("tokens"), "costUsd": r2(ex.get("costUsd")),
                                  "top": ex.get("top")}) if isinstance(ex, dict) else None,
        "_tokens": toks,
    })


def read_tape(w, chains):
    out = {}
    want = [ch for ch in chains if ch in TAPE_CHAINS]
    if 143 in want and 4663 in want:  # one call answers both (the route's chain=all)
        d, err = call(f"/v1/portfolio/{w}/pnl", {"chain": "all"}, "PnL")
        for ch in (143, 4663):
            sub = (d or {}).get("byChain", {}).get(str(ch)) if d else None
            out[ch] = tape_chain(ch, sub) if sub is not None else {"chain": label(ch), "status": "unavailable", "reason": err or "no answer for this chain"}
        want = [ch for ch in want if ch not in (143, 4663)]
    for ch in want:
        d, err = call(f"/v1/portfolio/{w}/pnl", {"chain": ch}, "PnL")
        out[ch] = tape_chain(ch, d) if d is not None else {"chain": label(ch), "status": "unavailable", "reason": err}
    return out


# Avalanche, Base, BNB Chain, Arbitrum, Ethereum: /v1/chains/{chain}/wallet/{address} (swaps: the tape's window; profit: the figure of /v1/portfolio/{w}/pnl, since profit.fromTs)

def keyed_chain(ch, d):
    toks = [clean({
        "chain": label(ch), "symbol": sym(t.get("symbol"), t.get("token")), "token": t.get("token"), "buys": t.get("buys"), "sells": t.get("sells"),
        "boughtUsd": r2(t.get("boughtUsd")), "soldUsd": r2(t.get("soldUsd")), "realizedUsd": r2(t.get("realizedUsd")),
        "openUsd": r2(t.get("unrealizedUsd")), "totalUsd": r2(t.get("totalUsd")), "heldUsd": r2(t.get("holdsUsd")),
        "amount": sig(t.get("holdsTokens")), "avgBuyUsd": sig(t.get("avgCostUsd")), "priceUsd": sig(t.get("lastPriceUsd")),
        "soldWithoutCostUsd": r2(t.get("soldWithoutBasisUsd")) or None,
    }) for t in d.get("tokens") or []]
    win = d.get("window") or {}
    floor = (d.get("ingestFloor") or {}).get("minTradeUsd")
    return clean({
        "chain": label(ch), "status": "ok" if d.get("trades") else "no swaps seen",
        "counts": f"swaps on this chain since {utc(win.get('fromTs')) or 'the start of the index'} ({win.get('days')} days), every venue Chord indexes",
        "profitFrom": utc((d.get("profit") or {}).get("fromTs")), "sayBesideProfit": (d.get("profit") or {}).get("notes"),
        "history": d.get("history"), "trades": d.get("trades"), "truncatedToNewest5000": d.get("truncated") or None,
        "realizedUsd": r2(d.get("realizedUsd")), "openUsd": r2(d.get("unrealizedUsd")), "totalUsd": r2(d.get("totalUsd")),
        # Null, not 0, when the wallet's balances could not be read: the open part is then unknown.
        "heldUsd": None if (d.get("balances") or {}).get("reason") else r2(sum(t.get("heldUsd") or 0 for t in toks)),
        "openUnread": (d.get("balances") or {}).get("reason"), "volumeUsd": r2(d.get("volumeUsd")),
        "soldWithoutCostUsd": r2(d.get("soldWithoutBasisUsd")) or None,
        "tradesUnderUsdSkipped": floor if floor else None,
        "_tokens": toks, "_recent": d.get("recent") or [],
    })


def read_keyed(w, ch):
    d, err = call(f"/v1/chains/{c.CHAINS[ch]['key']}/wallet/{w}", None, "wallet")
    return keyed_chain(ch, d) if d is not None else {"chain": label(ch), "status": "unavailable", "reason": err}


# Solana: /v1/chains/solana/wallet/{address}?days=

def read_sol(addr, days):
    d, err = call(f"/v1/chains/solana/wallet/{addr}", {"days": days}, "Solana wallet")
    if d is None:
        return {"chain": "Solana", "status": "unavailable", "reason": err}
    toks = [clean({
        "chain": "Solana", "symbol": p.get("symbol"), "token": p.get("token"), "buys": p.get("buys"), "sells": p.get("sells"),
        "boughtUsd": r2(p.get("boughtUsd")), "soldUsd": r2(p.get("soldUsd")), "realizedUsd": r2(p.get("realizedPnlUsd")),
        "openUsd": r2(p.get("unrealizedPnlUsd")), "totalUsd": r2((p.get("realizedPnlUsd") or 0) + (p.get("unrealizedPnlUsd") or 0)),
        "heldUsd": r2(p.get("heldValueUsd")), "noBuyInWindow": p.get("partial") or None,
    }) for p in d.get("positions") or []]
    return clean({
        "chain": "Solana", "status": "ok" if d.get("trades") else "no swaps seen",
        "counts": f"swaps of the last {d.get('windowDays') or days} UTC days, today included, every venue Chord indexes",
        "trades": d.get("trades"), "realizedUsd": r2(d.get("realizedPnlUsd")), "openUsd": r2(d.get("unrealizedPnlUsd")),
        "totalUsd": r2((d.get("realizedPnlUsd") or 0) + (d.get("unrealizedPnlUsd") or 0)), "heldUsd": r2(d.get("heldValueUsd")),
        "volumeUsd": r2(d.get("volumeUsd")), "winRatePct": r2((d.get("winRate") or 0) * 100) if d.get("winRate") is not None else None,
        "likelyBot": d.get("likelyBot") or None,
        "_tokens": toks,
    })


def pnl_view(w, sol, chains, sol_days, limit, every_token):
    per = read_tape(w, chains)
    for ch in chains:
        if ch in TAPE_CHAINS:
            continue
        per[ch] = read_sol(sol, sol_days) if ch == "solana" else read_keyed(w, ch)
    rows = [per[ch] for ch in chains if ch in per]
    ok_rows = [r for r in rows if r.get("status") == "ok"]
    tokens = [t for r in ok_rows for t in r.get("_tokens", [])]
    # One chain whose balances did not answer: what is open is unknown, so no open, held or total figure is summed (`openUnread` says why).
    unread = [f"{r['chain']}: {r['openUnread']}" for r in ok_rows if r.get("openUnread")]
    # It trades through a contract there: no profit is told, so no sum either.
    untold = [r["chain"] for r in ok_rows if r.get("realizedUsd") is None]
    whole = lambda key, without: None if without else r2(sum(r.get(key) or 0 for r in ok_rows))
    totals = clean({
        "realizedUsd": whole("realizedUsd", untold), "openUsd": whole("openUsd", unread or untold),
        "totalUsd": whole("totalUsd", unread or untold), "heldUsd": whole("heldUsd", unread), "noProfitToTell": untold or None,
        "chainsWithSwaps": [r["chain"] for r in ok_rows],
        "chainsWithoutSwaps": [r["chain"] for r in rows if r.get("status") == "no swaps seen"],
        "chainsUnread": [f"{r['chain']}: {r.get('reason')}" for r in rows if r.get("status") == "unavailable"],
        "openUnread": unread or None,
    })
    res = {"totals": totals, "chains": [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows if r.get("status") != "no swaps seen"]}
    if not ok_rows and not totals.get("chainsUnread"):
        res["note"] = ("No swaps by this wallet in Chord's index on these chains, so there is no profit to measure. This skill counts "
                       "swaps only: holding, receiving, sending, staking or bridging tokens is not a trade. For what the wallet holds "
                       "use the wallet-xray skill.")
    known = lambda t: (t["totalUsd"] if t.get("totalUsd") is not None else t.get("realizedUsd")) or 0  # the open part unread: ranked by its sales
    if every_token:
        res["tokens"] = sorted(tokens, key=lambda t: -abs(known(t)))[:limit]
    else:
        res["bestTokens"] = [t for t in sorted(tokens, key=lambda t: -known(t)) if known(t) > 0][:limit]
        res["worstTokens"] = [t for t in sorted(tokens, key=known) if known(t) < 0][:limit]
    return res, per


def calendar_view(w, chains, days):
    out = []
    for ch in [x for x in chains if x in TAPE_CHAINS]:
        d, err = call(f"/v1/portfolio/{w}/pnl-calendar", {"chain": ch}, "PnL calendar")
        if d is None:
            out.append({"chain": label(ch), "status": "unavailable", "reason": err})
            continue
        if d.get("tradesThroughContract"):
            out.append({"chain": label(ch), "status": "no profit to tell: this wallet trades through a contract, Chord may see only part of its trades"})
            continue
        all_days = d.get("days") or []
        if not all_days:
            continue
        last = dt.date.fromisoformat(all_days[-1]["date"])
        today = dt.datetime.now(dt.timezone.utc).date()
        since = (today - dt.timedelta(days=days - 1)).isoformat()
        shown = [x for x in all_days if x.get("date", "") >= since]
        real = [x for x in shown if abs(x.get("realizedUsd") or 0) >= 0.01]
        best = max(real, key=lambda x: x["realizedUsd"], default=None)
        worst = min(real, key=lambda x: x["realizedUsd"], default=None)
        out.append(clean({
            "chain": label(ch), "firstTradeDay": d.get("firstDate"), "lastTradeDay": last.isoformat(),
            "realizedAllTimeUsd": r2(d.get("realizedTotal")),
            "window": f"{since} to {today.isoformat()} (UTC days)",
            "realizedInWindowUsd": r2(sum(x.get("realizedUsd") or 0 for x in shown)),
            "daysTraded": len(shown), "greenDays": sum(1 for x in real if x["realizedUsd"] > 0),
            "redDays": sum(1 for x in real if x["realizedUsd"] < 0),
            "bestDay": {"date": best["date"], "realizedUsd": r2(best["realizedUsd"])} if best and best["realizedUsd"] > 0 else None,
            "worstDay": {"date": worst["date"], "realizedUsd": r2(worst["realizedUsd"])} if worst and worst["realizedUsd"] < 0 else None,
            "days": [{"date": x["date"], "realizedUsd": r2(x.get("realizedUsd")), "swaps": x.get("trades")} for x in reversed(shown)],
        }))
    other = [label(ch) for ch in chains if ch not in TAPE_CHAINS]
    res = {"calendars": out}
    if not out:
        res["note"] = "No realized PnL days on the chains that have a calendar (Monad, Robinhood Chain, Arc)."
    if other:
        res["noCalendarFor"] = other
    return res


def trades_view(w, sol, chains, limit, per):
    rows, notes = [], []
    for ch in chains:
        if ch == "solana":
            d, err = call(f"/v1/chains/solana/wallet/{sol}/trades", {"limit": limit}, "Solana wallet trades")
            items = [{"ts": t.get("ts"), "side": t.get("side"), "symbol": t.get("symbol"), "token": t.get("token"), "amount": t.get("tokenAmount"),
                      "usd": t.get("usd"), "venue": t.get("dex"), "tx": t.get("tx") and f"{EXPLORERS['solana']}/tx/{t['tx']}"}
                     for t in (d or {}).get("trades") or []]
        elif ch in TAPE_CHAINS:
            d, err = call(f"/v1/portfolio/{w}/trades", {"chain": ch}, "wallet trades")
            items = [{"ts": t.get("t"), "side": t.get("side"), "symbol": sym(t.get("symbol"), t.get("token")), "token": t.get("token"),
                      "amount": t.get("tokenAmt"), "usd": t.get("usd"), "tx": tx_link(ch, t.get("tx"))} for t in (d or {}).get("trades") or []]
            if ch == 143 and d is not None:
                notes.append("Monad's list holds only swaps through Chord's own router and nad.fun curve trades of about the last 12 days; "
                             "the Monad PnL counts every venue. For every Monad swap use the wallet-xray skill (--view trades).")
        else:
            d, err = call(f"/v1/chains/{c.CHAINS[ch]['key']}/wallet/{w}/trades", {"limit": limit}, "wallet trades")
            items = [{"ts": t.get("ts"), "side": t.get("side"), "symbol": t.get("symbol"), "token": t.get("token"), "amount": t.get("tokenAmt"),
                      "usd": t.get("usd"), "priceUsd": t.get("priceUsd"), "venue": t.get("dex"), "tx": tx_link(ch, t.get("tx"))}
                     for t in (d or {}).get("trades") or []]
        if d is None:
            notes.append(f"{label(ch)} trades unread: {err}")
            continue
        for it in items:
            it["chain"] = label(ch)
        rows.extend(items)
    rows.sort(key=lambda t: -(t.get("ts") or 0))
    out = [clean({"time": utc(t.get("ts")), "chain": t["chain"], "side": t.get("side"), "symbol": t.get("symbol"), "token": t.get("token"),
                  "amount": sig(t.get("amount")), "usd": r2(t.get("usd")), "priceUsd": sig(t.get("priceUsd")), "venue": t.get("venue"),
                  "tx": t.get("tx")}) for t in rows[:limit]]
    return {"trades": out, "notes": notes + ["buy = the wallet received the token, sell = it gave it. Newest first."]}


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 1:
        c.die(USAGE)
    raw = pos[0].strip()
    if raw.lower().endswith((".eth", ".sol")) or "." in raw:
        c.die(f"'{raw}' looks like a name, not an address. This skill does not resolve names: ask for the 0x (or Solana) address.")
    w = c.wallet(raw, allow_solana=True)
    view = str(opt.get("view", "summary")).lower()
    if view not in VIEWS:
        c.die(f"--view must be one of {', '.join(VIEWS)}")
    try:
        limit = int(opt.get("limit", 10))
        days = int(opt.get("days", 30))
        sol_days = int(opt.get("sol-days", 7))
    except ValueError:
        c.die("--limit, --days and --sol-days must be whole numbers")
    if not 1 <= limit <= 50:
        c.die("--limit must be between 1 and 50")
    if not 1 <= days <= 366:
        c.die("--days must be between 1 and 366")
    if not 1 <= sol_days <= 45:
        c.die("--sol-days must be between 1 and 45")

    sol = None
    if not c.ADDR_RE.match(w):  # a Solana address alone
        if opt.get("chains") or opt.get("sol"):
            c.die("A Solana address alone covers Solana only. For EVM chains too, pass the 0x wallet with --sol SOLANA_ADDRESS.")
        sol, chains, w = w, ["solana"], None
    else:
        w = w.lower()
        sol = opt.get("sol")
        if sol is not None and not c.SOL_RE.match(sol):
            c.die("--sol must be a Solana address, exactly as written (case matters)")
        if opt.get("chains"):
            chains = []
            for part in str(opt["chains"]).split(","):
                if not part.strip():
                    continue
                if c.is_solana(part):
                    if not sol:
                        c.die("Solana needs the wallet's Solana address: add --sol SOLANA_ADDRESS")
                    chains.append("solana")
                else:
                    chains.append(c.chain_id(part))
            chains = list(dict.fromkeys(chains))
        else:
            chains = list(EVM_ORDER) + (["solana"] if sol else [])

    res = {"wallet": w or sol}
    if sol and w:
        res["sol"] = sol
    per = {}
    if view in ("summary", "tokens", "all"):
        pnl, per = pnl_view(w, sol, chains, sol_days, limit, every_token=view in ("tokens", "all"))
        res.update(pnl)
    if view == "calendar" and not any(ch in TAPE_CHAINS for ch in chains):
        c.die("The day-by-day calendar covers Monad, Robinhood Chain and Arc only; none of them is in the chains asked for.")
    if view in ("calendar", "all") and w is not None:
        res["calendar"] = calendar_view(w, chains, days)
    if view in ("trades", "all"):
        res["recent"] = trades_view(w, sol, chains, limit, per)
    res["notes"] = [
        "Realized = sale proceeds minus the average cost of what the wallet held before that sale; open = what is still held "
        "at the current price, minus its cost. A sale of tokens never bought on the tape is not counted as profit.",
        "Tokens moved in count from the last price on record before the hour they arrived; on Solana they have no cost and are left out of profit.",
        "Held = what the wallet holds now; on Solana, bought minus sold in the window.",
    ]
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
