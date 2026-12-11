#!/usr/bin/env python3
"""link-in-bio: every link on one or more Linktree pages, sorted into socials,
contact, shop, newsletter and possible brand deals.

Standard library only. Needs FETCHPROOF_API_KEY. Data from https://api.fetchproof.com.

    python3 link_in_bio.py jeffnippard                       # one page
    python3 link_in_bio.py https://linktr.ee/mkbhd emmachamberlain
    python3 link_in_bio.py --file creators.txt --csv         # a list, one handle or URL per line
    python3 link_in_bio.py --file creators.txt --plan        # calls + worst-case credits, spends nothing
"""
import argparse
import collections
import csv
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.0"
API_BASE = "https://api.fetchproof.com"
USER_AGENT = "fetchproof-skill/%s (link-in-bio)" % VERSION
ENV_KEY = "FETCHPROOF_API_KEY"
ROUTE = "/v1/linktree"

UTM = {"utm_source": "fetchproof-skill", "utm_medium": "skill"}


def site_url(path, content):
    return "https://fetchproof.com%s?%s" % (path, urllib.parse.urlencode(dict(UTM, utm_content=content)))


RESULT_URL = site_url("/", "result")
LOWCREDIT_URL = site_url("/pricing", "lowcredit")
SIGNUP_URL = "https://app.fetchproof.com/?" + urllib.parse.urlencode(dict(UTM, utm_content="link-in-bio"))

DEFAULT_MAX_CREDITS = 10
ABSOLUTE_MAX_CREDITS = 50
MAX_PAGES = 50
LOW_CREDIT = 25

USERNAME = re.compile(r"^[A-Za-z0-9._-]{1,60}$")

SOCIAL = {
    "youtube.com": "YouTube", "youtu.be": "YouTube", "instagram.com": "Instagram", "tiktok.com": "TikTok",
    "twitter.com": "X", "x.com": "X", "facebook.com": "Facebook", "twitch.tv": "Twitch",
    "threads.net": "Threads", "threads.com": "Threads", "snapchat.com": "Snapchat", "linkedin.com": "LinkedIn",
    "pinterest.com": "Pinterest", "discord.gg": "Discord", "discord.com": "Discord", "bsky.app": "Bluesky",
    "reddit.com": "Reddit", "kick.com": "Kick",
}
AUDIO = ("spotify.com", "podcasts.apple.com", "music.apple.com", "pca.st", "pod.link", "iheart.com",
         "tunein.com", "soundcloud.com", "podcasts.google.com", "overcast.fm", "deezer.com", "bandcamp.com",
         "audible.com", "music.amazon.com")
NEWSLETTER = ("substack.com", "beehiiv.com", "convertkit.com", "kit.com", "mailchi.mp", "buttondown.email",
              "buttondown.com", "ghost.io", "flodesk.com")
STOREFRONT = ("stan.store", "gumroad.com", "patreon.com", "kajabi.com", "teachable.com", "ko-fi.com",
              "buymeacoffee.com", "etsy.com", "bonfire.com", "teespring.com", "spring.com", "fourthwall.com",
              "skool.com", "podia.com", "thinkific.com", "onlyfans.com", "fanfix.io", "cameo.com")
AFFILIATE = ("amazon.com/shop", "amzn.to", "liketoknow.it", "shopltk.com", "ltk.app", "shopmy.us",
             "howl.link", "rstyle.me", "go.magik.ly", "geni.us", "collabs.shop", "refer", "affiliate",
             "partner", "ref=", "aff=", "discount=", "promo=", "?code=", "&code=")
BOOKING = ("calendly.com", "cal.com", "tidycal.com", "acuityscheduling.com", "savvycal.com", "koalendar.com")

PROMO_WORDS = re.compile(r"(\buse (my )?code\b|\bcode\b\s*[:\"']?[A-Z0-9]{3,}|\d+\s?% ?off|\bdiscount\b|\bfree trial\b"
                         r"|\bsponsor|\bpartner|\baffiliate|\bpromo\b|\bdeal\b|\bsave \$?\d)", re.I)
CONTACT_WORDS = re.compile(r"(business|inquir|enquir|booking|bookings|management|\bmgmt\b|contact|get in touch"
                           r"|press kit|media kit|collab|work with me|brand deals?)", re.I)
NEWSLETTER_WORDS = re.compile(r"newsletter|mailing list|subscribe to my email", re.I)
SHOP_WORDS = re.compile(r"\b(shop|store|merch|buy|program|course|ebook|e-book|book|preset|template|app)\b", re.I)

