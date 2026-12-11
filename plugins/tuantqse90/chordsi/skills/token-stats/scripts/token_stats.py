#!/usr/bin/env python3
"""Token Stats (ChordSI): one token by the numbers. Price, change, buys and sells, makers and volume by window (5m, 1h,
6h, 24h), liquidity, market cap, the venues and pools that carry it, and, where Chord has one, CoinGecko's price beside
Chord's own with the gap.

usage: token_stats.py CHAIN TOKEN [--quick]
  CHAIN  monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana
  TOKEN  a contract address (best), a listed symbol, or the chain's coin (read through its wrapped token);
         on Solana the mint exactly as written, or a symbol only one token carries
  --quick  skip the 5m / 1h / 6h windows (one call fewer)
"""
import datetime as dt
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "token-stats"
USAGE = ("usage: token_stats.py CHAIN TOKEN [--quick]   "
         "(CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)")
KEYED = {43114, 8453, 56, 42161, 1}
# Symbols taken from Chord's curated list without a second look; any other symbol is also searched (copies exist).
MAJORS = {"USDC", "USDT", "USDT0", "USDC.E", "DAI", "USDG", "AUSD", "USD1", "PYUSD", "EURC", "USDE", "GHO",
          "WETH", "WBTC", "CBBTC", "BTCB", "WMON", "WAVAX", "WBNB", "WSTETH", "WEETH", "SHMON"}  # chains served by /v1/chains/{chain}/*
GAP_FLAG_PCT = 2.0
calls = 0


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    if ts > 1e12:
        ts = ts / 1000
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else None


def usd(v):
    return round(v) if isinstance(v, (int, float)) else None


def pct(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def tidy(v):
    """API text (screen reasons, names) in plain punctuation: no em or en dashes."""
    if isinstance(v, str):
        return v.replace(f" {chr(0x2014)} ", ": ").replace(chr(0x2014), ", ").replace(chr(0x2013), " to ")
    if isinstance(v, list):
        return [tidy(x) for x in v]
    if isinstance(v, dict):
        return {k: tidy(x) for k, x in v.items()}
    return v


def call(path, params=None, required=True, what="token stats"):
    """One API call. required=False: an error answer or an outage comes back as None (the rest of the answer still
    goes out); a 402 still stops the script with exit 4."""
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


# ── Tokens ──────────────────────────────────────────────────────────────────────────────────────────────────────────

_dir = None


def chain_entry(cid):
    """This chain's entry in Chord's chain directory (free, read once)."""
    global _dir
    if _dir is None:
        _dir = c.ok(c.api("/v1/chains"), "chain directory")
    return next((ch for ch in _dir.get("chains") or [] if ch.get("id") == cid), {})


def wrapped_native(cid):
    """The chain's wrapped coin (address, symbol): the coin trades through it."""
    ch = chain_entry(cid)
    if ch.get("wrappedNative"):
        w = ch["wrappedNative"].lower()
        sym = next((a.get("symbol") for a in ch.get("anchors") or [] if (a.get("address") or "").lower() == w), None)
        return w, sym
    c.die(f"Chord's chain directory has no wrapped coin for {c.chain_name(cid)}. Pass a token address.")


def anchor_of(cid, addr):
    """A stablecoin the chain's pools are quoted in (USDC, USDG): Chord prices other tokens against it."""
    return next((a for a in chain_entry(cid).get("anchors") or [] if (a.get("address") or "").lower() == addr
                 and isinstance(a.get("stableUsd"), (int, float))), None)


def find_evm(cid, q):
    """A symbol or address → (address, symbol or None, name or None). Lists and search are free calls."""
    meta = c.CHAINS[cid]
    if q.lower() == c.ZERO or (meta["native"] and q.upper() == meta["native"]):
        if cid == 5042:
            return c.ARC_USDC, "USDC", "USD Coin"
        w, sym = wrapped_native(cid)
        return w, sym, None
    if c.ADDR_RE.match(q):
        a = q.lower()
        for t in c.token_list(cid):  # free; Monad's stats carry no symbol at all
            if (t.get("address") or "").lower() == a:
                return a, t.get("symbol"), t.get("name")
        return a, None, None
    exact = [t for t in c.token_list(cid) if (t.get("symbol") or "").lower() == q.lower()]
    if not exact or q.upper() not in MAJORS:
        # A listed symbol can still be a copy (Ethereum's list holds a "PEPE" that is not the real one): any other token
        # traded on the chain with the same symbol makes it a question for the person.
        d = c.api("/v1/tokens/search", {"chain": cid, "q": q, "limit": 25, "listed": 1 if cid == 143 else None})
        rows = (d.get("tokens") or []) if isinstance(d, dict) and "__http_error__" not in d else []
        seen = {(t.get("address") or "").lower() for t in exact}
        exact += [t for t in rows if (t.get("symbol") or "").lower() == q.lower() and (t.get("address") or "").lower() not in seen]
    if len(exact) == 1:
        t = exact[0]
        return t["address"].lower(), t.get("symbol"), t.get("name")
    cands = [{"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address")} for t in exact[:10]]
    print(json.dumps({"error": "AMBIGUOUS" if exact else "NO_MATCH", "chain": meta["name"], "query": q,
                      "message": "Several tokens share this symbol. Show the person the candidates with full addresses and ask which one." if exact
                      else "No token with this symbol on this chain. Ask the person for the contract address.", "candidates": cands}, indent=1), file=sys.stderr)
    sys.exit(3)


