#!/usr/bin/env python3
"""Cross-chain Move (ChordSI): move a token to another chain, with the fee and the wait shown before anything is signed.
It never signs and never sends: it returns UNSIGNED steps for the person's own wallet, and only after their yes
(--user-confirmed).

Two lanes, picked for you:
  chord   Monad, Robinhood Chain and Arc between each other: Chord's own plan (POST /v1/xswap/plan), its router on each side
          and the cheaper rail in the middle (Circle CCTP or Relay), tracked as an order.
  bridge  any other pair (Arbitrum, Base, Ethereum, BNB Chain, Avalanche, Optimism, ...): Relay (default) or LI.FI end to end
          (POST /v1/crosschain/quote): one deposit on the origin chain, the solver delivers on the other side.

usage:
  cross_chain.py quote FROM_CHAIN TOKEN_IN TO_CHAIN TOKEN_OUT AMOUNT WALLET [--recipient 0x..] [--slippage-bps 100]
                       [--via chord|relay|lifi] [--save FILE]
  cross_chain.py build QUOTE_FILE --user-confirmed [--path composed|direct]
  cross_chain.py sent ORDER_ID TX_HASH [--dest]          tell Chord the deposit (or the final swap) was sent: the order moves
  cross_chain.py status QUOTE_FILE | ORDER_ID | REQUEST_ID [--provider relay|lifi] [--tx DEPOSIT_HASH]
  cross_chain.py finish QUOTE_FILE --user-confirmed      the final swap on the destination, once the funds landed
  cross_chain.py orders WALLET                           a wallet's open orders on the chord lane

AMOUNT is in human units of TOKEN_IN. TOKEN_* is a symbol or a 0x address.
"""
import json
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "cross-chain"
SCRIPT = os.path.basename(__file__)
CHORD_LANE = (143, 4663, 5042)  # the chains /v1/xswap serves
ROUTER = "0x1b1fee89a381e595fe6536b99ba91f3e16e9601a"  # Chord's router, the same address on every chain it routes on
QUOTE_MAX_AGE_S = 60
ORDER_RE = re.compile(r"^[a-f0-9]{32}$")
HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
STATES = {
    "pending_origin": "Waiting for the deposit on the origin chain. After the wallet sends it, run: sent ORDER_ID TX_HASH.",
    "bridging": "The deposit landed; the bridge is carrying the funds.",
    "pending_dest": "The funds arrived. The final swap is ready: show destQuote, get a yes, then run finish.",
    "done": "Done: the token is in the wallet on the destination chain.",
    "stuck_dest": "The funds are on the destination chain as the bridge stablecoin; the final swap did not run. The person can swap it there or keep it.",
    "failed_origin": "Nothing moved. Safe to abandon.",
}
GAS = {"user": "the wallet pays", "usdc-gas": "paid in the bridged USDC (Arc)", "solver": "the bridge pays", "none": "no transaction",
       "gasless": "the wallet pays (Chord's app can cover it; an agent signs the final swap as a normal transaction)"}
BRIDGE_STATES = {"waiting": "waiting for the deposit", "depositing": "deposit seen", "pending": "in flight", "submitted": "delivering",
                 "success": "delivered", "delayed": "slower than usual, still in flight", "refund": "refunded on the origin chain",
                 "failure": "failed", "unknown": "unknown to the bridge yet"}


# ── Chains and tokens ───────────────────────────────────────────────────────────────────────────────────────────────

_bridge_chains = {}


def bridge_chains(provider=None):
    key = provider or ""
    if key not in _bridge_chains:
        d = c.ok(c.api("/v1/crosschain/config", {"provider": provider}), "bridge chains")
        _bridge_chains[key] = (d.get("chains") or []) if d.get("enabled") else []
    return _bridge_chains[key]


def chain_of(raw, provider=None):
    s = str(raw).strip().lower().replace(" ", "-")
    if c.is_solana(s):
        c.die("Solana is not covered by this skill: move funds to or from an EVM chain.")
    if s in c.ALIASES:
        return c.ALIASES[s]
    if s.isdigit():
        return int(s)
    for ch in bridge_chains(provider):
        names = {str(ch.get("name") or "").lower(), str(ch.get("displayName") or "").lower().replace(" ", "-")}
        if s in names:
            return int(ch["id"])
    c.die(f"unknown chain '{raw}'. Use a chain name (monad, robinhood, arc, base, arbitrum, ethereum, bnb, avalanche, optimism, ...) or its chain id.")


