#!/usr/bin/env python3
"""Deterministic, zero-dependency 0-100 SEO + AEO scorer for autonomous keep/revert loops.

Supports two modes:
  1. Live or staging HTTP(S) crawl:
       python3 loop_scorer.py --url https://example.com --crawl 40
       python3 loop_scorer.py --url http://127.0.0.1:4321 --allow-local --origin https://example.com
  2. Built static directory (spins up an ephemeral loopback HTTP server in-process):
       python3 loop_scorer.py --dist ./dist --origin https://example.com

Scores 10 transparent, weighted pillars (10.00 points each = 100.00 total) and enforces
hard regression guardrails (broken HTTP, invalid JSON-LD, missing/mismatched canonicals,
stray noindex, duplicate titles/metas, em dashes in visible copy, optional --verify-cmd).

Python 3.9+ standard library only. MIT licensed.
"""

from __future__ import annotations

import argparse
import functools
import gzip
import hashlib
import http.server
import ipaddress
import json
import os
import re
import socket
import socketserver
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

USER_AGENT = (
    "Mozilla/5.0 (compatible; SEO-Overnight-Loop/1.0; +https://github.com/jeremy665/AI-SEO-Agent)"
)

CORE_SEARCH_BOTS = ("Googlebot", "Bingbot")
AI_CRAWLER_BOTS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-SearchBot",
    "Claude-User",
    "PerplexityBot",
    "Google-Extended",
)

LIVE_PROBE_BOTS = [
    ("OAI-SearchBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0"),
    ("ClaudeBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ClaudeBot/1.0"),
    ("PerplexityBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0"),
    ("GPTBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2"),
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
]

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

SKIP_EXT_RE = re.compile(
    r"\.(?:jpg|jpeg|png|gif|webp|svg|ico|pdf|zip|gz|mp4|mp3|woff2?|ttf|css|js|xml|json|docx|pptx|xlsx|csv|txt)$",
    re.IGNORECASE,
)

GENERIC_ANCHORS = frozenset({
    "click here",
    "here",
    "read more",
    "learn more",
    "more",
    "link",
    "this link",
    "website",
})


def normalize_origin(raw: str) -> str:
    cleaned = raw.strip().rstrip("/")
    if not cleaned:
        raise ValueError("Empty origin or URL")
    if not re.match(r"^https?://", cleaned, re.IGNORECASE):
        cleaned = "https://" + cleaned
    sp = urllib.parse.urlsplit(cleaned)
    if not sp.netloc or sp.scheme.lower() not in ("http", "https"):
        raise ValueError(f"Invalid origin or URL: {raw}")
    return f"{sp.scheme.lower()}://{sp.netloc.lower()}"


def normalize_path(raw_path: str) -> str:
    p = raw_path or "/"
    if not p.startswith("/"):
        p = "/" + p
    if p != "/" and p.endswith("/"):
        p = p[:-1]
    return p


def normalize_page_url(url: str) -> str:
    sp = urllib.parse.urlsplit(url)
    return f"{sp.scheme.lower()}://{sp.netloc.lower()}{normalize_path(sp.path)}"


def is_private_host(hostname: str) -> bool:
    if not hostname:
        return True
    low = hostname.lower().rstrip(".")
    if low in ("localhost", "localhost.localdomain") or low.endswith(".local"):
        return True
    try:
        return not ipaddress.ip_address(low).is_global
    except ValueError:
        pass
    try:
        for info in socket.getaddrinfo(low, None):
            if not ipaddress.ip_address(info[4][0]).is_global:
                return True
    except OSError:
        return False
    return False


def fetch_url(
    url: str,
    *,
    user_agent: str = USER_AGENT,
    timeout: float = 12.0,
    max_bytes: int = 2_000_000,
    allow_local: bool = False,
) -> dict[str, Any]:
    sp = urllib.parse.urlsplit(url)
    if not allow_local and is_private_host(sp.hostname or ""):
        return {
            "url": url,
            "final_url": url,
            "status": None,
            "error": "blocked_private_host",
            "headers": {},
            "body": "",
            "bytes": 0,
        }
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml,text/plain;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    ctx = ssl.create_default_context() if sp.scheme == "https" else None
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raw = raw[:max_bytes]
            headers = {k.lower(): v for k, v in resp.headers.items()}
            if headers.get("content-encoding", "").lower() == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except OSError:
                    pass
            body = raw.decode("utf-8", errors="replace")
            return {
                "url": url,
                "final_url": resp.geturl(),
                "status": getattr(resp, "status", resp.getcode()),
                "error": None,
                "headers": headers,
                "body": body,
                "bytes": len(raw),
            }
    except urllib.error.HTTPError as exc:
        body = ""
        headers: dict[str, str] = {}
        try:
            raw = exc.read(65536)
            headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            if headers.get("content-encoding", "").lower() == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except OSError:
                    pass
            body = raw.decode("utf-8", errors="replace")
        except Exception:
            pass
        return {
            "url": url,
            "final_url": exc.geturl() or url,
            "status": exc.code,
            "error": f"HTTP {exc.code}",
            "headers": headers,
            "body": body,
            "bytes": len(body.encode("utf-8", errors="ignore")),
        }
    except Exception as exc:
        return {
            "url": url,
            "final_url": url,
            "status": None,
            "error": f"{type(exc).__name__}: {exc}",
            "headers": {},
            "body": "",
            "bytes": 0,
        }


def parse_robots_txt(text: str) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    sitemaps: list[str] = []
    current_agents: list[str] = []
    seen_rule = False

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [part.strip() for part in line.split(":", 1)]
        low_key = key.lower()
        if low_key == "user-agent":
            if seen_rule:
                current_agents = []
                seen_rule = False
            if val:
                current_agents.append(val.lower())
        elif low_key in ("allow", "disallow"):
            seen_rule = True
            for agent in current_agents:
                groups[agent].append((low_key, val))
        elif low_key == "sitemap":
            if val and val not in sitemaps:
                sitemaps.append(val)
    return dict(groups), sitemaps


