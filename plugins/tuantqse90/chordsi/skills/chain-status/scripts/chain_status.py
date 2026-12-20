#!/usr/bin/env python3
"""Chain Status (ChordSI): is each chain's data fresh right now? Quotes, the trade tape and (for one chain) the rollups behind
boards and charts, each fresh / lagging / down with the lag, plus uptime and incidents from Chord's status probe.

usage: chain_status.py [CHAIN] [--days N] [--limit N]
  CHAIN    monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum or solana. Leave out for every chain.
           With a chain: also its own status route (rollups, history kept, Solana slot lag) and every feature it serves.
  --days   incidents that ended in the last N days, 1 to 90 (default 1 for every chain, 7 for one chain)
  --limit  incidents listed, newest first (default 10, max 100)
Every route this skill calls is free on a ChordSI key.
"""
import calendar
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chord_api as c  # noqa: E402

c.SKILL = "chain-status"
USAGE = "usage: chain_status.py [CHAIN] [--days N] [--limit N]   (CHAIN: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum, solana)"
ROLLUP_FRESH_S = 1800  # the API marks rollup answers stale past this (STALE_AFTER_SEC); passes run every 10 minutes
PROBE_STALE_S = 180  # the status page calls every component unknown when its probe is older than this
RANK = {"down": 3, "lagging": 2, "fresh": 1}
PROBE = {"operational": "fresh", "degraded": "lagging", "down": "down"}
FEATURES = {
    "quote": "quotes", "swap": "swaps", "search": "token search", "tokens": "token board", "token": "token stats",
    "trades": "trade tape", "candles": "candles", "overview": "chain overview", "wallet": "wallet PnL",
    "walletTrades": "wallet trades", "smartMoney": "smart money", "holders": "holders", "lpPools": "LP pools",
    "lpPositions": "LP positions",
}
RULES = ("quotes: fresh = the chain's routing engine is synced and the probe's test quote passed; lagging = engine starting or "
         "stale (prices may trail the chain); down = engine down or the test quote failed. Solana has no "
         "engine here: its state is the last test quote, sent every few minutes, and testQuotes counts tests, not minutes. "
         "tradeTape: newestTradeAgeSec = age of the newest trade Chord indexed; fresh = within freshWithinSec, lagging = up to 4 times that, down = beyond. On a quiet "
         "chain an old newest trade can mean no trades rather than lag. rollups (one chain): fresh = last pass within 1800 s, "
         "lagging = up to 7200 s, down = beyond. Uptime counts degraded minutes as up; only down minutes count against it.")


def iso(t):
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t / 1000 if t > 1e11 else t))


def day_of(sec):
    return time.strftime("%Y-%m-%d", time.gmtime(sec)) if isinstance(sec, (int, float)) and sec > 0 else None


