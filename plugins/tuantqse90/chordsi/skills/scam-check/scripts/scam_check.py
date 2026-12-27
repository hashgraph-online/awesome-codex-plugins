#!/usr/bin/env python3
"""Scam Check (ChordSI): is this address safe to send to, or is this link a phishing site?

usage: scam_check.py address CHAIN ADDRESS [--wallet SENDER]
       scam_check.py link URL
  address  CHAIN: bnb, ethereum, base, arbitrum, avalanche, monad, robinhood, arc, or all. ADDRESS: the full 0x address
           to send to. --wallet: the sender's own wallet, so the address is compared with the ones it already deals with
           (address poisoning: a look-alike planted in its history)
  link     the link exactly as it was received. It is never opened: only its name is checked.
"""
import datetime as dt
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "scam-check"
USAGE = ("usage: scam_check.py address CHAIN ADDRESS [--wallet SENDER]  |  scam_check.py link URL   "
         "(CHAIN: bnb, ethereum, base, arbitrum, avalanche, monad, robinhood, arc, all)")
RANK = {"fail": 0, "warn": 1, "unknown": 2, "pass": 3}


def fetch(path, params, what):
    """One API call. A 429 / 503 / network failure becomes a sentence the person can act on (exit 1)."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, params, timeout=60)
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
        c.die(f"{what} could not run right now{f' ({msg})' if msg else ''}. Nothing was decided: do not send or open anything yet, "
              "and run it again in a minute.", 1)
    finally:
        sys.stderr = old
    return c.ok(d, what)


def utc(ms):
    if not isinstance(ms, (int, float)) or ms <= 0:
        return None
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def split(checks):
    rows = sorted(checks or [], key=lambda x: RANK.get(x.get("status"), 2))
    pick = lambda st: [{"check": x.get("label"), "detail": x.get("detail"), "source": x.get("source")} for x in rows if x.get("status") == st]
    return {"failed": pick("fail"), "warnings": pick("warn"),
            "unknown": [{"check": x.get("label"), "detail": x.get("detail")} for x in rows if x.get("status") == "unknown"],
            "passed": [x.get("label") for x in rows if x.get("status") == "pass"]}


def defang(host):
    """A host written so no chat or editor turns it into a link."""
    return (host or "").replace(".", "[.]")


def address_mode(pos, opt):
    if len(pos) != 3:
        c.die("usage: scam_check.py address CHAIN ADDRESS [--wallet SENDER]")
    raw = pos[1].strip().lower()
    chain = "all" if raw in ("all", "every", "*") else c.chain_id(raw)
    addr = pos[2].strip()
    if not c.ADDR_RE.match(addr):
        c.die("ADDRESS must be the full 0x address (40 hex characters), pasted whole. A shortened address cannot be checked: "
              "shortening is exactly what address poisoning exploits.")
    sender = c.wallet(opt["wallet"]) if opt.get("wallet") else None
    where = "every chain" if chain == "all" else c.chain_name(chain)
    d = fetch(f"/v1/security/address/{chain}/{addr.lower()}", {"wallet": sender}, f"address check on {where}")
    facts = d.get("facts") or {}
    checks = d.get("checks") or []
    looks = [x for x in checks if x.get("id") == "lookalike" and x.get("status") == "fail"]
    poison = [x for x in checks if x.get("id") == "poison_transfer" and x.get("status") == "fail"]
    kinds = facts.get("kind") or {}
    # The API names chains its own way ("Avalanche C-Chain"): read the one chain asked by the name it answered with.
    here = (next(iter(kinds.values()), None) if len(kinds) == 1 else kinds.get(facts.get("chain"))) if chain != "all" else None

    action = None
    if looks or poison:
        why = ("copies the first and last characters of another one (lookAlikeOf)" if looks
               else "turned up in a zero-value transfer with the sender's wallet")
        action = (f"Do not send. This address {why}: the address-poisoning trick. Get the address again from its source "
                  "(the person or app being paid, never the wallet's history) and compare every character.")
    elif d.get("verdict") == "avoid":
        action = "Do not send: see failed."

    notes = []
    if not sender:
        notes.append("No --wallet: the look-alike check compared it only with the contracts Chord names. Pass the sender's "
                     "wallet to compare it with the addresses that wallet already deals with.")
    elif facts.get("transfersRead"):
        notes.append(f"Compared with {facts.get('comparedWith', 0)} addresses the sender deals with (its token transfers over "
                     f"the last {facts['transfersRead']} and its swaps on Chord's tape), and with the contracts Chord names.")
    else:
        notes.append(f"Compared with {facts.get('comparedWith', 0)} addresses from the sender's swaps on Chord's tape. Its recent "
                     "token transfers are read only when one chain is named: run it on the chain the person sends on.")
    if chain == "all":
        notes.append("Checked on every chain: say which chain the person sends on, and run it on that chain to read its code there.")
    notes.append("These checks look for known red flags; they never prove an address is safe. A clean answer does not "
                 "replace confirming the address with the person being paid.")

    out = {
        "check": "address",
        "chain": facts.get("chain") or where,
        "address": d.get("subject") or addr.lower(),
        "verdict": d.get("verdict"),
        "partial": d.get("partial"),
        "action": action,
        "lookAlikeOf": facts.get("lookAlikeOf") or [],
        "chordName": facts.get("name"),
        "kind": kinds if chain == "all" else here,
        "contractNameFromSource": facts.get("contractName"),
        "transactionsSent": facts.get("transactionsSent") if here in ("eoa", "delegated") else None,
        "delegatesTo": facts.get("delegatesTo"),
        "reputationFlags": facts.get("goplusFlags") or [],
        **split(checks),
        "senderChecked": sender,
        "explorer": next((s.get("href") for s in d.get("sources") or [] if "/address/" in (s.get("href") or "")), None),
        "notes": notes,
        "checkedAt": utc(d.get("checkedAt")),
    }
    c.out({k: v for k, v in out.items() if v is not None or k in ("verdict", "action", "chordName")})


def link_mode(pos, opt):
    if len(pos) != 2:
        c.die("usage: scam_check.py link URL   (the link exactly as it was received, in quotes)")
    if opt:
        c.die("link takes no options: pass the link alone, in quotes.")
    url = pos[1].strip()
    if not url:
        c.die("Pass the link exactly as it was received.")
    if len(url) > 2048:
        c.die("That link is over 2,048 characters. Pass it from the start up to the end of the site name at least.")
    d = fetch("/v1/security/url", {"url": url}, "link check")
    facts = d.get("facts") or {}
    host = facts.get("host") or ""
    display = facts.get("display") or host
    verdict = d.get("verdict")
    brands = [{"brand": b.get("brand"), "how": b.get("how"), "officialSite": b.get("officialSite")} for b in facts.get("brands") or []]

    # A name in look-alike letters is written in its real (punycode) form: the display form reads like the brand's own.
    plain = defang(host) + (f" (it displays as {defang(display)}, with look-alike letters)" if display != host else "")
    if verdict == "avoid":
        action = "Do not open it, do not connect a wallet, do not sign anything there. Write it only as plain text: " + plain + "."
    elif verdict in ("caution", "unknown"):
        action = ("Not opened by Chord. Write it as plain text, " + plain + ", and let the person decide; "
                  "if they want the brand's site, have them type its known address themselves.")
    else:
        action = None
    notes = ["The link was never opened: Chord checked its site name (and, on hosting platforms, the page path), not what the page contains."]
    if verdict == "ok":
        notes.append("No known red flag found. That is not proof the site is safe: the person should reach a site by typing "
                     "it or from their own bookmark, not from a message, a reply or an ad.")
    out = {
        "check": "link",
        "site": facts.get("site"),
        "host": display if display == host else f"{display} ({host})",
        "writeAs": plain if verdict != "ok" else None,
        "verdict": verdict,
        "partial": d.get("partial"),
        "action": action,
        "officialSiteOf": facts.get("officialFor"),
        "imitates": brands,
        "registered": facts.get("registered"),
        "ageDays": facts.get("ageDays"),
        "hostedOn": facts.get("hostedOn"),
        "listsChecked": facts.get("listsChecked"),
        **split(d.get("checks")),
        "notes": notes,
        "checkedAt": utc(d.get("checkedAt")),
    }
    c.out({k: v for k, v in out.items() if v is not None or k in ("verdict", "action")})


def main(argv):
    pos, opt = c.args_of(argv)
    if not pos:
        c.die(USAGE)
    mode = pos[0].lower()
    if mode == "address":
        address_mode(pos, opt)
    elif mode in ("link", "url"):
        link_mode(pos, opt)
    else:
        c.die(USAGE)


if __name__ == "__main__":
    main(sys.argv[1:])
