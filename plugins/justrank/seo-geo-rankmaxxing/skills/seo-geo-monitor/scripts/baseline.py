#!/usr/bin/env python3
"""Save the SEO state of pages and list what got worse since an earlier snapshot.

On-page fields come from page_audit.py of the seo-geo-audit skill. Status code,
X-Robots-Tag and JSON-LD types are read here. When CRUX_API_KEY is set, field
Core Web Vitals are saved too.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import _monitor_common as common
import crux

DEFAULT_DIR = Path("rankmaxxing") / "baseline"
PAGE_AUDIT = Path(__file__).resolve().parents[2] / "seo-geo-audit" / "scripts" / "page_audit.py"
USER_AGENT = "Mozilla/5.0 (compatible; rankmaxxing-baseline/1.0)"
PAGE_FIELDS = ("title", "meta_description", "h1", "canonical", "robots_meta", "hreflang", "js_only", "word_count")
# Core Web Vitals limits: (good up to, poor above).
VITALS = {"lcp_ms": (2500, 4000), "inp_ms": (200, 500), "cls": (0.1, 0.25)}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


class JsonLdTypes(HTMLParser):
    """Collect every @type found in application/ld+json blocks."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.types, self._buffer = set(), None

    def handle_starttag(self, tag, attrs):
        if tag == "script" and (dict(attrs).get("type") or "").strip().lower() == "application/ld+json":
            self._buffer = []

    def handle_data(self, data):
        if self._buffer is not None:
            self._buffer.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._buffer is not None:
            try:
                self._walk(json.loads("".join(self._buffer)))
            except ValueError:
                pass  # a broken block counts as missing
            self._buffer = None

    def _walk(self, node):
        if isinstance(node, list):
            for item in node:
                self._walk(item)
        elif isinstance(node, dict):
            kind = node.get("@type")
            self.types.update([kind] if isinstance(kind, str) else [k for k in kind or [] if isinstance(k, str)])
            for value in node.values():
                self._walk(value)


