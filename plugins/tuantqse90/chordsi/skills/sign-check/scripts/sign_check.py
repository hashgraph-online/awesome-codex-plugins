#!/usr/bin/env python3
"""Sign Check (ChordSI): before signing anything, what it does and what is wrong with it.

usage: sign_check.py tx CHAIN TO DATA [--value N] [--from ADDR]
       sign_check.py hash HASH [CHAIN]
       sign_check.py typed FILE_OR_JSON [CHAIN]
  tx     a transaction the wallet asks to send: CHAIN (bnb, ethereum, base, arbitrum, avalanche, monad, robinhood, arc),
         TO (the contract or address it is sent to), DATA (its 0x calldata, exactly as the wallet shows it),
         --value (coin sent: wei, 0x hex, or a coin amount like 0.5), --from (the wallet that would sign: Chord then
         simulates it and shows what it moves)
  hash   a transaction already sent: its 0x hash; CHAIN optional (every chain Chord reads is searched)
  typed  an EIP-712 signature request (Permit2, permit, Seaport, any typedData): a file path, - for stdin, or the JSON
         itself; CHAIN optional (the request usually names its chain)
"""
import datetime as dt
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "sign-check"
USAGE = ("usage: sign_check.py tx CHAIN TO DATA [--value N] [--from ADDR]  |  sign_check.py hash HASH [CHAIN]  |  "
         "sign_check.py typed FILE_OR_JSON [CHAIN]   (CHAIN: bnb, ethereum, base, arbitrum, avalanche, monad, robinhood, arc)")
HEX_RE = re.compile(r"^0x([0-9a-fA-F]{2})*$")
HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
RANK = {"fail": 0, "warn": 1, "unknown": 2, "pass": 3}
TX_FACTS = ("chain", "to", "from", "value", "function", "decodedBy", "actions", "simulation", "status", "time")
SIG_FACTS = ("type", "primaryType", "domain", "chain", "verifyingContract", "signer", "grants", "signatureValidUntil", "witness", "seaport")


