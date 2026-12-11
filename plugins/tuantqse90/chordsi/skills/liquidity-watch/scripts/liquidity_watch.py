#!/usr/bin/env python3
"""Liquidity Watch (ChordSI): who added or pulled liquidity on a token, how much, and whether a pull looks like a rug.

usage: liquidity_watch.py CHAIN TOKEN [--big-usd 25000] [--quick]
  CHAIN   avalanche, base, bnb, arbitrum, ethereum (every add and remove, with the wallet),
          solana (per pool: deposits, withdrawals, net), arc (the token's pools, no amounts).
          Monad and Robinhood Chain are not covered.
  TOKEN   a contract address (best) or a listed symbol; on Solana the mint exactly as written
  --big-usd  a single removal at or above this many dollars is flagged when the token's liquidity is unknown, or when it
             is also 5% of the liquidity or more (default 25000); a removal of 20% or more is flagged at any size
  --quick    skip the read of the token's liquidity now (one call fewer; no share-of-liquidity flags)
"""
import collections
import datetime as dt
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "liquidity-watch"
USAGE = ("usage: liquidity_watch.py CHAIN TOKEN [--big-usd 25000] [--quick]   "
         "(CHAIN: avalanche, base, bnb, arbitrum, ethereum, solana, arc)")
KEYED = {43114, 8453, 56, 42161, 1}
# Symbols taken from Chord's curated list without a second look; any other symbol is also searched (copies exist).
MAJORS = {"USDC", "USDT", "USDT0", "USDC.E", "DAI", "USDG", "AUSD", "USD1", "PYUSD", "EURC", "USDE", "GHO",
          "WETH", "WBTC", "CBBTC", "BTCB", "WMON", "WAVAX", "WBNB", "WSTETH", "WEETH", "SHMON"}
NOT_COVERED = {
    143: "Monad is not covered: Chord does not read liquidity adds and removes on Monad right now.",
    4663: "Robinhood Chain is not covered: Chord does not read liquidity adds and removes on Robinhood Chain right now.",
}
ONE_PULL_SHARE = 20.0   # one removal taking this share of the liquidity or more = flagged
DRAIN_SHARE = 30.0      # all removals in the window taking this share or more = flagged
calls = 0


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    return dt.datetime.fromtimestamp(ts / 1000 if ts > 1e12 else ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def pct_text(v):
    return f"{v:.1f}%" if v < 1 else f"{v:.0f}%"


def money(v):
    return f"${v:,.0f}" if isinstance(v, (int, float)) else "an unknown amount"


def call(path, params=None, required=True, what="liquidity"):
    """Billable calls that answered (an error answer is not charged) are counted in `calls`."""
    global calls
    if required:
        d = c.ok(c.api(path, params), what)
        calls += 1
        return d
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, params)
    except SystemExit as e:
        sys.stderr = old
        if e.code == 4:
            print(buf.getvalue(), file=sys.stderr, end="")
            raise
        return None
    finally:
        sys.stderr = old
    if isinstance(d, dict) and "__http_error__" in d:
        return None
    calls += 1
    return d


def find_evm(cid, q):
    """A symbol or address → (address, symbol or None). The token list and search are free calls."""
    if c.ADDR_RE.match(q):
        a = q.lower()
        for t in c.token_list(cid):
            if (t.get("address") or "").lower() == a:
                return a, t.get("symbol")
        d = c.api("/v1/tokens/search", {"chain": cid, "q": a, "limit": 5})
        for t in (d.get("tokens") or []) if isinstance(d, dict) and "__http_error__" not in d else []:
            if (t.get("address") or "").lower() == a:
                return a, t.get("symbol")
        return a, None
    meta = c.CHAINS[cid]
    if meta["native"] and q.upper() == meta["native"]:
        c.die(f"Pass the token's contract address (or W{meta['native']}): liquidity is read per token contract.")
    exact = [t for t in c.token_list(cid) if (t.get("symbol") or "").lower() == q.lower()]
    if not exact or q.upper() not in MAJORS:
        # A listed symbol can still be a copy (Ethereum's list holds a "PEPE" that is not the real one): any other token
        # traded on the chain with the same symbol makes it a question for the person.
        d = c.api("/v1/tokens/search", {"chain": cid, "q": q, "limit": 25})
        rows = (d.get("tokens") or []) if isinstance(d, dict) and "__http_error__" not in d else []
        seen = {(t.get("address") or "").lower() for t in exact}
        exact += [t for t in rows if (t.get("symbol") or "").lower() == q.lower() and (t.get("address") or "").lower() not in seen]
    if len(exact) == 1:
        return exact[0]["address"].lower(), exact[0].get("symbol")
    print(json.dumps({"error": "AMBIGUOUS" if exact else "NO_MATCH", "chain": meta["name"], "query": q,
                      "message": "Several tokens share this symbol. Show the person the candidates with full addresses and ask which one." if exact
                      else "No token with this symbol on this chain. Ask the person for the contract address.",
                      "candidates": [{"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address")} for t in exact[:10]]}, indent=1), file=sys.stderr)
    sys.exit(3)


