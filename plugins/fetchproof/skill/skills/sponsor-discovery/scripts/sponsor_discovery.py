#!/usr/bin/env python3
"""sponsor-discovery: which brands most likely paid to sponsor YouTube videos.

Sponsors are inferred from public evidence (the paid-promotion flag, the video
description and the transcript), not read from an official YouTube field.

Standard library only. Needs FETCHPROOF_API_KEY. Data from https://api.fetchproof.com.

    python3 sponsor_discovery.py @mkbhd --last 15            # scan a channel's newest videos
    python3 sponsor_discovery.py https://www.youtube.com/watch?v=VIDEO_ID
    python3 sponsor_discovery.py "home espresso" --search    # who is buying attention in a niche
    python3 sponsor_discovery.py @mkbhd --last 15 --plan     # calls + worst-case credits, spends nothing
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.0"
API_BASE = "https://api.fetchproof.com"
USER_AGENT = "fetchproof-skill/%s (sponsor-discovery)" % VERSION
ENV_KEY = "FETCHPROOF_API_KEY"

UTM = {"utm_source": "fetchproof-skill", "utm_medium": "skill"}


def site_url(path, content):
    q = dict(UTM)
    q["utm_content"] = content
    return "https://fetchproof.com%s?%s" % (path, urllib.parse.urlencode(q))


LOWCREDIT_URL = site_url("/pricing", "lowcredit")
RESULT_URL = site_url("/", "result")
TOOL_URL = site_url("/tools/sponsor-discovery", "result")
SIGNUP_URL = "https://app.fetchproof.com/?" + urllib.parse.urlencode(dict(UTM, utm_content="result"))

INFERRED_LINE = ("Sponsors are inferred from public evidence (paid-promotion flag, description, transcript), "
                 "not official YouTube data.")

DEFAULT_MAX_CREDITS = 8
ABSOLUTE_MAX_CREDITS = 40   # --max-credits is clamped to this, whatever is passed
DEFAULT_LAST = 15
MAX_LAST = 30
DEFAULT_TOP = 5
LOW_CREDIT_RUNS = 5         # nudge when the known balance covers fewer than this many runs
EVIDENCE_CHARS = 140

R_CHANNEL_VIDEOS = "/v1/youtube/channel-videos"
R_SEARCH = "/v1/youtube/search"
R_SPONSORS = "/v1/youtube/video/sponsors"
COST = {R_CHANNEL_VIDEOS: 1, R_SEARCH: 1, R_SPONSORS: 1}   # x-credit-cost default in /openapi.json

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
CONFIDENCE_RANK = {"high": 3, "medium": 2, "low": 1}
COMPANY_SUFFIXES = {"inc", "llc", "ltd", "co", "corp", "company", "gmbh", "plc"}


class SponsorError(Exception):
    pass


class BadInput(SponsorError):
    pass


class BadKey(SponsorError):
    pass


class OutOfCredits(SponsorError):
    pass


# ---------------------------------------------------------------- input parsing

def parse_target(raw):
    """Return ('video', url) or ('channel', {'handle'|'channelId': ...})."""
    s = (raw or "").strip()
    if not s:
        raise BadInput("Give a channel @handle, a YouTube video URL, or a search phrase with --search.")
    if VIDEO_ID.match(s):
        return "video", "https://www.youtube.com/watch?v=" + s
    if s.startswith("@"):
        return "channel", {"handle": s.lstrip("@")}
    if not re.match(r"^https?://", s):
        s = "https://" + s
    u = urllib.parse.urlsplit(s)
    host = u.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    elif host.startswith("m."):
        host = host[2:]
    path = u.path.rstrip("/")
    q = urllib.parse.parse_qs(u.query)
    if host == "youtu.be" and path:
        return "video", "https://www.youtube.com/watch?v=" + path.lstrip("/")
    if host.endswith("youtube.com"):
        if path == "/watch" and q.get("v"):
            return "video", "https://www.youtube.com/watch?v=" + q["v"][0]
        m = re.match(r"^/(shorts|live|embed)/([A-Za-z0-9_-]{11})", path)
        if m:
            return "video", "https://www.youtube.com/watch?v=" + m.group(2)
        m = re.match(r"^/@([^/]+)", path)
        if m:
            return "channel", {"handle": urllib.parse.unquote(m.group(1))}
        m = re.match(r"^/channel/(UC[A-Za-z0-9_-]+)", path)
        if m:
            return "channel", {"channelId": m.group(1)}
    raise BadInput("Not a YouTube video or channel: %s. For a niche, add --search." % raw)


# ---------------------------------------------------------------- transport

def http_transport(api_key, timeout=90.0):
    def call(route, params):
        qs = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
        req = urllib.request.Request("%s%s?%s" % (API_BASE, route, qs), headers={
            "x-api-key": api_key, "accept": "application/json", "user-agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status, raw = resp.status, resp.read()
        except urllib.error.HTTPError as e:
            status, raw = e.code, (e.read() or b"{}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return 599, {"success": False, "error": "network_%s" % type(e).__name__}
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            body = {"success": False, "error": "non_json_response"}
        return status, body if isinstance(body, dict) else {"data": body}
    return call


def recording_transport(inner, path):
    """Append each call as one JSON line: route, params, status, body. Headers (and so the key) are never written."""
    def call(route, params):
        status, body = inner(route, params)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"route": route, "params": params, "status": status, "body": body}) + "\n")
        return status, body
    return call


def replay_transport(path):
    """Serve calls from a --save-raw file, in order per route+params. Unknown calls get a network error (free)."""
    table = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                table.setdefault(json.dumps([r["route"], r["params"]], sort_keys=True), []).append((r["status"], r["body"]))

    def call(route, params):
        q = table.get(json.dumps([route, params], sort_keys=True))
        if not q:
            return 599, {"success": False, "error": "not_in_replay"}
        return q.pop(0) if len(q) > 1 else q[0]
    return call


# ---------------------------------------------------------------- ledger + client

def _int(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    return None


class Client:
    """Every call goes through here: budget check, one retry on rate limit, credit bookkeeping."""

    def __init__(self, transport, max_credits, sleep=time.sleep):
        self.transport = transport
        self.max_credits = max_credits
        self.sleep = sleep
        self.charged = 0
        self.comped = 0
        self.remaining = None
        self.owner_mode = False
        self.calls = 0

    def can_afford(self, route):
        return self.charged + COST.get(route, 1) <= self.max_credits

    def get(self, route, params):
        """Return (status, body). Raises BadKey on 401 and OutOfCredits on 402; the caller decides what that means."""
        status, body = 0, {}
        for attempt in range(2):  # one retry on rate limit / transient network only
            status, body = self.transport(route, params)
            if status in (429, 503, 599) and attempt == 0:
                self.sleep(2.0)
                continue
            break
        self.calls += 1
        if not isinstance(body, dict):
            body = {"success": False, "error": "non_json_response"}
        c, cc, r = _int(body.get("credits_charged")), _int(body.get("credits_comped")), _int(body.get("credits_remaining"))
        self.charged += c or 0
        self.comped += cc or 0
        if body.get("billing_mode") == "owner":
            self.owner_mode = True
        if r is not None:
            self.remaining = r if self.remaining is None else min(self.remaining, r)
        if status == 401:
            raise BadKey()
        if status == 402:
            raise OutOfCredits()
        return status, body


def error_text(status, body):
    err = body.get("error") if isinstance(body, dict) else None
    if isinstance(err, dict):
        err = err.get("code") or err.get("message")
    msg = err or (body.get("message") if isinstance(body, dict) else None) or "HTTP %s" % status
    if status in (0, 599):
        return "network error"
    if status == 429:
        return "rate limited"
    if status == 404:
        return "not found"
    return str(msg)[:80]


# ---------------------------------------------------------------- normalising

def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def trunc(text, n):
    text = clean(text)
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def domain_of(website):
    w = clean(website).lower()
    if not w:
        return ""
    if not re.match(r"^[a-z]+://", w):
        w = "https://" + w
    host = urllib.parse.urlsplit(w).netloc
    host = host.split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def norm_name(name):
    words = re.sub(r"[^a-z0-9 ]+", "", clean(name).lower().replace("&", " and ")).split()
    while len(words) > 1 and words[-1] in COMPANY_SUFFIXES:
        words.pop()
    return "".join(words)


def parse_sponsor_response(body):
    """200 body from /v1/youtube/video/sponsors -> normalised record, or None when it isn't the expected shape."""
    if body.get("success") is False:
        return None
    video = body.get("video")
    sponsors = body.get("suspectedSponsors")
    if not isinstance(video, dict) or not isinstance(sponsors, list):
        return None
    det = body.get("sponsorDetection") if isinstance(body.get("sponsorDetection"), dict) else {}
    ch = video.get("channel") if isinstance(video.get("channel"), dict) else {}
    out = []
    for s in sponsors:
        if not isinstance(s, dict) or not clean(s.get("name")):
            continue
        ev = []
        for e in s.get("evidence") or []:
            if isinstance(e, dict) and clean(e.get("text")):
                ev.append({"source": clean(e.get("source")) or "evidence", "text": clean(e.get("text"))})
        out.append({"name": clean(s.get("name")), "website": clean(s.get("website")),
                    "confidence": clean(s.get("confidence")).lower(), "evidence": ev})
    return {
        "url": video.get("url") or "",
        "title": clean(video.get("title")),
        "channel": clean(ch.get("handle") or ch.get("title")),
        "paid_promotion": bool(video.get("isPaidPromotion")),
        "status": clean(det.get("status")),
        "transcript_available": det.get("transcriptAvailable") if isinstance(det.get("transcriptAvailable"), bool) else None,
        "note": clean(det.get("note")),
        "sponsors": out,
    }


