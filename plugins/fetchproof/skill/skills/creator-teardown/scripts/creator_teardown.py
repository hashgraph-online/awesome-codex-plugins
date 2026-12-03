#!/usr/bin/env python3
"""creator-teardown: profile stats, recent content, transcripts and engagement for one creator.

Standard library only. Needs FETCHPROOF_API_KEY. Data from https://api.fetchproof.com.

    python3 creator_teardown.py @mrbeast --platform youtube
    python3 creator_teardown.py https://www.tiktok.com/@khaby.lame
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

VERSION = "0.1.0"
API_BASE = "https://api.fetchproof.com"
USER_AGENT = f"fetchproof-skill/{VERSION} (creator-teardown)"
ENV_KEY = "FETCHPROOF_API_KEY"

UTM = {"utm_source": "fetchproof-skill", "utm_medium": "skill"}


def site_url(path: str, content: str, extra: Optional[Dict[str, str]] = None) -> str:
    q = dict(extra or {})
    q.update(UTM)
    q["utm_content"] = content
    return f"https://fetchproof.com{path}?{urllib.parse.urlencode(q)}"


LOWCREDIT_URL = site_url("/pricing", "lowcredit")
RESULT_URL = site_url("/", "result")
PAIDGATE_URL = site_url("/pricing", "paidgate")
SIGNUP_URL = "https://app.fetchproof.com/?" + urllib.parse.urlencode({**UTM, "utm_content": "result"})

PAID_GATE = "requires_paid_pack"
DEFAULT_MAX_CREDITS = 5
LOW_CREDIT_RUNS = 5  # nudge when the known balance covers fewer than this many runs

# Published cost per call (x-credit-cost default in /openapi.json). Transcripts cost 0 when empty.
COST = {
    "/v1/tiktok/profile": 1,
    "/v3/tiktok/profile/videos": 1,
    "/v1/tiktok/video/transcript": 1,
    "/v1/youtube/channel": 1,
    "/v1/youtube/channel-videos": 1,
    "/v1/youtube/video": 1,
    "/v1/youtube/video/transcript": 1,
    "/v1/instagram/profile": 1,
    "/v2/instagram/user/posts": 1,
    "/v1/twitter/profile": 1,
    "/v1/twitter/user-tweets": 1,
}

# Planned calls per platform, in order of importance. Optional ones are dropped first to fit the budget.
PLAN = {
    "tiktok": ["/v1/tiktok/profile", "/v3/tiktok/profile/videos",
               "/v1/tiktok/video/transcript", "/v1/tiktok/video/transcript"],
    "youtube": ["/v1/youtube/channel", "/v1/youtube/channel-videos",
                "/v1/youtube/video/transcript", "/v1/youtube/video/transcript", "/v1/youtube/video"],
    "instagram": ["/v1/instagram/profile", "/v2/instagram/user/posts"],
    "x": ["/v1/twitter/profile", "/v1/twitter/user-tweets"],
}
PLATFORM_NAMES = {"tiktok": "TikTok", "youtube": "YouTube", "instagram": "Instagram", "x": "X"}


def planned_cost(platform: str) -> int:
    return sum(COST[r] for r in PLAN[platform])


# ---------------------------------------------------------------- errors

class TeardownError(Exception):
    pass


class BadKey(TeardownError):
    pass


class OutOfCredits(TeardownError):
    pass


class BadInput(TeardownError):
    pass


# ---------------------------------------------------------------- input parsing

HANDLE_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
PLATFORM_ALIASES = {
    "tiktok": "tiktok", "tt": "tiktok",
    "youtube": "youtube", "yt": "youtube",
    "instagram": "instagram", "ig": "instagram", "insta": "instagram",
    "x": "x", "twitter": "x",
}
RESERVED_PATHS = {
    "instagram": {"p", "reel", "reels", "tv", "stories", "explore", "accounts"},
    "x": {"home", "i", "search", "explore", "hashtag", "intent", "share", "settings"},
}


@dataclass
class Target:
    platform: str
    handle: Optional[str] = None
    channel_id: Optional[str] = None

    @property
    def label(self) -> str:
        return f"@{self.handle}" if self.handle else (self.channel_id or "?")


def _clean_handle(h: str) -> str:
    h = urllib.parse.unquote(h).strip().lstrip("@").strip("/")
    if not HANDLE_RE.match(h):
        raise BadInput(f"Not a valid handle: {h!r}")
    return h


def parse_target(raw: str, platform: Optional[str] = None) -> Target:
    """Handle, @handle, platform:handle, or a profile/video URL -> Target."""
    s = (raw or "").strip()
    if not s:
        raise BadInput("Give a creator handle or profile URL.")
    forced = PLATFORM_ALIASES.get((platform or "").lower()) if platform else None
    if platform and not forced:
        raise BadInput(f"Unsupported platform {platform!r}. Use tiktok, youtube, instagram or x.")

    m = re.match(r"^([A-Za-z]+):(?!//)(.+)$", s)
    if m and m.group(1).lower() in PLATFORM_ALIASES:
        return Target(PLATFORM_ALIASES[m.group(1).lower()], handle=_clean_handle(m.group(2)))

    if "/" in s or "." in s.split("/")[0] and re.search(r"\.(com|tv|be)\b", s):
        url = s if re.match(r"^https?://", s, re.I) else "https://" + s
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or "").lower()
        if host.startswith("www.") or host.startswith("m."):
            host = host.split(".", 1)[1]
        segs = [p for p in parts.path.split("/") if p]
        if host.endswith("tiktok.com"):
            at = [p for p in segs if p.startswith("@")]
            if at:
                return Target("tiktok", handle=_clean_handle(at[0]))
            raise BadInput("TikTok URL has no @handle in it. Paste the profile URL.")
        if host in ("youtube.com", "youtu.be") or host.endswith(".youtube.com"):
            if host == "youtu.be" or (segs and segs[0] in ("watch", "shorts")):
                raise BadInput("That is a video URL. Paste the channel URL or @handle.")
            if segs and segs[0].startswith("@"):
                return Target("youtube", handle=_clean_handle(segs[0]))
            if len(segs) >= 2 and segs[0] == "channel" and segs[1].startswith("UC"):
                return Target("youtube", channel_id=segs[1])
            if len(segs) >= 2 and segs[0] in ("c", "user"):
                return Target("youtube", handle=_clean_handle(segs[1]))
            raise BadInput("Could not find a channel in that YouTube URL.")
        if host.endswith("instagram.com"):
            if segs and segs[0].lower() not in RESERVED_PATHS["instagram"]:
                return Target("instagram", handle=_clean_handle(segs[0]))
            raise BadInput("That Instagram URL is not a profile. Paste instagram.com/<handle>.")
        if host in ("x.com", "twitter.com", "mobile.twitter.com"):
            if segs and segs[0].lower() not in RESERVED_PATHS["x"]:
                return Target("x", handle=_clean_handle(segs[0]))
            raise BadInput("That X URL is not a profile. Paste x.com/<handle>.")
        raise BadInput(f"Unsupported site: {host or s}. Use TikTok, YouTube, Instagram or X.")

    handle = _clean_handle(s)
    return Target(forced or "tiktok", handle=handle)


# ---------------------------------------------------------------- envelope classification

DATA, BLOCKED, ABSENT, NO_DATA, PAID = "data", "blocked", "absent", "no-data", "paid-gate"
ABSENT_CODES = {"not_found", "absent", "notfound", "no_such_user", "user_not_found", "private"}


def _codes(body: dict) -> List[str]:
    out = []
    err = body.get("error")
    for v in (body.get("code"), body.get("error_code"), body.get("outcome"),
              err.get("code") if isinstance(err, dict) else err,
              err.get("error_code") if isinstance(err, dict) else None):
        if isinstance(v, str) and v:
            out.append(v.lower())
    return out


def is_paid_gate(status: int, body) -> bool:
    return isinstance(body, dict) and PAID_GATE in _codes(body)


def paid_gate_url(body) -> str:
    """upgrade_url from the 402 with our UTM merged in. Pricing page if missing or off-site."""
    raw = body.get("upgrade_url") if isinstance(body, dict) else None
    if not raw and isinstance(body, dict) and isinstance(body.get("error"), dict):
        raw = body["error"].get("upgrade_url")
    if isinstance(raw, str) and raw.strip():
        p = urllib.parse.urlsplit(raw.strip())
        host = (p.hostname or "").lower()
        if p.scheme in ("http", "https") and (host == "fetchproof.com" or host.endswith(".fetchproof.com")):
            utm = {**UTM, "utm_content": "paidgate"}
            q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if k not in utm]
            q += list(utm.items())
            return urllib.parse.urlunsplit(("https", p.netloc, p.path or "/", urllib.parse.urlencode(q), ""))
    return PAIDGATE_URL


def paid_gate_line(url: str) -> str:
    return f"This source needs a paid pack ($27 for 25,000 credits): {url}"


def classify(status: int, body, payload: Callable[[dict], object]) -> str:
    """data | blocked | absent | no-data | paid-gate. success:true alone is never trusted."""
    if not isinstance(body, dict):
        return BLOCKED
    if is_paid_gate(status, body):
        return PAID
    codes = _codes(body)
    if status == 404 or body.get("notFound") is True or any(c in ABSENT_CODES for c in codes):
        return ABSENT
    if status >= 400 or status == 0:
        return BLOCKED
    if body.get("success") is False or codes:
        return BLOCKED  # success:false, or an error code on a 2xx: never surfaced as data
    try:
        got = payload(body)
    except (KeyError, TypeError, AttributeError, IndexError):
        got = None
    if got in (None, "", [], {}, 0) or got is False:
        return NO_DATA
    return DATA


def transcript_verdict(status: int, body) -> Tuple[str, str]:
    """Install-test rule for one direct transcript call.

    pass: real, non-empty transcript; or HTTP 402 requires_paid_pack (the source is walled for this key).
    flag: success:true with no transcript and no error (data that isn't there).
    error: anything else (e.g. a 502), reported as is."""
    if isinstance(body, dict) and status == 402 and is_paid_gate(status, body):
        return "pass", "requires_paid_pack"
    if not isinstance(body, dict):
        return "error", f"HTTP {status}: non-JSON body"
    if 200 <= status < 300 and body.get("success") is True and not _codes(body):
        text = _yt_transcript(body) if isinstance(body.get("transcript"), list) or "transcript_only_text" in body \
            else _tt_transcript(body)
        return ("pass", "transcript") if text else ("flag", "success:true with an empty transcript")
    return "error", f"HTTP {status}: {body.get('error') or body.get('message') or 'unknown'}"


# ---------------------------------------------------------------- ledger + client

@dataclass
class CallRecord:
    route: str
    label: str
    outcome: str
    charged: int
    comped: int
    status: int


@dataclass
class Ledger:
    max_credits: int = DEFAULT_MAX_CREDITS
    charged: int = 0
    comped: int = 0
    reserved: int = 0
    remaining: Optional[int] = None
    owner_mode: bool = False
    calls: List[CallRecord] = field(default_factory=list)

    @property
    def used(self) -> int:
        return self.charged + self.comped

    def can_afford(self, cost: int) -> bool:
        return self.used + self.reserved + cost <= self.max_credits

    def settle(self, rec_route: str, label: str, status: int, body, outcome: str) -> None:
        charged = comped = 0
        if isinstance(body, dict):
            c, cc, r = body.get("credits_charged"), body.get("credits_comped"), body.get("credits_remaining")
            if isinstance(c, (int, float)) and not isinstance(c, bool):
                charged = int(c)
            if isinstance(cc, (int, float)) and not isinstance(cc, bool):
                comped = int(cc)
            if body.get("billing_mode") == "owner":
                self.owner_mode = True
            if isinstance(r, (int, float)) and not isinstance(r, bool):
                self.remaining = int(r) if self.remaining is None else min(self.remaining, int(r))
        self.charged += charged
        self.comped += comped
        self.calls.append(CallRecord(rec_route, label, outcome, charged, comped, status))


Transport = Callable[[str, Dict[str, str]], Tuple[int, dict]]


def http_transport(api_key: str, timeout: float = 90.0) -> Transport:
    def call(route: str, params: Dict[str, str]) -> Tuple[int, dict]:
        qs = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
        req = urllib.request.Request(f"{API_BASE}{route}?{qs}", headers={
            "x-api-key": api_key, "accept": "application/json", "user-agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status, raw = resp.status, resp.read()
        except urllib.error.HTTPError as e:
            status, raw = e.code, (e.read() or b"{}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return 599, {"success": False, "error": f"network_{type(e).__name__}"}
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            body = {"success": False, "error": "non_json_response"}
        return status, body if isinstance(body, dict) else {"data": body}
    return call


def recording_transport(inner: Transport, path: str) -> Transport:
    """Append each call as one JSON line: route, params, status, body. Headers (and so the key) are never written."""
    def call(route: str, params: Dict[str, str]) -> Tuple[int, dict]:
        status, body = inner(route, params)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"route": route, "params": params, "status": status, "body": body}) + "\n")
        return status, body
    return call


def replay_transport(path: str) -> Transport:
    """Serve calls from a --save-raw file, in order per route+params. Unknown calls get a network error (free)."""
    table: Dict[str, List[Tuple[int, dict]]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                table.setdefault(json.dumps([r["route"], r["params"]], sort_keys=True), []).append((r["status"], r["body"]))

    def call(route: str, params: Dict[str, str]) -> Tuple[int, dict]:
        q = table.get(json.dumps([route, params], sort_keys=True))
        if not q:
            return 599, {"success": False, "error": "not_in_replay"}
        return q.pop(0) if len(q) > 1 else q[0]
    return call


class Client:
    def __init__(self, transport: Transport, ledger: Ledger, max_calls: Optional[int] = None):
        self.transport = transport
        self.max_calls = max_calls
        self.ledger = ledger
        self.gate_url: Optional[str] = None
        self.gated_routes: set = set()
        self.skipped_budget: List[str] = []

    def get(self, route: str, params: Dict[str, str], payload: Callable[[dict], object],
            label: str = "") -> Tuple[str, dict]:
        label = label or route
        if route in self.gated_routes:
            self.ledger.calls.append(CallRecord(route, label, PAID, 0, 0, 402))
            return PAID, {}
        cost = COST.get(route, 1)
        if not self.ledger.can_afford(cost) or (self.max_calls is not None and len(self.ledger.calls) >= self.max_calls):
            self.skipped_budget.append(label)
            return "skipped", {}
        self.ledger.reserved += cost
        status, body = 0, {}
        try:
            for attempt in range(2):  # one retry on rate limit / transient network only
                status, body = self.transport(route, params)
                if status in (429, 503, 599) and attempt == 0 and not is_paid_gate(status, body):
                    time.sleep(2.0)
                    continue
                break
        finally:
            self.ledger.reserved -= cost
        if status == 401:
            self.ledger.settle(route, label, status, body, BLOCKED)
            raise BadKey()
        outcome = classify(status, body, payload)
        if status == 402 and outcome != PAID:
            self.ledger.settle(route, label, status, body, BLOCKED)
            raise OutOfCredits()
        self.ledger.settle(route, label, status, body, outcome)
        if outcome == PAID:
            self.gated_routes.add(route)
            if self.gate_url is None:
                self.gate_url = paid_gate_url(body)
        return outcome, body


# ---------------------------------------------------------------- normalised content

@dataclass
class Profile:
    name: str = ""
    handle: str = ""
    followers: Optional[int] = None
    total_posts: Optional[int] = None
    total_likes: Optional[int] = None
    total_views: Optional[int] = None
    verified: Optional[bool] = None
    bio: str = ""
    url: str = ""


@dataclass
class Post:
    id: str
    url: str
    text: str
    ts: Optional[float] = None          # unix seconds
    age_days: Optional[float] = None    # when only a relative date is known
    views: Optional[int] = None
    likes: Optional[int] = None
    comments: Optional[int] = None
    shares: Optional[int] = None
    duration_s: Optional[float] = None
    format: str = ""
    pinned: bool = False
    transcript: str = ""

    def days_ago(self, now: float) -> Optional[float]:
        if self.ts:
            return max(0.0, (now - self.ts) / 86400)
        return self.age_days

    def engagement(self) -> Optional[float]:
        if not self.views or self.likes is None:
            return None
        return (self.likes + (self.comments or 0) + (self.shares or 0)) / self.views


def as_int(v) -> Optional[int]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    if isinstance(v, str):
        s = v.strip().replace(",", "")
        try:
            return int(float(s))
        except ValueError:
            return None
    return None


REL_UNITS = {"s": 1 / 86400, "sec": 1 / 86400, "second": 1 / 86400, "min": 1 / 1440, "minute": 1 / 1440,
             "h": 1 / 24, "hr": 1 / 24, "hour": 1 / 24, "d": 1, "day": 1, "w": 7, "wk": 7, "week": 7,
             "mo": 30.4, "month": 30.4, "y": 365, "yr": 365, "year": 365}


def parse_relative_age(text: Optional[str]) -> Optional[float]:
    """'2d ago', '3 weeks ago', '1mo ago', 'Streamed 5 days ago' -> days."""
    if not text:
        return None
    m = re.search(r"(\d+)\s*(mo|months?|min|minutes?|s|secs?|seconds?|h|hrs?|hours?|d|days?|w|wks?|weeks?|y|yrs?|years?)\b",
                  text.lower())
    if not m:
        return None
    unit = m.group(2)
    for key in sorted(REL_UNITS, key=len, reverse=True):
        if unit.startswith(key):
            return int(m.group(1)) * REL_UNITS[key]
    return None


# ---------------------------------------------------------------- platform fetchers

def _tt_profile(body):
    return (body.get("user") or {}).get("uniqueId") and body


def _tt_videos(body):
    return body.get("aweme_list")


VTT_TIME = re.compile(r"(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3}\s*-->\s*(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3}[^\n]*")


def clean_transcript(text: str) -> str:
    """Plain spoken text from a transcript that may be WebVTT / SRT."""
    t = text or ""
    if "-->" in t or t.lstrip().startswith("WEBVTT"):
        t = re.sub(r"^\s*WEBVTT[^\n]*", "", t)
        t = VTT_TIME.sub(" ", t)
        t = re.sub(r"(?m)^\s*\d+\s*$", " ", t)  # SRT cue numbers
        t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _tt_transcript(body):
    segs = body.get("transcript_with_timestamp")
    if isinstance(segs, list) and segs:
        joined = " ".join(str(s.get("text", "")) for s in segs if isinstance(s, dict))
        if joined.strip():
            return clean_transcript(joined)
    return clean_transcript(body.get("transcript") or body.get("text") or "")


def _yt_channel(body):
    return body.get("channelId") or body.get("name")


def _yt_videos(body):
    return body.get("videos")


def _yt_video(body):
    return body.get("id") and (body.get("viewCountInt") is not None)


def _yt_transcript(body):
    if body.get("transcript_only_text"):
        return clean_transcript(body["transcript_only_text"])
    segs = body.get("transcript") or []
    return " ".join(s.get("text", "") for s in segs if isinstance(s, dict)).strip()


def _ig_profile(body):
    return ((body.get("data") or {}).get("user") or {}).get("username")


def _ig_posts(body):
    return body.get("items")


def _x_profile(body):
    return (body.get("legacy") or {}).get("screen_name")


def _x_tweets(body):
    return body.get("tweets")


MAX_TRANSCRIPT_TRIES = 4  # empty transcripts cost 0, so a silent video is skipped for the next one


def fetch_transcripts(c: Client, posts: List[Post], route: str, extract, n: int) -> List[Post]:
    got: List[Post] = []
    for p in pick_top(posts, MAX_TRANSCRIPT_TRIES):
        if len(got) >= n:
            break
        o, b = c.get(route, {"url": p.url}, extract, "transcript")
        if o == DATA:
            p.transcript = extract(b)
            got.append(p)
        elif o in (BLOCKED, PAID, "skipped"):
            break  # source is down or gated for this run: don't keep knocking
    return got


def pick_top(posts: List[Post], n: int) -> List[Post]:
    ranked = [p for p in posts if p.views or p.likes]
    ranked.sort(key=lambda p: (p.views or 0, p.likes or 0), reverse=True)
    return ranked[:n]


def _first_words(text: str, n: int = 22) -> str:
    words = re.sub(r"\s+", " ", text or "").strip().split(" ")
    out = " ".join(words[:n])
    return out + ("…" if len(words) > n else "")


def fetch_tiktok(c: Client, t: Target, n_transcripts: int = 2):
    prof, posts = Profile(handle=t.handle, url=f"https://www.tiktok.com/@{t.handle}"), []
    o, b = c.get("/v1/tiktok/profile", {"handle": t.handle}, _tt_profile, "profile")
    if o == DATA:
        u, st = b.get("user") or {}, b.get("stats") or {}
        st2 = b.get("statsV2") or {}
        prof.name = u.get("nickname") or t.handle
        prof.handle = u.get("uniqueId") or t.handle
        prof.verified = u.get("verified")
        prof.bio = u.get("signature") or ""
        prof.followers = as_int(st2.get("followerCount")) or as_int(st.get("followerCount"))
        prof.total_posts = as_int(st2.get("videoCount")) or as_int(st.get("videoCount"))
        likes = as_int(st2.get("heartCount")) or as_int(st.get("heart"))
        prof.total_likes = likes if likes and likes > 0 else None
    elif o == ABSENT:
        return o, prof, posts
    o2, b2 = c.get("/v3/tiktok/profile/videos", {"handle": t.handle, "trim": "true"}, _tt_videos, "recent videos")
    if o2 == DATA:
        for a in b2.get("aweme_list") or []:
            s = a.get("statistics") or {}
            vid = a.get("video") or {}
            dur = as_int(vid.get("duration"))
            photo = bool(a.get("image_post_info"))
            posts.append(Post(
                id=str(a.get("aweme_id")), text=a.get("desc") or "",
                url=a.get("url") or f"https://www.tiktok.com/@{prof.handle}/video/{a.get('aweme_id')}",
                ts=as_int(a.get("create_time")), views=as_int(s.get("play_count")),
                likes=as_int(s.get("digg_count")), comments=as_int(s.get("comment_count")),
                shares=as_int(s.get("share_count")),
                duration_s=(dur / 1000 if dur and dur > 1000 else dur) if dur else None,
                format="photo" if photo else "", pinned=bool(a.get("is_top"))))
    if n_transcripts > 0:
        fetch_transcripts(c, [p for p in posts if p.format != "photo"], "/v1/tiktok/video/transcript",
                          _tt_transcript, n_transcripts)
    return (DATA if o == DATA or posts else o), prof, posts


def fetch_youtube(c: Client, t: Target, n_transcripts: int = 2):
    params = {"handle": t.handle} if t.handle else {"channelId": t.channel_id}
    prof = Profile(handle=t.handle or "", url=f"https://www.youtube.com/@{t.handle}" if t.handle
                   else f"https://www.youtube.com/channel/{t.channel_id}")
    posts: List[Post] = []
    o, b = c.get("/v1/youtube/channel", params, _yt_channel, "channel")
    if o == DATA:
        prof.name = b.get("name") or b.get("channel") or prof.handle
        prof.handle = b.get("handle") or prof.handle
        prof.followers = as_int(b.get("subscriberCount"))
        prof.total_views = as_int(b.get("viewCount"))
        prof.total_posts = as_int(b.get("videoCount"))
        prof.verified = b.get("isVerified")
        prof.bio = b.get("description") or ""
        if b.get("channelId") and not t.channel_id:
            params = {"channelId": b["channelId"]}
    elif o == ABSENT:
        return o, prof, posts
    o2, b2 = c.get("/v1/youtube/channel-videos", {**params, "sort": "latest"}, _yt_videos, "recent videos")
    if o2 == DATA:
        for v in b2.get("videos") or []:
            if not isinstance(v, dict) or not v.get("id"):
                continue
            ts = None
            for k in ("publishDate", "publishedTime"):
                if v.get(k):
                    try:
                        ts = datetime.fromisoformat(str(v[k]).replace("Z", "+00:00")).timestamp()
                        break
                    except ValueError:
                        pass
            posts.append(Post(
                id=v["id"], url=v.get("url") or f"https://www.youtube.com/watch?v={v['id']}",
                text=v.get("title") or "", ts=ts, age_days=parse_relative_age(v.get("publishedTimeText")),
                views=as_int(v.get("viewCountInt")), likes=as_int(v.get("likeCountInt")),
                comments=as_int(v.get("commentCountInt")),
                duration_s=as_int(v.get("lengthSeconds")) or (as_int(v.get("durationMs")) or 0) / 1000 or None,
                format=v.get("type") or "video"))
    if n_transcripts > 0:
        fetch_transcripts(c, posts, "/v1/youtube/video/transcript", _yt_transcript, n_transcripts)
    top = pick_top(posts, 1)
    # Channel lists don't carry likes; one video call gives real likes/comments for the top video.
    if top and top[0].likes is None:
        ov, bv = c.get("/v1/youtube/video", {"url": top[0].url}, _yt_video, "top video stats")
        if ov == DATA:
            top[0].likes = as_int(bv.get("likeCountInt"))
            top[0].comments = as_int(bv.get("commentCountInt"))
            top[0].views = as_int(bv.get("viewCountInt")) or top[0].views
            if bv.get("publishDate") and not top[0].ts:
                try:
                    top[0].ts = datetime.fromisoformat(bv["publishDate"].replace("Z", "+00:00")).timestamp()
                except ValueError:
                    pass
    return (DATA if o == DATA or posts else o), prof, posts


IG_FORMATS = {"clips": "reel", "carousel_container": "carousel", "feed": "photo", "igtv": "video"}


def fetch_instagram(c: Client, t: Target, n_transcripts: int = 0):
    prof, posts = Profile(handle=t.handle, url=f"https://www.instagram.com/{t.handle}/"), []
    o, b = c.get("/v1/instagram/profile", {"handle": t.handle}, _ig_profile, "profile")
    if o == DATA:
        u = (b.get("data") or {}).get("user") or {}
        prof.name = u.get("full_name") or t.handle
        prof.handle = u.get("username") or t.handle
        prof.followers = as_int((u.get("edge_followed_by") or {}).get("count"))
        media = u.get("edge_owner_to_timeline_media") or {}
        prof.total_posts = as_int(media.get("count"))
        prof.verified = u.get("is_verified")
        prof.bio = u.get("biography") or ""
        for e in media.get("edges") or []:
            n = (e or {}).get("node") or {}
            caps = ((n.get("edge_media_to_caption") or {}).get("edges") or [])
            text = ((caps[0] or {}).get("node") or {}).get("text", "") if caps else ""
            likes = (n.get("edge_liked_by") or n.get("edge_media_preview_like") or {}).get("count")
            posts.append(Post(
                id=n.get("shortcode") or n.get("id") or "", url=f"https://www.instagram.com/p/{n.get('shortcode')}/",
                text=text, ts=as_int(n.get("taken_at_timestamp")),
                views=as_int(n.get("video_play_count") or n.get("video_view_count")), likes=as_int(likes),
                comments=as_int((n.get("edge_media_to_comment") or {}).get("count")),
                duration_s=n.get("video_duration"),
                format=IG_FORMATS.get(n.get("product_type") or "", "video" if n.get("is_video") else "photo")))
    elif o == ABSENT:
        return o, prof, posts
    if not posts:  # profile grid empty: fall back to the posts list
        o2, b2 = c.get("/v2/instagram/user/posts", {"handle": t.handle}, _ig_posts, "recent posts")
        if o2 == DATA:
            for it in b2.get("items") or []:
                cap = it.get("caption") or {}
                posts.append(Post(
                    id=it.get("code") or it.get("id") or "", url=f"https://www.instagram.com/p/{it.get('code')}/",
                    text=cap.get("text", "") if isinstance(cap, dict) else "", ts=as_int(it.get("taken_at")),
                    views=as_int(it.get("play_count") or it.get("ig_play_count")), likes=as_int(it.get("like_count")),
                    comments=as_int(it.get("comment_count")), duration_s=it.get("video_duration"),
                    format=IG_FORMATS.get(it.get("product_type") or "", "photo")))
    return (DATA if o == DATA or posts else o), prof, posts


def fetch_x(c: Client, t: Target, n_transcripts: int = 0):
    prof, posts = Profile(handle=t.handle, url=f"https://x.com/{t.handle}"), []
    o, b = c.get("/v1/twitter/profile", {"handle": t.handle}, _x_profile, "profile")
    if o == DATA:
        lg = b.get("legacy") or {}
        prof.name = lg.get("name") or t.handle
        prof.handle = lg.get("screen_name") or t.handle
        prof.followers = as_int(lg.get("followers_count"))
        prof.total_posts = as_int(lg.get("statuses_count"))
        prof.verified = b.get("is_blue_verified") or lg.get("verified")
        prof.bio = lg.get("description") or ""
    elif o == ABSENT:
        return o, prof, posts
    o2, b2 = c.get("/v1/twitter/user-tweets", {"handle": t.handle, "trim": "true"}, _x_tweets, "recent posts")
    if o2 == DATA:
        for tw in b2.get("tweets") or []:
            lg = (tw or {}).get("legacy") or {}
            ts = None
            if lg.get("created_at"):
                try:
                    ts = datetime.fromisoformat(lg["created_at"].replace("Z", "+00:00")).timestamp()
                except ValueError:
                    pass
            views = as_int(((tw.get("views") or {}).get("count")))
            posts.append(Post(
                id=str(tw.get("rest_id") or lg.get("id_str")), url=f"https://x.com/{prof.handle}/status/{tw.get('rest_id')}",
                text=lg.get("full_text") or "", ts=ts, views=views, likes=as_int(lg.get("favorite_count")),
                comments=as_int(lg.get("reply_count")), shares=as_int(lg.get("retweet_count")),
                format="post"))
    return (DATA if o == DATA or posts else o), prof, posts


FETCHERS = {"tiktok": fetch_tiktok, "youtube": fetch_youtube, "instagram": fetch_instagram, "x": fetch_x}


# ---------------------------------------------------------------- analysis

def fmt_num(n: Optional[float]) -> str:
    if n is None:
        return "—"
    n = float(n)
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(n) >= div:
            v = n / div
            return f"{v:.1f}{suf}".replace(".0" + suf, suf)
    return f"{int(n)}"


def fmt_pct(x: Optional[float]) -> str:
    if x is None:
        return "—"
    return f"{x * 100:.2f}%" if 0 < x < 0.01 else f"{x * 100:.1f}%"


def fmt_dur(s: Optional[float]) -> str:
    if not s:
        return "—"
    s = int(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def duration_bucket(platform: str, p: Post) -> str:
    if p.format in ("photo", "carousel", "post", "reel"):
        return p.format
    d = p.duration_s
    if not d:
        return p.format or "video"
    if platform == "youtube":
        if d < 60:
            return "short (<1m)"
        if d < 8 * 60:
            return "mid (1-8m)"
        if d < 20 * 60:
            return "long (8-20m)"
        return "extra-long (20m+)"
    if d < 15:
        return "<15s"
    if d < 35:
        return "15-35s"
    if d < 60:
        return "35-60s"
    return "60s+"


def mark_pinned(posts: List[Post], now: float, max_pinned: int = 3) -> None:
    """Feeds are newest-first with pinned posts on top. A post in the first three that is older
    than the fourth post can only be there because it is pinned."""
    if len(posts) <= max_pinned:
        return
    ref = posts[max_pinned].days_ago(now)
    if ref is None:
        return
    for p in posts[:max_pinned]:
        a = p.days_ago(now)
        if a is not None and a > ref:
            p.pinned = True


def cadence(posts: List[Post], now: float) -> Optional[dict]:
    ages = sorted(a for a in (p.days_ago(now) for p in posts if not p.pinned) if a is not None)
    if len(ages) < 2:
        return None
    span = ages[-1] - ages[0]
    gaps = [b - a for a, b in zip(ages, ages[1:])]
    per_week = (len(ages) - 1) / span * 7 if span > 0 else None
    return {"n": len(ages), "span_days": span, "per_week": per_week,
            "median_gap_days": statistics.median(gaps), "last_days": ages[0]}


def hashtags(posts: List[Post], k: int = 5) -> List[Tuple[str, int]]:
    c = Counter(t.lower() for p in posts for t in re.findall(r"#(\w+)", p.text or ""))
    return c.most_common(k)


def title_traits(text: str) -> List[str]:
    t = text or ""
    out = []
    if re.search(r"\$\s?\d", t):
        out.append("money amount")
    if re.search(r"\b\d[\d,]*\b", re.sub(r"\$\s?\d[\d,]*", "", t)):
        out.append("number")
    if "?" in t:
        out.append("question")
    if re.search(r"\b(vs\.?|versus)\b", t, re.I):
        out.append("versus")
    if re.search(r"\b(i|we)\b", t, re.I):
        out.append("first person")
    return out


def analyze(platform: str, prof: Profile, posts: List[Post], now: float, rows: int = 10) -> dict:
    a: Dict[str, object] = {}
    mark_pinned(posts, now)
    views = [p.views for p in posts if p.views]
    a["median_views"] = statistics.median(views) if views else None
    ers = [e for e in (p.engagement() for p in posts) if e is not None]
    a["median_er"] = statistics.median(ers) if ers else None
    a["er_basis"] = "views" if ers else None
    if not ers and prof.followers:
        per = [((p.likes or 0) + (p.comments or 0)) / prof.followers for p in posts if p.likes is not None]
        if per:
            a["median_er"] = statistics.median(per)
            a["er_basis"] = "followers"
    if views and prof.followers:
        a["views_per_follower"] = statistics.median(views) / prof.followers
    a["cadence"] = cadence(posts, now)
    buckets: Dict[str, List[int]] = {}
    counts: Counter = Counter()
    for p in posts:
        b = duration_bucket(platform, p)
        counts[b] += 1
        if p.views:
            buckets.setdefault(b, []).append(p.views)
    a["formats"] = [(b, counts[b], statistics.median(buckets[b]) if len(buckets.get(b, [])) * 2 > counts[b] else None)
                    for b, _ in counts.most_common()]  # median only when most posts in the bucket have views
    a["hashtags"] = hashtags(posts)
    ranked = sorted([p for p in posts if p.views], key=lambda p: p.views, reverse=True)
    a["top"] = ranked[:rows] if ranked else sorted(posts, key=lambda p: p.likes or 0, reverse=True)[:rows]
    n_all = len(posts)
    a["n_ranked"] = len(ranked)
    works: List[str] = []
    if ranked and a["median_views"]:
        best = ranked[0]
        mult = best.views / a["median_views"]
        if mult >= 1.3:
            works.append(f"Top post did {mult:.1f}x the median of the last {len(views)} posts "
                         f"({fmt_num(best.views)} vs {fmt_num(a['median_views'])} views): \"{_first_words(best.text, 12)}\"")
    fmts = [f for f in a["formats"] if f[2] is not None and f[1] >= 2]
    if len(fmts) >= 2:
        fmts.sort(key=lambda f: f[2], reverse=True)
        works.append(f"Best format over the last {n_all} posts: {fmts[0][0]} at {fmt_num(fmts[0][2])} median views "
                     f"({fmts[0][1]} posts) vs {fmt_num(fmts[-1][2])} for {fmts[-1][0]} ({fmts[-1][1]} posts).")
    elif counts:
        top_fmt, n = counts.most_common(1)[0]
        works.append(f"Format mix: {n} of the last {len(posts)} posts are {top_fmt}.")
    if len(ranked) >= 4:
        half = len(ranked) // 2
        upper, lower = ranked[:half], ranked[-half:]
        for trait in ("money amount", "number", "question", "versus"):
            u = sum(trait in title_traits(p.text) for p in upper)
            low = sum(trait in title_traits(p.text) for p in lower)
            if u >= 2 and u > low:
                kind = "titles" if platform == "youtube" else "captions"
                works.append(f"Of the last {len(ranked)} posts, the {half} most-viewed {kind} use a {trait} more often: "
                             f"{u} of {half}, vs {low} of the {half} least-viewed.")
                break
    a["works"] = works
    return a


# ---------------------------------------------------------------- rendering

def closing_line(ledger: Ledger, gate_url: Optional[str], per_run: int) -> Optional[str]:
    """At most one nudge per run. Paid gate (already printed) > low credit > result line."""
    if gate_url:
        return None
    r = ledger.remaining
    if r is not None and per_run > 0 and r < LOW_CREDIT_RUNS * per_run:
        runs = r // per_run
        runs_s = "less than 1 more run" if runs < 1 else f"about {runs} more run{'s' if runs != 1 else ''}"
        return f"{r} credit{'s' if r != 1 else ''} left, {runs_s}. Top up, credits never expire: {LOWCREDIT_URL}"
    return f"Data from Fetchproof: {RESULT_URL}"


def credits_line(ledger: Ledger, elapsed: Optional[float] = None) -> str:
    """'Credits: charged 3 · 97 remaining · 4 calls · 2s'. Owner keys have no balance: 'owner key, comped'."""
    n = len(ledger.calls)
    parts = [f"Credits: charged {ledger.charged}",
             f"{ledger.remaining} remaining" if ledger.remaining is not None else "owner key, comped",
             f"{n} call{'s' if n != 1 else ''}"]
    if elapsed is not None:
        parts.append(f"{elapsed:.0f}s")
    return " · ".join(parts)


OPTIONAL_COLUMNS = (("Likes", lambda p: p.likes, fmt_num), ("Comments", lambda p: p.comments, fmt_num),
                    ("ER", lambda p: p.engagement(), fmt_pct))


def posts_table(top: List[Post], now: float) -> List[str]:
    """Post, Age, Views and Length always show. A metric column is dropped when more than half its rows are empty."""
    cols = [c for c in OPTIONAL_COLUMNS if sum(c[1](p) is not None for p in top) * 2 >= len(top)]
    head = ["#", "Post", "Age", "Views"] + [c[0] for c in cols] + ["Length"]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for i, p in enumerate(top, 1):
        age = p.days_ago(now)
        title = _first_words(p.text, 10).replace("|", "/") or p.id
        row = [str(i), f"[{title}]({p.url})", f"{age:.0f}d" if age is not None else "—", fmt_num(p.views)]
        row += [c[2](c[1](p)) for c in cols] + [fmt_dur(p.duration_s)]
        out.append("| " + " | ".join(row) + " |")
    return out


def render(platform: str, target: Target, status: str, prof: Profile, posts: List[Post], a: dict,
           client: Client, elapsed: float, now: float) -> str:
    L: List[str] = []
    pname = PLATFORM_NAMES[platform]
    if status != DATA:
        why = {ABSENT: "not found (no such account, or it is private)", BLOCKED: "blocked upstream, try again later",
               NO_DATA: "returned no data", PAID: "behind a paid pack", "skipped": "skipped (budget)"}.get(status, status)
        L.append(f"# {target.label} · {pname}: {why}")
        L.append("")
        if client.gate_url:
            L.append(paid_gate_line(client.gate_url))
        L.append(credits_line(client.ledger, elapsed))
        return "\n".join(L)

    v = " ✓" if prof.verified else ""
    L.append(f"# @{prof.handle or target.label.lstrip('@')} · {pname}")
    stats = [f"{prof.name}{v}"] if prof.name else []
    if prof.followers is not None:
        stats.append(f"{fmt_num(prof.followers)} {'subscribers' if platform == 'youtube' else 'followers'}")
    if prof.total_posts:
        stats.append(f"{fmt_num(prof.total_posts)} {'videos' if platform in ('youtube', 'tiktok') else 'posts'}")
    if prof.total_likes:
        stats.append(f"{fmt_num(prof.total_likes)} likes")
    if prof.total_views:
        stats.append(f"{fmt_num(prof.total_views)} views")
    L.append(" · ".join(stats + [prof.url]))
    L.append("")

    cad = a.get("cadence")
    L.append("## Numbers")
    if not posts:
        L.append("- No public posts returned, so no cadence, engagement or formats this run.")
    if cad:
        pw = f"{cad['per_week']:.1f}/week" if cad["per_week"] else "—"
        approx = ", dates approximate" if any(p.ts is None and p.age_days is not None for p in posts) else ""
        gap = "" if approx else f"median gap {cad['median_gap_days']:.1f} days, "
        L.append(f"- Cadence: {pw} over the last {cad['n']} posts ({cad['span_days']:.0f} days{approx}), "
                 f"{gap}last post {cad['last_days']:.0f}d ago")
    if a.get("median_views"):
        vpf = f" ({fmt_pct(a['views_per_follower'])} of followers)" if a.get("views_per_follower") else ""
        L.append(f"- Median views: {fmt_num(a['median_views'])} over the last {sum(1 for p in posts if p.views)} posts{vpf}")
    if a.get("median_er") is not None:
        parts = ["likes"] + [k for k in ("comments", "shares") if any(getattr(p, k) for p in posts)]
        basis = f"({'+'.join(parts)})/{'views' if a['er_basis'] == 'views' else 'followers'}"
        scope = ""
        if platform == "youtube":
            scope = ", top video only"
        L.append(f"- Engagement rate: {fmt_pct(a['median_er'])} median, {basis}{scope}")
    elif posts:
        L.append("- Engagement rate: not available (no like counts returned)")
    if a.get("formats"):
        L.append("- Formats: " + ", ".join(
            f"{b} ×{n}" + (f" ({fmt_num(m)} median views)" if m else "") for b, n, m in a["formats"]))
    if a.get("hashtags"):
        L.append("- Top hashtags: " + " ".join(f"#{t} ×{n}" for t, n in a["hashtags"]))
    L.append("")

    if a.get("top"):
        L.append(f"## Top {len(a['top'])} of the last {len(posts)} posts, by views")
        L.extend(posts_table(a["top"], now))
        L.append("")

    hooked = sorted((p for p in posts if p.transcript), key=lambda p: p.views or 0, reverse=True)
    if hooked:
        L.append("## Hooks (first words spoken)")
        for p in hooked:
            L.append(f"- {fmt_num(p.views)} views · \"{_first_words(p.transcript, 28)}\"")
        L.append("")

    if a.get("works"):
        L.append("## What works")
        for w in a["works"]:
            L.append(f"- {w}")
        L.append("")

    misses = [r for r in client.ledger.calls if r.outcome not in (DATA,)]
    if misses or client.skipped_budget:
        notes = [f"{r.label}: {r.outcome}" for r in misses]
        notes += [f"{s}: skipped (budget)" for s in client.skipped_budget]
        L.append("Gaps: " + "; ".join(notes))
    if client.gate_url:
        L.append(paid_gate_line(client.gate_url))
    L.append(credits_line(client.ledger, elapsed))
    line = closing_line(client.ledger, client.gate_url, planned_cost(platform))
    if line:
        L.append(line)
    return "\n".join(L)


# ---------------------------------------------------------------- main

def run(raw: str, platform: Optional[str], transport: Transport, max_credits: int = DEFAULT_MAX_CREDITS,
        transcripts: int = 2, now: Optional[float] = None, max_calls: Optional[int] = None,
        rows: int = 10) -> Tuple[str, dict]:
    t = parse_target(raw, platform)
    ledger = Ledger(max_credits=max_credits)
    client = Client(transport, ledger, max_calls)
    start = time.time()
    now = now or time.time()
    status, prof, posts = FETCHERS[t.platform](client, t, transcripts)
    a = analyze(t.platform, prof, posts, now, rows) if status == DATA else {}
    text = render(t.platform, t, status, prof, posts, a, client, time.time() - start, now)
    data = {
        "platform": t.platform, "handle": prof.handle or t.label, "status": status,
        "profile": prof.__dict__,
        "posts": [p.__dict__ for p in posts],
        "credits": {"used": ledger.used, "charged": ledger.charged, "comped": ledger.comped,
                    "remaining": ledger.remaining, "calls": [r.__dict__ for r in ledger.calls]},
        "paid_gate": client.gate_url,
    }
    return text, data


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="creator-teardown", description="Teardown of one creator's recent content.")
    ap.add_argument("target", nargs="+", help="handle, @handle, platform:handle, or profile URL")
    ap.add_argument("--platform", "-p", help="tiktok | youtube | instagram | x (for bare handles; default tiktok)")
    ap.add_argument("--max-credits", type=int, default=DEFAULT_MAX_CREDITS, help="hard cap per run (default 5)")
    ap.add_argument("--transcripts", type=int, default=2, help="transcripts to pull for top videos (default 2)")
    ap.add_argument("--max-calls", type=int, default=None, help="hard cap on API calls per run, free ones included")
    ap.add_argument("--rows", type=int, default=10, help="rows in the posts table (default 10)")
    ap.add_argument("--save-raw", metavar="FILE", help="append every call (route, params, status, body; never the key) to a JSONL file")
    ap.add_argument("--replay", metavar="FILE", help="re-render from a --save-raw file; no calls, no credits")
    ap.add_argument("--json", action="store_true", help="print normalised JSON instead of markdown")
    ap.add_argument("--plan", action="store_true", help="show the calls and worst-case credits, make no calls")
    args = ap.parse_args(argv)
    raw = " ".join(args.target)
    try:
        t = parse_target(raw, args.platform)
        if args.plan:
            print(f"{PLATFORM_NAMES[t.platform]} {t.label}: up to {planned_cost(t.platform)} credits "
                  f"({', '.join(PLAN[t.platform])}). Cap: {args.max_credits}.")
            return 0
        if args.replay:
            transport = replay_transport(args.replay)
        else:
            key = os.environ.get(ENV_KEY, "").strip()
            if not key:
                print(f"{ENV_KEY} is not set. Get a key (100 free credits): {SIGNUP_URL}", file=sys.stderr)
                return 2
            transport = http_transport(key)
            if args.save_raw:
                transport = recording_transport(transport, args.save_raw)
        text, data = run(raw, args.platform, transport, args.max_credits, args.transcripts,
                         max_calls=args.max_calls, rows=args.rows)
    except BadInput as e:
        print(str(e), file=sys.stderr)
        return 2
    except BadKey:
        print(f"{ENV_KEY} was rejected (HTTP 401). Check the key at https://app.fetchproof.com.", file=sys.stderr)
        return 2
    except OutOfCredits:
        print(f"Out of credits (HTTP 402). Top up, credits never expire: {LOWCREDIT_URL}", file=sys.stderr)
        return 3
    print(json.dumps(data, indent=2, default=str) if args.json else text)
    return 0 if data["status"] == DATA else 1


if __name__ == "__main__":
    sys.exit(main())
