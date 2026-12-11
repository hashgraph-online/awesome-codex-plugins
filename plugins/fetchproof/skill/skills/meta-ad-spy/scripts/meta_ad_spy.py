#!/usr/bin/env python3
"""Meta Ad Library teardown for one brand: active ads grouped by format, CTA, run length and hook.

Usage:
  meta_ad_spy.py "Nike" [--country US] [--pages 2] [--page-id 15087023444]
  meta_ad_spy.py "Nike" --replay fixtures.json     # offline, no credits

Needs FETCHPROOF_API_KEY. Costs 1 credit for the page lookup (skipped with --page-id)
plus 1 per page of ads. Empty pages, errors and blocked requests cost 0.
"""
import argparse
import collections
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.fetchproof.com"
USER_AGENT = "fetchproof-skill/meta-ad-spy"
SIGNUP_URL = "https://app.fetchproof.com/?utm_source=fetchproof-skill&utm_medium=skill&utm_content=meta-ad-spy"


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
    data = json.load(open(path))
    def get(route, params):
        key = route + ("?cursor" if params.get("cursor") else "")
        status, body = data.get(key, data.get(route, [404, {}]))
        return status, body
    return get


def resolve_page(get, name):
    status, body = get("/v1/facebook/adLibrary/search/companies", {"query": name})
    if status != 200:
        return None, status, body
    results = [r for r in body.get("searchResults") or [] if not r.get("page_is_deleted")]
    if not results:
        return None, 404, body
    exact = [r for r in results if (r.get("name") or "").lower() == name.lower()]
    best = (exact or sorted(results, key=lambda r: r.get("likes") or 0, reverse=True))[0]
    return best, 200, body


def ad_row(ad, now):
    s = ad.get("snapshot") or {}
    cards = s.get("cards") or []
    card = cards[0] if cards else {}
    title = s.get("title") or ""
    if "{{" in title:
        title = card.get("title") or ""
    body = ((s.get("body") or {}).get("text") or card.get("body") or "").strip()
    has_video = bool(s.get("videos")) or bool(card.get("video_sd_url") or card.get("video_hd_url"))
    fmt = (s.get("display_format") or ("VIDEO" if has_video else "IMAGE")).upper()
    if len(cards) > 1 and fmt not in ("DPA", "DCO"):
        fmt = "CAROUSEL"
    start = ad.get("start_date")
    end = now if ad.get("is_active") else (ad.get("end_date") or now)
    days = max(0, round((end - start) / 86400)) if start else None
    link = s.get("link_url") or card.get("link_url") or ""
    return {
        "id": ad.get("ad_archive_id"),
        "format": fmt,
        "cta": s.get("cta_text") or card.get("cta_text") or "none",
        "days": days,
        "started": (ad.get("start_date_string") or "")[:10],
        "platforms": ad.get("publisher_platform") or [],
        "title": title.strip(),
        "body": body,
        "hook": first_line(body),
        "domain": urllib.parse.urlsplit(link).netloc.replace("www.", "") if link else "",
        "url": ad.get("url") or f"https://www.facebook.com/ads/library/?id={ad.get('ad_archive_id')}",
    }


def first_line(text, limit=110):
    line = (text or "").strip().split("\n")[0].strip()
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def bucket(days):
    if days is None:
        return "unknown"
    if days < 7:
        return "under 1 week"
    if days < 30:
        return "1-4 weeks"
    if days < 90:
        return "1-3 months"
    return "3+ months"