def sol_mint(q):
    if c.SOL_RE.match(q):
        return q
    d = call("/v1/chains/solana/search", {"q": q}, what="Solana search")
    rows = d.get("tokens") or []
    exact = [t for t in rows if (t.get("symbol") or "").lower() == q.lower()]
    if len(exact) == 1:
        return exact[0]["token"]
    print(json.dumps({"error": "AMBIGUOUS" if exact else "NO_MATCH", "chain": "Solana", "query": q,
                      "message": "Several Solana tokens share this symbol. Show the person the mints and ask which one." if exact
                      else "No Solana token has exactly this symbol. Ask the person for the mint address.",
                      "candidates": [{"mint": t.get("token"), "symbol": t.get("symbol"), "name": t.get("name")} for t in (exact or rows)[:10]]}, indent=1), file=sys.stderr)
    sys.exit(3)


def event_row(e):
    return {"usd": usd(e.get("usd")), "wallet": e.get("wallet"), "dex": e.get("dex"), "pool": e.get("pool"),
            "tokenAmount": e.get("tokenAmt"), "otherSideAmount": e.get("anchorAmt"), "at": utc(e.get("ts")), "tx": e.get("tx")}


def evm_events(cid, addr, symbol, big, quick):
    d = call(f"/v1/chains/{cid}/token/{addr}/liquidity")
    events = d.get("events") or []
    adds = [e for e in events if e.get("kind") == "add"]
    removes = [e for e in events if e.get("kind") == "remove"]
    summ = d.get("summary")
    since = d.get("since")
    if summ:
        totals = {"window": "24h", "adds": summ.get("adds"), "addUsd": usd(summ.get("addUsd")), "removes": summ.get("removes"),
                  "removeUsd": usd(summ.get("removeUsd")), "netUsd": usd(summ.get("netUsd")), "providers": summ.get("providers"),
                  "tokenOnlyAdds": summ.get("tokenOnlyAdds"), "tokenOnlyRemoves": summ.get("tokenOnlyRemoves")}
    else:
        add_usd = sum(e.get("usd") or 0 for e in adds)
        rem_usd = sum(e.get("usd") or 0 for e in removes)
        hours = (d.get("updatedAt", 0) / 1000 - since) / 3600 if since and d.get("updatedAt") else None
        totals = {"window": (f"since {utc(since)} (about {hours:.0f} h)" if hours else f"since {utc(since)}") if since else "none", "partial": True,
                  "adds": len(adds), "addUsd": usd(add_usd), "removes": len(removes), "removeUsd": usd(rem_usd),
                  "netUsd": usd(add_usd - rem_usd), "providers": len({e.get("wallet") for e in events if e.get("wallet")})}
    liq_now = None
    if not quick:
        st = call(f"/v1/tokens/stats/{addr}", {"chain": cid}, required=False)
        if st and isinstance(st.get("liquidityUsd"), (int, float)):
            liq_now = st["liquidityUsd"]

    largest = sorted(removes, key=lambda e: -(e.get("usd") or 0))
    # Per wallet: what it removed less what it put back in the window. Bots that pull and re-add (just-in-time liquidity,
    # range rebalancing) net out near zero; a rug does not.
    per = collections.defaultdict(lambda: {"removedUsd": 0.0, "addedUsd": 0.0, "removes": 0, "lastPull": 0, "dex": None})
    for e in events:
        w = per[e.get("wallet") or "unknown"]
        if e.get("kind") == "remove":
            w["removedUsd"] += e.get("usd") or 0
            w["removes"] += 1
            if (e.get("ts") or 0) >= w["lastPull"]:
                w["lastPull"], w["dex"] = e.get("ts") or 0, e.get("dex")
        elif e.get("kind") == "add":
            w["addedUsd"] += e.get("usd") or 0
    pullers = sorted(((w, v) for w, v in per.items() if v["removes"]), key=lambda kv: -(kv[1]["removedUsd"] - kv[1]["addedUsd"]))
    top_pullers = [{"wallet": w, "removedUsd": usd(v["removedUsd"]), "addedBackUsd": usd(v["addedUsd"]), "netOutUsd": usd(v["removedUsd"] - v["addedUsd"]),
                    "removes": v["removes"], "lastPull": utc(v["lastPull"])} for w, v in pullers[:5]]

    flags, notes = [], []
    for w, v in pullers[:5]:
        net_out = v["removedUsd"] - v["addedUsd"]
        share = net_out / (liq_now + net_out) * 100 if liq_now else None
        # Liquidity known: the share decides (a $70k pull from $5.8M is routine). Unknown: the dollar threshold alone.
        if net_out >= 1000 and ((share is None and net_out >= big) or (share is not None and (share >= ONE_PULL_SHARE or (net_out >= big and share >= 5)))):
            flags.append(f"LARGE PULL: {w} took out {money(net_out)} net ({v['removes']} removal{'s' if v['removes'] > 1 else ''}, last on {v['dex']} at {utc(v['lastPull'])})"
                         + (f", about {pct_text(share)} of the token's liquidity" if share is not None else "") + ".")
    rem_usd = totals.get("removeUsd") or 0
    add_usd = totals.get("addUsd") or 0
    net_out_all = rem_usd - add_usd
    pulled_share = net_out_all / (liq_now + net_out_all) * 100 if liq_now and net_out_all > 0 else (0.0 if liq_now else None)
    if pulled_share is not None and pulled_share >= DRAIN_SHARE:
        flags.append(f"DRAIN: about {pct_text(pulled_share)} of the token's liquidity left in the window ({money(net_out_all)} net out, {money(liq_now)} left).")
    elif net_out_all >= 1000 and rem_usd >= 3 * max(add_usd, 1):
        line = f"{money(rem_usd)} removed against {money(add_usd)} added" + (f", about {pct_text(pulled_share)} of the liquidity" if pulled_share is not None else "") + "."
        if pulled_share is None and net_out_all >= big or (pulled_share or 0) >= 10:
            flags.append("NET OUTFLOW: " + line)
        else:
            notes.append("More left than came in: " + line + (" Small against the pool." if pulled_share is not None else ""))
    unpriced = sum(1 for e in events if not e.get("priced"))
    if not d.get("poolsRead"):
        notes.insert(0, "Chord could not read any pool of this token on this chain today: its pools are V4 pools, are paired with a token "
                        "that is not a major of the chain, or none traded today. This answer cannot show a pull.")
    elif not summ:
        notes.append("The reads did not reach back a full day (busy pools or a long chain), so the totals cover only the window shown.")
    if d.get("poolsLeftOut"):
        notes.append(f"{d['poolsLeftOut']} smaller pools were not read (past the busiest {d.get('poolsRead')}, V4 pools, or pools paired with a token that is not a major of the chain).")
    if unpriced:
        notes.append(f"{unpriced} events could not be priced in dollars and count as $0.")
    notes.append("wallet = the address that sent the transaction (a position manager or router can stand in between).")
    return {
        "chain": c.chain_name(cid), "token": addr, "symbol": symbol,
        "verdict": "flagged" if flags else ("not measured" if not d.get("poolsRead") else ("quiet" if not events else "nothing alarming")),
        "flags": flags, "totals": totals, "liquidityNowUsd": usd(liq_now),
        "netOutSharePct": round(pulled_share, 1) if pulled_share is not None else None,
        "largestPulls": [event_row(e) for e in largest[:5]],
        "topPullers": top_pullers,
        "largestAdds": [event_row(e) for e in sorted(adds, key=lambda e: -(e.get("usd") or 0))[:3]],
        "readsSince": utc(since), "poolsRead": d.get("poolsRead"), "poolsLeftOut": d.get("poolsLeftOut"),
        "notes": notes,
    }


