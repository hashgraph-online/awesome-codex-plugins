#!/usr/bin/env python3
"""Send signed sample requests to a receiver and judge the answers as JustRank does.

    python3 send_test.py --url https://example.com/articles --secret "$SECRET" --event all

Events: connection.test, article.publish, article.update, article.delete, all.
`all` runs the whole path (test, publish, retried publish, update, delete, plus a
wrong signature and a replayed nonce that must be refused). It creates a real post
with a clearly labelled title and removes it again.
Plain http is accepted only for this machine; JustRank itself requires https.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlsplit

import sign

TIMEOUT = 15
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
EVENTS = ("connection.test", "article.publish", "article.update", "article.delete")
# UUIDs, like the ids JustRank sends, so a receiver with a numeric id column fails the test.
TEST_SITE_ID = "6a1d3b7e-2c94-4f0a-8e5d-9b3c71f2a486"
TEST_ARTICLE_ID = "9c4a1b68-5d2e-4f37-b8a0-3e6d7c1f4a92"


@dataclass
class Result:
    ok: bool
    message: str
    warnings: list = field(default_factory=list)
    remote_id: str = None
    supports: tuple = ()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def envelope(event, article_id=TEST_ARTICLE_ID, remote_id=None):
    """A sample envelope with the same keys, in the same order, as a real delivery."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    slug = "justrank-receiver-test"
    body = {
        "envelope_version": "1",
        "event": event,
        "id": str(uuid.uuid4()),
        "occurred_at": now,
        "site": {"id": TEST_SITE_ID, "domain": "example.com"},
        "remote_id": None if event in ("connection.test", "article.publish") else (remote_id or article_id),
        "article": None,
    }
    if event in ("article.publish", "article.update"):
        body["article"] = {
            "id": article_id,
            "title": "Receiver test article (safe to delete)",
            "slug": slug,
            "html": '<h2>Test</h2><p>Zażółć gęślą jaźń. <a href="https://example.com/a/b">Link</a></p>',
            "excerpt": "A short test article sent by send_test.py.",
            "featured_image_url": None,
            "categories": ["test"],
            "tags": ["test"],
            "canonical_url": None,
            "published_at": now,
            "status": "publish",
        }
    if event == "article.delete":
        body["target"] = {"id": article_id, "slug": slug}
    return body


def encode(body):
    """Serialise like a real delivery: UTF-8, non-ASCII characters and slashes unescaped."""
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def url_problem(url):
    parts = urlsplit(url)
    if parts.username or parts.password:
        return "the URL must not carry a username or password"
    if parts.scheme == "https" and parts.hostname:
        return None
    if parts.scheme == "http" and parts.hostname in LOCAL_HOSTS:
        return None
    return "the URL must start with https:// (http only for a receiver on this machine)"


def request(url, secret, method, body, nonce=None):
    """Return (status, content type, response bytes). Redirects are not followed."""
    headers = sign.headers(secret, body, method, sign.path_of(url), nonce=nonce)
    headers["Accept"] = "application/json"
    if method == "POST":
        headers["Content-Type"] = "application/json"
    message = urllib.request.Request(url, data=body if method == "POST" else None, headers=headers, method=method)
    try:
        with OPENER.open(message, timeout=TIMEOUT) as response:
            return response.status, response.headers.get("Content-Type", ""), response.read()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.headers.get("Content-Type", ""), error.read()


def parse_json(raw):
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None


def is_html(content_type, raw):
    start = raw[:200].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    return "text/html" in content_type.lower() or start.startswith((b"<!doctype html", b"<html"))


def read_identifier(data):
    """First non-empty string or integer under id, remote_id, post_id, data.id, data.remote_id."""
    if not isinstance(data, dict):
        return None
    nested = data.get("data") if isinstance(data.get("data"), dict) else {}
    for value in (data.get("id"), data.get("remote_id"), data.get("post_id"), nested.get("id"), nested.get("remote_id")):
        if (isinstance(value, str) and value) or (isinstance(value, int) and not isinstance(value, bool)):
            return str(value)
    return None


def judge(event, status, content_type, raw):
    short = raw[:200].decode("utf-8", "replace")
    if event == "article.delete" and status in (404, 410):
        return Result(True, f"{status}: treated as already deleted",
                      ["nothing was removed; if the post exists, check the lookup by remote_id and target.id"])
    if 300 <= status < 400:
        return Result(False, f"{status} redirect: give JustRank the final address")
    if not 200 <= status < 300:
        kind = "JustRank would retry this" if status >= 500 else "JustRank would not retry this"
        return Result(False, f"answered {status} ({kind}): {short}")
    if is_html(content_type, raw):
        return Result(False, f"{status} with an HTML page: there is no receiver at this address")
    data = parse_json(raw)
    if event == "connection.test":
        supports = data.get("supports") if isinstance(data, dict) else None
        if not isinstance(supports, list):
            return Result(False, 'the answer has no "supports" list')
        missing = [name for name in ("article.publish", "article.update") if name not in supports]
        if missing:
            return Result(False, f'"supports" lacks {", ".join(missing)}')
        warnings = []
        if "article.delete" not in supports:
            warnings.append('without article.delete "Send a test article" only repeats the connection test')
        return Result(True, f"{status}, supports {', '.join(map(str, supports))}", warnings, supports=tuple(supports))
    if event == "article.delete":
        if isinstance(data, dict) and data.get("deleted") is True:
            return Result(True, f'{status} {{"deleted": true}}')
        return Result(False, f'{status} without {{"deleted": true}} reads as "not deleted": {short}')
    remote_id = read_identifier(data)
    warnings = []
    if remote_id is None:
        warnings.append("no post identifier in the answer: updates will carry article.id as remote_id")
    post_url = data.get("url") if isinstance(data, dict) else None
    if not (isinstance(post_url, str) and post_url.startswith(("https://", "http://"))):
        warnings.append('no absolute "url" in the answer: JustRank cannot link to this post')
    return Result(True, f"{status}, id {remote_id}, url {post_url}", warnings, remote_id)


