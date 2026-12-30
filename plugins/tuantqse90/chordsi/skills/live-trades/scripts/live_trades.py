#!/usr/bin/env python3
"""Live Trades (ChordSI): the latest trades of one token, or of a whole chain.
usage: live_trades.py CHAIN [TOKEN] [--limit N] [--side buy|sell] [--min USD]"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "live-trades"


USAGE = ("usage: live_trades.py CHAIN [TOKEN] [--limit N] [--side buy|sell] [--min USD]   "
         "(CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)")
CHAIN_WIDE = (43114, 8453, 56, 42161, 1)  # chains with a chain-wide prints feed


def utc(ts):
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else v


def sol_mint(q):
    """A Solana mint as written, or a symbol looked up on Chord's Solana tape (several matches = exit 3)."""
    if c.SOL_RE.match(q):
        return q, None
    d = c.ok(c.api("/v1/chains/solana/search", {"q": q}), "Solana search")
    rows = d.get("tokens") or []
    exact = [t for t in rows if (t.get("symbol") or "").lower() == q.lower()]
    if len(exact) == 1:
        return exact[0]["token"], exact[0].get("symbol")
    cands = sorted(({"mint": t.get("token"), "symbol": t.get("symbol"), "name": t.get("name"), "volumeUsd": round(t.get("volumeUsd") or 0),
                     "liquidityUsd": round(t.get("liquidityUsd") or 0)} for t in (exact or rows)), key=lambda x: -x["volumeUsd"])[:10]
    print(json.dumps({"error": "AMBIGUOUS" if exact else "NO_MATCH", "chain": "Solana", "query": q,
                      "message": "Several Solana tokens share this symbol. Show the person the mints and ask which one." if exact
                      else "No Solana token has exactly this symbol. Ask the person for the mint address.", "candidates": cands}, indent=1), file=sys.stderr)
    sys.exit(3)


def trade(t):
    r = {
        "time": utc(t["ts"]) if isinstance(t.get("ts"), (int, float)) else None,
        "side": t.get("side"),
        "usd": round(t["usd"], 2) if isinstance(t.get("usd"), (int, float)) else None,
        "symbol": t.get("symbol"),
        "token": t.get("token") if isinstance(t.get("token"), str) else None,
        "amount": sig(t.get("tokenAmt", t.get("tokenAmount"))),
        "priceUsd": sig(t.get("priceUsd")),
        "wallet": t.get("wallet"),
        "venue": t.get("dex"),
        "tx": t.get("tx"),
    }
    return {k: v for k, v in r.items() if v is not None}


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) not in (1, 2):
        c.die(USAGE)
    cid = c.chain_id(pos[0], allow_solana=True)
    try:
        limit = int(opt.get("limit", 20))
        min_usd = float(opt.get("min", 0))
    except ValueError:
        c.die("--limit must be a whole number and --min a number of dollars")
    if not 1 <= limit <= 100:
        c.die("--limit must be between 1 and 100")
    side = opt.get("side")
    if side not in (None, "buy", "sell"):
        c.die("--side must be buy or sell")
    filtered = bool(side or min_usd > 0)
    res = {"chain": c.chain_name(cid)}
    notes = []

    if len(pos) == 1:  # the whole chain
        if cid not in CHAIN_WIDE:
            c.die(f"There is no chain-wide trade feed for {c.chain_name(cid)}. Pass a token (address or symbol). "
                  "Chain-wide prints exist on avalanche, base, bnb, arbitrum and ethereum.")
        d = c.ok(c.api(f"/v1/chains/{c.CHAINS[cid]['key']}/prints", {"limit": 50 if filtered else min(limit, 50)}), "prints")
        rows = d.get("prints") or []
        res["scope"] = "whole chain"
        notes.append("A ticker, not a full tape: the last ten minutes of tokens on the chain's 24h board, trades under $1 skipped, "
                     "at most three prints per token. Prints carry no wallet; read one token's trades for wallets.")
    else:
        q = pos[1].strip()
        if cid == "solana":
            addr, symbol = sol_mint(q)
            d = c.ok(c.api(f"/v1/chains/solana/token/{addr}/trades", {"limit": 200 if filtered else limit}), "trades")
            notes.append("wallet is the account named in the swap: often a bot or an arbitrage program.")
        else:
            if c.ADDR_RE.match(q):
                addr, symbol = q.lower(), None
            else:
                t = c.resolve_token(cid, q)
                addr, symbol = t["address"].lower(), t["symbol"]
            if cid in (143, 4663):
                # Address-keyed tape of Monad and Robinhood Chain: filters run on the server.
                d = c.ok(c.api(f"/v1/tokens/trades/{addr}", {"limit": limit, "side": side, "min": min_usd or None}), "trades")
                if isinstance(d.get("stats24h"), dict):
                    s = d["stats24h"]
                    res["last24h"] = {"buys": s.get("buys"), "sells": s.get("sells"), "buyUsd": round(s.get("buyUsd") or 0), "sellUsd": round(s.get("sellUsd") or 0)}
                    if not (s.get("buys") or s.get("sells")):
                        notes.append("No trade of this token in the last 24h. Chord files a swap under the token being priced: a dollar "
                                     "stablecoin that is mostly the quote side of swaps (USDC, USDT) has few trades of its own here.")
                filtered = False
            elif cid == 5042:
                d = c.ok(c.api(f"/v1/arc/token/{addr}/trades", {"limit": 200 if filtered else limit}), "trades")
            else:
                d = c.ok(c.api(f"/v1/chains/{c.CHAINS[cid]['key']}/token/{addr}/trades", {"limit": 200 if filtered else limit}), "trades")
                notes.append("The raw tape on this chain is kept for a few days only.")
        res.update({"scope": "one token", "token": d.get("token") if isinstance(d.get("token"), str) else addr, "symbol": symbol})
        rows = d.get("trades") or []
    if filtered:
        rows = [r for r in rows if (not side or r.get("side") == side) and (r.get("usd") or 0) >= min_usd]
        notes.append("--side / --min were applied to the newest 200 trades (50 for chain-wide prints): older matches are not included.")
    rows = [trade(r) for r in rows[:limit]]
    if res.get("scope") == "one token" and any("wallet" not in r for r in rows):
        notes.append("A trade with no wallet went through a router or is not attributed yet: Chord never guesses the wallet.")
    buys = [r for r in rows if r.get("side") == "buy"]
    sells = [r for r in rows if r.get("side") == "sell"]
    res["shown"] = {
        "trades": len(rows), "buys": len(buys), "sells": len(sells),
        "buyUsd": round(sum(r.get("usd") or 0 for r in buys)), "sellUsd": round(sum(r.get("usd") or 0 for r in sells)),
        "newest": rows[0]["time"] if rows else None, "oldest": rows[-1]["time"] if rows else None,
    }
    res["trades"] = rows
    if any((r.get("usd") or 0) < 1 for r in rows):
        notes.append("Trades under $1 are dust: their price can be far off from rounding. Pass --min 1 to skip them.")
    if not rows:
        notes.append("No trade matched. The token may not trade on the venues Chord reads, or nothing passed the filters.")
    res["notes"] = notes
    c.out({k: v for k, v in res.items() if v is not None})


if __name__ == "__main__":
    main(sys.argv[1:])
