"""chord_api.py: shared by every ChordSI skill (chordsi.xyz). Standard library only.

This file is COPIED into each skill's scripts/ folder by packages/chordsi/scripts/build-catalog.mjs. Edit it only at
packages/chordsi/skills/_shared/chord_api.py, then run the build.

Environment
  CHORD_API_KEY  your ChordSI key (chordsi.xyz/me). Sent as X-API-Key. Never print it.
  CHORD_API_URL  optional, default https://api.getchord.xyz

Exit codes: 0 ok, 1 API or network error, 2 bad input or refused, 3 ambiguous token, 4 payment needed (credit, limit).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = (os.environ.get("CHORD_API_URL") or "https://api.getchord.xyz").rstrip("/")
KEY = os.environ.get("CHORD_API_KEY") or ""
UA = "chordsi-skill/1.0 (+https://chordsi.xyz)"
ZERO = "0x0000000000000000000000000000000000000000"
ARC_USDC = "0x3600000000000000000000000000000000000000"
ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
# Solana base58 addresses are CASE-SENSITIVE. Never lower-case one.
SOL_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")

SKILL = "other"  # each skill script sets chord_api.SKILL = "<id>" (sent as X-Chord-Skill, for its usage line)

CHAINS = {
    143: {"key": "monad", "name": "Monad", "native": "MON"},
    4663: {"key": "robinhood", "name": "Robinhood Chain", "native": "ETH"},
    5042: {"key": "arc", "name": "Arc", "native": None},
    43114: {"key": "avalanche", "name": "Avalanche", "native": "AVAX"},
    8453: {"key": "base", "name": "Base", "native": "ETH"},
    56: {"key": "bnb", "name": "BNB Chain", "native": "BNB"},
    42161: {"key": "arbitrum", "name": "Arbitrum One", "native": "ETH"},
    1: {"key": "ethereum", "name": "Ethereum", "native": "ETH"},
}
ALIASES = {
    "monad": 143, "mon": 143, "143": 143,
    "robinhood": 4663, "robinhood-chain": 4663, "rh": 4663, "4663": 4663,
    "arc": 5042, "5042": 5042,
    "avalanche": 43114, "avax": 43114, "43114": 43114,
    "base": 8453, "8453": 8453,
    "bnb": 56, "bsc": 56, "bnb-chain": 56, "56": 56,
    "arbitrum": 42161, "arbitrum-one": 42161, "arb": 42161, "42161": 42161,
    # "eth" alone is the coin (on Base, Arbitrum, Robinhood Chain too), never the chain.
    "ethereum": 1, "mainnet": 1, "1": 1,
}


def die(msg, code=2, **extra):
    print(json.dumps({"error": msg, **extra}), file=sys.stderr)
    sys.exit(code)


def out(obj):
    print(json.dumps(obj, indent=1, ensure_ascii=False))


def is_solana(raw):
    return str(raw).strip().lower() in ("solana", "sol")


def chain_id(raw, allow_solana=False):
    """A chain name or id → its EVM chain id ("solana" → "solana" when allowed)."""
    if is_solana(raw):
        if allow_solana:
            return "solana"
        die("This command does not cover Solana.")
    cid = ALIASES.get(str(raw).strip().lower().replace(" ", "-"))
    if cid is None:
        names = ", ".join(f"{v['key']}" for v in CHAINS.values())
        die(f"unsupported chain '{raw}'. Use one of: {names}" + (", solana" if allow_solana else ""))
    return cid


def chain_name(cid):
    return "Solana" if cid == "solana" else CHAINS[cid]["name"]


def _payment_needed(status, payload):
    """402 from Chord: the credit is empty, a limit was hit, or spending is paused. Tell the person what to do."""
    keep = {k: payload.get(k) for k in ("error", "message", "price", "credit", "manage", "approval") if payload.get(k) is not None}
    if isinstance(payload.get("topUp"), dict):
        keep["topUp"] = {"url": payload["topUp"].get("url"), "amount": payload["topUp"].get("amount")}
    keep["what_to_do"] = ("Show the person the message. They can top up or change limits at https://chordsi.xyz/me"
                          + ("; the approval link above lets them allow more today." if payload.get("approval") else "."))
    print(json.dumps(keep, indent=1), file=sys.stderr)
    sys.exit(4)


def api(path, params=None, body=None, method=None, retries=1, timeout=40):
    """GET (or POST with body) a /v1 path on Chord's API. One retry on 429 / 5xx / network error.
    Returns the decoded JSON. A 4xx other than 402 / 429 is returned as {"__http_error__": status, ...payload}."""
    if params:
        clean = {k: v for k, v in params.items() if v is not None and v != ""}
        path = path + ("&" if "?" in path else "?") + urllib.parse.urlencode(clean)
    url = BASE + path
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json", "User-Agent": UA, "X-Chord-Skill": SKILL}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if KEY:
        headers["X-API-Key"] = KEY
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method or ("POST" if data is not None else "GET"))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                text = r.read().decode() or "null"
                return json.loads(text)
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            try:
                payload = json.loads(text)
            except ValueError:
                payload = {"error": f"HTTP_{e.code}", "message": text[:300]}
            if not isinstance(payload, dict):
                payload = {"body": payload}
            if e.code == 402:
                _payment_needed(e.code, payload)
            if e.code == 429 or e.code >= 500:
                last = {"status": e.code, **payload}
                if attempt < retries:
                    time.sleep(min(int(e.headers.get("Retry-After") or 5), 15))
                    continue
            else:
                return {"__http_error__": e.code, **payload}
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = {"error": "NETWORK", "message": str(e)[:300]}
            if attempt < retries:
                time.sleep(3)
                continue
    print(json.dumps({"error": "API_UNAVAILABLE", "detail": last, "path": path.split("?")[0]}), file=sys.stderr)
    sys.exit(1)


def ok(d, what):
    """Stop with the API's own message when a call came back 4xx."""
    if isinstance(d, dict) and "__http_error__" in d:
        die(f"{what}: {d.get('message') or d.get('error') or 'refused'}", 2, status=d["__http_error__"], apiError=d.get("error"))
    return d


