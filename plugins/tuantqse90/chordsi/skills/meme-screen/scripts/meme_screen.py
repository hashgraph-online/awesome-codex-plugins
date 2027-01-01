#!/usr/bin/env python3
"""Solana Meme Screen (ChordSI): the Solana 24h board with volume bots and impostors taken out, or one token's wallets.
usage: meme_screen.py [--sort volume|change|new|trades] [--limit N] [--min-liquidity USD]
       meme_screen.py MINT [--hours N] [--limit N]"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "meme-screen"


USAGE = ("usage: meme_screen.py [--sort volume|change|new|trades] [--limit N] [--min-liquidity USD] [--launchpad]\n"
         "       meme_screen.py MINT [--hours N] [--limit N]")
# The quote side of nearly every Solana swap: wrapped SOL, USDC, USDT. Not memes, so left off the screen's rows.
QUOTE_MINTS = {"So11111111111111111111111111111111111111112", "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
               "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"}
BOARD_MAX = 200
# Launchpad venues (Chord's Solana venue ids): a token whose main pool is here was launched as a meme.
LAUNCHPADS = {"pumpfun": "pump.fun curve", "pumpswap": "PumpSwap", "meteora_dbc": "Meteora DBC", "raydium_launchlab": "Raydium LaunchLab"}


def utc(ts):
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else v


def soft(path, params=None):
    """c.api without the retry, where a 5xx comes back as {"__soft__": detail} instead of ending the run."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf):
            return c.api(path, params, retries=0)
    except SystemExit as e:
        text = buf.getvalue()
        if e.code != 1:
            sys.stderr.write(text)
            raise
        try:
            return {"__soft__": json.loads(text)}
        except ValueError:
            return {"__soft__": {"error": "API_UNAVAILABLE"}}


def reasons_of(rule):
    """The board's rule text ("volume bot = ...; impostor = ...") as {reason: definition}."""
    out = {}
    for part in (rule or "").split("; "):
        k, sep, v = part.partition(" = ")
        if sep:
            out[k.strip()] = v.strip()
    return out


def board(opt):
    sort = str(opt.get("sort", "volume")).lower()
    if sort not in ("volume", "change", "new", "trades"):
        c.die("--sort must be volume, change, new or trades")
    try:
        limit = int(opt.get("limit", 15))
        min_liq = float(opt.get("min-liquidity", 0))
    except ValueError:
        c.die("--limit must be a whole number and --min-liquidity a number of dollars")
    if not 1 <= limit <= 100:
        c.die("--limit must be between 1 and 100")
    # One call at the maximum size: the clean rows of the whole ranking come back, so the filtered share can be measured.
    d = c.ok(c.api("/v1/chains/solana/tokens", {"sort": sort, "limit": BOARD_MAX}), "Solana board")
    all_rows = d.get("tokens") or []
    now = time.time()
    rows = []
    for t in all_rows:
        if t.get("token") in QUOTE_MINTS or (t.get("liquidityUsd") or 0) < min_liq:
            continue
        if opt.get("launchpad") and t.get("dex") not in LAUNCHPADS:
            continue
        vol = t.get("volume24hUsd") or 0
        ow = t.get("oneWayPct")
        r = {
            "rank": len(rows) + 1, "symbol": t.get("symbol"), "name": t.get("name"), "mint": t.get("token"),
            "priceUsd": sig(t.get("priceUsd")),
            "change24hPct": round(t["change24hPct"], 1) if isinstance(t.get("change24hPct"), (int, float)) else None,
            "volume24hUsd": round(vol), "oneWayPct": ow,
            "buyVolumePct": round(t["buyVolume24hUsd"] / vol * 100, 1) if vol and isinstance(t.get("buyVolume24hUsd"), (int, float)) else None,
            "trades24h": t.get("trades24h"), "buys24h": t.get("buys24h"),
            "liquidityUsd": round(t["liquidityUsd"]) if isinstance(t.get("liquidityUsd"), (int, float)) else None,
            "marketCapUsd": round(t["marketCapUsd"]) if isinstance(t.get("marketCapUsd"), (int, float)) else None,
            "ageHours": round((now - t["firstSeen"]) / 3600, 1) if isinstance(t.get("firstSeen"), (int, float)) else None,
            "mainVenue": t.get("dex"),
            "launchpad": LAUNCHPADS.get(t.get("dex")),
        }
        if isinstance(ow, (int, float)) and ow < 10:
            r["keptBecause"] = "deep SOL or stablecoin liquidity: the volume-bot rule spares tokens with $250k+ of it"
        rows.append({k: v for k, v in r.items() if v is not None})
    scr = d.get("screened") or {}
    out_vol = scr.get("volumeUsd") or 0
    clean_vol = sum(t.get("volume24hUsd") or 0 for t in all_rows)
    defs = reasons_of(scr.get("rule"))
    filtered = {
        "tokens": scr.get("tokens"),
        "volumeUsd": round(out_vol),
        "byReason": [{"reason": k, "tokens": n, "rule": defs.get(k)} for k, n in sorted((scr.get("byReason") or {}).items(), key=lambda x: -x[1]) if n],
        "measured": scr.get("measured"),
    }
    if sort == "volume" and len(all_rows) < BOARD_MAX and out_vol + clean_vol > 0:
        filtered["shareOfBoardVolumePct"] = round(out_vol / (out_vol + clean_vol) * 100, 1)
    if scr.get("measured") is False:
        filtered["warning"] = "The volume screen did not run for this board (wallet rollup behind): bots may be on it. Say so."
    window = {"volume": "the 600 most traded tokens of the last 24h", "trades": "the 300 tokens with the most trades in 24h",
              "change": "24h price change, among the 600 most traded tokens with $5,000+ of volume",
              "new": "first seen in the last 24h, newest first, among the 600 most traded tokens with $5,000+ of volume"}[sort]
    c.out({
        "chain": "Solana", "sort": sort, "ranking": window, "shown": len(rows[:limit]), "cleanTokensMatching": len(rows),
        "tokens": rows[:limit],
        "filteredOut": filtered,
        "notes": ["oneWayPct = share of the 24h dollar volume from wallets that went one way (bought or sold, not both). "
                  "Under 10% means the same wallets trading back and forth.",
                  "SOL, USDC and USDT are left off the rows: they are the quote side of almost every swap.",
                  ("--launchpad: only tokens whose main pool is a launchpad (pump.fun curve, PumpSwap, Meteora DBC, Raydium LaunchLab)."
                   if opt.get("launchpad") else "The board also holds tokenized stocks, wrapped coins and stablecoins. --launchpad keeps launchpad tokens only."),
                  "Chord's screen lists only counts per reason, not the names of the tokens it removed."],
        "updatedAt": utc(d["updatedAt"]) if isinstance(d.get("updatedAt"), (int, float)) else None,
    })


