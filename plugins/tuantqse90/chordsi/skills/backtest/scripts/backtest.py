#!/usr/bin/env python3
"""Backtest (ChordSI): test a rule-based strategy on stored candles: Hyperliquid perps (BTC, ETH, SOL, HYPE, any listed
perp) or FX and metals (EURUSD, USDJPY, gold, silver...). Metrics next to buy and hold, the assumptions, the trades.

usage: backtest.py [SYMBOL] [--strategy S] [--interval I] [--days N] [--side both|long|short]
                   [--atr N] [--mult X] [--fast N] [--slow N] [--length N] [--lower X] [--upper X]
                   [--fee-bps X] [--stop-pct X] [--take-pct X] [--leverage X] [--trades] [--csv PATH]
  SYMBOL      default BTC. Crypto = a Hyperliquid perp id (BTC, ETH, kPEPE...). FX / metals: EURUSD, GBPUSD, USDJPY,
              USDCHF, AUDUSD, USDCAD, USDSEK, NZDUSD, EURJPY, GBPJPY, EURGBP, XAUUSD (gold), XAGUSD (silver)
  --strategy  supertrend (default; --atr 10 --mult 3), ema_cross (--fast 20 --slow 50), rsi (--length 14 --lower 30
              --upper 70), donchian (--length 20), buy_hold
  --interval  1m, 5m, 15m, 30m, 1h (default), 4h, 1d
  --days      window back from now, 1 to 3650 (default 365); the store may hold less: the answer says what it used
  --side      both (default: long and short), long, short
  --fee-bps   fee per side in basis points (default 4.5 on perps, 1 on FX)
  --stop-pct / --take-pct  stop-loss / take-profit in % from the entry price
  --leverage  0.1 to 20 (default 1)
  --trades    list every trade returned (the newest 200) instead of a summary
  --csv PATH  write the equity curve (about 300 points: strategy and buy and hold, both starting at 1.0)
"""
import csv
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "backtest"
STRATEGIES = {
    "supertrend": {"atr": 10, "mult": 3},
    "ema_cross": {"fast": 20, "slow": 50},
    "rsi": {"length": 14, "lower": 30, "upper": 70},
    "donchian": {"length": 20},
    "buy_hold": {},
}
INTEGER_PARAMS = ("atr", "fast", "slow", "length")
ALL_PARAMS = ("atr", "mult", "fast", "slow", "length", "lower", "upper")
INTERVALS = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}
USAGE = ("usage: backtest.py [SYMBOL] [--strategy supertrend|ema_cross|rsi|donchian|buy_hold] [--interval 1m|5m|15m|30m|1h|4h|1d] "
         "[--days N] [--side both|long|short] [strategy params] [--fee-bps X] [--stop-pct X] [--take-pct X] [--leverage X] "
         "[--trades] [--csv PATH]")


def iso(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ms / 1000)) if isinstance(ms, (int, float)) and ms > 0 else None


