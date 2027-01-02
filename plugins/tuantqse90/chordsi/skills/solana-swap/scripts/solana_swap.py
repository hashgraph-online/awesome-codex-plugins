#!/usr/bin/env python3
"""Solana Swap (ChordSI): swap SOL for any Solana token, or a token back to SOL, at the better of Chord's own route and
Jupiter's. It never signs: the person's wallet signs the transaction, and `send` only forwards a transaction the person
already signed, after their yes (--user-confirmed).

usage:
  solana_swap.py config                                     is Solana trading open
  solana_swap.py find QUERY                                 find a token's mint by symbol or name (a data call)
  solana_swap.py quote IN OUT AMOUNT WALLET [--slippage-bps 100] [--save FILE]
  solana_swap.py build QUOTE_FILE --user-confirmed          the unsigned transaction for the wallet to sign
  solana_swap.py send SIGNED_TX --user-confirmed            SIGNED_TX = base64, or @FILE holding it
  solana_swap.py status SIGNATURE
  solana_swap.py balances WALLET [MINT]

IN / OUT: SOL, USDC, USDT or a mint address. One side must be SOL. AMOUNT is in human units of IN.
Mints and wallets are case-sensitive: copy them exactly, never lower-case them.
"""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "solana-swap"
SCRIPT = os.path.basename(__file__)
LAMPORTS = 9
# The canonical mints of the two main dollars. Any other token is passed by mint (find it with `find`).
MAJORS = {"USDC": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "USDT": "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"}
WSOL = "So11111111111111111111111111111111111111112"
QUOTE_LIFE_S = 45  # a quote's blockhash lives about a minute; past this, build quotes again
ROUTES = {"direct": "Chord's own route", "jupiter": "Jupiter", "jupiter_meta": "Jupiter order (a market maker fills it; Jupiter pays the network fee)"}
REASONS = {
    "wallet_cannot": "The wallet does not hold the input, or not enough SOL for fees. Ask the person to fund it first.",
    "pool_limit": "Too large for the pool. Suggest a smaller amount.",
    "too_large": "Too large for the pool. Suggest a smaller amount.",
    "no_route": "No route for this token right now.",
    "no_pool": "No pool for this token right now.",
    "no_output": "The route returns nothing for this amount.",
    "simulation_failed": "Every route failed when simulated from this wallet. Do not trade it now.",
    "not_a_token": "This mint is not a token.",
    "off": "Solana trading is switched off right now. Try again later.",
}


def mint_of(q):
    s = q.strip()
    if s.upper() in ("SOL", "WSOL") or s == WSOL:
        return "SOL"
    if s.upper() in MAJORS:
        return MAJORS[s.upper()]
    if c.SOL_RE.match(s):
        return s
    print(json.dumps({"error": "NO_MATCH", "query": q, "message": f"Pass SOL, USDC, USDT or the token's mint address. Find a mint with: {SCRIPT} find {q}"}), file=sys.stderr)
    sys.exit(3)


def sym(mint):
    if mint == "SOL":
        return "SOL"
    return next((k for k, v in MAJORS.items() if v == mint), None)


def balances(wallet, mint):
    return c.ok(c.api("/v1/sol/trade/balances", {"wallet": wallet, "mint": mint}), "balances")


def cmd_config(_argv):
    c.out(c.ok(c.api("/v1/sol/trade/config"), "config"))


def cmd_find(argv):
    pos, _ = c.args_of(argv)
    if len(pos) < 1:
        c.die(f"usage: {SCRIPT} find QUERY")
    q = " ".join(pos)
    d = c.ok(c.api("/v1/chains/solana/search", {"q": q}), "search")
    rows = [{"mint": t.get("token"), "symbol": t.get("symbol"), "name": t.get("name"), "priceUsd": t.get("priceUsd"),
             "liquidityUsd": round(t["liquidityUsd"]) if isinstance(t.get("liquidityUsd"), (int, float)) else None,
             "volumeUsd": round(t["volumeUsd"]) if isinstance(t.get("volumeUsd"), (int, float)) else None,
             "screen": t.get("screen")} for t in (d.get("tokens") or [])]
    c.out({"query": q, "candidates": rows[:10],
           "message": ("Several tokens share a symbol on Solana. Show the person each mint with its liquidity and ask which one; skip any "
                       "with screen 'impostor'. Pass the chosen mint exactly as written.") if len(rows) > 1 else None})


