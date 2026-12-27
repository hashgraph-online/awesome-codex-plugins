#!/usr/bin/env python3
"""Whale Trades (ChordSI): the biggest single swaps on Monad in the last 24 hours, who made them, and the buy vs sell
pressure per token.
usage: whale_trades.py [monad] [--hours H] [--min USD] [--side buy|sell] [--token SYMBOL_OR_ADDRESS] [--wallet 0x...]
                       [--pages N] [--limit N] [--stables]"""
import datetime as dt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "whale-trades"


USAGE = ("usage: whale_trades.py [monad] [--hours H] [--min USD] [--side buy|sell] [--token SYMBOL_OR_ADDRESS] "
         "[--wallet 0x...] [--pages N] [--limit N] [--stables]   (Monad only: the feed covers the last 24 hours)")
PAGE_SIZE = 100
EXPLORER = "https://monadscan.com"


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def r0(v):
    return round(v) if isinstance(v, (int, float)) else None


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else None


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def price_of(t):
    usd, amt = t.get("usd"), t.get("tokenAmt")
    return usd / amt if isinstance(usd, (int, float)) and isinstance(amt, (int, float)) and amt > 0 else None


def is_dollar(t):
    """A swap whose token priced within 1.5% of one dollar: a stablecoin moving, not a bet on a token."""
    p = price_of(t)
    return p is not None and abs(p - 1) <= 0.015


def num_opt(opt, key, default, lo, hi, kind=float):
    raw = opt.get(key, default)
    try:
        v = kind(raw)
    except (TypeError, ValueError):
        c.die(f"--{key} must be a number")
    if not lo <= v <= hi:
        c.die(f"--{key} must be between {lo:g} and {hi:g}")
    return int(v) if float(v).is_integer() else v


def pressure(buy, sell):
    tot = buy + sell
    if tot <= 0:
        return None, None
    pct = round(100 * buy / tot, 1)
    return pct, ("buying" if pct >= 65 else "selling" if pct <= 35 else "mixed")


