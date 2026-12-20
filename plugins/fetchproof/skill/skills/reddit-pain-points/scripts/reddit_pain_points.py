#!/usr/bin/env python3
"""Reddit pain-point research: what people in a few subreddits complain about, ask for, and pay for.

Usage:
  reddit_pain_points.py "invoicing" --sub freelance --sub smallbusiness
  reddit_pain_points.py "meal prep" --sub MealPrepSunday --timeframe month --json
  reddit_pain_points.py "invoicing" --sub freelance --replay fixtures.json   # offline, no credits

Needs FETCHPROOF_API_KEY. Costs 1 credit per subreddit for comments plus 1 for posts
(2 per subreddit, use --comments-only for 1). Empty pages and errors cost 0.
"""
import argparse
import collections
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.fetchproof.com"
USER_AGENT = "fetchproof-skill/reddit-pain-points"
SIGNUP_URL = "https://app.fetchproof.com/?utm_source=fetchproof-skill&utm_medium=skill&utm_content=reddit-pain-points"

PATTERNS = {
    "complaint": r"frustrat|annoy|\bhate\b|\bsucks?\b|nightmare|tired of|fed up|struggl|waste of time|headache|clunky|bloated|confusing|\bhard to\b|can'?t stand|terrible|awful|\bpain\b|painful|\bbroken\b|\bbuggy\b|overkill|too complicated|drives me",
    "request": r"\bi wish\b|wish there|\bis there (a|an|any)\b|\blooking for\b|does anyone know|any recommendations?|\brecommend\b|need a (tool|app|way|simple)|would (happily )?pay|would love|\bwhat do you (all )?use\b|\bany (good )?(tools?|apps?)\b",
    "price": r"too expensive|overpriced|\bpric(e|ed|ing)\b|\$\s?\d|per month|/mo\b|/month|\bsubscription\b|raised (their|the) price|price (hike|increase)|\bfee(s)?\b|\bcost(s|ly)?\b|\bfree (plan|tier|version)\b",
    "switch": r"switched (from|to|over)|\bmoved (from|to|over)\b|alternative to|\breplac(e|ed|ing)\b|\bditch(ed)?\b|\bcancel+ed\b|\bleft\b \w+ (for|because)|\bmigrat(e|ed|ing)\b",
}
RX = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}
PROMO = re.compile(r"^(i )?(built|made|created|launched|introducing)\b|\bbuilt (a|an|my)\b|looking for (blunt |honest |brutal )?(\w+ )?feedback|\bmy (\w+ )?(app|tool|saas|startup|product)\b|\bi (built|made|created|developed|launched)\b|\bi'?m (the|a) (founder|co-?founder|dev|developer|maker)\b|\bi am the (founder|developer|maker)\b|\bwe (built|made|launched)\b|\bmy (app|tool|saas|startup|product)\b|\bour (app|tool|saas|product)\b|roast (it|my)|\bfree trial\b|\bdm me\b|personal demo|\bwaitlist\b", re.I)
SWITCH_PAIR = re.compile(r"\b(?:switched|moved|migrated) from ([A-Z][\w.+&'-]*) to ([A-Z][\w.+&'-]*)")
TOOL_LEAD = re.compile(r"\b(?:use|using|used|tried|trying|switched to|switched from|moved to|moved from|went with|alternative to|recommend|love|pay for|paying for)\s+((?:[A-Z][\w.+&'-]*)(?:\s+[A-Z][\w.+&'-]*)?)")
NOT_TOOLS = {"I", "It", "The", "A", "An", "My", "This", "That", "They", "We", "You", "Excel", "Google", "Reddit", "AI", "Yes", "No", "It's", "Im", "I'm", "If", "And", "But", "So", "Then", "In", "On", "For"}


def http_get(api_key, route, params, timeout=90.0):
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


