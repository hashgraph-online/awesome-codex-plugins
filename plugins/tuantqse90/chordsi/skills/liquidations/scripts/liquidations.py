#!/usr/bin/env python3
"""Liquidations (ChordSI): Monad lending positions closest to liquidation, dust and bad debt set apart.
usage: liquidations.py [monad] [--protocol aave|morpho|euler|all] [--min-debt USD] [--max-hf X] [--account 0x...]
                       [--limit N] [--names]"""
import datetime as dt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "liquidations"


USAGE = ("usage: liquidations.py [monad] [--protocol aave|morpho|euler|all] [--min-debt USD] [--max-hf X] [--account 0x...] "
         "[--limit N] [--names]   (Monad only: Aave V3, Morpho, Euler V2)")
PROTOCOLS = {"aave": "aave-v3", "aave-v3": "aave-v3", "aavev3": "aave-v3", "morpho": "morpho", "morpho-blue": "morpho",
             "euler": "euler-v2", "euler-v2": "euler-v2", "eulerv2": "euler-v2"}
NAMES = {"aave-v3": "Aave V3", "morpho": "Morpho", "euler-v2": "Euler V2"}
EXPLORER = "https://monadscan.com"
SERVER_CAP = 200  # the API returns at most this many rows, lowest health factor first
STALE_S = 3600  # the indexer re-reads live positions every few seconds; a row older than this was not re-read


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def r0(v):
    return round(v) if isinstance(v, (int, float)) else None


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def state_of(p):
    hf, coll = p.get("hf") or 0, p.get("collatUsd") or 0
    if coll <= 0 or hf <= 0:
        return "bad debt"  # no collateral left to seize: nothing to liquidate, the lender carries the loss
    if hf < 1:
        return "liquidatable now"
    if hf < 1.02:
        return "at the edge"
    if hf < 1.05:
        return "close"
    return "watch"


def read_ts(p):
    raw = str(p.get("updatedAt") or "")
    try:
        return float(raw)
    except ValueError:
        return None


def market_names():
    """Morpho market id / Euler vault to the token borrowed there, from the yield board (one more call). Partial: the board
    lists only markets with a rate and over $5k supplied."""
    d = c.api("/v1/defi/opportunities")
    if not isinstance(d, dict) or "__http_error__" in d:
        return {}
    return {(i.get("address") or "").lower(): i.get("symbol") for i in d.get("instruments") or [] if i.get("kind") == "lend" and i.get("protocol") != "aave-v3"}


