#!/usr/bin/env python3
"""Send Tokens (ChordSI): prepare a coin or token transfer on one EVM chain. It never signs and never sends: the most it
does is print an UNSIGNED transaction, and only after the person said yes (--user-confirmed).

usage:
  send_tokens.py CHAIN TOKEN AMOUNT TO --from WALLET [--user-confirmed]

CHAIN   monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum
TOKEN   a symbol (USDC), a 0x token address, or the chain's coin (MON, ETH, AVAX, BNB, or "native")
AMOUNT  how much, in plain units ("25", "0.5"); never rounded
TO      the 0x address that receives it
--from  the sender's own 0x wallet (public address only: the fee is a dry run of the send from it)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "send-tokens"
SCRIPT = os.path.basename(__file__)
USAGE = f"usage: {SCRIPT} CHAIN TOKEN AMOUNT TO --from WALLET [--user-confirmed]   (CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum)"
BURN = {"0x000000000000000000000000000000000000dead", "0xdead000000000000000042069420694206942069"}
# Symbols that are taken from Chord's curated list of the chain without a second look; any other symbol is also searched
# among every token traded on the chain, and two tokens with one symbol = the person picks (exit 3).
MAJORS = {"USDC", "USDT", "USDT0", "USDC.E", "DAI", "USDG", "AUSD", "USD1", "PYUSD", "EURC", "USDE", "GHO",
          "WETH", "WBTC", "CBBTC", "BTCB", "WMON", "WAVAX", "WBNB", "WSTETH", "WEETH", "SHMON"}


def slim(t, source):
    return {"symbol": t.get("symbol"), "name": t.get("name"), "address": (t.get("address") or "").lower(),
            "decimals": t.get("decimals"), "source": source}


def native_coin(cid):
    """The chain's gas coin, with its decimals from Chord's chain directory (free), never assumed."""
    d = c.ok(c.api("/v1/chains"), "chain directory")
    for ch in d.get("chains") or []:
        if ch.get("id") == cid:
            n = ch.get("native") or {}
            if isinstance(n.get("decimals"), int):
                return {"symbol": n.get("symbol"), "name": f"{n.get('symbol')} (the chain's coin)", "address": "native",
                        "decimals": n["decimals"], "source": "chain directory"}
    c.die(f"Chord's chain directory does not give the coin of {c.chain_name(cid)}; its decimals are unknown. Do not guess them.", 1)


def search(cid, q):
    d = c.api("/v1/tokens/search", {"chain": cid, "q": q, "limit": 25, "listed": 1 if cid == 143 else None})
    return (d.get("tokens") or []) if isinstance(d, dict) and "__http_error__" not in d else []


def find_token(cid, query):
    """A symbol or 0x address → one token with known decimals. Curated list first, then Chord's free search, then (for an
    address neither knows) the chain index, one billable call. Several tokens with one symbol = exit 3."""
    q = query.strip()
    meta = c.CHAINS[cid]
    if cid == 5042 and q.lower() in ("native", "usdc", c.ZERO):
        q = c.ARC_USDC  # Arc: the gas coin is USDC; the wallet shows it as the 6-decimal predeploy, which is what is sent
    elif q.lower() == "native" or q.lower() == c.ZERO or (meta["native"] and q.upper() == meta["native"]):
        return native_coin(cid)
    lst = c.token_list(cid)
    if c.ADDR_RE.match(q):
        for t in lst:
            if (t.get("address") or "").lower() == q.lower() and isinstance(t.get("decimals"), int):
                return slim(t, "curated list")
        for t in search(cid, q):
            if (t.get("address") or "").lower() == q.lower() and isinstance(t.get("decimals"), int):
                return slim(t, "search")
        d = c._detail(cid, q)
        if d:
            return {**slim(d, "chain index")}
        c.die(f"{q} is not a token Chord can read on {meta['name']}; its decimals are unknown. Do not guess them: ask the person to check the address.", 2)
    exact = [slim(t, "curated list") for t in lst if (t.get("symbol") or "").lower() == q.lower() and isinstance(t.get("decimals"), int)]
    if not exact or q.upper() not in MAJORS:
        seen = {t["address"] for t in exact}
        exact += [slim(t, "search") for t in search(cid, q) if (t.get("symbol") or "").lower() == q.lower()
                  and isinstance(t.get("decimals"), int) and (t.get("address") or "").lower() not in seen]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        print(json.dumps({"error": "AMBIGUOUS", "chain": meta["name"], "query": query,
                          "message": "Several tokens share this symbol. Show the person the candidates with full addresses and ask which one they hold, then pass the 0x address.",
                          "candidates": exact[:10]}, indent=1), file=sys.stderr)
        sys.exit(3)
    print(json.dumps({"error": "NO_MATCH", "chain": meta["name"], "query": query,
                      "message": "No token with this symbol on this chain. Ask the person for the token's contract address."}, indent=1), file=sys.stderr)
    sys.exit(3)


def word(hex_str):
    return hex_str.replace("0x", "").lower().rjust(64, "0")


def transfer_call(cid, tok, to, raw):
    """The call the wallet signs, built exactly like Chord's transferCall: the coin = value to the recipient, data 0x;
    a token = transfer(to, amount) on the token contract, value 0."""
    if tok["address"] == "native":
        return {"chainId": cid, "to": to, "data": "0x", "value": str(raw)}
    return {"chainId": cid, "to": tok["address"], "data": "0xa9059cbb" + word(to) + word(hex(int(raw))), "value": "0"}


def main(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) != 4:
        c.die(USAGE)
    cid = c.chain_id(pos[0])
    token_q, amount, to_raw = pos[1], pos[2], pos[3].strip()
    if not opt.get("from"):
        c.die("--from WALLET is required: the sender's public 0x address (never a private key). The fee is a dry run of the send from it.")
    sender = c.wallet(opt["from"]).lower()
    if not c.ADDR_RE.match(to_raw):
        c.die(f"recipient '{to_raw}' is not a 0x address. Ask the person to paste it again, in full.")
    to = c.checked_address(to_raw, "recipient").lower()
    if to == c.ZERO:
        c.die("refused: the recipient is the zero address. Anything sent there is lost for good.")

    tok = find_token(cid, token_q)
    if tok["address"] != "native" and to == tok["address"]:
        c.die(f"refused: the recipient is the {tok['symbol']} token contract itself. Tokens sent to their own contract are almost always lost. Ask the person for the wallet address they meant.")
    raw = c.to_raw(amount, tok["decimals"])

    fee = c.api(f"/v1/chains/{cid}/transfer/fee", {"from": sender, "to": to, "token": tok["address"], "amount": raw})
    if isinstance(fee, dict) and "__http_error__" in fee:
        if fee.get("error") == "WOULD_FAIL":
            c.die(f"this transfer would fail on chain: {fee.get('message')}", 2, apiError="WOULD_FAIL",
                  what_to_do="Tell the person why (not enough of the token or of the coin for the fee) and ask for a smaller amount or a funded wallet.")
        c.ok(fee, "transfer fee")

    warnings = []
    if fee.get("toIsContract"):
        warnings.append("RECIPIENT HAS CODE: the address is a smart contract, or a wallet with a smart-account delegation (EIP-7702). "
                        "If it is a contract that cannot handle this token (an exchange's token contract, a pool, a router), what is sent can be lost. "
                        "Say this to the person in plain words and send only if they confirm this exact address is meant to receive it.")
    if to in BURN:
        warnings.append("BURN ADDRESS: nobody controls this address. Anything sent there is destroyed.")
    if to == sender:
        warnings.append("The recipient is the sender's own wallet: this only pays the network fee.")
    if tok["source"] != "curated list" and tok["address"] != "native":
        warnings.append(f"{tok['symbol']} is not on Chord's curated list of {c.chain_name(cid)}: check the full contract address with the person.")
    if cid == 5042 and tok["address"] == c.ARC_USDC:
        warnings.append("On Arc, USDC is also the gas coin: the amount and the fee come out of the same balance.")
    fee_usd = fee.get("feeUsd")
    if fee_usd is None:
        warnings.append("The fee in dollars is unknown right now; the fee in the coin is exact.")
    usd_text = None if fee_usd is None else ("under $0.0001" if fee_usd == 0 else f"${fee_usd:,.4f}")
    if cid == 8453:
        warnings.append("Base also charges a small L1 data fee (usually under a cent) that is not in this estimate.")

    summary = {
        "chain": c.chain_name(cid), "chainId": cid,
        "send": {"amount": amount, "amountRaw": raw, "symbol": tok["symbol"], "name": tok["name"],
                 "token": tok["address"], "decimals": tok["decimals"], "tokenSource": tok["source"]},
        "from": sender, "to": to, "recipientHasCode": bool(fee.get("toIsContract")),
        "networkFee": {"amount": fee.get("feeNative"), "symbol": fee.get("nativeSymbol"), "usd": fee_usd, "usdText": usd_text,
                       "gasLimit": fee.get("gasLimit"), "gasPriceWei": fee.get("gasPrice")},
        "dryRun": "ok: the send from this wallet succeeds at this block (balance and fee checked)",
        "warnings": warnings,
    }
    if not opt.get("user-confirmed"):
        summary["confirmed"] = False
        summary["next"] = (f"Show the person the amount, the full recipient address, the network fee and every warning, then wait for an "
                           f"explicit yes in a new message before running the same command with --user-confirmed.")
        c.out(summary)
        return
    tx = transfer_call(cid, tok, to, raw)
    summary["confirmed"] = True
    summary["transaction"] = tx
    summary["suggestedGasLimit"] = fee.get("gasLimit")
    summary["howToSend"] = ("UNSIGNED. The person signs and sends it in their own wallet on chain id "
                            f"{cid}. Never ask for or accept a private key or seed phrase.")
    c.out(summary)


if __name__ == "__main__":
    main(sys.argv[1:])
