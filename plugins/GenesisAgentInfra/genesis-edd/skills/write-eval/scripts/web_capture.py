"""Build and verify Web Replay snapshots offline. Only read_public uses the network."""

import ipaddress
import json
import re
import socket
import ssl
from contextlib import closing
from html import escape, unescape
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urljoin, urlsplit

MAX_BYTES = 384 * 1024
MAX_PAGES = 64
_PAGE_BYTES = 1024 * 1024
_TOTAL_BYTES = 2 * _PAGE_BYTES
_TIMEOUT = 5

_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_PATH = re.compile(r"/(?:[A-Za-z0-9_.~/-]|%20)*")
_PAIR = re.compile(r"([A-Za-z0-9_.~-]+)=((?:[A-Za-z0-9_.~+-]|%20)+)")
_PRIVATE_KEY = re.compile(
    r"auth(?!ors?$)|cookie|csrf|xsrf|credential|jwt|nonce|passw|pwd|secret|session|"
    r"signature|token|api[_.-]?key|access[_.-]?key|(?:^|[_.-])(?:code|key|sid|sig|state|otp)$|"
    r"callback|redirect|return|continue|next|url|uri$|email|action|method|delete|remove|execute", re.I)
# A guard against common capture mistakes. Authors must still review all source
# content and use only public or synthetic examples.
_PRIVATE = re.compile(
    r"\b(?:log[ -]?in|sign[ -]?in|log[ -]?out|sign[ -]?out|private|confidential|"
    r"password|passwd|pwd|authorization|set-cookie|session[ _-]?id|api[ _-]?key|access[ _-]?token|"
    r"refresh[ _-]?token|client[ _-]?secret|csrf[ _-]?token|bearer\s+\S+|"
    r"(?:auth|cookie|session|secret|token|signature)[\"']?\s*[:=]|"
    r"sk-[a-z0-9_-]{12,}|gh[pousr]_[a-z0-9_]{12,}|github_pat_|xox[baprs]-|"
    r"AKIA[A-Z0-9]{16}|eyJ[\w-]+\.[\w-]+\.[\w-]+)|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|://[^/\s<>]{1,128}@|[\w.+-]@[\w.-]+\.[a-z]{2,}", re.I)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]")


def encode(snapshot: dict) -> bytes:
    """The single byte representation used for size checks and content hashes."""
    return json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _public(text):
    if _CONTROL.search(text) or _PRIVATE.search(text):
        raise ValueError("Web Replay requires reviewed public pages without private data or credentials")


def _origin(origin):
    if not isinstance(origin, str) or not origin.startswith("https://"):
        raise ValueError("expected a canonical HTTPS origin")
    host = origin[len("https://"):]
    labels = host.split(".")
    if (len(host) > 253 or len(labels) < 2 or not all(_LABEL.fullmatch(label) for label in labels)
            or not labels[-1][0].isalpha() or labels[-1] in {"localhost", "local", "internal"}):
        raise ValueError("expected a lowercase HTTPS DNS origin without credentials, port or path")
    _public(host)


def _path(path):
    if not isinstance(path, str) or len(path) > 2048:
        raise ValueError("expected a page path")
    route, mark, query = path.partition("?")
    if (not _PATH.fullmatch(route) or "//" in route or route.startswith("/__standin")
            or any(segment.startswith(".") for segment in route.split("/"))):
        raise ValueError("expected a root-relative page path with no traversal or fragment")
    _public(path.replace("%20", " ").replace("+", " "))
    if mark:
        seen = set()
        for pair in query.split("&"):
            match = _PAIR.fullmatch(pair)
            if not match or _PRIVATE_KEY.search(match[1]) or match[1].lower() in seen:
                raise ValueError("expected distinct, public query parameters with simple values")
            seen.add(match[1].lower())


# Also exclude transition and special-purpose ranges which some supported
# Python versions count as global, including IPv4-embedded IPv6 destinations.
_EXCLUDED = tuple(map(ipaddress.ip_network, (
    "192.0.0.0/24", "192.88.99.0/24", "2001::/23", "2002::/16", "3fff::/20",
)))
_UNICAST6 = ipaddress.ip_network("2000::/3")