def aggregate(records):
    """Group sponsors across videos by website domain or normalised name. Ranked by videos, then confidence."""
    groups = []
    by_domain, by_name = {}, {}
    for rec in records:
        for s in rec["sponsors"]:
            dom, nn = domain_of(s["website"]), norm_name(s["name"])
            g = by_domain.get(dom) if dom else None
            g = g or by_name.get(nn)
            if g is None:
                g = {"name": s["name"], "domains": [], "websites": [], "videos": [], "confidence": "",
                     "evidence": [], "names": []}
                groups.append(g)
            if dom:
                by_domain[dom] = g
                if dom not in g["domains"]:
                    g["domains"].append(dom)
                    g["websites"].append(s["website"])
            by_name[nn] = g
            if s["name"] not in g["names"]:
                g["names"].append(s["name"])
            if not any(v["url"] == rec["url"] for v in g["videos"]):
                g["videos"].append({"url": rec["url"], "title": rec["title"]})
            if CONFIDENCE_RANK.get(s["confidence"], 0) > CONFIDENCE_RANK.get(g["confidence"], 0) or not g["confidence"]:
                g["confidence"] = s["confidence"]
            for e in s["evidence"]:
                g["evidence"].append(dict(e, url=rec["url"]))
    groups.sort(key=lambda g: (-len(g["videos"]), -CONFIDENCE_RANK.get(g["confidence"], 0), g["name"].lower()))
    return groups