def chain_label(cid, provider=None):
    if cid in c.CHAINS:
        return c.CHAINS[cid]["name"]
    for ch in bridge_chains(provider):
        if int(ch.get("id")) == cid:
            return ch.get("displayName") or ch.get("name")
    return f"chain {cid}"


def tok(t, source):
    return {"symbol": t.get("symbol"), "address": t.get("address"), "decimals": t.get("decimals"), "source": source}


_lists = {}


def chord_list(cid):
    if cid not in _lists:
        d = c.ok(c.api("/v1/tokens", {"chain": cid}), f"token list of {c.CHAINS[cid]['name']}")
        _lists[cid] = d if isinstance(d, list) else d.get("tokens", [])
    return _lists[cid]


def chord_token(cid, q, role):
    """A token on one of Chord's chains, from its curated list (free)."""
    q = q.strip()
    meta = c.CHAINS[cid]
    if cid == 5042 and q.lower() == c.ZERO:
        q = c.ARC_USDC
    if meta["native"] and (q.upper() == meta["native"] or q.lower() == c.ZERO):
        return {"symbol": meta["native"], "address": c.ZERO, "decimals": 18, "source": "native"}
    lst = chord_list(cid)
    if c.ADDR_RE.match(q):
        for t in lst:
            if str(t.get("address") or "").lower() == q.lower():
                return tok(t, "curated list")
        x = c._detail(cid, q)
        if x:
            return tok(x, "chain index")
        c.die(f"{role}: {q} is not a token Chord can read on {meta['name']}; its decimals are unknown. Do not guess them.")
    return pick(cid, q, role, [tok(t, "curated list") for t in lst if str(t.get("symbol") or "").lower() == q.lower()], meta["name"])


def bridge_token(cid, q, role, provider):
    """A token the bridge provider carries on this chain (GET /v1/crosschain/currencies, free)."""
    q = q.strip()
    if c.ADDR_RE.match(q):
        if cid in c.CHAINS:
            return chord_token(cid, q, role)
        c.die(f"{role}: on {chain_label(cid, provider)} pass the token's symbol (an address alone does not tell its decimals here).")
    d = c.ok(c.api("/v1/crosschain/currencies", {"chainId": cid, "q": q, "provider": provider}), "bridge tokens")
    rows = [r for r in (d.get("currencies") or []) if str(r.get("symbol") or "").lower() == q.lower()]
    verified = [r for r in rows if r.get("verified")]
    cands = [tok(r, "bridge list") for r in (verified or rows)]
    if len(cands) > 1 and cid in c.CHAINS:
        # Several bridge tokens share the symbol (USDT on BNB Chain: three): the one in Chord's curated list is the one people mean.
        known = {str(t.get("address") or "").lower() for t in chord_list(cid)}
        mine = [x for x in cands if str(x.get("address") or "").lower() in known]
        if len(mine) == 1:
            return mine[0]
    return pick(cid, q, role, cands, chain_label(cid, provider), near=d.get("currencies"))


def pick(cid, q, role, exact, chain_name, near=None):
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        print(json.dumps({"error": "AMBIGUOUS", "role": role, "chain": chain_name, "query": q,
                          "message": "Several tokens share this symbol. Show the person the candidates with full addresses and ask which one, then pass the 0x address.",
                          "candidates": exact[:10]}, indent=1), file=sys.stderr)
        sys.exit(3)
    print(json.dumps({"error": "NO_MATCH", "role": role, "chain": chain_name, "query": q,
                      "message": "No token with this symbol on this chain. Ask the person for the contract address.",
                      "nearMatches": [tok(r, "bridge list") for r in (near or [])][:8]}, indent=1), file=sys.stderr)
    sys.exit(3)


def h(raw, dec):
    try:
        return c.to_human(raw, dec) if isinstance(dec, int) and raw not in (None, "") else raw
    except (TypeError, ValueError):
        return raw