def solana_pools(mint, big):
    d = call("/v1/chains/solana/lp/pools", {"q": mint, "sort": "withdrawals", "hours": 24, "limit": 50, "minTvl": 0}, what="Solana pools")
    rows = [r for r in d.get("rows") or [] if mint in (r.get("mintA"), r.get("mintB"), r.get("token"))]
    if not rows:
        c.die(f"no Solana pool of {mint} had liquidity activity Chord indexed in the last 24 hours.", 2)
    dep = sum(r.get("depositsUsd") or 0 for r in rows)
    wd = sum(r.get("withdrawalsUsd") or 0 for r in rows)
    tvl = sum(r.get("tvlUsd") or 0 for r in rows)
    flags = []
    for r in rows:
        dep_r, wd_r, tvl_r = r.get("depositsUsd") or 0, r.get("withdrawalsUsd") or 0, r.get("tvlUsd") or 0
        net_out = wd_r - dep_r  # LP bots deposit and withdraw all day; only what did not come back counts
        share = net_out / (tvl_r + net_out) * 100 if net_out > 0 else 0
        if net_out >= 1000 and (share >= ONE_PULL_SHARE or (net_out >= big and share >= 5)):
            flags.append(f"LARGE PULL: {money(net_out)} net withdrawn from the {r.get('symbolA')}/{r.get('symbolB')} pool on {r.get('dex')} "
                         f"({money(wd_r)} out, {money(dep_r)} in), about {pct_text(share)} of that pool's liquidity.")
    net_all = wd - dep
    pulled_share = net_all / (tvl + net_all) * 100 if net_all > 0 else 0.0
    if pulled_share >= DRAIN_SHARE:
        flags.append(f"DRAIN: about {pct_text(pulled_share)} of the token's pooled liquidity left in 24 hours ({money(net_all)} net out).")
    sym = next((r.get("symbolA") if r.get("mintA") == mint else r.get("symbolB") for r in rows), None)
    return {
        "chain": "Solana", "token": mint, "symbol": sym,
        "verdict": "flagged" if flags else "nothing alarming", "flags": flags,
        "totals": {"window": "24h", "depositsUsd": usd(dep), "withdrawalsUsd": usd(wd), "netUsd": usd(dep - wd), "liquidityNowUsd": usd(tvl),
                   "pools": len(rows), "poolsMatched": d.get("total")},
        "netOutSharePct": round(pulled_share, 1),
        "pools": [{"pair": f"{r.get('symbolA')}/{r.get('symbolB')}", "dex": r.get("dex"), "pool": r.get("pool"), "liquidityUsd": usd(r.get("tvlUsd")),
                   "depositsUsd": usd(r.get("depositsUsd")), "withdrawalsUsd": usd(r.get("withdrawalsUsd")), "netUsd": usd(r.get("netFlowUsd")),
                   "adds": r.get("adds"), "removes": r.get("removes"), "lps": r.get("lps"), "openPositions": r.get("openPositions")}
                  for r in sorted(rows, key=lambda r: (r.get("depositsUsd") or 0) - (r.get("withdrawalsUsd") or 0))[:10]],
        "notes": ["Solana is read per pool: totals of deposits and withdrawals, not each wallet's pull. "
                  "Busy pools see liquidity bots deposit and withdraw all day: the net is what matters."],
    }


