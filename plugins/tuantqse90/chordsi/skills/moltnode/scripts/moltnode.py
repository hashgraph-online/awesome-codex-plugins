#!/usr/bin/env python3
"""MoltNode RPC (ChordSI): public, keyless JSON-RPC for 30+ chains at https://moltnode.ag/<slug>. Read-only helpers; it
never signs. A raw send (eth_sendRawTransaction, sendTransaction) only goes out with --user-confirmed and a transaction
the person signed in their own wallet.

usage:
  moltnode.py chains [--family evm|svm|move]           every chain: slug, chain id, native coin, endpoint, freshness
  moltnode.py CHAIN METHOD [PARAMS_JSON]               shorthand for `call`
  moltnode.py call CHAIN METHOD [PARAMS_JSON]          any JSON-RPC method; PARAMS_JSON is a JSON array (default [])
  moltnode.py block CHAIN                              latest block (EVM) or slot (Solana)
  moltnode.py balance CHAIN ADDRESS                    native balance (ETH, MON, SOL, ...)
  moltnode.py token-balance CHAIN TOKEN WALLET         ERC-20 balance via eth_call (on Solana: TOKEN = the mint)
  moltnode.py receipt CHAIN TX                         did a transaction land (status, block, gas, explorer link)

CHAIN is a slug (base, monad, solana, ...), a chain id (8453) or a common name (bsc, avax, arb).
No key. Shared and free: about 3 requests a second and 20,000 a day per client.
"""
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "moltnode"
SCRIPT = os.path.basename(__file__)
HOST = (os.environ.get("MOLTNODE_URL") or "https://moltnode.ag").rstrip("/")
CACHE = os.path.join(tempfile.gettempdir(), "chordsi-moltnode-chains.json")
CACHE_S = 600
HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
SIG_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{64,88}$")
# Methods that need a key held by the node: never through a public RPC.
NEVER = {"eth_sendTransaction", "eth_sign", "eth_signTransaction", "eth_signTypedData", "eth_signTypedData_v4", "eth_accounts", "eth_coinbase"}
# Methods that broadcast a signed transaction: only with --user-confirmed.
SENDS = {"eth_sendRawTransaction", "sendTransaction", "eth_sendRawTransactionSync"}