CATEGORY_ORDER = ["contact", "deal", "shop", "newsletter", "social", "audio", "other"]
CATEGORY_LABEL = {"contact": "Contact / booking", "deal": "Possible brand deals", "shop": "Own shop and products",
                  "newsletter": "Newsletter", "social": "Socials", "audio": "Podcast / music", "other": "Other links"}


class LinkError(Exception):
    pass


class BadInput(LinkError):
    pass


class BadKey(LinkError):
    pass


class OutOfCredits(LinkError):
    pass


# ---------------------------------------------------------------- input

def page_url(raw):
    s = (raw or "").strip().strip(",")
    if not s or s.startswith("#"):
        return None
    if s.startswith("@"):
        s = s[1:]
    if "linktr.ee" in s.lower():
        if not s.lower().startswith("http"):
            s = "https://" + s
        parts = urllib.parse.urlsplit(s)
        name = parts.path.strip("/").split("/")[0]
        if parts.netloc.lower().replace("www.", "") != "linktr.ee" or not USERNAME.match(name or ""):
            raise BadInput("Not a Linktree page URL: %s" % raw)
        return "https://linktr.ee/%s" % name
    if s.lower().startswith("http"):
        raise BadInput("Only linktr.ee pages are supported right now: %s" % raw)
    if not USERNAME.match(s):
        raise BadInput("Not a Linktree username: %s" % raw)
    return "https://linktr.ee/%s" % s


def collect_inputs(args):
    raw = list(args.pages or [])
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            raw.extend(line for line in f.read().splitlines())
    urls, seen = [], set()
    for r in raw:
        for piece in re.split(r"[\s,]+", r.strip()) if r.strip() and not r.strip().startswith("#") else []:
            u = page_url(piece)
            if u and u.lower() not in seen:
                seen.add(u.lower())
                urls.append(u)
    if not urls:
        raise BadInput("Give at least one Linktree username or https://linktr.ee/... URL.")
    if len(urls) > MAX_PAGES:
        raise BadInput("At most %d pages per run (got %d). Split the list." % (MAX_PAGES, len(urls)))
    return urls


# ---------------------------------------------------------------- http

