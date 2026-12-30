#!/usr/bin/env python3
"""Price Watch (ChordSI): prices now for one or many tokens, or wait until one crosses a level.

usage:
  price_watch.py CHAIN TOKEN [TOKEN ...]                              prices now (up to 20 tokens)
  price_watch.py ticker                                               Chord's live ticker: Monad majors and meme movers
  price_watch.py CHAIN TOKEN --above PRICE | --below PRICE [--max-wait 600]
                                                                      follow Chord's live stream until the price crosses
                                                                      (Monad ticker tokens, any priced Robinhood Chain token)
  CHAIN  monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana
  TOKEN  a contract address (best), a listed symbol, or the chain's coin; on Solana the mint exactly as written
"""
import datetime as dt
import io
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "price-watch"
USAGE = ("usage: price_watch.py CHAIN TOKEN [TOKEN ...] | price_watch.py ticker | "
         "price_watch.py CHAIN TOKEN --above PRICE|--below PRICE [--max-wait 600]   "
         "(CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)")
KEYED = {43114, 8453, 56, 42161, 1}
# Symbols taken from Chord's curated list without a second look; any other symbol is also searched (copies exist).
MAJORS = {"USDC", "USDT", "USDT0", "USDC.E", "DAI", "USDG", "AUSD", "USD1", "PYUSD", "EURC", "USDE", "GHO",
          "WETH", "WBTC", "CBBTC", "BTCB", "WMON", "WAVAX", "WBNB", "WSTETH", "WEETH", "SHMON"}
MAP_CHAINS = {143, 4663, 5042}       # one market-map call prices every token
STREAM_EVENT = {143: "ticker", 4663: "rh-ticker"}
MAX_TOKENS = 20
MAX_WAIT_CAP = 3600
calls = 0


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def sig(v, n=6):
    return float(f"{v:.{n}g}") if isinstance(v, (int, float)) else None


def pct(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def call(path, params=None, required=True, what="prices"):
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
    w = chain_entry(cid).get("wrappedNative")
    return w.lower() if w else None


def anchor_usd(cid, addr):
    """A stablecoin the chain's pools are quoted in (USDC, USDG) is priced at its peg: it has no market row of its own."""
    for a in chain_entry(cid).get("anchors") or []:
        if (a.get("address") or "").lower() == addr and isinstance(a.get("stableUsd"), (int, float)):
            return {"priceUsd": float(a["stableUsd"]), "symbol": a.get("symbol")}
    return None


def find_evm(cid, q):
    """A symbol or address → {query, address, symbol} or {query, error}. Lists and search are free calls."""
    meta = c.CHAINS[cid]
    if q.lower() == c.ZERO or (meta["native"] and q.upper() == meta["native"]):
        if cid == 5042:
            return {"query": q, "address": c.ARC_USDC, "symbol": "USDC"}
        w = wrapped_native(cid)
        return {"query": q, "address": w, "symbol": meta["native"], "note": f"{meta['native']} is priced through its wrapped token {w}"} if w \
            else {"query": q, "error": "no wrapped coin in Chord's chain directory"}
    lst = c.token_list(cid)
    if c.ADDR_RE.match(q):
        a = q.lower()
        t = next((t for t in lst if (t.get("address") or "").lower() == a), {})
        return {"query": q, "address": a, "symbol": t.get("symbol"), "name": t.get("name")}
    exact = [t for t in lst if (t.get("symbol") or "").lower() == q.lower()]
    if not exact or q.upper() not in MAJORS:
        # A listed symbol can still be a copy (Ethereum's list holds a "PEPE" that is not the real one): any other token
        # traded on the chain with the same symbol makes it a question for the person.
        d = c.api("/v1/tokens/search", {"chain": cid, "q": q, "limit": 25, "listed": 1 if cid == 143 else None})
        rows = (d.get("tokens") or []) if isinstance(d, dict) and "__http_error__" not in d else []
        seen = {(t.get("address") or "").lower() for t in exact}
        exact += [t for t in rows if (t.get("symbol") or "").lower() == q.lower() and (t.get("address") or "").lower() not in seen]
    if len(exact) == 1:
        return {"query": q, "address": exact[0]["address"].lower(), "symbol": exact[0].get("symbol"), "name": exact[0].get("name")}
    if exact:
        return {"query": q, "error": "AMBIGUOUS: several tokens share this symbol; ask which one and pass the address",
                "candidates": [{"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address")} for t in exact[:6]]}
    return {"query": q, "error": "NO_MATCH: no token with this symbol on this chain; ask for the contract address"}