def main(argv):
    pos, opt = c.args_of(argv, flags=("stables",))
    if len(pos) > 1:
        c.die(USAGE)
    if pos and c.chain_id(pos[0], allow_solana=True) != 143:
        c.die("The whale feed covers Monad only. For big trades on another chain use the live-trades or chain-overview skill.")
    hours = num_opt(opt, "hours", 24, 0.25, 24)
    min_usd = num_opt(opt, "min", 2000, 50, 1_000_000)
    max_pages = num_opt(opt, "pages", 5, 1, 10, int)
    limit = num_opt(opt, "limit", 15, 1, 100, int)
    side = str(opt.get("side", "")).lower() or None
    if side not in (None, "buy", "sell"):
        c.die("--side must be buy or sell")
    wallet = c.wallet(opt["wallet"]).lower() if opt.get("wallet") else None
    token_q = str(opt.get("token", "")).strip() or None
    token_addr = token_q.lower() if token_q and c.ADDR_RE.match(token_q) else None

    cutoff = time.time() - hours * 3600
    rows, pages, total, total_usd, stale, has_more = [], 0, None, None, False, False
    for page in range(1, max_pages + 1):
        d = c.ok(c.api("/v1/smart-money/whales", {"min": min_usd, "page": page, "pageSize": PAGE_SIZE}), "whale feed")
        pages = page
        if page == 1:
            total, total_usd = d.get("total"), d.get("totalUsd")
        stale = stale or bool(d.get("stale"))
        batch = d.get("trades") or []
        rows.extend(batch)
        has_more = bool(d.get("hasMore"))
        if not has_more or not batch or min(t.get("ts") or 0 for t in batch) < cutoff:
            break
    window_read = (not has_more) or (rows and min(t.get("ts") or 0 for t in rows) < cutoff)

    in_window = [t for t in rows if (t.get("ts") or 0) >= cutoff]
    keep_stables = bool(opt.get("stables") or token_q)  # a token asked for by name is never filtered out
    stables = [] if keep_stables else [t for t in in_window if is_dollar(t)]
    kept = [t for t in in_window if keep_stables or not is_dollar(t)]
    if wallet:
        kept = [t for t in kept if (t.get("wallet") or "").lower() == wallet]
    matched_symbols = {}
    if token_q:
        if token_addr:
            kept = [t for t in kept if (t.get("token") or "").lower() == token_addr]
        else:
            kept = [t for t in kept if (t.get("symbol") or "").lower() == token_q.lower()]
        for t in kept:
            matched_symbols[(t.get("token") or "").lower()] = t.get("symbol")

    # Per token: both sides always (that is the pressure); --side only narrows the trade list and the ranking.
    agg = {}
    for t in kept:
        k = (t.get("token") or "").lower()
        a = agg.setdefault(k, {"symbol": t.get("symbol"), "token": k, "trades": 0, "buys": 0, "sells": 0, "buyUsd": 0.0, "sellUsd": 0.0,
                               "wallets": set(), "biggestUsd": 0.0, "last": 0})
        a["trades"] += 1
        u = t.get("usd") or 0
        if t.get("side") == "buy":
            a["buys"] += 1
            a["buyUsd"] += u
        else:
            a["sells"] += 1
            a["sellUsd"] += u
        if t.get("wallet"):
            a["wallets"].add(t["wallet"].lower())
        a["biggestUsd"] = max(a["biggestUsd"], u)
        a["last"] = max(a["last"], t.get("ts") or 0)
    tokens = list(agg.values())
    if side:
        tokens = [a for a in tokens if a[f"{side}Usd"] > 0]
        tokens.sort(key=lambda a: -a[f"{side}Usd"])
    else:
        tokens.sort(key=lambda a: -(a["buyUsd"] + a["sellUsd"]))
    by_token = []
    for a in tokens[:limit]:
        pct, word = pressure(a["buyUsd"], a["sellUsd"])
        by_token.append(clean({"symbol": a["symbol"], "token": a["token"], "trades": a["trades"], "buys": a["buys"], "sells": a["sells"],
                               "buyUsd": r0(a["buyUsd"]), "sellUsd": r0(a["sellUsd"]), "netUsd": r0(a["buyUsd"] - a["sellUsd"]),
                               "buySharePct": pct, "pressure": word, "wallets": len(a["wallets"]), "biggestUsd": r0(a["biggestUsd"]),
                               "lastTrade": utc(a["last"])}))

    listed = [t for t in kept if not side or t.get("side") == side]
    listed.sort(key=lambda t: -(t.get("usd") or 0))
    biggest = [clean({"time": utc(t.get("ts")), "wallet": t.get("wallet") or None, "side": t.get("side"), "symbol": t.get("symbol"),
                      "token": t.get("token"), "usd": r0(t.get("usd")), "amount": sig(t.get("tokenAmt")), "priceUsd": sig(price_of(t)),
                      "venue": t.get("dex"), "size": t.get("tier"), "smartMoneyRank": t.get("smartRank"),
                      "tx": f"{EXPLORER}/tx/{t['tx']}" if t.get("tx") else None}) for t in listed[:limit]]

    wal = {}
    for t in kept:
        w = (t.get("wallet") or "").lower()
        if not w:
            continue
        x = wal.setdefault(w, {"wallet": w, "trades": 0, "buyUsd": 0.0, "sellUsd": 0.0, "tokens": set()})
        x["trades"] += 1
        x["buyUsd" if t.get("side") == "buy" else "sellUsd"] += t.get("usd") or 0
        x["tokens"].add(t.get("symbol") or t.get("token"))
    top_wallets = sorted(wal.values(), key=lambda x: -(x["buyUsd"] + x["sellUsd"]))[:min(limit, 10)]

    buy_usd = sum(t.get("usd") or 0 for t in kept if t.get("side") == "buy")
    sell_usd = sum(t.get("usd") or 0 for t in kept if t.get("side") == "sell")
    pct, word = pressure(buy_usd, sell_usd)
    oldest = min((t.get("ts") or 0 for t in rows), default=None)
    notes = ["buy = the wallet received the token, sell = it gave the token. wallet = the address that sent the transaction.",
             "pressure: buying when buys are 65% or more of the dollars, selling at 35% or less, mixed in between."]
    if not window_read:
        notes.append(f"Only the newest {len(rows)} trades were read ({pages} page(s)); the window goes back further. "
                     f"Raise --pages (each page is one call) or shorten --hours for a complete read.")
    if stables:
        notes.append("Swaps of dollar stablecoins (priced within 1.5% of $1) are left out; add --stables to keep them.")
    if stale:
        notes.append("The feed answered from its last good copy (a database hiccup); it may be a few minutes old.")
    if token_q and len(matched_symbols) > 1:
        notes.append("Several tokens share this symbol: " + ", ".join(sorted(matched_symbols)) + ". Ask which one, then pass its address.")
    res = {
        "chain": "Monad",
        "window": {"hours": hours, "from": utc(cutoff), "to": utc(time.time())},
        "minUsd": min_usd,
        "filters": clean({"side": side, "token": token_q, "wallet": wallet, "stablesIncluded": bool(opt.get("stables")) or None}),
        "read": clean({"pages": pages, "tradesRead": len(rows), "windowComplete": bool(window_read),
                       "oldestTradeRead": None if window_read else utc(oldest),
                       "feed24hTrades": total, "feed24hUsd": r0(total_usd)}),
        "summary": clean({"trades": len(kept), "usd": r0(buy_usd + sell_usd), "buyUsd": r0(buy_usd), "sellUsd": r0(sell_usd),
                          "netUsd": r0(buy_usd - sell_usd), "buySharePct": pct, "pressure": word, "wallets": len(wal), "tokens": len(agg)}),
        "biggest": biggest,
        "byToken": by_token,
        "topWallets": [{"wallet": x["wallet"], "trades": x["trades"], "buyUsd": r0(x["buyUsd"]), "sellUsd": r0(x["sellUsd"]),
                        "tokens": sorted(s for s in x["tokens"] if s)[:8]} for x in top_wallets],
        "notes": notes,
    }
    if stables:
        res["stablesLeftOut"] = {"trades": len(stables), "usd": r0(sum(t.get("usd") or 0 for t in stables)),
                                 "symbols": sorted({t.get("symbol") or "?" for t in stables})}
    if not kept:
        res["note"] = "No whale trades match in this window. Say so; try a lower --min, a longer --hours or no --token / --side filter."
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
