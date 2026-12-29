"""A page that `design compare` holds still is the same on every visit, whatever moves on it and however slow the computer is."""
import itertools
from pathlib import Path
import re
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.request import ProxyHandler, build_opener

import pytest

from design_support import FORGE, LAPTOP, both, held, server, site  # noqa: F401

# A full local run should share one held browser, just like the dedicated CI step.
pytestmark = pytest.mark.xdist_group("page-clock")

START = 1_800_000_000_000  # What the clock of the pages says as they open.
# Two frames, red and blue, for ever.
BLINK = bytes.fromhex("474946383961 0100 0100 80 00 00 ff0000 0000ff 21ff0b 4e45545343415045322e30 03 01 0000 00"
                      "21f904 00 0500 00 00 2c 0000 0000 0100 0100 00 02 02 4401 00 21f904 00 0500 00 00 2c 0000 0000 0100 0100 00 02 02 4c01 00 3b".replace(" ", ""))
RESTLESS = """<!doctype html><html lang=en><meta charset=utf-8><title>Restless</title><style>body{margin:20px;font:16px/24px sans-serif;scroll-behavior:smooth}section{min-height:700px}
.shimmer{width:220px;height:40px;background:linear-gradient(90deg,#eee,#aaa,#eee) 0 0/200% 100%;animation:shine 1.3s linear infinite}@keyframes shine{to{background-position:-200% 0}}
.dot{width:12px;height:12px;background:#06c;animation:up .8s ease-in-out -.3s infinite alternate}@keyframes up{to{transform:translateY(-20px);opacity:.3}}
.enter{animation:enter 1.2s .4s both}@keyframes enter{from{opacity:0;transform:scale(.4)}}.box{width:60px;height:60px;background:#c30;transition:transform .5s}.b{transform:translateX(120px)}.c{transform:translateX(120px) rotate(45deg)}
.up{opacity:0;translate:0 60px;transition:.9s}.on{opacity:1;translate:0}</style>
<section><img src=blink.gif width=80 height=80 alt=""><svg width=120 height=40><circle r=20 cy=20 fill=#609><animate attributeName=cx from=20 to=100 dur=1s repeatCount=indefinite /></circle></svg>
<div class=shimmer></div><div class=dot></div><div class=enter>Entered</div><div class=box id=box></div><progress></progress><textarea autofocus>words</textarea>
<p id=typed></p><p id=count></p><p id=clock></p><p id=worker></p><canvas id=stars width=300 height=100></canvas><iframe src=frame.html width=260 height=60></iframe><div id=spun style="width:50px;height:50px;background:#fa0"></div></section>
<section><img loading=lazy src=blink.gif?late width=40 height=40 alt=""><p class=up>First</p><p class=up>Second</p></section><section><p class=up>Third</p><ul id=rows></ul></section>
<script type=module>
const words = "Typed letter by letter, for ever."; let n = 0; setInterval(() => typed.textContent = words.slice(0, n++ % (words.length + 1)), 40);
let from; requestAnimationFrame(function up(t) { from ??= t; count.textContent = Math.round(Math.min(1, (t - from) / 1500) * 12345); if (t - from < 1500) requestAnimationFrame(up); });
setInterval(() => clock.textContent = new Date().toISOString(), 100);
const clerk = new Worker("worker.js"); clerk.onmessage = event => worker.textContent = `worker ${event.data}`; clerk.postMessage(6);
const pen = stars.getContext("2d"), all = Array.from({length: 80}, () => ({x: Math.random() * 300, y: Math.random() * 100, v: Math.random()}));
(function sky() { pen.clearRect(0, 0, 300, 100); for (const one of all) { one.x = (one.x + one.v) % 300; pen.fillRect(one.x, one.y, 2, 2); } requestAnimationFrame(sky); })();
box.addEventListener("transitionend", () => box.classList.add("c"), {once: true}); setTimeout(() => box.classList.add("b"), 200);
spun.animate([{transform: "none"}, {transform: "translateX(100px) rotate(1turn)"}], {duration: 700, iterations: Infinity, direction: "alternate"});
const watch = new IntersectionObserver(seen => { for (const one of seen) if (one.isIntersecting) setTimeout(() => one.target.classList.add("on"), 120); }, {threshold: .4}); document.querySelectorAll(".up").forEach(one => watch.observe(one));
for (const row of await (await fetch("rows.json")).json()) { await new Promise(done => setTimeout(done, 90)); rows.append(Object.assign(document.createElement("li"), {textContent: `${row} ${crypto.randomUUID()}`})); }
</script></html>"""
FRAME = "<!doctype html><style>b{display:inline-block;animation:a 1s linear infinite}@keyframes a{to{transform:translateX(200px)}}</style><b>framed</b><p id=t></p><script>setInterval(() => t.textContent = performance.now() | 0, 30)</script>"


