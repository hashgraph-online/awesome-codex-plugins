#!/usr/bin/env python3
"""Trending and New (ChordSI): tokens moving now and fresh launches on a chain.
usage: trending.py CHAIN [--sort volume|change|trades|traders|hot|new] [--limit N] [--unlisted]"""
import datetime as dt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "trending"


USAGE = ("usage: trending.py CHAIN [--sort volume|change|trades|traders|hot|new] [--limit N] [--unlisted]   "
         "(CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)")
# The sorts each chain's board answers. hot = Arc's 2-hour movers; new = fresh launches (Arc, Solana).
SORTS = {
    143: ("volume", "change"),
    4663: ("volume", "change", "trades", "traders"),
    5042: ("volume", "change", "trades", "traders", "hot", "new"),
    "solana": ("volume", "change", "trades", "new"),
}
KEYED = ("volume", "change", "trades")  # Avalanche, Base, BNB Chain, Arbitrum, Ethereum


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def rnd(v, n=2):
    if not isinstance(v, (int, float)):
        return None
    return int(round(v)) if n == 0 else round(v, n)


def row(i, t, now):
    vol = t.get("volume24h", t.get("volume24hUsd"))
    buy = t.get("buyVolume24h", t.get("buyVolume24hUsd"))
    born = t.get("launchedAt") or (t.get("firstSeen") if t.get("firstSeen") else None)
    screen = t.get("screen")
    r = {
        "rank": i + 1,
        "symbol": t.get("symbol"),
        "name": t.get("name"),
        "address": t.get("address") or t.get("token"),
        "priceUsd": t.get("priceUsd"),
        "change24hPct": rnd(t.get("change24hPct")),
        "change1hPct": rnd(t.get("change1hPct")),
        "volume24hUsd": rnd(vol, 0),
        "buySharePct": rnd(buy / vol * 100, 1) if isinstance(buy, (int, float)) and vol else None,
        "trades24h": t.get("trades24h"),
        "traders24h": t.get("traders"),
        "liquidityUsd": rnd(t.get("liquidityUsd"), 0),
        "marketCapUsd": rnd(t.get("marketCapUsd"), 0),
        "listed": t.get("listed", t.get("verified")),
        "tags": t.get("tags") or None,
        "mainVenue": t.get("dominantDex") or t.get("dex"),
        "launchedAt": utc(born) if born else None,
        "ageHours": rnd((now - born) / 3600, 1) if born else None,
        "launcher": t.get("launcherName"),
        "oneWayPct": t.get("oneWayPct"),
        "hotScore": t.get("score"),
        "volume2hUsd": rnd(t.get("volNow"), 0),
        "trades2h": t.get("tradesNow"),
        "warning": ("; ".join(screen.get("why") or screen.get("reasons") or []) or screen.get("level")) if isinstance(screen, dict) else screen,
    }
    return {k: v for k, v in r.items() if v is not None}


def main(argv):
    pos, opt = c.args_of(argv, flags=("unlisted",))
    if len(pos) != 1:
        c.die(USAGE)
    cid = c.chain_id(pos[0], allow_solana=True)
    sort = str(opt.get("sort", "volume")).lower()
    try:
        limit = int(opt.get("limit", 15))
    except ValueError:
        c.die("--limit must be a whole number")
    if not 1 <= limit <= 100:
        c.die("--limit must be between 1 and 100")
    allowed = SORTS.get(cid, KEYED)
    if sort not in allowed:
        hint = " Fresh launches (new) are on arc and solana only." if sort == "new" else (" hot (2-hour movers) is on arc only." if sort == "hot" else "")
        c.die(f"--sort {sort} is not served on {c.chain_name(cid)}. Use one of: {', '.join(allowed)}.{hint}")
    unlisted = 1 if opt.get("unlisted") else None
    window = "24h"
    if cid == 143:
        d = c.api("/v1/tokens/board", {"chain": 143, "sort": sort, "limit": limit})
    elif cid == 4663:
        d = c.api("/v1/rh/tokens", {"sort": sort, "limit": limit, "includeUnlisted": unlisted})
    elif cid == 5042 and sort == "hot":
        # Ask for the full 50: the API screens after it cuts its slate, so a small limit can come back short or empty.
        d, window = c.api("/v1/arc/trending", {"limit": 50}), "2h"
    elif cid == 5042 and sort == "new":
        d, window = c.api("/v1/arc/graduated", {"hours": 48, "limit": max(limit, 100)}), "launched in the last 48h"
    elif cid == 5042:
        d = c.api("/v1/arc/tokens", {"sort": sort, "limit": limit, "includeUnlisted": unlisted})
    elif cid == "solana":
        d = c.api("/v1/chains/solana/tokens", {"sort": sort, "limit": limit})
        if sort == "new":
            window = "first seen in the last 24h"
    else:
        d = c.api(f"/v1/chains/{c.CHAINS[cid]['key']}/tokens", {"sort": sort, "limit": limit})
    d = c.ok(d, "token board")
    now = time.time()
    rows = [row(i, t, now) for i, t in enumerate((d.get("tokens") or [])[:limit])]
    res = {"chain": c.chain_name(cid), "sort": sort, "window": window, "rows": len(rows), "tokens": rows}
    scr = d.get("screened")
    if isinstance(scr, dict):
        keep = {k: v for k, v in scr.items() if k not in ("rule", "measured") and v not in (0, None)}
        if "volumeUsd" in keep:
            keep["volumeUsd"] = round(keep["volumeUsd"])
        res["screenedOut"] = {**keep, "rule": scr.get("rule")} if scr.get("rule") else keep
    if cid == 143:
        res["note"] = "Monad's board has price, change and volume only: no trade counts, no fresh launches."
    elif cid not in (4663, 5042, "solana"):
        res["note"] = "No curated list on this chain: symbols are read from the contract. Check the address before trusting a symbol."
    if not rows:
        res["note"] = ("No token passed the screen in this window. screenedOut counts why each was dropped "
                       "(not_routable = Chord cannot trade it yet). Say there is nothing to show; do not invent tokens.")
    if d.get("updatedAt"):
        res["updatedAt"] = utc(d["updatedAt"])
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