def render(brand, page, rows, credits, country):
    out = []
    name = page.get("name") if page else brand
    out.append(f"# Meta ad teardown: {name}")
    meta = [f"{len(rows)} active ads", f"country {country}" if country else "all countries"]
    if page and page.get("likes"):
        meta.append(f"{page['likes']:,} page likes")
    out.append(", ".join(meta) + f". Credits used: {credits}.")
    if not rows:
        out.append("\nNo active ads found. The brand may not be running Meta ads in this country right now, or the page match is wrong; try --page-id.")
        return "\n".join(out)

    def table(title, counter):
        out.append(f"\n## {title}\n\n| | Ads | Share |\n|---|---:|---:|")
        for k, n in counter.most_common(8):
            out.append(f"| {k} | {n} | {round(100 * n / len(rows))}% |")

    table("Formats", collections.Counter(r["format"] for r in rows))
    order = ["3+ months", "1-3 months", "1-4 weeks", "under 1 week", "unknown"]
    runs = collections.Counter(bucket(r["days"]) for r in rows)
    out.append("\n## How long ads have been running\n\n| | Ads |\n|---|---:|")
    for k in order:
        if runs.get(k):
            out.append(f"| {k} | {runs[k]} |")
    table("Calls to action", collections.Counter(r["cta"] for r in rows))
    domains = collections.Counter(r["domain"] for r in rows if r["domain"])
    if domains:
        table("Landing domains", domains)

    hooks = collections.Counter(r["hook"] for r in rows if r["hook"])
    reused = [(h, n) for h, n in hooks.most_common(6) if n > 1]
    if reused:
        out.append("\n## Hooks used on more than one ad\n")
        for h, n in reused:
            out.append(f"- {n}× \"{h}\"")

    longest = sorted((r for r in rows if r["days"] is not None), key=lambda r: r["days"], reverse=True)[:5]
    if longest:
        out.append("\n## Longest-running ads\n\nAds a brand keeps paying for over months are usually the ones that work.\n")
        for r in longest:
            label = r["title"] or r["hook"] or "(no text)"
            out.append(f"- **{r['days']} days**, {r['format'].lower()}, CTA \"{r['cta']}\": {label} ([library]({r['url']}))")
    newest = sorted((r for r in rows if r["days"] is not None), key=lambda r: r["days"])[:3]
    if newest and len(rows) > 5:
        out.append("\n## Newest tests\n")
        for r in newest:
            out.append(f"- started {r['started'] or '?'}, {r['format'].lower()}: {r['title'] or r['hook'] or '(no text)'} ([library]({r['url']}))")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brand", help="brand or Facebook page name, e.g. Nike")
    ap.add_argument("--page-id", help="Facebook page id; skips the name lookup")
    ap.add_argument("--country", default="US", help="two-letter country code, or ALL")
    ap.add_argument("--pages", type=int, default=2, help="pages of ads to read (1 credit each)")
    ap.add_argument("--json", action="store_true", help="print the ad rows as JSON instead of markdown")
    ap.add_argument("--replay", help="read responses from a fixture file instead of the API")
    a = ap.parse_args(argv)

    if a.replay:
        get = replay_get(a.replay)
    else:
        key = os.environ.get("FETCHPROOF_API_KEY")
        if not key:
            print(f"FETCHPROOF_API_KEY is not set. Get a key (100 free credits) at {SIGNUP_URL}", file=sys.stderr)
            return 2
        get = lambda route, params: http_get(key, route, params)

    credits, page = 0, None
    if a.page_id:
        params = {"pageId": a.page_id}
    else:
        page, status, body = resolve_page(get, a.brand)
        credits += (body or {}).get("credits_charged") or 0
        if not page:
            print(f"No Facebook page found for \"{a.brand}\" (HTTP {status}). {body.get('error') or ''}".strip(), file=sys.stderr)
            return 1
        params = {"pageId": page["page_id"]}
    params.update({"status": "ACTIVE", "country": None if a.country.upper() == "ALL" else a.country.upper()})

    ads, cursor = [], None
    for _ in range(max(1, a.pages)):
        status, body = get("/v1/facebook/adLibrary/company/ads", {**params, "cursor": cursor})
        credits += (body or {}).get("credits_charged") or 0
        if status == 402:
            print(f"Out of credits. Top up at {SIGNUP_URL}", file=sys.stderr)
            break
        if status != 200:
            print(f"Ad request failed (HTTP {status}): {body.get('error') or body.get('message') or ''}", file=sys.stderr)
            break
        ads.extend(body.get("results") or [])
        cursor = body.get("cursor")
        if not cursor:
            break

    now = time.time()
    seen, rows = set(), []
    for ad in ads:
        r = ad_row(ad, now)
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        rows.append(r)
    if a.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        print(render(a.brand, page, rows, credits, None if a.country.upper() == "ALL" else a.country.upper()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
