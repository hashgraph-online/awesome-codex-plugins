#!/usr/bin/env python3
"""Monad Memes (ChordSI): the nad.fun board on Monad. Read only: it never buys or sells (that is the swap skill).

usage:
  monad_memes.py board [--view trending|top|active|new|movers] [--curve | --graduated] [--limit 15]
  monad_memes.py token ADDRESS [--trades 10]

  trending  the biggest nad.fun memes (top 48 by market cap) ordered by lifetime volume   (default)
  top       by market cap                active  by the latest trade (trading right now)
  new       brand-new nad.fun launches   movers  Monad tokens moving on Chord's own tape in the last hour
  --curve   only tokens still on the bonding curve     --graduated  only tokens that graduated to a DEX pool
"""
import collections
import datetime as dt
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "monad-memes"
USAGE = ("usage: monad_memes.py board [--view trending|top|active|new|movers] [--curve|--graduated] [--limit 15]   |   "
         "monad_memes.py token ADDRESS [--trades 10]")
VIEWS = ("trending", "top", "active", "new", "movers")
calls = 0


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    return dt.datetime.fromtimestamp(ts / 1000 if ts > 1e12 else ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def age(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    h = (time.time() - ts) / 3600
    return f"{h * 60:.0f} min" if h < 1 else (f"{h:.1f} h" if h < 48 else f"{h / 24:.0f} days")


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else None


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def pct(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def clean(s):
    """API text in plain punctuation (no em or en dashes)."""
    em, en = chr(0x2014), chr(0x2013)
    return s.replace(f" {em} ", ": ").replace(em, ", ").replace(en, " to ") if isinstance(s, str) else s


def call(path, params=None, required=True, what="nad.fun board"):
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


def row(t):
    """One nad.fun feed row → the figures a person reads."""
    q = t.get("safety") or {}
    return {"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "priceUsd": sig(t.get("priceUsd")),
            "marketCapUsd": usd(t.get("mcapUsd")), "change24hPct": pct(t.get("change24h")), "holders": t.get("holders"),
            "lifetimeVolumeUsd": usd(t.get("volumeUsd")),
            "curve": "graduated" if t.get("isGraduated") else (f"{t['bondingProgress']:.1f}% sold" if isinstance(t.get("bondingProgress"), (int, float)) else None),
            "created": utc(t.get("createdAt")), "age": age(t.get("createdAt")),
            "quickSafety": f"{q.get('level')} ({q.get('score')})" if q else None}


def board(view, only, limit):
    notes = []
    if view == "movers":
        d = call("/v1/markets/trending", {"limit": 50})
        rows = [t for t in d.get("tokens") or [] if t.get("chain") == 143]
        out = [{"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "priceUsd": sig(t.get("priceUsd")),
                "change1hPct": pct(t.get("chg1h")), "change6hPct": pct(t.get("chg6h")), "change24hPct": pct(t.get("chg24h")),
                "volume1hUsd": usd(t.get("vol1h")), "volume24hUsd": usd(t.get("vol24h")), "trades1h": t.get("txns1h"), "makers1h": t.get("makers1h"),
                "buyShare": t.get("buyRatio"), "liquidityUsd": usd(t.get("liquidityUsd"))} for t in rows[:limit]]
        if d.get("stale"):
            notes.append("This list is older than usual: Chord could not refresh it just now.")
        notes.append("movers = Monad tokens (memes and others) ranked by Chord's own trade tape over the last hour; volumes are real 1h and 24h figures.")
        if not out:
            notes.append("No Monad token is among Chord's top movers across chains right now.")
        return {"view": view, "tokens": out, "notes": notes}
    if view == "trending":
        d = call("/v1/meme/trending")
        rows = d.get("tokens") or []
        notes.append("trending = the biggest nad.fun memes by market cap, ordered by lifetime volume. lifetimeVolumeUsd is nad.fun's "
                     "cumulative volume at today's MON price, not a 24h figure. For what is moving in the last hour: --view movers.")
    elif view == "new":
        d = call("/v1/snipe/new", {"source": "nadfun_bc"})
        rows = d.get("tokens") or []
        notes.append("new = the newest nad.fun launches, still on the bonding curve. Most launches never graduate; quickSafety reads only holders, depth and age.")
    else:
        sort = "market_cap" if view == "top" else "latest_trade"
        # limit 60 = the page Chord's own web grid reads, kept warm on the server (an uncached page can come back empty
        # while nad.fun rate-limits Chord); a filter merges three cached pages server-side whatever the limit.
        params = {"sort": sort, "limit": 96 if only else 60}
        if only:
            params["filter"] = "bc" if only == "curve" else "graduated"
        d = call("/v1/meme/tokens", params)
        rows = d.get("tokens") or []
    if not rows and view != "new":
        c.die("nad.fun did not answer through Chord just now (an empty board is not a real answer). Try again in a minute.", 1)
    if only == "curve":
        rows = [t for t in rows if not t.get("isGraduated")]
    elif only == "graduated":
        rows = [t for t in rows if t.get("isGraduated")]
    if not rows:
        notes.append(f"No token in the {view} view matches --{only}." + (" The trending view is the market-cap head, all graduated: try --view active --curve." if only == "curve" else ""))
    out = [row(t) for t in rows[:limit]]
    if view == "new":
        for o, t in zip(out, rows[:limit]):
            o["socials"] = bool(t.get("hasSocials"))
    notes.append("quickSafety is a glance from feed figures; run this script's token mode for the full check of one token.")
    return {"view": view, "filter": only or "all", "tokens": out, "notes": notes}


def token(addr, ntrades):
    d = c.api(f"/v1/meme/token/{addr}")
    if isinstance(d, dict) and d.get("__http_error__") == 404:
        c.die(f"{addr} is not a nad.fun token. For any other Monad token use token-stats or token-check.", 2)
    t = c.ok(d, "nad.fun token").get("token") or {}
    global calls
    calls += 1
    safety = call(f"/v1/meme/token/{addr}/safety", required=False, what="safety")
    trades = call(f"/v1/meme/token/{addr}/trades", required=False, what="trades")
    notes = []
    known = (t.get("priceUsd") or 0) > 0 or (t.get("holders") or 0) > 0
    if not known:
        notes.append("nad.fun's market figures for this token were not in Chord's cache: price, market cap, holders and curve progress are "
                     "unknown here, not zero. The safety checks on holders and depth read them as zero: weigh the Sellable check and the trades instead.")
    mcap, ath = t.get("mcapUsd"), t.get("athUsd")
    out = {
        "chain": "Monad", "address": t.get("address"), "symbol": t.get("symbol"), "name": t.get("name"),
        "description": (clean(t.get("description")) or "")[:280] or None,
        "creator": t.get("creator"), "created": utc(t.get("createdAt")), "age": age(t.get("createdAt")),
        "market": {"priceUsd": sig(t.get("priceUsd")) if known else None, "marketCapUsd": usd(mcap) if known else None,
                   "athMarketCapUsd": usd(ath) if known and ath else None,
                   "fromAthPct": pct((mcap / ath - 1) * 100) if known and mcap and ath else None,
                   "change24hPct": pct(t.get("change24h")) if known else None, "holders": t.get("holders") if known else None,
                   "lifetimeVolumeUsd": usd(t.get("volumeUsd")) if known else None},
        "curve": {"graduated": bool(t.get("isGraduated")),
                  "progressPct": pct(t.get("bondingProgress")) if known or t.get("isGraduated") else None,
                  "stage": "graduated: trades in a DEX pool" if t.get("isGraduated") else "on the nad.fun bonding curve: buys and sells go through the curve until it sells out"},
        "socials": {k: t.get(k) for k in ("twitter", "telegram", "website") if t.get(k)},
    }
    if safety and safety.get("checks"):
        out["safety"] = {"score": safety.get("score"), "level": safety.get("level"),
                         # the Depth check's volume is nad.fun's lifetime volume, labelled "24h" by the api: say what it is
                         "checks": [{"check": x.get("label"), "status": x.get("status"),
                                     "detail": clean(x.get("detail")).replace("24h vol", "lifetime vol") if isinstance(x.get("detail"), str) else x.get("detail")}
                                    for x in safety["checks"]],
                         "walletsThatSold": safety.get("sellers"), "recentBuys": safety.get("buys"), "recentSells": safety.get("sells")}
    else:
        out["safety"] = {"level": "unknown", "why": "the safety read failed this time; do not treat it as a pass"}
    rows = (trades or {}).get("trades") or []
    if rows:
        buys = [r for r in rows if r.get("side") == "buy"]
        sells = [r for r in rows if r.get("side") == "sell"]
        ts = [r.get("ts") for r in rows if r.get("ts")]
        per = collections.defaultdict(float)
        for r in rows:
            per[r.get("wallet")] += r.get("usd") or 0
        shape = lambda r: {"side": r.get("side"), "usd": round(r.get("usd") or 0, 2), "tokens": sig(r.get("tokenAmt")), "wallet": r.get("wallet"),
                           "at": utc(r.get("ts")), "tx": r.get("tx")}
        out["trades"] = {
            "source": (trades or {}).get("source"), "shown": len(rows), "from": utc(min(ts)) if ts else None, "to": utc(max(ts)) if ts else None,
            "buys": len(buys), "sells": len(sells), "buyUsd": round(sum(r.get("usd") or 0 for r in buys), 2),
            "sellUsd": round(sum(r.get("usd") or 0 for r in sells), 2), "wallets": len(per),
            "largest": [shape(r) for r in sorted(rows, key=lambda r: -(r.get("usd") or 0))[:3]],
            "recent": [shape(r) for r in rows[:ntrades]],
        }
        if len(per) and max(per.values()) > 0.5 * sum(per.values()) and len(rows) >= 5:
            w = max(per, key=per.get)
            notes.append(f"One wallet ({w}) made more than half of the recent dollar volume.")
    else:
        out["trades"] = {"shown": 0, "note": "no recent trades came back" + ("" if trades else " (the trade read failed this time)")}
    notes.append("To buy or sell: the swap skill on chain monad with this address. For a contract check (owner powers, taxes, a test sell): token-check.")
    out["notes"] = notes
    return out


def main(argv):
    pos, opt = c.args_of(argv, flags=("curve", "graduated"))
    if not pos or pos[0] not in ("board", "token"):
        c.die(USAGE)
    if pos[0] == "board":
        if len(pos) != 1:
            c.die(USAGE)
        view = str(opt.get("view", "trending")).lower()
        if view not in VIEWS:
            c.die(f"--view must be one of {', '.join(VIEWS)}")
        if opt.get("curve") and opt.get("graduated"):
            c.die("pass --curve or --graduated, not both")
        only = "curve" if opt.get("curve") else ("graduated" if opt.get("graduated") else None)
        if only and view == "movers":
            c.die("--curve / --graduated apply to the nad.fun views (trending, top, active, new), not movers")
        try:
            limit = int(opt.get("limit", 15))
        except ValueError:
            c.die("--limit must be a whole number")
        if not 1 <= limit <= 48:
            c.die("--limit must be between 1 and 48")
        res = board(view, only, limit)
    else:
        if len(pos) != 2 or not c.ADDR_RE.match(pos[1].strip()):
            c.die("usage: monad_memes.py token ADDRESS [--trades 10]. Pass the token's full 0x address on Monad: meme tickers are copied "
                  "all the time, so a symbol is not enough. The board lists every token with its address.")
        try:
            n = int(opt.get("trades", 10))
        except ValueError:
            c.die("--trades must be a whole number")
        if not 0 <= n <= 40:
            c.die("--trades must be between 0 and 40")
        res = token(pos[1].strip(), n)
    res["at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    res["billableCalls"] = calls
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