def send(url, secret, body, nonce=None, event=None):
    try:
        status, content_type, raw = request(url, secret, "POST", encode(body), nonce)
    except OSError as error:
        return Result(False, f"no answer within {TIMEOUT} s or connection failed: {error}")
    return judge(event or body["event"], status, content_type, raw)


def check_event(url, secret, event, article_id=TEST_ARTICLE_ID, remote_id=None):
    problem = url_problem(url)
    if problem:
        return Result(False, problem)
    return send(url, secret, envelope(event, article_id, remote_id))


def check_refusal(url, secret, nonce=None):
    """A request that must be refused with 401 (403 is read the same way)."""
    try:
        status = request(url, secret, "POST", encode(envelope("connection.test")), nonce)[0]
    except OSError as error:
        return Result(False, f"connection failed: {error}")
    return Result(status in (401, 403), f"answered {status}, expected 401")


def check_articles(url, secret):
    """The optional article list: signed GET, 200, `articles` list and `next_page`."""
    problem = url_problem(url)
    if problem:
        return Result(False, problem)
    page_url = url + ("&" if urlsplit(url).query else "?") + "page=1&per_page=100"
    try:
        status, _, raw = request(page_url, secret, "GET", b"")
    except OSError as error:
        return Result(False, f"connection failed: {error}")
    data = parse_json(raw)
    if status != 200:
        return Result(False, f"answered {status}, expected 200")
    if not (isinstance(data, dict) and isinstance(data.get("articles"), list) and "next_page" in data):
        return Result(False, 'expected a JSON object with an "articles" list and a "next_page" key')
    warnings = []
    if not (data["next_page"] is None or type(data["next_page"]) is int):
        warnings.append("next_page must be an integer or null")
    for number, row in enumerate(data["articles"]):
        fields = [row.get(k) if isinstance(row, dict) else None for k in ("id", "url", "title")]
        if not (all(isinstance(v, str) and v for v in fields) and fields[1].startswith(("https://", "http://"))):
            warnings.append(f"articles[{number}] would be skipped: id, url and title must be strings")
    return Result(True, f"200, {len(data['articles'])} posts on page 1", warnings)


def run_all(url, secret):
    """Yield (label, Result) for the whole delivery path."""
    problem = url_problem(url)
    if problem:
        yield "url", Result(False, problem)
        return
    article_id = str(uuid.uuid4())
    test = check_event(url, secret, "connection.test")
    yield "connection.test", test
    if not test.ok:
        return
    yield "wrong signature", check_refusal(url, secret + "-wrong")
    nonce = uuid.uuid4().hex
    send(url, secret, envelope("connection.test"), nonce)
    yield "replayed nonce", check_refusal(url, secret, nonce)

    delivery = envelope("article.publish", article_id)
    publish = send(url, secret, delivery)
    yield "article.publish", publish
    if not publish.ok:
        return
    retried = send(url, secret, delivery)
    if retried.ok and retried.remote_id not in (None, publish.remote_id):
        retried = Result(False, f"the retry created a second post ({retried.remote_id})")
    retried.warnings = []
    yield "retried publish", retried

    remote_id = publish.remote_id or article_id
    update = check_event(url, secret, "article.update", article_id, remote_id)
    if update.ok and update.remote_id not in (None, remote_id):
        update = Result(False, f"update answered with another id ({update.remote_id}): a duplicate post")
    yield "article.update", update
    if "article.delete" in test.supports:
        yield "article.delete", check_event(url, secret, "article.delete", article_id, remote_id)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Test a JustRank REST receiver.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--secret", required=True)
    parser.add_argument("--event", choices=EVENTS + ("all",), default="all")
    parser.add_argument("--remote-id", help="id your receiver returned, for update and delete")
    parser.add_argument("--article-id", default=TEST_ARTICLE_ID)
    parser.add_argument("--articles-url", help="also check the optional article list")
    args = parser.parse_args(argv)

    if args.event == "all":
        results = list(run_all(args.url, args.secret))
    else:
        results = [(args.event, check_event(args.url, args.secret, args.event, args.article_id, args.remote_id))]
    if args.articles_url:
        results.append(("article list", check_articles(args.articles_url, args.secret)))

    for label, result in results:
        print(f"{'OK  ' if result.ok else 'FAIL'} {label}: {result.message}")
        for warning in result.warnings:
            print(f"     warning: {warning}")
    failed = sum(not result.ok for _, result in results)
    print(f"{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