def with_retry(get, waits=(5, 15), sleep=time.sleep):
    """Reddit search upstream rate-limits in bursts and sometimes returns an empty page that
    has results a few seconds later. Failed and empty calls cost 0, so retry a couple of times."""
    def wrapped(route, params):
        status, body = get(route, params)
        for w in waits:
            empty = status == 200 and not ((body or {}).get("posts") or (body or {}).get("comments"))
            if status not in (0, 429, 500, 502, 503, 504) and not empty:
                break
            sleep(w)
            status, body = get(route, params)
        return status, body
    return wrapped


def replay_get(path):
    data = json.load(open(path))
    def get(route, params):
        key = f"{route}?subreddit={params.get('subreddit')}&filter={params.get('filter')}"
        status, body = data.get(key, data.get(route, [404, {}]))
        return status, body
    return get


def clean(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text or "")
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_>#`~]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 15]


def short(text, limit=220):
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def to_item(raw, kind):
    title = (raw.get("title") or "").strip() if kind == "post" else ""
    body = raw.get("selftext") or raw.get("body") or ""
    if body.strip() in ("[removed]", "[deleted]"):
        body = ""
    text = clean(f"{title}. {body}" if title and body else (title or body))
    return {
        "id": raw.get("id"),
        "kind": kind,
        "subreddit": raw.get("subreddit") or "",
        "score": raw.get("score") or 0,
        "date": (raw.get("created_at_iso") or "")[:10],
        "url": raw.get("permalink") or raw.get("url") or "",
        "title": title,
        "text": text,
        "promo": bool(PROMO.search(text)),
    }


def stems(topic):
    return [w.lower()[:5] for w in re.findall(r"\w+", topic) if len(w) > 2]


def on_topic(text, topic_stems):
    low = text.lower()
    return any(st in low for st in topic_stems)


def tag(item, topic_stems=()):
    hits = {}
    for s in sentences(item["text"]):
        for k, rx in RX.items():
            if not rx.search(s):
                continue
            if k not in hits or (on_topic(s, topic_stems) and not on_topic(hits[k], topic_stems)):
                hits[k] = s
    item["tags"] = sorted(hits)
    item["quotes"] = hits
    tools = set()
    names = [m.group(1) for m in TOOL_LEAD.finditer(item["text"])]
    for m in SWITCH_PAIR.finditer(item["text"]):
        names += [m.group(1), m.group(2)]
    for name in names:
        name = name.rstrip(".,'")
        words = name.split()
        if words[0] in NOT_TOOLS or len(name) < 3 or on_topic(name, topic_stems):
            continue
        tools.add(words[0] if len(words) > 1 and words[1] in NOT_TOOLS else name)
    item["tools"] = sorted(tools)
    return item