def http_get(api_key, route, params, timeout=60.0):
    qs = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    req = urllib.request.Request("%s%s?%s" % (API_BASE, route, qs), headers={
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
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    def get(route, params):
        key = "%s?url=%s" % (route, params.get("url"))
        status, body = data.get(key, [404, {"success": False, "error": "not_found"}])
        return status, body
    return get


def save_raw(path, raw):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f, indent=1, ensure_ascii=False)


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- classify

def host_of(url):
    try:
        h = urllib.parse.urlsplit(url).netloc.lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def host_match(host, domains):
    return any(host == d or host.endswith("." + d) for d in domains)


def _stem(host):
    parts = host.split(".")
    return parts[-2] if len(parts) >= 2 else host


def _common(a, b, n):
    a, b = a.lower(), b.lower()
    return any(a[i:i + n] in b for i in range(0, max(0, len(a) - n + 1)))


def own_domain(host, username, counts):
    """A domain the creator most likely owns: it shares 6+ letters with the handle,
    or it shows up on 2+ links and isn't a known platform."""
    if not host or host_match(host, SOCIAL) or host_match(host, AUDIO) or host == "linktr.ee":
        return False
    stem = re.sub(r"[^a-z0-9]", "", _stem(host))
    user = re.sub(r"[^a-z0-9]", "", (username or "").lower())
    if len(stem) >= 6 and len(user) >= 6 and (_common(stem, user, 6) or _common(user, stem, 6)):
        return True
    return counts.get(host, 0) >= 2


def classify(link, username, counts):
    url, title = link.get("url") or "", link.get("title") or ""
    host = host_of(url)
    low = url.lower()
    if low.startswith("mailto:") or host_match(host, BOOKING) or CONTACT_WORDS.search(title):
        return "contact"
    if NEWSLETTER_WORDS.search(title) or host_match(host, NEWSLETTER):
        return "newsletter"
    if any(a in low for a in AFFILIATE) or PROMO_WORDS.search(title):
        return "deal"
    social = next((v for k, v in SOCIAL.items() if host == k or host.endswith("." + k)), None)
    if social:
        return "social"
    if host_match(host, AUDIO):
        return "audio"
    if host_match(host, STOREFRONT) or own_domain(host, username, counts):
        return "shop"
    if SHOP_WORDS.search(title) and not host_match(host, ("linktr.ee",)):
        return "shop"
    return "other"


def clean_title(t):
    t = re.sub(r"[˗ˏˋ´ˎ]+", " ", t or "")
    return re.sub(r"\s+", " ", t).strip() or "(untitled)"


def normalise(body, url):
    username = body.get("username") or url.rsplit("/", 1)[-1]
    raw_links = [l for l in body.get("links") or [] if (l.get("url") or "").strip()]
    counts = collections.Counter(host_of(l.get("url")) for l in raw_links)
    links, seen = [], set()
    for l in raw_links:
        u = l["url"].strip()
        if u in seen:
            continue
        seen.add(u)
        cat = classify(l, username, counts)
        links.append({"category": cat, "title": clean_title(l.get("title")), "url": u,
                      "domain": host_of(u) or ("email" if u.lower().startswith("mailto:") else ""),
                      "type": l.get("type") or ""})
    socials = {}
    for field, label in (("youtube", "YouTube"), ("instagram", "Instagram"), ("tiktok", "TikTok"),
                         ("spotify", "Spotify"), ("soundcloud", "SoundCloud"), ("apple_music", "Apple Music")):
        if body.get(field):
            socials[label] = body[field]
    for l in links:
        if l["category"] == "social":
            label = next((v for k, v in SOCIAL.items() if l["domain"] == k or l["domain"].endswith("." + k)), None)
            if label and label not in socials:
                socials[label] = l["url"]
    email = body.get("email_address")
    if not email:
        m = next((l["url"] for l in links if l["url"].lower().startswith("mailto:")), None)
        email = m[7:].split("?")[0] if m else None
    return {"page": url, "username": username, "description": (body.get("description") or "").strip(),
            "verticals": body.get("verticals") or [], "email": email, "socials": socials, "links": links}


# ---------------------------------------------------------------- run

def plan_lines(urls, cap, fresh):
    n = min(len(urls), cap)
    lines = ["Plan: %d Linktree page%s, 1 call each." % (len(urls), "" if len(urls) == 1 else "s"),
             "Worst case: %d credit%s (cap %d)." % (n, "" if n == 1 else "s", cap)]
    if not fresh:
        lines.append("Pages fetched in the last 7 days come from cache for 0 credits, so the real cost is usually lower.")
    if len(urls) > cap:
        lines.append("Only the first %d fit under --max-credits %d; raise it to fetch all %d." % (cap, cap, len(urls)))
    return lines


def fetch_all(get, urls, cap, fresh, raw=None):
    pages, gaps = [], []
    charged, remaining = 0, None
    for i, url in enumerate(urls):
        if charged >= cap:
            gaps.append("%s: skipped, credit cap %d reached" % (url, cap))
            continue
        params = {"url": url}
        if not fresh:
            params["cache_max_age"] = "7d"
        status, body = get(ROUTE, params)
        body = body if isinstance(body, dict) else {}
        if raw is not None:
            raw["%s?url=%s" % (ROUTE, url)] = [status, body]
        charged += _int(body.get("credits_charged")) or 0
        if _int(body.get("credits_remaining")) is not None:
            remaining = _int(body.get("credits_remaining"))
        if status == 200 and body.get("success", True):
            pages.append(normalise(body, url))
        elif status in (401, 403):
            raise BadKey("The API key was rejected (HTTP %d). Check %s." % (status, ENV_KEY))
        elif status == 402:
            gaps.extend("%s: skipped, out of credits" % u for u in urls[i:])
            return pages, gaps, charged, 0 if remaining is None else remaining, True
        elif status == 404:
            gaps.append("%s: no Linktree page found" % url)
        else:
            err = body.get("error") or body.get("message") or "request failed"
            gaps.append("%s: HTTP %s, %s" % (url, status, err))
    return pages, gaps, charged, remaining, False


def render_page(p):
    out = ["## @%s (%s)" % (p["username"], p["page"].replace("https://", ""))]
    if p["description"]:
        out.append("> " + p["description"].replace("\n", " ")[:200])
    facts = ["%d links" % len(p["links"])]
    if p["verticals"]:
        facts.append("category: " + ", ".join(p["verticals"]))
    facts.append("public email: " + (p["email"] or "none listed"))
    out.append(". ".join(facts) + ".")
    if p["socials"]:
        out.append("Socials: " + ", ".join("%s %s" % (k, v) for k, v in p["socials"].items()))
    by_cat = collections.defaultdict(list)
    for l in p["links"]:
        by_cat[l["category"]].append(l)
    for cat in CATEGORY_ORDER:
        if cat == "social" or not by_cat.get(cat):
            continue
        out.append("\n**%s**\n" % CATEGORY_LABEL[cat])
        out.append("| Title | Link |\n|---|---|")
        for l in by_cat[cat]:
            out.append("| %s | %s |" % (l["title"].replace("|", "/"), l["url"]))
    return "\n".join(out)


def render(pages, gaps, charged, remaining):
    out = ["# Link in bio: %d page%s" % (len(pages), "" if len(pages) == 1 else "s"), ""]
    if len(pages) > 1:
        out.append("| Page | Email | Socials | Shop | Possible deals | Links |\n|---|---|---|---:|---:|---:|")
        for p in pages:
            c = collections.Counter(l["category"] for l in p["links"])
            out.append("| @%s | %s | %s | %d | %d | %d |" % (
                p["username"], p["email"] or "-", ", ".join(p["socials"]) or "-",
                c["shop"], c["deal"], len(p["links"])))
        shared = collections.defaultdict(set)
        for p in pages:
            for l in p["links"]:
                if l["category"] == "deal" and l["domain"]:
                    shared[l["domain"]].add(p["username"])
        repeat = {d: s for d, s in shared.items() if len(s) > 1}
        if repeat:
            out.append("\nDeal domains on more than one page: " + "; ".join(
                "%s (%s)" % (d, ", ".join("@" + u for u in sorted(s))) for d, s in sorted(repeat.items())))
        out.append("")
    for p in pages:
        out.append(render_page(p))
        out.append("")
    out.append("\"Possible brand deals\" is a guess from link titles and URLs (codes, % off, free trials, affiliate links). Check them by hand.")
    if gaps:
        out.append("Gaps: " + "; ".join(gaps))
    out.append(credit_line(charged, remaining))
    return "\n".join(out)


def credit_line(charged, remaining):
    used = "Credits used: %d" % charged
    if remaining is not None:
        used += ", %d remaining" % remaining
        if remaining < LOW_CREDIT:
            return used + ". Running low: %s" % LOWCREDIT_URL
    return used + ". Data from Fetchproof: %s" % RESULT_URL


def to_csv(pages):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["page", "username", "email", "category", "title", "url", "domain"])
    for p in pages:
        for l in p["links"]:
            w.writerow([p["page"], p["username"], p["email"] or "", l["category"], l["title"], l["url"], l["domain"]])
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sort the links on Linktree pages into socials, contact, shop and possible brand deals.")
    ap.add_argument("pages", nargs="*", help="Linktree usernames or https://linktr.ee/... URLs")
    ap.add_argument("--file", help="text file with one username or URL per line")
    ap.add_argument("--max-credits", type=int, default=DEFAULT_MAX_CREDITS)
    ap.add_argument("--fresh", action="store_true", help="skip the 7-day cache and fetch live")
    ap.add_argument("--plan", action="store_true", help="show calls and worst-case credits, spend nothing")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--csv", action="store_true", help="one row per link")
    ap.add_argument("--save-raw", help="write every API response to this file (never the key)")
    ap.add_argument("--replay", help="re-render a --save-raw file for 0 credits")
    a = ap.parse_args(argv)

    try:
        urls = collect_inputs(a)
    except (BadInput, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    cap = max(1, min(a.max_credits, ABSOLUTE_MAX_CREDITS))

    if a.plan:
        print("\n".join(plan_lines(urls, cap, a.fresh)))
        return 0

    if a.replay:
        get = replay_get(a.replay)
    else:
        key = os.environ.get(ENV_KEY)
        if not key:
            print("%s is not set. Get a key (100 free credits) at %s" % (ENV_KEY, SIGNUP_URL), file=sys.stderr)
            return 2
        get = lambda route, params: http_get(key, route, params)

    raw = {} if a.save_raw else None
    try:
        pages, gaps, charged, remaining, broke = fetch_all(get, urls, cap, a.fresh, raw)
    except BadKey as e:
        print(str(e), file=sys.stderr)
        return 2
    if raw is not None:
        save_raw(a.save_raw, raw)

    if a.json:
        print(json.dumps({"pages": pages, "gaps": gaps, "credits_used": charged, "credits_remaining": remaining},
                         indent=2, ensure_ascii=False))
    elif a.csv:
        sys.stdout.write(to_csv(pages))
        if gaps:
            print("Gaps: " + "; ".join(gaps), file=sys.stderr)
    elif pages:
        print(render(pages, gaps, charged, remaining))
    if broke:
        print("Out of credits. Top up at %s" % LOWCREDIT_URL, file=sys.stderr)
        return 3
    if not pages:
        if not a.json:
            print("Nothing to report. " + "; ".join(gaps), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