def arc_pools(addr):
    d = call(f"/v1/arc/token/{addr}/pools", what="Arc pools")
    pools = d.get("pools") or []
    if not pools:
        c.die(f"Chord indexes no Arc pool of {addr}. Check the address.", 2)
    kinds = collections.Counter(p.get("kind") for p in pools)
    dexes = collections.Counter(p.get("dex") for p in pools)
    newest = sorted(pools, key=lambda p: -(p.get("createdBlock") or 0))[:10]

    def other(p):
        o = p.get("token1") if (p.get("token0") or "").lower() == addr else p.get("token0")
        return "USDC" if (o or "").lower() == c.ARC_USDC else o

    return {
        "chain": "Arc", "token": addr, "verdict": "not measured",
        "flags": [],
        "pools": {"total": len(pools), "byKind": dict(kinds), "byDex": dict(dexes.most_common(8))},
        "newestPools": [{"pool": p.get("pool"), "dex": p.get("dex"), "kind": p.get("kind"), "pairedWith": other(p), "fee": p.get("fee"),
                         "createdBlock": p.get("createdBlock")} for p in newest],
        "notes": ["On Arc, Chord lists every pool it indexes for the token, but does not read liquidity adds and removes there right now: "
                  "this cannot show a pull. A burst of new pools is worth a look; for price and volume use token-stats."],
    }


def main(argv):
    pos, opt = c.args_of(argv, flags=("quick",))
    if len(pos) != 2:
        c.die(USAGE)
    try:
        big = float(opt.get("big-usd", 25000))
    except ValueError:
        c.die("--big-usd must be a number of dollars")
    if big <= 0:
        c.die("--big-usd must be above 0")
    cid = c.chain_id(pos[0], allow_solana=True)
    q = pos[1].strip()
    if cid in NOT_COVERED:
        c.die(NOT_COVERED[cid] + " Covered: Avalanche, Base, BNB Chain, Arbitrum and Ethereum (each add and remove), Solana (per pool), Arc (pool list).",
              2, notCovered=c.chain_name(cid))
    if cid == "solana":
        out = solana_pools(sol_mint(q), big)
    elif cid == 5042:
        addr = q.lower() if c.ADDR_RE.match(q) else c.resolve_token(cid, q)["address"].lower()
        out = arc_pools(addr)
    else:
        addr, symbol = find_evm(cid, q)
        out = evm_events(cid, addr, symbol, big, bool(opt.get("quick")))
    out["bigUsd"] = big
    out["billableCalls"] = calls
    c.out(out)


if __name__ == "__main__":
    main(sys.argv[1:])