# ---------------------------------------------------------------- the three modes

class Run:
    def __init__(self, mode, label):
        self.mode, self.label = mode, label
        self.records = []      # normalised sponsor results
        self.listed = []       # [{url,title}] for channel/search lists
        self.gaps = []
        self.planned_videos = 0
        self.stopped = False   # out of credits mid-run


def list_channel(client, target, last):
    params = dict(target, sort="latest")
    status, body = client.get(R_CHANNEL_VIDEOS, params)
    if status != 200 or body.get("success") is False:
        raise SponsorError("Could not list the channel's videos: %s" % error_text(status, body))
    vids = [{"url": v["url"], "title": clean(v.get("title"))}
            for v in (body.get("videos") or []) if isinstance(v, dict) and v.get("url")]
    return vids[:last]


def list_search(client, query, period, top):
    status, body = client.get(R_SEARCH, {"query": query, "uploadDate": period, "sortBy": "popular", "type": "videos"})
    if status != 200 or body.get("success") is False:
        raise SponsorError("Search failed: %s" % error_text(status, body))
    vids = [{"url": v["url"], "title": clean(v.get("title")), "channel": clean((v.get("channel") or {}).get("handle"))}
            for v in (body.get("videos") or []) if isinstance(v, dict) and v.get("url")]
    return vids[:top]


