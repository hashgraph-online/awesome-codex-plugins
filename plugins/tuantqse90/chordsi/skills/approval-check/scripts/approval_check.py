#!/usr/bin/env python3
"""Approval Check (ChordSI): which contracts can spend a wallet's tokens right now, which of them are risky, what is at
risk in dollars, and the unsigned revoke call for each one the person chooses to remove.

usage: approval_check.py WALLET [CHAIN|all]
       approval_check.py WALLET [CHAIN|all] --revoke SPENDER [--token TOKEN] [--user-confirmed]
       approval_check.py WALLET [CHAIN|all] --revoke-all-flagged [--user-confirmed]
  WALLET   the 0x wallet to check (read only; nothing is signed)
  CHAIN    bnb (default), ethereum, base, arbitrum, avalanche, monad, robinhood, arc, or all (every chain, tokens only)
  --revoke SPENDER       the revoke calls for every approval this spender holds (narrow with --token TOKEN)
  --revoke-all-flagged   the revoke calls for every approval Chord flags (fail or warning)
  --user-confirmed       print the unsigned calls. Without it a revoke run only lists what it would remove.
                         Pass it only after the person said yes, in a new message, to that list.
"""
import datetime as dt
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "approval-check"
USAGE = ("usage: approval_check.py WALLET [CHAIN|all] [--revoke SPENDER [--token TOKEN] | --revoke-all-flagged] [--user-confirmed]   "
         "(CHAIN, default bnb: bnb, ethereum, base, arbitrum, avalanche, monad, robinhood, arc, all)")
GROUPS = (("fail", "revokeNow"), ("warn", "review"), ("unknown", "unclear"), ("pass", "known"))
MAX_SPENDERS = {"fail": 8, "warn": 8, "unknown": 5, "pass": 5}
MAX_TOKENS = 6


def fetch(path, what):
    """One API call. A 429 / 503 / network failure becomes a sentence the person can act on (exit 1)."""
    buf, old = io.StringIO(), sys.stderr
    sys.stderr = buf
    try:
        d = c.api(path, timeout=60)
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
        c.die(f"{what} could not run right now{f' ({msg})' if msg else ''}. Nothing was decided: run it again in a minute.", 1)
    finally:
        sys.stderr = old
    return c.ok(d, what)


def chain_arg(raw):
    if str(raw).strip().lower() in ("all", "every", "*"):
        return "all"
    return c.chain_id(raw)


def utc(ms):
    if not isinstance(ms, (int, float)) or ms <= 0:
        return None
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def native_of(cid):
    return c.CHAINS.get(cid, {}).get("native") or "USDC"


