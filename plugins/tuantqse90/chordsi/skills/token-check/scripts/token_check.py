#!/usr/bin/env python3
"""Token Check (ChordSI): is a token safe to buy?  usage: token_check.py CHAIN TOKEN"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "token-check"


def main(argv):
    pos, _ = c.args_of(argv)
    if len(pos) != 2:
        c.die("usage: token_check.py CHAIN TOKEN   (CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)")
    cid = c.chain_id(pos[0], allow_solana=True)
    token = pos[1].strip()
    if cid == "solana":
        if not c.SOL_RE.match(token):
            c.die("On Solana pass the mint address, exactly as written.")
        addr, chain = token, "solana"
    else:
        addr = token if c.ADDR_RE.match(token) else c.resolve_token(cid, token)["address"]
        chain = str(cid)
    d = c.ok(c.api(f"/v1/security/token/{chain}/{addr}"), "token check")
    checks = d.get("checks") or []
    pick = lambda st: [{"check": x.get("label"), "detail": x.get("detail"), "source": x.get("source")} for x in checks if x.get("status") == st]
    facts = d.get("facts") or {}
    c.out({
        "chain": c.chain_name(cid), "address": d.get("address"), "symbol": d.get("symbol"), "name": d.get("name"),
        "verdict": d.get("verdict"), "score": d.get("score"), "partial": d.get("partial"),
        "failed": pick("fail"), "warnings": pick("warn"), "unknown": [x.get("label") for x in checks if x.get("status") == "unknown"],
        "passed": [x.get("label") for x in checks if x.get("status") == "pass"],
        "facts": {k: facts.get(k) for k in ("buyTaxPct", "sellTaxPct", "transferTaxPct", "honeypot", "holders", "top10Pct", "owner", "ownerRenounced",
                                            "proxy", "verifiedSource", "mintable", "blacklist", "pausable", "lpLockedPct", "creator", "creatorPct", "simulation") if k in facts},
        "checkedAt": d.get("checkedAt"),
    })


if __name__ == "__main__":
    main(sys.argv[1:])