def visit(browser, address, **more):
    return FORGE.compare_visit.visit(browser, address, LAPTOP, {}, START, **more)


def words(seen):
    return {seen.kin[at].id: row.words for at, row in seen.at(0).items() if seen.kin[at].id}


def test_a_page_where_everything_moves_is_the_same_on_a_computer_six_times_slower(held, tmp_path, monkeypatch):
    for name, body in (("index.html", RESTLESS), ("frame.html", FRAME), ("worker.js", "onmessage = event => setTimeout(() => postMessage(event.data * 7), 200);"), ("rows.json", '["Ada", "Ben", "Cleo"]')):
        (tmp_path / name).write_text(body, encoding="utf-8")
    (tmp_path / "blink.gif").write_bytes(BLINK)

    class Slow(FORGE.held_page.HeldPage):
        def __init__(self, *args):
            super().__init__(*args)
            self.call("Emulation.setCPUThrottlingRate", {"rate": 6})

    with FORGE.design._site(tmp_path) as home:
        first = visit(held, f"{home}/index.html")
        monkeypatch.setattr(FORGE.compare_visit, "HeldPage", Slow)
        slow = visit(held, f"{home}/index.html")
    assert (list(first.kin.values()), first.rows, first.problems) == (list(slow.kin.values()), slow.rows, {})
    assert [stop._replace(picture=b"") for stop in first.stops] == [stop._replace(picture=b"") for stop in slow.stops]
    assert [stop.picture == other.picture for stop, other in zip(first.stops, slow.stops)] == [True] * len(first.stops)
    # What comes to an end is shown at its end, and what a visitor scrolls to has come in.
    said = words(first)
    assert said["count"] == "12345" and said["worker"] == "worker 42" and said["clock"].startswith("2027-01-15T08:00:")
    shown = {row.words.split()[0]: row for stop in range(len(first.stops)) for row in first.at(stop).values() if row.words}
    assert all(shown[name].see == 2 for name in ("Entered", "First", "Second", "Third", "Ada", "Ben", "Cleo"))


def test_what_starts_once_it_is_seen_starts_at_the_same_moment_on_every_visit(held, tmp_path):
    (tmp_path / "index.html").write_text("""<!doctype html><title>Meters</title><style>section{height:700px}</style>""" + "<section><b>0</b></section>" * 12 + """<script>
      for (const meter of document.querySelectorAll("b")) { let seen = false, on = false, began = 0; const loop = time => { if (!(on = seen)) return; meter.textContent = Math.round(time - (began ||= time)); requestAnimationFrame(loop); };
        new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; if (seen && !on) requestAnimationFrame(loop); }).observe(meter); }</script>""", encoding="utf-8")
    with FORGE.design._site(tmp_path) as home:
        visits = [visit(held, f"{home}/index.html") for _ in range(4)]
    read = [[[row.words for at, row in seen.at(stop).items() if seen.kin[at].tag == "b"] for stop in range(len(seen.stops))] for seen in visits]
    assert read[0][-1][-1] != "0" and read == [read[0]] * 4


def test_no_time_passes_on_a_page_before_it_is_drawn(held, monkeypatch):
    late = """() => { const draw = requestAnimationFrame.bind(globalThis), wait = setTimeout.bind(globalThis); let first = true;
      globalThis.requestAnimationFrame = done => first ? (first = false, wait(() => draw(time => { document.documentElement.dataset.at = performance.now(); done(time); }), 3000)) : draw(done); }"""
    monkeypatch.setattr(FORGE.held_page, "CLOCK", f"start => {{ ({late})(); ({FORGE.held_page.CLOCK})(start); }}")  # As on a computer that needs three seconds for the first drawing.
    page = FORGE.held_page.HeldPage(held, START)
    try:
        with server(lambda _: "<!doctype html><title>Quay</title><p>Words</p>") as address:
            page.open(address)
            page.advance(300)
            assert page.evaluate("() => document.documentElement.dataset.at") == "0"
    finally:
        page.close()


@pytest.fixture
def page(held):
    own = FORGE.held_page.HeldPage(held, START)
    own.viewport(800, 600)
    yield own
    own.close()