def usd(x):
    try:
        return round(float(x), 4)
    except (TypeError, ValueError):
        return None


# ── Reading the answers ─────────────────────────────────────────────────────────────────────────────────────────────

def plan_view(p, tin, tout, known):
    """One candidate of /v1/xswap/plan in plain terms."""
    sym = lambda a: known.get(str(a).lower(), a)
    legs = []
    for leg in p.get("legs") or []:
        if leg.get("kind") == "bridge":
            legs.append({"step": "bridge", "rail": leg.get("rail"), "from": f"{sym(leg['tokenIn'])} on {chain_label(leg['chainIdIn'])}",
                         "to": f"{sym(leg['tokenOut'])} on {chain_label(leg['chainIdOut'])}", "seconds": leg.get("timeEstimateSec")})
        else:
            legs.append({"step": "swap", "chain": chain_label(leg["chainId"]), "from": sym(leg["tokenIn"]), "to": sym(leg["tokenOut"]),
                         "priceImpactPct": leg.get("priceImpactPct"), "venues": leg.get("dexIds"), "feeBps": leg.get("feeBps")})
    f = p.get("fees") or {}
    return {
        "expectedOut": h(p.get("amountOut"), tout["decimals"]), "expectedOutRaw": p.get("amountOut"),
        "rail": p.get("rail"), "railReason": p.get("railReason"), "seconds": p.get("timeEstimateSec"), "steps": legs,
        "fees": {"chordBps": {"origin": (f.get("protocol") or {}).get("originBps"), "destination": (f.get("protocol") or {}).get("destBps")},
                 "bridgeUsd": usd((f.get("bridge") or {}).get("usd")), "bridgeBps": (f.get("bridge") or {}).get("bps"),
                 "networkUsd": usd((f.get("network") or {}).get("usd")), "totalUsd": usd(f.get("totalUsd"))},
        "gas": {"origin": GAS.get((p.get("gas") or {}).get("origin"), (p.get("gas") or {}).get("origin")),
                "destination": GAS.get((p.get("gas") or {}).get("dest"), (p.get("gas") or {}).get("dest"))},
    }


def cost_pct(provider, pct):
    """What the move costs, in percent of the value sent (positive = a cost). Relay signs it negative, Chord's LI.FI reading positive."""
    try:
        v = float(pct)
    except (TypeError, ValueError):
        return None
    return round(-v if provider == "relay" else v, 3)


def bridge_view(q, tout):
    det = q.get("details") or {}
    co = det.get("currencyOut") or {}
    dec = (co.get("currency") or {}).get("decimals")
    dec = dec if isinstance(dec, int) else tout["decimals"]
    fees = q.get("fees") or {}
    part = lambda k: usd((fees.get(k) or {}).get("amountUsd"))
    f = {"originGasUsd": part("gas"), "bridgeUsd": part("relayer"), "appUsd": part("app")}
    f["totalUsd"] = round(sum(v for v in f.values() if v), 4)
    return {
        "provider": q.get("provider"), "tool": det.get("tool"),
        "expectedOut": h(co.get("amount"), dec), "minimumReceived": h(co.get("minimumAmount"), dec), "minimumReceivedRaw": co.get("minimumAmount"),
        "expectedOutUsd": usd(co.get("amountUsd")), "seconds": det.get("timeEstimate"),
        "totalCostPct": cost_pct(q.get("provider"), (det.get("totalImpact") or {}).get("percent")), "fees": f,
        "steps": [s.get("id") for s in q.get("steps") or []], "requestId": q.get("requestId"),
    }