def scan_videos(client, run, videos):
    for i, v in enumerate(videos):
        if not client.can_afford(R_SPONSORS):
            left = len(videos) - i
            run.gaps.append("%d video%s not scanned (credit cap %d reached; raise --max-credits)"
                            % (left, "" if left == 1 else "s", client.max_credits))
            return
        try:
            status, body = client.get(R_SPONSORS, {"url": v["url"]})
        except OutOfCredits:
            left = len(videos) - i
            run.gaps.append("out of credits after %d video%s, %d not scanned; top up at %s"
                            % (i, "" if i == 1 else "s", left, LOWCREDIT_URL))
            run.stopped = True
            return
        if status != 200:
            run.gaps.append("%s: %s" % (v["url"], error_text(status, body)))
            continue
        rec = parse_sponsor_response(body)
        if rec is None:
            run.gaps.append("%s: unexpected response" % v["url"])
            continue
        rec["url"] = rec["url"] or v["url"]
        rec["title"] = rec["title"] or v.get("title", "")
        run.records.append(rec)


def run_channel(client, target, label, last):
    run = Run("channel", label)
    run.listed = list_channel(client, target, last)
    if not run.listed:
        raise SponsorError("That channel has no public videos.")
    scan_videos(client, run, run.listed)
    return run


def run_video(client, url):
    run = Run("video", url)
    run.listed = [{"url": url, "title": ""}]
    scan_videos(client, run, run.listed)
    return run


def run_search(client, query, period, top):
    run = Run("search", query)
    run.listed = list_search(client, query, period, top)
    if not run.listed:
        return run
    scan_videos(client, run, run.listed)
    return run


# ---------------------------------------------------------------- rendering

def md(text):
    return clean(text).replace("|", "/")


def link(title, url, n=60):
    return "[%s](%s)" % (md(trunc(title, n)) or url, url)


def credits_line(client, elapsed=None):
    parts = ["Credits: charged %d" % client.charged,
             "%d remaining" % client.remaining if client.remaining is not None else "owner key, comped",
             "%d call%s" % (client.calls, "" if client.calls == 1 else "s")]
    if elapsed is not None:
        parts.append("%.0fs" % elapsed)
    return " · ".join(parts)


def closing_line(client, per_run):
    """At most one nudge per run: low credit, otherwise the result line."""
    r = client.remaining
    if r is not None and per_run > 0 and r < LOW_CREDIT_RUNS * per_run:
        runs = r // per_run
        runs_s = "less than 1 more run" if runs < 1 else "about %d more run%s" % (runs, "" if runs == 1 else "s")
        return "%d credit%s left, %s. Top up, credits never expire: %s" % (r, "" if r == 1 else "s", runs_s, LOWCREDIT_URL)
    return "Data from Fetchproof: %s" % RESULT_URL


def sponsor_table(groups, rows=15):
    out = ["| # | Sponsor | Videos | Confidence | Example videos |", "|---:|---|---:|---|---|"]
    for i, g in enumerate(groups[:rows], 1):
        site = domain_of(g["websites"][0]) if g["websites"] else ""
        name = md(g["name"]) + (" (%s)" % site if site else "")
        ex = ", ".join(link(v["title"], v["url"], 36) for v in g["videos"][:2])
        out.append("| %d | %s | %d | %s | %s |" % (i, name, len(g["videos"]), g["confidence"] or "?", ex))
    if len(groups) > rows:
        out.append("\n%d more sponsor%s not shown (use --json for all)." % (len(groups) - rows, "" if len(groups) - rows == 1 else "s"))
    return out


def evidence_lines(groups, per_group=2):
    out = []
    for g in groups[:10]:
        out.append("**%s**" % md(g["name"]))
        seen = set()
        n = 0
        for e in g["evidence"]:
            key = (e["source"], e["text"][:60])
            if key in seen:
                continue
            seen.add(key)
            out.append("- %s: %s" % (e["source"], trunc(e["text"], EVIDENCE_CHARS)))
            n += 1
            if n >= per_group:
                break
        if n == 0:
            out.append("- (no evidence text returned)")
    return out