def _robots_match(pattern: str, path: str) -> bool:
    if not pattern:
        return False
    end_anchor = pattern.endswith("$")
    core = pattern[:-1] if end_anchor else pattern
    regex = "^" + ".*".join(re.escape(p) for p in core.split("*")) + ("$" if end_anchor else "")
    return re.match(regex, path) is not None


def check_robots_allowed(groups: dict[str, list[tuple[str, str]]], crawler: str, path: str) -> bool:
    low = crawler.lower()
    if low in groups:
        rules = groups[low]
    elif "*" in groups:
        rules = groups["*"]
    else:
        return True
    best_len = -1
    best_dir = "allow"
    for directive, pattern in rules:
        if directive == "disallow" and pattern == "":
            continue
        if _robots_match(pattern, path):
            plen = len(pattern)
            if plen > best_len or (plen == best_len and directive == "allow"):
                best_len = plen
                best_dir = directive
    return best_dir == "allow"


def detect_bot_challenge(status: int | None, body: str) -> bool:
    if status in (401, 403, 429, 503):
        return True
    low = body[:8192].lower()
    return any(sig in low for sig in CHALLENGE_SIGNATURES)


def parse_sitemap_xml(xml_text: str) -> tuple[list[dict[str, str | None]], list[str]]:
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
            for sub in child:
                if sub.tag.split("}")[-1].lower() == "loc" and sub.text:
                    nested.append(sub.text.strip())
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


class DeepHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.in_title = False
        self.in_main = False
        self.main_depth = 0
        self.in_jsonld = False
        self.skip_depth = 0
        self.cur_heading_level: int | None = None
        self.cur_heading_parts: list[str] = []
        self.in_anchor = False
        self.cur_anchor_href: str = ""
        self.cur_anchor_in_main = False
        self.cur_anchor_parts: list[str] = []
        self.in_aeo_block = False
        self.aeo_block_depth = 0
        self.cur_aeo_parts: list[str] = []

        self.title_parts: list[str] = []
        self.headings: list[tuple[int, str, bool]] = []
        self.meta_description: str | None = None
        self.meta_robots: list[str] = []
        self.meta_author: str | None = None
        self.article_modified_time: str | None = None
        self.og: dict[str, str] = {}
        self.twitter: dict[str, str] = {}
        self.canonical: str | None = None
        self.has_llms_alternate = False
        self.jsonld_blocks: list[str] = []
        self._cur_jsonld: list[str] = []

        self.all_links: list[tuple[str, str, bool]] = []
        self.content_images: list[dict[str, Any]] = []
        self.landmarks: set[str] = set()
        self.table_count_in_main = 0
        self.table_with_th_in_main = 0
        self._in_table_in_main = False
        self._cur_table_has_th = False
        self.dl_count_in_main = 0
        self.list_count_in_main = 0
        self.details_count_in_main = 0
        self.aeo_blocks: list[str] = []
        self.text_parts: list[str] = []
        self.has_spa_root = False
        self.script_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        am = {k.lower(): (v if v is not None else "") for k, v in attrs}

        if t == "html" and am.get("lang"):
            self.html_lang = am["lang"].strip()
        elif t == "title":
            self.in_title = True
        elif t in ("header", "nav", "footer", "article"):
            self.landmarks.add(t)
        elif t == "main":
            self.landmarks.add("main")
            self.in_main = True
            self.main_depth += 1
        elif self.in_main and t == "main":
            self.main_depth += 1

        if t in ("style", "noscript", "svg", "template"):
            self.skip_depth += 1
            return
        if t == "script":
            self.script_count += 1
            self.skip_depth += 1
            if "ld+json" in am.get("type", "").lower():
                self.in_jsonld = True
                self._cur_jsonld = []
            return

        if "data-aeo-answer" in am or "data-aeo-summary" in am:
            self.in_aeo_block = True
            self.aeo_block_depth = 1
            self.cur_aeo_parts = []
        elif self.in_aeo_block and t not in ("br", "hr", "img", "input", "meta", "link"):
            self.aeo_block_depth += 1

        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.cur_heading_level = int(t[1])
            self.cur_heading_parts = []
        elif t == "meta":
            name = am.get("name", "").lower().strip()
            prop = am.get("property", "").lower().strip()
            content = am.get("content", "").strip()
            if name == "description" and content and self.meta_description is None:
                self.meta_description = content
            elif name in ("robots", "googlebot") and content:
                self.meta_robots.append(content.lower())
            elif name == "author" and content:
                self.meta_author = content
            elif prop == "article:modified_time" and content:
                self.article_modified_time = content
            elif prop.startswith("og:") and content:
                self.og[prop] = content
            elif name.startswith("twitter:") and content:
                self.twitter[name] = content
        elif t == "link":
            rels = [r.strip().lower() for r in am.get("rel", "").split()]
            href = am.get("href", "").strip()
            if "canonical" in rels and href and self.canonical is None:
                self.canonical = href
            if "alternate" in rels and "llms.txt" in href.lower():
                self.has_llms_alternate = True
        elif t == "a":
            href = am.get("href", "").strip()
            if href:
                self.in_anchor = True
                self.cur_anchor_href = href
                self.cur_anchor_in_main = self.in_main
                self.cur_anchor_parts = []
        elif t == "img":
            aria_hidden = am.get("aria-hidden", "").lower() == "true"
            role_pres = am.get("role", "").lower() in ("presentation", "none")
            is_placeholder = "data-logo-thumb" in am or not am.get("src", "").strip()
            if not aria_hidden and not role_pres and not is_placeholder:
                alt = am.get("alt")
                self.content_images.append({
                    "src": am.get("src", ""),
                    "alt": alt if alt is not None else "",
                    "in_main": self.in_main,
                })
        elif t == "table" and self.in_main:
            self.table_count_in_main += 1
            self._in_table_in_main = True
            self._cur_table_has_th = False
        elif t == "th" and self._in_table_in_main:
            self._cur_table_has_th = True
        elif t == "dl" and self.in_main:
            self.dl_count_in_main += 1
        elif t in ("ul", "ol") and self.in_main:
            self.list_count_in_main += 1
        elif t == "details" and self.in_main:
            self.details_count_in_main += 1
        elif t == "div":
            if am.get("id", "").lower() in ("root", "app", "__next", "__nuxt"):
                self.has_spa_root = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t in ("style", "noscript", "svg", "template"):
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        elif t == "script":
            self.skip_depth = max(0, self.skip_depth - 1)
            if self.in_jsonld:
                self.jsonld_blocks.append("".join(self._cur_jsonld).strip())
                self.in_jsonld = False
                self._cur_jsonld = []
            return

        if self.in_aeo_block:
            self.aeo_block_depth -= 1
            if self.aeo_block_depth <= 0:
                txt = " ".join("".join(self.cur_aeo_parts).split())
                if txt:
                    self.aeo_blocks.append(txt)
                self.in_aeo_block = False
                self.cur_aeo_parts = []

        if t == "main" and self.in_main:
            self.main_depth = max(0, self.main_depth - 1)
            if self.main_depth == 0:
                self.in_main = False
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6") and self.cur_heading_level == int(t[1]):
            txt = " ".join("".join(self.cur_heading_parts).split())
            if txt:
                self.headings.append((self.cur_heading_level, txt, self.in_main))
            self.cur_heading_level = None
            self.cur_heading_parts = []
        elif t == "a" and self.in_anchor:
            anchor_text = " ".join("".join(self.cur_anchor_parts).split())
            self.all_links.append((self.cur_anchor_href, anchor_text, self.cur_anchor_in_main))
            self.in_anchor = False
            self.cur_anchor_href = ""
            self.cur_anchor_parts = []
        elif t == "table" and self._in_table_in_main:
            if self._cur_table_has_th:
                self.table_with_th_in_main += 1
            self._in_table_in_main = False
            self._cur_table_has_th = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_jsonld:
            self._cur_jsonld.append(data)
        if self.skip_depth > 0:
            return
        if self.cur_heading_level is not None:
            self.cur_heading_parts.append(data)
        if self.in_anchor:
            self.cur_anchor_parts.append(data)
        if self.in_aeo_block:
            self.cur_aeo_parts.append(data)
        stripped = data.strip()
        if stripped:
            self.text_parts.append(stripped)


