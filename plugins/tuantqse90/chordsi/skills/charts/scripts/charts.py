#!/usr/bin/env python3
"""Charts (ChordSI): OHLCV candles for any token Chord indexes, with a short summary.
usage: charts.py CHAIN TOKEN [--tf 1h] [--limit 48] [--csv PATH] [--svg PATH]"""
import csv
import datetime as dt
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "charts"


USAGE = ("usage: charts.py CHAIN TOKEN [--tf 1m|5m|15m|1h|4h|1d|1w] [--limit N] [--csv PATH] [--svg PATH]   "
         "(CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)")
TFS = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400, "1w": 604800}
SHOW_MAX = 100  # rows printed; the CSV gets every candle


def utc(ts, fmt="%Y-%m-%d %H:%M"):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime(fmt)


def sig(v, n=6):
    """A price to n significant digits (prices run from 1e-9 to 1e5)."""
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


def fmt_price(p):
    if p == 0:
        return "0"
    if p >= 1000:
        return f"{p:,.0f}"
    if p >= 1:
        return f"{p:,.2f}"
    return f"{p:.{min(max(2, -int(f'{p:e}'.split('e')[1]) + 2), 12)}f}"


def svg(rows, title, subtitle, tf):
    W, H, R, T, PH, GAP, VH = 1000, 560, 20, 64, 330, 20, 90
    hi, lo = max(r["h"] for r in rows), min(r["l"] for r in rows)
    pad = (hi - lo) * 0.06 or hi * 0.01 or 1
    hi, lo = hi + pad, max(lo - pad, 0)
    L = max(70, 14 + 7 * max(len(fmt_price(lo + (hi - lo) * i / 5)) for i in range(6)))
    vmax = max(r["v"] for r in rows) or 1
    step = (W - L - R) / len(rows)
    body = max(1.0, step * 0.62)
    y = lambda p: T + (hi - p) / (hi - lo) * PH  # noqa: E731
    vy0 = T + PH + GAP + VH
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="ui-monospace,Menlo,Consolas,monospace">',
           f'<rect width="{W}" height="{H}" fill="#0C0E0B"/>',
           f'<text x="{L}" y="30" fill="#EAE8F5" font-size="20" font-family="system-ui,sans-serif" font-weight="700">{title}</text>',
           f'<text x="{L}" y="50" fill="#8a9590" font-size="12">{subtitle}</text>']
    for i in range(6):
        p = lo + (hi - lo) * i / 5
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="#1c2522"/>')
        out.append(f'<text x="{L - 8}" y="{y(p) + 4:.1f}" fill="#8a9590" font-size="11" text-anchor="end">{fmt_price(p)}</text>')
    for i, r in enumerate(rows):
        x = L + step * i + step / 2
        col = "#16c784" if r["c"] >= r["o"] else "#ea3943"
        top, bot = y(max(r["o"], r["c"])), y(min(r["o"], r["c"]))
        vh = r["v"] / vmax * VH
        out += [f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y(r["h"]):.1f}" y2="{y(r["l"]):.1f}" stroke="{col}"/>',
                f'<rect x="{x - body / 2:.1f}" y="{top:.1f}" width="{body:.1f}" height="{max(bot - top, 1):.1f}" fill="{col}"/>',
                f'<rect x="{x - body / 2:.1f}" y="{vy0 - vh:.1f}" width="{body:.1f}" height="{vh:.1f}" fill="{col}" opacity="0.45"/>']
    fmt = "%H:%M" if tf in ("1m", "5m", "15m", "1h") else "%b %d"
    for i in range(0, len(rows), max(1, len(rows) // 6)):
        out.append(f'<text x="{L + step * i + step / 2:.1f}" y="{vy0 + 18:.1f}" fill="#8a9590" font-size="11" text-anchor="middle">{utc(rows[i]["t"], fmt)}</text>')
    out.append(f'<text x="{L}" y="{T + PH + GAP - 4}" fill="#5c6863" font-size="10">volume (USD)</text>')
    out.append(f'<text x="{W - R}" y="{H - 10}" fill="#5c6863" font-size="10" text-anchor="end">times UTC, data: Chord (getchord.xyz)</text>')
    out.append("</svg>")
    return "\n".join(out)


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 2:
        c.die(USAGE)
    tf = str(opt.get("tf", "1h")).lower()
    if tf not in TFS:
        c.die(f"--tf must be one of {', '.join(TFS)}")
    try:
        limit = int(opt.get("limit", 48))
    except ValueError:
        c.die("--limit must be a whole number")
    if not 2 <= limit <= 1000:
        c.die("--limit must be between 2 and 1000")
    cid = c.chain_id(pos[0], allow_solana=True)
    q = pos[1].strip()
    if cid == "solana":
        if tf == "1w":
            c.die("Solana candles go up to 1d. Use --tf 1d.")
        addr, symbol = sol_mint(q)
        d = c.ok(c.api(f"/v1/chains/solana/token/{addr}/candles", {"tf": tf, "limit": limit}), "candles")
        rows = [{"t": x["t"], "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x.get("volumeUsd") or 0, "n": x.get("trades") or 0}
                for x in d.get("candles") or []]
        forming = bool(rows) and rows[-1]["t"] + TFS[tf] > time.time()
        extra = {"pool": d.get("pool"), "note": "Solana candles are the token's main pool, not a blend of every pool. Buckets without a trade are absent."}
    else:
        if c.ADDR_RE.match(q):
            addr, symbol = q.lower(), None
        else:
            t = c.resolve_token(cid, q)
            addr, symbol = t["address"].lower(), t["symbol"]
        d = c.ok(c.api("/v1/candles", {"chain": cid, "token": addr, "tf": tf, "limit": limit, "fill": 1}), "candles")
        rows = [{"t": x["t"], "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x.get("v") or 0, "n": x.get("n") or 0} for x in d.get("candles") or []]
        forming = bool(d.get("forming"))
        extra = {"note": "From Chord's own trade index (source: index), one pool: the token's main pool (most volume over 24 hours). "
                          "Volume and trades are that pool's, not the token's total across pools. "
                          "A bucket with trades = 0 had no trade: it carries the previous close."}
        if addr == c.ZERO or (d.get("token") and d["token"].lower() != addr):
            extra["chartedToken"] = d.get("token")
            extra["note"] += " The native coin is charted through its wrapped token (chartedToken)."
    if len(rows) < 1:
        c.die(f"no candles for {addr} on {c.chain_name(cid)} in this window. The token may not trade on the venues Chord reads.", 2)
    first, last = rows[0]["o"], rows[-1]["c"]
    summary = {
        "open": sig(first), "close": sig(last), "changePct": round((last / first - 1) * 100, 2) if first else None,
        "high": sig(max(r["h"] for r in rows)), "low": sig(min(r["l"] for r in rows)),
        "volumeUsd": round(sum(r["v"] for r in rows)), "trades": sum(r["n"] for r in rows),
        "from": utc(rows[0]["t"]) + " UTC", "to": utc(rows[-1]["t"]) + " UTC", "candles": len(rows), "lastCandleOpen": forming,
    }
    files = {}
    if opt.get("csv"):
        with open(opt["csv"], "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time_utc", "unix", "open", "high", "low", "close", "volume_usd", "trades"])
            for r in rows:
                w.writerow([utc(r["t"]), r["t"], r["o"], r["h"], r["l"], r["c"], round(r["v"], 2), r["n"]])
        files["csv"] = os.path.abspath(opt["csv"])
    if opt.get("svg"):
        name = symbol or addr[:10]
        title = f"{name} on {c.chain_name(cid)}, {tf}   ${fmt_price(last)}  {summary['changePct'] or 0:+.2f}%"
        sub = f"{len(rows)} candles, {summary['from']} to {summary['to']}" + (", last candle still open" if forming else "")
        with open(opt["svg"], "w", encoding="utf-8") as f:
            f.write(svg(rows, re.sub(r"[<>&]", "", title), sub, tf))
        files["svg"] = os.path.abspath(opt["svg"])
    shown = rows[-SHOW_MAX:]
    c.out({
        "chain": c.chain_name(cid), "token": addr, "symbol": symbol, "tf": tf, **extra, "summary": summary,
        "columns": ["timeUtc", "open", "high", "low", "close", "volumeUsd", "trades"],
        "rows": [[utc(r["t"]), sig(r["o"]), sig(r["h"]), sig(r["l"]), sig(r["c"]), round(r["v"]), r["n"]] for r in shown],
        **({"rowsShown": f"newest {len(shown)} of {len(rows)}; pass --csv PATH for all"} if len(shown) < len(rows) else {}),
        **({"files": files} if files else {}),
    })


if __name__ == "__main__":
    main(sys.argv[1:])