def safety(mint):
    """Chord's token check on the token being bought (a billable data call)."""
    d = c.api(f"/v1/security/token/solana/{mint}")
    if isinstance(d, dict) and "__http_error__" in d:
        return {"checked": False, "verdict": "unknown", "why": d.get("message") or d.get("error")}
    checks = d.get("checks") or []
    pick = lambda st: [{"check": x.get("label"), "detail": x.get("detail"), "source": x.get("source")} for x in checks if x.get("status") == st]
    return {"checked": True, "symbol": d.get("symbol"), "verdict": d.get("verdict"), "score": d.get("score"), "partial": d.get("partial"),
            "failed": pick("fail"), "warnings": pick("warn"), "unknown": [x.get("label") for x in checks if x.get("status") == "unknown"]}


def ask_quote(mint, side, raw, wallet, slip):
    d = c.ok(c.api("/v1/sol/trade/quote", {"mint": mint, "side": side, "amount": raw, "wallet": wallet, "slippageBps": slip}), "quote")
    if not d.get("ok") or not d.get("quote"):
        reason = d.get("reason") or "no_route"
        c.die(REASONS.get(reason, f"no quote ({reason})"), 2, reason=reason, detail=d.get("detail"))
    q = d["quote"]
    # The answer must be for exactly what was asked (the API checks this too).
    if q.get("mint") != mint or q.get("side") != side or q.get("inAmount") != raw:
        c.die("the quote does not match the request: do not use it", 1)
    return d


def summarize(d, side, mint, decimals, label, wallet):
    q = d["quote"]
    out_dec = decimals if side == "buy" else LAMPORTS
    in_dec = LAMPORTS if side == "buy" else decimals
    out_sym = label if side == "buy" else "SOL"
    cmp = {}
    for k, v in (d.get("compared") or {}).items():
        if isinstance(v, dict):
            cmp[k] = {"out": c.to_human(v["outAmount"], out_dec), "measured": v.get("measured")} if v.get("ok") else {"failed": v.get("reason")}
    return {
        "chain": "Solana", "side": side, "wallet": wallet,
        "sell": {"symbol": "SOL" if side == "buy" else label, "mint": "SOL" if side == "buy" else mint, "amount": c.to_human(q["inAmount"], in_dec)},
        "buy": {"symbol": out_sym, "mint": mint if side == "buy" else "SOL"},
        "expectedOut": c.to_human(q["outAmount"], out_dec),
        "minimumReceived": c.to_human(q["minOut"], out_dec), "minimumReceivedRaw": q["minOut"],
        "route": ROUTES.get(q.get("route"), q.get("route")), "venue": q.get("venue") or q.get("router"),
        "hops": q.get("hops"),
        "fee": {"bps": q.get("feeBps"), "sol": c.to_human(q.get("feeLamports") or "0", LAMPORTS)},
        "networkFeeSol": c.to_human(q.get("networkFeeLamports") or 0, LAMPORTS),
        "walletSolChange": c.to_human(q.get("walletLamportsDelta") or "0", LAMPORTS),
        "gasless": bool(q.get("gasless")), "slippageBps": q.get("slippageBps"),
        "expiresAt": q.get("expireAt"),
        "compared": cmp,
    }