# ── Tokens ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def token_list(cid):
    d = ok(api(f"/v1/tokens?chain={cid}"), f"token list of {chain_name(cid)}")
    return d if isinstance(d, list) else d.get("tokens", [])


def _slim(t, source):
    return {"symbol": t.get("symbol"), "name": t.get("name"), "address": t.get("address"), "decimals": t.get("decimals"),
            "listed": t.get("listed", t.get("verified")), "source": source,
            "volume24hUsd": round(t["volume24h"]) if isinstance(t.get("volume24h"), (int, float)) else None}


def _detail(cid, addr):
    a = addr.lower()
    if cid == 5042:
        d = api(f"/v1/arc/token/{a}", {"hours": 1})
    elif cid == 4663:
        d = api(f"/v1/rh/token/{a}", {"hours": 1})
    elif cid == 143:
        return None
    else:
        d = api(f"/v1/chains/{cid}/token/{a}", {"hours": 1})
    tok = d.get("token") if isinstance(d, dict) else None
    if isinstance(tok, dict) and isinstance(tok.get("decimals"), int):
        return {"symbol": tok.get("symbol"), "name": tok.get("name"), "address": tok.get("address") or a, "decimals": tok["decimals"], "listed": tok.get("listed", False), "source": "chain index", "volume24hUsd": None}
    return None


def resolve_token(cid, query, role="token"):
    """A symbol or 0x address on an EVM chain → {symbol, name, address, decimals}. Several tokens with one symbol =
    exit 3 with the candidates (show them to the person and ask; never pick for them)."""
    q = query.strip()
    meta = CHAINS[cid]
    if cid == 5042 and q.lower() == ZERO:
        q = ARC_USDC
    if meta["native"] and q.upper() == meta["native"]:
        return {"symbol": meta["native"], "name": f"{meta['native']} (native)", "address": ZERO, "decimals": 18, "listed": True, "source": "native"}
    lst = token_list(cid)
    if ADDR_RE.match(q):
        for t in lst:
            if (t.get("address") or "").lower() == q.lower():
                return _slim(t, "curated list")
        d = _detail(cid, q)
        if d:
            return d
        die(f"{role}: {q} is not a token Chord can read on {meta['name']}; its decimals are unknown. Do not guess them.", 2)
    exact = [_slim(t, "curated list") for t in lst if (t.get("symbol") or "").lower() == q.lower()]
    if len(exact) == 1:
        return exact[0]
    if len(exact) > 1:
        print(json.dumps({"error": "AMBIGUOUS", "role": role, "chain": meta["name"], "query": query,
                          "message": "Several tokens share this symbol. Show the person the candidates with full addresses and ask which one.",
                          "candidates": sorted(exact, key=lambda x: -(x.get("volume24hUsd") or 0))[:10]}, indent=1), file=sys.stderr)
        sys.exit(3)
    near = [_slim(t, "partial match") for t in lst if q.lower() in (t.get("symbol") or "").lower() or q.lower() in (t.get("name") or "").lower()][:10]
    print(json.dumps({"error": "NO_MATCH", "role": role, "chain": meta["name"], "query": query,
                      "message": "No listed token has this symbol on this chain. Ask the person for the contract address.", "nearMatches": near}, indent=1), file=sys.stderr)
    sys.exit(3)