def _inspect_jsonld(raw_blocks: list[str]) -> dict[str, Any]:
    top_types: list[str] = []
    all_types: list[str] = []
    invalid = 0
    has_date_modified = False
    has_author_or_publisher = False
    has_speakable = False

    def walk_all(obj: Any, is_top: bool = False) -> None:
        nonlocal has_date_modified, has_author_or_publisher, has_speakable
        if isinstance(obj, dict):
            t = obj.get("@type")
            t_list = [t] if isinstance(t, str) else ([x for x in t if isinstance(x, str)] if isinstance(t, list) else [])
            for item in t_list:
                all_types.append(item)
                if is_top:
                    top_types.append(item)
                if item == "SpeakableSpecification":
                    has_speakable = True
            if obj.get("dateModified"):
                has_date_modified = True
            if obj.get("author") or obj.get("publisher"):
                has_author_or_publisher = True
            if obj.get("speakable"):
                has_speakable = True
            if "@graph" in obj:
                walk_all(obj["@graph"], is_top=True)
            for k, v in obj.items():
                if k != "@graph" and isinstance(v, (dict, list)):
                    walk_all(v, is_top=False)
        elif isinstance(obj, list):
            for item in obj:
                walk_all(item, is_top=is_top)

    for block in raw_blocks:
        if not block:
            continue
        try:
            parsed = json.loads(block)
            walk_all(parsed, is_top=True)
        except json.JSONDecodeError:
            invalid += 1

    return {
        "top_types": sorted(set(top_types)),
        "all_types": sorted(set(all_types)),
        "invalid_blocks": invalid,
        "has_date_modified": has_date_modified,
        "has_author_or_publisher": has_author_or_publisher,
        "has_speakable": has_speakable,
    }