def unsigned_steps(steps, user, chain_in, amount):
    """The bridge's own transactions, checked and passed on verbatim (rewriting a bridge's calldata loses funds)."""
    out, problems = [], []
    for st in steps or []:
        if st.get("kind") != "transaction":
            problems.append(f"step '{st.get('id')}' is a {st.get('kind')}, not a transaction: this skill only hands out transactions")
            continue
        for it in st.get("items") or []:
            d = it.get("data") or {}
            if not d.get("to") or not d.get("data"):
                continue
            if int(d.get("chainId") or chain_in) != chain_in:
                problems.append(f"step '{st.get('id')}' is on chain {d.get('chainId')}, not the origin chain {chain_in}: DO NOT SIGN")
            if d.get("from") and str(d["from"]).lower() != user.lower():
                problems.append(f"step '{st.get('id')}' is from {d['from']}, not the wallet {user}: DO NOT SIGN")
            data = str(d["data"])
            if data[:10].lower() == "0x095ea7b3":
                try:
                    approved = int(data[74:138], 16)
                except ValueError:
                    approved = -1
                if approved != int(amount):
                    problems.append(f"the approval in step '{st.get('id')}' is for {approved}, not exactly {amount}: DO NOT APPROVE")
            out.append({"step": st.get("id"), "description": st.get("description"),
                        "transaction": {"to": d["to"], "data": data, "value": str(d.get("value") or "0"), "chainId": chain_in,
                                        **({"gas": str(d["gas"])} if d.get("gas") else {})}})
    if not out:
        problems.append("the answer carries no transaction to sign")
    return out, problems


# ── Commands ────────────────────────────────────────────────────────────────────────────────────────────────────────