def _public_address(host):
    # Request the absolute DNS name once. Reject mixed private/public answers.
    answers = socket.getaddrinfo(host + ".", 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    if not answers:
        raise ValueError("Web Replay requires a public DNS address")
    addresses = []
    for family, _, _, _, address in answers:
        ip = ipaddress.ip_address(address[0])
        if (not ip.is_global or ip.is_multicast or ip.is_reserved or any(ip in net for net in _EXCLUDED)
                or ip.version == 6 and (ip not in _UNICAST6 or ip.scope_id is not None)):
            raise ValueError("Web Replay refuses non-public destinations")
        addresses.append((ip.version, family, str(ip)))
    _, family, address = min(addresses)
    return family, address


def _read_html(response, limit):
    header = response.getheader
    if (response.status != 200 or header("Location") or header("Refresh") or header("WWW-Authenticate")
            or re.search(r"private|no-store", header("Cache-Control", ""), re.I)
            or re.search(r"cookie|authorization|\*", header("Vary", ""), re.I)):
        raise ValueError("expected a public HTTP 200 response without redirects or account state")
    if (not re.fullmatch(r'text/html(?:\s*;\s*charset\s*=\s*(?:utf-8|"utf-8"))?',
                         header("Content-Type", "").strip(), re.I)
            or header("Content-Encoding", "identity").lower() != "identity"):
        raise ValueError("expected uncompressed UTF-8 text/html")
    length = header("Content-Length")
    if length is not None and (not re.fullmatch(r"[0-9]{1,10}", length) or int(length) > limit):
        raise ValueError("invalid or oversized Web Replay response")
    raw = response.read(limit + 1)
    if len(raw) > limit or (length is not None and int(length) != len(raw)):
        raise ValueError("oversized or incomplete Web Replay response")
    html = raw.decode("utf-8-sig")
    _public(unescape(html))
    return html, len(raw)


def read_public(origin: str, paths: list[str]) -> dict:
    """Read explicitly approved public paths into memory for capture(). No crawling."""
    _origin(origin)
    if not isinstance(paths, list) or not 1 <= len(paths) <= MAX_PAGES:
        raise ValueError(f"expected 1 to {MAX_PAGES} public paths")
    for path in paths:
        _path(path)
    if len(set(paths)) != len(paths):
        raise ValueError("duplicate Web Replay page path")
    host = origin[len("https://"):]
    pages = []
    remaining = _TOTAL_BYTES
    try:
        family, address = _public_address(host)
        context = ssl.create_default_context()
        for path in paths:
            # A direct numeric connection avoids proxies and a second DNS lookup.
            # Retain the approved name for TLS verification, SNI and the Host header.
            conn = HTTPSConnection(host, timeout=_TIMEOUT, context=context)
            with closing(conn), socket.socket(family, socket.SOCK_STREAM) as sock:
                sock.settimeout(_TIMEOUT)
                sock.connect((address, 443))
                conn.auto_open = False
                conn.sock = context.wrap_socket(sock, server_hostname=host)
                conn.request("GET", path, headers={"Accept": "text/html", "Connection": "close"})
                with conn.getresponse() as response:
                    html, size = _read_html(response, min(_PAGE_BYTES, remaining))
            pages.append({"path": path, "html": html})
            remaining -= size
    except (HTTPException, OSError, UnicodeError):
        raise ValueError("could not read the approved public HTTPS pages") from None
    return {"origin": origin, "pages": pages}


# Only these elements and attributes can reach the page. No raw markup,
# resource references, inline CSS, form controls or event handlers survive.
_TAGS = set("""
    main article section header footer aside nav address div span p h1 h2 h3 h4 h5 h6
    a b i s u strong em small sub sup mark time abbr q blockquote cite code pre kbd samp
    ul ol li dl dt dd table caption thead tbody tfoot tr th td figure figcaption br hr
""".split())
_ATTRS = {"class", "id", "data-testid", "title", "role", "aria-label", "aria-current"}
_DROP = {"script", "style", "noscript", "template", "iframe", "object", "svg", "math",
         "canvas", "audio", "video", "textarea", "select"}
_VOID = set("area base br col embed hr img input link meta param source track wbr".split())
_BANNER = "<aside><strong>Web Replay</strong> · Offline, read-only</aside>"


def _opening(tag, kept):
    fields = "".join(f' {key}="{escape(value)}"' for key, value in sorted(kept.items()))
    return f"<{tag}{fields}>"


class _Page(HTMLParser):
    def __init__(self, origin, path, paths):
        super().__init__()
        self.origin, self.base, self.paths = origin, origin + path, paths
        self.has_base = False
        self.links = []
        self.body, self.title, self.text, self.stack = [], [], [], []

    def _resolve(self, href):
        if (not href or href.startswith("//") or "\\" in href or
                any(ch.isspace() or ord(ch) < 32 for ch in href)):
            return None
        try:
            ref = urlsplit(href)
            # urljoin can collapse repeated slashes, inherit a cleared query
            # or interpret a malformed absolute URL as a local path.
            if ("//" in ref.path or not _PATH.fullmatch("/" + ref.path)
                    or href.partition("#")[0].endswith("?")
                    or (ref.scheme and f"{ref.scheme}://{ref.netloc}" != self.origin)
                    or (not ref.scheme and self.base is None)):
                return None
            return urljoin(self.base or self.origin, href)
        except ValueError:
            return None

    def _link(self, href):
        resolved = self._resolve(href)
        if not resolved:
            return None
        url = urlsplit(resolved)
        if f"{url.scheme}://{url.netloc}" != self.origin:
            return None
        if "#" in href and not re.fullmatch(r"[A-Za-z0-9_.~-]+", url.fragment):
            return None
        target = (url.path or "/") + ("?" + url.query if url.query else "")
        if target in self.paths:
            return target + ("#" + url.fragment if url.fragment else "")
        return None

    def handle_starttag(self, tag, attrs):
        attrs = dict(reversed(attrs))  # HTML keeps the first duplicate attribute.
        hidden = (tag in _DROP or "hidden" in attrs or attrs.get("aria-hidden") == "true"
                  or re.search(r"display\s*:\s*none|visibility\s*:\s*hidden", attrs.get("style") or "", re.I))
        parent = self.stack[-1][1] if self.stack else "body"
        region = "title" if tag == "title" else parent
        if hidden or parent == "hidden":
            region = "hidden"
        # The document base applies even when hidden. An external or ambiguous
        # base disables relative references, including root-relative links.
        if (tag == "base" and not self.has_base and "href" in attrs
                and not any(name in _DROP or name == "title" for name, _ in self.stack)):
            self.has_base = True
            if attrs["href"]:
                self.base = self._resolve(attrs["href"])
        if tag not in _VOID:
            self.stack.append((tag, region))
        if region != "body" or tag not in _TAGS:
            return
        kept = {k: v for k, v in attrs.items() if k in _ATTRS and v}
        if tag == "a" and attrs.get("href"):
            self.links.append((len(self.body), kept, attrs["href"]))
        self.body.append(_opening(tag, kept))

    def handle_endtag(self, tag):
        if tag in _VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                while len(self.stack) > i:
                    name, region = self.stack.pop()
                    if region == "body" and name in _TAGS:
                        self.body.append(f"</{name}>")
                break

    def handle_data(self, data):
        region = self.stack[-1][1] if self.stack else "body"
        if region == "title":
            self.title.append(data)
        elif region == "body":
            self.text.append(data)
            self.body.append(escape(data, quote=False))

    def render(self, html):
        _public(unescape(html))
        try:
            self.feed(html)
            self.close()
        except (AssertionError, ValueError):
            raise ValueError("invalid source HTML") from None
        while self.stack:
            self.handle_endtag(self.stack[-1][0])
        # A base late in the source affects earlier anchors too.
        for index, kept, href in self.links:
            if target := self._link(href):
                self.body[index] = _opening("a", dict(kept, href=target))
        text = "".join(self.text)
        if not text.strip():
            raise ValueError("expected visible text on each read-only page")
        _public(text)
        title = escape("".join(self.title).strip() or "Web Replay", quote=False)
        body = "".join(self.body)
        result = (f'<!doctype html><html><head><meta charset="utf-8"><title>{title}</title></head>'
                  f'<body>{_BANNER}{body}</body></html>')
        _public(unescape(result))
        return result


def _build(data, *, verify):
    keys = {"origin", "pages", "version"} if verify else {"origin", "pages"}
    if not isinstance(data, dict) or data.keys() != keys:
        raise ValueError("unexpected Web Replay fields")
    if verify and (type(data["version"]) is not int or data["version"] != 1):
        raise ValueError("unsupported Web Replay version")
    origin, pages = data["origin"], data["pages"]
    _origin(origin)
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES:
        raise ValueError(f"expected 1 to {MAX_PAGES} Web Replay pages")
    paths = {}
    for page in pages:
        if not isinstance(page, dict) or page.keys() != {"path", "html"} or not isinstance(page["html"], str):
            raise ValueError("expected only path and HTML per page")
        path, html = page["path"], page["html"]
        _path(path)
        if path in paths:
            raise ValueError("duplicate Web Replay page path")
        paths[path] = html
    rendered = []
    for path in sorted(paths):
        html = paths[path].replace(_BANNER, "", 1) if verify else paths[path]
        rendered.append({"path": path, "html": _Page(origin, path, paths).render(html)})
    snapshot = {"version": 1, "origin": origin, "pages": rendered}
    if len(encode(snapshot)) > MAX_BYTES:
        raise ValueError("Web Replay snapshot exceeds 384 KiB")
    return snapshot


def capture(source: dict) -> dict:
    """Turn a local {origin, pages: [{path, html}]} export into a snapshot."""
    return _build(source, verify=False)


def validate(snapshot: dict) -> None:
    """Require the exact inert representation, including page order and links."""
    if _build(snapshot, verify=True) != snapshot:
        raise ValueError("non-canonical or unsafe Web Replay snapshot")