def coverage_lines(run):
    recs = run.records
    if not recs:
        return []
    with_s = sum(1 for r in recs if r["sponsors"])
    flagged = sum(1 for r in recs if r["paid_promotion"])
    no_tr = sum(1 for r in recs if r["transcript_available"] is False)
    line = "%d of %d video%s showed sponsor evidence; %d carried the paid-promotion flag." % (
        with_s, len(recs), "" if len(recs) == 1 else "s", flagged)
    out = [line]
    if no_tr:
        out.append("%d video%s had no transcript, so only the flag and description were checked there." % (
            no_tr, "" if no_tr == 1 else "s"))
    return out


def render_video(run, client, elapsed):
    L = []
    rec = run.records[0] if run.records else None
    if rec is None:
        L.append("# Sponsors: %s" % run.label)
        L.append("")
        L.append("No result for this video.")
    else:
        L.append("# Sponsors: %s" % (md(rec["title"]) or run.label))
        L.append("%s · %s" % (rec["channel"] or "unknown channel", rec["url"]))
        L.append("")
        L.append("Paid-promotion flag: %s" % ("YES" if rec["paid_promotion"] else "no"))
        if rec["sponsors"]:
            L.append("")
            L.extend(sponsor_table(aggregate([rec])))
            L.append("")
            L.append("## Evidence")
            L.extend(evidence_lines(aggregate([rec]), per_group=4))
        else:
            L.append("")
            L.append("No sponsor evidence found for this video (still 1 credit).")
        if rec["note"]:
            L.append("")
            L.append("Detection: %s%s" % (rec["status"] + ". " if rec["status"] else "", rec["note"]))
    L.append("")
    L.append(INFERRED_LINE)
    return L


def render(run, client, elapsed, per_run):
    L = []
    if run.mode == "video":
        L.extend(render_video(run, client, elapsed))
    else:
        n = len(run.records)
        if run.mode == "channel":
            L.append("# Sponsors of %s · newest %d video%s scanned" % (run.label, n, "" if n == 1 else "s"))
        else:
            L.append("# Sponsors in the niche: \"%s\" · top %d popular video%s this month scanned" % (
                run.label, n, "" if n == 1 else "s"))
        L.append("")
        L.append(INFERRED_LINE)
        L.append("")
        groups = aggregate(run.records)
        if not run.records:
            L.append("No videos were scanned.")
        else:
            L.extend(coverage_lines(run))
            L.append("")
            if groups:
                L.append("## Sponsors, ranked by number of videos")
                L.extend(sponsor_table(groups))
                L.append("")
                L.append("## Evidence")
                L.extend(evidence_lines(groups))
            else:
                L.append("No sponsor evidence found in these videos.")
        if run.mode == "search" and not run.listed:
            L.append("No videos came back for that search. Try a broader phrase.")
    L.append("")
    if run.gaps:
        L.append("Gaps: " + "; ".join(dict.fromkeys(run.gaps)))
    L.append(credits_line(client, elapsed))
    L.append(closing_line(client, per_run))
    return "\n".join(L)


def to_json(run, client):
    groups = aggregate(run.records)
    return {
        "mode": run.mode,
        "target": run.label,
        "note": INFERRED_LINE,
        "videos": [{k: r[k] for k in ("url", "title", "channel", "paid_promotion", "status",
                                      "transcript_available", "note", "sponsors")} for r in run.records],
        "sponsors": [{"name": g["name"], "websites": g["websites"], "videos": g["videos"],
                      "confidence": g["confidence"], "evidence": g["evidence"]} for g in groups],
        "gaps": list(dict.fromkeys(run.gaps)),
        "credits": {"charged": client.charged, "comped": client.comped, "remaining": client.remaining,
                    "calls": client.calls},
    }


# ---------------------------------------------------------------- plan