def cmd_quote(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 4:
        c.die(f"usage: {SCRIPT} quote IN OUT AMOUNT WALLET [--slippage-bps 100] [--save FILE]")
    a, b = mint_of(pos[0]), mint_of(pos[1])
    if (a == "SOL") == (b == "SOL"):
        c.die("one side must be SOL: Chord's Solana lane trades SOL for a token, or a token for SOL. For token to token, sell to SOL first.")
    wallet = c.wallet(pos[3], allow_solana=True)
    if not c.SOL_RE.match(wallet):
        c.die("WALLET must be a Solana address (base58, exactly as written)")
    try:
        slip = int(opt.get("slippage-bps", 100))
    except ValueError:
        c.die("--slippage-bps must be a whole number")
    if not 1 <= slip <= 5000:
        c.die("--slippage-bps must be between 1 and 5000")
    side = "buy" if a == "SOL" else "sell"
    mint = b if side == "buy" else a
    bal = balances(wallet, mint)
    decimals = (bal.get("token") or {}).get("decimals")
    if not isinstance(decimals, int):
        c.die(f"{mint} is not a token Chord can read on Solana (decimals unknown). Check the mint.", 2)
    raw = c.to_raw(pos[2], LAMPORTS if side == "buy" else decimals)
    label = sym(mint) or pos[1 if side == "buy" else 0]
    check = {"checked": False, "why": "selling, or buying USDC / USDT: no check needed"}
    if side == "buy" and mint not in MAJORS.values():
        check = safety(mint)
        if check.get("symbol"):
            label = check["symbol"]
        if check.get("verdict") == "avoid":
            c.out({"refused": True, "mint": mint, "safety": check,
                   "message": "Chord's token check says avoid. Do not quote or build this swap; tell the person why (the failed checks)."})
            sys.exit(2)
    d = ask_quote(mint, side, raw, wallet, slip)
    s = summarize(d, side, mint, decimals, label, wallet)
    s["walletBalance"] = {"sol": c.to_human(bal.get("lamports") or "0", LAMPORTS), label: c.to_human((bal.get("token") or {}).get("amount") or "0", decimals)}
    s["safety"] = check
    warnings = []
    if check.get("verdict") in ("caution", "unknown") or check.get("partial"):
        warnings.append("The token check is not clean: list its failed and unknown checks and let the person decide.")
    if d["quote"].get("route") == "jupiter_meta":
        warnings.append("A market maker fills this order at a fixed price until expiresAt: the minimum equals the expected amount.")
    s["warnings"] = warnings
    s["quotedAt"] = int(time.time())
    path = opt.get("save") or os.path.join(tempfile.gettempdir(), f"chordsi-sol-{int(time.time() * 1000)}.json")
    with open(path, "w") as f:
        json.dump({"skill": c.SKILL, "savedAt": s["quotedAt"], "ask": {"mint": mint, "side": side, "amount": raw, "wallet": wallet, "slippageBps": slip},
                   "decimals": decimals, "label": label, "quote": d["quote"], "summary": s}, f)
    s["quoteFile"] = path
    s["next"] = f"Show the person the amount, route, fee and minimum received, then wait for an explicit yes in a new message before: {SCRIPT} build QUOTE_FILE --user-confirmed"
    c.out(s)


def cmd_build(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} build QUOTE_FILE --user-confirmed")
    if not opt.get("user-confirmed"):
        c.die("refused: show the person the quote (amount, route, fee, minimum received) and wait for their explicit yes in a new message, then run again with --user-confirmed. Never pass this flag on their behalf.")
    path = pos[0]
    try:
        with open(path) as f:
            saved = json.load(f)
    except (OSError, ValueError) as e:
        c.die(f"cannot read quote file {path}: {e}")
    if saved.get("skill") != c.SKILL or "quote" not in saved:
        c.die(f"not a quote file written by {SCRIPT} quote")
    ask, q, now = saved["ask"], saved["quote"], int(time.time())
    fresh = now - int(saved.get("savedAt") or 0) <= QUOTE_LIFE_S and (not q.get("expireAt") or q["expireAt"] - now > 15)
    requoted = False
    if not fresh:
        d = ask_quote(ask["mint"], ask["side"], ask["amount"], ask["wallet"], ask["slippageBps"])
        new = d["quote"]
        if int(new["minOut"]) < int(saved["summary"]["minimumReceivedRaw"]):
            s = summarize(d, ask["side"], ask["mint"], saved["decimals"], saved["label"], ask["wallet"])
            saved.update({"savedAt": now, "quote": new, "summary": dict(saved["summary"], **s)})
            with open(path, "w") as f:
                json.dump(saved, f)
            c.out({"refused": True, "reason": "MOVED", "newQuote": s, "quoteFile": path,
                   "message": f"The quote expired and the new minimum ({s['minimumReceived']}) is lower than the one the person said yes to "
                              f"({saved['summary']['minimumReceived']} before). Show the new numbers and ask again."})
            sys.exit(2)
        q, requoted = new, True
        saved.update({"savedAt": now, "quote": new})
        with open(path, "w") as f:
            json.dump(saved, f)
    c.out({
        "unsigned": True, "chain": "Solana", "wallet": ask["wallet"], "requoted": requoted,
        "transaction": q["tx"], "encoding": "base64",
        "summary": {k: saved["summary"].get(k) for k in ("sell", "buy", "expectedOut", "minimumReceived", "route", "fee", "networkFeeSol")},
        "lastValidBlockHeight": q.get("lastValidBlockHeight"), "expiresAt": q.get("expireAt"),
        "next": (f"The person's own wallet signs this transaction unchanged (any change and Chord refuses it), within about a minute. "
                 f"Then: {SCRIPT} send SIGNED_TX --user-confirmed (or the wallet sends it itself)."),
    })


def cmd_send(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} send SIGNED_TX --user-confirmed   (SIGNED_TX = base64, or @FILE)")
    if not opt.get("user-confirmed"):
        c.die("refused: send only a transaction the person signed in their own wallet after saying yes, with --user-confirmed. Never pass this flag on their behalf.")
    tx = pos[0]
    if tx.startswith("@"):
        try:
            with open(tx[1:]) as f:
                tx = f.read().strip()
        except OSError as e:
            c.die(f"cannot read {tx[1:]}: {e}")
    unsure = ("Nobody can say yet whether it went out. Run this same command again with the SAME signed transaction (it stays one trade however often it is sent), "
              "or look at the wallet. Never quote and sign a new one before the status says failed or expired, or the wallet shows that nothing moved.")
    try:
        d = c.api("/v1/sol/trade/send", body={"tx": tx}, retries=0, timeout=60)
    except SystemExit:  # no answer, or a 5xx (SEND_FAILED, RESULT_UNKNOWN): the reason is already printed
        print(json.dumps({"what_to_do": unsure}), file=sys.stderr)
        raise
    if isinstance(d, dict) and "__http_error__" in d:
        hint = {"UNKNOWN_TRANSACTION": "Older than three minutes, or changed before signing: quote again.",
                "NOT_SIGNED": "Not signed by the quoted wallet.", "BAD_SIGNATURE": "Not signed by the quoted wallet.",
                "STILL_PENDING": "An earlier one like it has not ended yet, so this one was not sent. Wait for the first to end; do not sign another.",
                "TOO_MANY_PENDING": "This one was not sent. Wait until some of the wallet's transactions are done.",
                "BAD_TRANSACTION": "Pass the signed transaction as base64."}
        c.die(f"not sent: {d.get('message') or d.get('error')}", 2, status=d["__http_error__"], apiError=d.get("error"), what_to_do=hint.get(d.get("error")))
    sig = d.get("signature")
    c.out({"ok": d.get("ok"), "signature": sig, "status": (d.get("status") or {}).get("status") if isinstance(d.get("status"), dict) else d.get("status"),
           "error": d.get("error"), "message": d.get("message"), "explorer": f"https://solscan.io/tx/{sig}" if sig else None,
           "next": f"Check it with: {SCRIPT} status {sig}" if sig else None})


def cmd_status(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} status SIGNATURE")
    sig = pos[0].strip()
    d = c.ok(c.api(f"/v1/sol/trade/tx/{sig}"), "status")
    got = d.get("receivedOut")
    c.out({**{k: d.get(k) for k in ("signature", "status", "route", "side", "mint", "wallet", "slot", "error", "sentAt", "confirmedAt")},
           "quotedOut": d.get("quotedOut"), "receivedOut": got,
           "receivedOutSol": c.to_human(got, LAMPORTS) if got and d.get("side") == "sell" else None,
           "note": "quotedOut and receivedOut are in the smallest unit of what the wallet receives (lamports on a sell).",
           "explorer": f"https://solscan.io/tx/{sig}"})


def cmd_balances(argv):
    pos, _ = c.args_of(argv)
    if len(pos) not in (1, 2):
        c.die(f"usage: {SCRIPT} balances WALLET [MINT]")
    wallet = pos[0].strip()
    if not c.SOL_RE.match(wallet):
        c.die("WALLET must be a Solana address (base58, exactly as written)")
    if len(pos) == 2:
        mint = mint_of(pos[1])
        if mint == "SOL":
            mint = WSOL
        d = balances(wallet, mint)
        dec = (d.get("token") or {}).get("decimals")
        c.out({"wallet": wallet, "sol": c.to_human(d.get("lamports") or "0", LAMPORTS), "mint": mint,
               "token": c.to_human(d["token"]["amount"], dec) if isinstance(dec, int) else d["token"]["amount"], "decimals": dec})
        return
    d = c.ok(c.api("/v1/sol/trade/holdings", {"wallet": wallet}), "holdings")
    rows = [{"mint": t.get("mint"), "symbol": t.get("symbol"), "amount": c.to_human(t["amount"], t["decimals"]) if isinstance(t.get("decimals"), int) else t.get("amount"),
             "valueUsd": round(t["valueUsd"], 2) if isinstance(t.get("valueUsd"), (int, float)) else None} for t in (d.get("tokens") or [])]
    c.out({"wallet": wallet, "sol": c.to_human(d.get("lamports") or "0", LAMPORTS), "tokens": rows, "more": d.get("more")})


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmds = {"config": cmd_config, "find": cmd_find, "quote": cmd_quote, "build": cmd_build, "send": cmd_send, "status": cmd_status, "balances": cmd_balances}
    if argv[0] not in cmds:
        c.die(f"unknown command '{argv[0]}'. Commands: {', '.join(cmds)}.")
    cmds[argv[0]](argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
