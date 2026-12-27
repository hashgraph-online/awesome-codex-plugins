#!/usr/bin/env python3
"""Read robots.txt and report which search and AI crawlers may fetch a URL (RFC 9309 matching)."""
import argparse
import re
import sys
from urllib.parse import urlsplit

from _common import emit, normalise_url, request

BOTS = ["Googlebot", "Bingbot", "Applebot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot",
        "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended",
        "Applebot-Extended", "CCBot"]


def parse(text):
    groups, sitemaps, signals = [], [], {}
    group, collecting_agents = None, False
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if not collecting_agents:
                group = {"agents": [], "rules": []}
                groups.append(group)
            group["agents"].append(value.lower())
            collecting_agents = True
            continue
        if key == "sitemap":
            sitemaps.append(value)
            continue
        collecting_agents = False
        if key in ("allow", "disallow") and group is not None and value:
            group["rules"].append((key == "allow", value))
        elif key == "content-signal":
            for pair in value.split(","):
                if "=" in pair:
                    name, setting = pair.split("=", 1)
                    # A value may start with a path ("/blog/ search=yes"); keep the signal name.
                    signals[name.split()[-1].strip().lower()] = setting.strip().lower()
    return {"groups": groups, "sitemaps": sitemaps, "content_signals": signals}


def rules_for(groups, bot):
    token = bot.lower()
    names = [token] + (["googlebot"] if token == "applebot" else []) + ["*"]
    for name in names:
        matching = [group for group in groups if name in group["agents"]]
        if matching:
            return [rule for group in matching for rule in group["rules"]]
    return []


def matches(pattern, path):
    anchored = pattern.endswith("$")
    if anchored:
        pattern = pattern[:-1]
    regex = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.match(regex + ("$" if anchored else ""), path) is not None


def allowed(groups, bot, path):
    best_length, verdict = -1, True
    for allow, pattern in rules_for(groups, bot):
        if matches(pattern, path):
            if len(pattern) > best_length or (len(pattern) == best_length and allow):
                best_length, verdict = len(pattern), allow
    return verdict


def check(url):
    parts = urlsplit(normalise_url(url))
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    result = {"robots_url": robots_url, "path": path, "status": None, "found": False,
              "blocked": False, "block_reason": None, "warnings": [],
              "bots": {}, "sitemaps": [], "content_signals": {}}
    response = request(robots_url, accept="text/plain,*/*")
    status = response["status"]
    result.update(status=status, blocked=response["blocked"], block_reason=response["block_reason"])
    if response["blocked"]:
        result["warnings"].append("robots.txt is blocked by a WAF, crawler rules are unknown")
        result["bots"] = {bot: "unknown" for bot in BOTS}
        return result
    if status >= 500:
        result["warnings"].append("robots.txt returns a server error, crawlers treat this as disallow all")
        result["bots"] = {bot: "disallowed" for bot in BOTS}
        return result
    text = response["text"] if status == 200 else ""
    if text.lstrip()[:1] == "<":
        result["warnings"].append("robots.txt returns HTML, not a robots file")
        text = ""
    parsed = parse(text)
    result.update(found=bool(text), sitemaps=parsed["sitemaps"],
                  content_signals=parsed["content_signals"])
    result["bots"] = {bot: "allowed" if allowed(parsed["groups"], bot, path) else "disallowed"
                      for bot in BOTS}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args(argv)
    try:
        emit(check(args.url))
    except OSError as error:
        emit({"url": normalise_url(args.url), "error": str(error)})
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
