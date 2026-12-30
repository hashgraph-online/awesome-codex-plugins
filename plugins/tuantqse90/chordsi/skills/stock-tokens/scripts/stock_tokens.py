#!/usr/bin/env python3
"""Stock Tokens (ChordSI): tokenized stocks (NVDA, TSLA, ...) on Robinhood Chain (4663), priced against the real share.
It never signs and never sends: the most it does is ask Chord for an UNSIGNED transaction, and only after the person
said yes (--user-confirmed).

usage:
  stock_tokens.py list [--sort volume|change|gap|name] [--limit 20]
  stock_tokens.py price SYMBOL
  stock_tokens.py quote SYMBOL USD [--with USDG|ETH] [--wallet 0x..] [--slippage-bps 50] [--save FILE]
  stock_tokens.py sell SYMBOL AMOUNT [--for USDG|ETH] [--wallet 0x..] [--slippage-bps 50] [--save FILE]
  stock_tokens.py build QUOTE_FILE WALLET --user-confirmed
  stock_tokens.py simulate QUOTE_FILE

quote = buy SYMBOL for a dollar amount (USD) paid in USDG (default) or ETH. sell = sell AMOUNT stock tokens.
SYMBOL is a ticker (NVDA), a company name (nvidia) or the token address.
"""
import io
import json
import os
import sys
import tempfile
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "stock-tokens"
SCRIPT = os.path.basename(__file__)
RH = 4663

# Chord's router proxy: the same address on every EVM chain Chord routes on.
ROUTER = "0x1b1fee89a381e595fe6536b99ba91f3e16e9601a"
QUOTE_MAX_AGE_S = 60

# The ONLY contracts a meta-aggregator transaction may target or ask an approval for, per provider and chain. A pinned
# copy of Chord's own allowlist: the API checks its list, this is a second, independent check before a wallet sees it.
EVM = (143, 4663, 5042, 43114, 8453, 56, 42161, 1)
META_ROUTERS = {
    "chord": {ch: [ROUTER] for ch in EVM},
    "kyberswap": {ch: ["0x6131b5fae19ea4f9d964eac0408e4408b66337b5"] for ch in EVM},
    "monorail": {143: ["0xa68a7f0601effdc65c64d9c47ca1b18d96b4352c"]},
    "lifi": {143: ["0x026f252016a7c47cdef1f05a3fc9e20c92a49c37"], 4663: ["0xb477751b76cf82d00a686a1232f5fcd772414af3"],
             5042: ["0xa4072583658fae592a3506a42431cb6316a8d40b"],
             **{ch: ["0x1231deb6f5749ef6ce6943a275a1d3e7486f4eae"] for ch in (43114, 8453, 56, 42161, 1)}},
    "relay": {ch: ["0xccc88a9d1b4ed6b0eaba998850414b24f1c315be", "0xb92fe925dc43a0ecde6c8b1a2709c170ec4fff4f",
                   "0x5567954cd026cebfe486062cb75848e0f1c12e58", "0x0729e2a4716d9f7dd17858d5d504426d228697f7"] for ch in EVM},
}
PROVIDER_NAMES = {"chord": "Chord router", "kyberswap": "KyberSwap", "monorail": "Monorail", "lifi": "LI.FI", "relay": "Relay"}
REFERENCE_NOTE = ("referencePriceUsd is the real share's price as Chord reads it: source xyz-perp = the trade.xyz perpetual's mark on "
                  "Hyperliquid (tracks the share around the clock, may carry a premium when the US market is closed); catalogue = the "
                  "issuer's rate at the last refresh; null = no reference for this stock. The token tracks the share; it is not the share.")


# ── Trade core (same code as the swap skill: quote with Chord's router, fall back to the meta-aggregator, build,
#    simulate) ──────────────────────────────────────────────────────────────────────────────────────────────────

def slim(t, source):
    return {"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "decimals": t.get("decimals"),
            "tags": t.get("tags") or [], "verified": t.get("verified"), "source": source}


