#!/usr/bin/env python3
"""Holders (ChordSI): who holds a token and how much the top wallets own.  usage: holders.py CHAIN TOKEN [--limit N]"""
import contextlib
import datetime as dt
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "holders"


# Chains where Chord keeps its own holder ledger (every Transfer log of the token): the full list of balances.
LEDGER = {4663: "/v1/rh/token/{a}/holders", 5042: "/v1/arc/token/{a}/holders"}
USAGE = "usage: holders.py CHAIN TOKEN [--limit N]   (CHAIN: robinhood, arc, monad, avalanche, base, bnb, arbitrum, ethereum, solana)"


def utc(ms):
    if not isinstance(ms, (int, float)):
        return None
    s = ms / 1000 if ms > 10 ** 11 else ms
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def soft(path, params=None):
    """c.api without the retry, where a 5xx comes back as {"__soft__": detail} instead of ending the run."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf):
            return c.api(path, params, retries=0)
    except SystemExit as e:
        text = buf.getvalue()
        if e.code != 1:
            sys.stderr.write(text)
            raise
        try:
            return {"__soft__": json.loads(text)}
        except ValueError:
            return {"__soft__": {"error": "API_UNAVAILABLE"}}


def sol_mint(q):
    """A Solana mint as written, or a symbol looked up on Chord's Solana tape (several matches = exit 3)."""
    if c.SOL_RE.match(q):
        return q, None
    d = c.ok(c.api("/v1/chains/solana/search", {"q": q}), "Solana search")
    rows = d.get("tokens") or []
    exact = [t for t in rows if (t.get("symbol") or "").lower() == q.lower()]
    if len(exact) == 1:
        return exact[0]["token"], exact[0].get("symbol")
    cands = [{"mint": t.get("token"), "symbol": t.get("symbol"), "name": t.get("name"), "volumeUsd": round(t.get("volumeUsd") or 0),
              "liquidityUsd": round(t.get("liquidityUsd") or 0), "screen": t.get("screen")} for t in (exact or rows)]
    cands = sorted(cands, key=lambda x: -x["volumeUsd"])[:10]
    print(json.dumps({"error": "AMBIGUOUS" if exact else "NO_MATCH", "chain": "Solana", "query": q,
                      "message": "Several Solana tokens share this symbol. Show the person the mints and ask which one." if exact
                      else "No Solana token has exactly this symbol. Ask the person for the mint address.", "candidates": cands}, indent=1), file=sys.stderr)
    sys.exit(3)


def from_ledger(cid, addr, symbol, limit):
    d = soft(LEDGER[cid].format(a=addr), {"limit": limit})
    if "__soft__" in d:
        return None, d["__soft__"].get("detail") or d["__soft__"]
    c.ok(d, "holder ledger")
    cov = d.get("coverage") or {}
    top = [{"rank": i + 1, "holder": h.get("holder"), "kind": h.get("kind"), "amount": h.get("amount"), "sharePct": round(h.get("sharePct") or 0, 3)}
           for i, h in enumerate(d.get("top") or [])]
    res = {
        "chain": c.chain_name(cid), "token": d.get("token") or addr, "symbol": symbol,
        "source": "Chord holder ledger: every Transfer log of the token, read by Chord",
        "coverage": "full ledger",
        "complete": d.get("complete"),
        "backfillPct": cov.get("backfillPct"),
        "holders": d.get("holders"),
        "heldByWalletsPct": d.get("heldByWalletsPct"),
        "walletConcentrationPct": d.get("concentration"),
        "top": top,
        "updatedAt": utc(d.get("updatedAt")),
        "notes": ["walletConcentrationPct counts wallets only: pools and burn addresses are left out. sharePct in `top` is of the total supply, pools included.",
                  "kind: wallet, pool (a DEX pool holding liquidity) or burn."]
                 + ([] if d.get("complete") else ["complete is false: the ledger has not read back to the token's creation yet, so balances can be missing. Say so."]),
    }
    return {k: v for k, v in res.items() if v is not None}, None


def from_report(cid, addr, symbol):
    chain = "solana" if cid == "solana" else str(cid)
    d = c.ok(c.api(f"/v1/security/token/{chain}/{addr}"), "token report")
    f = d.get("facts") or {}
    chk = next((x for x in d.get("checks") or [] if x.get("id") == "top10_holders"), {})
    res = {
        "chain": c.chain_name(cid), "token": d.get("address") or addr, "symbol": d.get("symbol") or symbol, "name": d.get("name"),
        "source": chk.get("source") or "Chord token report",
        "coverage": "holder count, top-10 share and the 5 largest holders" if cid == "solana" else "holder count and top-10 share only",
        "holders": f.get("holders"),
        "top10Pct": f.get("top10Pct"),
        "top10Detail": chk.get("detail"),
    }
    if cid == "solana":
        res["top"] = [{"rank": i + 1, "holder": h.get("address"), "sharePct": h.get("pct"), **({"insider": True} if h.get("insider") else {})}
                      for i, h in enumerate(f.get("topHolders") or [])]
        res.update({k: f.get(k) for k in ("insiderHolders", "insiderPct", "creator", "creatorPct") if f.get(k) is not None})
    if res["holders"] is None and res["top10Pct"] is None:
        res["note"] = "No holder source answered for this token right now. Say that the holder count is unknown; do not guess."
    res["checkedAt"] = utc(d.get("checkedAt"))
    return res


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) != 2:
        c.die(USAGE)
    try:
        limit = int(opt.get("limit", 10))
    except ValueError:
        c.die("--limit must be a whole number")
    if not 1 <= limit <= 200:
        c.die("--limit must be between 1 and 200")
    cid = c.chain_id(pos[0], allow_solana=True)
    q = pos[1].strip()
    if cid == "solana":
        addr, symbol = sol_mint(q)
        c.out(from_report(cid, addr, symbol))
        return
    if c.ADDR_RE.match(q):
        addr, symbol = q.lower(), None
    else:
        t = c.resolve_token(cid, q)
        if t["address"] == c.ZERO:
            c.die(f"{t['symbol']} is the native coin of {c.chain_name(cid)}: it has no token contract and no holder list. Pass a token address.")
        addr, symbol = t["address"].lower(), t["symbol"]
    if cid in LEDGER:
        res, err = from_ledger(cid, addr, symbol, limit)
        if res:
            c.out(res)
            return
        # Ledger not built yet for this token (503 HOLDERS_PENDING) or not reachable: fall back to the report's count and top-10 share.
        res = from_report(cid, addr, symbol)
        res["ledger"] = {"status": (err or {}).get("error") or "unavailable", "message": "Chord is building the full holder ledger for this token. Run again in a few minutes for the full list."}
        c.out(res)
        return
    c.out(from_report(cid, addr, symbol))


if __name__ == "__main__":
    main(sys.argv[1:])