def analyze_page(
    req_path: str,
    final_path: str,
    status: int | None,
    headers: dict[str, str],
    html: str,
    canonical_origin: str,
    fetch_origin: str,
) -> dict[str, Any]:
    parser = DeepHTMLParser()
    if html:
        try:
            parser.feed(html)
        except Exception:
            pass

    title = " ".join("".join(parser.title_parts).split()) or None
    visible_text = " ".join(parser.text_parts)
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", visible_text)
    word_count = len(words)
    em_dash_count = visible_text.count("\u2014")

    x_robots = headers.get("x-robots-tag", "").lower()
    noindex = any("noindex" in r for r in parser.meta_robots) or ("noindex" in x_robots)
    has_index_follow = any("index" in r and "follow" in r and "noindex" not in r for r in parser.meta_robots)

    norm_final = normalize_path(final_path)
    expected_canonical = normalize_page_url(f"{canonical_origin}{norm_final}")
    canonical_resolved = None
    canonical_matches = False
    if parser.canonical:
        canonical_resolved = urllib.parse.urljoin(f"{canonical_origin}{norm_final}", parser.canonical)
        canonical_matches = normalize_page_url(canonical_resolved) == expected_canonical

    h1s = [txt for lvl, txt, _ in parser.headings if lvl == 1]
    h2s = [txt for lvl, txt, _ in parser.headings if lvl == 2]
    main_heading_levels = [lvl for lvl, _, in_m in parser.headings if in_m] or [lvl for lvl, _, _ in parser.headings]
    heading_skips = sum(1 for a, b in zip(main_heading_levels, main_heading_levels[1:]) if b > a + 1)

    ld = _inspect_jsonld(parser.jsonld_blocks)

    canon_host = (urllib.parse.urlsplit(canonical_origin).hostname or "").lower().removeprefix("www.")
    fetch_host = (urllib.parse.urlsplit(fetch_origin).hostname or "").lower().removeprefix("www.")

    all_internal_paths: set[str] = set()
    body_internal_paths: set[str] = set()
    generic_body_anchors: list[str] = []

    for href, anchor_text, in_main in parser.all_links:
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        resolved = urllib.parse.urljoin(f"{canonical_origin}{norm_final}", href)
        sp = urllib.parse.urlsplit(resolved)
        if sp.scheme not in ("http", "https"):
            continue
        if SKIP_EXT_RE.search(sp.path):
            continue
        lh = (sp.hostname or "").lower().removeprefix("www.")
        if lh in (canon_host, fetch_host):
            dest_path = normalize_path(sp.path)
            if dest_path != norm_final:
                all_internal_paths.add(dest_path)
                if in_main:
                    body_internal_paths.add(dest_path)
                    clean_anchor = re.sub(r"\s+", " ", anchor_text.strip().lower())
                    if clean_anchor in GENERIC_ANCHORS:
                        generic_body_anchors.append(clean_anchor)

    good_alts = [im for im in parser.content_images if len(im["alt"].strip()) >= 5]
    bad_alts = [im for im in parser.content_images if len(im["alt"].strip()) < 5]

    aeo_valid = [
        b for b in parser.aeo_blocks
        if 25 <= len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", b)) <= 120
    ]

    og_complete = all(parser.og.get(k) for k in ("og:title", "og:description", "og:image"))
    tw_complete = all(parser.twitter.get(k) for k in ("twitter:card", "twitter:title", "twitter:description"))
    social_alt_ok = bool(parser.og.get("og:image:alt") or parser.twitter.get("twitter:image:alt"))
    freshness_meta_ok = bool(parser.meta_author or parser.article_modified_time)

    js_only_suspect = bool(status == 200 and word_count < 60 and (parser.has_spa_root or parser.script_count >= 4))

    return {
        "path": norm_final,
        "url": f"{canonical_origin}{norm_final}",
        "status": status,
        "title": title,
        "title_length": len(title) if title else 0,
        "meta_description": parser.meta_description,
        "meta_description_length": len(parser.meta_description) if parser.meta_description else 0,
        "html_lang": parser.html_lang,
        "has_index_follow": has_index_follow,
        "noindex": noindex,
        "canonical": canonical_resolved,
        "canonical_matches_self": canonical_matches,
        "has_llms_alternate": parser.has_llms_alternate,
        "og_complete": og_complete,
        "twitter_complete": tw_complete,
        "social_alt_ok": social_alt_ok,
        "freshness_meta_ok": freshness_meta_ok,
        "h1_count": len(h1s),
        "h2_count": len(h2s),
        "heading_skips": heading_skips,
        "landmarks": sorted(parser.landmarks),
        "content_images_total": len(parser.content_images),
        "content_images_good_alt": len(good_alts),
        "content_images_bad_alt": len(bad_alts),
        "jsonld_top_types": ld["top_types"],
        "jsonld_all_types": ld["all_types"],
        "jsonld_invalid_blocks": ld["invalid_blocks"],
        "jsonld_has_date_modified": ld["has_date_modified"],
        "jsonld_has_author_or_publisher": ld["has_author_or_publisher"],
        "jsonld_has_speakable": ld["has_speakable"],
        "aeo_answer_blocks_count": len(aeo_valid),
        "tables_with_th_in_main": parser.table_with_th_in_main,
        "dl_in_main": parser.dl_count_in_main,
        "lists_in_main": parser.list_count_in_main,
        "details_in_main": parser.details_count_in_main,
        "word_count": word_count,
        "em_dash_count": em_dash_count,
        "js_only_suspect": js_only_suspect,
        "all_internal_outlinks": sorted(all_internal_paths),
        "body_internal_outlinks": sorted(body_internal_paths),
        "generic_body_anchors": generic_body_anchors,
    }


class _QuietStaticHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        if code == 404:
            p404 = Path(self.directory) / "404.html"
            if p404.exists():
                body = p404.read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
        super().send_error(code, message, explain)


class _ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _start_dist_server(dist_dir: Path) -> tuple[_ReusableTCPServer, str]:
    handler = functools.partial(_QuietStaticHandler, directory=str(dist_dir))
    server = _ReusableTCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def _run_verify_cmd(cmd: str, cwd: str | None = None, timeout: int = 180) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "cmd": cmd,
            "passed": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout_tail": "\n".join(proc.stdout.splitlines()[-20:]),
            "stderr_tail": "\n".join(proc.stderr.splitlines()[-20:]),
        }
    except subprocess.TimeoutExpired:
        return {
            "cmd": cmd,
            "passed": False,
            "returncode": 124,
            "stdout_tail": "",
            "stderr_tail": f"verify_cmd timed out after {timeout}s",
        }