def quiet_api(*a, **k):
    """c.api without its stderr line when the call fails (the caller falls back). A 402 still stops with exit 4."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        return c.api(*a, **k)
    except SystemExit as e:
        if e.code == 4:
            sys.stderr = old
            print(buf.getvalue(), file=sys.stderr, end="")
            raise
        return {"__http_error__": 503, "error": "API_UNAVAILABLE"}
    finally:
        sys.stderr = old


def pct(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def sale_note(q):
    """A quote does not wait to hear whether the bought amount can be sold again (saleCheck "pending"): ask, and put the answer over it.
    No answer reads "unknown", which is not a yes and never stops the quote itself."""
    if q.get("saleCheck") != "pending":
        return q
    path, _, query = str(q.get("saleCheckPath") or "").partition("?")
    late = quiet_api(path, dict(urllib.parse.parse_qsl(query)), retries=0) if path == "/v1/quote/sale" else None
    if not isinstance(late, dict) or "__http_error__" in late:
        late = {"saleCheck": "unknown"}
    out = {k: v for k, v in q.items() if k not in ("saleCheck", "saleCheckPath")}
    if late.get("valueUnknown"):
        out["valueLossPct"] = out["valueLossUsd"] = None
    out.update(late)
    return out


def loss_notes(q):
    return {k: q[k] for k in ("valueUnknown", "sellBackUsd", "saleCheck", "saleBelowPct") if q.get(k)}


def chord_quote(cid, tin, tout, raw, slip):
    q = quiet_api("/v1/quote", {"chain": cid, "inputMint": tin["address"], "outputMint": tout["address"], "amount": raw, "slippageBps": slip}, retries=0)
    if not isinstance(q, dict) or "__http_error__" in q or not (q.get("routePlan") or []):
        return None, (q.get("noRouteReason") or q.get("error") or "no route") if isinstance(q, dict) else "no route"
    q = sale_note(q)
    gross, fee = int(q["outputAmount"]), int(q.get("feeAmount") or 0)
    known = {t["address"].lower(): t["symbol"] for t in (tin, tout)}
    name = lambda a: known.get(str(a or "").lower(), a)
    s = {
        "provider": "chord", "providerName": PROVIDER_NAMES["chord"],
        "expectedOut": c.to_human(gross - fee, tout["decimals"]),
        "minimumReceived": c.to_human(q["otherAmountThreshold"], tout["decimals"]),
        "minimumReceivedRaw": str(q["otherAmountThreshold"]),
        "fee": {"bps": q.get("feeBps"), "amount": c.to_human(fee, tout["decimals"]), "token": tout["symbol"]},
        "slippageBps": q.get("slippageBps", slip), "priceImpactPct": q.get("priceImpactPct"), "valueLossPct": q.get("valueLossPct"),
        "route": [{"dex": st["swapInfo"].get("dex"), "percent": st.get("percent"), "from": name(st["swapInfo"].get("inputMint")),
                   "to": name(st["swapInfo"].get("outputMint"))} for st in q["routePlan"]],
        "router": ROUTER,
    }
    s.update(loss_notes(q))
    if q.get("preliminary"):
        s["preliminary"] = True
    return {"kind": "chord", "quote": q}, s


def meta_quote(cid, tin, tout, raw, slip, wallet):
    params = {"chain": cid, "tokenIn": tin["address"], "tokenOut": tout["address"], "amount": raw, "slippageBps": slip}
    m = c.api("/v1/meta/quote", dict(params, taker=wallet) if wallet else params)
    if isinstance(m, dict) and "__http_error__" in m:
        c.die(f"no quote: {m.get('message') or m.get('error')}", 1, status=m["__http_error__"], apiError=m.get("error"))
    prov = m.get("provider")
    if prov is None:
        return {"kind": "meta", "params": params, "meta": m}, None
    m = sale_note(m)
    s = {
        "provider": prov, "providerName": PROVIDER_NAMES.get(prov, prov), "fallbackReason": m.get("fallbackReason"),
        "expectedOut": c.to_human(m["amountOut"], tout["decimals"]),
        "minimumReceived": c.to_human(m["minAmountOut"], tout["decimals"]), "minimumReceivedRaw": str(m["minAmountOut"]),
        "fee": {"bps": m.get("feeBps")}, "slippageBps": m.get("slippageBps"),
        "priceImpactPct": m.get("priceImpactPct"), "valueLossPct": m.get("valueLossPct"),
        "route": (m.get("route") or {}).get("venues"),
        "router": (m.get("tx") or {}).get("to") or (m.get("approval") or {}).get("spender"),
    }
    s.update(loss_notes(m))
    if m.get("simulation") is not None:
        s["simulation"] = m["simulation"]
    if m.get("warnings"):
        s["apiWarnings"] = m["warnings"]
    return {"kind": "meta", "params": params, "meta": m}, s


def meta_problems(m, cid):
    """Why a meta answer must not be signed (empty = nothing found)."""
    problems = []
    prov = m.get("provider")
    allowed = [a.lower() for a in (META_ROUTERS.get(prov) or {}).get(cid, [])]
    tx = m.get("tx") or {}
    if tx:
        if str(tx.get("to", "")).lower() not in allowed:
            problems.append(f"transaction.to {tx.get('to')} is not a known {PROVIDER_NAMES.get(prov, prov)} router on chain {cid}: DO NOT SIGN")
        if int(tx.get("chainId") or 0) != cid:
            problems.append(f"transaction.chainId {tx.get('chainId')} is not the quoted chain {cid}: DO NOT SIGN")
        sim = m.get("simulation") or {}
        if sim.get("ok") is False:
            problems.append(f"the simulation reverted ({sim.get('revert')}): DO NOT SIGN")
        elif sim.get("ok") is not True and prov != "chord":
            problems.append("a third-party transaction without a passing simulation: DO NOT SIGN")
    ap = m.get("approval")
    if ap and str(ap.get("spender", "")).lower() not in allowed:
        problems.append(f"approval spender {ap.get('spender')} is not a known {PROVIDER_NAMES.get(prov, prov)} router on chain {cid}: DO NOT APPROVE")
    return problems


def warnings_for(s, tin, tout, chain_name):
    w = []
    if s.get("provider") not in (None, "chord"):
        w.append(f"Chord's own router had no route ({s.get('fallbackReason')}). This quote is from {s['providerName']}, another aggregator: say so, and show its router as the approval spender.")
    for label in ("priceImpactPct", "valueLossPct"):
        v = pct(s.get(label))
        if v is not None and v >= 5:
            w.append(f"{label} is {v}%: recommend a smaller amount.")
        elif v is not None and v >= 2:
            w.append(f"{label} is {v}%: say it plainly in the summary.")
    if s.get("valueUnknown"):
        w.append(f"Chord found a sale for about ${s['sellBackUsd']} of the bought token, not for all of it: say so before anything else." if s.get("sellBackUsd")
                 else "Chord found no way to sell the bought token back: say so before anything else." if s["valueUnknown"] == "no_way_back"
                 else "Chord has seen no trade of this token yet, so it could not check that it can be sold: say so before anything else." if s["valueUnknown"] == "never_bought"
                 else "Chord cannot say what this trade loses: one of the tokens has no price. Say so in the summary.")
    if s.get("saleCheck") == "unknown":
        w.append("Chord could not check that the bought token can be sold again. Say so before the person decides.")
    if s.get("saleBelowPct"):
        w.append(f"Selling the bought token now would pay about {s['saleBelowPct']}% less than its market price: say it in the summary.")
    if s.get("preliminary"):
        w.append("Preliminary (fast) quote: quote again before building.")
    try:
        exp, mn = float(s["expectedOut"]), float(s["minimumReceived"])
        gap = (exp - mn) / exp * 100 if exp > 0 else 0
        if gap > (s.get("slippageBps") or 50) / 100 + 0.05:
            w.append(f"The minimum received is {gap:.2f}% under the expected output, wider than the slippage asked: a leg of this route cannot be "
                     "checked on chain before the trade, so the router keeps a wider floor. Show both numbers.")
    except (KeyError, TypeError, ValueError):
        pass
    for t in (tin, tout):
        if t["source"] in ("search", "chain index"):
            w.append(f"{t['symbol'] or t['address']} ({t['address']}) is not on Chord's curated list for {chain_name}: show the full address.")
    return w


def load(path):
    try:
        with open(path) as f:
            saved = json.load(f)
    except (OSError, ValueError) as e:
        c.die(f"cannot read quote file {path}: {e}")
    if saved.get("skill") != c.SKILL or saved.get("kind") not in ("chord", "meta"):
        c.die(f"not a quote file written by {SCRIPT}")
    return saved


def approve_data(spender, amount):
    return "0x095ea7b3" + spender[2:].lower().rjust(64, "0") + format(int(amount), "x").rjust(64, "0")


def cmd_build(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) != 2:
        c.die(f"usage: {SCRIPT} build QUOTE_FILE WALLET --user-confirmed")
    if not opt.get("user-confirmed"):
        c.die("refused: show the person the quote (amount, route, fee, minimum received) and wait for their explicit yes in a new message, then run again with --user-confirmed. Never pass this flag on their behalf.")
    path, saved = pos[0], load(pos[0])
    wallet = c.wallet(pos[1])
    age = int(time.time()) - int(saved.get("savedAt") or 0)
    if age > QUOTE_MAX_AGE_S:
        print(json.dumps({"error": "STALE_QUOTE", "ageSeconds": age, "message": "The quote is older than a minute. Quote again, show the new numbers and ask again."}), file=sys.stderr)
        sys.exit(3)
    cid, old = saved["chain"], saved["summary"]
    tin, tout = saved["tokens"]["in"], saved["tokens"]["out"]
    problems = []
    if saved["kind"] == "chord":
        d = c.ok(c.api("/v1/swap", body={"quoteResponse": saved["quote"], "userPublicKey": wallet, "slippageBps": saved.get("slippageBps", 50), "chain": cid}), "build")
        tx = d.get("transaction") or {}
        if str(tx.get("to", "")).lower() != ROUTER:
            problems.append(f"transaction.to {tx.get('to')} is not the Chord router {ROUTER}: DO NOT SIGN")
        if int(tx.get("chainId") or cid) != cid:
            problems.append(f"transaction.chainId {tx.get('chainId')} is not the quoted chain {cid}: DO NOT SIGN")
        approval = None
        if tin["address"] != c.ZERO:
            amt = old["sell"]["amountRaw"]
            approval = {"token": tin["address"], "spender": tx.get("to"), "amountRaw": amt, "amount": old["sell"]["amount"],
                        "transaction": {"to": tin["address"], "data": approve_data(tx.get("to") or ROUTER, amt), "value": "0", "chainId": cid}}
        provider, sim = "chord", None
    else:
        m = c.ok(c.api("/v1/meta/swap", body=dict(saved["params"], taker=wallet)), "build")
        tx = m.get("tx") or {}
        problems += meta_problems(m, cid)
        if not tx:
            problems.append("the answer carries no transaction")
        if m.get("provider") != old.get("provider"):
            problems.append(f"the provider changed from {old.get('providerName')} to {PROVIDER_NAMES.get(m.get('provider'), m.get('provider'))} since the confirmed quote: show the new numbers and ask again")
        elif int(m.get("minAmountOut") or 0) < int(old.get("minimumReceivedRaw") or 0):
            problems.append(f"the minimum received fell to {c.to_human(m.get('minAmountOut') or 0, tout['decimals'])} {tout['symbol']} from the confirmed {old.get('minimumReceived')}: show it and ask again")
        if sale_note(m).get("valueUnknown") == "no_way_back" and old.get("valueUnknown") != "no_way_back":
            problems.append("Chord now finds no way to sell the bought token back, which the person has not heard: show it and ask again")
        approval = m.get("approval")
        if approval:
            approval = dict(approval, transaction={"to": approval.get("token"), "data": approve_data(approval["spender"], approval["amount"]), "value": "0", "chainId": cid})
            if approval.get("resetFirst"):
                approval["note"] = "This token reverts a new approval while an old one is left: approve 0 to this spender first, then this amount."
        for w in m.get("warnings") or []:
            if str(w).startswith("INSUFFICIENT_BALANCE"):
                problems.append(f"{w}: do not send; tell the person how much they are short")
        provider, sim = m.get("provider"), m.get("simulation")
    saved["built"] = {"wallet": wallet, "tx": tx, "approval": approval, "at": int(time.time())}
    with open(path, "w") as f:
        json.dump(saved, f)
    c.out({
        "unsigned": True, "chain": old["chain"], "from": wallet, "provider": provider,
        "approval": approval,
        "transaction": tx,
        "simulation": sim,
        "summary": {k: old.get(k) for k in ("sell", "buy", "expectedOut", "minimumReceived", "fee", "priceImpactPct", "route")},
        "problems": problems,
        "next": ("Do not sign: " + problems[0]) if problems else
                ("The person's own wallet signs. Approval first (exactly this amount, never unlimited) when present, wait for it to land, "
                 f"then the transaction unchanged. Optional check before signing: {SCRIPT} simulate QUOTE_FILE."),
    })
    if problems:
        sys.exit(2)


def cmd_simulate(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} simulate QUOTE_FILE   (after build: runs the built transaction from the wallet with eth_call)")
    saved = load(pos[0])
    b = saved.get("built")
    if not b or not b.get("tx", {}).get("to"):
        c.die(f"nothing built yet: run {SCRIPT} build QUOTE_FILE WALLET --user-confirmed first")
    tx, cid, tout = b["tx"], saved["chain"], saved["tokens"]["out"]
    val = str(tx.get("value") or "0")
    val = str(int(val, 16)) if val.startswith("0x") else val
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        r = c.api("/v1/swap/simulate", body={"chain": cid, "from": b["wallet"], "to": tx["to"], "data": tx["data"], "value": val})
    except SystemExit as e:
        sys.stderr = old
        if e.code != 1:
            print(buf.getvalue(), file=sys.stderr, end="")
            raise
        try:
            det = json.loads(buf.getvalue()).get("detail") or {}
        except (ValueError, AttributeError):
            det = {}
        c.die(f"simulation unavailable ({det.get('error') or 'no answer'}: {det.get('message') or 'the API or the chain RPC is busy'}). "
              "This is not a verdict on the swap; try again in a minute.", 1)
    finally:
        sys.stderr = old
    if isinstance(r, dict) and "__http_error__" in r:
        c.die(f"simulation unavailable: {r.get('message') or r.get('error')}. This is not a verdict on the swap.", 1, status=r["__http_error__"])
    res = {"chain": c.chain_name(cid), "from": b["wallet"], "ok": r.get("ok"), "revert": r.get("revert"), "gas": r.get("gas")}
    if r.get("ok") and r.get("amountOut"):
        try:
            res["amountOut"] = c.to_human(r["amountOut"], tout["decimals"]) + f" {tout['symbol']}"
        except (TypeError, ValueError):
            res["amountOutRaw"] = r.get("amountOut")
    if r.get("ok"):
        res["reading"] = "Run from this wallet now, the transaction succeeds."
    elif b.get("approval") and "approved" in str(r.get("revert") or "").lower():
        res["revert"] = "the router cannot pull the input token yet"
        res["reading"] = ("Expected before the approval lands, or when the wallet does not hold the amount. "
                          "Check the balance, send the approval, wait for it to land, then simulate again.")
    else:
        res["reading"] = "It would fail now. Do not send. Typical causes: the wallet lacks the input or gas, or the price moved. Quote again."
    c.out(res)


# ── Stocks ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def r(x, nd):
    return round(x, nd) if isinstance(x, (int, float)) else x


def stocks():
    d = c.ok(c.api("/v1/rh/stocks"), "stock list")
    return d.get("stocks") or [], d.get("updatedAt")


def row(s):
    return {"symbol": s.get("symbol"), "name": str(s.get("name") or "").replace(" • Robinhood Token", ""), "address": s.get("address"),
            "priceUsd": r(s.get("priceUsd"), 4), "referencePriceUsd": s.get("navUsd"), "referenceSource": s.get("navSource"),
            "gapToReferencePct": r(s.get("basisPct"), 3), "change24hPct": r(s.get("change24hPct"), 2),
            "volume24hUsd": r(s.get("volume24h"), 0), "trades24h": s.get("trades24h"),
            "offHours7dSharePct": r((s.get("offHours7d") or {}).get("sharePct"), 1), "marketCapUsd": r(s.get("marketCapUsd"), 0)}


def find_stock(query):
    rows, updated = stocks()
    q = query.strip().lower()
    hit = [s for s in rows if str(s.get("symbol") or "").lower() == q or str(s.get("address") or "").lower() == q]
    if not hit and len(q) >= 3:
        hit = [s for s in rows if q in str(s.get("name") or "").lower()]
    if len(hit) == 1:
        return hit[0], updated
    if len(hit) > 1:
        print(json.dumps({"error": "AMBIGUOUS", "query": query, "message": "Several stock tokens match. Show the person the candidates and ask which one.",
                          "candidates": [{"symbol": s.get("symbol"), "name": row(s)["name"], "address": s.get("address")} for s in hit[:10]]}, indent=1), file=sys.stderr)
        sys.exit(3)
    print(json.dumps({"error": "NO_MATCH", "query": query,
                      "message": f"'{query}' is not one of the {len(rows)} stock tokens on Robinhood Chain. A memecoin may use the same ticker: never trade it as the stock. Run {SCRIPT} list to see them all."}, indent=1), file=sys.stderr)
    sys.exit(3)


def stock_token(s):
    return {"symbol": s.get("symbol"), "name": row(s)["name"], "address": s.get("address"), "decimals": s.get("decimals"), "tags": ["stock"], "verified": True, "source": "stock list"}


def pay_token(sym):
    """USDG (the dollar of Robinhood Chain) or ETH (its native coin), from Chord's list of the chain."""
    u = str(sym or "USDG").strip().upper()
    if u == "ETH":
        return {"symbol": "ETH", "name": "ETH (native coin)", "address": c.ZERO, "decimals": 18, "tags": ["native"], "verified": True, "source": "native"}
    if u != "USDG":
        c.die("pay with USDG or ETH (--with USDG, --with ETH)")
    rows = [t for t in c.token_list(RH) if str(t.get("symbol") or "").upper() == "USDG" and "stablecoin" in (t.get("tags") or [])]
    if len(rows) != 1:
        c.die("could not find USDG on Chord's list for Robinhood Chain; try again later", 1)
    return slim(rows[0], "curated list")


