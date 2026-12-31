"""What the tests of the design skill share: a real browser, pictures made for a test, and patience with slow machines."""
import base64
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager, nullcontext, redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
import queue
import re
import subprocess
import threading
import time

import pytest

from forge_test_helpers import load_zagrosi_module

FORGE = load_zagrosi_module()
PHONE, TABLET, LAPTOP = FORGE.design_look.VIEWS
MAP = '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100"><rect width="200" height="100" fill="#cde"/><circle cx="60" cy="50" r="20" fill="#246"/></svg>'


def _running(*flags):
    try:
        with FORGE.browser.Browser(more=flags) as running:
            yield running
    except FORGE.browser.BrowserError as exc:
        # Every CI runner has Chrome, so a missing one there is a broken job, not a reason to skip.
        if os.environ.get("CI"):
            raise
        pytest.skip(str(exc))


@pytest.fixture(scope="module")
def browser():
    yield from _running()


@pytest.fixture(scope="module")
def held():
    """A browser in which `design compare` can hold a page still."""
    yield from _running(*FORGE.held_page.FLAGS)


@pytest.fixture(scope="module")
def pair(browser):
    """Shares jobs between the browser of a module's tests and a second one, as a crew of a command's own would."""
    with FORGE.browser.Browser(str(browser.path)) as second, ThreadPoolExecutor(2) as pool:
        idle = queue.SimpleQueue()
        for one in (browser, second):
            idle.put(one)

        def work(job):
            own = idle.get()
            try:
                return job(own)
            finally:
                idle.put(own)

        def share(jobs):
            asked = [pool.submit(work, job) for job in jobs]
            try:
                return [one.result() for one in asked]
            finally:  # After an error nothing may go on in a browser that the test uses next.
                for one in asked:
                    one.cancel()
                wait(asked)

        yield share


def _here(monkeypatch, **lends):
    """Gives `run_raw` for commands that run in this process, with browsers that run already: starting both costs a test most of its time."""
    for name, lent in lends.items():
        monkeypatch.setattr(FORGE.browser, name, lambda *_, lent=lent, **__: nullcontext(lent))

    def run(*args, timeout=None):
        said, told = io.StringIO(), io.StringIO()
        with redirect_stdout(said), redirect_stderr(told):
            code = FORGE.entrypoint.main([*map(str, args)])
        return subprocess.CompletedProcess(args, code, said.getvalue(), told.getvalue())
    return run


@pytest.fixture
def run_here(browser, pair, monkeypatch):
    return _here(monkeypatch, crew=pair, Browser=browser)


def comparing(monkeypatch, held):
    """Runs `design compare` in a folder, and gives its exit code and its answer."""
    run = _here(monkeypatch, crew=lambda jobs: [job(held) for job in jobs])

    def there(folder, *args):
        monkeypatch.chdir(folder)
        done = run("design", "compare", *args)
        there.told = done.stderr
        return done.returncode, json.loads(done.stdout)
    return there


@pytest.fixture
def compare(held, monkeypatch):
    return comparing(monkeypatch, held)


def plain(body, style=""):
    """A small page."""
    return {"index.html": f"<!doctype html><meta charset=utf-8><title>Till</title><link rel=stylesheet href=styles.css><h1>Till</h1>{body}", "styles.css": f"*{{box-sizing:border-box;margin:0}}body{{font:16px/24px sans-serif}}{style}", "map.svg": MAP}


def both(body, style=""):
    """The two versions of a small page that says «before¦now» wherever they differ."""
    return [plain(*(re.sub("«(.*?)¦(.*?)»", rf"\{side}", text) for text in (body, style))) for side in (1, 2)]


@pytest.fixture
def site(held, tmp_path):
    """Compares two versions of a page at one width: what changed or kept them from being compared, what only followed, and what is wrong."""
    def compare(old, new, size=LAPTOP, **how):
        for side, files in (("old", old), ("new", new)):
            (tmp_path / side).mkdir(exist_ok=True)
            for name, body in files.items():
                (tmp_path / side / name).write_text(body, encoding="utf-8")
        with FORGE.design._site(tmp_path / "old") as before, FORGE.design._site(tmp_path / "new") as now:
            got = FORGE.compare_screen.compare(held, f"{before}/index.html", f"{now}/index.html", size, how, 1_800_000_000_000, whole=True, files=lambda: [name for name in new if old.get(name) != new[name]] or None)
        data = FORGE.compare_report.answer([FORGE.compare_report.Look("index.html", size.width, False, got, ["styles.css"], "index.html", False)], "before", notes=[])
        compare.got = got
        print(*FORGE.compare_report.lines(data), sep="\n")  # Which a test that fails shows.
        return [*data["blocked"].values(), *(f"{change['element']}: {change['says']}" for change in data["changes"])], data["followed"], [row["says"] for row in data["wrong"]]
    return compare


@contextmanager
def server(answers):
    """A server that gives what `answers` returns for a path: nothing for what it doesn't know, the number of another refusal, or the path of the page that it sends one on to."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            words = answers(self.path)
            leads = isinstance(words, str) and words.startswith("/")
            body = b"" if leads or isinstance(words, int) else words.encode()
            self.send_response(words if isinstance(words, int) else 302 if leads else 200 if words else 404)
            if leads:
                self.send_header("Location", words)
            self.send_header("Content-Type", "text/html" if self.path == "/" or body.startswith(b"<!doctype html>") else "image/svg+xml" if body.startswith(b"<svg") else "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    running = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    running.daemon_threads = True
    threading.Thread(target=running.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{running.server_port}/"
    finally:
        running.shutdown()
        running.server_close()


def painted(browser, body, size=(300, 200)):
    """A small picture of some markup."""
    page = browser.page()
    try:
        page.viewport(*size)
        page.evaluate("body => { document.body.style.margin = 0; document.body.innerHTML = body; }", body)
        page.frame()
        return page.capture()
    finally:
        page.close()


def dots(browser, picture, *places):
    """The colours of a picture at some places, by decoding it in the browser."""
    page = browser.page()
    try:
        return page.evaluate("""async (data, places) => { const image = await createImageBitmap(await (await fetch(`data:image;base64,${data}`)).blob()), c = new OffscreenCanvas(image.width, image.height).getContext("2d");
          c.drawImage(image, 0, 0); return places.map(([x, y]) => [...c.getImageData(x, y, 1, 1).data].slice(0, 3)); }""", base64.b64encode(picture).decode(), places)
    finally:
        page.close()


def until(browser, holds, seconds=60):
    """Ask again until the answer holds, for a machine that draws a few frames a second; returns the last answer."""
    deadline = time.monotonic() + seconds
    while not (answer := holds()) and time.monotonic() < deadline:
        browser.listen(0.15)
    return answer