def said(page):
    return page.evaluate("() => document.querySelector('#out').textContent")


def test_time_passes_only_when_it_is_told_to(page):
    def answers(_):
        return """<p id=out></p><script>const say = one => out.textContent += one + " ", since = Date.now();
          setTimeout(() => say("late"), 300); setTimeout(() => { say(`soon at ${performance.now()}`); setTimeout(() => say("then"), 50); }, 100); clearTimeout(setTimeout(() => say("never"), 10));
          let turns = 0; const every = setInterval(() => { if (++turns === 3) { clearInterval(every); say(`thrice at ${Date.now() - since}`); } }, 40); say(new Date(since).getTime());</script>"""

    with server(answers) as address:
        page.open(address)
        assert said(page) == f"{START} "
        time.sleep(0.5)
        assert said(page) == f"{START} "
        page.advance(100)
        assert said(page) == f"{START} soon at 100 "
        page.advance(100)
        assert said(page) == f"{START} soon at 100 thrice at 120 then "
        page.advance(100)
        assert said(page).endswith("then late ")


@pytest.mark.parametrize("rule", ["width=device-width", "width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no"])
def test_a_picture_is_the_same_whatever_was_drawn_on_the_way_there(page, rule):
    """The browser keeps a layer as it first painted it, though it has grown or has moved by a share of a pixel since."""
    page.viewport(390, 600, touch=True)
    with server(lambda _: f"""<!doctype html><meta name=viewport content="{rule}"><style>p{{margin:0;width:120px;font:20px/30px sans-serif;transform-origin:0 0;will-change:transform}}b{{position:absolute;top:200px;background:#fc4}}</style>
          <p id=grown hidden>Grown words</p><b id=moved hidden>Moved words</b><script>window.heard = []; for (const home of [window, visualViewport]) home.addEventListener("resize", () => heard.push(1))</script>""") as address:
        taken = []
        for way in ([(3, 7.624)], [(.5, 0), (1, 7.3), (3, 7.624)]):
            page.open(address)
            for size, down in way:
                page.evaluate("(size, down) => { grown.hidden = moved.hidden = false; grown.style.transform = `scale(${size})`; moved.style.transform = `translateY(${down}px)`; }", size, down)
                page.frame()
            page._evaluate("() => { heard = []; }", ())
            taken.append(page.picture())
            assert page.evaluate("() => [document.querySelector('meta').content, visualViewport.scale, document.adoptedStyleSheets.length]") == [rule, 1, 0]
            assert page._evaluate("() => heard", ()) == []  # Nor does the page hear of how it was taken.
    assert taken[0] == taken[1]


def test_a_slow_server_changes_nothing_a_page_shows(page):
    def answers(path):
        time.sleep(0.6 if path != "/" else 0)
        return '"data"' if path != "/" else """<p id=out>loading</p><script>Promise.race([fetch("slow").then(got => got.json()), new Promise(done => setTimeout(done, 200, "too late"))]).then(got => out.textContent = got)</script>"""

    with server(answers) as address:
        page.open(address)
        page.advance(700)
        assert said(page) == "data"


def test_a_request_that_never_ends_is_waited_for_once(page, monkeypatch):
    monkeypatch.setattr(FORGE.held_page, "PATIENCE", 0.5)
    release = threading.Event()

    def answers(path):
        if path != "/":
            release.wait(120)
        return "<p id=out></p><script>fetch('forever'); setTimeout(() => out.textContent = 'went on', 50)</script>" if path == "/" else "{}"

    with server(answers) as address:
        try:
            page.open(address)
            page.advance(100)
            assert said(page) == "went on" and page._endless
            begun = time.monotonic()
            page.settle(100)
            assert time.monotonic() - begun < 50
        finally:
            release.set()