def usd_per_eth(usdg):
    """How many USDG one ETH buys right now, from a live quote (net of Chord's fee)."""
    q = c.ok(c.api("/v1/quote", {"chain": RH, "inputMint": c.ZERO, "outputMint": usdg["address"], "amount": str(10 ** 18), "slippageBps": 50}), "ETH price")
    per = int(q.get("outputAmount") or 0) - int(q.get("feeAmount") or 0)
    if per <= 0:
        c.die("no live ETH price on Robinhood Chain right now; pay with USDG or try again", 1)
    return per


def cmd_list(argv):
    _, opt = c.args_of(argv)
    sort = opt.get("sort", "volume")
    keys = {"volume": lambda s: -(s.get("volume24h") or 0), "change": lambda s: -(s.get("change24hPct") or 0),
            "gap": lambda s: -abs(s.get("basisPct") or 0), "name": lambda s: str(s.get("symbol") or "")}
    if sort not in keys:
        c.die("--sort takes volume, change, gap or name")
    try:
        limit = max(1, min(100, int(opt.get("limit", 20))))
    except ValueError:
        c.die("--limit must be a whole number")
    rows, updated = stocks()
    c.out({"chain": "Robinhood Chain", "count": len(rows), "sort": sort, "updatedAt": updated,
           "stocks": [row(s) for s in sorted(rows, key=keys[sort])[:limit]], "note": REFERENCE_NOTE})