def to_raw(amount, decimals):
    """'25.5' → integer string in the token's smallest unit. Refuses more decimals than the token has."""
    s = str(amount).strip()
    if not re.match(r"^\d+(\.\d+)?$", s):
        die(f"amount '{amount}' must be plain digits with an optional decimal point (no commas, no units)")
    whole, _, frac = s.partition(".")
    if len(frac) > decimals:
        die(f"amount '{amount}' has {len(frac)} decimal places; this token has {decimals}. Ask, do not round.")
    raw = int(whole) * 10 ** decimals + int((frac + "0" * decimals)[:decimals] or "0")
    if raw <= 0:
        die("amount must be greater than zero")
    return str(raw)


def to_human(raw, decimals):
    v = int(raw)
    neg = v < 0
    whole, frac = divmod(abs(v), 10 ** decimals)
    f = str(frac).rjust(decimals, "0").rstrip("0") if decimals else ""
    return ("-" if neg else "") + (f"{whole}.{f}" if f else str(whole))


# Keccak-256 (the Ethereum hash, not NIST SHA3), standard library only: for the EIP-55 checksum of an address.
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M64 = (1 << 64) - 1


def keccak256(data):
    rate = 136
    p = bytearray(data) + b"\x01"
    while len(p) % rate:
        p.append(0)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i:off + 8 * i + 8], "little")
        for rc in _RC:
            cc = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
            d = [cc[(x - 1) % 5] ^ (((cc[(x + 1) % 5] << 1) | (cc[(x + 1) % 5] >> 63)) & _M64) for x in range(5)]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    v, r = a[x][y] ^ d[x], _ROT[x][y]
                    b[y][(2 * x + 3 * y) % 5] = ((v << r) | (v >> (64 - r))) & _M64 if r else v
            a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            a[0][0] ^= rc
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def to_checksum(addr):
    """The EIP-55 form of a 0x address."""
    low = addr[2:].lower()
    h = keccak256(low.encode()).hex()
    return "0x" + "".join(ch.upper() if ch.isalpha() and int(h[i], 16) >= 8 else ch for i, ch in enumerate(low))


def checked_address(raw, role="address"):
    """A 0x address whose capital letters, when it has any, match its EIP-55 checksum. A mismatch is how a typo shows."""
    w = str(raw).strip()
    body = w[2:]
    if body != body.lower() and body != body.upper() and to_checksum(w) != w:
        die(f"{role} {w}: its capital letters do not match the address checksum (EIP-55), the sign of a typo. Ask the person to "
            "copy the address again from its source; do not fix it by guessing.")
    return w


def wallet(raw, allow_solana=False):
    w = str(raw).strip()
    if ADDR_RE.match(w):
        return checked_address(w, "wallet")
    if allow_solana and SOL_RE.match(w):
        return w
    die(f"'{raw}' is not a wallet address" + (" (0x… or a Solana address)" if allow_solana else " (0x…)"))


def take(rows, n):
    return rows[:n] if isinstance(rows, list) else rows


def args_of(argv, flags=()):
    """Split argv into positionals and --flag value pairs (a flag in `flags` takes no value)."""
    pos, opt = [], {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            k = a[2:]
            if k in flags:
                opt[k] = True
            elif i + 1 < len(argv):
                opt[k] = argv[i + 1]
                i += 1
            else:
                die(f"--{k} needs a value")
        else:
            pos.append(a)
        i += 1
    return pos, opt