def render(topic, subs, items, credits, gaps, timeframe):
    topic_stems = stems(topic)
    out = [f"# Reddit pain points: {topic}"]
    real = [i for i in items if not i["promo"]]
    promo = len(items) - len(real)
    window = "any date" if timeframe == "all" else "past " + timeframe
    out.append(f"r/{', r/'.join(subs)}. {len(items)} posts and comments read (posts: {window}), "
               f"{promo} self-promo dropped. Credits used: {credits}.")
    if gaps:
        out.append("Gaps: " + "; ".join(gaps) + ".")
    if not real:
        out.append("\nNothing usable came back. Try a broader one-word topic or a bigger subreddit.")
        return "\n".join(out)

    counts = collections.Counter(t for i in real for t in i["tags"])
    out.append("\n## Signal mix\n\n| | Items | Share |\n|---|---:|---:|")
    labels = {"complaint": "Complaints", "request": "Asking for a tool or fix", "price": "Talks about price", "switch": "Switching or leaving a tool"}
    for k in ("complaint", "request", "price", "switch"):
        out.append(f"| {labels[k]} | {counts.get(k, 0)} | {round(100 * counts.get(k, 0) / len(real))}% |")

    sections = [("complaint", "What people complain about"), ("request", "What people ask for"),
                ("price", "What they say about price"), ("switch", "Switching and alternatives")]
    for k, title in sections:
        hits = sorted((i for i in real if k in i["tags"]),
                      key=lambda i: (on_topic(i["quotes"][k], topic_stems), i["score"]), reverse=True)[:6]
        if not hits:
            continue
        out.append(f"\n## {title}\n")
        for i in hits:
            out.append(f"- \"{short(i['quotes'][k])}\" ({i['score']} pts, r/{i['subreddit']}, {i['date']}, [link]({i['url']}))")

    tools = collections.Counter(t for i in real for t in i["tools"])
    named = [(t, n) for t, n in tools.most_common(10) if n > 1] or tools.most_common(5)
    if named:
        out.append("\n## Tools people name\n\n| Tool | Mentions |\n|---|---:|")
        for t, n in named:
            out.append(f"| {t} | {n} |")

    asks = [i for i in real if i["kind"] == "post" and i["title"] and on_topic(i["title"], topic_stems)
            and ("?" in i["title"] or i["tags"])]
    if asks:
        out.append("\n## Threads worth reading\n")
        for i in sorted(asks, key=lambda i: i["date"], reverse=True)[:6]:
            out.append(f"- {short(i['title'], 140)} (r/{i['subreddit']}, {i['date']}, [link]({i['url']}))")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic", help="short topic, one or two words work best, e.g. invoicing")
    ap.add_argument("--sub", action="append", default=[], help="subreddit to search (repeat up to 5)")
    ap.add_argument("--timeframe", default="all", choices=["all", "year", "month", "week", "day"], help="post search window (default all; results come newest first anyway)")
    ap.add_argument("--comments-only", action="store_true", help="skip post search (1 credit per subreddit)")
    ap.add_argument("--json", action="store_true", help="print tagged items as JSON instead of markdown")
    ap.add_argument("--replay", help="read responses from a fixture file instead of the API")
    a = ap.parse_args(argv)

    subs = [re.sub(r"^/?r/", "", s.strip()).strip("/") for s in a.sub if s.strip()][:5]
    if not subs:
        print("Pass at least one --sub. Reddit search across all of Reddit is too noisy for this; pick 2 or 3 subreddits where the audience hangs out.", file=sys.stderr)
        return 2
    if a.replay:
        get = replay_get(a.replay)
    else:
        key = os.environ.get("FETCHPROOF_API_KEY")
        if not key:
            print(f"FETCHPROOF_API_KEY is not set. Get a key (100 free credits) at {SIGNUP_URL}", file=sys.stderr)
            return 2
        get = with_retry(lambda route, params: http_get(key, route, params))

    credits, gaps, items, seen = 0, [], [], set()
    filters = ["comments"] if a.comments_only else ["comments", "posts"]
    for sub in subs:
        for f in filters:
            params = {"query": a.topic, "subreddit": sub, "filter": f, "trim": "true",
                      "sort": "top" if f == "comments" else "relevance",
                      "timeframe": a.timeframe if f == "posts" else None}
            status, body = get("/v1/reddit/search", params)
            body = body or {}
            credits += body.get("credits_charged") or 0
            if status == 402:
                gaps.append("out of credits, top up at " + SIGNUP_URL)
                break
            if status != 200:
                gaps.append(f"r/{sub} {f}: HTTP {status} {body.get('message') or body.get('error') or ''}".strip())
                continue
            rows = body.get("posts") or body.get("comments") or []
            if not rows:
                gaps.append(f"r/{sub} {f}: no matches")
            for raw in rows:
                if raw.get("id") in seen:
                    continue
                seen.add(raw.get("id"))
                item = to_item(raw, "comment" if f == "comments" else "post")
                if item["text"]:
                    items.append(tag(item, stems(a.topic)))
        else:
            continue
        break

    if a.json:
        print(json.dumps(items, indent=2, ensure_ascii=False))
    else:
        print(render(a.topic, subs, items, credits, gaps, a.timeframe))
    return 0


if __name__ == "__main__":
    sys.exit(main())