@pytest.mark.parametrize("name", ["styles.css", "map.svg", "rows.json"])
def test_a_page_whose_server_hangs_up_on_it_is_opened_once_more(site, monkeypatch, name):
    whole, left, asked = FORGE.design._Files.do_GET, {}, []

    def hangs_up(self):
        side = Path(self.directory).name
        if self.path != f"/{name}" or (turns := left.get(side, 0)) < 1:
            return whole(self)
        left[side], self.close_connection = turns - 1, True
        asked.append(side)

    monkeypatch.setattr(FORGE.design._Files, "do_GET", hangs_up)
    old, new = ({**files, "rows.json": '["Ropes"]'} for files in both("<aside>Menu</aside><img src=map.svg alt=Map><p id=rows></p><script type=module>rows.textContent = await (await fetch('rows.json')).json()</script>", "aside{width:«200¦240»px}"))
    for turns, why in (({"old": 1, "new": 1}, ""), ({"old": 9}, "cannot be compared, as the old version cannot be read"), ({"new": 9}, "can no longer be read"), ({"old": 9, "new": 9}, "cannot be read in either version")):
        asked.clear()
        left.update({"old": 0, "new": 0} | turns)
        own, _, wrong = site(old, new)
        assert {*asked} == {*turns}
        if why:
            assert [line.partition(" (net::ERR_")[0] for line in own + wrong] == [f"{why}: /{name} never arrived"]
        else:
            assert own == ["aside “Menu”: width 200px → 240px, 200 → 240 px wide"] and not wrong and not site.got.unsteady


def test_what_a_page_asks_for_in_vain_was_lost_unless_its_state_is_offline(site, monkeypatch):
    # A visitor asks for the rows after the connection drops. The browser can deliver its offline event later.
    old, new = both("""<aside>Menu</aside><p id=note>Up to date</p>
        <button onclick="fetch('rows.json').catch(() => { note.textContent = '«No signal¦Kept here»'; })">Refresh</button>""",
        "aside{width:«200¦240»px}")
    refresh = [{"click": "text=Refresh"}]
    assert site(old, new, offline=True, do=refresh) == (["aside “Menu”: width 200px → 240px, 200 → 240 px wide", "#note “Kept here”: “No signal” → “Kept here”"], [], [])
    reach = FORGE.design_plan.reach
    monkeypatch.setattr(FORGE.design_plan, "reach", lambda page, how: reach(page, {**how, "offline": True}))  # The computer itself loses its network.
    assert site(old, new, do=refresh) == (["cannot be read in either version: /rows.json never arrived (net::ERR_INTERNET_DISCONNECTED)"], [], [])


SAIL = "<svg xmlns='http://www.w3.org/2000/svg' width='200' height='60'><rect width='200' height='60' fill='{}'/>{}</svg>"
# What a program answers for the pages and pictures in a page: some with a mark that is another one each time, @, and one that names its folder.
WITHIN = {"token": "<!doctype html>@<p>Open", "folder": "<!doctype html><!--«old¦new»--><p>Open", "anew": SAIL.format("teal", "@"), "hidden": "<!doctype html>@<p>Open", "both": "<!doctype html>@<p>«Open¦Closed»",
          "edged": "<!doctype html>@<p>Open", "other": "<!doctype html><p>«Open¦Closed»", "swapped": SAIL.format("«teal¦navy»", "")}


def test_a_lost_frame_gets_one_retry():
    # A real browser can lose a frame on either attempt. Control both outcomes here.
    browser, page = Mock(), SimpleNamespace(status=200, broken="")
    lost = FORGE.browser.BrowserError("Lost frame")
    look = Mock(side_effect=[lost, page])
    assert FORGE.compare_screen._reach(browser, look, "/") is page
    assert look.call_count == 2

    look = Mock(side_effect=[lost, lost])
    failure = FORGE.compare_screen._reach(browser, look, "/")
    assert failure.failed and failure.reason == "Lost frame" and look.call_count == 2


