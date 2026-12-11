#!/usr/bin/env python3
"""Stablecoin FX (ChordSI): Circle StableFX on Arc: euro, peso and other stablecoin rates against USDC from settled
trades: last, VWAP, volume, the spread of fills, and the latest fills.
usage: stablecoin_fx.py [PAIR] [--hours H] [--fills N] [--wallet 0x...]"""
import datetime as dt
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "stablecoin-fx"


USAGE = "usage: stablecoin_fx.py [PAIR] [--hours H] [--fills N] [--wallet 0x...]   (PAIR: EURC, EURC/USDC, USDC/EURC, MXNB ...; Arc only)"
EXPLORER = "https://explorer.arc.io"
FETCH = 200  # fills read for the spread figures (the API's most per call)


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def r0(v):
    return round(v) if isinstance(v, (int, float)) else None


def rate(v):
    return float(f"{v:.6g}") if isinstance(v, (int, float)) else None


def inv(v):
    return rate(1 / v) if isinstance(v, (int, float)) and v > 0 else None


def bps(a, b):
    return round((a / b - 1) * 10_000, 1) if isinstance(a, (int, float)) and isinstance(b, (int, float)) and b > 0 else None


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def pair_of(raw):
    """EURC, eurc/usdc, USDC-EURC, 'eurc usdc' to 'EURC/USDC' (the API names a pair as OTHER/USDC)."""
    parts = [p for p in re.split(r"[/\-\s_,]+", raw.strip().upper()) if p]
    others = [p for p in parts if p != "USDC"]
    if len(others) != 1 or len(parts) > 2 or not re.match(r"^[A-Z0-9]{2,12}$", others[0]):
        c.die(f"'{raw}' is not a pair. Pass the other currency (EURC, MXNB) or a pair like EURC/USDC; every StableFX pair is against USDC.")
    return f"{others[0]}/USDC", others[0]


def odd(t, med):
    """A fill whose rate sits more than 10% from the pair's median: the API mis-prices some settlements that pay out in
    three legs (a small leg to a third address is taken as one side)."""
    r = t.get("rate")
    return isinstance(r, (int, float)) and isinstance(med, (int, float)) and med > 0 and abs(r / med - 1) > 0.10