def cmd_price(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} price SYMBOL")
    s, updated = find_stock(pos[0])
    c.out({"chain": "Robinhood Chain", **row(s), "decimals": s.get("decimals"), "lastTradeTs": s.get("lastTradeTs"), "updatedAt": updated,
           "notes": ["priceUsd is the token's last trade on chain, from Chord's index.",
                     "gapToReferencePct = (priceUsd / referencePriceUsd - 1) x 100: positive = the token trades above the share.", REFERENCE_NOTE]})


def trade(argv, side):
    pos, opt = c.args_of(argv)
    if len(pos) != 2:
        c.die(f"usage: {SCRIPT} quote SYMBOL USD [--with USDG|ETH] [--wallet 0x..]" if side == "buy" else f"usage: {SCRIPT} sell SYMBOL AMOUNT [--for USDG|ETH] [--wallet 0x..]")
    try:
        slip = int(opt.get("slippage-bps", 50))
    except ValueError:
        c.die("--slippage-bps must be a whole number")
    if not 1 <= slip <= 5000:
        c.die("--slippage-bps must be between 1 and 5000")
    wallet = c.wallet(opt["wallet"]) if opt.get("wallet") else None
    s, _ = find_stock(pos[0])
    stock = stock_token(s)
    if not isinstance(stock["decimals"], int):
        c.die("this stock token's decimals are unknown right now; try again later", 1)
    pay = pay_token(opt.get("with") if side == "buy" else opt.get("for"))
    usdg = pay if pay["symbol"] == "USDG" else pay_token("USDG")
    nav = s.get("navUsd")
    conv = None
    if side == "buy":
        usd_raw = int(c.to_raw(pos[1], 6))  # dollars, as USDG units (6 decimals)
        if pay["address"] == c.ZERO:
            per = usd_per_eth(usdg)
            raw = str(usd_raw * 10 ** 18 // per)
            conv = {"usdPerEth": c.to_human(per, 6), "ethForUsd": c.to_human(raw, 18), "source": "live quote of 1 ETH to USDG on Robinhood Chain"}
        else:
            raw = str(usd_raw)
        tin, tout = pay, stock
    else:
        raw = c.to_raw(pos[1], stock["decimals"])
        tin, tout = stock, pay
    saved, q = chord_quote(RH, tin, tout, raw, slip)
    if saved is None:
        why = q
        saved, q = meta_quote(RH, tin, tout, raw, slip, wallet)
        if q is None:
            m = saved["meta"]
            if any(str(x).startswith("NO_SELL_BACK") for x in m.get("warnings") or []):
                c.die(f"NO_SELL_BACK: {m.get('message')} Do not build anything.", 2, chordReason=why)
            c.die("No route: neither Chord's router nor any fallback aggregator can fill this trade. Do not build anything.", 2, chordReason=why)
    summary = {
        "chain": {"id": RH, "name": "Robinhood Chain"}, "side": side,
        "stock": {k: row(s)[k] for k in ("symbol", "name", "address", "priceUsd", "referencePriceUsd", "referenceSource", "gapToReferencePct", "offHours7dSharePct")},
        "sell": {"symbol": tin["symbol"], "address": tin["address"], "decimals": tin["decimals"], "amount": c.to_human(raw, tin["decimals"]), "amountRaw": raw},
        "buy": {"symbol": tout["symbol"], "address": tout["address"], "decimals": tout["decimals"]},
        **q,
        "approvalNeeded": tin["address"] != c.ZERO,
    }
    if conv:
        summary["ethConversion"] = conv
    warnings = warnings_for(q, tin, tout, "Robinhood Chain")
    # What one share costs (or fetches) in this trade, next to the real share's price.
    try:
        got = float(q["expectedOut"])
        if side == "buy":
            usd = float(pos[1])
            each = usd / got if got > 0 else None
        else:
            amt = float(pos[1])
            each = (got / amt if pay["symbol"] == "USDG" else got * int(usd_per_eth(usdg)) / 1e6 / amt) if amt > 0 else None
        if each:
            summary["pricePerTokenUsd"] = round(each, 4)
            if isinstance(nav, (int, float)) and nav > 0:
                gap = (each / nav - 1) * 100
                summary["vsReferencePct"] = round(gap, 3)
                if side == "buy" and gap >= 1:
                    warnings.append(f"This buy pays {gap:.2f}% above the real share's price ({nav} USD). Say so; a smaller size or US market hours may cost less.")
                if side == "sell" and gap <= -1:
                    warnings.append(f"This sale gets {-gap:.2f}% less than the real share's price ({nav} USD). Say so.")
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        pass
    if nav is None:
        warnings.append("Chord has no reference price for this stock right now: compare with the share's price yourself before buying.")
    problems = meta_problems(saved["meta"], RH) if saved["kind"] == "meta" else []
    summary.update({"safety": {"checked": False, "why": "an issuer's tokenized share from Chord's stock list"}, "warnings": warnings, "problems": problems,
                    "quotedAt": int(time.time()), "maxAgeSeconds": QUOTE_MAX_AGE_S, "note": REFERENCE_NOTE})
    path = opt.get("save") or os.path.join(tempfile.gettempdir(), f"chordsi-stock-{int(time.time() * 1000)}.json")
    with open(path, "w") as f:
        json.dump({"skill": c.SKILL, **saved, "chain": RH, "savedAt": summary["quotedAt"], "slippageBps": slip, "wallet": wallet,
                   "tokens": {"in": tin, "out": tout}, "summary": summary}, f)
    summary["quoteFile"] = path
    summary["next"] = f"Show the person the amount, route, fee, minimum received and the price against the real share, then wait for an explicit yes in a new message before: {SCRIPT} build QUOTE_FILE WALLET --user-confirmed"
    c.out(summary)
    if problems:
        sys.exit(2)


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmds = {"list": cmd_list, "price": cmd_price, "quote": lambda a: trade(a, "buy"), "buy": lambda a: trade(a, "buy"),
            "sell": lambda a: trade(a, "sell"), "build": cmd_build, "simulate": cmd_simulate}
    if argv[0] not in cmds:
        c.die(f"unknown command '{argv[0]}'. Commands: list, price, quote, sell, build, simulate.")
    cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