# Without the button nobody gets there again after a look that went well.
@pytest.mark.parametrize(("again", "lost"), [(True, 0), (False, 0), (False, 1)])
def test_what_a_program_writes_anew_each_time_is_no_other_file(held, monkeypatch, again, lost):
    count, frame, picture, edge = itertools.count(), "<iframe id={0} src={0} {1}></iframe>", "<img id={0} src={0} {1}>", "style='border:«0¦1px solid #888»'"
    body = "<!doctype html><style>*{margin:0}iframe,img{display:block;border:0;width:200px;height:60px;margin-bottom:40px}</style>" + "".join((
        "<p>«One¦Two»</p>", frame.format("token", ""), "<p>«One¦Two»</p>", frame.format("folder", ""), "<p>«One¦Two»</p>", picture.format("anew", ""), frame.format("hidden", "style=display:none"), frame.format("both", ""),
        frame.format("edged", edge), frame.format("other", edge), picture.format("swapped", edge)))

    def side(number):
        page, *rest = (re.sub("«(.*?)¦(.*?)»", rf"\{number}", text) for text in (body, *WITHIN.values()))
        given = dict(zip(WITHIN, rest))
        return lambda path: page + "<button>Next</button>" * (again or number not in seen) if path == "/" else given.get(path[1:], "").replace("@", f"<!--{next(count)}-->")

    seen, look = set(), FORGE.compare_screen.visit

    def visited(browser, address, **more):
        found = look(browser, address, **more)
        if not found.broken:
            seen.add(1 if address == before else 2)
        return found

    monkeypatch.setattr(FORGE.compare_screen, "visit", visited)

    with server(side(1)) as before, server(side(2)) as now:
        if lost:
            # Fetch and discard the first response without a visit. Keep both browser attempts for real frames.
            with build_opener(ProxyHandler({})).open(now, timeout=10) as response:
                assert b"<button>Next</button>" in response.read()
        got = FORGE.compare_screen.compare(held, before, now, LAPTOP, {"do": [{"click": "text=Next"}]}, START, whole=True, served=True)
    assert got.state == "changed", got.why
    edged, unknown = "border none → 1px solid #888888", "may show something else, which nobody could compare"
    told = {"#both": ["drawn differently"], "#other": [unknown, edged]}
    told |= {"#edged": [edged], "#swapped": ["another file under the same name", edged]} if again else {"#anew": [unknown], "#hidden": [unknown], "#edged": [unknown, edged], "#swapped": [unknown, edged]}
    assert {change.name: FORGE.compare_words.facts(change.facts, change.tag) for change in got.changes if change.kind == "own" and change.tag != "p"} == told
    assert (sorted(got.unsteady), bool(got.once)) == (["#anew", "#edged", "#hidden"] if again else [], not again)


def test_nobody_waits_for_the_icon_of_a_page_that_led_on_to_another(page):
    release, left = threading.Event(), threading.Event()

    def answers(path):
        if path == "/icon.svg":
            release.wait(120)
        if path == "/rows":  # What keeps the first page busy until it leads on, as the browser may ask for the icon late.
            left.wait(60)
        if path == "/home":
            left.set()
        return {"/": "<link rel=icon href=/icon.svg><meta http-equiv=refresh content='1;url=/home'><script>fetch('/rows')</script>", "/home": "<!doctype html><p id=out>Home</p>"}.get(path, "")

    with server(answers) as address:
        try:
            begun = time.monotonic()
            page.open(address, 100)
            assert said(page) == "Home" and time.monotonic() - begun < 50
        finally:
            release.set()


def test_a_page_that_another_led_to_is_waited_for_until_it_has_loaded(page):
    """A frame in it comes late, of which no open request tells: only the page itself says when it is there."""
    def answers(path):
        if path == "/frame":
            time.sleep(1)
        return {"/": "<a href=/home>Home</a>", "/home": "<!doctype html><p>Home</p><iframe src=/frame></iframe>"}.get(path, "<!doctype html>Frame")

    with server(answers) as address:
        page.open(address, 20)
        page.evaluate("() => document.querySelector('a').click()")
        page.advance(100)
        assert page.evaluate("() => [location.pathname, document.readyState]") == ["/home", "complete"]


@pytest.mark.parametrize(("asked", "there", "given_up"), [("/script", "/home", 0), ("/refresh", "/home", 0), ("/twice", "/home", 0), ("/nothing", "/", 0), ("/silent", "/silent", 1), ("/home", "/home", 0)])
def test_only_a_page_that_never_loads_is_given_up_on(page, monkeypatch, asked, there, given_up):
    """One that leads on by a script or by itself, also twice, and one that is no page at all, such as a download, keep nobody waiting."""
    monkeypatch.setattr(FORGE.held_page, "PATIENCE", 2 if given_up else 60)

    def answers(path):
        if path == "/never":
            threading.Event().wait(20)
        return {"/": f"<a href={asked}>On</a>", "/script": "<!doctype html><script>location.replace('/home')</script>", "/refresh": "<!doctype html><meta http-equiv=refresh content='0;url=/home'>",
                "/twice": "<!doctype html><script>location.replace('/script')</script>", "/nothing": 204, "/silent": "<!doctype html><iframe src=/never></iframe>", "/home": "<!doctype html><p>Home</p>"}.get(path, "")

    with server(answers) as address:
        page.open(address, 20)
        page.evaluate("() => document.querySelector('a').click()")
        page.advance(100)
        assert page.evaluate("() => location.pathname") == there and len(page._endless) == given_up
        page.settle(0)  # And never again.
        assert not page.waiting() - page._endless