def r2(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def clean(msg):
    """The API's messages use a long dash and an approx sign; this skill prints neither."""
    s = str(msg or "").replace(" \u2014 ", ": ").replace("\u2014", ", ").replace("\u2013", " to ")
    return s.replace("\u2248 ", "about ").replace("\u2248", "about ").replace("\u00d7", "x")


def number(opt, key, lo=None, hi=None):
    if opt.get(key) in (None, ""):
        return None
    try:
        v = float(opt[key])
    except ValueError:
        c.die(f"--{key} must be a number")
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        c.die(f"--{key} must be {lo} to {hi}")
    return v


def params_of(strategy, opt):
    """Only the chosen strategy's own params; the API would take the others silently and ignore them."""
    out = {}
    for k in ALL_PARAMS:
        if opt.get(k) in (None, ""):
            continue
        if k not in STRATEGIES[strategy]:
            c.die(f"--{k} does not apply to {strategy}. Its params: " + (", ".join(f"--{p}" for p in STRATEGIES[strategy]) or "none"))
        v = number(opt, k)
        if k in INTEGER_PARAMS and (v != int(v) or v < 1):
            c.die(f"--{k} must be a whole number of bars, 1 or more")
        if k == "mult" and v <= 0:
            c.die("--mult must be above 0")
        out[k] = int(v) if k in INTEGER_PARAMS else v
    p = {**STRATEGIES[strategy], **out}
    if strategy == "ema_cross" and p["fast"] >= p["slow"]:
        c.die("--fast must be shorter than --slow")
    if strategy == "rsi" and not 0 < p["lower"] < p["upper"] < 100:
        c.die("--lower and --upper must satisfy 0 < lower < upper < 100")
    if strategy == "donchian" and p["length"] < 2:
        c.die("--length must be 2 or more for donchian")
    return out


def hold_drawdown(curve):
    peak, mdd = 0.0, 0.0
    for pt in curve:
        h = pt.get("hold")
        if isinstance(h, (int, float)):
            peak = max(peak, h)
            if peak > 0:
                mdd = max(mdd, 1 - h / peak)
    return round(mdd * 100, 2)


def trade_row(t, bar_sec):
    return {"side": t.get("side"), "entryUtc": iso(t.get("entryT")), "entry": t.get("entry"), "exitUtc": iso(t.get("exitT")),
            "exit": t.get("exit"), "returnPct": r2(t.get("retPct")), "exitReason": t.get("reason"), "bars": t.get("bars"),
            "hoursHeld": r2((t.get("bars") or 0) * bar_sec / 3600)}


def summary(trades, total, bar_sec):
    def side_stats(rows):
        if not rows:
            return None
        wins = [t for t in rows if (t.get("retPct") or 0) > 0]
        return {"trades": len(rows), "winRatePct": r2(len(wins) / len(rows) * 100),
                "avgReturnPct": r2(sum(t.get("retPct") or 0 for t in rows) / len(rows))}
    reasons = {}
    for t in trades:
        reasons[t.get("reason")] = reasons.get(t.get("reason"), 0) + 1
    by_ret = sorted(trades, key=lambda t: t.get("retPct") or 0)
    bars = [t.get("bars") or 0 for t in trades]
    out = {
        "basis": f"the newest {len(trades)} of {total} trades" if len(trades) < total else f"all {total} trades",
        "long": side_stats([t for t in trades if t.get("side") == "long"]),
        "short": side_stats([t for t in trades if t.get("side") == "short"]),
        "exitReasons": reasons,
        "avgHoursHeld": r2(sum(bars) / len(bars) * bar_sec / 3600) if bars else None,
        "best": trade_row(by_ret[-1], bar_sec) if trades else None,
        "worst": trade_row(by_ret[0], bar_sec) if trades else None,
        "last5": [trade_row(t, bar_sec) for t in trades[-5:]],
    }
    return out


def main(argv):
    pos, opt = c.args_of(argv, flags=("trades",))
    if len(pos) > 1:
        c.die(USAGE)
    symbol = (pos[0] if pos else "BTC").strip().lstrip("$")
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9/._-]{0,19}$", symbol):
        c.die(f"'{symbol}' is not a symbol: a Hyperliquid perp id (BTC, ETH, kPEPE) or an FX pair (EURUSD, XAUUSD, gold).")
    strategy = str(opt.get("strategy", "supertrend")).lower().replace("-", "_")
    if strategy in ("buyhold", "hold"):
        strategy = "buy_hold"
    if strategy not in STRATEGIES:
        c.die("--strategy must be supertrend, ema_cross, rsi, donchian or buy_hold")
    interval = str(opt.get("interval", "1h")).lower()
    if interval not in INTERVALS:
        c.die("--interval must be 1m, 5m, 15m, 30m, 1h, 4h or 1d")
    side = str(opt.get("side", "both")).lower()
    if side not in ("both", "long", "short"):
        c.die("--side must be both, long or short")
    if strategy == "buy_hold":
        if side == "short":
            c.die("buy_hold is long only; for a short, use another strategy with --side short")
        side = "long"
    days = number(opt, "days", 1, 3650)
    if days is not None and days != int(days):
        c.die("--days must be a whole number")
    params = params_of(strategy, opt)
    q = {"symbol": symbol, "interval": interval, "strategy": strategy, "side": side, "days": int(days) if days else None,
         "feeBps": number(opt, "fee-bps", 0, 100), "stopPct": number(opt, "stop-pct", 0.01, 99),
         "takePct": number(opt, "take-pct", 0.01, 10000), "leverage": number(opt, "leverage", 0.1, 20), **params}
    d = c.api("/v1/backtest", q, timeout=90)
    if isinstance(d, dict) and d.get("__http_error__"):
        msg = clean(d.get("message") or d.get("error"))
        few = re.match(r"^Only (\d+) ", msg)
        if few and few.group(1) == "0":
            msg = (f"No {interval} candles stored for {symbol} in that window. It is not a Hyperliquid perp or an FX pair Chord "
                   "stores (stocks are not covered)" + (", or this interval does not reach back that far: try --interval 1d."
                                                        if interval != "1d" else "."))
        elif few:
            # The API's own hint ("a coarser interval or a shorter window") fits a store that is too shallow, not a window
            # that is too short.
            msg = (f"A backtest needs at least 50 bars; {symbol} has {few.group(1)} {interval} bars in that window. Ask for more "
                   "--days or a finer --interval (the window also cannot reach past what the store holds).")
        c.die(f"backtest: {msg}", 2, status=d["__http_error__"], apiError=d.get("error"))

    m = d.get("metrics") or {}
    curve = d.get("equity") or []
    trades = d.get("trades") or []
    bar_sec = INTERVALS[interval]
    total = m.get("trades") or 0
    ret, hold = m.get("totalReturnPct"), m.get("buyHoldPct")
    asked = int(days) if days else 365
    covered = (d.get("to", 0) - d.get("from", 0)) / 86_400_000 if d.get("to") and d.get("from") else None
    res = {
        "symbol": d.get("symbol"), "source": "Hyperliquid perp candles" if d.get("source") == "hyperliquid" else "Dukascopy FX (BID prices)",
        "strategy": d.get("strategy"), "params": d.get("params"), "side": d.get("side"), "interval": d.get("interval"),
        "window": {"fromUtc": iso(d.get("from")), "toUtc": iso(d.get("to")), "bars": d.get("bars"), "daysCovered": r2(covered), "daysAsked": asked},
        "strategyResult": {
            "totalReturnPct": r2(ret), "cagrPct": r2(m.get("cagrPct")), "maxDrawdownPct": r2(m.get("maxDrawdownPct")),
            "sharpe": r2(m.get("sharpe")), "trades": total, "winRatePct": r2(m.get("winRatePct")), "profitFactor": r2(m.get("profitFactor")),
            "avgWinPct": r2(m.get("avgWinPct")), "avgLossPct": r2(m.get("avgLossPct")), "exposurePct": r2(m.get("exposurePct")),
            "feesPaidPct": r2(m.get("feesPaidPct")),
        },
        "buyAndHold": {"totalReturnPct": r2(hold), "maxDrawdownPct": hold_drawdown(curve),
                       "drawdownNote": "from the sampled equity curve (about 300 points), so it can read a little low"},
        "versusBuyAndHoldPts": r2(ret - hold) if isinstance(ret, (int, float)) and isinstance(hold, (int, float)) else None,
        "assumptions": [
            clean(d.get("assumptions")),
            "One position at a time, all in (equity times leverage); fee charged on entry and on exit.",
            "Stop and target are checked inside each bar with its high and low; when both could hit in one bar the stop is assumed first.",
            "No funding on perps (it is paid or received every hour in real trading), no spread beyond the fee, no slippage, no liquidation model beyond equity reaching zero.",
            "sharpe is from per-bar returns, annualised, no risk-free rate. cagrPct is null under three months of data.",
            "Past candles, one parameter set: a result that beats buy and hold here can fail on the next window. Not advice.",
        ],
    }
    if covered is not None and covered < asked * 0.9:
        res["window"]["note"] = (f"Asked for {asked} days; the {interval} store holds {round(covered)} for {d.get('symbol')}. "
                                 "A coarser interval (4h, 1d) reaches further back on crypto.")
    if opt.get("trades"):
        res["trades"] = [trade_row(t, bar_sec) for t in trades]
        if len(trades) < total:
            res["tradesNote"] = f"The API returns the newest {len(trades)} of {total} trades; metrics count all {total}."
    else:
        res["tradeSummary"] = summary(trades, total, bar_sec)
    if opt.get("csv"):
        path = opt["csv"] if isinstance(opt["csv"], str) else ""
        if not path:
            c.die("--csv needs a file path")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time_utc", "unix_ms", "strategy_equity", "buy_hold_equity"])
            for pt in curve:
                w.writerow([iso(pt.get("t")), pt.get("t"), round(pt.get("equity", 0), 6), round(pt.get("hold", 0), 6)])
        res["csv"] = {"path": os.path.abspath(path), "points": len(curve)}
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
