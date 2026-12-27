#!/usr/bin/env python3
"""Swap (ChordSI): the best route for a token swap on Monad, Robinhood Chain, Arc, Avalanche, Base, BNB Chain, Arbitrum
and Ethereum. It never signs and never sends: the most it does is ask Chord for an UNSIGNED transaction, and only after
the person said yes (--user-confirmed).

usage:
  swap.py quote CHAIN TOKEN_IN TOKEN_OUT AMOUNT [--wallet 0x..] [--slippage-bps 50] [--save FILE]
  swap.py build QUOTE_FILE WALLET --user-confirmed
  swap.py simulate QUOTE_FILE

AMOUNT is in human units of TOKEN_IN ("50", "0.25"). TOKEN_* is a symbol or a 0x address.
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

c.SKILL = "swap"
SCRIPT = os.path.basename(__file__)

# Chord's router proxy: the same address on every EVM chain Chord routes on.
ROUTER = "0x1b1fee89a381e595fe6536b99ba91f3e16e9601a"
QUOTE_MAX_AGE_S = 60
# Symbols that skip the (billable) safety check when they come from Chord's curated list of the chain. Anything else,
# and anything off the list, gets the check before a quote is shown.
MAJORS = {"USDC", "USDT", "USDT0", "USDC.E", "DAI", "USDG", "AUSD", "USD1", "PYUSD", "EURC", "USDE", "SUSDE", "GHO",
          "WETH", "WBTC", "CBBTC", "BTCB", "WMON", "WAVAX", "WBNB", "WSTETH", "WEETH", "SHMON", "SMON", "GMON", "APRMON"}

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


# ── Tokens ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def slim(t, source):
    return {"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "decimals": t.get("decimals"),
            "tags": t.get("tags") or [], "verified": t.get("verified"), "source": source}


def find_token(cid, query, role):
    """A symbol or 0x address → one token. Chord's curated list of the chain first, then its free search (every token
    traded there in 24 h). Several tokens with one symbol = exit 3 with the candidates: the person picks, never us."""
    q = query.strip()
    meta = c.CHAINS[cid]
    if cid == 5042 and q.lower() == c.ZERO:
        q = c.ARC_USDC  # on Arc the zero address is the 6-decimal USDC predeploy
    if meta["native"] and (q.upper() == meta["native"] or q.lower() == c.ZERO):
        return {"symbol": meta["native"], "name": f"{meta['native']} (native coin)", "address": c.ZERO, "decimals": 18, "tags": ["native"], "source": "native"}
    lst = c.token_list(cid)
    if c.ADDR_RE.match(q):
        for t in lst:
            if (t.get("address") or "").lower() == q.lower():
                return slim(t, "curated list")
        for t in search(cid, q):
            if (t.get("address") or "").lower() == q.lower() and isinstance(t.get("decimals"), int):
                return slim(t, "search")
        d = c._detail(cid, q)
        if d:
            return {**d, "tags": [], "source": "chain index"}
        c.die(f"{role}: {q} is not a token Chord can read on {meta['name']}; its decimals are unknown. Do not guess them.", 2)
    exact = [slim(t, "curated list") for t in lst if (t.get("symbol") or "").lower() == q.lower()]
    if not exact or q.upper() not in MAJORS:
        # A meme symbol on the list can still be a copy (Ethereum's list holds a taxed "PEPE", not the real one): any other
        # traded token with the same symbol makes it a question for the person.
        seen = {t["address"].lower() for t in exact}
        exact += [slim(t, "search") for t in search(cid, q) if (t.get("symbol") or "").lower() == q.lower()
                  and isinstance(t.get("decimals"), int) and (t.get("address") or "").lower() not in seen]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        print(json.dumps({"error": "AMBIGUOUS", "role": role, "chain": meta["name"], "query": query,
                          "message": "Several tokens share this symbol. Show the person the candidates with full addresses and ask which one, then pass the 0x address.",
                          "candidates": exact[:10]}, indent=1), file=sys.stderr)
        sys.exit(3)
    near = [slim(t, "curated list (partial match)") for t in lst
            if q.lower() in (t.get("symbol") or "").lower() or q.lower() in (t.get("name") or "").lower()][:10]
    print(json.dumps({"error": "NO_MATCH", "role": role, "chain": meta["name"], "query": query,
                      "message": "No token with this symbol on this chain. Ask the person for the contract address.", "nearMatches": near}, indent=1), file=sys.stderr)
    sys.exit(3)


def search(cid, q):
    d = c.api("/v1/tokens/search", {"chain": cid, "q": q, "limit": 25, "listed": 1 if cid == 143 else None})
    return (d.get("tokens") or []) if isinstance(d, dict) and "__http_error__" not in d else []


def needs_check(cid, tok):
    if tok["address"] == c.ZERO or tok["source"] == "native":
        return False
    # A major symbol on the curated list, unless Chord tags it a meme or marks it unverified (copies of USDT / WETH exist).
    if (tok["source"] == "curated list" and str(tok.get("symbol") or "").upper() in MAJORS
            and "meme" not in (tok.get("tags") or []) and tok.get("verified") is not False):
        return False
    if cid == 4663 and tok["source"] == "curated list" and "stock" in (tok.get("tags") or []):
        return False  # the issuer's tokenized shares (GET /v1/rh/stocks)
    return True


def safety(cid, tok):
    """Chord's token check (GET /v1/security/token: billable, so only for tokens that are not a listed major)."""
    d = c.api(f"/v1/security/token/{cid}/{tok['address']}")
    if isinstance(d, dict) and "__http_error__" in d:
        return {"checked": False, "verdict": "unknown", "why": d.get("message") or d.get("error")}
    checks = d.get("checks") or []
    pick = lambda st: [{"check": x.get("label"), "detail": x.get("detail"), "source": x.get("source")} for x in checks if x.get("status") == st]
    facts = d.get("facts") or {}
    return {"checked": True, "verdict": d.get("verdict"), "score": d.get("score"), "partial": d.get("partial"),
            "failed": pick("fail"), "warnings": pick("warn"), "unknown": [x.get("label") for x in checks if x.get("status") == "unknown"],
            "facts": {k: facts.get(k) for k in ("buyTaxPct", "sellTaxPct", "honeypot", "holders", "top10Pct", "ownerRenounced", "mintable") if k in facts}}