def soft(path):
    """GET a free route without stopping on its error: when a status route fails, that is itself the finding.
    (chord_api.api exits on a 5xx; this local helper returns (status, body) instead.) A 402 still goes through the helper."""
    headers = {"Accept": "application/json", "User-Agent": c.UA, "X-Chord-Skill": c.SKILL}
    if c.KEY:
        headers["X-API-Key"] = c.KEY
    try:
        with urllib.request.urlopen(urllib.request.Request(c.BASE + path, headers=headers), timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        if e.code == 402:
            c.api(path)  # prints the payment message and exits 4
        try:
            body = json.loads(e.read().decode(errors="replace"))
        except ValueError:
            body = None
        return e.code, body if isinstance(body, dict) else {}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        return None, {"error": "NETWORK", "message": str(e)[:200]}


def worst(*states):
    known = [s for s in states if s in RANK]
    return max(known, key=RANK.get) if known else "unknown"


def engine_state(engine):
    return "fresh" if engine == "ok" else "lagging" if engine in ("starting", "stale") else "down"


def age_state(age, limit, factor=4):
    if not isinstance(age, (int, float)):
        return "unknown"
    return "fresh" if age <= limit else "lagging" if age <= limit * factor else "down"


def uptime(comp, windows):
    if not comp:
        return None
    up, sampled = comp.get("uptime") or {}, comp.get("sampledMin") or {}
    full = {"h24": 1440, "d7": 10080, "d30": 43200, "d90": 129600}
    out = {}
    for w in windows:
        v = up.get(w)
        # the status page shows a window's number only once 90% of its minutes were sampled
        out[w] = v if v is None or (sampled.get(w) or 0) >= full[w] * 0.9 else f"{v} (only {round((sampled.get(w) or 0) / 1440, 1)} days sampled)"
    return out


def minutes(comp):
    """Down and degraded minutes today (UTC) and over the last 7 UTC days: uptime alone hides degraded time."""
    days = (comp or {}).get("days") or []
    if not days:
        return None
    week = days[-7:]
    return {"todayDown": days[-1].get("downMin"), "todayDegraded": days[-1].get("degMin"),
            "last7dDown": sum(x.get("downMin") or 0 for x in week), "last7dDegraded": sum(x.get("degMin") or 0 for x in week)}


def checks(comp, windows):
    """A quote tested every few minutes: how many tests ran in each window and the share that passed. Not an uptime."""
    up, ran = comp.get("uptime") or {}, comp.get("sampledMin") or {}
    return {w: {"ran": ran.get(w) or 0, "passedPct": up.get(w)} for w in windows}


def chain_row(h, comps, caps, probe_ok, windows, full_features):
    key = h.get("key")
    q, data = h.get("quotes"), h.get("data")
    qc, dc = comps.get(f"quotes:{key}"), comps.get(f"data:{key}")
    probe_q = PROBE.get((qc or {}).get("status")) if probe_ok else None
    probe_d = PROBE.get((dc or {}).get("status")) if probe_ok else None
    row = {"chain": h.get("name"), "key": key, "id": h.get("id")}
    if q:
        row["quotes"] = {
            "state": worst(engine_state(q.get("engine")), probe_q), "engine": q.get("engine"), "lastSyncBlock": q.get("lastSyncBlock"),
            "probe": (qc or {}).get("status") if probe_ok else "unknown", "probeNote": (qc or {}).get("note"),
            "testQuoteMs": (qc or {}).get("ms"), "uptimePct": uptime(qc, windows), "badMinutes": minutes(qc),
        }
    elif qc:
        # Solana: no engine of Chord's to ask, so the probe's own test quote is the whole measurement, every few minutes
        row["quotes"] = {
            "state": probe_q or "unknown", "probe": qc.get("status") if probe_ok else "unknown", "probeNote": qc.get("note"),
            "testQuoteMs": qc.get("ms"), "testQuoteEveryMin": qc.get("everyMin"), "testQuotes": checks(qc, windows),
        }
    else:
        row["quotes"] = {"state": "not measured", "note": "no routing engine and no test quote in the health check for this chain"}
    if data:
        row["tradeTape"] = {
            "state": worst(age_state(data.get("ageSec"), data.get("maxAgeSec") or 900), probe_d),
            "newestTradeAgeSec": data.get("ageSec"), "freshWithinSec": data.get("maxAgeSec"),
            "probe": (dc or {}).get("status") if probe_ok else "unknown", "probeNote": (dc or {}).get("note"),
            "uptimePct": uptime(dc, windows), "badMinutes": minutes(dc),
        }
    else:
        row["tradeTape"] = {"state": "not served", "note": "Chord does not index this chain's trades"}
    cap = (caps or {}).get(key)
    if cap is not None:
        served = [FEATURES.get(k, k) for k, v in cap.items() if v]
        missing = [FEATURES.get(k, k) for k, v in cap.items() if not v]
        if full_features:
            row["features"] = {"served": served, "notServed": missing}
        else:
            row["notServed"] = missing
    return row


def incidents(status, keys, days, limit):
    if not status:
        return [], []
    since = time.time() - days * 86400
    rows_open, rows_done = [], []
    for i in status.get("incidents") or []:
        cid = str(i.get("id") or "")
        group, _, key = cid.partition(":")
        if keys is not None and key not in keys and cid != "api":
            continue
        r = {"chain": i.get("name"), "feature": {"quotes": "quotes", "data": "tradeTape"}.get(group, group),
             "startUtc": i.get("start"), "endUtc": i.get("end"), "minutes": i.get("minutes"), "worst": i.get("worst"), "note": i.get("note")}
        if not i.get("end"):
            rows_open.append(r)
            continue
        try:
            end = calendar.timegm(time.strptime(i["end"][:19], "%Y-%m-%dT%H:%M:%S"))
        except (ValueError, TypeError):
            continue
        if end >= since:
            rows_done.append(r)
    return rows_open, rows_done[:limit]


def deep(cid):
    """The chain's own status route: rollups behind boards / overview / candles, history kept, and its lane details."""
    if cid == 143:
        return {"note": "Monad has no status route of its own; quotes and the trade tape above are what Chord measures for it."}
    path = ("/v1/chains/solana/status" if cid == "solana" else "/v1/rh/status" if cid == 4663 else "/v1/arc/status" if cid == 5042
            else f"/v1/chains/{c.CHAINS[cid]['key']}/status")
    code, d = soft(path)
    if code != 200 or not isinstance(d, dict):
        return {"route": path, "state": "down" if code in (None, 500, 502, 503, 504) else "unknown", "httpStatus": code,
                "error": (d or {}).get("error"), "message": (d or {}).get("message")}
    if cid == "solana":
        gate = d.get("gate") or {}
        return {
            "route": path, "ingestOk": d.get("ok"), "lagSlots": d.get("lagSlots"), "lastBlockAgeSec": d.get("blockAgeS"),
            "tapeState": age_state(d.get("blockAgeS"), 120), "slotsPerMin": d.get("slotsPerMin"), "swapsPerMin": d.get("swapsPerMin"),
            "publicGate": {"pass": gate.get("pass"), "missingHours24h": gate.get("missing24h"), "reasons": gate.get("reasons")},
            "indexedSinceUtc": iso(d.get("startedAt")), "venues": d.get("venues"), "notCovered": d.get("notCovered"),
        }
    out = {
        "route": path,
        "rollups": {"state": "not ready" if d.get("recentAt") is None else age_state(d.get("staleSec"), ROLLUP_FRESH_S),
                    "lastPassUtc": iso(d.get("recentAt")), "ageSec": d.get("staleSec"),
                    "feeds": "chain overview, token board, venue share and hourly figures"},
        "enabled": d.get("enabled"), "backfillComplete": d.get("backfillComplete"),
        "hourlyHistoryFromUtc": day_of(d.get("floorHour")),
    }
    if d.get("retentionCutoffDay"):
        out["rawTradesKeptFromUtc"] = day_of(d.get("retentionCutoffDay"))
    floor = d.get("ingestFloor") or {}
    if floor.get("minTradeUsd"):
        out["minTradeUsd"] = floor.get("minTradeUsd")
        out["minTradeNote"] = "trades under this many dollars are not indexed on this chain"
    if "public" in d:
        out["public"] = d.get("public")
    if isinstance(d.get("index"), dict):
        ix = d["index"]
        out["poolIndex"] = {"pools": ix.get("pools"), "v4Pools": ix.get("v4Pools"), "cursorBlock": ix.get("cursor"), "fromGenesis": ix.get("genesis")}
    if isinstance(d.get("holders"), dict):
        hd = d["holders"]
        out["holders"] = {"enabled": hd.get("enabled"), "tokensTracked": hd.get("tracked"), "tokensComplete": hd.get("complete"),
                          "cursorBlock": hd.get("forwardCursor"), "backfilling": hd.get("backfilling")}
    return out


def main(argv):
    pos, opt = c.args_of(argv)
    if len(pos) > 1:
        c.die(USAGE)
    one = c.chain_id(pos[0], allow_solana=True) if pos else None
    key = None if one is None else ("solana" if one == "solana" else c.CHAINS[one]["key"])
    try:
        days = int(opt.get("days", 7 if one is not None else 1))
        limit = int(opt.get("limit", 10))
    except ValueError:
        c.die("--days and --limit must be whole numbers")
    if not 1 <= days <= 90 or not 1 <= limit <= 100:
        c.die("--days must be 1 to 90 and --limit 1 to 100")

    health = c.ok(c.api("/v1/health/chains"), "chain health")
    s_code, status = soft("/v1/status")
    if s_code != 200 or not isinstance(status, dict) or "components" not in status:
        status = None
    k_code, chains = soft("/v1/chains")
    caps = {x.get("key"): x.get("capabilities") or {} for x in (chains or {}).get("chains") or []} if k_code == 200 else None

    probe_age = (status or {}).get("lastProbeAgeSec")
    probe_ok = status is not None and isinstance(probe_age, (int, float)) and probe_age <= PROBE_STALE_S
    comps = {x.get("id"): x for x in (status or {}).get("components") or []}
    rows = [h for h in health.get("chains") or [] if key is None or h.get("key") == key]
    if key is not None and not rows:
        c.die(f"{c.chain_name(one)} is not in Chord's health check right now: its data is not served to this caller.", 2)

    windows = ("h24", "d7", "d30", "d90") if key else ("h24", "d30")
    out_rows = [chain_row(h, comps, caps, probe_ok, windows, key is not None) for h in rows]
    open_inc, recent = incidents(status, None if key is None else {key}, days, limit)
    api = comps.get("api")
    res = {
        "asOf": health.get("at"),
        "api": {"status": api.get("status") if api and probe_ok else "unknown", "uptimePct": uptime(api, windows)} if status else None,
        "probe": {"from": (status or {}).get("probe", {}).get("from"), "lastProbeAgeSec": probe_age, "current": probe_ok,
                  "overall": (status or {}).get("overall"), "trackedSince": (status or {}).get("since")} if status else
                 {"current": False, "note": f"the status probe (/v1/status) did not answer (HTTP {s_code}); quotes and tape above come from /v1/health/chains alone"},
    }
    if key is None:
        verdict = {"fresh": [], "lagging": [], "down": [], "unknown": []}
        for r in out_rows:
            st = worst(r["quotes"].get("state"), r["tradeTape"].get("state"))
            verdict.setdefault(st, []).append(r["chain"])
        res["summary"] = {k: v for k, v in verdict.items() if v}
    res["chains"] = out_rows
    if key is not None:
        res["chains"][0]["detail"] = deep(one)
    res["openIncidents"] = open_inc
    res["recentIncidents"] = {"days": days, "rows": recent}
    if caps is None:
        res["featuresNote"] = f"the chain directory (/v1/chains) did not answer (HTTP {k_code}); features are not listed"
    res["rules"] = RULES
    c.out(res)


if __name__ == "__main__":
    main(sys.argv[1:])