def fill_row(t, base, med=None):
    got = t.get("takerReceived") or {}
    paid = t.get("makerReceived") or {}
    rec, st = t.get("recordedTs"), t.get("settledTs")
    return clean({
        "time": utc(st), "pair": t.get("pair"), "rate": rate(t.get("rate")), "usd": round(t["usd"], 2) if isinstance(t.get("usd"), (int, float)) else None,
        "takerBought": f"{got.get('amount'):,.2f} {got.get('symbol')}" if isinstance(got.get("amount"), (int, float)) else None,
        "takerPaid": f"{paid.get('amount'):,.2f} {paid.get('symbol')}" if isinstance(paid.get("amount"), (int, float)) else None,
        "side": (f"taker bought {base}" if got.get("symbol") == base else f"taker sold {base}") if base and got.get("symbol") else None,
        "taker": t.get("taker"), "maker": t.get("maker"),
        "settleMinutes": round((st - rec) / 60_000, 1) if isinstance(rec, (int, float)) and isinstance(st, (int, float)) and st >= rec else None,
        "tx": f"{EXPLORER}/tx/{t['settledTx']}" if t.get("settledTx") else None,
        "rateSuspect": True if odd(t, med) else None,
    })


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) > 1:
        c.die(USAGE)
    if opt.get("chain") and c.chain_id(opt["chain"], allow_solana=True) != 5042:
        c.die("StableFX settles on Arc only.")
    pair, base = pair_of(pos[0]) if pos else (None, None)
    try:
        hours = float(opt.get("hours", 24))
        nfills = int(opt.get("fills", 10))
    except ValueError:
        c.die("--hours must be a number, --fills a whole number")
    if not 1 <= hours <= 2160:
        c.die("--hours must be between 1 and 2160 (90 days)")
    if not 0 <= nfills <= 50:
        c.die("--fills must be between 0 and 50")
    hours = int(hours) if hours.is_integer() else hours
    wallet = c.wallet(opt["wallet"]).lower() if opt.get("wallet") else None

    s = c.ok(c.api("/v1/arc/fx", {"hours": hours}), "StableFX summary")
    pairs = [p for p in s.get("pairs") or [] if not pair or p.get("pair") == pair]
    fills = []
    if nfills or pairs:
        t = c.ok(c.api("/v1/arc/fx/trades", {"pair": pair, "wallet": wallet, "hours": hours, "limit": FETCH}), "StableFX trades")
        fills = t.get("trades") or []

    out_pairs, medians = [], {}
    for p in pairs:
        b = (p.get("pair") or "").split("/")[0]
        priced = [f for f in fills if f.get("pair") == p.get("pair") and isinstance(f.get("rate"), (int, float))]
        med = statistics.median([f["rate"] for f in priced]) if priced else None
        medians[p.get("pair")] = med
        mine = [f for f in priced if not odd(f, med)]
        rates = [f["rate"] for f in mine]
        bought = sum(f.get("usd") or 0 for f in mine if (f.get("takerReceived") or {}).get("symbol") == b)
        sold = sum(f.get("usd") or 0 for f in mine if (f.get("takerReceived") or {}).get("symbol") not in (None, b))
        spread = clean({
            "fillsUsed": len(rates), "coversWholeWindow": (len(priced) >= (p.get("trades") or 0)) if not wallet else None,
            "oddFillsLeftOut": (len(priced) - len(mine)) or None,
            "low": rate(min(rates)) if rates else None, "high": rate(max(rates)) if rates else None,
            "median": rate(statistics.median(rates)) if rates else None,
            "highOverLowBps": bps(max(rates), min(rates)) if rates else None,
            "takersBoughtUsd": r0(bought) if rates else None, "takersSoldUsd": r0(sold) if rates else None,
        }) if not wallet else None
        out_pairs.append(clean({
            "pair": p.get("pair"), "quote": f"USDC per 1 {b}",
            "last": rate(p.get("last")), "lastInverse": f"{inv(p.get('last'))} {b} per 1 USDC" if inv(p.get("last")) else None,
            "vwap": rate(p.get("vwap")), "lastVsVwapBps": bps(p.get("last"), p.get("vwap")),
            "trades": p.get("trades"), "volumeUsd": r0(p.get("usd")), "takers": p.get("takers"), "makers": p.get("makers"),
            "lastFill": utc(p.get("lastTs")), "fillSpread": spread,
        }))

    res = {
        "chain": "Arc", "venue": s.get("venue") or "Circle StableFX", "hours": hours,
        "filters": clean({"pair": pair, "wallet": wallet}),
        "pairs": out_pairs,
        "latestFills": [fill_row(f, (f.get("pair") or "").split("/")[0], medians.get(f.get("pair"))) for f in fills[:nfills]],
        "allTime": clean({"trades": s.get("totalTrades"), "volumeUsd": r0(s.get("totalUsd")), "since": utc(s.get("firstTs")),
                          "bookedNotSettled7d": s.get("open")}),
        "notes": [
            "rate = USDC paid per 1 unit of the other currency in a settled trade (EURC/USDC 1.084 = 1 EURC for 1.084 USDC).",
            "StableFX is Circle's permissioned quote desk: quotes are off-chain and only settled trades reach the chain, so these "
            "are traded prices, not a live quote. The API gives no outside reference rate (such as the ECB euro rate): compare with "
            "one only if the person asks, and say where it came from.",
            "lastVsVwapBps = how far the last fill sits from the window's volume-weighted average, in basis points (1 bp = 0.01%). "
            "fillSpread = the range of the newest fills (up to 200) in the window.",
            "A fill's rate is fixed when the trade is booked; time is when it settled and settleMinutes how long that took, "
            "so a large fill can land hours after its price was set.",
        ],
    }
    if any(p.get("fillSpread", {}).get("oddFillsLeftOut") for p in out_pairs) or any(f.get("rateSuspect") for f in res["latestFills"]):
        res["notes"].append("oddFillsLeftOut / rateSuspect: fills whose rate sits more than 10% from the pair's median. Chord's index can "
                            "misprice a settlement paid out in three parts; they are left out of the spread figures. Do not quote their rate.")
    if wallet:
        res["notes"].append("--wallet narrows the fills to trades where the wallet is taker or maker; the pair figures stay market-wide.")
    if not out_pairs:
        res["note"] = (f"No {pair} trade settled on StableFX in the last {hours} hours." if pair else f"No StableFX trade settled in the last {hours} hours.") + \
                      " Say so; a longer --hours (up to 2160) shows older trades."
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
