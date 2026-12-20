#!/usr/bin/env python3
"""Free, zero-dependency technical SEO + AI crawler (AEO) site checker.

Checks:
  - robots.txt rules per AI & search crawler across key paths
  - Live CDN / WAF crawler probes (catches silent 403/429/503/JS-challenge blocks)
  - llms.txt and llms-full.txt presence
  - XML sitemap discovery (including nested sitemap indexes) and lastmod freshness
  - Page crawl (up to --crawl N URLs): status, title, meta description, H1 count,
    canonicals, noindex / X-Robots-Tag, JSON-LD types & validity, word count,
    SPA / JS-only shell detection, pricing-as-text detection, internal links & orphans.

Standard library only (Python 3.9+).
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import ipaddress
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

BROWSER_UA = (
    "Mozilla/5.0 (compatible; SEO-AEO-Audit/2.0; +https://github.com/jeremy665/AI-SEO-Agent)"
)

ROBOTS_CRAWLERS = [
    ("OAI-SearchBot", "search"),
    ("ChatGPT-User", "user_fetch"),
    ("GPTBot", "training"),
    ("Claude-SearchBot", "search"),
    ("Claude-User", "user_fetch"),
    ("ClaudeBot", "training"),
    ("PerplexityBot", "search"),
    ("Googlebot", "search"),
    ("Google-Extended", "training"),
    ("Bingbot", "search"),
    ("Applebot-Extended", "training"),
    ("CCBot", "training"),
]

LIVE_PROBE_BOTS = [
    ("OAI-SearchBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0"),
    ("ClaudeBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ClaudeBot/1.0"),
    ("PerplexityBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0"),
    ("GPTBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2"),
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
]

KEY_PATHS = ["/", "/pricing", "/blog", "/docs"]

CHALLENGE_SIGNATURES = (
    "just a moment...",
    "enable javascript and cookies to continue",
    "checking your browser before accessing",
    "attention required!",
    "cf-browser-verification",
    "access denied |",
    "verify you are human",
    "ddos-guard",
)

PRICE_RE = re.compile(
    r"(?:US\$|CA\$|AU\$|\$|€|£|¥)\s?\d{1,5}(?:[.,]\d{1,2})?(?:\s*(?:/|per)\s*(?:mo|month|yr|year|seat|user))?"
    r"|\b\d{1,4}\s*(?:USD|EUR|GBP|AUD)\b",
    re.IGNORECASE,
)

SKIP_EXT_RE = re.compile(
    r"\.(?:jpg|jpeg|png|gif|webp|svg|ico|pdf|zip|gz|mp4|mp3|woff2?|ttf|css|js|xml|json)$",
    re.IGNORECASE,
)


def normalize_origin(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("Empty domain or URL")
    if not re.match(r"^https?://", cleaned, re.IGNORECASE):
        cleaned = "https://" + cleaned
    parsed = urllib.parse.urlsplit(cleaned)
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise ValueError("Invalid domain or URL (must be a plain public http/https host without embedded credentials)")
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError(f"Unsupported scheme: {scheme}")
    return f"{scheme}://{parsed.netloc.lower()}"


def is_private_host(hostname: str) -> bool:
    if not hostname:
        return True
    low = hostname.lower().rstrip(".")
    if low in ("localhost", "localhost.localdomain") or low.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(low)
        return not ip.is_global
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(low, None)
        for info in infos:
            addr = info[4][0]
            ip = ipaddress.ip_address(addr)
            if not ip.is_global:
                return True
    except OSError:
        return True
    return not infos


def same_origin(url: str, origin: str) -> bool:
    try:
        parsed = urllib.parse.urlsplit(url)
        return (
            parsed.scheme in ("https", "http")
            and parsed.username is None
            and parsed.password is None
            and f"{parsed.scheme}://{parsed.netloc.lower()}" == origin
        )
    except ValueError:
        return False


class SiteRedirects(urllib.request.HTTPRedirectHandler):
    """Allow path changes without expanding the audit to a different site."""

    def __init__(self, origin: str) -> None:
        super().__init__()
        self.origin = origin

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not same_origin(newurl, self.origin):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_body(response, encoding: str, limit: int) -> tuple[bytes, bool]:
    """Apply the same budget to transferred bytes and decoded content."""
    raw = response.read(limit + 1)
    truncated = len(raw) > limit
    if encoding.lower() == "gzip":
        if truncated:
            return b"", True
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw = stream.read(limit + 1)
    return raw[:limit], truncated or len(raw) > limit


def fetch_url(
    url: str,
    *,
    origin: str,
    user_agent: str = BROWSER_UA,
    timeout: float = 12.0,
    max_bytes: int = 1_500_000,
    allow_local: bool = False,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "url": url, "final_url": url, "status": None, "error": None,
        "headers": {}, "body": "", "bytes": 0, "truncated": False,
    }
    if not same_origin(url, origin):
        return {**result, "error": "outside_audit_site"}
    if not allow_local and is_private_host(urllib.parse.urlsplit(url).hostname or ""):
        return {**result, "error": "blocked_private_host"}

    req = urllib.request.Request(url, headers={
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml,text/plain;q=0.9,*/*;q=0.8",
        "Accept-Encoding": "gzip",
        "Accept-Language": "en-US,en;q=0.9",
    })
    opener = urllib.request.build_opener(SiteRedirects(origin))
    try:
        try:
            response = opener.open(req, timeout=timeout)
        except urllib.error.HTTPError as exc:
            response = exc
            result["error"] = f"HTTP {exc.code}"
            max_bytes = min(max_bytes, 65536)
        with response as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            result.update(status=resp.getcode(), final_url=resp.geturl(), headers=headers)
            raw, clipped = read_body(resp, headers.get("content-encoding", ""), max_bytes)
            result.update(body=raw.decode("utf-8", errors="replace"), bytes=len(raw), truncated=clipped)
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def parse_robots_txt(text: str) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    """Parse robots.txt into agent -> [(directive, path), ...] and sitemap URLs."""
    groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    sitemaps: list[str] = []
    current_agents: list[str] = []
    seen_rule_in_group = False

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [part.strip() for part in line.split(":", 1)]
        low_key = key.lower()
        if low_key == "user-agent":
            if seen_rule_in_group:
                current_agents = []
                seen_rule_in_group = False
            if val:
                current_agents.append(val.lower())
        elif low_key in ("allow", "disallow"):
            seen_rule_in_group = True
            for agent in current_agents:
                groups[agent].append((low_key, val))
        elif low_key == "sitemap":
            if val and val not in sitemaps:
                sitemaps.append(val)

    return dict(groups), sitemaps


def _robots_pattern_matches(pattern: str, path: str) -> bool:
    if not pattern:
        return False
    end_anchor = pattern.endswith("$")
    core = pattern[:-1] if end_anchor else pattern
    regex_parts = [re.escape(part) for part in core.split("*")]
    regex = "^" + ".*".join(regex_parts) + ("$" if end_anchor else "")
    return re.match(regex, path) is not None


def check_robots_allowed(
    groups: dict[str, list[tuple[str, str]]],
    crawler: str,
    path: str,
) -> dict[str, Any]:
    """Evaluate RFC 9309 longest-match Allow/Disallow for crawler + path."""
    low = crawler.lower()
    if low in groups:
        rules = groups[low]
        matched_group = low
    elif "*" in groups:
        rules = groups["*"]
        matched_group = "*"
    else:
        return {"allowed": True, "matched_group": None, "matched_rule": None}

    best_len = -1
    best_directive = "allow"
    best_pattern: str | None = None

    for directive, pattern in rules:
        if directive == "disallow" and pattern == "":
            continue
        if _robots_pattern_matches(pattern, path):
            plen = len(pattern)
            if plen > best_len or (plen == best_len and directive == "allow"):
                best_len = plen
                best_directive = directive
                best_pattern = pattern

    return {
        "allowed": best_directive == "allow",
        "matched_group": matched_group,
        "matched_rule": f"{best_directive}: {best_pattern}" if best_pattern is not None else None,
    }


def detect_bot_challenge(status: int | None, body: str) -> bool:
    if status in (401, 403, 429, 503):
        return True
    low = body[:8192].lower()
    return any(sig in low for sig in CHALLENGE_SIGNATURES)


class PageHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.in_h1 = False
        self.skip_depth = 0
        self.in_jsonld = False
        self.title_parts: list[str] = []
        self.h1s: list[str] = []
        self._cur_h1: list[str] = []
        self.meta_description: str | None = None
        self.meta_robots: list[str] = []
        self.og: dict[str, str] = {}
        self.canonical: str | None = None
        self.jsonld_blocks: list[str] = []
        self._cur_jsonld: list[str] = []
        self.links: list[str] = []
        self.text_parts: list[str] = []
        self.has_spa_root = False
        self.script_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "title":
            self.in_title = True
        elif t == "h1":
            self.in_h1 = True
            self._cur_h1 = []
        elif t in ("style", "noscript", "svg", "template"):
            self.skip_depth += 1
        elif t == "script":
            self.script_count += 1
            self.skip_depth += 1
            if "ld+json" in attr_map.get("type", "").lower():
                self.in_jsonld = True
                self._cur_jsonld = []
        elif t == "meta":
            name = attr_map.get("name", "").lower().strip()
            prop = attr_map.get("property", "").lower().strip()
            content = attr_map.get("content", "").strip()
            if name == "description" and content and self.meta_description is None:
                self.meta_description = content
            elif name in ("robots", "googlebot") and content:
                self.meta_robots.append(content.lower())
            elif prop.startswith("og:") and content:
                self.og[prop] = content
        elif t == "link":
            rels = [r.strip().lower() for r in attr_map.get("rel", "").split()]
            if "canonical" in rels and attr_map.get("href") and self.canonical is None:
                self.canonical = attr_map["href"].strip()
        elif t == "a":
            href = attr_map.get("href", "").strip()
            if href:
                self.links.append(href)
        elif t == "div":
            div_id = attr_map.get("id", "").lower()
            if div_id in ("root", "app", "__next", "__nuxt"):
                self.has_spa_root = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "h1":
            if self.in_h1:
                text = " ".join("".join(self._cur_h1).split())
                if text:
                    self.h1s.append(text)
            self.in_h1 = False
            self._cur_h1 = []
        elif t in ("style", "noscript", "svg", "template"):
            self.skip_depth = max(0, self.skip_depth - 1)
        elif t == "script":
            self.skip_depth = max(0, self.skip_depth - 1)
            if self.in_jsonld:
                self.jsonld_blocks.append("".join(self._cur_jsonld).strip())
                self.in_jsonld = False
                self._cur_jsonld = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self._cur_h1.append(data)
        if self.in_jsonld:
            self._cur_jsonld.append(data)
        if self.skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self.text_parts.append(stripped)


def _extract_jsonld_types(raw_blocks: list[str]) -> tuple[list[str], int]:
    types: list[str] = []
    invalid = 0

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            t = obj.get("@type")
            if isinstance(t, str):
                types.append(t)
            elif isinstance(t, list):
                for item in t:
                    if isinstance(item, str):
                        types.append(item)
            if "@graph" in obj:
                walk(obj["@graph"])
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    for block in raw_blocks:
        if not block:
            continue
        try:
            parsed = json.loads(block)
            walk(parsed)
        except json.JSONDecodeError:
            invalid += 1

    deduped = sorted(set(types))
    return deduped, invalid


def normalize_page_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"


def analyze_html_page(
    url: str,
    final_url: str,
    status: int | None,
    headers: dict[str, str],
    html: str,
    site_host: str,
) -> dict[str, Any]:
    parser = PageHTMLParser()
    if html:
        try:
            parser.feed(html)
        except Exception:
            pass

    title = " ".join("".join(parser.title_parts).split()) or None
    visible_text = " ".join(parser.text_parts)
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", visible_text)
    word_count = len(words)

    x_robots = headers.get("x-robots-tag", "").lower()
    noindex = any("noindex" in r for r in parser.meta_robots) or ("noindex" in x_robots)

    canonical_resolved = (
        urllib.parse.urljoin(final_url, parser.canonical) if parser.canonical else None
    )
    canonical_matches = False
    if canonical_resolved:
        canonical_matches = normalize_page_url(canonical_resolved) == normalize_page_url(final_url)

    jsonld_types, jsonld_invalid = _extract_jsonld_types(parser.jsonld_blocks)

    internal_links: set[str] = set()
    external_links: set[str] = set()
    base_host = site_host.lower().removeprefix("www.")
    for href in parser.links:
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        resolved = urllib.parse.urljoin(final_url, href)
        sp = urllib.parse.urlsplit(resolved)
        if sp.scheme not in ("http", "https"):
            continue
        if SKIP_EXT_RE.search(sp.path):
            continue
        link_host = (sp.hostname or "").lower().removeprefix("www.")
        clean = normalize_page_url(resolved)
        if link_host == base_host:
            if clean != normalize_page_url(final_url):
                internal_links.add(clean)
        else:
            external_links.add(clean)

    price_matches = PRICE_RE.findall(visible_text)
    body_hash = hashlib.sha256(html.encode("utf-8", errors="ignore")).hexdigest()[:16] if html else None
    js_only_suspect = bool(
        status == 200
        and word_count < 60
        and (parser.has_spa_root or parser.script_count >= 4)
    )

    return {
        "url": normalize_page_url(url),
        "final_url": normalize_page_url(final_url),
        "status": status,
        "title": title,
        "title_length": len(title) if title else 0,
        "meta_description": parser.meta_description,
        "meta_description_length": len(parser.meta_description) if parser.meta_description else 0,
        "h1_count": len(parser.h1s),
        "h1s": parser.h1s[:3],
        "canonical": canonical_resolved,
        "canonical_matches_self": canonical_matches,
        "noindex": noindex,
        "jsonld_types": jsonld_types,
        "jsonld_invalid_blocks": jsonld_invalid,
        "og_present": bool(parser.og.get("og:title") or parser.og.get("og:image")),
        "word_count": word_count,
        "price_mentions_in_raw_html": price_matches[:8],
        "js_only_suspect": js_only_suspect,
        "internal_outlinks_count": len(internal_links),
        "internal_outlinks": sorted(internal_links)[:100],
        "external_outlinks_count": len(external_links),
        "body_hash": body_hash,
    }


def parse_sitemap_xml(xml_text: str) -> tuple[list[dict[str, str | None]], list[str]]:
    """Return (url_entries, nested_sitemap_urls)."""
    urls: list[dict[str, str | None]] = []
    nested: list[str] = []
    if not xml_text.strip():
        return urls, nested
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return urls, nested

    tag_name = root.tag.split("}")[-1].lower()
    if tag_name == "sitemapindex":
        for child in root:
            if child.tag.split("}")[-1].lower() != "sitemap":
                continue
            loc = None
            for sub in child:
                if sub.tag.split("}")[-1].lower() == "loc" and sub.text:
                    loc = sub.text.strip()
            if loc:
                nested.append(loc)
    elif tag_name == "urlset":
        for child in root:
            if child.tag.split("}")[-1].lower() != "url":
                continue
            loc = None
            lastmod = None
            for sub in child:
                st = sub.tag.split("}")[-1].lower()
                if st == "loc" and sub.text:
                    loc = sub.text.strip()
                elif st == "lastmod" and sub.text:
                    lastmod = sub.text.strip()
            if loc:
                urls.append({"loc": loc, "lastmod": lastmod})
    return urls, nested


def run_site_check(
    domain_or_url: str,
    *,
    crawl_limit: int = 40,
    timeout: float = 12.0,
    allow_local: bool = False,
) -> dict[str, Any]:
    origin = normalize_origin(domain_or_url)
    host = urllib.parse.urlsplit(origin).hostname or ""

    # 1. Fetch robots.txt
    robots_resp = fetch_url(f"{origin}/robots.txt", origin=origin, timeout=timeout, allow_local=allow_local)
    robots_groups: dict[str, list[tuple[str, str]]] = {}
    robots_sitemaps: list[str] = []
    if robots_resp["status"] == 200 and robots_resp["body"]:
        robots_groups, robots_sitemaps = parse_robots_txt(robots_resp["body"])

    robots_matrix: dict[str, dict[str, Any]] = {}
    for bot, role in ROBOTS_CRAWLERS:
        paths_res = {p: check_robots_allowed(robots_groups, bot, p)["allowed"] for p in KEY_PATHS}
        robots_matrix[bot] = {
            "role": role,
            "allowed_root": paths_res["/"],
            "paths": paths_res,
        }

    # 2. Live CDN / WAF probes for key AI + search bots
    live_probes: dict[str, Any] = {}
    for bot, ua in LIVE_PROBE_BOTS:
        probe = fetch_url(f"{origin}/", user_agent=ua, origin=origin, timeout=timeout, allow_local=allow_local)
        challenged = detect_bot_challenge(probe["status"], probe["body"])
        robots_ok = robots_matrix.get(bot, {}).get("allowed_root", True)
        live_probes[bot] = {
            "status": probe["status"],
            "error": probe["error"],
            "challenge_or_block": challenged,
            "silent_cdn_block": bool(robots_ok and challenged),
        }

    # 3. llms.txt & llms-full.txt
    llms_info: dict[str, Any] = {}
    for fname in ("llms.txt", "llms-full.txt"):
        r = fetch_url(f"{origin}/{fname}", origin=origin, timeout=timeout, allow_local=allow_local)
        ct = r["headers"].get("content-type", "")
        is_text_like = ("text/html" not in ct.lower()) or not r["body"].lstrip().startswith("<!")
        present = bool(r["status"] == 200 and r["bytes"] > 20 and is_text_like)
        llms_info[fname] = {
            "present": present,
            "status": r["status"],
            "bytes": r["bytes"] if present else 0,
            "line_count": len(r["body"].splitlines()) if present else 0,
        }

    # 4. Sitemap discovery
    sitemap_candidates = [u for u in robots_sitemaps if same_origin(u, origin)]
    for fallback in (f"{origin}/sitemap.xml", f"{origin}/sitemap_index.xml"):
        if fallback not in sitemap_candidates:
            sitemap_candidates.append(fallback)

    sitemap_urls: list[dict[str, str | None]] = []
    seen_sitemaps: set[str] = set()
    sitemap_queue = list(sitemap_candidates)
    fetched_sitemaps: list[str] = []

    while sitemap_queue and len(seen_sitemaps) < 10:
        sm_url = sitemap_queue.pop(0)
        if sm_url in seen_sitemaps:
            continue
        seen_sitemaps.add(sm_url)
        sm_resp = fetch_url(sm_url, origin=origin, timeout=timeout, allow_local=allow_local)
        if sm_resp["status"] != 200 or not sm_resp["body"]:
            continue
        entries, nested = parse_sitemap_xml(sm_resp["body"])
        if entries or nested:
            fetched_sitemaps.append(sm_url)
            sitemap_urls.extend(e for e in entries if e["loc"] and same_origin(e["loc"], origin))
            for n in nested[:8]:
                if same_origin(n, origin) and n not in seen_sitemaps:
                    sitemap_queue.append(n)

    lastmods = [e["lastmod"] for e in sitemap_urls if e.get("lastmod")]
    lastmod_counts = Counter(lastmods)
    identical_lastmod_ratio = (
        round(lastmod_counts.most_common(1)[0][1] / len(lastmods), 2) if lastmods else 0.0
    )

    # 5. Crawl homepage, pricing candidate, and sitemap/internal URLs up to crawl_limit
    seed_urls: list[str] = [f"{origin}/"]
    for u in (f"{origin}/pricing", f"{origin}/about", f"{origin}/blog"):
        if u not in seed_urls:
            seed_urls.append(u)
    for entry in sitemap_urls:
        loc = entry["loc"]
        if loc and not SKIP_EXT_RE.search(urllib.parse.urlsplit(loc).path):
            norm = normalize_page_url(loc)
            if norm not in seed_urls:
                seed_urls.append(norm)

    pages: list[dict[str, Any]] = []
    crawled_set: set[str] = set()
    queue = list(seed_urls)
    max_requests = max(1, crawl_limit)
    attempted_fetches = 0

    while queue and len(pages) < max_requests and attempted_fetches < max_requests:
        target = queue.pop(0)
        norm_target = normalize_page_url(target)
        if norm_target in crawled_set:
            continue
        crawled_set.add(norm_target)
        attempted_fetches += 1

        resp = fetch_url(target, origin=origin, timeout=timeout, allow_local=allow_local)
        if norm_target in (normalize_page_url(f"{origin}/pricing"), normalize_page_url(f"{origin}/about"), normalize_page_url(f"{origin}/blog")):
            if resp["status"] == 404 and norm_target not in {normalize_page_url(e["loc"]) for e in sitemap_urls if e.get("loc")}:
                # Skip speculative probe URLs that don't exist and aren't in sitemap
                continue

        ct = resp["headers"].get("content-type", "").lower()
        if resp["status"] == 200 and ct and ("html" not in ct and "xml" not in ct):
            continue

        analyzed = analyze_html_page(
            target, resp["final_url"], resp["status"], resp["headers"], resp["body"], host
        )
        analyzed["error"] = resp["error"]
        analyzed["truncated"] = resp["truncated"]
        pages.append(analyzed)

        # If sitemap was empty, expand from homepage internal links
        if not sitemap_urls and len(pages) <= 3:
            for link in analyzed["internal_outlinks"]:
                if same_origin(link, origin) and link not in crawled_set and link not in queue:
                    queue.append(link)

    # 6. Cross-page technical SEO diagnostics
    inlink_counts: Counter[str] = Counter()
    for p in pages:
        for dest in p["internal_outlinks"]:
            inlink_counts[dest] += 1

    for p in pages:
        p["internal_inlinks_count"] = inlink_counts[p["final_url"]]

    ok_pages = [p for p in pages if p["status"] == 200]
    hash_counts = Counter(p["body_hash"] for p in ok_pages if p["body_hash"])
    spa_catchall_detected = any(count >= 2 for count in hash_counts.values())

    title_map: dict[str, list[str]] = defaultdict(list)
    meta_map: dict[str, list[str]] = defaultdict(list)
    for p in ok_pages:
        if p["title"]:
            title_map[p["title"]].append(p["final_url"])
        if p["meta_description"]:
            meta_map[p["meta_description"]].append(p["final_url"])

    duplicate_titles = (
        {}
        if spa_catchall_detected
        else {t: urls for t, urls in title_map.items() if len(urls) > 1}
    )
    duplicate_metas = (
        {}
        if spa_catchall_detected
        else {m: urls for m, urls in meta_map.items() if len(urls) > 1}
    )

    pricing_pages = [
        p
        for p in ok_pages
        if any(tok in p["final_url"].lower() for tok in ("/pricing", "/plans", "/price"))
    ]
    pricing_as_text_ok = any(bool(p["price_mentions_in_raw_html"]) for p in pricing_pages)
    if not pricing_pages and ok_pages:
        # Check homepage if no /pricing page exists
        pricing_as_text_ok = bool(ok_pages[0]["price_mentions_in_raw_html"])

    root_norm = normalize_page_url(f"{origin}/")
    issues = {
        "blocked_search_crawlers_robots": [
            bot
            for bot, info in robots_matrix.items()
            if info["role"] in ("search", "user_fetch") and not info["allowed_root"]
        ],
        "blocked_training_crawlers_robots": [
            bot
            for bot, info in robots_matrix.items()
            if info["role"] == "training" and not info["allowed_root"]
        ],
        "silent_cdn_blocks": [
            bot for bot, info in live_probes.items() if info["silent_cdn_block"]
        ],
        "spa_catchall_detected": spa_catchall_detected,
        "js_only_pages": [p["final_url"] for p in ok_pages if p["js_only_suspect"]],
        "pricing_as_text_detected": pricing_as_text_ok,
        "pricing_pages_checked": [p["final_url"] for p in pricing_pages],
        "http_errors": [
            {"url": p["url"], "status": p["status"], "error": p["error"]}
            for p in pages
            if p["status"] is None or p["status"] >= 400
        ],
        "missing_titles": [p["final_url"] for p in ok_pages if not p["title"]],
        "duplicate_titles": duplicate_titles,
        "missing_meta_descriptions": [
            p["final_url"] for p in ok_pages if not p["meta_description"]
        ],
        "duplicate_meta_descriptions": duplicate_metas,
        "missing_h1": [p["final_url"] for p in ok_pages if p["h1_count"] == 0],
        "multiple_h1": [p["final_url"] for p in ok_pages if p["h1_count"] > 1],
        "missing_canonical": [p["final_url"] for p in ok_pages if not p["canonical"]],
        "mismatched_canonical": [
            {"url": p["final_url"], "canonical": p["canonical"]}
            for p in ok_pages
            if p["canonical"] and not p["canonical_matches_self"]
        ],
        "noindex_pages": [p["final_url"] for p in ok_pages if p["noindex"]],
        "invalid_jsonld_pages": [
            p["final_url"] for p in ok_pages if p["jsonld_invalid_blocks"] > 0
        ],
        "thin_pages_under_300_words": [
            {"url": p["final_url"], "words": p["word_count"]}
            for p in ok_pages
            if p["word_count"] < 300
        ],
        "dead_end_pages_no_internal_outlinks": [
            p["final_url"] for p in ok_pages if p["internal_outlinks_count"] == 0
        ],
        "orphan_pages_in_crawl": [
            p["final_url"]
            for p in ok_pages
            if p["final_url"] != root_norm and p["internal_inlinks_count"] == 0
        ],
    }

    all_schema_types = sorted({t for p in ok_pages for t in p["jsonld_types"]})

    # Trim full link lists from saved JSON for cleanliness while preserving counts
    compact_pages = [
        {k: v for k, v in p.items() if k != "internal_outlinks"} for p in pages
    ]

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "origin": origin,
        "robots": {
            "status": robots_resp["status"],
            "sitemaps_listed": robots_sitemaps,
            "crawlers": robots_matrix,
        },
        "live_cdn_probes": live_probes,
        "llms": llms_info,
        "sitemaps": {
            "found": fetched_sitemaps,
            "total_urls": len(sitemap_urls),
            "urls_with_lastmod": len(lastmods),
            "identical_lastmod_ratio": identical_lastmod_ratio,
        },
        "crawl_summary": {
            "pages_crawled": len(pages),
            "pages_ok_200": len(ok_pages),
            "schema_types_found": all_schema_types,
        },
        "issues": issues,
        "pages": compact_pages,
    }


def print_summary(result: dict[str, Any]) -> None:
    issues = result["issues"]
    cs = result["crawl_summary"]
    print(f"SEO + AEO Technical Check: {result['origin']}")
    print(f"Pages crawled: {cs['pages_crawled']} (HTTP 200: {cs['pages_ok_200']})")
    print(
        f"Sitemaps found: {len(result['sitemaps']['found'])} "
        f"({result['sitemaps']['total_urls']} URLs) | "
        f"llms.txt: {'yes' if result['llms']['llms.txt']['present'] else 'no'}"
    )
    print(f"Schema types found: {', '.join(cs['schema_types_found']) or 'none'}")
    print(
        "Blocked AI/search crawlers (robots.txt): "
        + (", ".join(issues["blocked_search_crawlers_robots"]) or "none")
    )
    print(
        "Silent CDN blocks (robots allow, live blocked): "
        + (", ".join(issues["silent_cdn_blocks"]) or "none")
    )
    print(
        f"SPA catch-all: {'YES' if issues['spa_catchall_detected'] else 'no'} | "
        f"JS-only pages: {len(issues['js_only_pages'])} | "
        f"Pricing in raw HTML: {'yes' if issues['pricing_as_text_detected'] else 'no'}"
    )
    print(
        f"On-page flags: HTTP errors={len(issues['http_errors'])}, "
        f"missing titles={len(issues['missing_titles'])}, "
        f"missing metas={len(issues['missing_meta_descriptions'])}, "
        f"missing/multi H1={len(issues['missing_h1']) + len(issues['multiple_h1'])}, "
        f"missing/mismatched canonical={len(issues['missing_canonical']) + len(issues['mismatched_canonical'])}, "
        f"noindex={len(issues['noindex_pages'])}, "
        f"thin(<300w)={len(issues['thin_pages_under_300_words'])}, "
        f"orphans={len(issues['orphan_pages_in_crawl'])}"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Free technical SEO + AI crawler checker")
    ap.add_argument("domain", help="Domain or URL to audit (e.g. example.com)")
    ap.add_argument("--crawl", type=int, default=40, help="Max pages to crawl (default: 40)")
    ap.add_argument("--timeout", type=float, default=12.0, help="HTTP timeout in seconds")
    ap.add_argument("--out", help="Write full JSON output to this file")
    ap.add_argument(
        "--allow-local",
        action="store_true",
        help="Allow localhost/private IPs (for local testing only)",
    )
    args = ap.parse_args(argv)

    result = run_site_check(
        args.domain,
        crawl_limit=args.crawl,
        timeout=args.timeout,
        allow_local=args.allow_local,
    )
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print_summary(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