def plan_text(mode, label, last, top, period, max_credits):
    cap = max_credits
    if mode == "channel":
        want = 1 + last
        scan = max(0, min(last, cap - 1))
        lines = ["%s channel scan: up to %d credits (1 x %s + %d x %s). Cap: %d." % (label, want, R_CHANNEL_VIDEOS, last, R_SPONSORS, cap)]
        if scan < last:
            lines.append("At this cap the run scans the newest %d of %d videos; use --max-credits %d to scan all %d." % (
                scan, last, want, last))
        lines.append("Typical run: about 3 to 10 credits, capped by --max-credits. No credits spent for --plan.")
    elif mode == "video":
        lines = ["%s single video: 1 credit (1 x %s). Cap: %d." % (label, R_SPONSORS, cap)]
    else:
        want = 1 + top
        lines = ["\"%s\" niche search (%s): up to %d credits (1 x %s + %d x %s). Cap: %d." % (
            label, period, want, R_SEARCH, top, R_SPONSORS, cap)]
        if want > cap:
            lines.append("At this cap the run scans the top %d of %d videos; use --max-credits %d to scan all %d." % (
                max(0, cap - 1), top, want, top))
    return "\n".join(lines)


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="sponsor-discovery", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", nargs="+", help="channel @handle or URL, a video URL, or a search phrase with --search")
    ap.add_argument("--search", action="store_true", help="treat the target as a niche search phrase")
    ap.add_argument("--last", type=int, default=DEFAULT_LAST,
                    help="channel scan: newest videos to check (default %d, max %d)" % (DEFAULT_LAST, MAX_LAST))
    ap.add_argument("--top", type=int, default=DEFAULT_TOP, help="niche search: popular videos to check (default %d)" % DEFAULT_TOP)
    ap.add_argument("--period", choices=["today", "this_week", "this_month", "this_year"], default="this_month",
                    help="niche search: upload window (default this_month)")
    ap.add_argument("--max-credits", type=int, default=DEFAULT_MAX_CREDITS,
                    help="hard cap per run (default %d, ceiling %d)" % (DEFAULT_MAX_CREDITS, ABSOLUTE_MAX_CREDITS))
    ap.add_argument("--json", action="store_true", help="print normalised JSON instead of markdown")
    ap.add_argument("--plan", action="store_true", help="show the calls and worst-case credits, make no calls")
    ap.add_argument("--save-raw", metavar="FILE", help="append every call (route, params, status, body; never the key) to a JSONL file")
    ap.add_argument("--replay", metavar="FILE", help="re-render from a --save-raw file; no calls, no credits")
    a = ap.parse_args(argv)

    raw = " ".join(a.target)
    max_credits = max(1, min(a.max_credits, ABSOLUTE_MAX_CREDITS))
    if a.max_credits > ABSOLUTE_MAX_CREDITS:
        print("--max-credits is capped at %d per run." % ABSOLUTE_MAX_CREDITS, file=sys.stderr)
    last = max(1, min(a.last, MAX_LAST))
    top = max(1, min(a.top, MAX_LAST))

    try:
        if a.search:
            mode, target, label = "search", clean(raw), clean(raw)
        else:
            mode, target = parse_target(raw)
            label = ("@" + (target.get("handle") or target.get("channelId"))) if mode == "channel" else target
            if mode == "channel" and target.get("channelId"):
                label = target["channelId"]
        if a.plan:
            print(plan_text(mode, label, last, top, a.period, max_credits))
            return 0
        if a.replay:
            transport = replay_transport(a.replay)
        else:
            key = os.environ.get(ENV_KEY, "").strip()
            if not key:
                print("%s is not set. Get a key (100 free credits): %s" % (ENV_KEY, SIGNUP_URL), file=sys.stderr)
                return 2
            transport = http_transport(key)
            if a.save_raw:
                transport = recording_transport(transport, a.save_raw)
        client = Client(transport, max_credits)
        start = time.time()
        if mode == "channel":
            run = run_channel(client, target, label, last)
            per_run = min(1 + last, max_credits)
        elif mode == "video":
            run = run_video(client, target)
            per_run = 1
        else:
            run = run_search(client, label, a.period, top)
            per_run = min(1 + top, max_credits)
    except BadInput as e:
        print(str(e), file=sys.stderr)
        return 2
    except BadKey:
        print("%s was rejected (HTTP 401). Check the key at https://app.fetchproof.com." % ENV_KEY, file=sys.stderr)
        return 2
    except OutOfCredits:
        print("Out of credits (HTTP 402). Top up, credits never expire: %s" % LOWCREDIT_URL, file=sys.stderr)
        return 3
    except SponsorError as e:
        print(str(e), file=sys.stderr)
        return 1

    if a.json:
        print(json.dumps(to_json(run, client), indent=2, ensure_ascii=False))
    else:
        print(render(run, client, time.time() - start, per_run))
    return 0 if run.records else 1


if __name__ == "__main__":
    sys.exit(main())