def sol_mint(q):
    if c.SOL_RE.match(q):
        return q
    d = call("/v1/chains/solana/search", {"q": q}, what="Solana search")
    rows = d.get("tokens") or []
    exact = [t for t in rows if (t.get("symbol") or "").lower() == q.lower()]
    if len(exact) == 1:
        return exact[0]["token"]
    cands = sorted(({"mint": t.get("token"), "symbol": t.get("symbol"), "name": t.get("name"), "volumeUsd": usd(t.get("volumeUsd") or 0)}
                    for t in (exact or rows)), key=lambda x: -(x["volumeUsd"] or 0))[:10]
    print(json.dumps({"error": "AMBIGUOUS" if exact else "NO_MATCH", "chain": "Solana", "query": q,
                      "message": "Several Solana tokens share this symbol. Show the person the mints and ask which one." if exact
                      else "No Solana token has exactly this symbol. Ask the person for the mint address.", "candidates": cands}, indent=1), file=sys.stderr)
    sys.exit(3)


# ── Shaping ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def windows_of(st):
    """The /v1/tokens/stats windows → rows a person reads (volumes in USD, change in percent)."""
    out = []
    for key, label in (("m5", "5m"), ("h1", "1h"), ("h6", "6h"), ("h24", "24h")):
        w = (st.get("windows") or {}).get(key)
        if not isinstance(w, dict):
            continue
        bv, sv = w.get("buyVol") or 0, w.get("sellVol") or 0
        out.append({"window": label, "changePct": pct(w.get("change")), "trades": w.get("txns"), "buys": w.get("buys"), "sells": w.get("sells"),
                    "volumeUsd": usd(bv + sv), "buyUsd": usd(bv), "sellUsd": usd(sv), "makers": w.get("makers"),
                    "buyers": w.get("buyers"), "sellers": w.get("sellers")})
    return out


def pools_of(st, n=5):
    rows = sorted(st.get("markets") or [], key=lambda m: -(m.get("vol24h") or 0))
    return [{"dex": m.get("dex"), "pool": m.get("pool"), "volume24hUsd": usd(m.get("vol24h")), "trades24h": m.get("txns24h")} for m in rows[:n]]


def venues_from_pools(st, n=8):
    agg = {}
    for m in st.get("markets") or []:
        a = agg.setdefault(m.get("dex"), {"dex": m.get("dex"), "volumeUsd": 0.0, "trades": 0})
        a["volumeUsd"] += m.get("vol24h") or 0
        a["trades"] += m.get("txns24h") or 0
    total = sum(v["volumeUsd"] for v in agg.values()) or 0
    rows = sorted(agg.values(), key=lambda v: -v["volumeUsd"])[:n]
    return [{"dex": v["dex"], "volumeUsd": usd(v["volumeUsd"]), "sharePct": pct(v["volumeUsd"] / total * 100) if total else None, "trades": v["trades"]} for v in rows]


def venues_of(rows, vol="volUsd", n=8):
    total = sum((r.get(vol) or 0) for r in rows or []) or 0
    out = []
    for r in sorted(rows or [], key=lambda r: -(r.get(vol) or 0))[:n]:
        share = r.get("sharePct")
        if share is None and total:
            share = (r.get(vol) or 0) / total * 100
        out.append({"dex": r.get("dex"), "volumeUsd": usd(r.get(vol)), "sharePct": pct(share), "trades": r.get("trades")})
    return out


