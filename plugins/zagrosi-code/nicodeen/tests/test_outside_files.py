"""What pages load from other sites is fetched once, so that both versions of a page get the same files from a service that varies them."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import itertools
import json
import threading

import pytest

from design_support import FORGE
from test_design_compare import write

OUTSIDE = FORGE.outside_files
PAGE = """<!doctype html><html lang=en><meta charset=utf-8><title>Shop</title><link rel=stylesheet href={there}/a.css><link rel=stylesheet crossorigin href={there}/asker.css>
<h1 id=a>Shop</h1><p id=b>Words</p><img src={there}/any alt=""><img src={there}/late.svg alt=""><script src={there}/n.js></script>"""
SHOWN = "() => [...[a, b].map(one => getComputedStyle(one).marginLeft), ...[...document.images].map(one => one.naturalWidth), Number(b.textContent.split(' ')[1])]"


@contextmanager
def site(asked):
    """The address of a site that gives another file each time, sends whoever asks for any picture to another one each time, and has no late one at first."""
    count = itertools.count(1)

    class Other(BaseHTTPRequestHandler):
        def do_GET(self):
            n, name = next(count), self.path[1:]
            again = name in asked
            asked.append(name)
            status, more, kind, body = 200, {}, "image/svg+xml", f"<svg xmlns='http://www.w3.org/2000/svg' width='{n}' height='9'/>"
            if name.endswith(".css"):
                kind, body = "text/css", f"#{'a' if name == 'a.css' else 'b'}{{margin-left:{n}px}}"
                more = {"Access-Control-Allow-Origin": self.headers["Origin"], "Vary": "Origin"} if name == "asker.css" else {}
            elif name == "n.js":
                kind, body = "text/javascript", f"b.append(' {n}')"
            elif name == "any":
                status, more, body = 302, {"Location": f"/{n}.svg"}, ""
            elif name == "late.svg" and not again:
                status, body = 404, ""
            self.send_response(status)
            for key, value in {"Content-Type": kind, "Content-Length": str(len(body)), **more}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *_):
            pass

    running = ThreadingHTTPServer(("127.0.0.1", 0), Other)
    running.daemon_threads = True
    threading.Thread(target=running.serve_forever, daemon=True).start()
    try:
        yield f"http://localhost:{running.server_port}"
    finally:
        running.shutdown()
        running.server_close()


@pytest.fixture
def there(monkeypatch):
    monkeypatch.setattr(OUTSIDE, "ELSEWHERE", "http://localhost:*")  # A test has no other site at hand that encrypts.


def seen(browser, address):
    """What a page shows of the other site's files."""
    page = browser.page()
    try:
        page.open(address)
        return page.evaluate(SHOWN)
    finally:
        page.close()


def test_a_site_that_is_given_other_files_each_time_did_not_change(there, tmp_path, monkeypatch, capsys):
    with site([]) as other:
        for name in ("old", "new"):
            write(tmp_path / name, {"index.html": PAGE.format(there=other).replace("late.svg", "soon.svg")})
        monkeypatch.chdir(tmp_path)
        code = FORGE.entrypoint.main(["design", "compare", "--before", "old", "--after", "new", "--width", "800"])
    data = json.loads(capsys.readouterr().out)
    assert (code, data["changed"], data["same"], data["notes"]) == (0, [], ["index.html"], [])


def test_browsers_share_what_the_first_was_given_but_never_a_version_s_own_files(there, tmp_path):
    asked, mine = [], []
    with site(asked) as other, site(mine) as own:
        write(tmp_path / "shop", {"index.html": PAGE.format(there=other), "own.html": PAGE.format(there=own)})
        shelf = OUTSIDE.Shelf([own, ""])
        with FORGE.design._site(tmp_path / "shop") as home, OUTSIDE.Browser(shelf) as one, OUTSIDE.Browser(shelf) as two:
            first, second, third = (seen(browser, f"{home}/index.html") for browser in (one, two, one))
            assert seen(one, f"{home}/own.html") != seen(two, f"{home}/own.html")
    # The picture that failed at first is asked for again. All else came once.
    assert first[-2] == 0 < second[-2] == third[-2]
    assert first[:-2] + first[-1:] == second[:-2] + second[-1:] == third[:-2] + third[-1:] and "0px" not in first and first[-1] > 0
    assert sorted(asked.count(name) for name in set(asked)) == [1, 1, 1, 1, 1, 2] and all(mine.count(name) == 2 for name in ("a.css", "asker.css", "any", "n.js"))


def test_what_there_is_no_room_for_is_shown_all_the_same(there, tmp_path, monkeypatch):
    monkeypatch.setattr(OUTSIDE, "ROOM", 8)
    with site([]) as other:
        write(tmp_path / "shop", {"index.html": PAGE.format(there=other)})
        shelf = OUTSIDE.Shelf()
        with FORGE.design._site(tmp_path / "shop") as home, OUTSIDE.Browser(shelf) as browser:
            first, second = (seen(browser, f"{home}/index.html") for _ in range(2))
    assert "0px" not in first and first[:2] != second[:2] and all(file.status == 302 for file in shelf.files.values())