def score_site(
    *,
    url: str | None = None,
    dist: str | None = None,
    origin: str | None = None,
    crawl_limit: int = 40,
    timeout: float = 12.0,
    allow_local: bool = False,
    verify_cmd: str | None = None,
    verify_cwd: str | None = None,
) -> dict[str, Any]:
    if not url and not dist:
        raise ValueError("Provide either --url or --dist")

    server: _ReusableTCPServer | None = None
    is_local_dist = False
    try:
        if dist:
            dist_path = Path(dist).resolve()
            if not dist_path.is_dir():
                raise ValueError(f"dist directory does not exist: {dist_path}")
            server, fetch_origin = _start_dist_server(dist_path)
            canonical_origin = normalize_origin(origin) if origin else fetch_origin
            allow_local = True
            is_local_dist = True
        else:
            fetch_origin = normalize_origin(url or "")
            canonical_origin = normalize_origin(origin) if origin else fetch_origin

        # 1. robots.txt
        robots_resp = fetch_url(f"{fetch_origin}/robots.txt", timeout=timeout, allow_local=allow_local)
        robots_groups: dict[str, list[tuple[str, str]]] = {}
        robots_sitemaps: list[str] = []
        if robots_resp["status"] == 200 and robots_resp["body"]:
            robots_groups, robots_sitemaps = parse_robots_txt(robots_resp["body"])

        blocked_search = [b for b in CORE_SEARCH_BOTS if not check_robots_allowed(robots_groups, b, "/")]
        blocked_ai = [b for b in AI_CRAWLER_BOTS if not check_robots_allowed(robots_groups, b, "/")]
        explicit_ai_bots = [
            b for b in AI_CRAWLER_BOTS
            if b.lower() in robots_groups and check_robots_allowed(robots_groups, b, "/")
        ]

        silent_cdn_blocks: list[str] = []
        if not is_local_dist:
            for bot, ua in LIVE_PROBE_BOTS:
                probe = fetch_url(f"{fetch_origin}/", user_agent=ua, timeout=timeout, allow_local=allow_local)
                if check_robots_allowed(robots_groups, bot, "/") and detect_bot_challenge(probe["status"], probe["body"]):
                    silent_cdn_blocks.append(bot)

        # 2. llms.txt & llms-full.txt
        llms_files: dict[str, dict[str, Any]] = {}
        for fname in ("llms.txt", "llms-full.txt"):
            r = fetch_url(f"{fetch_origin}/{fname}", timeout=timeout, allow_local=allow_local)
            ct = r["headers"].get("content-type", "").lower()
            body = r["body"] if r["status"] == 200 else ""
            not_html = ("text/html" not in ct) and not body.lstrip().lower().startswith("<!doctype")
            present = bool(r["status"] == 200 and len(body.strip()) > 30 and not_html)
            llms_files[fname] = {
                "present": present,
                "status": r["status"],
                "chars": len(body) if present else 0,
                "body": body if present else "",
            }

        # 3. Sitemap
        sm_paths: list[str] = []
        for sm in robots_sitemaps:
            sp = urllib.parse.urlsplit(sm)
            sm_paths.append(sp.path or "/sitemap.xml")
        for fb in ("/sitemap.xml", "/sitemap_index.xml"):
            if fb not in sm_paths:
                sm_paths.append(fb)

        sitemap_entries: list[dict[str, str | None]] = []
        seen_sm: set[str] = set()
        sm_queue = list(sm_paths)
        while sm_queue and len(seen_sm) < 10:
            smp = sm_queue.pop(0)
            if smp in seen_sm:
                continue
            seen_sm.add(smp)
            r = fetch_url(f"{fetch_origin}{smp}", timeout=timeout, allow_local=allow_local)
            if r["status"] != 200 or not r["body"]:
                continue
            entries, nested = parse_sitemap_xml(r["body"])
            sitemap_entries.extend(entries)
            for n in nested[:8]:
                np = urllib.parse.urlsplit(n).path or "/sitemap.xml"
                if np not in seen_sm:
                    sm_queue.append(np)

        sitemap_path_set = {
            normalize_path(urllib.parse.urlsplit(e["loc"]).path)
            for e in sitemap_entries
            if e.get("loc") and not SKIP_EXT_RE.search(urllib.parse.urlsplit(e["loc"]).path)
        }
        sitemap_with_lastmod = {
            normalize_path(urllib.parse.urlsplit(e["loc"]).path)
            for e in sitemap_entries
            if e.get("loc") and e.get("lastmod") and re.match(r"^\d{4}-\d{2}-\d{2}", e["lastmod"] or "")
        }

        # 4. Crawl pages
        seed_paths: list[str] = ["/"]
        for p in sorted(sitemap_path_set):
            if p not in seed_paths:
                seed_paths.append(p)

        pages: list[dict[str, Any]] = []
        crawled: set[str] = set()
        queue = list(seed_paths)

        while queue and len(pages) < max(1, crawl_limit):
            target_path = normalize_path(queue.pop(0))
            if target_path in crawled:
                continue
            crawled.add(target_path)

            fetch_target = f"{fetch_origin}{target_path}" + ("/" if target_path != "/" and is_local_dist else "")
            resp = fetch_url(fetch_target, timeout=timeout, allow_local=allow_local)
            if resp["status"] == 404 and is_local_dist and target_path != "/":
                resp = fetch_url(f"{fetch_origin}{target_path}", timeout=timeout, allow_local=allow_local)

            ct = resp["headers"].get("content-type", "").lower()
            if resp["status"] == 200 and ct and ("html" not in ct and "xml" not in ct):
                continue

            final_path = normalize_path(urllib.parse.urlsplit(resp["final_url"]).path)
            page = analyze_page(
                target_path, final_path, resp["status"], resp["headers"], resp["body"], canonical_origin, fetch_origin
            )
            page["error"] = resp["error"]
            pages.append(page)

            for link_path in page["all_internal_outlinks"]:
                if link_path not in crawled and link_path not in queue and not link_path.startswith("/api"):
                    queue.append(link_path)

        # Cross-page link graph
        all_inlinks: Counter[str] = Counter()
        body_inlinks: Counter[str] = Counter()
        for p in pages:
            if p["status"] != 200:
                continue
            for dest in p["all_internal_outlinks"]:
                all_inlinks[dest] += 1
            for dest in p["body_internal_outlinks"]:
                body_inlinks[dest] += 1
        for p in pages:
            p["all_internal_inlinks_count"] = all_inlinks[p["path"]]
            p["body_internal_inlinks_count"] = body_inlinks[p["path"]]

        ok_pages = [p for p in pages if p["status"] == 200 and not p["noindex"]]
        n = max(1, len(ok_pages))
        subpages = [p for p in ok_pages if p["path"] != "/"]
        n_sub = max(1, len(subpages))

        # Check verify_cmd if requested
        verify_res = _run_verify_cmd(verify_cmd, cwd=verify_cwd) if verify_cmd else None

        # Duplicate titles & metas
        title_map: dict[str, list[str]] = defaultdict(list)
        meta_map: dict[str, list[str]] = defaultdict(list)
        for p in ok_pages:
            if p["title"]:
                title_map[p["title"]].append(p["path"])
            if p["meta_description"]:
                meta_map[p["meta_description"]].append(p["path"])
        dup_titles = {k: v for k, v in title_map.items() if len(v) > 1}
        dup_metas = {k: v for k, v in meta_map.items() if len(v) > 1}

        # --- Pillar 1: AI Crawler Access & robots.txt (10.0) ---
        p1 = 0.0
        if robots_resp["status"] == 200:
            p1 += 1.0
        if robots_sitemaps:
            p1 += 1.0
        unblocked_ratio = (len(CORE_SEARCH_BOTS) + len(AI_CRAWLER_BOTS) - len(blocked_search) - len(blocked_ai)) / (
            len(CORE_SEARCH_BOTS) + len(AI_CRAWLER_BOTS)
        )
        cdn_penalty = min(2.0, 0.5 * len(silent_cdn_blocks))
        p1 += max(0.0, 4.0 * unblocked_ratio - cdn_penalty)
        p1 += 4.0 * (len(explicit_ai_bots) / len(AI_CRAWLER_BOTS))

        # --- Pillar 2: AI Discovery Files (10.0) ---
        p2 = 0.0
        llms_txt = llms_files["llms.txt"]
        llms_full = llms_files["llms-full.txt"]
        if llms_txt["present"]:
            p2 += 1.5
            body = llms_txt["body"]
            if re.search(r"^#\s+\S+", body, re.M) and re.search(r"^>\s+\S+", body, re.M):
                p2 += 1.0
            covered = sum(1 for p in ok_pages if p["path"] in body)
            p2 += 1.5 * min(1.0, covered / n)
        if llms_full["present"]:
            body_f = llms_full["body"]
            p2 += 1.0
            if len(body_f) >= 1500:
                p2 += 1.0
            covered_f = sum(1 for p in ok_pages if p["path"] in body_f)
            p2 += 1.0 * min(1.0, covered_f / n)
        llms_alt_ratio = sum(1 for p in ok_pages if p["has_llms_alternate"]) / n
        p2 += 3.0 * llms_alt_ratio

        # --- Pillar 3: Titles, Meta Descriptions & Social Tags (10.0) ---
        good_titles = sum(1 for p in ok_pages if p["title"] and 30 <= p["title_length"] <= 60)
        good_metas = sum(1 for p in ok_pages if p["meta_description"] and 120 <= p["meta_description_length"] <= 160)
        good_social = sum(1 for p in ok_pages if p["og_complete"] and p["twitter_complete"] and p["social_alt_ok"])
        good_fresh_meta = sum(1 for p in ok_pages if p["freshness_meta_ok"])
        p3 = (
            3.0 * (good_titles / n)
            + 3.0 * (good_metas / n)
            + 2.0 * (good_social / n)
            + 2.0 * (good_fresh_meta / n)
        )
        if dup_titles:
            p3 = max(0.0, p3 - 1.5)
        if dup_metas:
            p3 = max(0.0, p3 - 1.5)

        # --- Pillar 4: Canonicals, Indexability & Sitemap Hygiene (10.0) ---
        canon_ok = sum(1 for p in ok_pages if p["canonical_matches_self"]) / n
        in_sitemap = sum(1 for p in ok_pages if p["path"] in sitemap_path_set) / n
        sm_lastmod_ok = sum(1 for p in ok_pages if p["path"] in sitemap_with_lastmod) / n
        lang_robots_ok = sum(1 for p in ok_pages if p["html_lang"] and p["has_index_follow"]) / n
        p4 = 4.0 * canon_ok + 2.0 * in_sitemap + 2.0 * sm_lastmod_ok + 2.0 * lang_robots_ok

        # --- Pillar 5: Headings & Accessibility (10.0) ---
        h1_clean = sum(1 for p in ok_pages if p["h1_count"] == 1 and p["heading_skips"] == 0) / n
        total_imgs = sum(p["content_images_total"] for p in ok_pages)
        good_imgs = sum(p["content_images_good_alt"] for p in ok_pages)
        img_alt_ratio = (good_imgs / total_imgs) if total_imgs > 0 else 1.0
        landmarks_ok = sum(
            1 for p in ok_pages if {"main", "header", "nav", "footer"}.issubset(set(p["landmarks"])) and p["h2_count"] >= 2
        ) / n
        p5 = 3.5 * h1_clean + 4.5 * img_alt_ratio + 2.0 * landmarks_ok

        # --- Pillar 6: Structured Data Depth (JSON-LD) (10.0) ---
        invalid_ld_pages = [p["path"] for p in ok_pages if p["jsonld_invalid_blocks"] > 0]
        org_top_ratio = sum(1 for p in ok_pages if "Organization" in p["jsonld_top_types"]) / n
        date_auth_ratio = sum(
            1 for p in ok_pages if p["jsonld_has_date_modified"] and p["jsonld_has_author_or_publisher"]
        ) / n
        bc_ratio = (sum(1 for p in subpages if "BreadcrumbList" in p["jsonld_top_types"]) / n_sub) if subpages else 1.0
        speakable_ratio = sum(1 for p in ok_pages if p["jsonld_has_speakable"]) / n
        itemlist_pages = sum(1 for p in ok_pages if "ItemList" in p["jsonld_top_types"])
        itemlist_target = min(4, n)
        itemlist_ratio = min(1.0, itemlist_pages / max(1, itemlist_target))
        p6 = (
            (1.5 if not invalid_ld_pages else 0.0)
            + 2.5 * org_top_ratio
            + 2.0 * date_auth_ratio
            + 1.0 * bc_ratio
            + 1.5 * speakable_ratio
            + 1.5 * itemlist_ratio
        )

        # --- Pillar 7: AEO Quotable Answer & Extraction Blocks (10.0) ---
        aeo_ans_ratio = sum(1 for p in ok_pages if p["aeo_answer_blocks_count"] >= 1) / n
        struct_block_ratio = sum(
            1 for p in ok_pages if p["tables_with_th_in_main"] >= 1 or p["dl_in_main"] >= 1
        ) / n
        faq_ratio = sum(
            1 for p in ok_pages if "FAQPage" in p["jsonld_top_types"] and p["details_in_main"] >= 1
        ) / n
        p7 = 4.0 * aeo_ans_ratio + 3.5 * struct_block_ratio + 2.5 * faq_ratio

        # --- Pillar 8: Content Depth & Clean Prose (10.0) ---
        thin_pages = [p["path"] for p in ok_pages if p["word_count"] < 300]
        deep_pages = sum(1 for p in ok_pages if p["word_count"] >= 600) / n
        em_dash_pages = [p["path"] for p in ok_pages if p["em_dash_count"] > 0]
        scannable_ratio = sum(1 for p in ok_pages if p["lists_in_main"] >= 2) / n
        p8 = (
            3.5 * (1.0 - len(thin_pages) / n)
            + 3.5 * deep_pages
            + (1.5 if not em_dash_pages else 0.0)
            + 1.5 * scannable_ratio
        )

        # --- Pillar 9: Internal Link Graph & Topical Mesh (10.0) ---
        dead_ends = [p["path"] for p in ok_pages if len(p["all_internal_outlinks"]) == 0]
        orphans = [p["path"] for p in subpages if p["all_internal_inlinks_count"] == 0]
        body_out_ok = sum(1 for p in ok_pages if len(p["body_internal_outlinks"]) >= 6) / n
        body_in_ok = (sum(1 for p in subpages if p["body_internal_inlinks_count"] >= 2) / n_sub) if subpages else 1.0
        bad_anchors_pages = [p["path"] for p in ok_pages if p["generic_body_anchors"]]
        p9 = (
            2.5 * (1.0 - min(1.0, (len(dead_ends) + len(orphans)) / n))
            + 3.5 * body_out_ok
            + 2.5 * body_in_ok
            + 1.5 * (1.0 - len(bad_anchors_pages) / n)
        )

        # --- Pillar 10: Crawl Integrity & Build Gate (10.0) ---
        http_errors = [p["path"] for p in pages if p["status"] is None or p["status"] >= 400]
        js_shells = [p["path"] for p in ok_pages if p["js_only_suspect"]]
        p10_crawl = 5.0 * (1.0 - min(1.0, (len(http_errors) + len(js_shells)) / max(1, len(pages))))
        verify_ok = True if verify_res is None else verify_res["passed"]
        p10_gate = 5.0 if (verify_ok and not dup_titles and not dup_metas) else 0.0
        p10 = p10_crawl + p10_gate

        pillars = {
            "ai_crawlers": round(p1, 2),
            "ai_discovery": round(p2, 2),
            "titles_metas_social": round(p3, 2),
            "canonicals_indexability": round(p4, 2),
            "headings_accessibility": round(p5, 2),
            "structured_data": round(p6, 2),
            "aeo_answer_blocks": round(p7, 2),
            "content_depth": round(p8, 2),
            "internal_linking": round(p9, 2),
            "crawl_integrity": round(p10, 2),
        }
        total_score = round(sum(pillars.values()), 2)

        # Hard regression guardrails
        guardrail_failures: list[str] = []
        if verify_res is not None and not verify_res["passed"]:
            guardrail_failures.append(f"verify_cmd_failed(exit={verify_res['returncode']})")
        if http_errors:
            guardrail_failures.append(f"http_errors({len(http_errors)}): {http_errors[:3]}")
        if invalid_ld_pages:
            guardrail_failures.append(f"invalid_jsonld({len(invalid_ld_pages)}): {invalid_ld_pages[:3]}")
        if dup_titles:
            guardrail_failures.append(f"duplicate_titles({len(dup_titles)})")
        if dup_metas:
            guardrail_failures.append(f"duplicate_metas({len(dup_metas)})")
        missing_canon = [p["path"] for p in ok_pages if not p["canonical_matches_self"]]
        if missing_canon:
            guardrail_failures.append(f"mismatched_canonical({len(missing_canon)}): {missing_canon[:3]}")
        if em_dash_pages:
            guardrail_failures.append(f"em_dash_detected({len(em_dash_pages)}): {em_dash_pages[:3]}")
        if len(ok_pages) == 0:
            guardrail_failures.append("zero_indexable_pages")

        # Ranked top gaps for the loop agent
        gaps: list[dict[str, Any]] = []
        if not llms_txt["present"]:
            gaps.append({"pillar": "ai_discovery", "gap": "missing /llms.txt", "pages": ["/llms.txt"]})
        if not llms_full["present"]:
            gaps.append({"pillar": "ai_discovery", "gap": "missing /llms-full.txt", "pages": ["/llms-full.txt"]})
        missing_llms_alt = [p["path"] for p in ok_pages if not p["has_llms_alternate"]]
        if missing_llms_alt:
            gaps.append({"pillar": "ai_discovery", "gap": f"missing <link rel='alternate' href='/llms.txt'> ({len(missing_llms_alt)} pages)", "pages": missing_llms_alt})
        missing_ai_bots = [b for b in AI_CRAWLER_BOTS if b not in explicit_ai_bots]
        if missing_ai_bots:
            gaps.append({"pillar": "ai_crawlers", "gap": f"robots.txt missing explicit rules for {len(missing_ai_bots)} AI crawlers", "pages": missing_ai_bots})
        bad_alt_pages = [f"{p['path']}({p['content_images_bad_alt']})" for p in ok_pages if p["content_images_bad_alt"] > 0]
        if bad_alt_pages:
            gaps.append({"pillar": "headings_accessibility", "gap": f"images missing descriptive alt ({total_imgs - good_imgs}/{total_imgs})", "pages": bad_alt_pages})
        no_org_pages = [p["path"] for p in ok_pages if "Organization" not in p["jsonld_top_types"]]
        if no_org_pages:
            gaps.append({"pillar": "structured_data", "gap": f"missing top-level Organization JSON-LD ({len(no_org_pages)} pages)", "pages": no_org_pages})
        no_date_auth = [p["path"] for p in ok_pages if not (p["jsonld_has_date_modified"] and p["jsonld_has_author_or_publisher"])]
        if no_date_auth:
            gaps.append({"pillar": "structured_data", "gap": f"missing dateModified/author in JSON-LD ({len(no_date_auth)} pages)", "pages": no_date_auth})
        no_speak = [p["path"] for p in ok_pages if not p["jsonld_has_speakable"]]
        if no_speak:
            gaps.append({"pillar": "structured_data", "gap": f"missing SpeakableSpecification ({len(no_speak)} pages)", "pages": no_speak})
        if itemlist_pages < itemlist_target:
            gaps.append({"pillar": "structured_data", "gap": f"ItemList JSON-LD on {itemlist_pages}/{itemlist_target} hub/collection pages", "pages": [p["path"] for p in ok_pages if "ItemList" not in p["jsonld_top_types"]][:6]})
        no_aeo_ans = [p["path"] for p in ok_pages if p["aeo_answer_blocks_count"] == 0]
        if no_aeo_ans:
            gaps.append({"pillar": "aeo_answer_blocks", "gap": f"missing quotable data-aeo-answer block ({len(no_aeo_ans)} pages)", "pages": no_aeo_ans})
        no_table = [p["path"] for p in ok_pages if p["tables_with_th_in_main"] == 0 and p["dl_in_main"] == 0]
        if no_table:
            gaps.append({"pillar": "aeo_answer_blocks", "gap": f"missing structured <table>/<dl> extraction block ({len(no_table)} pages)", "pages": no_table})
        no_faq = [p["path"] for p in ok_pages if not ("FAQPage" in p["jsonld_top_types"] and p["details_in_main"] >= 1)]
        if no_faq:
            gaps.append({"pillar": "aeo_answer_blocks", "gap": f"missing visible FAQ + FAQPage JSON-LD ({len(no_faq)} pages)", "pages": no_faq})
        no_fresh_meta = [p["path"] for p in ok_pages if not p["freshness_meta_ok"]]
        if no_fresh_meta:
            gaps.append({"pillar": "titles_metas_social", "gap": f"missing meta author / article:modified_time ({len(no_fresh_meta)} pages)", "pages": no_fresh_meta})
        if thin_pages:
            gaps.append({"pillar": "content_depth", "gap": f"thin pages under 300 words ({len(thin_pages)})", "pages": thin_pages})
        under_600 = [f"{p['path']}({p['word_count']}w)" for p in ok_pages if p["word_count"] < 600]
        if under_600:
            gaps.append({"pillar": "content_depth", "gap": f"pages under 600 words ({len(under_600)})", "pages": under_600})
        low_body_out = [f"{p['path']}({len(p['body_internal_outlinks'])})" for p in ok_pages if len(p["body_internal_outlinks"]) < 6]
        if low_body_out:
            gaps.append({"pillar": "internal_linking", "gap": f"pages with <6 contextual <main> body links ({len(low_body_out)})", "pages": low_body_out})
        low_body_in = [f"{p['path']}({p['body_internal_inlinks_count']})" for p in subpages if p["body_internal_inlinks_count"] < 2]
        if low_body_in:
            gaps.append({"pillar": "internal_linking", "gap": f"subpages with <2 contextual body inlinks ({len(low_body_in)})", "pages": low_body_in})

        return {
            "scored_at": datetime.now(timezone.utc).isoformat(),
            "origin": canonical_origin,
            "mode": "dist" if is_local_dist else "url",
            "total_score": total_score,
            "max_score": 100.0,
            "guardrails_passed": len(guardrail_failures) == 0,
            "guardrail_failures": guardrail_failures,
            "pillars": pillars,
            "summary": {
                "pages_crawled": len(pages),
                "indexable_pages": len(ok_pages),
                "http_errors": len(http_errors),
                "llms_txt": llms_txt["present"],
                "llms_full_txt": llms_full["present"],
                "explicit_ai_crawlers": len(explicit_ai_bots),
                "content_images_total": total_imgs,
                "content_images_bad_alt": total_imgs - good_imgs,
                "thin_pages_under_300": len(thin_pages),
                "pages_under_600": len(under_600),
                "silent_cdn_blocks": silent_cdn_blocks,
            },
            "verify_cmd": verify_res,
            "gaps": gaps,
            "pages": pages,
        }
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()