def add_stats(out, st):
    """Fold the windows answer (/v1/tokens/stats or the Solana /stats) into the output."""
    out["windows"] = windows_of(st)
    out["changePct"] = {w["window"]: w["changePct"] for w in out["windows"]}
    if out.get("priceUsd") is None:
        out["priceUsd"] = sig(st.get("priceUsd"))
    if out.get("liquidityUsd") is None and st.get("liquidityUsd") is not None:
        out["liquidityUsd"] = usd(st.get("liquidityUsd"))
    ath = st.get("ath") or {}
    if ath.get("priceUsd"):
        out["ath"] = {"priceUsd": sig(ath["priceUsd"]), "at": utc(ath.get("ts")),
                      "fromAthPct": pct((st["priceUsd"] / ath["priceUsd"] - 1) * 100) if st.get("priceUsd") else None}
    r = st.get("range24h") or {}
    if r.get("low") is not None:
        out["range24h"] = {"low": sig(r.get("low")), "high": sig(r.get("high"))}
    if st.get("firstTradeTs"):
        out["firstTradeIndexed"] = utc(st["firstTradeTs"])
    if st.get("markets"):
        out["topPools"] = pools_of(st)
    if st.get("makersPending"):
        out.setdefault("notes", []).append("Wallet counts (makers) for the short windows are still being computed: treat them as partial.")


def reference(cid, addr, chord_price):
    r = call(f"/v1/chains/{cid}/token/{addr}/ref-price", required=False)
    if not r or not isinstance(r.get("priceUsd"), (int, float)):
        return {"available": False, "why": "CoinGecko does not list this token on this chain, or did not answer."}
    ref = {"source": "coingecko", "priceUsd": sig(r["priceUsd"]), "change24hPct": pct(r.get("change24hPct")), "ageS": r.get("ageS")}
    if isinstance(chord_price, (int, float)) and r["priceUsd"] > 0:
        gap = (chord_price / r["priceUsd"] - 1) * 100
        ref["gapPct"] = pct(gap)
        ref["note"] = (f"Chord's on-chain price is {abs(gap):.2f}% {'above' if gap > 0 else 'below'} CoinGecko's: worth saying."
                       if abs(gap) >= GAP_FLAG_PCT else "Chord's price and CoinGecko's agree within 2%.")
    return ref


COVERAGE = {
    143: {"has": ["price", "5m / 1h / 6h / 24h windows with makers", "liquidity", "ATH", "24h range", "pools and venues"],
          "lacks": ["market cap", "CoinGecko reference", "tokens off Chord's Monad list (a nad.fun meme: use monad-memes)"]},
    4663: {"has": ["price", "24h volume, trades, traders", "venue split", "market cap", "the stock's issuer quote and market hours (stock tokens)", "5m / 1h / 6h windows"],
           "lacks": ["CoinGecko reference", "liquidity for most tokens"]},
    5042: {"has": ["price", "24h volume, trades, traders", "venue split", "pool count", "market cap", "5m / 1h / 6h windows"],
           "lacks": ["CoinGecko reference"]},
    "keyed": {"has": ["price", "24h volume and trades", "venue split", "market cap", "scam screen", "5m / 1h / 6h windows with makers", "liquidity", "CoinGecko reference and the gap"],
              "lacks": ["holders"]},
    "solana": {"has": ["price", "1h / 24h change", "market cap", "liquidity", "venues and pools", "wash-flow screen", "5m / 1h / 6h windows"],
               "lacks": ["CoinGecko reference", "ATH"]},
}


# ── Main ────────────────────────────────────────────────────────────────────────────────────────────────────────────