# ── Quote ───────────────────────────────────────────────────────────────────────────────────────────────────────────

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
    return {k: q[k] for k in ("valueUnknown", "sellBackUsd", "taxUnknown", "saleCheck", "saleBelowPct") if q.get(k)}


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
    if s.get("taxUnknown"):
        w.append("Chord could not check this token for a transfer tax. If it has one, less than shown arrives: say so before the trade.")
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


def cmd_quote(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 4:
        c.die("usage: swap.py quote CHAIN TOKEN_IN TOKEN_OUT AMOUNT [--wallet 0x..] [--slippage-bps 50] [--save FILE]")
    if c.is_solana(pos[0]):
        c.die("Solana swaps use the solana-swap skill (scripts/solana_swap.py), not this one.")
    cid = c.chain_id(pos[0])
    try:
        slip = int(opt.get("slippage-bps", 50))
    except ValueError:
        c.die("--slippage-bps must be a whole number")
    if not 1 <= slip <= 5000:
        c.die("--slippage-bps must be between 1 and 5000")
    wallet = c.wallet(opt["wallet"]) if opt.get("wallet") else None
    tin = find_token(cid, pos[1], "tokenIn")
    tout = find_token(cid, pos[2], "tokenOut")
    if tin["address"].lower() == tout["address"].lower():
        c.die("tokenIn and tokenOut are the same token")
    if not isinstance(tin.get("decimals"), int) or not isinstance(tout.get("decimals"), int):
        c.die("a token's decimals are unknown; ask the person for the contract address")
    raw = c.to_raw(pos[3], tin["decimals"])
    name = c.chain_name(cid)

    check = safety(cid, tout) if needs_check(cid, tout) else {"checked": False, "why": "native coin or a listed major: no check needed"}
    if check.get("verdict") == "avoid":
        c.out({"refused": True, "chain": name, "token": {k: tout[k] for k in ("symbol", "name", "address")}, "safety": check,
               "message": "Chord's token check says avoid. Do not quote or build this swap; tell the person why (the failed checks)."})
        sys.exit(2)

    saved, s = chord_quote(cid, tin, tout, raw, slip)
    if saved is None:
        why = s
        saved, s = meta_quote(cid, tin, tout, raw, slip, wallet)
        if s is None:
            m = saved["meta"]
            if any(str(x).startswith("NO_SELL_BACK") for x in m.get("warnings") or []):
                c.die(f"NO_SELL_BACK: {m.get('message')} Do not build anything.", 2, chordReason=why)
            c.die("No route: neither Chord's router nor any fallback aggregator can fill this swap. Do not build anything.", 2, chordReason=why)
    summary = {
        "chain": {"id": cid, "name": name},
        "sell": {"symbol": tin["symbol"], "address": tin["address"], "decimals": tin["decimals"], "amount": c.to_human(raw, tin["decimals"]), "amountRaw": raw},
        "buy": {"symbol": tout["symbol"], "address": tout["address"], "decimals": tout["decimals"]},
        **s,
        "approvalNeeded": tin["address"] != c.ZERO,
        "safety": check,
    }
    warnings = warnings_for(s, tin, tout, name)
    if check.get("verdict") in ("caution", "unknown") or check.get("partial"):
        warnings.append("The token check is not clean: list its failed and unknown checks and let the person decide.")
    problems = meta_problems(saved["meta"], cid) if saved["kind"] == "meta" else []
    summary["warnings"] = warnings
    summary["problems"] = problems
    summary["quotedAt"] = int(time.time())
    summary["maxAgeSeconds"] = QUOTE_MAX_AGE_S
    path = opt.get("save") or os.path.join(tempfile.gettempdir(), f"chordsi-swap-{cid}-{int(time.time() * 1000)}.json")
    with open(path, "w") as f:
        json.dump({"skill": c.SKILL, **saved, "chain": cid, "savedAt": summary["quotedAt"], "slippageBps": slip, "wallet": wallet,
                   "tokens": {"in": tin, "out": tout}, "summary": summary}, f)
    summary["quoteFile"] = path
    summary["next"] = f"Show the person the amount, route, fee and minimum received, then wait for an explicit yes in a new message before: {SCRIPT} build QUOTE_FILE WALLET --user-confirmed"
    c.out(summary)
    if problems:
        sys.exit(2)


# ── Build and simulate ──────────────────────────────────────────────────────────────────────────────────────────────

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


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmds = {"quote": cmd_quote, "build": cmd_build, "simulate": cmd_simulate}
    if argv[0] not in cmds:
        c.die(f"unknown command '{argv[0]}'. Commands: quote, build, simulate.")
    cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