def one_token(mint, opt):
    try:
        hours = int(opt.get("hours", 24))
        limit = int(opt.get("limit", 10))
    except ValueError:
        c.die("--hours and --limit must be whole numbers")
    if not 1 <= hours <= 48:
        c.die("--hours must be between 1 and 48")
    if not 1 <= limit <= 100:
        c.die("--limit must be between 1 and 100")
    s = c.ok(c.api("/v1/chains/solana/search", {"q": mint}), "Solana search")
    hit = next((t for t in s.get("tokens") or [] if t.get("token") == mint), None)
    res = {"chain": "Solana", "mint": mint}
    if hit:
        # Name and screen verdict only: the search answer's price and volume can lag the tape.
        res.update({"symbol": hit.get("symbol"), "name": hit.get("name"),
                    "boardScreen": hit.get("screen") or "passes",
                    "boardScreenMeaning": "passes = Chord's 24h board keeps it" if not hit.get("screen") else f"Chord's 24h board removes it as: {hit.get('screen')}"})
    else:
        res["boardScreen"] = "not seen"
        res["boardScreenMeaning"] = "Chord's Solana tape has not seen this mint trade on the venues it reads (or the mint is mistyped; case matters)."
        c.out(res)
        return
    t = soft(f"/v1/chains/solana/token/{mint}/traders", {"limit": 100, "hours": hours})
    if "__soft__" in t:
        res["wallets"] = {"error": "not ready", "message": "The wallet read for this token is still being built. Run again in a minute, or with fewer --hours."}
        c.out(res)
        return
    t = c.ok(t, "traders")
    if isinstance(t.get("priceUsd"), (int, float)):
        res["priceUsd"] = sig(t["priceUsd"])
    tr = t.get("traders") or []
    vols = [((w.get("boughtUsd") or 0), (w.get("soldUsd") or 0)) for w in tr]
    total = sum(b + s_ for b, s_ in vols)
    one_way = [i for i, (b, s_) in enumerate(vols) if min(b, s_) < 0.5 * max(b, s_)]
    by_vol = sorted(range(len(tr)), key=lambda i: -(vols[i][0] + vols[i][1]))
    share = lambda idx: round(sum(vols[i][0] + vols[i][1] for i in idx) / total * 100, 1) if total else None  # noqa: E731
    res["window"] = f"{t.get('windowHours') or hours} whole UTC hours since {utc(t['since'])}" if isinstance(t.get("since"), (int, float)) else f"{hours}h"
    res["wallets"] = {
        "read": len(tr),
        "volumeUsd": round(total),
        "oneWayVolumePct": share(one_way),
        "top1VolumePct": share(by_vol[:1]),
        "top5VolumePct": share(by_vol[:5]),
        "roundTripWallets": len(tr) - len(one_way),
        "netBuyers": sum(1 for w in tr if (w.get("netUsd") or 0) > 0),
        "netSellers": sum(1 for w in tr if (w.get("netUsd") or 0) < 0),
        "walletsOver300Trades": sum(1 for w in tr if (w.get("trades") or 0) > 300),
    }
    res["topWallets"] = [{
        "wallet": w.get("wallet"), "boughtUsd": round(w.get("boughtUsd") or 0), "soldUsd": round(w.get("soldUsd") or 0),
        "trades": w.get("trades"), "oneWay": i in one_way,
        "realizedPnlUsd": round(w["realizedPnlUsd"]) if isinstance(w.get("realizedPnlUsd"), (int, float)) else None,
        "heldValueUsd": round(w["heldValueUsd"]) if isinstance(w.get("heldValueUsd"), (int, float)) else None,
        "lastTrade": utc(w["lastTrade"]) if isinstance(w.get("lastTrade"), (int, float)) else None,
    } for i, w in ((i, tr[i]) for i in by_vol[:limit])]
    res["notes"] = ["Measured on the (up to) 100 wallets with the most volume in the window: the tail is not read.",
                    "oneWay = the wallet's smaller side is under half its larger side, the same test as the board's volume-bot rule. "
                    "oneWayVolumePct under 10 means most of the volume is wallets trading back and forth.",
                    "Over 300 trades in the window is the pace of a bot, not a person."]
    c.out(res)


def main(argv):
    pos, opt = c.args_of(argv, flags=("launchpad",))
    if len(pos) > 1:
        c.die(USAGE)
    if pos:
        mint = pos[0].strip()
        if not c.SOL_RE.match(mint):
            c.die("Pass the Solana mint address exactly as written (case matters), or no argument for the board.")
        one_token(mint, opt)
    else:
        board(opt)


if __name__ == "__main__":
    main(sys.argv[1:])
