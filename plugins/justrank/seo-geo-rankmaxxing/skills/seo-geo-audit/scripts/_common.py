"""Shared HTTP, block detection and command line helpers. Standard library only."""
import gzip
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zlib
from urllib.parse import urlsplit

USER_AGENTS = {
    "browser": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
               "Chrome/130.0 Safari/537.36",
    "googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "gptbot": "Mozilla/5.0 (compatible; GPTBot/1.1; +https://openai.com/gptbot)",
    "oai-searchbot": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
    "claudebot": "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "perplexitybot": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}
MAX_BYTES = 52 * 1024 * 1024
# Response headers that show a CDN or firewall made the decision.
WAF_HEADERS = ("cf-mitigated", "x-amzn-waf-action", "x-datadome", "x-sucuri-id", "x-sucuri-block",
               "x-iinfo", "sg-captcha")
WAF_SERVERS = ("cloudflare", "akamaighost", "sucuri", "ddos-guard", "imperva", "datadome",
               "awselb", "cloudfront")
CHALLENGE = re.compile(
    r"just a moment\.\.\.|challenge-platform|cf-chl-|attention required!|_incapsula_|"
    r"datadome|sgcaptcha|captcha-delivery|request blocked|access denied", re.IGNORECASE)


def is_url(target):
    return urlsplit(target).scheme in ("http", "https")


def normalise_url(target):
    return target if is_url(target) else f"https://{target}"


class _Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        self.hops = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_url(newurl):
            return None
        self.hops.append({"status": code, "url": req.full_url, "location": newurl})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _decompress(body, encoding):
    try:
        if encoding == "gzip" or body[:2] == b"\x1f\x8b":
            return gzip.GzipFile(fileobj=io.BytesIO(body)).read(MAX_BYTES)
        if encoding == "deflate":
            return zlib.decompressobj().decompress(body, MAX_BYTES)
    except (OSError, EOFError, zlib.error):
        pass
    return body


def decode(body, content_type=""):
    match = re.search(r"charset=([\w-]+)", content_type, re.IGNORECASE)
    if not match:
        match = re.search(r"<meta[^>]+charset=[\"']?([\w-]+)", body[:4096].decode("latin-1"), re.IGNORECASE)
    charset = match.group(1) if match else "utf-8"
    try:
        return body.decode(charset, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


def block_reason(status, headers, text):
    """Explain why a CDN or firewall blocked the request, or return None."""
    server = headers.get("server", "")
    signals = [f"{name}: {headers[name]}" for name in WAF_HEADERS if name in headers]
    challenged = "cf-mitigated" in headers or "x-amzn-waf-action" in headers or "sg-captcha" in headers
    if status in (403, 429, 503):
        from_waf_server = any(name in server.lower() for name in WAF_SERVERS)
        marker = CHALLENGE.search(text[:20000])
        # A 503 from a CDN alone is usually an outage, so it needs a challenge signal too.
        hit = signals or marker or status == 429 or (status == 403 and from_waf_server)
        if not hit:
            return None
        if marker:
            signals.append(f"challenge page text '{marker.group(0)}'")
    elif not (status in (200, 202) and challenged):
        return None
    parts = [f"HTTP {status}", f"server: {server or 'not sent'}"] + signals
    return ", ".join(parts)


def request(url, agent="browser", accept=None, timeout=30):
    """GET a URL. HTTP errors are returned as responses; network errors raise OSError."""
    redirects = _Redirects()
    opener = urllib.request.build_opener(redirects)
    req = urllib.request.Request(normalise_url(url), headers={
        "User-Agent": USER_AGENTS[agent],
        "Accept": accept or "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en,pl;q=0.8",
        "Accept-Encoding": "gzip",
    })
    try:
        response = opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as error:
        response = error
    except (urllib.error.URLError, ValueError) as error:
        raise OSError(getattr(error, "reason", error)) from error
    with response:
        headers = {}
        for name, value in response.headers.items():
            name = name.lower()
            headers[name] = f"{headers[name]}, {value}" if name in headers else value
        body = _decompress(response.read(MAX_BYTES), headers.get("content-encoding", ""))
        status, final_url = response.getcode(), response.geturl()
    text = decode(body, headers.get("content-type", ""))
    reason = block_reason(status, headers, text)
    headers.pop("set-cookie", None)
    return {
        "status": status, "final_url": final_url, "headers": headers, "body": body, "text": text,
        "redirects": redirects.hops, "blocked": reason is not None, "block_reason": reason,
    }


class Unreadable(Exception):
    """The page cannot be judged: blocked, HTTP error, network error or missing file."""

    def __init__(self, details):
        super().__init__(details.get("error") or details.get("block_reason"))
        self.details = details


def load_html(target, agent="browser"):
    """Return (html, base_url, headers) for a URL or a local HTML file."""
    if not is_url(target) and os.path.isfile(target):
        with open(target, "rb") as handle:
            return decode(handle.read(MAX_BYTES)), None, {}
    url = normalise_url(target)
    try:
        response = request(url, agent)
    except OSError as error:
        raise Unreadable({"url": url, "status": None, "blocked": False, "error": str(error)}) from error
    if response["blocked"] or response["status"] >= 400:
        raise Unreadable({
            "url": response["final_url"],
            "status": response["status"],
            "server": response["headers"].get("server"),
            "blocked": response["blocked"],
            "block_reason": response["block_reason"],
            "error": None if response["blocked"] else f"HTTP {response['status']}",
        })
    return response["text"], response["final_url"], response["headers"]


def emit(data):
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    print()


def run_on_html(target, agent, build):
    """Print build(html, base_url, headers), or why the page could not be read (exit 2)."""
    try:
        html, base, headers = load_html(target, agent)
    except Unreadable as problem:
        emit(problem.details)
        return 2
    emit(build(html, base, headers))
    return 0