def fetch(body, what):
    """One POST /v1/security/tx. A 429 / 503 / network failure becomes a sentence the person can act on (exit 1)."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api("/v1/security/tx", body=body, timeout=60)
    except SystemExit as e:
        sys.stderr = old
        text = buf.getvalue()
        if e.code != 1:
            print(text, file=sys.stderr, end="")
            raise
        try:
            det = json.loads(text.strip().splitlines()[-1]).get("detail") or {}
        except (ValueError, IndexError, AttributeError):
            det = {}
        msg = (det.get("message") or "").strip()
        if det.get("status") == 429:
            c.die(f"{what}: Chord is limiting safety checks right now. {msg} Wait a few minutes, then run it again.".replace("  ", " "), 1)
        c.die(f"{what} could not run right now{f' ({msg})' if msg else ''}. Nothing was decided: do not sign yet, and run it again in a minute.", 1)
    finally:
        sys.stderr = old
    return c.ok(d, what)


def utc(ms):
    if not isinstance(ms, (int, float)) or ms <= 0:
        return None
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def read_typed(src):
    if src == "-":
        text = sys.stdin.read()
    elif os.path.isfile(src):
        with open(src, encoding="utf-8") as f:
            text = f.read()
    else:
        text = src
    text = text.strip()
    if not text:
        c.die("typed: nothing to check. Paste the signature request exactly as the wallet shows it.")
    if len(text) > 100_000:
        c.die("typed: the request is over 100 KB. Paste only the typed data (types, primaryType, domain, message).")
    try:
        td = json.loads(text)
    except ValueError:
        c.die("typed: that is not JSON. Ask for the full signature request as the wallet shows it (the typed data with "
              "types, primaryType, domain and message), or the raw eth_signTypedData_v4 request.")
    # A whole JSON-RPC request, or a body someone already wrapped: take the part the API reads.
    if isinstance(td, dict) and isinstance(td.get("params"), list) and "signtypeddata" in str(td.get("method", "")).lower():
        td = td["params"]
    elif isinstance(td, dict) and "typedData" in td and "message" not in td:
        td = td["typedData"]
    if not isinstance(td, (dict, list, str)):
        c.die("typed: expected the typed data object, or the [signer, typedData] params of eth_signTypedData_v4.")
    return td


def rows(checks):
    """Checks, worst first, with exact repeats folded into one."""
    seen, out = set(), []
    for x in sorted(checks or [], key=lambda x: RANK.get(x.get("status"), 2)):
        k = (x.get("id"), x.get("status"), x.get("detail"))
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


def main(argv):
    pos, opt = c.args_of(argv)
    if not pos:
        c.die(USAGE)
    mode = pos[0].lower()
    if mode == "tx":
        if len(pos) != 4:
            c.die("usage: sign_check.py tx CHAIN TO DATA [--value N] [--from ADDR]. Use the exact 'to' and 'data' the wallet shows; never guess them.")
        cid = c.chain_id(pos[1])
        to, data = pos[2].strip(), pos[3].strip()
        if not c.ADDR_RE.match(to):
            c.die("TO must be the full 0x address the transaction is sent to (40 hex characters), copied from the wallet.")
        if not HEX_RE.match(data):
            c.die("DATA must be the transaction's 0x hex calldata, copied whole from the wallet (use 0x for a plain coin transfer).")
        body = {"chain": str(cid), "to": to, "data": data}
        if opt.get("value") not in (None, ""):
            body["value"] = str(opt["value"]).strip()
        if opt.get("from"):
            body["from"] = c.wallet(opt["from"])
        what = f"transaction check on {c.chain_name(cid)}"
    elif mode == "hash":
        if len(pos) not in (2, 3):
            c.die("usage: sign_check.py hash HASH [CHAIN]")
        h = pos[1].strip()
        if not HASH_RE.match(h):
            c.die("HASH must be a 0x transaction hash (66 characters), copied whole.")
        body = {"hash": h}
        if len(pos) == 3:
            body["chain"] = str(c.chain_id(pos[2]))
        what = "transaction lookup" + (f" on {c.chain_name(int(body['chain']))}" if "chain" in body else "")
    elif mode == "typed":
        if len(pos) not in (2, 3):
            c.die("usage: sign_check.py typed FILE_OR_JSON [CHAIN]   (a file path, - for stdin, or the JSON itself)")
        body = {"typedData": read_typed(pos[1])}
        if len(pos) == 3:
            body["chain"] = str(c.chain_id(pos[2]))
        what = "signature check"
    else:
        c.die(USAGE)
    if mode != "tx" and (opt.get("value") or opt.get("from")):
        c.die("--value and --from go with tx only.")

    d = fetch(body, what)
    checks = rows(d.get("checks"))
    facts = d.get("facts") or {}
    keep = SIG_FACTS if d.get("kind") == "signature" else TX_FACTS
    out_facts = {k: facts[k] for k in keep if k in facts and facts[k] not in (None, "", [])}
    if d.get("kind") == "signature" and facts.get("fields"):
        out_facts["fields"] = facts["fields"][:12]
    if isinstance(facts.get("parties"), list):
        out_facts["addresses"] = facts["parties"][:12]

    notes = []
    folded = len(d.get("checks") or []) - len(checks)
    if folded > 0:
        notes.append(f"{folded} repeated row{'s' if folded > 1 else ''} folded into one.")
    if mode == "tx" and "from" not in body:
        notes.append("Not simulated: run it again with --from (the wallet that would sign) to see what it would move.")
    if d.get("verdict") == "ok":
        notes.append("No known red flag found. That is not proof it is safe: sign only on a site the person opened themselves.")
    elif d.get("verdict") == "unknown":
        notes.append("Chord could not tell what this does. Treat it as unsafe unless the person is sure of the site that asked.")
    explorer = next((s.get("href") for s in d.get("sources") or [] if "/tx/" in (s.get("href") or "")), None)

    c.out({
        "check": d.get("kind"),
        "subject": d.get("subject"),
        "verdict": d.get("verdict"),
        "partial": d.get("partial"),
        "meaning": d.get("meaning"),
        "worst": [{"check": x.get("label"), "status": x.get("status"), "detail": x.get("detail"), "source": x.get("source")}
                  for x in checks if x.get("status") in ("fail", "warn")][:6],
        "unknown": [{"check": x.get("label"), "detail": x.get("detail")} for x in checks if x.get("status") == "unknown"][:4],
        "passed": [{"check": x.get("label"), "detail": x.get("detail")} for x in checks if x.get("status") == "pass"][:5],
        "facts": out_facts,
        "explorer": explorer,
        "notes": notes,
        "checkedAt": utc(d.get("checkedAt")),
    })


if __name__ == "__main__":
    main(sys.argv[1:])
