#!/usr/bin/env python3
"""Wallet X-ray (ChordSI): any wallet's holdings, trades and profit on every chain Chord indexes.
usage: wallet_xray.py WALLET [--view summary|trades|positions|all] [--sol SOLANA_ADDRESS] [--chains LIST] [--days N] [--limit N]"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "wallet-xray"


USAGE = ("usage: wallet_xray.py WALLET [--view summary|trades|positions|all] [--sol SOLANA_ADDRESS] [--chains LIST] [--days N] [--limit N]\n"
         "  WALLET: a 0x address (all eight EVM chains, plus Solana with --sol) or a Solana address alone.")
VIEWS = ("summary", "trades", "positions", "all")


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def r2(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else v


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def chain_label(ch):
    return "Solana" if ch == "solana" else c.CHAINS.get(ch, {}).get("name", str(ch))


# EVM wallet (plus Solana through --sol): the portfolio routes

def evm_summary(w, scope, limit):
    d = c.ok(c.api(f"/v1/portfolio/{w}", scope), "portfolio")
    t = d.get("totals") or {}

    def pnl(p):
        out = {k: clean({"usd": r2(v.get("usd")), "pct": r2(v.get("pct")), "complete": v.get("complete")}) for k, v in (p or {}).items()}
        return out if any("usd" in v for v in out.values()) else None
    chains, quiet = [], []
    for ch in d.get("chains") or []:
        hold = sorted(ch.get("holdings") or [], key=lambda h: -(h.get("valueUsd") or 0))
        p = pnl(ch.get("pnl"))
        active = (ch.get("valueUsd") or 0) > 0 or any(v.get("usd") for v in (p or {}).values()) or ch.get("status") != "ok"
        if not active:
            quiet.append(ch.get("name"))
            continue
        chains.append(clean({
            "chain": ch.get("name"), "status": ch.get("status"), "reason": ch.get("reason"),
            "valueUsd": r2(ch.get("valueUsd")), "cashUsd": r2(ch.get("cashUsd")), "pnl": p,
            "historyFrom": utc((ch.get("coverage") or {}).get("tapeFromTs")),
            "holdings": [clean({"symbol": h.get("symbol"), "address": h.get("address") or h.get("mint"), "native": h.get("native") or None,
                                "stable": h.get("stable") or None, "amount": h.get("amount"), "priceUsd": sig(h.get("priceUsd")),
                                "valueUsd": r2(h.get("valueUsd")), "change24hPct": r2(h.get("change24hPct")),
                                "pnlUsd": {k: r2(v) for k, v in (h.get("pnl") or {}).items() if v is not None} or None}) for h in hold[:limit]],
            "moreHoldings": len(hold) - limit if len(hold) > limit else None,
            "dust": (ch.get("dust") or {}).get("count") or None,
        }))
    res = {
        "asOf": utc(d.get("asOf")),
        "totals": clean({"valueUsd": r2(t.get("valueUsd")), "cashUsd": r2(t.get("cashUsd")), "pnl": pnl(t.get("pnl"))}),
        "chains": chains,
        "chainsWithNothing": quiet,
        "notes": ["PnL per window = sales minus buys in the window, plus what is held now, minus what was held at its start. "
                  "Transfers are neutral; stablecoins are left out of PnL."],
    }
    via = [ch.get("name") for ch in d.get("chains") or [] if ch.get("tradesThroughContract")]
    if via:
        res["notes"].append(f"On {', '.join(via)} this wallet trades through a contract: Chord may see only part of its trades, so no PnL is told there, nor in the total.")
    elif "pnl" not in res["totals"]:
        res["notes"].append("No total PnL: at least one chain could not be read (see status and reason). The per-chain numbers stand on their own.")
    return res


def evm_trades(w, scope, limit):
    d = c.ok(c.api(f"/v1/portfolio/{w}/activity", {**scope, "limit": limit}), "activity")
    items = [clean({
        "time": utc(it.get("ts")), "chain": chain_label(it.get("chain")), "side": it.get("side"),
        "symbol": (it.get("token") or {}).get("symbol"), "token": (it.get("token") or {}).get("address"),
        "amount": it.get("amount"), "valueUsd": r2(it.get("valueUsd")), "priceUsd": sig(it.get("priceUsd")),
        "venue": it.get("venue"), "tx": it.get("explorer") or it.get("tx"),
    }) for it in d.get("items") or []]
    return clean({"trades": items, "unreadChains": [chain_label(x) for x in d.get("unavailable") or []] or None,
                  "moreOlder": bool(d.get("cursor")),
                  "note": "Each row is one side of a swap seen from the wallet: buy = it received the token, sell = it gave it."})


def evm_positions(w, scope, limit):
    d = c.ok(c.api(f"/v1/portfolio/{w}/positions", scope), "positions")
    # through a contract the index may see half of the trades: what is held there stays, its profit goes
    via = {x.get("chain") for x in d.get("chains") or [] if x.get("tradesThroughContract")}
    told = lambda p, k: None if p.get("chain") in via else p.get(k)  # noqa: E731
    op = sorted(d.get("open") or [], key=lambda p: -(p.get("valueUsd") or 0))
    cl = sorted((p for p in d.get("closed") or [] if p.get("chain") not in via), key=lambda p: -abs(p.get("realizedUsd") or 0))
    t = d.get("totals") or {}
    return clean({
        "totals": clean({"openPnlUsd": r2(t.get("openPnlUsd")), "closedPnlUsd": r2(t.get("closedPnlUsd")), "investedUsd": r2(t.get("investedUsd")),
                         "closedWon": None if via else t.get("won"), "closedLost": None if via else t.get("lost")}),
        "open": [clean({"chain": chain_label(p.get("chain")), "symbol": p.get("symbol"), "address": p.get("address"), "amount": p.get("amount"),
                        "valueUsd": r2(p.get("valueUsd")), "avgBuyUsd": sig(told(p, "avgBuyUsd")), "investedUsd": r2(told(p, "investedUsd")),
                        "pnlUsd": r2(told(p, "pnlUsd")), "pnlPct": r2(told(p, "pnlPct")), "realizedUsd": r2(told(p, "realizedUsd")),
                        "buys": p.get("buys"), "sells": p.get("sells"), "firstBuy": utc(p.get("firstBuyTs")), "lastTrade": utc(p.get("lastTradeTs"))})
                 for p in op[:limit]],
        "closed": [clean({"chain": chain_label(p.get("chain")), "symbol": p.get("symbol"), "address": p.get("address"),
                          "realizedUsd": r2(p.get("realizedUsd")), "realizedPct": r2(p.get("realizedPct")), "avgBuyUsd": sig(p.get("avgBuyUsd")),
                          "avgSellUsd": sig(p.get("avgSellUsd")), "firstBuy": utc(p.get("firstBuyTs")), "lastSell": utc(p.get("lastSellTs"))})
                   for p in cl[:limit]],
        "tradesThroughContract": [chain_label(x) for x in via] or None,
        "chainStatus": [clean({"chain": chain_label(x.get("chain")), "status": x.get("status"), "reason": x.get("reason"), "historyFrom": utc(x.get("fromTs"))})
                        for x in d.get("chains") or [] if x.get("status") != "ok"] or None,
        "note": "Average cost over all the swap history Chord holds for the wallet. A token that arrived by transfer counts from the last price on record before the hour it came; with none it has no cost.",
    })


# Solana wallet alone: Chord's Solana tape

def sol_summary(w, days, limit):
    d = c.ok(c.api(f"/v1/chains/solana/wallet/{w}", {"days": days}), "Solana wallet")
    pos = sorted(d.get("positions") or [], key=lambda p: -abs((p.get("realizedPnlUsd") or 0) + (p.get("unrealizedPnlUsd") or 0)))
    return clean({
        "window": f"last {d.get('windowDays') or days} UTC days, today included",
        "totals": clean({"realizedPnlUsd": r2(d.get("realizedPnlUsd")), "unrealizedPnlUsd": r2(d.get("unrealizedPnlUsd")),
                         "heldValueUsd": r2(d.get("heldValueUsd")), "boughtUsd": r2(d.get("boughtUsd")), "soldUsd": r2(d.get("soldUsd")),
                         "volumeUsd": r2(d.get("volumeUsd")), "trades": d.get("trades"), "tokens": d.get("tokens"),
                         "winRatePct": r2((d.get("winRate") or 0) * 100) if d.get("winRate") is not None else None,
                         "tokensWithoutBuys": d.get("partialTokens"), "likelyBot": d.get("likelyBot")}),
        "positions": [clean({"symbol": p.get("symbol"), "mint": p.get("token"), "boughtUsd": r2(p.get("boughtUsd")), "soldUsd": r2(p.get("soldUsd")),
                             "realizedPnlUsd": r2(p.get("realizedPnlUsd")), "unrealizedPnlUsd": r2(p.get("unrealizedPnlUsd")),
                             "heldValueUsd": r2(p.get("heldValueUsd")), "buys": p.get("buys"), "sells": p.get("sells"),
                             "noBuyInWindow": p.get("partial") or None}) for p in pos[:limit]],
        "notes": ["Transfers are not seen: heldValueUsd is bought minus sold in the window, not the on-chain balance.",
                  "noBuyInWindow = the token was sold without a buy in the window, so its sells carry no profit.",
                  "likelyBot = more than 3,000 trades or 300 tokens a day."],
    })


def sol_trades(w, limit):
    d = c.ok(c.api(f"/v1/chains/solana/wallet/{w}/trades", {"limit": limit}), "Solana wallet trades")
    return {"trades": [clean({"time": utc(t.get("ts")), "chain": "Solana", "side": t.get("side"), "symbol": t.get("symbol"), "token": t.get("token"),
                              "amount": sig(t.get("tokenAmount")), "valueUsd": r2(t.get("usd")), "priceUsd": sig(t.get("priceUsd")),
                              "venue": t.get("dex"), "tx": t.get("tx")}) for t in d.get("trades") or []],
            "note": "The wallet's swaps of the last 7 days, newest first."}


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 1:
        c.die(USAGE)
    w = c.wallet(pos[0], allow_solana=True)
    view = str(opt.get("view", "summary")).lower()
    if view not in VIEWS:
        c.die(f"--view must be one of {', '.join(VIEWS)}")
    try:
        limit = int(opt.get("limit", 10))
        days = int(opt.get("days", 7))
    except ValueError:
        c.die("--limit and --days must be whole numbers")
    if not 1 <= limit <= 50:
        c.die("--limit must be between 1 and 50")
    res = {"wallet": w}
    if not c.ADDR_RE.match(w):  # a Solana address alone
        if not 1 <= days <= 45:
            c.die("--days must be between 1 and 45")
        if opt.get("chains") or opt.get("sol"):
            c.die("A Solana address alone covers Solana only. For EVM chains too, pass the 0x wallet with --sol SOLANA_ADDRESS.")
        res["chain"] = "Solana"
        if view in ("summary", "positions", "all"):
            res["profit"] = sol_summary(w, days, limit)
        if view in ("trades", "all"):
            res["recent"] = sol_trades(w, limit)
        c.out(res)
        return
    sol = opt.get("sol")
    if sol is not None and not c.SOL_RE.match(sol):
        c.die("--sol must be a Solana address, exactly as written (case matters)")
    scope = {"sol": sol}
    if opt.get("chains"):
        ids = []
        for raw in str(opt["chains"]).split(","):
            if c.is_solana(raw):
                if not sol:
                    c.die("Solana needs the wallet's Solana address: add --sol SOLANA_ADDRESS")
                ids.append("solana")
            else:
                ids.append(str(c.chain_id(raw)))
        scope["chains"] = ",".join(dict.fromkeys(ids))
    if sol:
        res["sol"] = sol
    if view in ("summary", "all"):
        res["holdings"] = evm_summary(w, scope, limit)
    if view in ("positions", "all"):
        res["positions"] = evm_positions(w, scope, limit)
    if view in ("trades", "all"):
        res["recent"] = evm_trades(w, scope, limit)
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