def http(method, url, body=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json", "User-Agent": c.UA}
    if data is not None:
        headers["Content-Type"] = "application/json"
    last = None
    for attempt in range(2):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")[:300]
            last = {"status": e.code, "body": text}
            if (e.code == 429 or e.code >= 500) and attempt == 0:
                time.sleep(min(int(e.headers.get("Retry-After") or 3), 15))
                continue
            if 400 <= e.code < 500 and e.code != 429:
                c.die(f"MoltNode refused the request ({e.code}): {text}", 2)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            last = {"error": str(e)[:300]}
            if attempt == 0:
                time.sleep(2)
                continue
    print(json.dumps({"error": "MOLTNODE_UNAVAILABLE", "detail": last, "url": url}), file=sys.stderr)
    sys.exit(1)


def catalog():
    try:
        if time.time() - os.path.getmtime(CACHE) < CACHE_S:
            with open(CACHE) as f:
                return json.load(f)
    except (OSError, ValueError):
        pass
    d = http("GET", f"{HOST}/api/chains")
    rows = d.get("chains") if isinstance(d, dict) else None
    if not rows:
        c.die("MoltNode answered without a chain list", 1)
    try:
        with open(CACHE, "w") as f:
            json.dump(rows, f)
    except OSError:
        pass
    return rows


def chain(raw):
    s = str(raw).strip().lower()
    rows = catalog()
    s = {"sol": "solana", "eth": "ethereum", "bsc": "bnb", "matic": "polygon", "op": "optimism", "hyperliquid": "hyperevm"}.get(s, s)
    for r in rows:
        if r.get("slug") == s or str(r.get("name") or "").lower().replace(" ", "-") == s.replace(" ", "-"):
            return r
    cid = int(s) if s.isdigit() else c.ALIASES.get(s.replace(" ", "-"))
    for r in rows:
        if cid is not None and r.get("chainId") == cid:
            return r
    if cid in (4663, 5042):
        c.die(f"{c.CHAINS[cid]['name']} has no MoltNode endpoint.", 2)
    c.die(f"unknown chain '{raw}'. MoltNode serves: " + ", ".join(r["slug"] for r in rows), 2)


def rpc(ch, method, params, batch=None):
    if ch.get("transport") != "json-rpc":
        c.die(f"{ch['name']} speaks {ch.get('transport')} on MoltNode, not JSON-RPC: use its own client with baseUrl {ch['endpoint']} "
              "(Sui: @mysten/sui SuiGrpcClient).", 2)
    body = batch if batch is not None else {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    d = http("POST", ch["endpoint"], body)
    if batch is not None:
        return d
    if isinstance(d, dict) and d.get("error"):
        err = d["error"]
        code = err.get("code") if isinstance(err, dict) else None
        c.die(f"{method} failed: {err.get('message') if isinstance(err, dict) else err}", 2 if code in (-32600, -32601, -32602, 3, -32000) else 1,
              rpcError=err)
    return d.get("result") if isinstance(d, dict) else d


def hexint(x):
    return int(x, 16) if isinstance(x, str) and x.startswith("0x") else x


# ── Commands ────────────────────────────────────────────────────────────────────────────────────────────────────────

def cmd_chains(argv):
    _, opt = c.args_of(argv)
    fam = opt.get("family")
    rows = [r for r in catalog() if not fam or r.get("family") == fam]
    c.out({"source": f"{HOST}/api/chains", "count": len(rows),
           "chains": [{"slug": r.get("slug"), "name": r.get("name"), "chainId": r.get("chainId"), "family": r.get("family"),
                       "native": r.get("nativeCurrency"), "endpoint": r.get("endpoint"), "transport": r.get("transport"),
                       "explorer": r.get("explorer"), "headAgeSec": r.get("headAgeSec"), "stale": r.get("stale")} for r in rows],
           "note": "POST a JSON-RPC 2.0 body to the endpoint. stale = the chain's head is behind; prefer another source for fresh data then."})


def cmd_call(argv):
    pos, opt = c.args_of(argv, flags=("user-confirmed",))
    if len(pos) not in (2, 3):
        c.die(f"usage: {SCRIPT} call CHAIN METHOD [PARAMS_JSON]")
    ch, method = chain(pos[0]), pos[1].strip()
    try:
        params = json.loads(pos[2]) if len(pos) == 3 else []
    except ValueError as e:
        c.die(f"PARAMS_JSON is not valid JSON: {e}")
    if not isinstance(params, (list, dict)):
        c.die("PARAMS_JSON must be a JSON array, like '[\"0x...\", \"latest\"]'")
    if method in NEVER:
        c.die(f"{method} needs a key held by the node; a public RPC never signs. The person's own wallet signs.")
    if method in SENDS and not opt.get("user-confirmed"):
        c.die(f"refused: {method} broadcasts a transaction. Only send one the person signed in their own wallet after an explicit yes, with --user-confirmed.")
    result = rpc(ch, method, params)
    out = {"chain": ch["slug"], "method": method, "result": result}
    if isinstance(result, str) and re.match(r"^0x[0-9a-fA-F]{1,16}$", result) and method in ("eth_blockNumber", "eth_chainId", "eth_gasPrice", "eth_getBalance", "eth_estimateGas", "eth_getTransactionCount"):
        out["decimal"] = str(int(result, 16))
    c.out(out)


def cmd_block(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 1:
        c.die(f"usage: {SCRIPT} block CHAIN")
    ch = chain(pos[0])
    if ch.get("family") == "svm":
        c.out({"chain": ch["slug"], "slot": rpc(ch, "getSlot", [{"commitment": "confirmed"}]), "headAgeSec": ch.get("headAgeSec")})
        return
    c.out({"chain": ch["slug"], "chainId": ch.get("chainId"), "block": hexint(rpc(ch, "eth_blockNumber", []))})


def cmd_balance(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 2:
        c.die(f"usage: {SCRIPT} balance CHAIN ADDRESS")
    ch, addr = chain(pos[0]), pos[1].strip()
    if ch.get("family") == "svm":
        if not c.SOL_RE.match(addr):
            c.die("on Solana pass a base58 address, exactly as written")
        lamports = (rpc(ch, "getBalance", [addr]) or {}).get("value", 0)
        c.out({"chain": "solana", "address": addr, "balance": c.to_human(lamports, 9), "symbol": "SOL", "raw": str(lamports)})
        return
    if not c.ADDR_RE.match(addr):
        c.die("ADDRESS must be a 0x address with 40 hex characters")
    wei = hexint(rpc(ch, "eth_getBalance", [addr, "latest"]))
    c.out({"chain": ch["slug"], "address": addr, "balance": c.to_human(wei, 18), "symbol": ch.get("nativeCurrency"), "raw": str(wei)})


def abi_string(hexdata):
    """symbol() as an ABI string, or a bytes32 on old tokens."""
    b = bytes.fromhex(hexdata[2:]) if isinstance(hexdata, str) and hexdata.startswith("0x") else b""
    try:
        if len(b) >= 64:
            n = int.from_bytes(b[32:64], "big")
            return b[64:64 + n].decode("utf-8", "replace")
        return b.rstrip(b"\0").decode("utf-8", "replace") or None
    except (ValueError, OverflowError):
        return None


def cmd_token_balance(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 3:
        c.die(f"usage: {SCRIPT} token-balance CHAIN TOKEN WALLET")
    ch, token, owner = chain(pos[0]), pos[1].strip(), pos[2].strip()
    if ch.get("family") == "svm":
        if not (c.SOL_RE.match(token) and c.SOL_RE.match(owner)):
            c.die("on Solana pass the mint and the wallet as base58, exactly as written")
        res = rpc(ch, "getTokenAccountsByOwner", [owner, {"mint": token}, {"encoding": "jsonParsed"}]) or {}
        total, dec = 0, None
        for acc in res.get("value") or []:
            info = (((acc.get("account") or {}).get("data") or {}).get("parsed") or {}).get("info") or {}
            ta = info.get("tokenAmount") or {}
            total += int(ta.get("amount") or 0)
            dec = ta.get("decimals", dec)
        c.out({"chain": "solana", "wallet": owner, "mint": token, "balance": c.to_human(total, dec) if isinstance(dec, int) else "0",
               "decimals": dec, "raw": str(total), "accounts": len(res.get("value") or [])})
        return
    if not (c.ADDR_RE.match(token) and c.ADDR_RE.match(owner)):
        c.die("TOKEN and WALLET must be 0x addresses with 40 hex characters")
    call = lambda i, data: {"jsonrpc": "2.0", "id": i, "method": "eth_call", "params": [{"to": token, "data": data}, "latest"]}
    out = rpc(ch, None, None, batch=[call(1, "0x70a08231" + owner[2:].lower().rjust(64, "0")), call(2, "0x313ce567"), call(3, "0x95d89b41")])
    by = {r.get("id"): r for r in out} if isinstance(out, list) else {}
    bal, dec, sym = by.get(1, {}), by.get(2, {}), by.get(3, {})
    if bal.get("error") or not bal.get("result") or bal.get("result") == "0x":
        c.die(f"balanceOf failed on {token}: is it an ERC-20 on {ch['name']}?", 2, rpcError=bal.get("error"))
    raw = int(bal["result"], 16)
    decimals = int(dec["result"], 16) if dec.get("result") and dec["result"] != "0x" else None
    c.out({"chain": ch["slug"], "wallet": owner, "token": token, "symbol": abi_string(sym.get("result")), "decimals": decimals,
           "balance": c.to_human(raw, decimals) if isinstance(decimals, int) else None, "raw": str(raw)})


def cmd_receipt(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 2:
        c.die(f"usage: {SCRIPT} receipt CHAIN TX")
    ch, tx = chain(pos[0]), pos[1].strip()
    exp = str(ch.get("explorer") or "").rstrip("/")
    if ch.get("family") == "svm":
        if not SIG_RE.match(tx):
            c.die("on Solana pass the transaction signature (base58)")
        st = ((rpc(ch, "getSignatureStatuses", [[tx], {"searchTransactionHistory": True}]) or {}).get("value") or [None])[0]
        c.out({"chain": "solana", "signature": tx, "found": st is not None,
               "status": None if st is None else ("failed" if st.get("err") else st.get("confirmationStatus")),
               "error": (st or {}).get("err"), "slot": (st or {}).get("slot"), "explorer": f"https://solscan.io/tx/{tx}"})
        return
    if not HASH_RE.match(tx):
        c.die("TX must be a transaction hash (0x + 64 hex characters)")
    r = rpc(ch, "eth_getTransactionReceipt", [tx])
    if r is None:
        c.out({"chain": ch["slug"], "tx": tx, "found": False, "status": "pending or unknown",
               "note": "No receipt yet: the transaction is still pending, was dropped, or is on another chain.", "explorer": f"{exp}/tx/{tx}" if exp else None})
        return
    c.out({"chain": ch["slug"], "tx": tx, "found": True, "status": "success" if r.get("status") == "0x1" else "failed",
           "block": hexint(r.get("blockNumber")), "gasUsed": hexint(r.get("gasUsed")), "from": r.get("from"), "to": r.get("to"),
           "contractAddress": r.get("contractAddress"), "logs": len(r.get("logs") or []), "explorer": f"{exp}/tx/{tx}" if exp else None})


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmds = {"chains": cmd_chains, "call": cmd_call, "block": cmd_block, "balance": cmd_balance, "token-balance": cmd_token_balance, "receipt": cmd_receipt}
    if argv[0] in cmds:
        cmds[argv[0]](argv[1:])
    elif len(argv) >= 2 and not argv[0].startswith("-"):
        cmd_call(argv)  # moltnode.py base eth_blockNumber
    else:
        c.die(f"unknown command '{argv[0]}'. Commands: {', '.join(cmds)}, or CHAIN METHOD [PARAMS_JSON].")


if __name__ == "__main__":
    main(sys.argv[1:])