def main(argv):
    global calls
    pos, opt = c.args_of(argv, flags=("quick",))
    if len(pos) != 2:
        c.die(USAGE)
    quick = bool(opt.get("quick"))
    cid = c.chain_id(pos[0], allow_solana=True)
    q = pos[1].strip()
    out = {"chain": c.chain_name(cid)}

    if cid == "solana":
        mint = sol_mint(q)
        d = call(f"/v1/chains/solana/token/{mint}", {"hours": 24}, what="Solana token")
        out.update({"address": d.get("token") or mint, "symbol": d.get("symbol"), "name": d.get("name"), "decimals": d.get("decimals"),
                    "priceUsd": sig(d.get("priceUsd")), "changePct": {"1h": pct(d.get("change1hPct")), "24h": pct(d.get("change24hPct"))},
                    "last24h": {"volumeUsd": usd(d.get("volume24hUsd")), "buyUsd": usd(d.get("buyVolume24hUsd")), "sellUsd": usd(d.get("sellVolume24hUsd")),
                                "trades": d.get("trades24h"), "buys": d.get("buys24h"), "sells": d.get("sells24h"),
                                "wallets": (d.get("flow24h") or {}).get("wallets")},
                    "liquidityUsd": usd(d.get("liquidityUsd")), "marketCapUsd": usd(d.get("marketCapUsd")),
                    "venues": venues_of(d.get("venues"), vol="volumeUsd"), "firstSeen": utc(d.get("firstSeen"))})
        flow = d.get("flow24h") or {}
        if flow.get("screen"):
            out["screen"] = {"verdict": flow.get("screen"), "oneWayPct": flow.get("oneWayPct"), "rule": flow.get("rule")}
        if not quick:
            st = call(f"/v1/chains/solana/token/{mint}/stats", required=False)
            if st:
                add_stats(out, st)
            else:
                out.setdefault("notes", []).append("The 5m / 1h / 6h windows did not load this time.")
        out["reference"] = {"available": False, "why": "Chord has no CoinGecko reference on Solana."}
        out["coverage"] = COVERAGE["solana"]

    else:
        addr, symbol, name = find_evm(cid, q)
        out.update({"address": addr, "symbol": symbol, "name": name})
        if cid == 143:
            st = c.api(f"/v1/tokens/stats/{addr}")
            if isinstance(st, dict) and st.get("__http_error__") == 404:
                c.die(f"{addr} is not on Chord's Monad list, so Chord keeps no stats for it. A nad.fun meme: use the monad-memes skill.", 2)
            st = c.ok(st, "token stats")
            calls += 1
            out["priceUsd"] = sig(st.get("priceUsd"))
            add_stats(out, st)
            h24 = next((w for w in out["windows"] if w["window"] == "24h"), None)
            if h24:
                out["last24h"] = {k: h24[k] for k in ("volumeUsd", "buyUsd", "sellUsd", "trades", "buys", "sells", "makers", "buyers", "sellers")}
            out["venues"] = venues_from_pools(st)
            out["reference"] = {"available": False, "why": "Chord has no CoinGecko reference on Monad."}
            out["coverage"] = COVERAGE[143]
        else:
            if cid in KEYED:
                d = call(f"/v1/chains/{cid}/token/{addr}", {"hours": 24}, required=False)
                if d is None:
                    ref = reference(cid, addr, None)
                    if "priceUsd" in ref:
                        anc = anchor_of(cid, addr)
                        why = (f"{anc.get('symbol')} is a stablecoin this chain's pools are quoted in: Chord prices other tokens against it and keeps no stats of its own for it."
                               if anc else "Chord's index has no trades of this token on this chain.")
                        out.update({"priceUsd": ref["priceUsd"], "reference": ref,
                                    "notes": [why + " The price is CoinGecko's only, with no volume or venues."]})
                        out["billableCalls"] = calls
                        c.out(tidy(out))
                        return
                    c.die(f"no indexed trades for {addr} on {c.chain_name(cid)} and CoinGecko does not list it. Check the address and the chain.", 2)
                tok = d.get("token") or {}
                s24 = d.get("stats24h") or {}
                out.update({"symbol": tok.get("symbol") or symbol, "name": tok.get("name") or name, "decimals": tok.get("decimals"),
                            "priceUsd": sig(s24.get("priceUsd")), "changePct": {"24h": pct(s24.get("change24hPct"))},
                            "last24h": {"volumeUsd": usd(s24.get("volUsd")), "buyUsd": usd(s24.get("buyUsd")), "sellUsd": usd(s24.get("sellUsd")),
                                        "trades": s24.get("trades"), "buys": s24.get("buys"), "sells": s24.get("sells")},
                            "lastTrade": utc(s24.get("lastTs")), "marketCapUsd": usd(d.get("marketCapUsd")), "venues": venues_of(d.get("byDex"))})
                if d.get("screen"):
                    out["screen"] = d["screen"]
                if (d.get("coverage") or {}).get("stale"):
                    out.setdefault("notes", []).append("Chord's tape of this chain is behind right now: the newest trades may be missing.")
                stats_path, stats_params = f"/v1/tokens/stats/{addr}", {"chain": cid}
                cov = COVERAGE["keyed"]
            else:
                path = f"/v1/rh/token/{addr}" if cid == 4663 else f"/v1/arc/token/{addr}"
                d = call(path, {"hours": 24}, what="token")
                tok = d.get("token") or {}
                if tok.get("priceUsd") is None and not tok.get("trades24h") and not tok.get("lastTradeTs") and not d.get("byDex"):
                    if addr == c.ARC_USDC:
                        c.die("On Arc, USDC is the gas coin and the quote side of every pool: Chord prices it at $1 and keeps no stats for it.", 2)
                    c.die(f"Chord has no trades of {addr} on {c.chain_name(cid)}. Check the address and the chain.", 2)
                out.update({"address": (tok.get("address") or addr).lower(), "symbol": tok.get("symbol") or symbol, "name": tok.get("name") or name,
                            "decimals": tok.get("decimals"), "priceUsd": sig(tok.get("priceUsd")), "changePct": {"24h": pct(tok.get("change24hPct"))},
                            "last24h": {"volumeUsd": usd(tok.get("volume24h")), "buyUsd": usd(tok.get("buyVolume24h")), "sellUsd": usd(tok.get("sellVolume24h")),
                                        "trades": tok.get("trades24h"), "buys": tok.get("buys24h"), "sells": tok.get("sells24h"), "traders": tok.get("traders")},
                            "lastTrade": utc(tok.get("lastTradeTs")), "liquidityUsd": usd(tok.get("liquidityUsd")), "marketCapUsd": usd(tok.get("marketCapUsd")),
                            "listed": tok.get("listed"), "venues": venues_of(d.get("byDex"))})
                if isinstance(tok.get("pools"), dict):
                    p = tok["pools"]
                    out["poolCount"] = {"v2": p.get("v2"), "v3": p.get("v3"), "v4": p.get("v4")}
                if d.get("screen"):
                    out["screen"] = d["screen"]
                st_ = d.get("stock")
                if isinstance(st_, dict):
                    out["stock"] = {k: st_.get(k) for k in ("symbol", "name", "marketOpen", "halted", "refBid", "refAsk", "multiplier", "earnings") if k in st_}
                    out.setdefault("notes", []).append("A tokenized stock: it trades around the clock on chain, the issuer's quote (refBid / refAsk) follows the US market.")
                stats_path, stats_params = f"/v1/tokens/stats/{addr}", None
                cov = COVERAGE[cid]
            if not quick:
                st = call(stats_path, stats_params, required=False)
                if st and st.get("windows"):
                    chord_change = out.get("changePct")
                    add_stats(out, st)
                    if chord_change and chord_change.get("24h") is not None:
                        out["changePct"]["24h"] = chord_change["24h"]
                    h24 = (st.get("windows") or {}).get("h24") or {}
                    if h24.get("makers") is not None:
                        out["last24h"].update({"makers": h24.get("makers"), "buyers": h24.get("buyers"), "sellers": h24.get("sellers")})
                        tr, mk = out["last24h"].get("traders"), h24.get("makers")
                        if isinstance(tr, int) and isinstance(mk, int) and max(tr, mk) > 0 and abs(tr - mk) / max(tr, mk) > 0.25:
                            out.setdefault("notes", []).append(
                                f"Two wallet counts disagree: traders {tr:,} (the chain's 24h rollup) and makers {mk:,} (the windows). "
                                "Quote traders for the day and treat the window wallet counts as a floor.")
                else:
                    out.setdefault("notes", []).append("The 5m / 1h / 6h windows did not load this time.")
            if cid in KEYED:
                out["reference"] = reference(cid, addr, out.get("priceUsd"))
            else:
                out["reference"] = {"available": False, "why": f"Chord has no CoinGecko reference on {c.chain_name(cid)}."}
            out["coverage"] = cov
    if out.get("priceUsd") is None:
        out.setdefault("notes", []).append("No price: the token has not traded on the venues Chord reads in this window.")
    out["source"] = "Chord's own on-chain trade index (reference: CoinGecko, where shown)"
    out["billableCalls"] = calls
    c.out(tidy(out))


if __name__ == "__main__":
    main(sys.argv[1:])
