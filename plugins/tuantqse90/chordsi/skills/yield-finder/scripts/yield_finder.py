#!/usr/bin/env python3
"""Yield Finder (ChordSI): where a token earns (lending, staking, vaults), ranked by APY with TVL and warnings.
usage: yield_finder.py [TOKEN] [--chain CHAIN] [--kind lend|stake|vault|all] [--min-tvl USD] [--sort apy|tvl] [--limit N]
       yield_finder.py --view protocols [--category NAME] [--limit N]
       yield_finder.py --view staking
       yield_finder.py --view plan --amount MON [--risk low|med|high] [--wallet 0x...]"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "yield-finder"


USAGE = ("usage: yield_finder.py [TOKEN] [--chain CHAIN] [--kind lend|stake|vault|all] [--min-tvl USD] [--sort apy|tvl] [--limit N]\n"
         "       yield_finder.py --view protocols|staking|plan [--category NAME] [--amount MON] [--risk low|med|high] [--wallet 0x...]")
VIEWS = ("rank", "protocols", "staking", "plan")
KINDS = ("lend", "stake", "vault", "all")
MONAD, RH, ETH = 143, 4663, 1
COVERED = "Monad (lending on Aave V3, Morpho and Euler V2, plus MON liquid staking), Robinhood Chain and Ethereum (one Morpho vault each)"
PROTO = {"aave-v3": "Aave V3", "morpho": "Morpho", "euler-v2": "Euler V2"}
ALIAS = {"ETH": "WETH", "MON": "MON", "WMON": "MON"}  # MON / WMON = stake MON, or lend WMON


def utc(ts):
    if not isinstance(ts, (int, float)) or ts <= 0:
        return None
    s = ts / 1000 if ts > 10 ** 11 else ts
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def r0(v):
    return round(v) if isinstance(v, (int, float)) else None


def r2(v):
    return round(v, 2) if isinstance(v, (int, float)) else None


def pct(frac):
    return round(frac * 100, 2) if isinstance(frac, (int, float)) else None


def clean(d):
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def nodash(text):
    """API text passed through: long dashes become plain punctuation."""
    if not isinstance(text, str):
        return text
    return text.replace(" \u2014 ", ": ").replace("\u2014", ", ").replace(" \u2013 ", " to ").replace("\u2013", " to ").replace("\u2192", "to")


def flags_for(apy, apy30, tvl, util=None, liquid_share=None, then="over 30 days"):
    out = []
    if isinstance(tvl, (int, float)):
        if tvl < 100_000:
            out.append("tiny TVL (under $100k): a few deposits or withdrawals move the rate, and exits can be slow")
        elif tvl < 1_000_000:
            out.append("small TVL (under $1M)")
    if isinstance(apy, (int, float)):
        if isinstance(apy30, (int, float)):
            if apy >= 2 * apy30 and apy - apy30 >= 3:
                out.append(f"spike: {apy:.1f}% now vs {apy30:.1f}% {then}; a jump like this rarely lasts")
            elif apy30 >= 2 * apy and apy30 - apy >= 3:
                out.append(f"falling: {apy:.1f}% now vs {apy30:.1f}% {then}")
        elif apy >= 15:
            out.append("no 30-day history: a rate this high is unproven")
    if isinstance(util, (int, float)) and util >= 0.95:
        out.append(f"{util * 100:.0f}% lent out: withdrawals may wait until borrowers repay")
    if isinstance(liquid_share, (int, float)) and liquid_share < 0.1:
        out.append(f"only {liquid_share * 100:.0f}% of the vault can be withdrawn right now")
    return out


# Monad: /v1/defi/opportunities (lending supply markets + liquid staking)

def monad_rows():
    d = c.ok(c.api("/v1/defi/opportunities"), "yield board")
    inst = d.get("instruments") or []
    # Aave V3 reserves share one pool address and the API gives them one 30-day figure: not per asset, so not used.
    seen = {}
    for i in inst:
        seen.setdefault((i.get("protocol"), (i.get("address") or "").lower()), []).append(i.get("apy30d"))
    shared = {k for k, v in seen.items() if len(v) > 1 and len(set(v)) == 1}
    rows = []
    for i in inst:
        lst = i.get("kind") == "lst"
        apy, apy30 = pct(i.get("apy")), pct(i.get("apy30d"))
        if (i.get("protocol"), (i.get("address") or "").lower()) in shared:
            apy30 = None
        rows.append({
            "chain": "Monad", "kind": "stake" if lst else "lend",
            "deposit": "MON" if lst else i.get("symbol"), "receive": i.get("symbol") if lst else None,
            "protocol": i.get("name") if lst else PROTO.get(i.get("protocol"), i.get("protocol")),
            "market": i.get("address"), "apyPct": apy,
            # staking: growth of the exchange rate over 30 days; lending: the one rate snapshot of 30 days ago
            "apy30dAvgPct": apy30 if lst else None, "apy30dAgoPct": None if lst else apy30, "tvlUsd": r0(i.get("tvlUsd")),
            "utilizationPct": pct(i.get("utilization")), "borrowApyPct": pct(i.get("borrowApy")),
            "risk": f"{i.get('riskLabel')} ({i.get('riskScore')}/100)" if i.get("riskLabel") else None,
            "exit": nodash(i.get("exit")), "flags": flags_for(apy, apy30, i.get("tvlUsd"), i.get("utilization"), then="over 30 days" if lst else "30 days ago"),
            "apiNotes": [nodash(n) for n in i.get("notes") or [] if n],
            "_match": {(i.get("symbol") or "").upper()} | ({"MON"} if lst else set()) | ({"MON"} if (i.get("symbol") or "").upper() == "WMON" else set()),
        })
    return rows, bool(shared)


# Robinhood Chain + Ethereum: /v1/earn/vaults (the Morpho vaults Chord's Cash Earn uses)

def apy_from_history(hist, days=30):
    """Annualized growth of the share price over the last `days` (realized, after fees)."""
    pts = [h for h in hist or [] if isinstance(h.get("sharePrice"), (int, float)) and h.get("t")]
    if len(pts) < 2:
        return None
    pts.sort(key=lambda h: h["t"])
    end = pts[-1]
    target = end["t"] - days * 86_400_000
    start = min(pts, key=lambda h: abs(h["t"] - target))
    span = (end["t"] - start["t"]) / 86_400_000
    if span < days * 0.8 or start["sharePrice"] <= 0:
        return None
    return round(((end["sharePrice"] / start["sharePrice"]) ** (365 / span) - 1) * 100, 2)


def vault_rows(chains):
    d = c.ok(c.api("/v1/earn/vaults"), "vaults")
    if not d.get("on"):
        return [], "Chord's vault list is switched off right now."
    rows = []
    for v in d.get("vaults") or []:
        if v.get("chainId") not in chains:
            continue
        apy, apy30 = r2(v.get("apyPct")), apy_from_history(v.get("history"))
        size, liquid = v.get("sizeUsd"), v.get("liquidUsd")
        share = liquid / size if isinstance(size, (int, float)) and size > 0 and isinstance(liquid, (int, float)) else None
        asset = (v.get("asset") or {}).get("symbol")
        rows.append({
            "chain": v.get("chainName") or c.chain_name(v.get("chainId")), "kind": "vault", "deposit": asset, "receive": v.get("symbol"),
            "protocol": f"{v.get('protocol')} vault, curated by {v.get('curator')}" if v.get("curator") else v.get("protocol"),
            "name": v.get("name"), "market": v.get("address"), "apyPct": apy, "apy30dAvgPct": apy30,
            "morphoAverageApyPct": r2(v.get("avgApyPct")), "tvlUsd": r0(size), "withdrawableNowUsd": r0(liquid),
            "performanceFeePct": r2(v.get("feePct")), "lendsAgainst": [f"{x.get('symbol')} {x.get('pct')}%" for x in v.get("lends") or []][:5],
            "explorer": v.get("explorer"), "flags": flags_for(apy, apy30, size, None, share),
            "_match": {(asset or "").upper()},
        })
    return rows, None


def rank_view(token, chain, kind, min_tvl, sort, limit):
    if chain is not None and chain not in (MONAD, RH, ETH):
        c.die(f"Chord has no yield data for {c.chain_name(chain)}. Covered: {COVERED}.")
    if kind == "vault" and chain == MONAD:
        c.die("Chord has no vault rates on Monad. Use --kind lend or stake there, or --chain robinhood / ethereum for vaults.")
    if kind in ("lend", "stake") and chain in (RH, ETH):
        c.die(f"On {c.chain_name(chain)} Chord lists vaults only (--kind vault). Lending and staking rates are Monad only.")
    rows, notes, shared30 = [], [], False
    if chain in (None, MONAD) and kind in ("lend", "stake", "all"):
        r, shared30 = monad_rows()
        rows += r
    if chain in (None, RH, ETH) and kind in ("vault", "all"):
        r, note = vault_rows((RH, ETH) if chain is None else (chain,))
        rows += r
        if note:
            notes.append(note)
    if kind != "all":
        rows = [x for x in rows if x["kind"] == kind]
    if token:
        want = ALIAS.get(token.upper(), token.upper())
        rows = [x for x in rows if want in x["_match"]]
    small = [x for x in rows if (x.get("tvlUsd") or 0) < min_tvl]
    rows = [x for x in rows if (x.get("tvlUsd") or 0) >= min_tvl]
    key = (lambda x: -(x.get("tvlUsd") or 0)) if sort == "tvl" else (lambda x: -(x.get("apyPct") or 0))
    rows.sort(key=key)
    out = []
    for i, x in enumerate(rows[:limit]):
        x = {k: v for k, v in x.items() if not k.startswith("_")}
        out.append(clean({"rank": i + 1, **x}))
    if small:
        best = max(small, key=lambda x: x.get("apyPct") or 0)
        notes.append(f"{len(small)} more under ${min_tvl:,.0f} TVL left out (best: {best.get('deposit')} on {best.get('protocol')}, "
                     f"{best.get('apyPct')}% APY, ${best.get('tvlUsd') or 0:,} TVL). Lower --min-tvl to see them.")
    if shared30 and any(x.get("protocol") == "Aave V3" for x in out):
        notes.append("Aave V3's rate of 30 days ago is given once for its whole pool, not per asset, so it is left out for Aave rows.")
    notes += ["apyPct = the rate now: lending supply rate and staking rate read on-chain, vaults Morpho's rate after fees. "
              "apy30dAvgPct = the 30-day average from the token's growth (staking, vaults). apy30dAgoPct = the lending rate "
              "30 days ago (one snapshot, not an average).",
              "Lending rates rise and fall with borrowing; reward tokens are not included."]
    res = {"filters": clean({"token": token, "chain": c.chain_name(chain) if chain else None, "kind": kind, "minTvlUsd": min_tvl, "sort": sort}),
           "covered": COVERED, "options": out, "notes": notes}
    if not out:
        res["note"] = (f"No place to earn on {token} in Chord's data with these filters." if token else "Nothing matches these filters.") + \
                      f" Covered: {COVERED}. Say so plainly."
    return res


def protocols_view(category, limit):
    d = c.ok(c.api("/v1/defi/protocols", {"limit": limit, "category": category}), "protocol board")
    rows = []
    for p in d.get("protocols") or []:
        lending = p.get("category") == "Lending"
        rows.append(clean({"name": p.get("name"), "category": p.get("category"), "tvlUsd": r0(p.get("tvlUsd")),
                           "stakingApyPct": pct(p.get("apy")) if p.get("isLst") else None,
                           "bestMarketApyPct": pct(p.get("apy")) if lending and p.get("apy") is not None else None,
                           "source": p.get("source")}))
    return {"chain": "Monad", "monadTvlUsd": r0(d.get("monadTvlUsd")), "protocols": rows, "updatedAt": utc(d.get("updatedAt")),
            "notes": ["Monad only. TVL = what sits in each protocol on Monad.",
                      "bestMarketApyPct = the single best market of that lender, however small; it is not what most deposits earn. "
                      "For rates you can use, run the default view."]}


def staking_view():
    d = c.ok(c.api("/v1/defi/staking"), "staking board")
    rows = [clean({"receive": l.get("symbol"), "protocol": l.get("name"), "address": l.get("address"), "apyPct": pct(l.get("apy")),
                   "tvlUsd": r0(l.get("tvlUsd")), "tvlMon": r0(l.get("tvlMon")), "monPerToken": round(l["rate"], 6) if isinstance(l.get("rate"), (int, float)) else None,
                   "source": l.get("source"), "flags": flags_for(pct(l.get("apy")), None, l.get("tvlUsd")) or None})
            for l in sorted(d.get("lsts") or [], key=lambda l: -(l.get("apy") or 0))]
    return {"chain": "Monad", "deposit": "MON", "options": rows, "totalTvlUsd": r0(d.get("totalTvlUsd")),
            "notes": ["Liquid staking: deposit MON, receive a token whose MON value grows. monPerToken = MON one token redeems for now.",
                      "APY is measured from the token's exchange rate on-chain."]}


def plan_view(amount, risk, wallet):
    d = c.ok(c.api("/v1/defi/optimize", {"amount": amount, "risk": risk, "wallet": wallet}), "staking plan")
    return {
        "chain": "Monad", "deposit": "MON", "risk": d.get("band"), "monUsd": d.get("monUsd"),
        "allocations": [clean({"receive": a.get("symbol"), "protocol": a.get("name"), "address": a.get("address"), "sharePct": r2((a.get("pct") or 0) * 100),
                               "amountMon": r2(a.get("amountMon")), "amountUsd": r2(a.get("amountUsd")), "apyPct": pct(a.get("apy")),
                               "riskScore": a.get("riskScore")}) for a in d.get("allocations") or []],
        "blendedApyPct": pct(d.get("blendedApy")), "blendedRisk": d.get("blendedRisk"),
        "currentBlendedApyPct": pct(d.get("currentBlendedApy")),
        "moves": [clean({"from": m.get("from"), "to": m.get("to"), "amountMon": r2(m.get("amountMon")), "apyGainPct": pct(m.get("apyGain")),
                         "note": nodash(m.get("note"))}) for m in d.get("moves") or []],
        "rationale": [nodash(x) for x in d.get("rationale") or []],
        "notes": ["A suggestion from Chord's own on-chain staking data, MON only. This skill does not deposit or sign anything.",
                  nodash(d.get("disclaimer") or "")],
    }


def main(argv):
    pos, opt = c.args_of(argv)
    view = str(opt.get("view", "rank")).lower()
    if view not in VIEWS:
        c.die(f"--view must be one of {', '.join(VIEWS)}")
    if len(pos) > 1:
        c.die(USAGE)
    token = pos[0].strip() if pos else None
    try:
        limit = int(opt.get("limit", 10))
    except ValueError:
        c.die("--limit must be a whole number")
    if not 1 <= limit <= 100:
        c.die("--limit must be between 1 and 100")

    if view == "protocols":
        res = protocols_view(opt.get("category"), limit)
    elif view == "staking":
        res = staking_view()
    elif view == "plan":
        if token and token.upper() not in ("MON", "WMON"):
            c.die("The plan covers MON staking only. For other tokens run the default view to rank where they earn.")
        try:
            amount = float(opt["amount"]) if opt.get("amount") else None
        except ValueError:
            c.die("--amount must be a number of MON")
        if amount is not None and amount <= 0:
            c.die("--amount must be greater than zero")
        wallet = c.wallet(opt["wallet"]) if opt.get("wallet") else None
        if amount is None and wallet is None:
            c.die("--view plan needs --amount (MON to place) or --wallet (to rebalance its staked MON)")
        risk = str(opt.get("risk", "med")).lower()
        if risk not in ("low", "med", "high"):
            c.die("--risk must be low, med or high")
        res = plan_view(amount, risk, wallet)
    else:
        kind = str(opt.get("kind", "all")).lower()
        if kind not in KINDS:
            c.die(f"--kind must be one of {', '.join(KINDS)}")
        chain = c.chain_id(opt["chain"], allow_solana=True) if opt.get("chain") else None
        if chain == "solana":
            c.die(f"Chord has no yield data for Solana. Covered: {COVERED}.")
        try:
            min_tvl = float(opt.get("min-tvl", 100_000))
        except ValueError:
            c.die("--min-tvl must be a number of dollars")
        if min_tvl < 0:
            c.die("--min-tvl cannot be negative")
        sort = str(opt.get("sort", "apy")).lower()
        if sort not in ("apy", "tvl"):
            c.die("--sort must be apy or tvl")
        res = rank_view(token, chain, kind, int(min_tvl) if min_tvl.is_integer() else min_tvl, sort, limit)
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