def format_report(report: dict[str, Any]) -> str:
    lines = [
        f"SEO + AEO Loop Score: {report['total_score']:.2f} / 100.00  ({report['origin']})",
        f"Guardrails: {'PASS' if report['guardrails_passed'] else 'FAIL -> ' + '; '.join(report['guardrail_failures'])}",
        f"Pages: {report['summary']['indexable_pages']} indexable ({report['summary']['pages_crawled']} crawled) | "
        f"llms.txt: {'yes' if report['summary']['llms_txt'] else 'no'} | "
        f"AI bots explicit: {report['summary']['explicit_ai_crawlers']}/8 | "
        f"Missing img alt: {report['summary']['content_images_bad_alt']}/{report['summary']['content_images_total']}",
        "",
        "Pillar breakdown:",
    ]
    for name, val in report["pillars"].items():
        bar = "#" * int(round(val)) + "." * (10 - int(round(val)))
        lines.append(f"  {name:24s} [{bar}] {val:5.2f} / 10.00")
    if report["gaps"]:
        lines.append("")
        lines.append(f"Top actionable gaps ({len(report['gaps'])}):")
        for g in report["gaps"][:10]:
            sample = ", ".join(str(x) for x in g["pages"][:4])
            lines.append(f"  - [{g['pillar']}] {g['gap']} -> {sample}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic 0-100 SEO + AEO scorer for autonomous keep/revert loops.")
    ap.add_argument("--url", help="Live or staging base URL to crawl (e.g. https://example.com)")
    ap.add_argument("--dist", help="Local built static site directory (served on ephemeral 127.0.0.1 port)")
    ap.add_argument("--origin", help="Canonical site origin when scoring --dist or localhost (e.g. https://example.com)")
    ap.add_argument("--crawl", type=int, default=40, help="Max pages to crawl (default 40)")
    ap.add_argument("--timeout", type=float, default=12.0, help="HTTP timeout in seconds")
    ap.add_argument("--allow-local", action="store_true", help="Allow loopback/localhost URLs")
    ap.add_argument("--verify-cmd", help="Optional shell command that must exit 0 (e.g. 'npm run check')")
    ap.add_argument("--verify-cwd", help="Working directory for --verify-cmd")
    ap.add_argument("--out", help="Write full JSON report to this path")
    ap.add_argument("--json", action="store_true", help="Print JSON to stdout instead of summary text")
    args = ap.parse_args(argv)

    report = score_site(
        url=args.url,
        dist=args.dist,
        origin=args.origin,
        crawl_limit=args.crawl,
        timeout=args.timeout,
        allow_local=args.allow_local,
        verify_cmd=args.verify_cmd,
        verify_cwd=args.verify_cwd,
    )
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report(report))
    return 0 if report["guardrails_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