def main(argv):
    pos, opt = c.args_of(argv, flags=("names",))
    if len(pos) > 1:
        c.die(USAGE)
    if pos and c.chain_id(pos[0], allow_solana=True) != 143:
        c.die("The liquidation feed covers Monad only (Aave V3, Morpho, Euler V2).")
    proto_q = str(opt.get("protocol", "all")).lower()
    if proto_q != "all" and proto_q not in PROTOCOLS:
        c.die("--protocol must be aave, morpho, euler or all")
    protocol = None if proto_q == "all" else PROTOCOLS[proto_q]
    try:
        min_debt = float(opt.get("min-debt", 1000))
        max_hf = float(opt.get("max-hf", 1.1))
        limit = int(opt.get("limit", 15))
    except ValueError:
        c.die("--min-debt and --max-hf must be numbers, --limit a whole number")
    if min_debt < 0:
        c.die("--min-debt cannot be negative")
    if not 0.5 <= max_hf <= 2:
        c.die("--max-hf must be between 0.5 and 2")
    if not 1 <= limit <= 200:
        c.die("--limit must be between 1 and 200")
    account = c.wallet(opt["account"]).lower() if opt.get("account") else None

    d = c.ok(c.api("/v1/liquidations", {"maxHf": max_hf, "minDebt": min_debt, "protocol": protocol}), "liquidation feed")
    rows = d.get("positions") or []
    cut = len(rows) >= SERVER_CAP
    if account:
        rows = [p for p in rows if (p.get("account") or "").lower() == account]
    names = market_names() if opt.get("names") else {}
    now = time.time()
    stale = [p for p in rows if read_ts(p) is None or now - read_ts(p) > STALE_S]
    rows = [p for p in rows if p not in stale]

    groups = {"liquidatable now": [], "at the edge": [], "close": [], "watch": [], "bad debt": []}
    for p in rows:
        groups[state_of(p)].append(p)
    live = [p for p in rows if state_of(p) != "bad debt"]
    live.sort(key=lambda p: (p.get("hf") or 0, -(p.get("debtUsd") or 0)))

    def row(p):
        m = p.get("market") or None
        return clean({
            "protocol": NAMES.get(p.get("protocol"), p.get("protocol")), "account": p.get("account"),
            "market": m, "borrowed": names.get((m or "").lower()) if m else None,
            "healthFactor": round(p["hf"], 4) if isinstance(p.get("hf"), (int, float)) else None,
            "debtUsd": r0(p.get("debtUsd")), "collateralUsd": r0(p.get("collatUsd")),
            "cushionUsd": r0((p.get("collatUsd") or 0) - (p.get("debtUsd") or 0)), "state": state_of(p),
            "readAt": utc(read_ts(p)),
            "link": f"{EXPLORER}/address/{p.get('account')}" if p.get("account") else None,
        })

    ages = [now - read_ts(p) for p in rows]
    by_proto = {}
    for p in live:
        b = by_proto.setdefault(NAMES.get(p.get("protocol"), p.get("protocol")), {"positions": 0, "debtUsd": 0.0, "liquidatableNow": 0, "atTheEdge": 0})
        b["positions"] += 1
        b["debtUsd"] += p.get("debtUsd") or 0
        b["liquidatableNow"] += state_of(p) == "liquidatable now"
        b["atTheEdge"] += state_of(p) == "at the edge"
    notes = [
        "healthFactor = collateral the lender counts (after its loan-to-value limit) over debt. Under 1 the position can be "
        "liquidated; Aave's figure covers the whole account, Morpho and Euler one market each.",
        "A health factor just above 1 is common for leveraged loops of assets that move together (staked ETH against ETH, "
        "one stablecoin against another): such a position fails on a depeg, not on a normal price move. The feed does not "
        "name the collateral, so do not call a position about to be liquidated from its health factor alone.",
        "bad debt = debt with no collateral left: nothing to liquidate, the lender carries the loss.",
    ]
    if cut:
        notes.append(f"The API returns at most {SERVER_CAP} positions, lowest health factor first: there are more above the last one shown. "
                     "Raise --min-debt or lower --max-hf to see the whole slice.")
    if stale:
        notes.append(f"{len(stale)} position(s) not re-read for over an hour are set apart in notReadRecently and left out of the counts: "
                     "most likely a market the account closed while it still borrows elsewhere. Do not quote them as live.")
    if opt.get("names"):
        notes.append("borrowed = the token borrowed in that Morpho market or Euler vault, where Chord's yield board lists it; Aave positions span the whole account.")
    summary = [clean({"protocol": NAMES.get(s.get("protocol"), s.get("protocol")), "borrowers": s.get("borrowers"),
                      "totalDebtUsd": r0(s.get("totalDebtUsd")), "underHf1_1": s.get("near"), "underHf1": s.get("under")})
               for s in d.get("summary") or []]
    res = {
        "chain": "Monad",
        "filters": clean({"protocol": NAMES.get(protocol) if protocol else "all", "minDebtUsd": int(min_debt) if min_debt.is_integer() else min_debt,
                          "maxHealthFactor": max_hf, "account": account}),
        "counts": clean({"positions": len(rows), "liquidatableNow": len(groups["liquidatable now"]), "atTheEdge": len(groups["at the edge"]),
                         "close": len(groups["close"]), "watch": len(groups["watch"]), "badDebt": len(groups["bad debt"]),
                         "debtUsd": r0(sum(p.get("debtUsd") or 0 for p in live)),
                         "debtLiquidatableNowUsd": r0(sum(p.get("debtUsd") or 0 for p in groups["liquidatable now"])),
                         "cutAtServerLimit": cut or None}),
        "byProtocol": [{"protocol": k, "positions": v["positions"], "debtUsd": r0(v["debtUsd"]), "liquidatableNow": v["liquidatableNow"],
                        "atTheEdge": v["atTheEdge"]} for k, v in sorted(by_proto.items(), key=lambda kv: -kv[1]["debtUsd"])],
        "closest": [row(p) for p in live[:limit]],
        "badDebt": [row(p) for p in sorted(groups["bad debt"], key=lambda p: -(p.get("debtUsd") or 0))[:5]],
        "notReadRecently": [{**row(p), "hoursSinceRead": round((now - read_ts(p)) / 3600, 1) if read_ts(p) else None} for p in stale] or None,
        "allBorrowers": {"note": "every borrower Chord tracks, dust included (counts for health factor under 1.1 and under 1)", "byProtocol": summary},
        "freshness": clean({"oldestReadSecondsAgo": r0(max(ages)) if ages else None, "source": d.get("source"), "updatedAt": utc(d.get("updatedAt"))}),
        "states": {"liquidatable now": "under 1.00", "at the edge": "1.00 to 1.02", "close": "1.02 to 1.05", "watch": f"1.05 to {max_hf:g}"},
        "notes": notes,
    }
    if not rows:
        res["note"] = "No position matches. Say so; a lower --min-debt or a higher --max-hf widens the list."
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
