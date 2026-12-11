#!/usr/bin/env python3
"""Find outlier videos for a niche and pull their opening hooks.

An outlier is a video with far more views than its creator has subscribers or
followers. For each outlier the script fetches the transcript and keeps the
first ~15 seconds, which is where the hook lives.

Usage:
  viral_hooks.py "home espresso"                       # YouTube, this month, videos
  viral_hooks.py "home espresso" --type shorts --period this_week
  viral_hooks.py "meal prep" --platform tiktok
  viral_hooks.py "meal prep" --platform tiktok --replay fixtures.json   # offline

Needs FETCHPROOF_API_KEY. Spending is capped by --max-credits (default 10).
Empty transcripts, errors and blocked calls cost 0.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.fetchproof.com"
USER_AGENT = "fetchproof-skill/viral-hooks"
SIGNUP_URL = "https://app.fetchproof.com/?utm_source=fetchproof-skill&utm_medium=skill&utm_content=viral-hooks"


class OutOfCredits(Exception):
    pass


class Client:
    def __init__(self, get, max_credits):
        self.get, self.max_credits, self.spent, self.calls = get, max_credits, 0, 0

    def can_afford(self, n=1):
        return self.spent + n <= self.max_credits

    def call(self, route, params):
        status, body = self.get(route, params)
        self.calls += 1
        self.spent += (body or {}).get("credits_charged") or 0
        if status == 402:
            raise OutOfCredits()
        return status, body or {}


def http_get(api_key, timeout=90.0):
    def get(route, params):
        qs = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
        req = urllib.request.Request(f"{API_BASE}{route}?{qs}", headers={
            "x-api-key": api_key, "accept": "application/json", "user-agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"{}")
            except ValueError:
                return e.code, {}
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return 0, {"error": str(e)}
    return get


def replay_get(path):
    """Fixture keys: 'route', or 'route?param=value' for the first matching param."""
    data = json.load(open(path))
    def get(route, params):
        for k in ("url", "handle", "channelId", "query"):
            key = f"{route}?{k}={params.get(k)}"
            if params.get(k) and key in data:
                return tuple(data[key])
        return tuple(data.get(route, [404, {"error": "not in fixture"}]))
    return get


def hook_from_segments(segments, seconds):
    """segments: list of (start_seconds, text). Keep text that starts before the cutoff."""
    words = []
    for start, text in segments:
        if start is None or start > seconds:
            break
        t = re.sub(r"\s+", " ", (text or "").replace("\n", " ")).strip()
        if t and not re.fullmatch(r"[\[(][^\])]*[\])]", t):  # skip [Music], [♪♪♪], (applause)
            words.append(t)
    hook = " ".join(words).strip()
    return hook if len(hook) <= 400 else hook[:399].rstrip() + "…"


def ratio(views, audience):
    if not views or not audience:
        return None
    return views / audience


def fmt_ratio(r):
    if r is None:
        return "?"
    return f"{r:.1f}×" if r >= 1 else f"{r:.2f}×"


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def fmt_n(n):
    if n is None:
        return "?"
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n / div:.1f}".rstrip("0").rstrip(".") + suf
    return str(int(n))


# ---------------------------------------------------------------- YouTube

def youtube_candidates(c, query, period, kind, limit):
    status, body = c.call("/v1/youtube/search", {"query": query, "sortBy": "popular", "uploadDate": period, "type": kind})
    if status != 200:
        raise RuntimeError(body.get("error") or body.get("message") or f"search failed (HTTP {status})")
    items = (body.get("videos") or []) + (body.get("shorts") or [])
    out = []
    for v in items:
        ch = v.get("channel") or {}
        if not v.get("url") or not (ch.get("id") or ch.get("handle")):
            continue
        out.append({"url": v["url"], "title": clean(v.get("title")), "views": v.get("viewCountInt"),
                    "length": v.get("lengthText"), "published": v.get("publishedTimeText"),
                    "creator": ch.get("handle") or ch.get("id"), "channel_id": ch.get("id"), "audience": None})
    return out[:limit]


def youtube_fill_audience(c, cands, gaps):
    subs = {}
    for v in cands:
        key = v["channel_id"] or v["creator"]
        if key not in subs:
            if not c.can_afford():
                gaps.append("subscriber counts: credit cap reached")
                break
            params = {"channelId": v["channel_id"]} if v["channel_id"] else {"handle": v["creator"].lstrip("@")}
            status, body = c.call("/v1/youtube/channel", params)
            subs[key] = body.get("subscriberCount") if status == 200 else None
        v["audience"] = subs.get(key)


def youtube_hook(c, v, seconds):
    status, body = c.call("/v1/youtube/video/transcript", {"url": v["url"]})
    if status != 200:
        return None, body.get("error") or f"HTTP {status}"
    segs = [((int(float(s["startMs"])) / 1000) if s.get("startMs") not in (None, "") else None, s.get("text"))
            for s in body.get("transcript") or []]
    return (hook_from_segments(segs, seconds) or None), None


# ---------------------------------------------------------------- TikTok

def tiktok_candidates(c, query, limit):
    status, body = c.call("/v1/tiktok/search/keyword", {"query": query})
    if status != 200:
        raise RuntimeError(body.get("error") or body.get("message") or f"search failed (HTTP {status})")
    out = []
    for item in body.get("search_item_list") or []:
        a = item.get("aweme_info") or {}
        au, st = a.get("author") or {}, a.get("statistics") or {}
        url = a.get("share_url") or a.get("url")
        if not url:
            continue
        out.append({"url": url, "title": clean(a.get("desc")), "views": st.get("play_count"),
                    "likes": st.get("digg_count"), "length": None, "published": None,
                    "creator": "@" + (au.get("unique_id") or "?"), "audience": au.get("follower_count")})
    return out[:limit]


def tiktok_hook(c, v, seconds):
    status, body = c.call("/v1/tiktok/video/transcript", {"url": v["url"]})
    if status != 200:
        return None, body.get("error") or f"HTTP {status}"
    segs = [(s.get("start"), s.get("text")) for s in body.get("transcript_with_timestamp") or []]
    return (hook_from_segments(segs, seconds) or None), None


# ---------------------------------------------------------------- report

def render(query, platform, rows, hooks_tried, spent, gaps):
    out = [f"# Outlier hooks: \"{query}\" ({platform})", ""]
    ranked = [r for r in rows if r.get("ratio")]
    out.append(f"{len(rows)} popular videos checked, {len(ranked)} with an audience size. "
               f"Ranked by views ÷ {'subscribers' if platform == 'youtube' else 'followers'}. Credits used: {spent}.")
    if not rows:
        out.append("\nNo videos came back for that search. Try a broader phrase.")
        return "\n".join(out)
    out.append("\n| # | Views | Audience | Ratio | Creator | Video |\n|---:|---:|---:|---:|---|---|")
    for i, r in enumerate(rows[:10], 1):
        title = (r["title"] or "(no title)").replace("|", "/")
        title = title if len(title) <= 70 else title[:69] + "…"
        rt = fmt_ratio(r.get("ratio"))
        out.append(f"| {i} | {fmt_n(r['views'])} | {fmt_n(r.get('audience'))} | {rt} | {r['creator']} | [{title}]({r['url']}) |")
    with_hooks = [r for r in rows if r.get("hook")]
    if with_hooks:
        out.append("\n## Opening hooks (first ~15 seconds)\n")
        for r in with_hooks:
            rt = fmt_ratio(r.get("ratio"))
            out.append(f"**{r['creator']}**, {fmt_n(r['views'])} views, {rt}: {r['title'][:90] or '(no title)'}")
            out.append(f"> {r['hook']}\n")
    elif hooks_tried:
        out.append("\nNone of the top outliers had spoken words in the opening (no captions, or music only). The titles above are the hooks to study.")
    if gaps:
        out.append("Gaps: " + "; ".join(dict.fromkeys(gaps)))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", help="niche or keyword, e.g. \"home espresso\"")
    ap.add_argument("--platform", choices=["youtube", "tiktok"], default="youtube")
    ap.add_argument("--type", choices=["videos", "shorts"], default="videos", help="YouTube only")
    ap.add_argument("--period", choices=["today", "this_week", "this_month", "this_year"], default="this_month", help="YouTube only")
    ap.add_argument("--candidates", type=int, default=8, help="popular videos to rank")
    ap.add_argument("--hooks", type=int, default=3, help="transcripts to pull for the top outliers")
    ap.add_argument("--seconds", type=float, default=15.0, help="how much of the opening to keep")
    ap.add_argument("--max-credits", type=int, default=10)
    ap.add_argument("--json", action="store_true", help="print the ranked rows as JSON")
    ap.add_argument("--replay", help="read responses from a fixture file instead of the API")
    a = ap.parse_args(argv)

    if a.replay:
        get = replay_get(a.replay)
    else:
        key = os.environ.get("FETCHPROOF_API_KEY")
        if not key:
            print(f"FETCHPROOF_API_KEY is not set. Get a key (100 free credits) at {SIGNUP_URL}", file=sys.stderr)
            return 2
        get = http_get(key)

    c, gaps, rows, tried = Client(get, a.max_credits), [], [], 0
    try:
        if a.platform == "youtube":
            rows = youtube_candidates(c, a.query, a.period, a.type, a.candidates)
            youtube_fill_audience(c, rows, gaps)
            hook_fn = youtube_hook
        else:
            rows = tiktok_candidates(c, a.query, a.candidates)
            hook_fn = tiktok_hook
        for r in rows:
            r["ratio"] = ratio(r["views"], r.get("audience"))
        rows.sort(key=lambda r: (r["ratio"] is not None, r["ratio"] or 0, r["views"] or 0), reverse=True)
        for r in rows:
            if tried >= a.hooks:
                break
            if not c.can_afford():
                gaps.append("hooks: credit cap reached")
                break
            tried += 1
            hook, err = hook_fn(c, r, a.seconds)
            r["hook"] = hook
            if err:
                gaps.append(f"transcript {r['creator']}: {err}")
            elif not hook:
                gaps.append(f"transcript {r['creator']}: no spoken opening")
    except OutOfCredits:
        gaps.append(f"out of credits, top up at {SIGNUP_URL}")
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 1

    if a.json:
        print(json.dumps({"query": a.query, "platform": a.platform, "credits_used": c.spent, "rows": rows, "gaps": gaps},
                         indent=2, ensure_ascii=False))
    else:
        print(render(a.query, a.platform, rows, tried, c.spent, gaps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