def test_an_answer_that_is_never_read_to_its_end_is_waited_for_once(page, monkeypatch):
    monkeypatch.setattr(FORGE.held_page, "PATIENCE", 0.5)
    with server(lambda _: "<p id=out></p><script>new Response(new ReadableStream({start() {}})).json(); setTimeout(() => out.textContent = 'went on', 50)</script>") as address:
        page.open(address, 2)
        page.advance(100)
        begun = time.monotonic()
        page.settle(100)
        assert said(page) == "went on" and time.monotonic() - begun < 50


def test_animations_that_start_each_other_without_end_are_left_at_the_same_place(page):
    with server(lambda _: "<p id=out>0</p><script>let n = 0; (function next() { out.textContent = n++; out.animate([{opacity: 1}, {opacity: .5}], 9).onfinish = next; })()</script>") as address:
        page.open(address)
        page.advance(2000)
        page.advance(700)
        first = int(said(page))
        page.open(address)
        page.advance(2000)
        page.advance(700)
        assert int(said(page)) == first < 100


def test_what_moves_inside_a_component_comes_to_its_end_too(page):
    """No list of a document's animations names those in its components."""
    inside = """<style>@keyframes in{from{opacity:0}}.a{animation:in .6s both}.b{opacity:0;transition:opacity .4s}</style><p class=a>one</p><p class=b>two</p><p class=c>three</p>"""
    with server(lambda _: f"""<x-open></x-open><x-closed></x-closed><x-written><template shadowrootmode=open>{inside}</template></x-written><script>
          window.trees = [];
          const fill = (tree, deeper) => {{ tree.innerHTML = `{inside}<i></i>`; start(tree); if (deeper) fill(tree.querySelector("i").parentNode.appendChild(document.createElement("div")).attachShadow({{mode: "closed"}})); }};
          const start = tree => {{ trees.push(tree); setTimeout(() => {{ tree.querySelector(".b").style.opacity = 1; tree.querySelector(".c").animate([{{opacity: 0}}, {{opacity: 1}}], {{duration: 500, fill: "both"}}); }}, 60); }};
          for (const mode of ["open", "closed"]) customElements.define(`x-${{mode}}`, class extends HTMLElement {{ connectedCallback() {{ fill(this.attachShadow({{mode}}), true); }} }});
          start(document.querySelector("x-written").shadowRoot);</script>""") as address:
        page.open(address)
        page.advance(2000)
        assert page._evaluate("() => trees.map(tree => [...tree.querySelectorAll('p')].map(one => getComputedStyle(one).opacity).join())", ()) == ["1,1,1"] * 5


def test_a_script_that_waits_by_asking_for_the_time_gets_there(page):
    with server(lambda _: """<p id=out></p><script>const wait = (clock, ms) => { const began = clock(); while (clock() - began < ms); return Math.round(clock() - began); };
          out.textContent = wait(() => performance.now(), 8); requestAnimationFrame(() => out.textContent += ` ${wait(Date.now, 50)}`); setTimeout(() => out.textContent += ` ${performance.now() >= 66}`, 20);</script>""") as address:
        page.open(address)
        page.advance(100)
        assert said(page) == "8 50 true"


@pytest.mark.parametrize("body", ["<body><p>Kept in a box of its own", "<frameset cols=100%><frame src=frame></frameset>"])
def test_a_page_of_the_old_kind_that_names_nothing_that_scrolls_is_read(held, body):
    with server(lambda path: f"<style>html,body{{height:100%;margin:0;overflow:auto}}</style>{body}" if path == "/" else "") as address:
        seen = visit(held, address)
    assert {"html", "body" if "<body" in body else "frameset"} <= {one.tag for one in seen.kin.values()} and len(seen.stops) == 1


@pytest.mark.parametrize("wait", [300, 2500])
def test_a_page_that_sends_its_visitor_on_is_followed(held, tmp_path, wait):
    (tmp_path / "index.html").write_text(f"<p>Wait</p><script>setTimeout(() => location.replace('home.html'), {wait})</script>")
    (tmp_path / "home.html").write_text("<p id=out></p><script>setTimeout(() => out.textContent = 'Home', 200)</script>")
    with FORGE.design._site(tmp_path) as home:
        seen = visit(held, f"{home}/index.html")
        assert (words(seen)["out"], seen.landed) == ("Home", "/home.html")
        assert visit(held, f"{home}/home.html").landed == ""