def cmd_quote(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 6:
        c.die(f"usage: {SCRIPT} quote FROM_CHAIN TOKEN_IN TO_CHAIN TOKEN_OUT AMOUNT WALLET [--recipient 0x..] [--slippage-bps 100] [--via chord|relay|lifi]")
    via = opt.get("via")
    if via not in (None, "chord", "relay", "lifi"):
        c.die("--via takes chord, relay or lifi")
    provider = via if via in ("relay", "lifi") else None
    a, b = chain_of(pos[0], provider), chain_of(pos[2], provider)
    if a == b:
        c.die("both chains are the same: that is a swap, not a move (use the swap skill).")
    user = c.wallet(pos[5])
    recipient = c.wallet(opt["recipient"]) if opt.get("recipient") else None
    try:
        slip = int(opt.get("slippage-bps", 100))
    except ValueError:
        c.die("--slippage-bps must be a whole number")
    if not 10 <= slip <= 500:
        c.die("--slippage-bps must be between 10 and 500")
    lane = "chord" if (a in CHORD_LANE and b in CHORD_LANE and via in (None, "chord")) else "bridge"
    if via == "chord" and lane != "chord":
        c.die("the chord lane covers Monad, Robinhood Chain and Arc only; leave out --via for other chains")
    if lane == "chord":
        tin, tout = chord_token(a, pos[1], "tokenIn"), chord_token(b, pos[3], "tokenOut")
    else:
        tin, tout = bridge_token(a, pos[1], "tokenIn", provider), bridge_token(b, pos[3], "tokenOut", provider)
    if not isinstance(tin.get("decimals"), int) or not isinstance(tout.get("decimals"), int):
        c.die("a token's decimals are unknown; ask the person for the contract address")
    raw = c.to_raw(pos[4], tin["decimals"])
    base = {"chainIn": a, "chainOut": b, "from": f"{pos[4]} {tin['symbol']} on {chain_label(a, provider)}", "to": f"{tout['symbol']} on {chain_label(b, provider)}",
            "sell": {**tin, "amount": c.to_human(raw, tin["decimals"]), "amountRaw": raw}, "buy": tout, "wallet": user, "recipient": recipient or user}
    if lane == "chord":
        params = {"user": user, "chainIn": a, "chainOut": b, "tokenIn": tin["address"], "tokenOut": tout["address"], "amount": raw, "slippageBps": slip}
        if recipient:
            params["recipient"] = recipient
        d = c.ok(c.api("/v1/xswap/plan", body=params), "plan")
        known = {str(t.get("address") or "").lower(): t.get("symbol") for ch in (a, b) for t in chord_list(ch)}
        known.update({tin["address"].lower(): tin["symbol"], tout["address"].lower(): tout["symbol"]})
        options = {k: plan_view(d[k], tin, tout, known) for k in ("composed", "direct") if d.get(k)}
        if not options:
            errs = {k: (v or {}).get("message") for k, v in (d.get("errors") or {}).items()}
            c.die("no way to move this right now", 2, reasons=errs)
        best = d.get("best") or next(iter(options))
        chosen = d[best]
        legs = chosen.get("legs") or []
        origin_swap = bool(legs) and legs[0].get("kind") == "swap"
        dest_swap = bool(legs) and legs[-1].get("kind") == "swap" and legs[-1].get("chainId") == b
        notes = []
        if best == "composed" and origin_swap:
            notes.append(f"This plan starts with a swap on {chain_label(a)} into the bridge stablecoin. Do that swap first (the swap skill), then quote the move again with the stablecoin amount that filled."
                         + (" Or build the direct path (--path direct), which needs one deposit." if "direct" in options else ""))
        if best == "composed" and dest_swap:
            notes.append(f"When the funds land on {chain_label(b)}, Chord quotes the final swap again at the amount that arrived; the person signs it there with finish (they need {c.CHAINS[b]['native'] or 'USDC'} for gas on {chain_label(b)}).")
        warnings = []
        for k, v in options.items():
            bps = v["fees"].get("bridgeBps")
            if isinstance(bps, (int, float)) and bps >= 200:
                warnings.append(f"{k}: the bridge fee is {bps / 100:.2f}% of the amount. Say so plainly; a larger amount costs less in percent.")
            for st in v["steps"]:
                if st["step"] == "swap" and isinstance(st.get("priceImpactPct"), (int, float)) and st["priceImpactPct"] >= 2:
                    warnings.append(f"{k}: the swap on {st['chain']} moves the price {st['priceImpactPct']}%. Suggest a smaller amount.")
        summary = {"lane": "chord", **base, "best": best, "options": options, "notes": notes, "warnings": warnings,
                   "errors": {k: (v or {}).get("message") for k, v in (d.get("errors") or {}).items()} or None}
        saved = {"params": params, "best": best, "legs": {k: d[k].get("legs") for k in options},
                 "confirmed": {k: options[k]["expectedOutRaw"] for k in options},
                 "minimums": {"direct": ((((d.get("direct") or {}).get("bridge") or {}).get("details") or {}).get("currencyOut") or {}).get("minimumAmount")}}
        if "direct" in options and saved["minimums"]["direct"]:
            options["direct"]["minimumReceived"] = h(saved["minimums"]["direct"], tout["decimals"])
    else:
        params = {"user": user, "originChainId": a, "destinationChainId": b, "originCurrency": tin["address"], "destinationCurrency": tout["address"],
                  "amount": raw, "slippageBps": slip}
        if recipient:
            params["recipient"] = recipient
        if provider:
            params["provider"] = provider
        q = c.ok(c.api("/v1/crosschain/quote", body=params), "bridge quote")
        view = bridge_view(q, tout)
        steps, problems = unsigned_steps(q.get("steps"), user, a, raw)
        warnings = []
        if isinstance(view.get("totalCostPct"), (int, float)) and view["totalCostPct"] >= 2:
            warnings.append(f"The move costs {view['totalCostPct']}% of the amount (fees and price). Say so plainly; a larger amount costs less in percent.")
        summary = {"lane": "bridge", **base, **view, "warnings": warnings, "problems": problems,
                   "notes": [f"One deposit on {chain_label(a, provider)}" + (" after an exact approval" if "approve" in view["steps"] else "")
                             + f"; {view['provider']} delivers on {chain_label(b, provider)}. The wallet needs gas on {chain_label(a, provider)} only."]}
        saved = {"params": params, "provider": q.get("provider"), "quote": q, "steps": steps, "problems": problems,
                 "confirmed": view["minimumReceivedRaw"]}
    summary["quotedAt"] = int(time.time())
    summary["maxAgeSeconds"] = QUOTE_MAX_AGE_S
    path = opt.get("save") or os.path.join(tempfile.gettempdir(), f"chordsi-xchain-{int(time.time() * 1000)}.json")
    with open(path, "w") as f:
        json.dump({"skill": c.SKILL, "lane": summary["lane"], "savedAt": summary["quotedAt"], "tokens": {"in": tin, "out": tout}, **saved}, f)
    summary["quoteFile"] = path
    summary["next"] = (f"Show the person the amount, what arrives (and the minimum), every fee, the time and who pays gas, then wait for an "
                       f"explicit yes in a new message before: {SCRIPT} build QUOTE_FILE --user-confirmed")
    c.out(summary)
    if summary.get("problems"):
        sys.exit(2)


def load(path):
    try:
        with open(path) as f:
            saved = json.load(f)
    except (OSError, ValueError) as e:
        c.die(f"cannot read quote file {path}: {e}")
    if saved.get("skill") != c.SKILL or saved.get("lane") not in ("chord", "bridge"):
        c.die(f"not a quote file written by {SCRIPT} quote")
    return saved


def cmd_build(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} build QUOTE_FILE --user-confirmed [--path composed|direct]")
    if not opt.get("user-confirmed"):
        c.die("refused: show the person the quote (amount, what arrives, fees, time) and wait for their explicit yes in a new message, then run again with --user-confirmed. Never pass this flag on their behalf.")
    path = pos[0]
    saved = load(path)
    age = int(time.time()) - int(saved.get("savedAt") or 0)
    if age > QUOTE_MAX_AGE_S:
        print(json.dumps({"error": "STALE_QUOTE", "ageSeconds": age, "message": "The quote is older than a minute. Quote again, show the new numbers and ask again."}), file=sys.stderr)
        sys.exit(3)
    p, tin, tout = saved["params"], saved["tokens"]["in"], saved["tokens"]["out"]
    if saved["lane"] == "bridge":
        steps, problems = saved["steps"], list(saved.get("problems") or [])
        out = {"unsigned": True, "lane": "bridge", "provider": saved.get("provider"), "chain": chain_label(p["originChainId"]), "from": p["user"],
               "steps": steps, "problems": problems,
               "track": (f"{SCRIPT} status {path}" if saved.get("provider") == "relay" else f"{SCRIPT} status {path} --tx DEPOSIT_TX_HASH"),
               "next": ("Do not sign: " + problems[0]) if problems else
                       ("The person's own wallet signs and sends the steps in order, unchanged: the approval first (exactly this amount), "
                        "wait for it to land, then the deposit. Then track it.")}
        c.out(out)
        sys.exit(2 if problems else 0)
    path_kind = opt.get("path") or saved["best"]
    if path_kind not in ("composed", "direct") or path_kind not in saved["confirmed"]:
        c.die(f"--path must be one of: {', '.join(saved['confirmed'])}")
    legs = saved["legs"][path_kind] or []
    if path_kind == "composed" and legs and legs[0].get("kind") == "swap":
        c.die(f"This plan starts with a swap on {chain_label(p['chainIn'])} into the bridge stablecoin, and the bridge deposit needs that stablecoin already in "
              "the wallet. Swap first (the swap skill), then quote the move again with the stablecoin amount that filled"
              + (", or build the direct path: --path direct." if "direct" in saved["confirmed"] else "."))
    d = c.ok(c.api("/v1/xswap/order", body=dict(p, path=path_kind)), "order")
    order, q, tol = d.get("order") or {}, d.get("quote") or {}, int(d.get("requoteToleranceBps") or 150)
    problems = []
    agreed = int(saved["confirmed"][path_kind])
    fresh = int(q.get("amountOut") or 0)
    if fresh < agreed - agreed * tol // 10000:
        problems.append(f"what arrives fell to {h(fresh, tout['decimals'])} {tout['symbol']} from the confirmed {h(agreed, tout['decimals'])}: show it and ask again")
    steps, more = unsigned_steps((q.get("bridge") or {}).get("steps"), p["user"], p["chainIn"], p["amount"])
    problems += more
    saved.update({"order": {"id": order.get("id"), "path": path_kind, "quotedOut": order.get("quotedOut"), "toleranceBps": tol},
                  "destLeg": next((l for l in reversed(q.get("legs") or []) if l.get("kind") == "swap" and l.get("chainId") == p["chainOut"]), None)})
    with open(path, "w") as f:
        json.dump(saved, f)
    c.out({"unsigned": True, "lane": "chord", "path": path_kind, "rail": q.get("rail"), "chain": chain_label(p["chainIn"]), "from": p["user"],
           "orderId": order.get("id"), "state": order.get("state"), "expectedOut": h(q.get("amountOut"), tout["decimals"]),
           "steps": steps, "problems": problems,
           "next": ("Do not sign: " + problems[0]) if problems else
                   (f"The person's own wallet signs and sends the steps in order, unchanged: the approval first (exactly this amount), wait for "
                    f"it to land, then the deposit. Then run: {SCRIPT} sent {order.get('id')} DEPOSIT_TX_HASH, and follow it with: {SCRIPT} status {path}")})
    if problems:
        sys.exit(2)


def cmd_sent(argv):
    pos, opt = c.args_of(argv, flags=("dest",))
    if len(pos) != 2 or not ORDER_RE.match(pos[0]) or not HASH_RE.match(pos[1]):
        c.die(f"usage: {SCRIPT} sent ORDER_ID TX_HASH [--dest]   (ORDER_ID = 32 hex characters, TX_HASH = 0x + 64 hex)")
    route = "/v1/xswap/order/dest-sent" if opt.get("dest") else "/v1/xswap/order/origin-sent"
    d = c.ok(c.api(route, body={"id": pos[0], "txHash": pos[1]}), "sent")
    o = d.get("order") or {}
    c.out({"orderId": o.get("id"), "state": o.get("state"), "meaning": STATES.get(o.get("state")), "note": o.get("note")})


def order_view(o, tout=None):
    if not tout and o.get("tokenOut") and o.get("chainOut") in (143, 4663, 5042):
        # Read without the quote file: name the token from Chord's free list of the destination chain.
        addr = str(o["tokenOut"]).lower()
        if addr == c.ZERO:
            tout = {"symbol": c.CHAINS[o["chainOut"]]["native"], "decimals": 18}
        else:
            tout = next((t for t in chord_list(o["chainOut"]) if str(t.get("address") or "").lower() == addr), None)
    dec = (tout or {}).get("decimals")
    dq = o.get("destQuote")
    return {"orderId": o.get("id"), "units": "human" if isinstance(dec, int) else "smallest unit of tokenOut (bridgedAmount: 6-decimal stablecoin)",
            "tokenOut": {"symbol": (tout or {}).get("symbol"), "address": o.get("tokenOut")}, "state": o.get("state"), "meaning": STATES.get(o.get("state")), "note": o.get("note"),
            "chainIn": chain_label(o["chainIn"]) if o.get("chainIn") else None, "chainOut": chain_label(o["chainOut"]) if o.get("chainOut") else None,
            "quotedOut": h(o.get("quotedOut"), dec), "bridgedAmount": h(o.get("bridgedAmount"), 6) if o.get("bridgedAmount") else None,
            "destQuote": {"stablecoinIn": h(dq.get("amountIn"), 6), "expectedOut": h(dq.get("amountOut"), dec), "minimumReceived": h(dq.get("minOut"), dec),
                          "belowAgreedPct": dq.get("degradedPct")} if dq else None,
            "originTx": o.get("originTxHash"), "destTx": o.get("destTxHash")}


def cmd_status(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} status QUOTE_FILE | ORDER_ID | REQUEST_ID [--provider relay|lifi] [--tx DEPOSIT_HASH]")
    arg, tout, provider, chains = pos[0], None, opt.get("provider"), {}
    if os.path.isfile(arg):
        saved = load(arg)
        tout = saved["tokens"]["out"]
        if saved["lane"] == "chord":
            if not (saved.get("order") or {}).get("id"):
                c.die("no order yet: run build first")
            arg = saved["order"]["id"]
        else:
            provider = provider or saved.get("provider")
            arg = opt.get("tx") if provider == "lifi" else (saved.get("quote") or {}).get("requestId")
            chains = {"fromChain": saved["params"]["originChainId"], "toChain": saved["params"]["destinationChainId"]}
            if not arg:
                c.die("LI.FI tracks a move by its deposit: pass --tx DEPOSIT_TX_HASH")
    if ORDER_RE.match(arg):
        d = c.ok(c.api("/v1/xswap/order", {"id": arg}), "order")
        c.out(order_view(d.get("order") or {}, tout))
        return
    if HASH_RE.match(arg):
        d = c.ok(c.api("/v1/crosschain/status", {"requestId": arg, "provider": provider, **chains}), "bridge status")
        st = str(d.get("status") or "unknown").lower()
        c.out({"provider": provider or "relay", "id": arg, "status": st, "meaning": BRIDGE_STATES.get(st), "detail": d})
        return
    c.die("pass a quote file, an order id (32 hex characters) or a request id / deposit hash (0x + 64 hex)")


def cmd_finish(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} finish QUOTE_FILE --user-confirmed")
    if not opt.get("user-confirmed"):
        c.die("refused: show the person destQuote from status (what the final swap returns now) and wait for their yes, then run again with --user-confirmed.")
    saved = load(pos[0])
    oid, leg, tout = (saved.get("order") or {}).get("id"), saved.get("destLeg"), saved["tokens"]["out"]
    if saved["lane"] != "chord" or not oid:
        c.die("finish is for a chord-lane order that was built")
    if not leg:
        c.die("this move has no final swap: the bridge delivers the token itself")
    o = c.ok(c.api("/v1/xswap/order", {"id": oid}), "order").get("order") or {}
    if o.get("state") != "pending_dest" or not o.get("destQuote"):
        c.die(f"not ready: the order is '{o.get('state')}'. {STATES.get(o.get('state'), '')}", 2)
    dq, chain, user = o["destQuote"], o["chainOut"], o["user"]
    tol = int((saved.get("order") or {}).get("toleranceBps") or 150)
    if float(dq.get("degradedPct") or 0) * 100 > tol:
        c.die(f"the final swap now returns {dq.get('degradedPct')}% less than agreed: show status and ask again before finishing", 2)
    anchor = leg["tokenIn"]
    q = c.ok(c.api("/v1/quote", {"chain": chain, "inputMint": anchor, "outputMint": o["tokenOut"], "amount": dq["amountIn"], "slippageBps": o.get("slippageBps") or 100}), "final quote")
    if not q.get("routePlan"):
        c.die("no route for the final swap right now: the funds stay on the destination chain as the bridge stablecoin; try again later", 2)
    b = c.ok(c.api("/v1/swap", body={"quoteResponse": q, "userPublicKey": user, "slippageBps": o.get("slippageBps") or 100, "chain": chain}), "final swap")
    tx = b.get("transaction") or {}
    problems = [] if str(tx.get("to", "")).lower() == ROUTER else [f"transaction.to {tx.get('to')} is not the Chord router {ROUTER}: DO NOT SIGN"]
    approve = "0x095ea7b3" + ROUTER[2:].rjust(64, "0") + format(int(dq["amountIn"]), "x").rjust(64, "0")
    gross, fee = int(q["outputAmount"]), int(q.get("feeAmount") or 0)
    c.out({"unsigned": True, "chain": chain_label(chain), "from": user, "orderId": oid,
           "expectedOut": h(gross - fee, tout["decimals"]), "minimumReceived": h(q["otherAmountThreshold"], tout["decimals"]),
           "approval": {"token": anchor, "spender": ROUTER, "amountRaw": dq["amountIn"], "transaction": {"to": anchor, "data": approve, "value": "0", "chainId": chain}},
           "transaction": tx, "problems": problems,
           "next": ("Do not sign: " + problems[0]) if problems else
                   f"The person's wallet approves exactly this amount, then signs the swap unchanged. Then run: {SCRIPT} sent {oid} SWAP_TX_HASH --dest"})
    if problems:
        sys.exit(2)


def cmd_orders(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} orders WALLET")
    d = c.ok(c.api("/v1/xswap/orders", {"user": c.wallet(pos[0])}), "orders")
    c.out({"wallet": pos[0], "orders": [order_view(o) for o in d.get("orders") or []]})


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmds = {"quote": cmd_quote, "build": cmd_build, "sent": cmd_sent, "status": cmd_status, "finish": cmd_finish, "orders": cmd_orders}
    if argv[0] not in cmds:
        c.die(f"unknown command '{argv[0]}'. Commands: {', '.join(cmds)}.")
    cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