def jsonld_types(html):
    parser = JsonLdTypes()
    parser.feed(html)
    parser.close()
    return sorted(parser.types)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url):
    """Return the status of the address itself and the content after redirects."""
    opener = urllib.request.build_opener(NoRedirect)
    status, current = None, url
    for _ in range(6):
        request = urllib.request.Request(current, headers={"User-Agent": USER_AGENT})
        try:
            response = opener.open(request, timeout=common.TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            code = response.getcode()
            status = status or code
            location = response.headers.get("Location")
            if 300 <= code < 400 and location:
                current = urllib.parse.urljoin(current, location)
                continue
            charset = response.headers.get_content_charset() or "utf-8"
            raw = response.read(5_000_000)
            try:
                html = raw.decode(charset, "replace")
            except LookupError:
                html = raw.decode("utf-8", "replace")
            return {"status": status, "final_status": code, "final_url": current,
                    "x_robots_tag": ", ".join(response.headers.get_all("X-Robots-Tag") or []),
                    "html": html}
    raise OSError("too many redirects")


def audit_html(html, script):
    with tempfile.TemporaryDirectory() as directory:
        page = Path(directory) / "page.html"
        page.write_text(html, encoding="utf-8")
        done = subprocess.run([sys.executable, str(script), str(page)], capture_output=True, text=True, timeout=60)
    if done.returncode != 0:
        raise common.ApiError(f"page_audit.py failed: {done.stderr.strip()[-400:]}")
    return json.loads(done.stdout)


def page_state(url, script, crux_key=None):
    try:
        page = fetch(url)
    except (urllib.error.URLError, OSError, ValueError) as error:
        return {"status": None, "error": str(getattr(error, "reason", error))}
    state = {key: page[key] for key in ("status", "final_status", "final_url", "x_robots_tag")}
    if page["final_status"] != 200:
        return state
    audit = audit_html(page["html"], script)
    state.update({field: audit.get(field) for field in PAGE_FIELDS})
    state["jsonld_types"] = jsonld_types(page["html"])
    if crux_key:
        try:
            vitals = crux.query(url, crux_key, form_factor="PHONE")
        except common.ApiError as error:
            print(f"CrUX skipped for {url}: {error}", file=sys.stderr)
        else:
            if vitals.get("found"):
                state["cwv"] = {name: vitals.get(name) for name in VITALS}
    return state


def load_snapshots(directory):
    """All snapshots, oldest first."""
    found = []
    for path in Path(directory).glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        found.append((data["taken_at"], path, data))
    return [(path, data) for _, path, data in sorted(found, key=lambda item: item[0])]


def save_snapshot(pages, directory, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{now:%Y-%m-%d}.json"
    if path.exists():  # keep the earlier snapshot of the same day
        path = directory / f"{now:%Y-%m-%d-%H%M%S-%f}.json"
    data = {"taken_at": now.isoformat(), "pages": pages}
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def is_noindex(state):
    directives = f"{state.get('robots_meta') or ''},{state.get('x_robots_tag') or ''}".lower()
    return any(word.strip(" :") in ("noindex", "none")
               for part in directives.split(",") for word in part.split())


def rating(name, value):
    good, poor = VITALS[name]
    return 0 if value <= good else 1 if value <= poor else 2


def diff_page(url, before, after):
    changes = []

    def add(field, old, new, severity):
        changes.append({"url": url, "field": field, "before": old, "after": new, "severity": severity})

    old_status, new_status = before.get("final_status"), after.get("final_status")
    if before.get("status") != after.get("status"):
        add("status", before.get("status"), after.get("status"),
            "low" if after.get("status") == 200 else "high")
    elif old_status != new_status:
        add("final_status", old_status, new_status, "low" if new_status == 200 else "high")
    if old_status != 200 or new_status != 200:
        return changes  # without both pages there is nothing to compare

    if before.get("final_url") != after.get("final_url"):
        add("final_url", before.get("final_url"), after.get("final_url"), "medium")
    if is_noindex(before) != is_noindex(after):
        add("noindex", is_noindex(before), is_noindex(after), "high" if is_noindex(after) else "low")
    old, new = before.get("canonical"), after.get("canonical")
    if old != new:
        add("canonical", old, new, "high" if old and not new else "medium")
    old_types = set(before.get("jsonld_types") or [])
    new_types = set(after.get("jsonld_types") or [])
    if old_types != new_types:
        add("jsonld_types", sorted(old_types), sorted(new_types), "high" if old_types - new_types else "low")
    if bool(before.get("js_only")) != bool(after.get("js_only")):
        add("js_only", before.get("js_only"), after.get("js_only"), "high" if after.get("js_only") else "low")
    for field in ("title", "h1", "meta_description", "hreflang"):
        if before.get(field) != after.get(field):
            add(field, before.get(field), after.get(field), "medium")
    for name in VITALS:
        old = (before.get("cwv") or {}).get(name)
        new = (after.get("cwv") or {}).get(name)
        if old is not None and new is not None and rating(name, old) != rating(name, new):
            add(name, old, new, "medium" if rating(name, new) > rating(name, old) else "low")
    return changes


def diff_snapshots(before, after):
    changes = []
    old_pages, new_pages = before["pages"], after["pages"]
    for url in old_pages:
        if url in new_pages:
            changes += diff_page(url, old_pages[url], new_pages[url])
        else:
            changes.append({"url": url, "field": "url", "before": url, "after": None, "severity": "low"})
    return sorted(changes, key=lambda change: SEVERITY_ORDER[change["severity"]])


def command_snapshot(args):
    urls = [u if "://" in u else f"https://{u}" for u in args.urls]
    if not urls:
        snapshots = load_snapshots(args.dir)
        if not snapshots:
            print("no earlier snapshot, give the page addresses", file=sys.stderr)
            return common.EXIT_USAGE
        urls = list(snapshots[-1][1]["pages"])
    script = Path(args.page_audit)
    if not script.is_file():
        print(f"page_audit.py not found at {script}: install the seo-geo-audit skill next to this one "
              "or pass --page-audit", file=sys.stderr)
        return common.EXIT_USAGE
    crux_key = os.environ.get("CRUX_API_KEY", "").strip()
    pages = {url: page_state(url, script, crux_key) for url in urls}
    path = save_snapshot(pages, args.dir)
    common.emit({"snapshot": str(path), "pages": {url: state.get("status") for url, state in pages.items()}})
    return 0


def command_diff(args):
    snapshots = load_snapshots(args.dir)
    try:
        after = json.loads(Path(args.to).read_text(encoding="utf-8")) if args.to else snapshots[-1][1]
        if args.from_file:
            before = json.loads(Path(args.from_file).read_text(encoding="utf-8"))
        else:
            earlier = [data for _, data in snapshots if data["taken_at"] < after["taken_at"]]
            before = earlier[-1]
    except IndexError:
        print("two snapshots are needed for a comparison", file=sys.stderr)
        return common.EXIT_USAGE
    except OSError as error:
        print(f"cannot read snapshot: {error}", file=sys.stderr)
        return common.EXIT_USAGE
    common.emit(diff_snapshots(before, after))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    snapshot = commands.add_parser("snapshot", help="save the current state")
    snapshot.add_argument("urls", nargs="*", help="default: the addresses of the latest snapshot")
    snapshot.add_argument("--dir", default=DEFAULT_DIR)
    snapshot.add_argument("--page-audit", default=PAGE_AUDIT)
    snapshot.set_defaults(handler=command_snapshot)
    diff = commands.add_parser("diff", help="list changes, worst first")
    diff.add_argument("--from", dest="from_file", help="default: the snapshot before --to")
    diff.add_argument("--to", help="default: the latest snapshot")
    diff.add_argument("--dir", default=DEFAULT_DIR)
    diff.set_defaults(handler=command_diff)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    common.run(main)