def sol_find(q):
    if c.SOL_RE.match(q):
        return {"query": q, "address": q, "symbol": None}
    d = call("/v1/chains/solana/search", {"q": q}, required=False)
    rows = (d or {}).get("tokens") or []
    exact = [t for t in rows if (t.get("symbol") or "").lower() == q.lower()]
    if len(exact) == 1:
        return {"query": q, "address": exact[0]["token"], "symbol": exact[0].get("symbol"), "name": exact[0].get("name")}
    if exact:
        return {"query": q, "error": "AMBIGUOUS: several Solana tokens share this symbol; ask which mint",
                "candidates": [{"symbol": t.get("symbol"), "name": t.get("name"), "mint": t.get("token")} for t in exact[:6]]}
    return {"query": q, "error": "NO_MATCH: no Solana token has exactly this symbol; ask for the mint"}


# ── Prices now ──────────────────────────────────────────────────────────────────────────────────────────────────────

def prices_now(cid, queries):
    found, missing = [], []
    toks = [sol_find(q) if cid == "solana" else find_evm(cid, q) for q in queries]
    for t in toks:
        if "error" in t:
            missing.append({k: t[k] for k in ("query", "error", "candidates") if k in t})
    toks = [t for t in toks if "error" not in t]
    if cid in MAP_CHAINS and toks:
        m = {k.lower(): v for k, v in (call("/v1/tokens/market", {"chain": cid}).get("market") or {}).items()}
        for t in toks:
            row = m.get(t["address"].lower())
            if row and isinstance(row.get("priceUsd"), (int, float)) and row["priceUsd"] > 0:
                found.append({"query": t["query"], "symbol": t["symbol"], "name": t.get("name"), "token": t["address"], "priceUsd": sig(row["priceUsd"]),
                              "change24hPct": pct(row.get("change24h")), "volume24hUsd": round(row["volume24h"]) if isinstance(row.get("volume24h"), (int, float)) else None,
                              "source": "chord index", **({"note": t["note"]} if t.get("note") else {})})
            elif anchor_usd(cid, t["address"].lower()):
                a = anchor_usd(cid, t["address"].lower())
                found.append({"query": t["query"], "symbol": a["symbol"] or t["symbol"], "token": t["address"], "priceUsd": a["priceUsd"],
                              "source": "peg", "note": f"{a['symbol']} is the stablecoin this chain's pools are quoted in: Chord prices it at its ${a['priceUsd']:g} peg."})
            else:
                missing.append({"query": t["query"], "token": t["address"], "error": "no price: the token has not traded on the venues Chord reads in the last 24 hours"})
    elif cid in KEYED:
        for t in toks:
            r = call(f"/v1/chains/{cid}/token/{t['address']}/ref-price", required=False)
            if r and isinstance(r.get("priceUsd"), (int, float)):
                found.append({"query": t["query"], "symbol": t["symbol"], "name": t.get("name"), "token": t["address"], "priceUsd": sig(r["priceUsd"]),
                              "change24hPct": pct(r.get("change24hPct")), "source": "coingecko", **({"note": t["note"]} if t.get("note") else {})})
                continue
            d = call(f"/v1/chains/{cid}/token/{t['address']}", {"hours": 1}, required=False)
            s24 = (d or {}).get("stats24h") or {}
            if isinstance(s24.get("priceUsd"), (int, float)):
                found.append({"query": t["query"], "symbol": ((d or {}).get("token") or {}).get("symbol") or t["symbol"],
                              "name": ((d or {}).get("token") or {}).get("name") or t.get("name"), "token": t["address"],
                              "priceUsd": sig(s24["priceUsd"]), "change24hPct": pct(s24.get("change24hPct")),
                              "volume24hUsd": round(s24["volUsd"]) if isinstance(s24.get("volUsd"), (int, float)) else None, "source": "chord index",
                              "lastTrade": dt.datetime.fromtimestamp(s24["lastTs"], dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if s24.get("lastTs") else None})
            else:
                missing.append({"query": t["query"], "token": t["address"], "error": "no price: CoinGecko does not list it and Chord's index has no trades of it"})
    elif cid == "solana":
        for t in toks:
            # hours=24: this answer's "24h" volume and trades cover the `hours` window asked for, not always a day
            d = call(f"/v1/chains/solana/token/{t['address']}", {"hours": 24}, required=False)
            if d and isinstance(d.get("priceUsd"), (int, float)):
                found.append({"query": t["query"], "symbol": d.get("symbol") or t["symbol"], "name": d.get("name") or t.get("name"), "token": t["address"], "priceUsd": sig(d["priceUsd"]),
                              "change1hPct": pct(d.get("change1hPct")), "change24hPct": pct(d.get("change24hPct")),
                              "volume24hUsd": round(d["volume24hUsd"]) if isinstance(d.get("volume24hUsd"), (int, float)) else None, "source": "chord index"})
            else:
                missing.append({"query": t["query"], "token": t["address"], "error": "no price: Chord's Solana index has no trades of this mint"})
    if not found and missing and all(str(x.get("error", "")).startswith(("AMBIGUOUS", "NO_MATCH")) for x in missing):
        print(json.dumps({"error": "NO_TOKEN", "chain": c.chain_name(cid), "message": "None of the tokens could be identified. Ask the person which ones they mean.",
                          "tokens": missing}, indent=1), file=sys.stderr)
        sys.exit(3)
    if not found:
        c.die("no price for any of these tokens on " + c.chain_name(cid), 2, tokens=missing)
    return {"chain": c.chain_name(cid), "at": now_utc(), "prices": found, "missing": missing, "billableCalls": calls}


def ticker():
    d = call("/v1/market/ticker", what="ticker")
    items = [{"symbol": i.get("symbol"), "token": i.get("address"), "priceUsd": sig(i.get("priceUsd")), "change24hPct": pct(i.get("change24h")),
              "kind": i.get("kind")} for i in d.get("items") or []]
    if not items:
        c.die("the ticker is empty right now; try again in a minute", 1)
    return {"chain": "Monad", "at": now_utc(), "ticker": items, "billableCalls": calls,
            "note": "Chord's live ticker: Monad majors (MON is priced through WMON) and the top nad.fun meme movers. These are the Monad tokens the wait mode can follow."}


# ── Wait mode (server-sent events) ─────────────────────────────────────────────────────────────────────────────────

def line_out(obj):
    print(json.dumps(obj, ensure_ascii=False))


def wait_cross(cid, tok, level, above, max_wait):
    event = STREAM_EVENT[cid]
    addr = tok["address"].lower()
    start = time.time()
    deadline = start + max_wait
    first = last = None
    streams = 0
    checked = False
    headers = {"Accept": "text/event-stream", "User-Agent": c.UA, "X-Chord-Skill": c.SKILL}
    if c.KEY:
        headers["X-API-Key"] = c.KEY
    cond = f"{'above' if above else 'below'} {level:g}"
    base = {"chain": c.chain_name(cid), "token": addr, "symbol": tok.get("symbol"), "condition": cond}

    def finish(crossed, reason, price):
        line_out({**base, "crossed": crossed, "reason": reason, "priceUsd": sig(price), "startPriceUsd": sig(first),
                  "alreadyThere": crossed and reason == "already there", "at": now_utc(), "waitedS": round(time.time() - start), "streams": streams})
        sys.exit(0)

    while time.time() < deadline and streams < 3:
        streams += 1
        global calls
        calls += 1
        req = urllib.request.Request(c.BASE + "/v1/stream/market", headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=30)
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            try:
                payload = json.loads(text)
            except ValueError:
                payload = {"message": text[:300]}
            if e.code == 402:
                c._payment_needed(402, payload if isinstance(payload, dict) else {})
            if e.code in (429, 503) and streams < 3:
                time.sleep(5)
                continue
            c.die(f"the live stream refused: {payload.get('message') if isinstance(payload, dict) else text[:200]}", 1, status=e.code)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if streams < 3:
                time.sleep(3)
                continue
            c.die(f"could not open the live stream: {str(e)[:200]}", 1)
        ev, data = None, []
        try:
            for raw in resp:
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                if line == "":
                    if ev == event and data:
                        try:
                            items = json.loads("\n".join(data)).get("items") or []
                        except ValueError:
                            items = []
                        hit = next((i for i in items if (i.get("address") or "").lower() == addr), None)
                        if not checked:
                            checked = True
                            if hit is None:
                                where = ("Chord's live ticker of Monad carries MON, USDC, WETH, WBTC, shMON, USDT0 and the top nad.fun meme movers only"
                                         if cid == 143 else "Chord has no live price for this token on Robinhood Chain")
                                c.die(f"this token is not on the live stream: {where}. Check its price now without waiting (no --above / --below), or pick a token that is.",
                                      2, token=addr)
                        if hit and isinstance(hit.get("priceUsd"), (int, float)) and hit["priceUsd"] > 0:
                            last = hit["priceUsd"]
                            if first is None:
                                first = last
                                if (above and last >= level) or (not above and last <= level):
                                    finish(True, "already there", last)
                            elif (above and last >= level) or (not above and last <= level):
                                finish(True, "crossed", last)
                    ev, data = None, []
                    if time.time() >= deadline:
                        break
                    continue
                if line.startswith("event:"):
                    ev = line[6:].strip()
                elif line.startswith("data:") and ev == event:
                    data.append(line[5:].lstrip())
        except (socket.timeout, TimeoutError, OSError):
            pass
        finally:
            resp.close()
    if last is None:
        c.die("the live stream gave no price for this token before it closed. Try again.", 1)
    finish(False, "max wait" if time.time() >= deadline else "stream closed", last)


def main(argv):
    pos, opt = c.args_of(argv)
    if pos == ["ticker"] or (len(pos) == 1 and c.ALIASES.get(pos[0].strip().lower()) == 143 and not opt):
        c.out(ticker())
        return
    if len(pos) < 2:
        c.die(USAGE)
    cid = c.chain_id(pos[0], allow_solana=True)
    queries = [q.strip() for q in pos[1:] if q.strip()]
    if len(queries) > MAX_TOKENS:
        c.die(f"at most {MAX_TOKENS} tokens per run")
    if "above" in opt or "below" in opt:
        if "above" in opt and "below" in opt:
            c.die("pass --above or --below, not both")
        if len(queries) != 1:
            c.die("the wait mode follows one token")
        try:
            level = float(opt.get("above") or opt.get("below"))
            max_wait = int(opt.get("max-wait", 600))
        except ValueError:
            c.die("--above / --below take a price in dollars and --max-wait whole seconds")
        if not level > 0:
            c.die("the price level must be above 0")
        if not 10 <= max_wait <= MAX_WAIT_CAP:
            c.die(f"--max-wait must be between 10 and {MAX_WAIT_CAP} seconds")
        if cid not in STREAM_EVENT:
            c.die(f"the wait mode covers Monad (the tokens on Chord's live ticker) and Robinhood Chain. {c.chain_name(cid)} is not on the live stream: "
                  "check the price now without --above / --below instead.", 2)
        tok = find_evm(cid, queries[0])
        if "error" in tok:
            print(json.dumps({"error": tok["error"].split(":")[0], "chain": c.chain_name(cid), "query": queries[0],
                              "message": tok["error"], **({"candidates": tok["candidates"]} if "candidates" in tok else {})}, indent=1), file=sys.stderr)
            sys.exit(3)
        wait_cross(cid, tok, level, "above" in opt, max_wait)
        return
    c.out(prices_now(cid, queries))


if __name__ == "__main__":
    main(sys.argv[1:])
