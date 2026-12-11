#!/usr/bin/env python3
"""Smart Money (ChordSI): wallets that keep making money on a chain, bots taken out, and what they buy.
usage: smart_money.py CHAIN [--window 24h|3d|7d|30d|all] [--category all|memes|majors] [--sort score|pnl|roi|winrate]
                      [--limit N] [--buys K]"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "smart-money"


USAGE = ("usage: smart_money.py CHAIN [--window 24h|3d|7d|30d|all] [--category all|memes|majors] [--sort score|pnl|roi|winrate] "
         "[--limit N] [--buys K]   (CHAIN: monad, robinhood, arc, solana)")
EVM_BOARDS = (143, 4663, 5042)
SOL_DAYS = {"24h": 1, "1d": 1, "3d": 3, "7d": 7}
ACTIVITY_ROWS = 50  # swaps read per wallet for --buys


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def r0(v):
    return round(v) if isinstance(v, (int, float)) else None


def pct(v):
    return round(v * 100, 1) if isinstance(v, (int, float)) else None


def evm_board(cid, window, category, limit):
    d = c.ok(c.api("/v1/smart-money/top", {"chain": cid, "source": "onchain", "window": window, "category": category, "limit": limit}), "smart money board")
    rows = [{
        "rank": i + 1, "wallet": w.get("wallet"), "smartScore": r0(w.get("smartScore")),
        "pnlUsd": r0(w.get("pnlUsd")), "realizedUsd": r0(w.get("realizedUsd")), "unrealizedUsd": r0(w.get("unrealizedUsd")),
        "volumeUsd": r0(w.get("volumeUsd")), "trades": w.get("trades"), "tokensTraded": w.get("tokensTraded"),
        "winRatePct": pct(w.get("winRate")), "style": w.get("archetype"),
        "bestToken": (w.get("topToken") or {}).get("symbol"), "bestTokenPnlUsd": r0((w.get("topToken") or {}).get("pnlUsd")),
        "lastActive": utc(w.get("lastActiveTs")),
    } for i, w in enumerate((d.get("wallets") or [])[:limit])]
    rows = [{k: v for k, v in r.items() if v is not None} for r in rows]
    meta = {"window": d.get("window") or window, "category": d.get("category") or category, "walletsRanked": d.get("totalWallets"),
            "botsRemoved": d.get("botsRemoved"),
            "rankedBy": "Smart Score: profit adjusted for skill and luck, realized profit weighted most, recent trades count more (open positions at current prices)",
            "updatedAt": utc(d.get("updatedAt"))}
    return rows, meta


def sol_board(days, sort, limit):
    d = c.ok(c.api("/v1/chains/solana/smart-traders", {"days": days, "sort": sort, "limit": limit}), "Solana smart traders")
    rows = [{
        "rank": i + 1, "wallet": w.get("wallet"), "score": r0(w.get("score")),
        "realizedPnlUsd": r0(w.get("realizedPnlUsd")), "unrealizedPnlUsd": r0(w.get("unrealizedPnlUsd")), "roiPct": pct(w.get("roi")),
        "winRatePct": pct(w.get("winRate")), "closedTokens": w.get("closedTokens"), "trades": w.get("trades"), "volumeUsd": r0(w.get("volumeUsd")),
        "profitableDays": f"{w.get('profitableDays')} of {w.get('activeDays')}" if w.get("activeDays") else None,
        "medianHoldMinutes": round(w["medianHoldS"] / 60, 1) if isinstance(w.get("medianHoldS"), (int, float)) else None,
        "heldValueUsd": r0(w.get("heldValueUsd")),
        "bestToken": (w.get("bestToken") or {}).get("symbol"), "bestTokenMint": (w.get("bestToken") or {}).get("token"),
        "bestTokenSharePct": pct(w.get("bestShare")),
        "lastTrade": utc(w.get("lastTrade")),
    } for i, w in enumerate((d.get("traders") or [])[:limit])]
    rows = [{k: v for k, v in r.items() if v is not None} for r in rows]
    chk = d.get("checked") or {}
    meta = {"windowDays": d.get("windowDays") or days, "sort": sort,
            "checked": {"candidates": chk.get("candidates"), "kept": chk.get("kept"), "removedBy": {k: v for k, v in (chk.get("flags") or {}).items() if v}},
            "eligibility": (d.get("rules") or {}).get("eligibility"), "computedAt": utc(d.get("computedAt"))}
    return rows, meta


def evm_buys(cid, wallet):
    d = c.ok(c.api(f"/v1/portfolio/{wallet}/activity", {"chains": cid, "limit": ACTIVITY_ROWS}), "wallet activity")
    out = []
    for it in d.get("items") or []:
        if it.get("side") != "buy":
            continue
        t = it.get("token") or {}
        out.append({"key": (t.get("address") or t.get("symbol") or "").lower(), "symbol": t.get("symbol"), "address": t.get("address"),
                    "usd": it.get("valueUsd") or 0, "price": it.get("priceUsd"), "ts": (it.get("ts") or 0) / 1000})
    return out, bool(d.get("unavailable"))


def sol_buys(wallet):
    d = c.ok(c.api(f"/v1/chains/solana/wallet/{wallet}/trades", {"limit": ACTIVITY_ROWS}), "wallet trades")
    out = [{"key": t.get("token"), "symbol": t.get("symbol"), "address": t.get("token"), "usd": t.get("usd") or 0, "price": t.get("priceUsd"), "ts": t.get("ts") or 0}
           for t in d.get("trades") or [] if t.get("side") == "buy"]
    return out, False


def what_they_buy(cid, wallets):
    """Sum the buys in the newest swaps of each wallet, per token. Tokens priced at one dollar are the cash side of a sale: left out."""
    agg, missing = {}, []
    for w in wallets:
        buys, partial = sol_buys(w) if cid == "solana" else evm_buys(cid, w)
        if partial:
            missing.append(w)
        for b in buys:
            if isinstance(b["price"], (int, float)) and abs(b["price"] - 1) < 0.02:
                continue
            a = agg.setdefault(b["key"], {"symbol": b["symbol"], "address": b["address"], "wallets": set(), "buys": 0, "buyUsd": 0.0, "last": 0})
            a["wallets"].add(w)
            a["buys"] += 1
            a["buyUsd"] += b["usd"]
            a["last"] = max(a["last"], b["ts"])
    rows = sorted(agg.values(), key=lambda a: (-len(a["wallets"]), -a["buyUsd"]))[:15]
    return {
        "walletsRead": len(wallets), "swapsReadPerWallet": ACTIVITY_ROWS,
        "tokens": [{"symbol": a["symbol"], "address": a["address"], "wallets": len(a["wallets"]), "buys": a["buys"],
                    "buyUsd": round(a["buyUsd"]), "lastBuy": utc(a["last"])} for a in rows],
        **({"chainUnreadFor": missing} if missing else {}),
        "note": "From each wallet's newest swaps, whenever they were (see lastBuy). Buys of dollar stablecoins are left out: they are the cash side of a sale.",
    }


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 1:
        c.die(USAGE)
    cid = c.chain_id(pos[0], allow_solana=True)
    if cid != "solana" and cid not in EVM_BOARDS:
        hint = " For BNB Chain's most profitable wallets today, use the bsc-top-traders skill (and bsc-smart-buys for what they buy)." if cid == 56 else ""
        c.die(f"Chord has no smart money board for {c.chain_name(cid)} yet. Boards exist for monad, robinhood, arc and solana.{hint}")
    try:
        limit = int(opt.get("limit", 10))
        k = int(opt.get("buys", 0))
    except ValueError:
        c.die("--limit and --buys must be whole numbers")
    if not 1 <= limit <= 100:
        c.die("--limit must be between 1 and 100")
    if not 0 <= k <= 10:
        c.die("--buys must be between 0 and 10 (each wallet read is one call)")
    window = str(opt.get("window", "7d")).lower()
    if cid == "solana":
        if window not in SOL_DAYS:
            c.die("On Solana --window is 24h, 3d or 7d.")
        if opt.get("category"):
            c.die("--category is for monad, robinhood and arc. On Solana use --sort score|pnl|roi|winrate.")
        sort = str(opt.get("sort", "score")).lower()
        if sort not in ("score", "pnl", "roi", "winrate"):
            c.die("--sort must be score, pnl, roi or winrate")
        rows, meta = sol_board(SOL_DAYS[window], sort, limit)
    else:
        if window not in ("24h", "7d", "30d", "all"):
            c.die(f"On {c.chain_name(cid)} --window is 24h, 7d, 30d or all.")
        if opt.get("sort"):
            c.die("--sort is for Solana. This board is ranked by Smart Score.")
        category = str(opt.get("category", "all")).lower()
        if category not in ("all", "memes", "majors"):
            c.die("--category must be all, memes or majors")
        rows, meta = evm_board(cid, window, category, limit)
    res = {"chain": c.chain_name(cid), **meta, "wallets": rows}
    if k and rows:
        res["whatTheyBuy"] = what_they_buy(cid, [r["wallet"] for r in rows[:k]])
    if not rows:
        res["note"] = "The board is empty for this window. Say so; try a longer --window."
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