def usd(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def distinct_usd(rows):
    """Dollars a set of approvals can take: each token's balance counts once, however many spenders can reach it."""
    best = {}
    for r in rows:
        v = r.get("valueAtRiskUsd")
        if isinstance(v, (int, float)):
            k = (r.get("chainId"), (r.get("token") or "").lower())
            best[k] = max(best.get(k, 0.0), v)
    return round(sum(best.values()), 2) if best else None


def token_entry(r, reason_of_group):
    e = {"symbol": r.get("tokenSymbol"), "token": r.get("token"), "kind": r.get("kind"),
         "allowance": r.get("allowanceText"), "unlimited": r.get("unlimited"),
         "atRiskUsd": usd(r.get("valueAtRiskUsd")), "approvedOn": r.get("approvedAt")}
    if r.get("amountSource") == "goplus":
        e["amountFrom"] = "GoPlus's index (the chain read failed)"
    if r.get("reason") and r.get("reason") != reason_of_group:
        e["reason"] = r.get("reason")
    return e


def grouped(rows, multi):
    """Rows (worst first, as the API sorts them), grouped per risk, one entry per spender with its tokens."""
    out = {key: [] for _, key in GROUPS}
    counts = {key: 0 for _, key in GROUPS}
    index = {}
    for r in rows:
        risk = r.get("risk") if r.get("risk") in MAX_SPENDERS else "unknown"
        key = dict(GROUPS)[risk]
        counts[key] += 1
        k = (risk, r.get("chainId"), (r.get("spender") or "").lower())
        if k not in index:
            ent = {"spender": r.get("spender"), "chordName": r.get("spenderName")}
            if r.get("spenderSelfName"):
                ent["nameItGivesItself"] = r.get("spenderSelfName")
            if multi:
                ent["chain"] = c.chain_name(r["chainId"]) if r.get("chainId") in c.CHAINS else r.get("chainId")
            ent.update({"reason": r.get("reason"), "approvals": 0, "atRiskUsd": None, "tokens": [], "_rows": []})
            index[k] = ent
            out[key].append(ent)
        ent = index[k]
        ent["approvals"] += 1
        ent["_rows"].append(r)
    for risk, key in GROUPS:
        shown = out[key][:MAX_SPENDERS[risk]]
        for ent in shown:
            rws = ent.pop("_rows")
            ent["atRiskUsd"] = distinct_usd(rws)
            ent["tokens"] = [token_entry(r, ent["reason"]) for r in rws[:MAX_TOKENS]]
            if len(rws) > MAX_TOKENS:
                ent["moreTokens"] = len(rws) - MAX_TOKENS
        if len(out[key]) > len(shown):
            shown.append({"moreSpenders": len(out[key]) - len(shown), "approvals": sum(e["approvals"] for e in out[key][len(shown):])})
        out[key] = shown
    return out, counts


def describe(r):
    who = r.get("spender") + (f" ({r['spenderName']})" if r.get("spenderName") else "")
    sym = r.get("tokenSymbol") or "token"
    if r.get("kind") == "nft":
        return f"Removes {who}'s permission to move every NFT in {sym} ({r.get('token')})."
    amount = r.get("allowanceText") or "an unknown amount"
    v = r.get("valueAtRiskUsd")
    held = "." if not isinstance(v, (int, float)) else (" (the wallet holds none of it now)." if v <= 0 else f", {money(v)} of what the wallet holds now.")
    return f"Removes {who}'s approval to spend {amount} {sym} ({r.get('token')})" + held


def money(v):
    return f"${v:,.2f}" if v < 1000 else f"${v:,.0f}"


def revoke_shape_ok(rv):
    """A revoke is only ever approve(spender, 0) or setApprovalForAll(operator, false), sent to the token, with no coin.
    Anything else is refused before it reaches the person's wallet."""
    if not isinstance(rv, dict):
        return False
    token, spender = str(rv.get("token") or "").lower(), str(rv.get("spender") or "").lower()
    if not (c.ADDR_RE.match(token) and c.ADDR_RE.match(spender)) or str(rv.get("to") or "").lower() != token or str(rv.get("value", "0")) != "0":
        return False
    tail = spender[2:].rjust(64, "0") + "0" * 64
    return str(rv.get("data") or "").lower() in ("0x095ea7b3" + tail, "0xa22cb465" + tail)


def revoke_mode(d, wallet, chain, opt):
    rows = d.get("approvals") or []
    if opt.get("revoke-all-flagged"):
        by_key = {((r.get("revoke") or {}).get("token", "").lower(), (r.get("revoke") or {}).get("spender", "").lower(), r.get("chainId")): r for r in rows}
        picked = []
        for rv in d.get("revokes") or []:
            r = by_key.get(((rv.get("token") or "").lower(), (rv.get("spender") or "").lower(), rv.get("chainId")))
            picked.append((rv, r))
        if not picked:
            c.die("Nothing to revoke: Chord flags no approval of this wallet" + ("" if chain == "all" else f" on {c.chain_name(chain)}") + ".", 2)
        what = "every flagged approval"
    else:
        sp = str(opt["revoke"]).strip()
        if not c.ADDR_RE.match(sp):
            c.die("--revoke needs the spender's full 0x address, exactly as the list shows it.")
        tok = str(opt.get("token") or "").strip()
        if tok and not c.ADDR_RE.match(tok):
            c.die("--token needs the token's full 0x address, exactly as the list shows it.")
        picked = [(r.get("revoke"), r) for r in rows if (r.get("spender") or "").lower() == sp.lower()
                  and (not tok or (r.get("token") or "").lower() == tok.lower()) and isinstance(r.get("revoke"), dict)]
        if not picked:
            c.die(f"No open approval to {sp}{f' on token {tok}' if tok else ''} in this answer" + ("" if chain == "all" else f" on {c.chain_name(chain)}")
                  + ". Run the check without --revoke and copy the spender from the list.", 2)
        what = f"the approvals held by {sp}"
    for rv, _ in picked:
        if not revoke_shape_ok(rv):
            c.die(f"The revoke call Chord returned for {(rv or {}).get('spender')} on {(rv or {}).get('token')} is not a plain "
                  "approve(spender, 0) or setApprovalForAll(operator, false) on that token. Do not sign it; use revoke.cash instead.", 1)
    chains = sorted({(rv or {}).get("chainId") for rv, _ in picked if rv}, key=str)
    gas = "; ".join(f"{sum(1 for rv, _ in picked if rv and rv.get('chainId') == ch)} on {c.chain_name(ch) if ch in c.CHAINS else ch}, gas paid in {native_of(ch)}" for ch in chains)
    items = []
    for i, (rv, r) in enumerate(picked, 1):
        removes = describe(r) if r else rv.get("label")
        item = {"step": i, "chain": c.chain_name(rv["chainId"]) if rv.get("chainId") in c.CHAINS else rv.get("chainId"), "removes": removes}
        if opt.get("user-confirmed"):
            item.update({"chainId": rv.get("chainId"), "from": wallet, "to": rv.get("to"), "data": rv.get("data"), "value": rv.get("value", "0")})
        items.append(item)
    if not opt.get("user-confirmed"):
        c.out({
            "mode": "preview", "wallet": wallet, "revokes": what, "transactions": len(items), "gas": f"Each revoke is one transaction the wallet signs and pays gas for ({gas}).",
            "wouldRemove": items,
            "next": "Show the person this list and the gas. Ask for an explicit yes in a new message. Then run the same command with --user-confirmed.",
        })
        return
    c.out({
        "mode": "revoke", "wallet": wallet, "revokes": what,
        "unsigned": True, "transactions": items,
        "gas": f"{len(items)} transaction{'s' if len(items) > 1 else ''} ({gas}).",
        "howToSign": ("The person sends each one from the wallet above, in their own wallet app, on the chain shown: to = the token, data as given, "
                      "value 0. A revoke sent from another wallet changes nothing. Nothing here is signed or sent."),
        "afterwards": "Run the check again in a minute: the revoked approvals should be gone.",
    })


def main(argv):
    pos, opt = c.args_of(argv, flags=("revoke-all-flagged", "user-confirmed"))
    if not 1 <= len(pos) <= 2:
        c.die(USAGE)
    if opt.get("revoke") and opt.get("revoke-all-flagged"):
        c.die("Use --revoke SPENDER or --revoke-all-flagged, not both.")
    if opt.get("token") and not opt.get("revoke"):
        c.die("--token narrows --revoke SPENDER to one token; pass --revoke too.")
    wallet = c.wallet(pos[0]).lower()
    chain = chain_arg(pos[1] if len(pos) > 1 else "bnb")
    where = "every chain" if chain == "all" else c.chain_name(chain)
    d = fetch(f"/v1/security/approvals/{chain}/{wallet}", f"approval check on {where}")

    if opt.get("revoke") or opt.get("revoke-all-flagged"):
        revoke_mode(d, wallet, chain, opt)
        return

    rows = d.get("approvals") or []
    facts = d.get("facts") or {}
    multi = chain == "all"
    groups, counts = grouped(rows, multi)
    coverage = next((x for x in d.get("checks") or [] if x.get("id") == "coverage"), {})
    flagged_rows = [r for r in rows if r.get("risk") in ("fail", "warn")]
    open_n = facts.get("open") if isinstance(facts.get("open"), int) else len(rows)

    notes = []
    if facts.get("goplusUnavailable"):
        notes.append(f"GoPlus's approval index did not answer for {', '.join(facts['goplusUnavailable'])}: approvals on tokens outside Chord's list were "
                     "not read. Run the check again in a minute before calling this wallet clean.")
    if facts.get("goplusNotCovering"):
        notes.append(f"On {', '.join(facts['goplusNotCovering'])} Chord reads allowances only for the listed tokens the wallet holds, against the "
                     "spenders Chord knows: an approval to any other contract is not seen there.")
    if coverage.get("status") == "unknown":
        notes.append(coverage.get("detail"))
    if not rows and coverage.get("status") == "pass" and re.search(r"\bamong 0 tokens\b", coverage.get("detail") or ""):
        notes.append("The wallet holds no token on Chord's list here, so this rests on GoPlus's approval index alone, which "
                     "had none on record.")
    if open_n > len(rows):
        notes.append(f"{open_n - len(rows)} more open approvals exist than the API lists (it returns the worst {len(rows)}).")
    unpriced = sum(1 for r in rows if not isinstance(r.get("valueAtRiskUsd"), (int, float)))
    if unpriced:
        notes.append(f"{unpriced} approval{'s have' if unpriced > 1 else ' has'} no dollar figure: the wallet holds none of that token on Chord's list, "
                     "or Chord has no price. If the wallet receives the token later, the spender can take it.")
    if isinstance(facts.get("clearedSinceGoPlus"), int) and facts["clearedSinceGoPlus"] > 0:
        notes.append(f"{facts['clearedSinceGoPlus']} approval{'s' if facts['clearedSinceGoPlus'] > 1 else ''} GoPlus still lists "
                     f"{'are' if facts['clearedSinceGoPlus'] > 1 else 'is'} now zero on-chain (already revoked or used up): left out.")
    notes.append("These checks look for known red flags; they never prove a spender is safe. An unknown contract is one Chord's own list "
                 "does not name, not one proven bad.")

    revoke_cash = next((s.get("href") for s in d.get("sources") or [] if "revoke.cash" in (s.get("href") or "")), None)
    c.out({
        "wallet": wallet,
        "chains": facts.get("chains") or [where],
        "verdict": d.get("verdict"),
        "partial": d.get("partial"),
        "summary": {
            "openApprovals": open_n,
            "unlimited": facts.get("unlimited"),
            "revokeNow": counts["revokeNow"],
            "review": counts["review"],
            "unclear": counts["unclear"],
            "knownSpenders": counts["known"],
            "flaggedAtRiskUsd": distinct_usd(flagged_rows),
            "allAtRiskUsd": distinct_usd(rows),
        },
        "checked": coverage.get("detail"),
        "revokeNow": groups["revokeNow"],
        "review": groups["review"],
        "unclear": groups["unclear"],
        "known": groups["known"],
        "revokeCallsReady": len(d.get("revokes") or []),
        "toRevoke": ("List the rows first. After the person says yes in a new message: --revoke SPENDER (one spender, every token), "
                     "or --revoke-all-flagged, first without --user-confirmed to show what goes, then with it to print the unsigned calls."),
        "doubleCheck": revoke_cash,
        "notes": notes,
        "checkedAt": utc(d.get("checkedAt")),
    })


if __name__ == "__main__":
    main(sys.argv[1:])
