#!/usr/bin/env python3
"""YouTube transcripts for one video or a channel's latest uploads.

Usage:
  youtube_transcript.py https://www.youtube.com/watch?v=dQw4w9WgXcQ
  youtube_transcript.py https://youtu.be/dQw4w9WgXcQ --format timestamped
  youtube_transcript.py @mkbhd --latest 5 --format chunks --chunk-words 300
  youtube_transcript.py URL --meta            # add title, channel, views, length
  youtube_transcript.py URL --replay fixtures.json   # offline, no credits

Formats: text (default), timestamped, chunks (JSON lines for RAG), json.
Needs FETCHPROOF_API_KEY. 1 credit per transcript (0 if the video has none),
+1 per video with --meta, +1 for the channel's video list.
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
USER_AGENT = "fetchproof-skill/youtube-transcript"
SIGNUP_URL = "https://app.fetchproof.com/?utm_source=fetchproof-skill&utm_medium=skill&utm_content=youtube-transcript"
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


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


def replay_get(path):
    """Fixture keys are 'route' or 'route?url=...' / 'route?handle=...'."""
    data = json.load(open(path))
    def get(route, params):
        for k in ("url", "handle", "channelId"):
            if params.get(k) and f"{route}?{k}={params[k]}" in data:
                return tuple(data[f"{route}?{k}={params[k]}"])
        return tuple(data.get(route, [404, {"error": "not in fixture"}]))
    return get


def parse_target(raw):
    """Return ('video', url) or ('channel', {'handle'|'channelId': ...})."""
    s = raw.strip()
    if VIDEO_ID.match(s):
        return "video", f"https://www.youtube.com/watch?v={s}"
    if s.startswith("@"):
        return "channel", {"handle": s.lstrip("@")}
    if not re.match(r"^https?://", s):
        s = "https://" + s
    u = urllib.parse.urlsplit(s)
    host = u.netloc.lower().replace("www.", "").replace("m.", "", 1)
    path = u.path.rstrip("/")
    q = urllib.parse.parse_qs(u.query)
    if host == "youtu.be" and path:
        return "video", f"https://www.youtube.com/watch?v={path.lstrip('/')}"
    if host.endswith("youtube.com"):
        if path == "/watch" and q.get("v"):
            return "video", f"https://www.youtube.com/watch?v={q['v'][0]}"
        m = re.match(r"^/(shorts|live|embed)/([A-Za-z0-9_-]{11})", path)
        if m:
            return "video", f"https://www.youtube.com/watch?v={m.group(2)}"
        m = re.match(r"^/@([^/]+)", path)
        if m:
            return "channel", {"handle": urllib.parse.unquote(m.group(1))}
        m = re.match(r"^/channel/(UC[A-Za-z0-9_-]+)", path)
        if m:
            return "channel", {"channelId": m.group(1)}
    raise ValueError(f"Not a YouTube video or channel: {raw}")


def ms(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def stamp(msec):
    if msec is None:
        return "?:??"
    s = msec // 1000
    h, m, sec = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def chunk(segments, words_per_chunk):
    chunks, cur, count = [], [], 0
    for seg in segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        cur.append(seg)
        count += len(text.split())
        if count >= words_per_chunk:
            chunks.append(cur)
            cur, count = [], 0
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        out.append({
            "chunk": i,
            "start_ms": ms(c[0].get("startMs")),
            "end_ms": ms(c[-1].get("endMs")),
            "start": stamp(ms(c[0].get("startMs"))),
            "text": " ".join((s.get("text") or "").strip() for s in c),
        })
    return out


def fetch_video(get, url, language, meta):
    rec = {"url": url, "credits": 0}
    if meta:
        status, body = get("/v1/youtube/video", {"url": url})
        rec["credits"] += (body or {}).get("credits_charged") or 0
        if status == 200:
            ch = body.get("channel") or {}
            rec.update({
                "title": body.get("title"), "channel": ch.get("title") or ch.get("handle"),
                "published": body.get("publishDate"), "duration": body.get("durationFormatted"),
                "views": body.get("viewCountInt"), "likes": body.get("likeCountInt"),
            })
        elif status == 402:
            rec["error"] = "out_of_credits"
            return rec
    status, body = get("/v1/youtube/video/transcript", {"url": url, "language": language})
    rec["credits"] += (body or {}).get("credits_charged") or 0
    if status == 402:
        rec["error"] = "out_of_credits"
    elif status != 200:
        rec["error"] = body.get("error") or body.get("message") or f"HTTP {status}"
    else:
        rec["video_id"] = body.get("videoId")
        rec["language"] = body.get("language")
        rec["caption_type"] = body.get("type")
        rec["segments"] = body.get("transcript") or []
        rec["text"] = (body.get("transcript_only_text") or " ".join(s.get("text", "") for s in rec["segments"])).strip()
        if not rec["segments"] and not rec["text"]:
            rec["error"] = "no_transcript"
    return rec


def render(rec, fmt, words):
    if fmt == "json":
        return json.dumps(rec, ensure_ascii=False, indent=2)
    if fmt == "chunks":
        base = {k: rec.get(k) for k in ("video_id", "url", "title", "channel") if rec.get(k)}
        return "\n".join(json.dumps({**base, **c}, ensure_ascii=False) for c in chunk(rec.get("segments") or [], words))
    head = []
    if rec.get("title"):
        bits = [rec.get("channel"), rec.get("duration"), f"{rec['views']:,} views" if rec.get("views") else None]
        head.append(f"# {rec['title']}")
        head.append(" · ".join(b for b in bits if b))
    head.append(rec["url"])
    if fmt == "timestamped":
        body = "\n".join(f"[{stamp(ms(s.get('startMs')))}] {(s.get('text') or '').strip()}" for s in rec.get("segments") or [])
    else:
        body = rec.get("text") or ""
    return "\n".join(head) + "\n\n" + body


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="video URL or id, or a channel @handle / URL")
    ap.add_argument("--format", choices=["text", "timestamped", "chunks", "json"], default="text")
    ap.add_argument("--language", help="caption language, e.g. en; default picks automatically")
    ap.add_argument("--meta", action="store_true", help="add title, channel, views and length (+1 credit per video)")
    ap.add_argument("--latest", type=int, default=3, help="for a channel: how many recent videos to transcribe")
    ap.add_argument("--chunk-words", type=int, default=250, help="approximate words per chunk for --format chunks")
    ap.add_argument("--replay", help="read responses from a fixture file instead of the API")
    a = ap.parse_args(argv)

    try:
        kind, target = parse_target(a.target)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2

    if a.replay:
        get = replay_get(a.replay)
    else:
        key = os.environ.get("FETCHPROOF_API_KEY")
        if not key:
            print(f"FETCHPROOF_API_KEY is not set. Get a key (100 free credits) at {SIGNUP_URL}", file=sys.stderr)
            return 2
        get = lambda route, params: http_get(key, route, params)

    credits = 0
    urls = []
    titles = {}
    if kind == "video":
        urls = [target]
    else:
        status, body = get("/v1/youtube/channel-videos", {**target, "sort": "latest"})
        credits += (body or {}).get("credits_charged") or 0
        if status != 200:
            msg = "Out of credits. Top up at " + SIGNUP_URL if status == 402 else (body.get("error") or f"HTTP {status}")
            print(f"Could not list channel videos: {msg}", file=sys.stderr)
            return 1
        for v in (body.get("videos") or [])[: max(1, a.latest)]:
            urls.append(v["url"])
            titles[v["url"]] = v.get("title")
        if not urls:
            print("That channel has no public videos.", file=sys.stderr)
            return 1

    outputs, failed = [], 0
    for url in urls:
        rec = fetch_video(get, url, a.language, a.meta)
        credits += rec.pop("credits", 0)
        if titles.get(url) and not rec.get("title"):
            rec["title"] = titles[url]
        if rec.get("error"):
            failed += 1
            note = f"Out of credits. Top up at {SIGNUP_URL}" if rec["error"] == "out_of_credits" else rec["error"]
            print(f"{url}: {note}", file=sys.stderr)
            if rec["error"] == "out_of_credits":
                break
            continue
        outputs.append(render(rec, a.format, a.chunk_words))

    sep = "\n" if a.format == "chunks" else "\n\n---\n\n"
    if outputs:
        print(sep.join(outputs))
    print(f"{len(outputs)} transcript(s), {failed} failed, {credits} credit(s) used.", file=sys.stderr)
    return 0 if outputs else 1


if __name__ == "__main__":
    sys.exit(main())
