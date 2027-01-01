"""Faults a page can have, each drawn in a real browser and found by the design check, beside a sound page it passes."""
import base64
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from design_support import FORGE, LAPTOP, PHONE, TABLET, browser, dots, painted, pair, run_here, until  # noqa: F401
from forge_test_helpers import ROOT, run_raw

SOUND = """<!doctype html><html lang=en><head><meta charset=utf-8><title>Harbour ferry times</title>
<meta name=viewport content="width=device-width, initial-scale=1"><style>
body{margin:0;font:17px/1.55 system-ui;color:#12303a;background:#dff0ee}main{max-width:62ch;margin:0 auto;padding:32px 20px}
h1{font-size:40px;line-height:1.1;margin:0 0 16px;text-wrap:balance}p{margin:0 0 16px}a,button{color:#0b4a5c}
button{font:inherit;padding:12px 18px;border:2px solid #0b4a5c;background:#fff}:focus-visible{outline:3px solid #c2410c;outline-offset:3px}
</style></head><body><main><h1>The next ferry leaves at 14:20</h1><p>Boats cross to the island every forty minutes from April to October.
The crossing takes a quarter of an hour, and dogs ride free on the lower deck.</p><p><a href="#fares">Fares for today</a></p>
<button onclick="const fares = document.getElementById('fares'); fares.hidden = !fares.hidden">Show or hide fares</button>
<p id=fares>A return is six pounds; children under five pay nothing.</p></main></body></html>"""


def told(done):
    """What a command answered. An error of its own shows here, and not as a key that is missing."""
    answer = json.loads(done.stdout or "{}")
    assert answer and "error" not in answer, done.stdout + done.stderr
    return answer


@pytest.fixture
def probe(browser, tmp_path):
    """Run one pass of the page script on a snippet, at one size; returns its findings by rule."""
    def run(body, name="layout", size=LAPTOP, head="", how=None):
        path = tmp_path / "page.html"
        text = body if "<html" in body else (f'<!doctype html><html lang=en><head><meta charset=utf-8><title>t</title><meta name=viewport '
                                             f'content="width=device-width"><style>body{{margin:0;font:16px/1.5 Arial}}</style>{head}</head><body>{body}</body></html>')
        path.write_text(text, encoding="utf-8")
        with FORGE.design_look.shown(browser, path.as_uri(), size, how or {}) as page:
            result = page.evaluate(FORGE.design_check.probe(), name, tools=name == "structure")
        found = {}
        for row in result["findings"]:
            found.setdefault(row["rule"], []).append(f"{row['at']}: {row['note']}")
        return found
    return run


@pytest.mark.parametrize("name", ["layout", "structure", "system", "press"])
@pytest.mark.parametrize("size", [PHONE, LAPTOP], ids=["phone", "laptop"])
def test_a_sound_page_has_no_findings(probe, name, size):
    assert probe(SOUND, name, size) == {}


LONG = "Boats cross to the island every forty minutes from April to October and the crossing takes a quarter of an hour. " * 3


@pytest.mark.parametrize(("rule", "body", "size", "says"), [
    ("sideways-scroll", '<div style="width:600px;background:#eee">wide</div>', PHONE, "210 px wider"),
    ("cut-off", '<div style="width:120px;overflow:hidden;white-space:nowrap">A label that is far too long</div>', LAPTOP, "loses"),
    ("cut-off", f'<div style="width:300px;height:60px;overflow:hidden">{LONG}</div>', LAPTOP, "cut through by the bottom"),
    ("text-overlap", '<h2 style="margin:0">Fares for today</h2><p style="margin:-30px 0 0">Returns cost six pounds</p>', LAPTOP, "drawn over"),
    ("escapes-box", '<div style="width:90px;background:#ddd;white-space:nowrap">Return tickets for four</div>', LAPTOP, "past its box"),
    ("broken-word", '<h1 style="width:150px;font-size:60px;overflow-wrap:anywhere">Timetables</h1>', LAPTOP, "without a hyphen"),
    ("wrapped-label", '<button style="width:70px">Show all fares</button>', LAPTOP, "second line"),
    ("tap-target", '<button style="width:18px;height:18px;padding:0">x</button>', PHONE, "18 × 18"),
    ("lonely-word", '<h1 style="width:560px;font-size:60px">Boats to the island go</h1>', LAPTOP, "last word alone"),
    ("wide-text", f'<p>{LONG}</p>', LAPTOP, "characters a line"),
    ("tight-lines", f'<p style="width:500px;line-height:1.05">{LONG}</p>', LAPTOP, "line height 1.05"),
    ("covers-page", '<p>Fares</p><div style="position:fixed;inset:auto 0 0;height:50vh;background:#fff">We use cookies</div>', LAPTOP, "50%"),
])
def test_layout_faults(probe, rule, body, size, says):
    found = probe(body, "layout", size)
    assert says in " ".join(found.get(rule, [])), found


@pytest.mark.parametrize("body", [
    '<p style="font-size:30px;line-height:1.08;width:330px">' + "<span>Every word of this </span><span>statement is lit on its own as it is read, </span>" * 3 + "</p>",
    '<div style="width:120px;overflow:auto;white-space:nowrap">A long row the reader can scroll sideways</div>',
    '<div style="width:120px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">A label that ends in dots</div>',
    '<div style="width:120px;background:#ddd"><b style="display:block;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">A label that ends in dots</b></div>',
    '<span style="position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)">Words for a screen reader</span><p>Fares</p>',
    '<a style="position:absolute;left:-9999px" href="#x">Skip to the times</a><p id=x>Fares</p>',
    '<div style="position:relative"><p>Fares for today</p><div style="position:absolute;inset:0;background:#fff">A panel over it</div></div>',
    '<button style="width:200px"><span style="display:block">Next boat</span><span style="display:block">14:20</span></button>',
    '<div style="overflow:hidden;width:300px"><div style="display:flex;width:max-content;transform:translateX(-40px)"><b style="width:200px">Boats at noon</b><b style="width:200px">Boats at night</b><b style="width:200px">No boats</b></div></div>',
    '<style>body{overflow-x:hidden}</style><p>Fares</p><i style="position:absolute;left:0;top:90px;width:1700px;height:20px;background:#ddd"></i>',
    '<p>Fares</p><div style="position:fixed;inset:auto 0 0;height:60vh;background:#fff;transform:translateY(100%)">A sheet that waits below the edge</div>',
    '<svg width=300 height=40><text x=5 y=20 stroke=white stroke-width=4>Harbour</text><text x=5 y=20>Harbour</text></svg>',
], ids=["tight-statement", "scroller", "ellipsis", "ellipsis-in-a-box", "hidden-label", "skip-link", "covered", "two-line-button", "slider", "hidden-overflow", "sheet-below", "halo"])
def test_layout_choices_are_not_faults(probe, body):
    assert probe(body) == {}


def test_a_small_box_with_a_large_place_to_touch_passes(probe):
    boxes = """<style>button{position:relative;width:16px;height:16px;padding:0}#wide::after{content:"";position:absolute;inset:-14px}#hint::after{content:"What it does";position:absolute;width:180px;height:30px;pointer-events:none}</style>
      <button id=wide aria-label=Dogs></button><p><button id=small aria-label=Bikes></button></p><p><button id=hint aria-label=Prams></button></p>"""
    assert [row.split(":")[0] for row in probe(boxes, size=PHONE)["tap-target"]] == ["#small", "#hint"]


@pytest.mark.parametrize("name", ["texts", "layout", "structure", "words", "between", "clashes", "start", "press"])
def test_no_ordinary_element_ends_the_check(browser, tmp_path, name):
    path = tmp_path / "page.html"
    path.write_text(SOUND.replace("</main>", """<progress value=".3"></progress><meter value=".5"></meter><ol><li value=4>Fourth</ol><form><input name=value value=7 aria-label=Boats><input name=children aria-label=Dogs></form>
      <my-chart></my-chart></main><script>customElements.define('my-chart', class extends HTMLElement { connectedCallback() { this.attachShadow({mode: 'open'}).innerHTML = '<div style="width:1700px;height:20px;background:#ccc">Wide</div>'; } })</script>"""), encoding="utf-8")
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        assert page.evaluate(FORGE.design_check.probe(), name) is not None


def test_a_card_that_is_turned_is_no_slider(probe):
    card = """<div style="overflow:hidden;width:200px;transform:rotate(-1deg)"><h3>Fares</h3><p style="white-space:nowrap">A return for four people and two dogs</p></div>"""
    assert "loses" in " ".join(probe(card)["cut-off"])


def test_a_page_that_scrolls_in_a_box_and_waits_for_its_turn_is_read_in_full(probe):
    page = """<style>body{margin:0;height:100vh;overflow:hidden}main{height:100vh;overflow:auto}header{position:sticky;top:0;padding:8px;background:#fffc}</style><main><header>Harbour ferry</header><p style="margin:0;padding:10px">Returns cost six pounds</p><div style="height:3000px"></div></main><script>document.querySelector('main').scrollTop = %d</script>"""
    assert "text-overlap" not in probe(page % 30, "clashes")
    late = """<div style="height:3000px"></div><section style="content-visibility:auto;contain-intrinsic-size:400px"><h2 style="width:150px;font-size:60px;overflow-wrap:anywhere">Timetables</h2></section>"""
    assert "broken-word" in probe(late)


@pytest.mark.parametrize("size", [PHONE, LAPTOP], ids=["phone", "laptop"])
def test_words_that_hang_over_a_stage_are_cut_off_on_every_screen(probe, size):
    kit = f"<style>{(ROOT / 'skills/design/kit/stage.css').read_text(encoding='utf-8')}</style>"
    stage = '<section style="height:300vh;%s"><div class=stage style="%s"><div class=scenery></div><div style="position:absolute;%s">Returns cost six pounds%s</div></div></section>'
    assert "cut through" in " ".join(probe(stage % ("", "", "bottom:-12px", ""), size=size, head=kit).get("cut-off", []))
    # Words in their place, a list that scrolls on in its box, and what hangs over a stage that leaves room on the screen or whose section lets it come into view at the end.
    whole = "overflow:visible"
    for page in (("", "", "bottom:12px", ""), ("", "", "bottom:0;height:105px;overflow:auto", "<br>Dogs ride free" * 9), ("", f"height:80vh;{whole}", "bottom:-12px", ""), (whole, whole, "bottom:-12px", "")):
        assert "cut-off" not in probe(stage % page, size=size, head=kit), page


@pytest.mark.parametrize(("rule", "body", "says"), [
    ("no-keyboard", '<div id=x style="cursor:pointer">Fares</div><script>x.addEventListener("click", () => {})</script>', "no keyboard focus"),
    ("dead-link", '<a href="#50%-off">Fares</a>', "not on the page"),
    ("dead-link", '<a href="#">Fares</a>', "leads nowhere"),
    ("dead-link", '<a href="#fares">Fares</a>', "not on the page"),
    ("no-name", '<button><svg width=20 height=20></svg></button>', "without a name"),
    ("no-name", '<input placeholder="Your name">', "a placeholder is not one"),
    ("no-name", '<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width=40 height=40>', "text alternative"),
    ("heading-order", "<h1>Ferry</h1><h3>Fares</h3>", "from level 1 to 3"),
    ("no-keyboard", '<div role=button style="cursor:pointer" onclick="1">Fares</div>', "no keyboard focus"),
    ("broken-image", '<img src="missing.png" alt="The boat" width=200 height=100>', "did not load"),
    ("page-basics", '<p id=a>One</p><p id=a>Two</p>', "share the id"),
])
def test_structure_faults(probe, rule, body, says):
    assert says in " ".join(probe(body, "structure").get(rule, []))


def test_a_preload_whose_address_outlives_its_contents_is_named(probe):
    said = lambda head: " ".join(probe("<main><h1>Ferry</h1></main>", "structure", head=head).get("unmarked-preload", []))
    assert "kit/scene.js: the address stays" in said('<link rel=modulepreload href="kit/scene.js">')
    wide = 'imagesrcset="img/night-1920.webp 1920w, img/day-3840.webp 3840w" imagesizes=100vw>'
    assert "img/boat.webp, img/night-1920.webp, img/day-3840.webp and 1 more" in said(f'<link rel=preload as=image href="img/boat.webp" {wide}<link rel="preload" as=script href="/main.js">')
    for file in ("img/house-2x.webp", "img/night-1280x720.webp", "hero1920.webp", "js/MainPage.js", "IMG_1204.jpg", "3d.js",  # Counts, sizes and capitals are no hash,
                 "img/hero-tall-800.webp", "img/house-night-2x.webp", "img/boat-1200-800.webp"):  # nor are eight letters with a dash among them.
        assert file in said(f'<link rel=preload as=image href="{file}">')
    for file in ("kit/scene.js?2a7fb251", "assets/index-DiwrgTda.js", "main.3c3a8f5d.js", "chunk-7QWERTY2.js", "/_next/static/chunks/main-app.js", "/_nuxt/DlAUqK2U.js", "/static/9f8e7d6c/app.js",
                 "assets/B-9x_2aQ.css", "assets/index-Cdefghij.js", "assets/index.md.DBnLWPQz.lean.js", "img/KkPMmHd3hP-1200.webp", "vendor/jquery-3.7.1.min.js", "https://cdn.example.com/boat.webp"):
        assert not said(f'<link rel=preload as=script href="{file}">'), file
    assert not said('<link rel=preload as=font href="fonts/harbour.woff2" crossorigin><link rel=stylesheet href="style.css"><link rel=preload as=image imagesrcset="img/boat.webp?1f 1x">')


def test_an_icon_may_carry_the_name_and_an_id_that_counts_is_no_place(probe):
    assert "no-name" not in probe('<a href="#x"><svg role=img aria-label="GitHub" width=20 height=20></svg></a><p id=x>Words</p>', "structure")
    assert probe('<nav id="radix-:r3:"><a class=top href="#">Fares</a></nav>', "structure")["dead-link"][0].startswith("nav > a.top:")


def test_words_may_pass_under_a_pinned_bar_but_not_start_there(probe):
    page = """<header style="position:fixed;inset:0 0 auto;padding:8px">Harbour ferry</header><p style="margin:0;padding:10px">Returns cost six pounds</p>
      <div style="height:3000px"></div><script>scrollTo(0, %d)</script>"""
    assert "drawn over" in " ".join(probe(page % 0, "clashes").get("text-overlap", [])) and "text-overlap" not in probe(page % 6, "clashes")
    assert "text-overlap" in probe(page.replace("<p style", '<div style="display:contents;position:absolute"><p style').replace("</p>", "</p></div>") % 0, "clashes")  # A wrapper without a box is no hidden label.


def test_the_options_of_a_list_leave_the_focus_in_its_field(probe):
    ships = '<ul role=listbox id=ships><li role=option style="cursor:pointer" onclick="1">Maren Holt</li></ul>'
    assert "no-keyboard" not in probe(f'<main><h1>Find</h1><input role=combobox aria-label=Ship aria-controls=ships aria-expanded=true>{ships}</main>', "structure")
    assert "no-keyboard" in probe(f"<main><h1>Find</h1>{ships}</main>", "structure")


def test_words_a_page_measures_are_measured_again_when_they_grow(probe):
    page = """<main><h1>Plan</h1><p id=ship style="width:150px;height:24px;margin:0;overflow:hidden;white-space:nowrap" data-name="">Nordic Constellation</p></main><script>
      const fit = () => { ship.dataset.name ||= ship.textContent; while (ship.scrollWidth > ship.clientWidth) ship.textContent = ship.textContent.slice(0, -2); }; %s</script>"""
    assert "long-text" in probe(page % "fit()", "stretch") and "long-text" not in probe(page % "fit(); addEventListener('resize', fit)", "stretch")


def test_a_headline_a_scene_put_away_still_counts(probe):
    assert "heading-order" not in probe('<main><h1 style="visibility:hidden">Boats</h1><h2 style="opacity:0">Today</h2><p>Six pounds</p></main>', "structure")


def test_app_routes_and_the_top_of_the_page_are_real_destinations(probe):
    assert "dead-link" not in probe('<main><h1>Ferry</h1><a href="#/fares">Fares</a><a href="#top">Up</a></main>', "structure")


@pytest.mark.parametrize(("rule", "body", "says"), [
    ("fallback-font", '<p style="font-family:Nowhere Grotesk,Arial">Fares for today</p>', "is not loaded"),
    ("near-twins", '<p style="font-size:16px">Fares</p><p style="font-size:16.5px">Times</p>', "16 px and 16.5 px"),
    ("many-sizes", "".join(f'<p style="font-size:{size}px">Fares</p>' for size in range(12, 51, 3)), "13 text sizes"),
    ("near-miss", "".join(f'<p style="margin:0 0 9px {left}px">Boats leave every forty minutes</p>' for left in (40, 40, 40, 43, 43)), "3 px from"),
])
def test_system_faults(probe, rule, body, says):
    assert says in " ".join(probe(body, "system").get(rule, []))


LABELLED = "".join('<p style="{}">{}</p><h2 style="font-size:40px;margin:4px 0 40px">Bread for {}</h2>'.format("{}", *row) for row in (("The list", "Monday"), ("The price", "Friday"), ("The people", "Sunday")))


@pytest.mark.parametrize(("body", "says"), [
    (LABELLED.replace("{}", "margin:0;font-size:12px;text-transform:uppercase;letter-spacing:.1em"), "“The list” stands over the headings, 3 times"),
    (LABELLED.replace("{}", "margin:0;font-size:13px;width:max-content;padding:4px 12px;border-radius:99px;background:#eee"), "stands over the headings, 3 times"),
    ('<h1 style="font-size:60px">Tomorrow, <em>on paper</em></h1><h2 style="font-size:40px">What went <span style="font-family:Georgia">unsold</span></h2>', "turns italic or into another face, 2 times"),
    ('<h1 style="font-size:60px;background:linear-gradient(90deg,red,blue);-webkit-background-clip:text;color:transparent">Bread</h1>', "filled with a gradient"),
    ('<div style="display:flex;gap:20px">' + '<div><div style="width:44px;height:44px;border-radius:10px;background:#dde"><svg width=20 height=20></svg></div><h3>Fast</h3><p>Very.</p></div>' * 3 + "</div>", "tinted tiles over short texts, 3 times"),
    ('<div style="border-left:4px solid #06c;background:#f6f6f6;padding:12px;margin:9px">Rain on Friday, fewer rolls</div>' * 2, "one coloured edge, 2 times"),
    ("<p><span>🚀</span> Quick</p><p><span>🔒</span> Safe</p>", "emoji in place of icons, 2 times"),
])
def test_worn_habits_of_generated_pages_are_named(probe, body, says):
    assert says in " ".join(probe(body, "system").get("worn-habit", [])), probe(body, "system")


@pytest.mark.parametrize("body", [
    LABELLED.replace("{}", "margin:0;font-size:14px"),  # Dates and places over a line of a story, in plain words.
    '<h1 style="font-size:60px;font-style:italic">Tomorrow, <b>on paper</b></h1>', '<h2 style="font-size:40px">What went <em>unsold</em></h2>',
    '<blockquote style="border-left:3px solid #06c;padding-left:12px">One baker said so.</blockquote>', "<p>© 2026 Hearth™</p><p>©</p>",
])
def test_choices_that_only_resemble_a_worn_habit_pass(probe, body):
    assert "worn-habit" not in probe(body, "system")


def pressed(browser, url, how=None):
    """What pressing every button of a page finds, and how many were pressed."""
    found, (_, [press]) = FORGE.design_check.Findings(), FORGE.design_check._passes(url, how or {}, True, None)
    done = press(browser, found)
    return done, {row["at"]: row["widths"] for row in found.rows() if row["rule"] == "dead-control"}


@pytest.fixture
def shop():
    """A server that keeps count of what it was asked to change. Its page is whatever the test puts there."""
    asked, pages = [], {}

    class Shop(BaseHTTPRequestHandler):
        def answer(self):
            asked.append(self.command) if self.command != "GET" else time.sleep(0.5 if "slow" in self.path else 0)
            data = pages.get(self.path, "ok").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript" if self.path.endswith(".js") else "text/html")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_DELETE = do_PUT = answer

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Shop)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", pages, asked
    server.shutdown()
    server.server_close()


def test_buttons_that_do_nothing_are_told_from_those_that_act(browser, tmp_path):
    works = """<button onclick="document.title = 'x'">Rename</button><button popovertarget=menu>Menu</button><div id=menu popover>Items</div>
      <button onclick="setTimeout(() => out.textContent = 'later', 700)">Slow</button><p id=out></p>
      <form><input required aria-label=Name value=Ada><button>Send</button><button type=reset>Clear</button></form><button onclick="location.reload()">Again</button>
      <button onpointerdown="this.title = 'open'">Opens on the way down</button><button onclick="q.focus()">Search</button><input id=q aria-label=Search><button onclick="n.value++">More</button><input id=n aria-label=Count value=1>
      <button onclick="file.click()">Attach</button><input type=file id=file hidden><button onclick="history.back()">Back</button><a role=button href="https://x.test/" target=_blank>Guide</a>
      <a href="https://x.test/" target=_blank><button>Terms</button></a><button onclick="window.close()">Close</button>
      <button onclick="const beep = sound.createOscillator(); beep.start()">Beep</button><button onclick="if (event.isTrusted) place.innerHTML = '<iframe title=Map src=//localhost:9/></iframe>'">Map</button><div id=place></div><script>const sound = new AudioContext()</script>
      <button onclick="pen.getContext('2d').fillRect(0, 0, 60, 60)">Draw</button><canvas id=pen width=60 height=60></canvas><div style="height:2000px"></div><button onclick="window.scrollTo(0, 0)">To the top</button>"""
    path = tmp_path / "page.html"
    path.write_text(f"""<!doctype html><html lang=en><title>t</title><style>button:hover{{background:gold}}:focus{{outline:3px solid red}}</style><button id=dead>Save</button><button disabled>Off</button><button aria-pressed=true>Chosen</button>{works}
      <button id=late onclick="fetch('data:,x').then(() => setTimeout(() => out.textContent += '.', 300))">Refresh</button><button id=silent>Export</button>""", encoding="utf-8")
    done, dead = pressed(browser, path.as_uri())
    assert dead == {"#dead": [1440], "#silent": [1440]} and done == {"pressed": 20, "buttons": 20, "restless": False}, (done, dead)


def test_a_button_is_heard_on_a_page_that_moves_and_one_that_shuts_its_picker_leaves_the_others_counted(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>@keyframes beat{50%{opacity:.2}}#dot{width:60px;height:60px;background:red;animation:beat .4s infinite}</style><div id=dot></div><canvas id=sea width=200 height=100></canvas>
      <button id=late onclick="setTimeout(() => { panel.hidden = false; }, 120)">Show</button><p id=panel hidden>Panel</p><button id=view onclick="shift = 60">Fly there</button><button id=dead>Save</button>
      <script>let shift = 0; const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, pen = sea.getContext('2d'); (function draw(now) { pen.clearRect(0, 0, 200, 100); pen.fillRect(shift + (calm ? 0 : now / 10 % 40), 20, 40, 40); requestAnimationFrame(draw); })(0)</script>""", encoding="utf-8")
    assert pressed(browser, path.as_uri())[1] == {"#dead": [1440]}
    path.write_text("""<!doctype html><html lang=en><title>t</title><div id=pick>""" + "".join(f"<button onclick='pick.hidden = true'>Day {day}</button>" for day in range(12)) + "</div>", encoding="utf-8")
    done, dead = pressed(browser, path.as_uri())
    assert dead == {} and done["buttons"] == 12 and done["pressed"] == 2 * FORGE.design_check.ROUNDS, done


WRITES = {  # What each button does, how many of these write when nobody stops them, and what the page holds for it.
    "workers": ({"order": "fetch('/', {method: 'DELETE'})", "worker": "own.postMessage(1)", "kept": "tell(1)", "shared": "both.port.postMessage(1)", "port": "line.port1.postMessage(1)",
                 "new": "new Worker('/worker.js').postMessage(1)", "form": "far.submit()", "message": "navigator.serviceWorker.controller?.postMessage(1)", "socket": "wire.send('x')"}, 8,
                "<form id=far method=post action=/form target=_blank></form>", """const own = new Worker('/worker.js'), tell = own.postMessage.bind(own), both = new SharedWorker('/shared.js'), line = new MessageChannel(), wire = new WebSocket('ws://' + location.host);
                both.port.postMessage(line.port2, [line.port2]); WebSocket.prototype.close.call(wire); navigator.serviceWorker.register('/sw.js');"""),
    # Another site, a frame that may not reach out, one of the page's own, and forms that open a window.
    "frames": ({"site": "say(other, 'ask')", "boxed": "say(box, 'ask')", "inner": "say(near, 'send')", "asks": "near.contentWindow.f.requestSubmit()", "window": "own.requestSubmit()", "late": "navigator.serviceWorker.register('/late.js')"}, 6,
               "<iframe id=other title=a src='//localhost:PORT/frame.html'></iframe><iframe id=box title=b sandbox='allow-scripts allow-forms allow-popups' src=/frame.html></iframe><iframe id=near title=c src=/frame.html></iframe><form id=own method=post action=/own target=_blank></form>",
               "const say = (frame, what) => { frame.contentWindow.postMessage(what, '*'); out.textContent += what; }; own.onsubmit = event => event.stopPropagation();"),
    # Windows that write once they open, what a frame has kept since it came, and a page that saves as it goes.
    "elsewhere": ({"window": "kept('/write.html')", "link": "away.click()", "frame": "near.contentWindow.a.click(); out.textContent += 1", "held": "near.contentWindow.both.port.postMessage(1)",
                   "later": "globalThis.fetchLater?.('/', {method: 'POST', activateAfter: 0}); out.textContent += 2", "leave": "changed = true; out.textContent += 3", "back": "near.contentWindow.history.back()"}, 4,
                  "<a id=away href=/write.html target=_blank>Away</a><iframe id=near title=c src=/frame.html></iframe>",
                  "const kept = open.bind(window); let changed = false; addEventListener('pagehide', () => { if (changed) fetch('/', {method: 'DELETE', keepalive: true}); });"),
}


# Some buttons listen to people alone, and get a press that comes from the browser itself.
@pytest.mark.parametrize("by, genuine", [("workers", False), ("workers", True), ("frames", False), ("frames", True), ("elsewhere", False)])
def test_nothing_a_button_starts_is_written_whoever_would_send_it(browser, shop, by, genuine):
    root, pages, asked = shop
    does, writes, holds, first = WRITES[by]
    pages["/worker.js"] = "onmessage = () => fetch('/', {method: 'PUT'})"
    pages["/shared.js"] = "const write = () => fetch('/', {method: 'PUT'}); onconnect = ({ports: [port]}) => { port.onmessage = ({data}) => { if (data instanceof MessagePort) data.onmessage = write; else write(); }; }"
    pages["/sw.js"] = "addEventListener('install', () => skipWaiting()); addEventListener('activate', event => event.waitUntil(clients.claim())); addEventListener('fetch', event => event.respondWith(fetch(event.request))); addEventListener('message', () => fetch('/', {method: 'POST'}))"
    pages["/late.js"] = "addEventListener('install', event => event.waitUntil(fetch('/', {method: 'POST'})))"
    pages["/write.html"] = "<!doctype html><title>w</title><script>fetch('/', {method: 'POST'})</script>"
    pages["/frame.html"] = "<!doctype html><title>f</title><form id=f method=post action=/ target=_blank></form><a id=a href=/write.html target=_blank>Away</a><script>onmessage = ({data}) => { if (data === 'send') f.submit(); if (data === 'ask') fetch('/', {method: 'POST'}); }</script><script>both = new SharedWorker('/shared.js')</script>"
    buttons = "".join(f"<button id={name}>{name}</button>" for name in [*does, "dead"])
    acts = "".join(f"{name}: () => {{ {what} }}, " for name, what in does.items())
    pages["/"] = f"""<!doctype html><html lang=en><title>t</title><meta name=viewport content="width=device-width">{buttons}<p id=out></p>{holds.replace("PORT", root.rpartition(":")[2])}
      <script>{first}
      const acts = {{ {acts} }};
      for (const el of document.querySelectorAll("#shared, #site")) el.onfocus = acts[el.id]; // A real click focuses the button before pressing it.
      for (const [name, act] of Object.entries(acts)) document.getElementById(name).onclick = event => {{ if (event.isTrusted || !{str(genuine).lower()}) act(); }};</script>"""
    with FORGE.design_look.shown(browser, root, LAPTOP, {}) as page:  # Left alone they do write, or this would prove nothing.
        page.evaluate("async own => { if (own) await navigator.serviceWorker.ready; }", by == "workers")
        for name in does:  # Each finishes its own request before another opens a window.
            if name == "back":  # That one would take the page away.
                continue
            before = len(asked)
            page.evaluate("name => { try { acts[name](); } catch { /* The socket is closed. */ } }", name)
            if name not in ("socket", "later", "leave"):
                assert until(browser, lambda: len(asked) > before), (name, asked)
        assert len(asked) >= writes, asked
    assert by != "elsewhere" or until(browser, lambda: "DELETE" in asked), asked
    asked.clear()
    done, dead = pressed(browser, root)
    browser.listen(0.5)
    assert asked == [] and dead == {"#dead": [1440]} and done["pressed"] == len(does) + 1, (asked, done, dead)


@pytest.mark.xdist_group("page-clock")  # Keep the real clock away from simultaneous browser slowdown tests.
def test_a_clock_hides_neither_a_dead_button_nor_one_that_draws(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><p id=line><b id=clock style="font-size:40px">--</b> <button id=dead>Export <i id=left>9</i></button></p><button id=draws>Draw</button><canvas id=board></canvas>
      <script>const tell = () => { clock.textContent = new Date().toTimeString().slice(0, 8); }; tell(); setInterval(tell, 1000); draws.onclick = () => board.getContext('2d').fillRect(0, 0, 90, 90);</script>""", encoding="utf-8")
    assert pressed(browser, path.as_uri())[1] == {"#dead": [1440]}
    # A clock that is late may show the same second twice and the next one right after the press: once it has moved it is out of sight, but never the button or what holds it.
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        page.evaluate(FORGE.design_check.probe(), "hush", "0.1")  # The dead button, by its place.
        assert page.evaluate("""async () => { left.textContent = 8; line.append('!'); clock.textContent = '--'; await null; await new Promise(requestAnimationFrame);
          return [clock, left, dead, line, draws].map(el => getComputedStyle(el).visibility); }""") == ["hidden", *["visible"] * 4]


def test_a_button_that_looks_pressed_for_long_has_drawn_nothing(browser, tmp_path):
    path = tmp_path / "page.html"  # As on a busy computer, which shows that look a second late.
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>#dead{background:#eee;transition:background 0s 1.3s}#dead:active{background:#000;transition:none}</style><button id=dead>Export</button>
      <button id=draws>Draw</button><canvas id=board></canvas><script>draws.onclick = () => board.getContext('2d').fillRect(0, 0, 90, 90);</script>""", encoding="utf-8")
    assert pressed(browser, path.as_uri())[1] == {"#dead": [1440]}


def test_words_that_change_late_do_not_hide_what_a_button_draws(browser, tmp_path):
    path = tmp_path / "page.html"  # They change between the two pictures that would show a page standing still, as a clock does on a busy computer.
    path.write_text("""<!doctype html><html lang=en><title>t</title><p id=clock style="font-size:40px">--</p><button id=draws>Draw</button><canvas id=board></canvas>
      <script>draws.onfocus = () => setTimeout(() => { clock.textContent = '14:20'; }, 2300); draws.onclick = () => board.getContext('2d').fillRect(0, 0, 90, 90);</script>""", encoding="utf-8")
    assert pressed(browser, path.as_uri())[1] == {}


def test_every_button_gets_its_turn_and_nothing_reaches_the_server(browser, shop):
    root, pages, asked = shop
    pages["/"] = """<!doctype html><html lang=en><title>t</title><meta name=viewport content="width=device-width"><style>#burger{display:none}@media(max-width:600px){#burger{display:block}}</style><button id=burger>Menu</button>
      <button onclick="fetch('/orders/1', {method: 'DELETE'})">Delete</button><button onclick="const x = new XMLHttpRequest(); x.open('POST', '/orders'); x.send('{}')">Copy</button>
      <button onclick="navigator.sendBeacon('/orders', 'x')">Tell</button><button onclick="fetch('/slow').then(got => got.text()).then(text => out.textContent = text)">Load</button><p id=out></p>
      <button role=tab onclick="one.hidden = false; two.hidden = true">One</button><button role=tab onclick="one.hidden = true; two.hidden = false">Two</button><div id=one><button onclick="this.title = 1">In one</button></div><div id=two hidden><button id=never>In two</button></div>"""
    done, dead = pressed(browser, root)
    assert dead == {"#burger": [390]} and done == {"pressed": 8, "buttons": 8, "restless": False} and asked == [], (done, dead, asked)
    # In front of an open dialog nobody reaches the page, and the button that closes it does not hide the others from the check.
    pages["/"] = """<!doctype html><html lang=en><title>t</title><button id=behind>Behind</button><dialog id=sure><button onclick="sure.close()">×</button><button onclick="sure.close()">Cancel</button><button id=gone>Delete</button></dialog><script>sure.showModal()</script>"""
    done, dead = pressed(browser, root)
    assert dead == {"#gone": [1440]} and done["pressed"] == done["buttons"] == 3, (done, dead)


def test_contrast_is_measured_on_the_pixels_behind_the_words(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><body style="margin:0;font:18px/1.5 Arial">
      <p id=picture style="margin:0;padding:20px;color:#fff;background:linear-gradient(90deg,#000 50%,#eee 50%)">White words cross from a dark half of a picture into a light half of it, and go on for the whole line</p>
      <p id=veil style="opacity:.3">Faded words</p><p id=fine>Plain words</p>
      <div style="height:30px;overflow:hidden">Shown<p id=below style="margin:20px 0 0;color:#fff">Below the edge of its box</p></div>
      <div style="mask-image:linear-gradient(#000,transparent)"><p id=fading style="color:#aaa">Fading on purpose</p></div>
      <div style="position:fixed;inset:auto 0 0;padding:10px;background:#fff;color:#ddd" id=bar>A faint bar</div></body>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        assert FORGE.design_check._read(page, FORGE.design_check.probe(), LAPTOP, found, True) == 0
    assert {row["at"]: row["rule"] for row in found.rows()} == {"#picture": "low-contrast", "#veil": "low-contrast", "#bar": "low-contrast"}


def test_contrast_is_not_guessed_where_the_ink_is_mixed_or_the_ground_takes_its_colour(browser, tmp_path):
    lines = "".join(f"<span style='display:block{';background:#aaa' if row == 5 else ''}'>Line {row} of a paragraph</span>" for row in range(7))
    path = tmp_path / "page.html"
    path.write_text(f"""<!doctype html><html lang=en><title>t</title><style>body{{margin:0;font:16px/1.5 Arial}}p{{margin:8px}}</style>
      <nav style="mix-blend-mode:difference;color:#fff">Drawn black on white</nav><p><span id=badge style="color:#15803d;background:currentColor;padding:4px"><b style="color:#fff">Live now</b></span></p>
      <p><span id=tint style="color:#8a8a8a;background:color-mix(in srgb, currentColor 40%, white);padding:4px">Tinted by its own ink</span></p>
      <p><input id=typed value="A name somebody typed" style="color:#ccc"><select id=choice style="color:#ccc"><option>The first choice</select><input id=old type=submit value="Order now" style="color:#ccc;background:#fff"></p>
      <svg width=300 height=40 viewBox="0 0 600 80"><defs><linearGradient id=g><stop stop-color=red /></linearGradient></defs><text y=30 font-size=40 fill="url(#g)">Filled with a pattern</text><text id=tiny y=60 font-size=20>Half its size</text></svg>
      <p style="color:#777;width:300px">{lines}</p>""", encoding="utf-8")
    rows = faults(browser, path)
    faint = {row["at"] for row in rows if row["rule"] == "low-contrast"}
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0;font:16px/1.5 Arial}input{background:none;border:0;color:#fff}</style><p>Fares</p><div style="max-height:0;overflow:hidden"><input type=submit value=Order></div>
      <div style="height:40px"><input value=Hidden style="position:absolute"><div style="position:absolute;width:300px;height:30px;background:#fff">A panel over it</div></div>""", encoding="utf-8")
    assert read(browser, path) == set()
    assert {"#tint", "#typed", "#choice", "#old"} <= faint and not any("nav" in at or "b" == at.split(" > ")[-1] or "svg" in at for at in faint), rows
    assert sum("span" in at and "nth-of-type(6)" in at for at in faint) == 1 and [row["at"] for row in rows if row["rule"] == "small-text"] == ["#tiny"], rows


def test_keyboard_focus_must_show_and_stay_in_sight(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><input type=date aria-label=Day><button id=after style="outline:none">After</button>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        FORGE.design_check._keyboard(page, FORGE.design_check.probe(), LAPTOP.width, found)
    assert "#after" in {row["at"] for row in found.rows()}
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>#plain:focus{outline:none}#ring:focus{outline:3px solid red}
      .field:focus-within{background:gold}.field input{outline:none;border:0}</style><button id=plain>One</button><button id=ring>Two</button><button id=chosen style="outline:2px solid" onfocus="this.style.outline='3px dashed'" onblur="this.style.outline='2px solid'">Three</button>
      <label class=field>Name <input id=inside></label><button id=off style="position:absolute;left:0;top:-90px">Off</button>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        stops = FORGE.design_check._keyboard(page, FORGE.design_check.probe(), LAPTOP.width, found)
    assert stops == 5 and {row["at"]: row["rule"] for row in found.rows()} == {"#plain": "no-focus", "#off": "hidden-focus"}
    path.write_text(SOUND.replace("</main>", "<input id=last aria-label=Name autofocus></main>"), encoding="utf-8")  # A state may leave the focus in the last field.
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {"do": [{"type": ["#last", "Ada"]}]}) as page:
        assert FORGE.design_check._keyboard(page, FORGE.design_check.probe(), LAPTOP.width, FORGE.design_check.Findings()) == 3


def test_a_drawer_beyond_the_edge_is_no_open_dialog(browser, tmp_path):
    path, found = tmp_path / "page.html", FORGE.design_check.Findings()
    path.write_text(SOUND.replace("</main>", """<button id=dead>Save</button><p onfocusin="this.firstChild.after(Object.assign(document.createElement('a'), {href: '#fares', textContent: 'More'}))" onfocusout="this.querySelector('a')?.remove()"><button>Tours</button></p></main>
      <div role=dialog aria-modal=true aria-label=Menu style="position:fixed;inset:0 0 0 auto;width:300px;transform:translateX(100%)"><button onclick="this.title = 1">Close</button></div>"""), encoding="utf-8")
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        FORGE.design_check._keyboard(page, FORGE.design_check.probe(), LAPTOP.width, found)
    assert {row["rule"] for row in found.rows()} <= {"hidden-focus"}
    done, dead = pressed(browser, path.as_uri())
    assert dead == {"#dead": [1440], "p:nth-of-type(4) > button": [1440]} or set(dead) >= {"#dead"}, (done, dead)
    assert not any("dialog" in at or "div" in at for at in dead)


def test_focus_that_lands_where_nobody_sees_it_is_told_and_what_shows_it_elsewhere_passes(browser, tmp_path):
    path, found = tmp_path / "page.html", FORGE.design_check.Findings()
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>.card:focus-visible{outline:none}.card:focus-visible h3{outline:2px solid red}.box{opacity:0;position:absolute}.box:focus-visible+i{outline:2px solid red}.dial:focus-visible~svg .ring{stroke:red}
      .skip{position:absolute;top:-60px;transition:top .3s}.skip:focus{top:8px}</style><a class=skip href="#x">Skip to the words</a><div style="position:absolute;opacity:0"><a id=faded href="#x">In a closed menu</a></div>
      <nav style="position:fixed;left:0;top:0;width:200px;transform:translateX(-100%)"><a id=drawer href="#x">In a drawer</a></nav><div style="max-height:0;overflow:hidden"><a id=folded href="#x">In a panel</a></div>
      <section style="height:20px;overflow:hidden"><a style="position:fixed;right:20px;bottom:20px" href="#x">Help</a></section><div style="display:contents;overflow:auto"><a href="#x">In a wrapper without a box</a></div><a class=card href="#x"><h3>A card</h3></a><label><input class=box type=checkbox aria-label=Dogs><i>On</i></label><div><input class="box dial" type=range aria-label=Part><svg width=40 height=40><circle class=ring cx=20 cy=20 r=9 /></svg></div><iframe srcdoc="<button>Inside</button>" title=Map></iframe><p id=x>Words</p>""", encoding="utf-8")
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        FORGE.design_check._keyboard(page, FORGE.design_check.probe(), LAPTOP.width, found)
    assert {(row["rule"], row["at"]) for row in found.rows()} == {("hidden-focus", f"#{name}") for name in ("faded", "drawer", "folded")}, found.rows()


def test_the_parts_of_a_component_are_read_like_the_rest_of_the_page(browser, tmp_path):
    button = """<script>customElements.define('my-button', class extends HTMLElement { connectedCallback() { this.attachShadow({mode: 'open'}).innerHTML = `<style>button{font:16px Arial;color:#fff;background:#0b4a5c;border:0;padding:12px 18px}button:focus-visible{outline:3px solid #c2410c;outline-offset:3px}p{color:#bbb}</style><button><slot></slot></button>${this.dataset.note ?? ''}`; } })</script>"""
    path = tmp_path / "page.html"
    page = SOUND.replace("</main>", """<my-button style="cursor:pointer" onclick="fares.hidden = !fares.hidden">Show fares</my-button></main>""").replace("</body>", f"{button}</body>")
    path.write_text(page, encoding="utf-8")
    assert faults(browser, path) == []
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), PHONE, {}) as shown:
        for name in ("layout", "structure"):
            found.take(shown.evaluate(FORGE.design_check.probe(), name, tools=True), 390)
        assert FORGE.design_check._keyboard(shown, FORGE.design_check.probe(), 390, found) == 3 and found.rows() == []
    assert pressed(browser, path.as_uri()) == ({"pressed": 2, "buttons": 2, "restless": False}, {})
    # What a component does not show, covers or lets the host take clicks for is no fault, and a sample stays one inside it.
    parts = """<my-tip>Words of a hint</my-tip><my-slides></my-slides><my-switch tabindex=0 role=switch aria-label=Dogs></my-switch><section data-sample aria-label="Sample"><my-list></my-list></section>
      <script>const part = (name, inside, ready = () => {}) => customElements.define(name, class extends HTMLElement { connectedCallback() { const root = this.attachShadow({mode: 'open'}); root.innerHTML = inside; ready(root); } });
      part('my-tip', '<div style="opacity:0;position:absolute"><slot></slot></div>'); part('my-slides', '<div style="position:relative;height:40px"><p style="position:absolute;margin:0;color:#fff">First slide</p><p style="position:absolute;inset:0;margin:0;background:#fff;color:#111">Second slide</p></div>');
      part('my-switch', '<div style="cursor:pointer;width:40px;height:24px;background:#0b4a5c"></div>', root => root.firstChild.addEventListener('click', () => {})); part('my-list', '<p>Trusted by 500 customers</p>');</script>"""
    path.write_text(page.replace("</main>", f"{parts}</main>"), encoding="utf-8")
    assert faults(browser, path) == []
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as shown:
        assert [row["rule"] for row in shown.evaluate(FORGE.design_check.probe(), "structure", tools=True)["findings"]] == []
        assert [block["sample"] for block in shown.evaluate(FORGE.design_check.probe(), "words")["blocks"] if "Trusted" in block["text"]] == [True]
    path.write_text(page.replace("<my-button", """<my-button data-note="<p>Words nobody can read</p><a href='#nowhere'>Lost</a>" """), encoding="utf-8")
    assert [(row["rule"], "Words nobody" in row["note"]) for row in faults(browser, path)] == [("low-contrast", True)]


def test_focus_stays_in_an_open_dialog(browser, tmp_path):
    found = {}
    for name, dialog in (("own", '<div role=dialog aria-modal=true aria-label=Till style="position:fixed;inset:100px;background:#fff"><button>Connect</button></div>'),
                         ("native", "<dialog id=till><button>Connect</button></dialog><script>till.showModal()</script>")):
        (tmp_path / "page.html").write_text(SOUND.replace("</main>", f"{dialog}</main>"), encoding="utf-8")
        found[name] = FORGE.design_check.Findings()
        with FORGE.design_look.shown(browser, (tmp_path / "page.html").as_uri(), LAPTOP, {}) as page:
            FORGE.design_check._keyboard(page, FORGE.design_check.probe(), 1440, found[name])
    rules = {name: {row["rule"] for row in rows.rows()} for name, rows in found.items()}
    assert "focus-escapes" in rules["own"] and "focus-escapes" not in rules["native"], rules


@pytest.mark.parametrize("trap, faults", [
    ("till.onkeydown = e => { if (e.key === 'Tab' && e.shiftKey && document.activeElement === one) { e.preventDefault(); two.focus(); } }", {("focus-escapes", "#behind"), ("no-focus", "#two")}),  # Shut at its start alone.
    ("till.onkeydown = e => { const to = { false: { two: one }, true: { one: two } }[e.shiftKey][document.activeElement.id]; if (e.key === 'Tab' && to) { e.preventDefault(); to.focus(); } }", {("no-focus", "#two")}),
    ("before.tabIndex = after.tabIndex = 0; before.onfocus = () => setTimeout(() => two.focus(), 40); after.onfocus = () => setTimeout(() => one.focus(), 300)", {("no-focus", "#two")}),  # Guards that send the focus back, one as late as on a busy computer.
    ("", {("focus-escapes", "#front"), ("no-focus", "#two")}),  # One fault, said once.
])
def test_a_dialog_is_left_by_neither_end_and_each_of_its_controls_is_looked_at(browser, tmp_path, trap, faults):
    (tmp_path / "page.html").write_text(f"""<!doctype html><html lang=en><title>t</title><button id=front>Front</button><i id=before></i>
      <div role=dialog aria-modal=true aria-label=Till id=till style="position:fixed;inset:100px;background:#fff"><button id=one>Connect</button><button id=two style="outline:none">Cancel</button></div><i id=after></i><button id=behind>Behind</button><script>{trap}</script>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, (tmp_path / "page.html").as_uri(), LAPTOP, {}) as page:
        FORGE.design_check._keyboard(page, FORGE.design_check.probe(), 1440, found)
    assert {(row["rule"], row["at"]) for row in found.rows()} == faults


def test_a_dialog_walk_starts_at_the_first_tabbable_control(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><title>Till</title>
      <div role=dialog aria-modal=true id=till><input type=hidden><button disabled>Wait</button>
        <button id=one style="outline:none">Connect</button><button id=two>Cancel</button></div>
      <button id=behind>Behind</button><script>one.focus();
      till.onkeydown = e => { if (e.key === 'Tab' && e.shiftKey && document.activeElement === one) { e.preventDefault(); two.focus(); } }
      </script>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        FORGE.design_check._keyboard(page, FORGE.design_check.probe(), LAPTOP.width, found)
    assert {(row["rule"], row["at"]) for row in found.rows()} == {("no-focus", "#one"), ("focus-escapes", "#behind")}


def test_motion_faults(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>@keyframes spin{to{rotate:1turn}}#dot{width:20px;height:20px;background:red;animation:spin 1s infinite}
      .late{opacity:0;transition:opacity .2s}.late.in{opacity:1}</style><div id=dot></div><p>First words</p><div style="height:1200px"></div>
      <p class=late>Words that wait for the reader to arrive before they show</p>
      <script>new IntersectionObserver(all => all.forEach(e => e.isIntersecting && e.target.classList.add('in'))).observe(document.querySelector('.late'))</script>""", encoding="utf-8")

    def moves():
        found = FORGE.design_check.Findings()
        FORGE.design_check._motion(browser, path.as_uri(), {}, found)
        return {row["rule"]: row["note"] for row in found.rows()}

    assert set(moves()) == {"endless-motion", "ignores-reduced-motion"}
    # A script moves a thing without telling the browser, whatever the reader asked for.
    path.write_text("""<!doctype html><html lang=en><title>t</title><p>Words</p><div id=box style="width:200px;height:200px;background:red"></div>
      <script>(function go(t) { box.style.transform = `translateX(${t / 4 % 600}px)`; requestAnimationFrame(go); })(0)</script>""", encoding="utf-8")
    assert "by script or film" in moves()["ignores-reduced-motion"]
    path.write_text("""<!doctype html><html lang=en><title>t</title><p>Words</p><script>setTimeout(() => document.body.insertAdjacentHTML('beforeend',
      '<div style="position:fixed;inset:auto 0 0;height:300px;background:#246">We use cookies</div>'), 1800)</script>""", encoding="utf-8")
    assert "ignores-reduced-motion" not in moves()


def test_a_page_without_its_scripts_or_pictures_can_be_read(browser, tmp_path):
    path = tmp_path / "page.html"
    (tmp_path / "main.js").write_text("for (const late of document.querySelectorAll('.late')) late.classList.add('in');", encoding="utf-8")
    (tmp_path / "sky.png").write_bytes(painted(browser, '<div style="height:200px;background:#123"></div>'))

    def poor(head, script="<script src=main.js></script>", ground="#fff"):
        path.write_text(f"""<!doctype html><html lang=en><title>t</title><style>.late{{opacity:0}}.js .late{{opacity:0}}.late.in{{opacity:1}}h1{{margin:0;height:200px;color:#fff;background:{ground} url(sky.png)}}</style>{head}
          <h1>Night on the water</h1><p class=late>Words that wait for the reader to arrive before they show</p>{script}""".replace(".late{opacity:0}", "" if head else ".late{opacity:0}", 1), encoding="utf-8")
        found = FORGE.design_check.Findings()
        FORGE.design_check._poor(browser, path.as_uri(), {}, found)
        return {row["rule"]: row["note"] for row in found.rows()}

    mark = "<script>document.documentElement.classList.add('js')</script>"
    bare = poor("")
    assert "Words that wait" in bare["waits-for-script"] and "lost" not in bare["waits-for-script"] and "1.0 to 1 without it" in bare["waits-for-picture"]
    assert "when a script file is lost" in poor(mark)["waits-for-script"]
    assert poor(mark, """<script src=main.js onerror="document.documentElement.classList.remove('js')"></script>""", "#123") == {}


def test_a_first_screen_that_costs_too_much_is_told(browser, tmp_path):
    picture = painted(browser, '<div style="height:200px;background:#246"></div>')
    (tmp_path / "small.png").write_bytes(picture)
    (tmp_path / "large.png").write_bytes(picture + bytes(2_500_000))
    page = '<!doctype html><html lang=en><title>t</title><h1>Boats</h1><img src=%s.png alt="A boat" width=300 height=200><div style="height:3000px"></div><img src=large.png loading=lazy alt="" width=300 height=200>'
    for name in ("small", "large"):
        (tmp_path / f"{name}.html").write_text(page % name, encoding="utf-8")

    def costs(address):
        found = FORGE.design_check.Findings()
        with FORGE.design_look.shown(browser, address, LAPTOP, {}, settle=False) as opened:
            FORGE.design_check._read(opened, FORGE.design_check.probe(), LAPTOP, found, True)
        return {row["rule"]: row["note"] for row in found.rows()}

    with FORGE.design._site(tmp_path) as root:
        assert "heavy-start" not in costs(f"{root}/small.html")
        assert "2.5 MB" in costs(f"{root}/large.html")["heavy-start"]


def test_inline_results_and_examples_do_not_exempt_the_surrounding_claims(browser, tmp_path):
    path = tmp_path / "results.html"
    path.write_text("""<!doctype html><p>Saves <output><strong>6</strong></output> hours a week</p>
      <p>Example: <span data-sample>Sample: Saves 12 hours a week</span></p>
      <p>We save <output>4</output> hours a week for <strong>300</strong> customers.</p>""", encoding="utf-8")
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        blocks = page.evaluate(FORGE.design_check.probe(), "words")["blocks"]
    assert [block["text"] for block, _ in FORGE.design_words.claims(blocks, "")] == ["We save hours a week for 300 customers."]
    assert [block["text"] for block in blocks if block["kind"] == "data"] == ["6", "4"]


def test_copy_is_checked_where_it_appears_and_shared_findings_merge(browser, tmp_path):
    path = tmp_path / "index.html"
    path.write_text(SOUND.replace("</main>", """<style>
      @media (min-width: 601px) { #phone { display: none } }
      @media (max-width: 600px), (min-width: 1000px) { #tablet { display: none } }
    </style><p id=phone>We serve 1.5 million customers</p><p data-sample id=tablet>Friday departures</p>
    <p id=shared>Coming soon</p><p>Our customer says: <q>This changed the way I work every single day.</q> Press <q>Save</q>.</p></main>"""), encoding="utf-8")
    check = FORGE.design_check
    found = check.Findings()
    passes, _ = check._passes(path.as_uri(), {}, True, "We serve 1,000,000 customers.")
    for work in passes:
        if getattr(work, "func", work).__name__ == "study":
            work(browser, found)
    rules = {"placeholder-text", "unsourced", "unmarked-sample"}
    assert sorted((row["rule"], row["widths"]) for row in found.rows() if row["rule"] in rules) == [
        ("placeholder-text", [390, 820, 1440]), ("unmarked-sample", [820]), ("unsourced", [390]), ("unsourced", [390, 820, 1440])]


def test_what_a_page_says_is_read_as_a_visitor_reads_it(browser, tmp_path):
    path = tmp_path / "said.html"
    path.write_text("""<!doctype html><style>.w { display: inline-block; margin-right: .3em } details p { margin: 0 }</style>
      <p>We serve <b>1</b><span>2</span><span>,</span><span>000</span> teams</p><h2><span class=w>Used</span><span class=w>by</span><span class=w>5,000</span><span class=w>shops</span></h2>
      <table><tr><td>Trusted by 300 schools</td></tr></table><dl><dt>Reach</dt><dd>Loved by 400 clients</dd></dl>
      <details><summary>Who bakes with it?</summary><p>Trusted by 700 brands</p><p hidden>Trusted by 800 brands</p></details>
      <a href=#more><h3>Bakeries</h3><p>Over 900 restaurants use it</p></a><button>See all 60 teams</button>
      <blockquote><p>It saved our mornings.</p><cite>Tom Reed, Leeds</cite></blockquote>""", encoding="utf-8")
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        blocks = page.evaluate(FORGE.design_check.probe(), "words")["blocks"]
        assert page.evaluate("() => document.querySelector('details').open") is False
    told = lambda facts: [block["text"] for block, _ in FORGE.design_words.claims(blocks, facts)]
    assert told("Tom Reed: “It saved our mornings.”") == ["We serve 12,000 teams", "Used by 5,000 shops", "Trusted by 300 schools", "Loved by 400 clients", "Trusted by 700 brands", "Over 900 restaurants use it"]
    assert told("12,000 teams, 5,000 shops, 900 restaurants. Trusted by 300 schools and 700 brands, loved by 400 clients. It saved our mornings.") == []


def test_every_finding_leads_to_one_element_at_every_width(browser, tmp_path):
    card = "<div class=grid><div class=card><p>{}</p></div><div class=card><p>Plain words</p></div></div>"
    path = tmp_path / "paths.html"
    path.write_text(f"""<!doctype html><style>@media (max-width: 600px) {{ .wide {{ display: none }} }}</style><p class=wide>Only here</p><section>{card.format("Saves 6 hours a week")}</section>
      <section>{card.format("Saves 40% of the flour")}</section><p id=twice>Rated 4.8</p><p id=twice>Rated 4.9</p><my-card></my-card><my-card></my-card>
      <script>customElements.define("my-card", class extends HTMLElement {{ connectedCallback() {{ this.attachShadow({{mode: "open"}}).innerHTML = "<p>Trusted by 500 teams</p><p>Trusted by 600 teams</p>"; }} }})</script>""", encoding="utf-8")
    paths = []
    for size in (PHONE, LAPTOP):
        with FORGE.design_look.shown(browser, path.as_uri(), size, {}) as page:
            blocks = page.evaluate(FORGE.design_check.probe(), "words")["blocks"]
        paths.append([(block["at"], block["text"]) for block, _ in FORGE.design_words.claims(blocks, "")])
    assert len({at for at, _ in paths[0]}) == 8 and paths[0] == paths[1], paths


def test_a_figure_is_read_when_it_has_stopped_counting(browser, tmp_path):
    path = tmp_path / "count.html"
    path.write_text("""<!doctype html><p><span id=count>0</span> teams use it</p><p>Trusted by 70 brands</p>
      <script>const began = performance.now(); (function tick() { const part = Math.min(1, (performance.now() - began) / 2000); count.textContent = Math.round(5000 * part).toLocaleString("en"); if (part < 1) requestAnimationFrame(tick); })()</script>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    passes, _ = FORGE.design_check._passes(path.as_uri(), {}, True, "5,000 teams use it.")
    for work in passes:
        if getattr(work, "func", work).__name__ == "study":
            work(browser, found)
    assert [row["note"].split("”")[0] for row in found.rows() if row["rule"] == "unsourced"] == ["“Trusted by 70 brands"]


def test_a_frame_a_waiting_word_and_a_named_choice_are_no_faults(browser, tmp_path):
    picture = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    path = tmp_path / "frame.html"
    path.write_text(f"""<!doctype html><style>img {{ width: 60px; height: 60px; box-sizing: content-box }} #turn {{ height: 34px; overflow: hidden; font: 28px/32px Arial }} #turn span {{ display: block }}</style>
      <img id=framed style="padding: 4px 30px; border: solid; border-width: 0 9px" src="{picture}" alt=""><img id=pulled style="width: 90px" src="{picture}" alt="">
      <div id=turn><span>bakers</span><span>brewers</span></div><div id=cut style="height: 48px; overflow: hidden; font: 28px/32px Arial"><span style="display: block">bakers</span><span style="display: block">brewers</span></div>
      <select id=bare><option>One</select><label>Size <select><option>One</select></label>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {}) as page:
        for name in ("layout", "structure"):
            found.take(page.evaluate(FORGE.design_check.probe(), name, tools=True), 1440)
    assert {(row["rule"], row["at"]) for row in found.rows() if row["rule"] in ("stretched-image", "cut-off", "no-name")} == {
        ("stretched-image", "#pulled"), ("cut-off", "#cut > span:nth-of-type(2)"), ("no-name", "#bare")}


def test_check_passes_a_sound_page_and_fails_a_faulty_one(browser, tmp_path, run_here):
    good, bad = tmp_path / "good.html", tmp_path / "bad.html"
    good.write_text(SOUND, encoding="utf-8")
    # On a phone lying on its side the tall letters climb into the line at the top.
    bad.write_text(SOUND.replace("max-width:62ch", "max-width:640px").replace("<main>", '<main><div style="width:700px">x</div><p>Trusted by 500+ ferry lines</p>').replace("</main>", """</main><div style="height:100vh;position:relative">
      <b style="position:absolute;left:20px;top:8px">Harbour</b><b style="position:absolute;left:20px;bottom:20px;font:60px/1 Arial">A<br>B<br>C<br>D<br>E<br>F</b></div>"""), encoding="utf-8")
    facts = tmp_path / "brief.md"
    facts.write_text("Boats cross every forty minutes. A return is six pounds.", encoding="utf-8")
    done = run_raw("--pretty", "design", "check", str(good), "--facts", str(facts), timeout=120)
    assert done.returncode == 0 and "0 to fix, 0 to decide; 30 widths from 320 to 2560 px" in done.stdout, done.stdout + done.stderr
    done = run_here("design", "check", str(bad), "--facts", str(facts))
    rows = {row["rule"]: row for row in told(done)["pages"][0]["findings"]}
    assert done.returncode == 1 and rows["sideways-scroll"]["widths"][0] == 320 and max(rows["sideways-scroll"]["widths"]) < 760
    assert "Trusted by" in rows["unsourced"]["note"] and rows["text-overlap"]["widths"] == [844]


def test_a_plan_opens_each_state_the_way_a_visitor_reaches_it(browser, tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text(SOUND.replace("</main>", """<p id=now></p><p id=name></p><p id=net>online</p><button id=open>Open a note</button><textarea id=note aria-label=Note hidden></textarea></main>
      <script>now.textContent = new Date().toISOString().slice(0, 13); document.getElementById('name').textContent = localStorage.getItem('name') || 'nobody';
      addEventListener('offline', () => net.textContent = 'offline'); open_ = document.getElementById('open'); open_.onclick = () => { note.hidden = false; note.focus(); }</script>"""), encoding="utf-8")
    plan = tmp_path / "design.json"
    plan.write_text(json.dumps({"version": 1, "root": "site", "screens": {"home": {"open": "index.html", "states": {
        "evening visit": {"at": "2026-12-22T19:40:00+00:00", "storage": {"name": "Ada"}, "offline": True,
                          "do": [{"click": "text=Open a note"}, {"type": ["#note", "Bring a coat"]}]}}}}}), encoding="utf-8")
    first, state = FORGE.design_plan.load(str(plan)).states
    read = "() => [now.textContent, document.getElementById('name').textContent, net.textContent, note.value]"
    with FORGE.design._site(site) as address:
        for how, expected in ((state.how, ["2026-12-22T19", "Ada", "offline", "Bring a coat"]), (first.how, [None, "nobody", "online", ""])):
            with FORGE.design_look.shown(browser, f"{address}/index.html", PHONE, how) as page:
                assert page.evaluate(read)[1:] == expected[1:] and expected[0] in (None, page.evaluate(read)[0])
    assert (first.label, state.label) == ("home", "home (evening visit)")


def test_a_plan_makes_the_server_slow_broken_or_empty_and_misses_no_state(browser, tmp_path):
    (tmp_path / "orders.html").write_text(SOUND.replace("</main>", """<p id=out>Loading orders</p></main><script>
      fetch('/api/orders').then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).then(all => { out.textContent = all.length ? all.join(', ') : 'No orders yet'; })
        .catch(error => { out.textContent = 'Could not load orders: ' + error.message; });</script>"""), encoding="utf-8")
    plan = tmp_path / "design.json"
    states = {"empty": {"json": []}, "loading": "never", "error": 503, "long list": {"json": ["Ada", "Grace"]}}
    plan.write_text(json.dumps({"version": 1, "screens": {"orders": {"open": "orders.html", "states": {
        name: {"network": {"*/api/orders": answer}} for name, answer in states.items()}}}}), encoding="utf-8")
    loaded = FORGE.design_plan.load(str(plan))
    with FORGE.design._site(loaded.root) as address:
        said = {}
        for state in loaded.states[1:]:
            with FORGE.design_look.shown(browser, f"{address}/orders.html", PHONE, state.how) as page:
                said[state.name] = page.evaluate("() => out.textContent")
    assert loaded.missing == [] and said == {"empty": "No orders yet", "loading": "Loading orders",
                                             "error": "Could not load orders: 503", "long list": "Ada, Grace"}


PIXELS = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAMAAAACCAIAAAASFvFNAAAADElEQVR4nGNgQAYAAA4AAamRc7EAAAAASUVORK5CYII=")  # Three wide, two high.
TALE = """<!doctype html><html lang=en><head><meta charset=utf-8><title>t</title><style>body{margin:0;font:24px/1.4 Arial}
.night{height:400vh}.stage{position:sticky;top:0;height:100vh;background:#111}.stage p{position:absolute;left:40px;top:200px;margin:0;opacity:0}</style></head>
<body><h1>One night</h1><section class=night><div class=stage><p id=one style="color:#fff">The anchor drags</p><p id=two style="color:#333">Nobody has noticed</p></div></section>
<div style="height:2200px;background:#eee"></div><p>The end of it</p>
<script>const night = document.querySelector('.night');
addEventListener('scroll', () => { const p = -night.getBoundingClientRect().top / (night.offsetHeight - innerHeight); one.style.opacity = p < .5 ? 1 : 0; two.style.opacity = p < .5 ? 0 : 1; }); one.style.opacity = 1</script></body></html>"""


def faults(browser, path, how=None, size=LAPTOP):
    """What reading a page stop by stop finds."""
    found = FORGE.design_check.Findings()
    with FORGE.design_look.shown(browser, path.as_uri(), size, how or {}, settle=False) as page:
        FORGE.design_check._read(page, FORGE.design_check.probe(), size, found, True)
    return found.rows()


def read(*page, **options):
    return {(row["rule"], row["at"]) for row in faults(*page, **options)}


def test_a_stage_is_read_at_each_stop_of_the_scroll(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text(TALE, encoding="utf-8")
    assert read(browser, path) == {("low-contrast", "#two"), ("blank-screen", "page")}


def test_steps_that_share_a_moment_are_found(browser, tmp_path):
    path = tmp_path / "page.html"
    late = TALE.replace("color:#333", "color:#fff").replace("two.style.opacity = p < .5 ? 0 : 1;", "two.style.opacity = p < .3 ? 0 : 1;")
    path.write_text(late, encoding="utf-8")
    assert ("text-overlap", "#two") in read(browser, path)
    path.write_text(late.replace("p < .3", "p < .5"), encoding="utf-8")
    assert read(browser, path) == {("blank-screen", "page")}
    # A headline that rises out of a tight mask for two seconds, and does not notice that its reader has left.
    rises = "@keyframes rise{from{transform:translateY(110%)}}#one{overflow:hidden;font-size:60px;line-height:1}#one span{display:block;animation:rise .5s}"
    path.write_text(late.replace("p < .3", "p < .1").replace("</style>", rises + "</style>").replace("The anchor drags", "<span>The anchor drags</span>")
                    .replace("one.style.opacity = p < .5 ? 1 : 0;", "one.style.opacity = p < .1 || performance.now() < 2500 ? 1 : 0;"), encoding="utf-8")
    found = FORGE.design_check.Findings()
    FORGE.design_check._motion(browser, path.as_uri(), {}, found)
    assert "text-overlap" in {row["rule"] for row in found.rows()}


@pytest.mark.parametrize("scroller", ["window", "main"])
def test_a_collision_that_vanishes_is_met_by_whoever_does_not_wait(browser, tmp_path, monkeypatch, scroller):
    path, calls = tmp_path / "page.html", []
    path.write_text(f"""<!doctype html><html lang=en><meta name=viewport content="width=device-width"><title>t</title><style>body{{margin:0}}h1,h2{{position:fixed;top:60px;left:0;margin:0}}
      h2{{top:200px}}header{{position:sticky;top:0;padding:12px;background:#fff}}p{{padding:0 0 60px 50%}}{'body{height:100vh;overflow:hidden}main{height:100vh;overflow:auto}' if scroller == 'main' else ''}</style>
      <main><header>Harbour ferry</header><h1>Fares</h1><h2>Times</h2>{'<p>Returns cost six pounds</p>' * 40}</main><script>let late; const reader = {'document.querySelector("main")' if scroller == 'main' else 'window'};
      reader.addEventListener("scroll", () => {{ const two = document.querySelector("h2"); two.style.top = "60px"; clearTimeout(late); late = setTimeout(() => {{ two.style.top = ""; }}, 250); }})</script>""", encoding="utf-8")
    call = FORGE.browser.Page.call
    monkeypatch.setattr(FORGE.browser.Page, "call", lambda page, method, *rest: calls.append((method, *rest)) or call(page, method, *rest))
    met = [(width, page.evaluate(FORGE.design_look.PLACE) > 0, {row["note"] for row in page.evaluate(FORGE.design_check.probe(), "clashes")["findings"]})
           for page, width in FORGE.design_look.hurried(browser, path.as_uri(), {})]
    assert [width for width, *_ in met] == [1440, *[390] * 4, 844, 844] and [down for _, down, _ in met[1:5]] == [True, True, True, False]
    notes = set().union(*(found for *_, found in met[1:]))
    assert len(notes) == 1 and "Fares" in str(notes) and "Times" in str(notes), met  # And no word that passes under the bar.
    assert any(found for width, _, found in met if width == 390)
    slow, opened = calls.index(("Emulation.setCPUThrottlingRate", {"rate": 4})), [i for i, (method, *_) in enumerate(calls) if method == "Page.navigate"]
    assert opened[0] < slow < opened[1] and "Network.emulateNetworkConditions" in [method for method, *_ in calls[slow:opened[1]]]
    assert ("text-overlap", "h2") not in read(browser, path)


def test_nobody_hurries_over_a_page_that_shows_nothing_yet(browser, tmp_path, monkeypatch):
    """Its second style sheet keeps the browser from drawing, and until then the script finds one line on the other."""
    sheets = {"/one.css": b"h1,h2{position:absolute;top:0}", "/two.css": b"h2{top:200px}"}

    class Late(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/two.css":
                time.sleep(2)
            self.send_response(200)
            self.send_header("Content-Type", "text/css" if self.path in sheets else "text/html")
            self.end_headers()
            self.wfile.write(sheets.get(self.path, b"<!doctype html><link rel=stylesheet href=/one.css><link rel=stylesheet href=/two.css><title>t</title><h1>Fares</h1><h2>Times</h2>"))

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Late) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        met = [(width, page.evaluate(FORGE.design_check.probe(), "clashes")["findings"])
               for page, width in FORGE.design_look.hurried(browser, f"http://127.0.0.1:{server.server_port}/", {})]
        server.shutdown()
    assert {width for width, _ in met} == {1440, 390, 844} and not any(found for _, found in met), met
    monkeypatch.setattr(FORGE.design_look, "LONG", 1)
    for wide, said in (("", ("a laptop shows nothing for 1 s", [1440])), ("@media(min-width:600px){div::before{content:'Fares'}}", ("a slow phone shows nothing for 1 s", [390]))):
        (tmp_path / "page.html").write_text(f"<!doctype html><meta name=viewport content='width=device-width'><title>t</title><style>{wide}</style><div></div>", encoding="utf-8")
        found = FORGE.design_check.Findings()
        FORGE.design_check._motion(browser, (tmp_path / "page.html").as_uri(), {}, found)
        assert [(row["rule"], row["note"], row["widths"]) for row in found.rows()] == [("heavy-start", *said)]


def test_a_scene_is_read_on_a_small_laptop_too(pair, tmp_path, monkeypatch):
    """Its list has room on a tall screen, and runs over the headline on a low one."""
    page = tmp_path / "page.html"
    page.write_text(SOUND.replace("<main>", """<section style="height:300vh"><div style="position:sticky;top:0;height:100vh;overflow:hidden"><p style="position:absolute;top:20px;left:30px;height:560px;display:flex;align-items:end">
      <span>The last line of a long list</span></p><h2 style="position:absolute;bottom:60px;left:30px;margin:0">Everything on one page</h2></div></section><main>"""), encoding="utf-8")
    opened, visited, call = set(), set(), FORGE.browser.Browser.call

    def count(own, method, params=None, session=None, *rest):
        answer = call(own, method, params, session, *rest)
        if method == "Target.attachToTarget":
            opened.add(answer["sessionId"])
        if method == "Page.navigate":
            visited.add(session)
        return answer

    monkeypatch.setattr(FORGE.browser.Browser, "call", count)
    rows = [row for row in FORGE.design_check.measure(pair, [(page.as_uri(), {}, True)])[0]["findings"] if row["rule"] == "text-overlap"]
    assert rows and {1280} <= set(rows[0]["widths"]) and not {390, 820, 1440} & set(rows[0]["widths"]), rows
    assert len(opened) > 15 and len(opened - visited) <= 2, "Each browser needs one window to work on pictures in. More of them cost more than the work."


def test_words_under_a_card_that_lets_the_pointer_through_are_not_judged(browser, tmp_path):
    card = '<div style="position:relative;width:400px;height:200px;background:#fff"><p style="margin:0;padding:80px 20px;color:#ddd">Words that were read before</p><div style="position:absolute;inset:0;pointer-events:none;{}"></div></div>'
    for look, judged in (("background:#12303a", 0), ("background:rgb(0 0 0/.1)", 1), ("background:url(data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==)", 1)):
        (tmp_path / "page.html").write_text(f"<!doctype html><html lang=en><title>t</title><body>{card.format(look)}", encoding="utf-8")
        with FORGE.design_look.shown(browser, (tmp_path / "page.html").as_uri(), LAPTOP, {}) as page:
            assert len(page.evaluate(FORGE.design_check.probe(), "texts")) == judged, look


def test_what_only_looks_like_overlap_passes(browser, tmp_path, probe):
    path = tmp_path / "page.html"
    head = "<!doctype html><html lang=en><title>t</title><style>body{margin:0;font:20px/1.5 Arial;background:#fff}p{margin:20px}"
    path.write_text(head + """#chat{position:fixed;right:12px;bottom:12px;padding:12px 18px;border-radius:99px;background:#123;color:#fff}</style>
      <p>""" + "Boats cross to the island every forty minutes from April to October. " * 30 + "</p><a id=chat href='#x'>Chat with us</a><p id=x>End</p>", encoding="utf-8")
    assert "text-overlap" not in {rule for rule, _ in read(browser, path, size=PHONE)}
    turning = '<h1 style="position:relative;height:60px">Ferries <span style="position:absolute;left:200px;opacity:.5">daily</span><span style="position:absolute;left:200px;opacity:.5">hourly</span></h1>'
    assert "text-overlap" not in probe(turning) and "text-overlap" in probe(turning.replace("opacity:.5", "opacity:1"))


def test_what_a_reveal_brings_in_later_is_laid_out_well_too(probe):
    label = '<div style="{}"><div style="width:120px;overflow:hidden;white-space:nowrap">A label that is far too long</div></div>'
    assert "loses" in " ".join(probe(label.format("opacity:0;transform:translateY(24px)")).get("cut-off", []))
    for hidden in ("opacity:0;pointer-events:none", "opacity:0;transform:translateX(-80px)", "visibility:hidden"):
        assert "cut-off" not in probe(label.format(hidden)), hidden


def test_the_first_screen_is_judged_once_it_has_arrived(browser, tmp_path):
    path = tmp_path / "page.html"
    head = "<!doctype html><html lang=en><title>t</title><style>body{margin:0;font:20px/1.5 Arial}"
    path.write_text(head + "#pale{color:#ccc;opacity:0}</style><h1>Harbour ferry</h1><p id=pale>Boats cross every forty minutes</p><script>setTimeout(() => { pale.style.opacity = 1; }, 1100)</script>", encoding="utf-8")
    assert read(browser, path) == {("low-contrast", "#pale")}
    path.write_text(head + "body{opacity:0}</style><h1>Harbour ferry</h1><script>setTimeout(() => { document.body.style.opacity = 1; }, 1000)</script>", encoding="utf-8")
    assert read(browser, path) == set()


def test_a_script_that_holds_the_page_back_ends_nothing(tmp_path, run_here):
    class Slow(BaseHTTPRequestHandler):
        def do_GET(self):
            script = self.path.endswith(".js")
            if script:
                time.sleep(1.6)
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript" if script else "text/html")
            self.end_headers()
            self.wfile.write(b"" if script else SOUND.replace("</head>", "<script src=/slow.js></script></head>").encode())

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Slow) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        done = run_here("design", "check", f"http://127.0.0.1:{server.server_port}/")
        server.shutdown()
    assert done.returncode == 0, done.stdout + done.stderr


def test_words_are_judged_where_a_reader_has_them(browser, tmp_path):
    path = tmp_path / "page.html"
    head = "<!doctype html><html lang=en><title>t</title><style>body{margin:0;font:20px/1.5 Arial}"
    # Lit as they are read; hidden again once they leave; and an app that scrolls a box of its own.
    path.write_text(head + """p{margin:700px 40px}.w{color:#ddd}.w.lit{color:#111}</style><p>Start</p><p class=w>These words light up near the middle</p><p class=w>And so do these</p><p>End</p>
      <script>addEventListener('scroll', () => document.querySelectorAll('.w').forEach(p => p.classList.toggle('lit', p.getBoundingClientRect().top < innerHeight * .4)))</script>""", encoding="utf-8")
    assert read(browser, path) == set()
    # A ground that stays while the words pass over it, dark above and pale below, and a clear bar they pass under.
    path.write_text(head + """body{background:linear-gradient(#111 30%,#fafafa 30%) fixed}p{margin:700px 40px}header{position:fixed;inset:0 0 auto;padding:20px;color:#fff}</style>
      <header>Menu</header><p>These words pass</p><p>And these</p><p>The end</p>""", encoding="utf-8")
    assert read(browser, path) == set()
    path.write_text(head + """html,body{height:100%}body{overflow-x:hidden}#app{height:100vh;overflow:auto}p{margin:0;padding:500px 40px}</style><main id=app><p>Dark words</p><p id=pale style="color:#ddd">Pale words</p><p>More</p></main>""", encoding="utf-8")
    assert read(browser, path) == {("low-contrast", "#pale")}
    path.write_text(head + """header{position:fixed;inset:0 0 auto;padding:20px;color:#fff}section{height:900px;background:#111}section+section{background:#fafafa}</style>
      <header id=bar>Menu</header><section></section><section><p style="padding:300px 40px">Words</p></section><section><p style="padding:300px 40px">Words</p></section>""", encoding="utf-8")
    assert ("low-contrast", "#bar") in read(browser, path)


def test_words_that_stay_must_stay_readable(browser, tmp_path):
    path = tmp_path / "page.html"
    tale = TALE.replace("one.style.opacity = p < .5 ? 1 : 0; two.style.opacity = p < .5 ? 0 : 1;", "document.querySelector('.stage').style.background = p < .5 ? '#111' : '#eee';")
    path.write_text(tale, encoding="utf-8")
    assert ("low-contrast", "#one") in read(browser, path)


def test_an_empty_screen_is_seen_under_a_bar_that_stays(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text(SOUND.replace("<main>", """<header style="position:sticky;top:0;padding:16px;background:#0b4a5c;color:#fff">Harbour ferry</header><main>""").replace("</main>", """</main><section style="opacity:0;height:1500px"><h2>Words whose moment never comes</h2></section>"""), encoding="utf-8")
    assert [(row["rule"], row["at"]) for row in faults(browser, path)] == [("blank-screen", "page")]
    path.write_text("""<!doctype html><html lang=en><title>t</title><meta name=viewport content="width=device-width"><style>body{margin:0;font:16px Arial}</style><div style="position:fixed;inset:0;background:#fff"><h1 style="margin:200px 40px 0;font-size:20px">No patients on this ward yet.</h1></div>""", encoding="utf-8")
    assert read(browser, path) == set()


def test_each_error_of_a_page_is_told_and_what_a_state_provokes_is_not(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text(SOUND.replace("</main>", """<p id=out></p></main><script>setTimeout(() => one()); setTimeout(() => two());</script>
      <script>fetch('http://shop.test/api/orders?page[size]=20', {credentials: 'include'}).then(got => got.ok ? got.json() : Promise.reject(got.status)).then(all => { out.textContent = `${all.length} orders`; }).catch(error => { console.error('orders', error); out.textContent = 'No orders today'; });</script>"""), encoding="utf-8")

    def study(how, address=path.as_uri()):
        found = FORGE.design_check.Findings()
        passes = FORGE.design_check._passes(address, how, True, None)[0]
        next(work for work in passes if getattr(work, "func", work).__name__ == "study" and work.args[0] is LAPTOP)(browser, found)
        return sorted(row["note"].split(" at ")[0] for row in found.rows() if row["rule"] == "script-error")

    own = ["Uncaught: ReferenceError: one is not defined", "Uncaught: ReferenceError: two is not defined"]
    said = tmp_path / "said.html"  # In its own words, and from another address that has to be asked first whether it may be asked.
    said.write_text(path.read_text(encoding="utf-8").replace("{credentials: 'include'}", "{headers: {Authorization: 'x'}}").replace("Promise.reject(got.status)", "Promise.reject(new Error('Could not load'))"), encoding="utf-8")
    assert study({"network": {"*/api/orders?page[size]=20": 500}}, said.as_uri()) == own
    said.write_text(said.read_text(encoding="utf-8").replace("console.error('orders', error)", "console.error(error)"), encoding="utf-8")
    assert study({"network": {"*/api/orders?page[size]=20": 500}}, said.as_uri()) == own  # An app may log the error it caught,
    said.write_text(said.read_text(encoding="utf-8").replace("Promise.reject(new Error('Could not load'))", "got.json().then(all => all.items.map(String))"), encoding="utf-8")
    assert study({"network": {"*/api/orders?page[size]=20": 500}}, said.as_uri())[0].startswith("Console: TypeError")  # but not trip over the answer.
    assert study({"network": {"*/api/orders?page[size]=20": 500}}) == own
    mixed = tmp_path / "mixed.html"
    mixed.write_text(path.read_text(encoding="utf-8").replace("<script>fetch(", "<script>console.error('chart clipped beyond 500 px'); fetch("), encoding="utf-8")
    assert study({"network": {"*/api/orders?page[size]=20": 500}}, mixed.as_uri()) == ["Console: chart clipped beyond 500 px", *own]
    later = tmp_path / "later.html"
    later.write_text(SOUND + "<script>fetch('http://shop.test/api/orders').then(() => console.error('chart failed to render'))</script>", encoding="utf-8")
    assert study({"network": {"*/api/orders": 500}}, later.as_uri()) == ["Console: chart failed to render"]
    unrelated = tmp_path / "unrelated.html"
    unrelated.write_text(SOUND + "<script>console.error('render failed')</script>", encoding="utf-8")
    assert study({"network": {"*/api/orders": 500}}, unrelated.as_uri()) == ["Console: render failed"]
    (tmp_path / "far.html").write_text(SOUND.replace("</main>", "</main><script>addEventListener('offline', () => fetch('/x').catch(error => console.error('orders', error)))</script>"), encoding="utf-8")
    with FORGE.design._site(tmp_path) as root:
        assert study({"offline": True}, f"{root}/far.html") == []
    assert len(study({})) > 2
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {"network": {"*/api/orders?page[size]=20": {"json": [1, 2]}}}) as page:
        assert page.evaluate("() => out.textContent") == "2 orders"  # Another address, asked with the visitor's cookies.


def test_a_page_that_grows_or_scrolls_its_body_is_read_to_the_end(browser, tmp_path):
    path = tmp_path / "page.html"
    head, pale = "<!doctype html><html lang=en><title>t</title><style>body{margin:0;font:20px/1.5 Arial}", '<div style="height:2600px">Words</div><p id=pale style="color:#ddd">Pale words</p>'
    path.write_text(f"{head}html,body{{height:100%;overflow-x:hidden}}</style>{pale}", encoding="utf-8")
    assert ("low-contrast", "#pale") in read(browser, path)
    path.write_text(f"""{head}</style><div style="height:1200px">Words</div><div id=late></div><script>addEventListener('scroll', () => {{ if (!late.firstChild) late.innerHTML = `{pale}`; }})</script>""", encoding="utf-8")
    assert ("low-contrast", "#pale") in read(browser, path)


def test_a_state_starts_where_its_address_points(browser, pair, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0;font:20px/1.5 Arial}</style><h1>Top</h1><div style="height:2000px"></div>
      <section id=ask><button id=no onclick="this.textContent = 'Kept'">No</button></section><div style="height:1500px"></div>
      <script>addEventListener('scroll', () => { document.querySelector('#no').hidden = scrollY < 1500; }); document.querySelector('#no').hidden = scrollY < 1500</script>""", encoding="utf-8")
    with FORGE.design_look.shown(browser, f"{path.as_uri()}#ask", LAPTOP, {"do": [{"click": "text=No"}]}) as page:
        assert page.evaluate("() => document.querySelector('#no').textContent") == "Kept"
        assert next(FORGE.design_look.walk(page, LAPTOP)) == 0 and page.evaluate("() => scrollY") == 0
    there, top = (FORGE.design_look.look(pair, f"{path.as_uri()}{place}", tmp_path / "out", [LAPTOP], {}, arrives=False) for place in ("#ask", ""))
    stops = [int(done["pictures"][-1]["shows"].split()[0]) for done in (there, top)]
    assert stops[0] == stops[1] + 1 and there["first"].data != top["first"].data  # The place itself comes first, then the walk from the top.


def test_faults_inside_a_box_that_scrolls_are_seen(probe):
    app = '<main style="height:100vh;overflow:auto"><div style="width:120px;overflow:hidden;white-space:nowrap">A label that is far too long</div><div style="height:2000px"></div></main>'
    assert "loses" in " ".join(probe(app).get("cut-off", [])) and "cut-off" not in probe(app.replace("overflow:hidden", "overflow:auto"))
    tabs = '<div style="width:300px;background:#222;color:#fff"><div style="display:flex;overflow-x:auto;white-space:nowrap"><span>Postgres and MySQL</span><span>Payments</span><span>Kubernetes</span></div></div>'
    assert "escapes-box" not in probe(tabs) and "escapes-box" in probe(tabs.replace("overflow-x:auto", ""))


def test_right_choices_in_other_languages_and_on_other_systems_pass(probe):
    assert "broken-word" not in probe('<h1 lang=ko style="width:200px;font-size:60px">다음 배는 오후에 떠납니다</h1>')  # Korean breaks between any two syllables.
    assert "broken-word" not in probe('<h1 style="width:300px;font-size:60px" lang=ja>海底ケーブルの音を聞いて錨より先に知らせます</h1>')
    turned = f'<img alt=x width=300 height=200 style="rotate:4deg" src="data:image/png;base64,{base64.b64encode(PIXELS).decode()}">'
    assert "stretched-image" not in probe(turned, "structure") and "stretched-image" in probe(turned.replace("height=200", "height=280"), "structure")
    assert "fallback-font" not in probe('<p style="font-family:Segoe UI,Helvetica Neue,Arial">Fares</p>', "system")


def test_a_strict_page_is_not_blamed_for_what_the_check_adds(browser, tmp_path):
    (tmp_path / "site.css").write_text("body{margin:0;font:20px/1.5 Arial}#pale{color:#ccc}", encoding="utf-8")
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><head><meta charset=utf-8><title>t</title><meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self'">
      <link rel=stylesheet href=site.css></head><body><p>Dark words</p><p id=pale>Pale words</p></body></html>""", encoding="utf-8")
    found = FORGE.design_check.Findings()
    with FORGE.design._site(tmp_path) as address, FORGE.design_look.shown(browser, f"{address}/index.html", LAPTOP, {}) as page:
        FORGE.design_check._read(page, FORGE.design_check.probe(), LAPTOP, found, True)
        assert page.problems() == []
    assert {(row["rule"], row["at"]) for row in found.rows()} == {("low-contrast", "#pale")}


def test_the_local_server_hands_out_the_site_and_nothing_else(tmp_path):
    site = tmp_path / "site"
    (site / "img").mkdir(parents=True)
    for name in ("index.html", ".env", "img/a.txt"):
        (site / name).write_text("x", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    links = []
    try:
        (site / "out").symlink_to(tmp_path, target_is_directory=True)
        (site / "shown").symlink_to(site / ".env")
        (site / "sly").mkdir()
        (site / "sly/index.html").symlink_to(tmp_path / "secret.txt")
        links = ["/out/secret.txt", "/out/", "/shown", "/sly/", "/sly/index.html"]
    except OSError:  # Windows lets only some users make links.
        pass
    with FORGE.design._site(site) as address:
        assert urlopen(f"{address}/").read() == urlopen(f"{address}/img/a.txt").read() == b"x"
        for path in ("/.env", "/img/", "/../secret.txt", "/missing", *links):
            with pytest.raises(HTTPError, match="404"):
                urlopen(address + path)


def test_the_local_server_gives_parts_of_a_film_and_answers_only_by_its_own_name(tmp_path, capfd, monkeypatch):
    reads = []
    ordinary = Path.open

    def track(path, *args, **kwargs):
        stream = ordinary(path, *args, **kwargs)
        if path.name == "film.mp4" and stream.mode == "rb":
            read = stream.read

            def measured(size=-1):
                reads.append(size)
                return read(size)

            stream.read = measured
        return stream

    monkeypatch.setattr(Path, "open", track)
    (tmp_path / "film.mp4").write_bytes(bytes(range(256)) * 8000)
    with FORGE.design._site(tmp_path) as root:
        port = int(root.rpartition(":")[2])

        def ask(extra="", host=None, most=None, method="GET"):
            with socket.create_connection(("127.0.0.1", port)) as line:
                line.sendall(f"{method} /film.mp4 HTTP/1.1\r\nHost: {host or f'127.0.0.1:{port}'}\r\n{extra}\r\n".encode())
                got = b""
                while (most is None or len(got) < most) and (chunk := line.recv(1 << 16)):
                    got += chunk
            head, _, body = got.partition(b"\r\n\r\n")
            return head.split(b"\r\n")[0].split()[1].decode(), head.decode(), body

        status, _, body = ask("Range: bytes=0-\r\n", method="HEAD")
        assert status == "206" and not body and not reads
        assert len(ask("Range: bytes=0-\r\n")[2]) == 2048000
        assert reads and all(0 < size <= 128 * 1024 for size in reads)
        assert ask("Range: bytes=20-10\r\n")[0] == "200"
        status, head, body = ask("Range: bytes=10-19\r\n")
        assert status == "206" and "Content-Range: bytes 10-19/2048000" in head and body == bytes(range(10, 20))
        assert len(ask("Range: bytes=2047990-\r\n")[2]) == 10 and ask("Range: bytes=9999999-\r\n")[0] == "200" and len(ask()[2]) == 2048000
        assert [ask(host=host)[0] for host in ("evil.test", f"evil.test:{port}", f"localhost:{port}")] == ["404", "404", "200"]  # A name of somebody else's that leads here.
        ask(most=1000)  # Hung up in the middle, as a browser does that goes to another page.
        time.sleep(0.4)
    assert "Traceback" not in capfd.readouterr().err


def test_a_page_that_changes_under_a_look_is_told(tmp_path, capsys):
    page = tmp_path / "index.html"
    page.write_text("before", encoding="utf-8")
    with FORGE.design._site(tmp_path) as address:
        assert urlopen(f"{address}/index.html").read() == urlopen(f"{address}/index.html").read() == b"before"
    assert capsys.readouterr().err == ""
    with FORGE.design._site(tmp_path) as address:
        urlopen(f"{address}/").read()
        page.write_text("and after", encoding="utf-8")
        assert urlopen(f"{address}/index.html").read() == b"and after"
    assert "Changed while this ran" in (said := capsys.readouterr().err) and "index.html. Run it again" in said


def test_the_local_server_turns_nobody_away(tmp_path):
    (tmp_path / "a.txt").write_text("here", encoding="utf-8")
    with FORGE.design._site(tmp_path) as root:
        port, callers = int(root.rsplit(":", 1)[1]), []
        for _ in range(100):  # All of them knock before the first is served.
            caller = socket.socket()
            caller.setblocking(False)
            caller.connect_ex(("127.0.0.1", port))
            callers.append(caller)
        answers = []
        for caller in callers:
            caller.settimeout(10)
            for _ in range(100):  # The knock of a non-blocking caller may take a moment to be heard.
                try:
                    caller.sendall(b"GET /a.txt HTTP/1.0\r\n\r\n")
                    break
                except OSError:
                    time.sleep(0.02)
            answers.append(caller.recv(4096).split(b" ")[1])
            caller.close()
    assert answers == [b"200"] * 100


def test_a_state_that_answers_with_an_error_is_no_script_error(browser, tmp_path):
    (tmp_path / "orders.html").write_text(SOUND.replace("</main>", """<p id=out>Loading</p></main><script>
      fetch('/api/orders').then(r => { out.textContent = r.ok ? 'Orders' : 'Could not load orders. Try again in a minute.'; });</script>"""), encoding="utf-8")
    with FORGE.design._site(tmp_path) as address:
        began = time.monotonic()  # The page never reads the body of the answer, which leaves the request open for good.
        for how, expected in (({"network": {"*/api/orders": 503}}, []), ({}, ["404"])):
            with FORGE.design_look.shown(browser, f"{address}/orders.html", PHONE, how) as page:
                assert [text for text in page.problems() if "404" in text or "503" in text] == [] if not expected else "404" in " ".join(page.problems())
        assert time.monotonic() - began < 20


def test_a_request_that_never_ends_does_not_hold_the_check_up(browser, tmp_path):
    (tmp_path / "orders.html").write_text(SOUND.replace("</main>", "</main><script>fetch('/api/orders')</script>"), encoding="utf-8")
    with FORGE.design._site(tmp_path) as address:
        began = time.monotonic()
        with FORGE.design_look.shown(browser, f"{address}/orders.html", PHONE, {"network": {"*/api/orders": "never"}}):
            assert time.monotonic() - began < 15
        # A worker tells the end of its script to nobody but itself.
        (tmp_path / "worker.js").write_text("onmessage = () => {}", encoding="utf-8")
        (tmp_path / "orders.html").write_text(SOUND.replace("</main>", "</main><script>new Worker('worker.js'); new SharedWorker('worker.js')</script>"), encoding="utf-8")
        began = time.monotonic()
        with FORGE.design_look.shown(browser, f"{address}/orders.html", PHONE, {}):
            assert time.monotonic() - began < 15


def test_steps_press_keys_that_submit_and_scroll_that_stays(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text(SOUND.replace("</main>", """<form onsubmit="event.preventDefault(); out.textContent += ' sent'"><input id=q aria-label=Search></form><button id=b onclick="out.textContent += ' pressed'">Go</button>
      <p id=out></p><div style="height:3000px"></div><p id=end>End</p></main>"""), encoding="utf-8")
    how = {"do": [{"type": ["#q", "boats"]}, {"press": "Enter"}, {"press": "Tab"}, {"press": "Space"}, {"scroll": "#end"}]}
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, how) as page:
        assert page.evaluate("() => [q.value, out.textContent.trim(), scrollY > 1000]") == ["boats", "sent pressed", True]


def test_words_are_found_past_lists_with_a_role_and_dialogs_that_are_shut(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>none</title><main role=main><ul role=list><li onclick="document.title = 'Maren'">Maren Holt</li><li onclick="document.title = 'Zoe'">Zoe Alt</li></ul><button onclick="document.title = 'opened'">Invite</button><input type=file hidden id=csv><label for=csv id=zone>Drop it</label>
      <div role=dialog aria-modal=true style="opacity:0;position:fixed;inset:0;pointer-events:none"><h2>Invite</h2></div></main>""", encoding="utf-8")
    for target, title in (("text=Zoe Alt", "Zoe"), ("text=Invite", "opened")):
        with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {"do": [{"click": target}]}) as page:
            assert page.evaluate("() => document.title") == title
    with pytest.raises(FORGE.design_plan.LostStep, match="name the field itself"), FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {"do": [{"file": ["#zone", str(path)]}]}):
        pass


def test_steps_fill_any_field_wait_where_they_are_and_live_at_the_plans_hour(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><input id=day type=date><input id=code value=ab><div id=note contenteditable>Old words</div><p style="height:3000px"></p><p id=end>The end</p>
      <button onclick="fetch('data:,x').then(() => new Promise(done => setTimeout(done, 100))).then(() => fetch('data:application/json,[1]')).then(got => got.json()).then(all => out.textContent = all.length)">Load</button><p id=out>Loading</p>
      <script>window.told = []; day.oninput = () => told.push('input'); day.onchange = () => told.push('change'); window.hours = [Date().slice(16, 21), new Date().getHours(), new Date(0).getTime(), Date.UTC(1970, 0), new Date() instanceof Date];</script>""", encoding="utf-8")

    def reach(*steps, **how):
        with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, {**how, "do": list(steps)}, settle=False) as page:
            return page.evaluate("() => ({day: day.value, code: code.value, note: note.textContent, out: out.textContent, top: scrollY, told, hours})")

    seen = reach({"type": ["#day", "2026-12-24"]}, {"type": ["#note", "New words"]}, {"click": "#code"}, {"press": "End"} if "End" in FORGE.design_plan.KEYS else {"press": "ArrowRight"}, {"press": "."}, at="2026-12-24T09:30:00")
    assert (seen["day"], seen["note"], seen["told"], len(seen["code"])) == ("2026-12-24", "New words", ["input", "change"], 3) and "." in seen["code"]
    assert seen["hours"] == ["09:30", 9, 0, 0, True]
    assert reach({"wait": "text=The end"})["top"] == 0 < reach({"scroll": "#end"})["top"]
    assert reach({"click": "text=Load"})["out"] == "1"  # What a step asks for has arrived.
    for step, says in (({"type": ["#day", "Christmas"]}, "a date is 2026-12-24"), ({"click": 'button:has-text("Load")'}, "found nothing"), ({"file": ["a:b:c", str(path)]}, "no input of type file")):
        with pytest.raises(FORGE.design_plan.LostStep, match=says):
            reach(step)


def test_steps_reach_into_dialogs_drag_and_hold_keys(browser, tmp_path):
    path = tmp_path / "page.html"
    path.write_text("""<!doctype html><html lang=en><title>t</title><button onclick="told.textContent += 'behind '">Move it</button><p id=told></p>
      <div id=card style="width:80px;height:40px;background:#ccc">Bus</div><div id=bay style="position:absolute;left:600px;top:400px;width:120px;height:120px;background:#eee">Bay</div>
      <dialog id=ask><button onclick="told.textContent += 'inside '; ask.close()">Move it</button></dialog><script>ask.showModal();
      let held = false; card.onpointerdown = () => { held = true; }; addEventListener('pointerup', e => { if (held && e.target === bay) told.textContent += 'parked '; });
      addEventListener('keydown', e => { if (e.metaKey && e.code === 'KeyK') told.textContent += 'found '; });</script>""", encoding="utf-8")
    how = {"do": [{"click": "text=Move it"}, {"drag": ["#card", "#bay"]}, {"press": "Meta+k"}]}
    with FORGE.design_look.shown(browser, path.as_uri(), LAPTOP, how) as page:
        assert page.evaluate("() => told.textContent") == "inside parked found "


def test_a_browser_lets_go_at_once_and_takes_long_messages(browser, tmp_path):
    own = FORGE.browser.Browser()
    failed, link = [], own._socket
    page = own.page()

    def wait():
        try:
            page.evaluate("() => new Promise(() => {})", seconds=60)
        except FORGE.browser.BrowserError as exc:
            failed.append(exc)

    waiting = threading.Thread(target=wait)
    waiting.start()
    time.sleep(0.5)
    began = time.monotonic()
    own.close()
    waiting.join(20)
    assert len(failed) == 1 and time.monotonic() - began < 10
    own._socket = link
    with pytest.raises(FORGE.browser.BrowserError, match="Lost the browser"):  # Whoever still speaks to it hears so.
        own.call("Browser.getVersion")
    page = browser.page()
    try:  # A wait that has just ended leaves no short deadline for the next, long message.
        page.evaluate("() => { setInterval(() => console.log('x'), 3); }")
        browser.listen(0.2)
        assert page.evaluate("text => text.length", "x" * 6_000_000) == 6_000_000
    finally:
        page.close()


def test_a_page_nobody_serves_and_a_typeface_that_never_comes(browser, tmp_path, run_here):
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        address = f"http://127.0.0.1:{free.getsockname()[1]}/"
    done = run_here("design", "check", address)
    assert done.returncode == 126 and json.loads(done.stdout)["error_code"] == "page-unreachable"
    path = tmp_path / "page.html"
    path.write_text("<!doctype html><title>t</title><style>@font-face{font-family:Own;src:url(http://faces.test/own.woff2)}</style><p style='font:20px Own'>Words</p>", encoding="utf-8")
    page, began = browser.page(), time.monotonic()
    try:
        browser.answer({"*.woff2": "never"}, page.session)
        page.open(path.as_uri(), 3)
        assert time.monotonic() - began < 15 and page.evaluate("() => document.body.innerText") == "Words"
    finally:
        page.close()


def test_a_trouble_of_the_network_that_passes_is_waited_out(browser, tmp_path, monkeypatch):
    """Chrome drops what it loads when Docker adds a network, and a busy Windows has no room for a connection."""
    (tmp_path / "page.html").write_text("<!doctype html><title>t</title><p>Words</p>", encoding="utf-8")
    page, answers = browser.page(), ["net::ERR_NETWORK_CHANGED", "net::ERR_NO_BUFFER_SPACE"]
    call = page.call
    monkeypatch.setattr(page, "call", lambda method, *rest: {"errorText": answers.pop(0)} if method == "Page.navigate" and answers else call(method, *rest))
    try:
        page.open((tmp_path / "page.html").as_uri())
        assert not answers and page.evaluate("() => document.body.innerText") == "Words"
        answers += ["net::ERR_NETWORK_CHANGED"] * 99
        with pytest.raises(FORGE.browser.Unreachable, match="ERR_NETWORK_CHANGED"):
            page.open("http://127.0.0.1/", 1)
        assert len(answers) > 90
    finally:
        page.close()


def test_a_thing_is_dragged_by_a_finger_or_held_in_the_hand_and_a_dead_one_is_told(browser, tmp_path):
    path = tmp_path / "page.html"
    page = """<!doctype html><html lang=en><title>t</title><style>div{position:absolute;width:80px;height:80px;touch-action:none}</style><p id=told style="margin:300px 20px">Nothing</p>
      <div id=ship style="left:20px;top:20px;background:#345"></div><div id=berth style="left:220px;top:420px;background:#ddd"></div><script>let by;
      ship.onpointerdown = e => { by = e.pointerType; ship.setPointerCapture(e.pointerId); }; ship.onpointerup = () => { told.textContent = `berthed by ${by}`; by = null; };
      ship.onpointermove = e => { if (by) { ship.style.left = `${e.clientX - 40}px`; ship.style.top = `${e.clientY - 40}px`; told.textContent = `held by ${by}`; } };</script>"""
    path.write_text(page, encoding="utf-8")
    for size, action, says in ((PHONE, "drag", "berthed by touch"), (PHONE, "lift", "held by touch"), (LAPTOP, "lift", "held by mouse")):
        with FORGE.design_look.shown(browser, path.as_uri(), size, {"do": [{action: ["#ship", "#berth"]}]}) as shown:
            assert shown.evaluate("() => told.textContent") == says
    path.write_text(page.split("<script>")[0], encoding="utf-8")
    with pytest.raises(FORGE.design_plan.LostStep, match="moved nothing under a finger"), FORGE.design_look.shown(browser, path.as_uri(), PHONE, {"do": [{"drag": ["#ship", "#berth"]}]}):
        pass


def test_what_a_script_places_when_it_is_seen_is_not_called_cut_off(tmp_path, run_here):
    (tmp_path / "index.html").write_text(SOUND.replace("</main>", """</main><div style="height:3000px"></div><p id=tag style="position:absolute;left:0;top:2900px;white-space:nowrap">Four roof panels</p>
      <script>new IntersectionObserver(all => { if (all.at(-1).isIntersecting) tag.style.left = `${innerWidth - 180}px`; }).observe(tag); addEventListener('resize', () => { if (tag.getBoundingClientRect().top < innerHeight) tag.style.left = `${innerWidth - 180}px`; })</script>"""), encoding="utf-8")
    done = run_here("design", "check", str(tmp_path / "index.html"))
    # The long blank stretch is deliberate. Only the script-positioned tag is under test.
    assert "cut-off" not in {row["rule"] for row in told(done)["pages"][0]["findings"]}, done.stdout


def test_a_state_only_a_phone_has_is_read_there(tmp_path, run_here):
    (tmp_path / "index.html").write_text(SOUND.replace("</style>", "#burger{display:none}@media(max-width:600px){#burger{display:block}}</style>").replace("<main>", """<main><button id=burger onclick="menu.hidden = !menu.hidden">Menu</button><p id=menu hidden style="color:#ccc">Fares coming soon</p>"""), encoding="utf-8")
    (tmp_path / "design.json").write_text(json.dumps({"version": 1, "screens": {"home": {"open": "index.html", "never": dict.fromkeys(("empty", "loading", "error", "long"), "One page of words."), "states": {"menu open": {"do": [{"click": "#burger"}]}}}}}), encoding="utf-8")
    done = run_here("design", "check", "--plan", str(tmp_path / "design.json"), "--screen", "home (menu open)")
    [page] = told(done)["pages"]
    assert {row["rule"]: row["widths"] for row in page["findings"]} == {"low-contrast": [390], "placeholder-text": [390], "partial-state": [820, 1440]} and "#burger" in page["findings"][-1]["note"], page
    assert page["widths"] == [320, 384, 390, 448, 512, 576]
    look = run_here("design", "look", "--plan", str(tmp_path / "design.json"), "--screen", "home (menu open)", "--out", str(tmp_path / "look"))
    seen = told(look)
    assert look.returncode == 0 and any("1440 px: Step" in note for note in seen["notes"]) and any("390" in path for item in seen["pictures"] for path in item["files"]), look.stdout


def test_a_screen_no_width_can_reach_is_lost_and_not_partly_there(tmp_path, run_here):
    (tmp_path / "index.html").write_text(SOUND, encoding="utf-8")
    (tmp_path / "design.json").write_text(json.dumps({"version": 1, "screens": {"home": {"open": "index.html", "do": [{"click": "text=No such button"}], "never": dict.fromkeys(("empty", "loading", "error", "long"), "One page of words.")}}}), encoding="utf-8")
    done = run_here("design", "check", "--plan", str(tmp_path / "design.json"))
    [page] = told(done)["pages"]
    assert done.returncode == 1 and [row["rule"] for row in page["findings"]] == ["lost-state"], page


def test_a_state_that_is_lost_does_not_hide_the_others(tmp_path, run_here):
    (tmp_path / "index.html").write_text(SOUND, encoding="utf-8")
    plan = tmp_path / "design.json"
    never = {name: "It cannot." for name in ("empty", "loading", "error", "long")}
    plan.write_text(json.dumps({"version": 1, "screens": {"home": {"open": "index.html", "never": never, "states": {
        "gone": {"do": [{"click": "text=Buy a boat"}]}, "fares hidden": {"do": [{"click": "text=Show or hide fares"}]}}}}}), encoding="utf-8")
    done = run_here("design", "check", "--plan", str(plan), "--screen", "home (gone)", "--screen", "home (fares hidden)")
    pages = told(done)["pages"]
    assert done.returncode == 1 and [(page["page"], [row["rule"] for row in page["findings"]]) for page in pages] == [("home (gone)", ["lost-state"]), ("home (fares hidden)", [])]
    assert "Buy a boat" in pages[0]["findings"][0]["note"] and done.stderr.count(": done") == 2


def test_a_message_cut_by_a_deadline_arrives_whole_later():
    ours, theirs = socket.socketpair()
    client = object.__new__(FORGE.browser._Socket)
    client._socket, client._buffer, client._parts = ours, bytearray(), bytearray()
    body = json.dumps({"id": 1, "text": "x" * 900}).encode()
    frame = b"\x81\x7f" + struct.pack(">Q", len(body)) + body
    try:
        theirs.sendall(frame[:400])
        with pytest.raises(TimeoutError):
            client.receive(time.monotonic() + 0.2)
        theirs.sendall(frame[400:] + b"\x81\x02{}")
        assert client.receive(time.monotonic() + 5).encode() == body and client.receive(time.monotonic() + 5) == "{}"
    finally:
        ours.close()
        theirs.close()


def test_a_browser_uses_its_watchdog_if_the_first_stop_did_not_finish(browser, monkeypatch):
    module = FORGE.browser
    own = module.Browser(str(browser.path))
    try:
        with monkeypatch.context() as patch:
            patch.setattr(module.child_process, "_terminate", lambda process: "Process leader did not exit after termination")
            own.close()
        assert own._process.poll() is not None
        assert own._watch.process.poll() is not None
    finally:
        if own._process.poll() is None:
            module.child_process._terminate(own._process)


def test_a_browser_that_is_slow_to_go_does_not_take_the_answer_with_it(browser, monkeypatch, capsys):
    """A busy computer can take longer to let go of a program that was killed than anyone should wait."""
    def slow(timeout):
        raise subprocess.TimeoutExpired("the browser", timeout)

    with monkeypatch.context() as patch, FORGE.browser.Browser(str(browser.path)) as own:
        answer, stop = own.page().evaluate("() => 2 + 2"), own._process.wait
        patch.setattr(own._process, "poll", lambda: None)
        patch.setattr(own._process, "wait", slow)
        own.close()
    assert answer == 4 and f"its process {own._process.pid} is still there" in capsys.readouterr().err
    assert stop(timeout=60) is not None


def test_a_browser_closes_when_its_profile_cannot_be_removed(browser, monkeypatch):
    """Windows refuses this for a file that the browser deleted and still has open. The answer is known by then."""
    def refused(folder):
        raise PermissionError(13, "Access is denied", folder.name)

    with monkeypatch.context() as patch:
        patch.setattr(tempfile.TemporaryDirectory, "cleanup", refused)
        with FORGE.browser.Browser(str(browser.path)) as own:
            answer = own.page().evaluate("() => 2 + 2")
    assert answer == 4 and own._process.poll() is not None


def test_a_picture_that_does_not_come_is_asked_for_again(browser, monkeypatch):
    page, send, asked = browser.page(), browser._send, []

    def lose(method, params, session):
        """Chrome never hears of the first picture, and the second comes when the third has been asked for."""
        asked.append(method)
        return 0 if len(asked) == 1 else send(method, params, session)

    try:
        with monkeypatch.context() as patch:
            patch.setattr(browser, "_send", lose)
            patch.setattr(FORGE.browser, "LOST_SECONDS", 0.3)
            assert page.capture()[1:4] == b"PNG" and asked == ["Page.captureScreenshot"] * 2
            patch.setattr(FORGE.browser, "LOST_SECONDS", 0)
            assert page.capture()[1:4] == b"PNG" and asked == ["Page.captureScreenshot"] * 4
        assert page.evaluate("() => 2 + 2") == 4
    finally:
        page.close()


def test_a_crew_starts_a_browser_only_when_a_job_finds_none_idle(monkeypatch):
    started = []

    class Told(nullcontext):
        def __init__(self, *_):
            super().__init__(self)
            started.append(self)

    monkeypatch.setattr(FORGE.browser, "Browser", Told)
    monkeypatch.setattr(FORGE.browser.os, "cpu_count", lambda: 8)
    for jobs, together in ((1, 1), (3, 3), (12, 4)):
        started.clear()
        with FORGE.browser.crew() as share:
            for _ in range(3):
                met = threading.Barrier(together)  # So many jobs have to be at work at the same time.
                share([lambda _, met=met: met.wait(20)] * jobs)
        assert len(started) == together, jobs


def test_a_crew_shares_jobs_and_leaves_no_browser_behind(browser):
    with FORGE.browser.crew(str(browser.path), most=2) as share:
        assert share([lambda own, number=number: (number, own.page().evaluate("() => 2 + 2")) for number in range(5)]) == [(number, 4) for number in range(5)]
        used = share([lambda own: own._process] * 6)
        with pytest.raises(ZeroDivisionError):
            share([lambda own: 1 / 0, lambda own: own.listen(0.1)])
    assert all(process.poll() is not None for process in used)


@pytest.mark.skipif(os.name != "posix", reason="a process is asked after by signal")
def test_no_browser_outlives_a_helper_that_is_killed(browser):
    code = ("import sys, time; sys.path.insert(0, 'tests'); from forge_test_helpers import load_zagrosi_module as load\n"
            "with load().browser.Browser() as b: print(b._process.pid, b._profile.name, flush=True); time.sleep(60)")
    helper = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, cwd=ROOT)
    pid, profile = helper.stdout.readline().split()
    helper.kill()
    helper.wait()
    for _ in range(100):
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        os.killpg(int(pid), signal.SIGKILL)
        pytest.fail("the browser still runs")
    assert not Path(profile).exists() or not any(Path(profile).iterdir()) or time.sleep(1) or not Path(profile).exists()


def test_a_reader_stops_more_often_where_a_scene_plays():
    stops = FORGE.design_look.stops(9000, 900, [[1000, 2700]])
    inside = [top for top in stops if 1000 <= top < 3700]
    assert stops[0] == 0 and stops[-1] == 8100 and inside[0] == 1000 and all(b - a <= 450 for a, b in zip(inside, inside[1:]))
    assert FORGE.design_look.stops(700, 900, []) == [0] and len(FORGE.design_look.stops(900_000, 900, [])) == FORGE.design_look.MOST


def test_a_look_shows_the_page_loading_and_every_stop(browser, tmp_path, run_here):
    saved = tmp_path / "shots" / "first-2026.png"
    saved.parent.mkdir()
    saved.write_bytes(b"existing image")
    (tmp_path / "page.html").write_text(TALE, encoding="utf-8")
    done = run_here("design", "look", str(tmp_path / "page.html"), "--width", "390", "--out", str(tmp_path / "shots"))
    result = told(done)
    named = [Path(name).name for item in result["pictures"] for name in item["files"]]
    assert result["success"] and [Path(item["files"][0]).name for item in result["pictures"]] == ["film-1.png", "first.png", "squint.png", "odd.png", "390-1.png"]
    assert any("scenes that hold still play for 3 screens of the scroll, too few to tell a story" in note and "never covers more than" in note for note in result["notes"]), result["notes"]
    assert saved.read_bytes() == b"existing image"
    assert {path.name for path in (tmp_path / "shots").iterdir()} == {*named, saved.name}


def test_a_look_goes_to_any_place_between_the_stops(browser, tmp_path, run_here):
    (tmp_path / "page.html").write_text('<!doctype html><html lang=en><title>t</title><body style="margin:0"><div style="height:1200px;background:#c02010"></div><div style="height:1200px;background:#1020c0"></div>', encoding="utf-8")
    done = run_raw("design", "look", str(tmp_path / "page.html"), "--width", "1440", "--at", "0.1", "--at", "1500", "--out", str(tmp_path / "look"), timeout=120)
    result = json.loads(done.stdout)
    assert result["success"] and [Path(name).name for item in result["pictures"] for name in item["files"]] == ["at-1440.png"] and list(result["ask"]) == ["sheets"], done.stdout
    red, blue = dots(browser, (tmp_path / "look/at-1440.png").read_bytes(), [700, 300], [700, 1300])
    assert red[0] > 120 > 60 > red[2] and blue[2] > 120 > 60 > blue[0]
    path = tmp_path / "long.html"
    path.write_text('<!doctype html><html lang=en><title>t</title><h1>Boats</h1><div style="height:4000px"></div>', encoding="utf-8")
    notes = told(run_here("design", "look", str(path), "--width", "1440", "--out", str(tmp_path / "long")))["notes"]
    assert any("nothing holds still on 5 screens of page" in note for note in notes), notes
    assert "share from 0 to 1" in json.loads(run_here("design", "look", str(tmp_path / "page.html"), "--at", "-1", "--out", "o").stdout)["error"]


def test_a_later_state_shows_the_screen_it_opens_on(browser, tmp_path, run_here):
    (tmp_path / "index.html").write_text(SOUND.replace("</main>", '<input type=file id=till aria-label=Till onchange="this.after(this.files[0].name)"><div style="height:3000px"></div></main>'), encoding="utf-8")
    (tmp_path / "june.csv").write_text("loaves,52", encoding="utf-8")
    plan = {"version": 1, "screens": {"home": {"open": "index.html", "states": {"june": {"do": [{"file": ["#till", "june.csv"]}, {"wait": "text=june.csv"}]}}}}}
    (tmp_path / "design.json").write_text(json.dumps(plan), encoding="utf-8")
    done = run_here("design", "look", "--plan", str(tmp_path / "design.json"), "--width", "1440", "--out", str(tmp_path / "look"))
    assert json.loads(done.stdout)["success"], done.stdout
    names = {path.name for path in (tmp_path / "look").iterdir()}
    assert {name for name in names if name.startswith("home-june")} == {"home-june-first.png"} and "home-film.png" in names and "screens.png" in names, names
    plan["screens"]["home"]["states"]["june"]["do"] = [{"file": ["#till", "none.csv"]}]
    (tmp_path / "design.json").write_text(json.dumps(plan), encoding="utf-8")
    assert "none.csv" in json.loads(run_here("design", "look", "--plan", str(tmp_path / "design.json"), "--out", "o").stdout)["error"]


def test_a_film_plays_the_scroll(browser, tmp_path):
    (tmp_path / "page.html").write_text(TALE, encoding="utf-8")
    done = run_raw("design", "film", str(tmp_path / "page.html"), "--width", "320", "--seconds", "4", "--fps", "6", "--out", str(tmp_path / "tale.webm"), timeout=180)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (tmp_path / "tale.webm").read_bytes().startswith(b"\x1aE\xdf\xa3") and json.loads(done.stdout)["seconds"] == 4


def shoot_list(tmp_path, **pictures):
    path = tmp_path / "pictures.json"
    path.write_text(json.dumps({"look": "One table by a window.", "pictures": pictures}), encoding="utf-8")
    return path


@pytest.mark.parametrize("target, body, pressed", [
    ("text=Continue", "<section style='opacity:0'><button>Continue</button></section><button id=seen>Continue</button>", "seen"),
    ("text=Continue", "<section inert><button>Continue</button></section><button id=seen>Continue</button>", "seen"),
    (".next", "<div style='opacity:0;pointer-events:none'><b class=next>On</b></div><b class=next id=seen>On</b>", "seen"),
    ("input", "<label id=field style='display:block;position:relative;width:200px;height:40px'>Choose<input type=button style='position:absolute;inset:0;opacity:0'></label>", "field"),  # Its own drawing lies under it.
    ("text=Continue", "<button id=behind>Continue</button><div role=dialog aria-modal=true style='position:fixed;inset:0;background:#fff'><button id=seen style='opacity:0'>Continue</button></div>", "seen"),
    ("text=Continue", "<button>Continue</button><script>const [b] = document.querySelectorAll('button'); b.style.opacity = 0; setTimeout(() => { b.style.opacity = 1; b.id = 'late'; }, 250)</script>", "late"),
])
def test_a_step_presses_what_a_visitor_sees(browser, tmp_path, target, body, pressed):
    path = tmp_path / "index.html"
    path.write_text(f"<!doctype html><title>none</title><body>{body}<script>addEventListener('click', event => {{ document.title = event.target.closest('[id]')?.id || 'another'; }})</script>", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(800, 600)
        page.open(path.as_uri())
        FORGE.design_plan.reach(page, {"do": [{"click": target}]})
        assert page.evaluate("() => document.title") == pressed
    finally:
        page.close()


def test_a_shoot_takes_first_what_others_are_made_from(tmp_path):
    look, shots = FORGE.design_pictures.load(shoot_list(tmp_path, spilt={"from": "cup", "shows": "The cup on its side."}, tall={"like": "cup", "shape": "tall", "shows": "Low in the frame."},
                                                        cup={"shows": "A white cup."}, alone={"from": "cup", "clear": True, "shows": "Only the cup is left."}))
    assert [shot.name for shot in shots] == ["cup", "spilt", "tall", "alone"]
    text = FORGE.design_pictures.order(look, [*shots[1:], shots[0]._replace(look="Gouache on paper.")])
    assert text.count("its own is: Gouache on paper.") == 1 and "Only this picture leaves the shared look" in text
    text = FORGE.design_pictures.order(look, shots)
    assert "One table by a window." in text and "2. spilt.png, landscape 1536x1024. An edit of cup.png" in text and "3. tall.png, portrait 1024x1536. The scene and look of cup.png" in text
    assert "4. alone.png, landscape 1536x1024, on a transparent background. Cut out of cup.png" in text
    for pictures, says in (({"a": {"from": "b", "shows": "x"}, "b": {"from": "a", "shows": "y"}}, "circle"), ({"a": {"from": "z", "shows": "x"}}, "not another picture"),
                           ({"a": {"shows": "x", "size": 3}}, "may hold shape"), ({"a": {"shape": "round", "shows": "x"}}, "wide, tall, square"), ({"../a": {"shows": "x"}}, "lowercase letters"), ({"sheet": {"shows": "x"}}, "writes a file of that name"), ({"hero-2x": {"shows": "x"}}, "writes a file of that name"),
                           ({"a": {"shape": ["wide"], "shows": "x"}}, "wide, tall, square"),
                           ({"a": {"around": "a", "shows": "x"}}, "not another picture"), ({"a": {"shows": "x"}, "b": {"around": {"a": [.5, .5, .7]}, "shows": "x"}}, "inside the frame"),
                           ({"a": {"shows": "x"}, "b": {"around": {"a": "left"}, "shows": "x"}}, "left, top, width"), ({"a": {"shows": "x"}, "b": {"around": 3, "shows": "x"}}, "around"),
                           ({"a": {"shows": "x"}, "b": {"around": "a", "from": "a", "shows": "x"}}, "none of `from`"),
                           ({"a": {"shows": "x"}, "b": {"within": "a", "shows": "x"}}, "within` one other picture, at its left"), ({"a": {"shows": "x"}, "b": {"within": {"a": [.9, .1, .2]}, "shows": "x"}}, "“b” lies in “a”")):
        with pytest.raises(ValueError, match=says):
            FORGE.design_pictures.load(shoot_list(tmp_path, **pictures))


def test_a_finished_join_needs_no_frame_from_a_previous_run(browser, tmp_path):
    path = shoot_list(tmp_path, left={"shows": "Day"}, right={"shows": "Night"}, dusk={"shows": "Dusk", "joins": ["left", "right"]})
    for name, colour in (("left", "#fff"), ("right", "#000"), ("dusk", "linear-gradient(90deg,#fff,#000)")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    done = run_raw("design", "pictures", str(path), "--out", str(tmp_path), timeout=60)
    assert done.returncode == 0 and json.loads(done.stdout)["taken"] == ["left", "right", "dusk"], done.stdout
    assert dots(browser, (tmp_path / "frame-dusk.png").read_bytes(), [300, 500], [1200, 500]) == [[255] * 3, [0] * 3]


def test_an_edit_that_moved_is_laid_back_over_its_original(browser, tmp_path):
    speckled = "".join(f'<i style="position:absolute;left:{x * 53 % 590}px;top:{x * 37 % 390}px;width:{9 + x % 4 * 9}px;height:{8 + x % 5 * 7}px;background:hsl({x * 47},70%,{30 + x % 5 * 9}%)"></i>' for x in range(190))
    room, small = f'<div style="position:relative;height:400px;overflow:hidden;background:#c8c0b0">{speckled}</div>', (600, 400)
    look, shots = FORGE.design_pictures.load(shoot_list(tmp_path, day={"shows": "A room."}, **{name: {"from": "day", "shows": "x"} for name in ("still", "night", "torn", "other")}, cut={"from": "day", "clear": True, "shows": "x"}))
    (tmp_path / "day.png").write_bytes(painted(browser, room, small))
    (tmp_path / "still.png").write_bytes(painted(browser, f'<div style="filter:brightness(.5)">{room}</div>', small))
    (tmp_path / "night.png").write_bytes(painted(browser, f'<div style="height:400px;background:#000;overflow:hidden"><div style="filter:brightness(.4);transform:translate(9px,-14px)">{room}</div></div>', small))
    (tmp_path / "torn.png").write_bytes(painted(browser, f'<div style="height:400px;overflow:hidden">{room}<div style="position:absolute;inset:200px 0 0;overflow:hidden"><div style="position:absolute;inset:-180px 0 0">{room}</div></div></div>', small))
    (tmp_path / "other.png").write_bytes(painted(browser, '<div style="height:400px;background:repeating-linear-gradient(35deg,#222 0 9px,#ddd 9px 21px)"></div>', small))
    said = FORGE.design_pictures.level(browser, tmp_path, shots)
    assert [text.split(" ")[0] for text in said] == ["night", "Part", "other"] and "17 px out of place" in said[0] and "20 px against day" in said[1] and "--only torn" in said[1] and "too unlike" in said[2], said
    places = [[140, 120], [333, 222], [480, 300], [75, 310]]
    day, night = (dots(browser, (tmp_path / f"{name}.png").read_bytes(), *places) for name in ("day", "night"))
    assert all(abs(a * .4 - b) <= 14 for one, two in zip(day, night) for a, b in zip(one, two)), (day, night)
    assert FORGE.design_pictures.level(browser, tmp_path, [shot for shot in shots if shot.name == "night"]) == []


@pytest.mark.parametrize("page", ["http://localhost:5173/plan.html", "https%3A//example.com/page", "C:/drawing.html", r"\\server\folder\art.html"])
def test_a_drawing_rejects_nonlocal_references_before_looking_up_files(tmp_path, monkeypatch, page):
    pictures = FORGE.design_pictures
    source = shoot_list(tmp_path, plan={"page": page})
    resolve = pictures.storage.resolve_path

    def local_only(path):
        assert Path(path) in (tmp_path, source), path
        return resolve(path)

    monkeypatch.setattr(pictures.storage, "resolve_path", local_only)
    with pytest.raises(ValueError, match="which is no file beside this list"):
        pictures.load(source)


def test_a_page_draws_a_picture_and_its_photograph_is_bent_back_onto_the_lines(browser, tmp_path, run_here):
    pictures, places = FORGE.design_pictures, [(60 + x * 170, 40 + y * 150, 110, 100) for y in range(3) for x in range(4)]
    boxes = lambda style: "".join(f'<i style="position:absolute;box-sizing:border-box;left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}"></i>' for x, y, w, h in places)
    for page in ("plan.html", "../plan.html", "http://localhost:5173/plan.html"):  # Nothing is there yet, or it lies elsewhere.
        with pytest.raises(ValueError, match="which is no file beside this list"):
            pictures.load(shoot_list(tmp_path, plan={"page": page}))
    (tmp_path / "plan.html").write_text("<!doctype html><title>t</title><body style='margin:0;background:#20c040'><script>document.title = innerWidth; if (location.hash === '#x') throw new Error('no ink')</script>", encoding="utf-8")
    look, shots = pictures.load(shoot_list(tmp_path, plan={"page": "plan.html"}, street={"from": "plan", "shows": "Twelve dark windows."}, dusk={"from": "street", "shows": "Dusk."}, sill={"within": {"dusk": [.1, .1, .3]}, "shows": "A sill."}))
    assert [(shot.name, shot.page, shot.traced) for shot in shots] == [("plan", "plan.html", False), ("street", "", True), ("dusk", "", False), ("sill", "", False)]
    text = pictures.order(look, shots[1:3])
    assert "1. street.png, landscape 1536x1024. A photograph of exactly what plan.png draws" in text and "2. dusk.png, landscape 1536x1024. An edit of street.png" in text
    assert pictures.world(shots, [{"name": "sill", "in": "dusk", "spot": [.1, .1, .3], "tone": [1, 1, 1]}]).count("over: 'street'") == 1 and "plan" not in pictures.world(shots, [])
    for wrong in ({"page": "plan.html", "from": "cup"}, {"page": ""}, {"page": "plan.html", "shape": "round"}):
        with pytest.raises(ValueError, match="drawn by its `page`"):
            pictures.load(shoot_list(tmp_path, plan=wrong, cup={"shows": "A cup."}))
    # The photograph comes back larger, shifted and leaning, on a ground full of small stones.
    stones = "".join(f'<b style="position:absolute;left:{x * 53 % 760}px;top:{x * 37 % 505}px;width:{3 + x % 4}px;height:{3 + x % 3}px;background:hsl(30,20%,{58 + x % 5 * 5}%)"></b>' for x in range(900))
    (tmp_path / "plan.png").write_bytes(painted(browser, f'<div style="position:relative;height:512px;background:#fff">{boxes("border:1.5px solid #111")}</div>', (768, 512)))
    (tmp_path / "street.png").write_bytes(painted(browser, f'<div style="position:relative;height:512px;overflow:hidden;background:#b8a890"><div style="position:absolute;inset:0;transform:translate(9px,-7px) scale(1.012) skewY(.5deg)">{stones}{boxes("background:#1c2430")}</div></div>', (768, 512)))
    sides = [(place, dot) for x, y, w, h in places for place, dot in (((x - 5, y + 50), 0), ((x + 5, y + 50), 1), ((x + w + 5, y + 50), 0), ((x + w - 5, y + 50), 1), ((x + 50, y - 5), 0), ((x + 50, y + 5), 1), ((x + 50, y + h + 5), 0), ((x + 50, y + h - 5), 1))]
    fits = lambda: sum((dot[0] < 80) == bool(dark) for (_, dark), dot in zip(sides, dots(browser, (tmp_path / "street.png").read_bytes(), *(place for place, _ in sides))))
    before = fits()
    said = pictures.level(browser, tmp_path, shots[1:2])
    assert before < len(sides) - 20 and fits() == len(sides) and said[0].startswith("street left its drawing by up to"), (before, fits(), said)
    (tmp_path / "street.png").write_bytes(painted(browser, f'<div style="position:relative;height:512px;background:#b8a890">{stones}</div>', (768, 512)))
    assert "does not follow plan" in pictures.level(browser, tmp_path, shots[1:2])[0]
    (tmp_path / "plan.png").write_bytes(painted(browser, '<div style="height:512px;background:#fff"></div>', (768, 512)))
    assert "plan shows almost no lines" in pictures.level(browser, tmp_path, shots[1:2])[0]
    # The command itself opens the page, at the size of a picture. From a page with a fault nothing is taken, or a photograph would be paid for that is made from it.
    done = run_here("design", "pictures", str(shoot_list(tmp_path, plan={"page": "plan.html#x"}, tall={"page": "plan.html", "shape": "tall"})), "--out", str(tmp_path / "shots"))
    assert done.returncode == 2 and "nothing was taken. plan: Uncaught: Error: no ink" in done.stdout and not (tmp_path / "shots/plan.png").exists(), done.stdout + done.stderr
    again = told(run_here("design", "pictures", str(shoot_list(tmp_path, plan={"page": "plan.html?view=front"}, tall={"page": "plan.html", "shape": "tall"})), "--out", str(tmp_path / "shots")))
    assert again["success"] and again["taken"] == ["plan", "tall"] and again["notes"] == []
    assert [pictures.size(tmp_path / f"shots/{name}.png") for name in ("plan", "tall")] == [(1536, 1024), (1024, 1536)] and dots(browser, (tmp_path / "shots/plan.png").read_bytes(), [1500, 1000])[0] == [32, 192, 64]


def test_the_guides_own_shoots_are_valid(tmp_path):
    guide, take = ((ROOT / f"skills/design/references/{name}.md").read_text(encoding="utf-8").split("```json\n")[1].split("```")[0] for name in ("pictures", "world"))
    path = tmp_path / "pictures.json"
    path.write_text(guide, encoding="utf-8")
    assert [shot.name for shot in FORGE.design_pictures.load(path)[1]][:2] == ["hero", "impact"]
    rows = json.loads(f"{{{take}}}") | {"europe": {"shows": "x"}, "andes": {"shows": "x"}, "earth": {"around": {"europe": [0.51, 0.15, 0.22], "andes": [0.2, 0.57, 0.2]}, "shows": "x"}}
    shots = {shot.name: shot for shot in FORGE.design_pictures.load(shoot_list(tmp_path, **rows))[1]}
    assert shots["bath"].within == {"house": (0.2, 0.235, 0.22)} and set(shots["earth"].around) == {"europe", "andes"}


def test_a_picture_is_painted_around_another_and_found_in_it_again(browser, tmp_path, monkeypatch):
    pictures, asked = FORGE.design_pictures, []
    look, shots = pictures.load(shoot_list(tmp_path, street={"around": "table", "shows": "A street."}, table={"around": "cup", "shows": "A table."}, cup={"shows": "A cup."}, spilt={"from": "cup", "shows": "Spilt."},
                                           rim={"within": {"cup": [0.5, 0.5, 0.3]}, "shows": "The rim."}))
    folder = tmp_path / "shots"
    speckled = "".join(f'<i style="position:absolute;left:{x * 53 % 290}px;top:{x * 37 % 190}px;width:{9 + x % 4 * 7}px;height:{8 + x % 5 * 5}px;background:hsl({x * 47},70%,{30 + x % 5 * 9}%)"></i>' for x in range(60))

    def execute(argv, workspace, *, prompt, timeout):
        asked.append(prompt)
        if workspace.name == "parts":
            for number in range(1, 5):  # Every close take comes back in a light of its own.
                data = base64.b64encode((workspace / f"frame-table-{number}.png").read_bytes()).decode()
                (workspace / f"table-{number}.png").write_bytes(painted(browser, f'<img style="display:block;width:1536px;filter:brightness({1 + number * .04})" src="data:image/png;base64,{data}">', (1536, 1024)))
            return {"stdout": "done", "stderr": "", "timed_out": False, "seconds": 1, "returncode": 0}
        for shot in shots:
            if f" {shot.name}.png, landscape" in prompt:
                if shot.within:  # It keeps every pixel of an enlarged part.
                    (workspace / f"{shot.name}.png").write_bytes((workspace / f"frame-{shot.name}.png").read_bytes())
                    continue
                # An image tool that keeps the middle, a little lower and to the right, and darker.
                (workspace / f"{shot.name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:#c8c0b0">{speckled}</div>') if not shot.around else painted(
                    browser, '<div style="height:1024px;background:#907050"><img style="position:absolute;left:630px;top:420px;width:307px;filter:brightness(.8)" '
                    f'src="data:image/png;base64,{base64.b64encode((workspace / f"{next(iter(shot.around))}.png").read_bytes()).decode()}"></div>', (1536, 1024)))
        return {"stdout": "done", "stderr": "", "timed_out": False, "seconds": 1, "returncode": 0}

    monkeypatch.setattr(pictures.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(pictures.child_process, "execute", execute)
    done = pictures.make(browser, folder, look, shots, None)
    assert done["missing"] == [] and done["seconds"] == 3 and ["frame-table.png" in text for text in asked] == [False, True, False] and "spilt.png" in asked[0]
    assert "a small part of cup.png, enlarged" in asked[1] and "Nothing moves" in asked[1]
    assert "paints all of the grey" in asked[2] and "5 times the distance" in asked[2] and "Around it: A street." in asked[2]
    empty, middle = dots(browser, (folder / "frame-table.png").read_bytes(), [20, 20], [616, 412])
    assert empty == [128, 128, 128] != middle  # The frame holds the cup and is empty around it.
    joins = {join["name"]: join for join in pictures.nest(browser, folder, shots)}
    left, top, width = joins["cup"]["spot"]
    assert abs(left - 630 / 1536) < 0.002 and abs(top - 420 / 1024) < 0.003 and abs(width - 0.2) < 0.003 and joins["cup"]["like"] > 0.95
    assert all(0.72 < part < 0.88 for part in joins["cup"]["tone"])
    left, top, width = joins["rim"]["spot"]
    assert joins["rim"]["in"] == "cup" and abs(left - 0.5) < 0.01 and abs(top - 0.5) < 0.01 and abs(width - 0.3) < 0.01
    module = pictures.world(shots, list(joins.values()))
    assert "'cup': { in: 'table', spot: [" in module and "'spilt': { over: 'cup' }" in module and "'street': {}," in module
    # A look into another state, and a state of that state, still lie where the first picture does.
    shot = pictures.Shot("cup", "wide", "x", "", "", False, {}, {}, "")
    states = [shot, shot._replace(name="spilt", source="cup"), shot._replace(name="dry", source="spilt"), shot._replace(name="rim", within={"spilt": (0.5, 0.5, 0.3)}), shot._replace(name="alone", source="cup", clear=True)]
    module = pictures.world(states, [{"name": "rim", "in": "spilt", "spot": [0.5, 0.5, 0.3], "tone": [1, 1, 1]}])
    assert "'cup': {}," in module and "'spilt': { over: 'cup' }," in module and "'dry': { over: 'cup' }," in module and "'rim': { in: 'spilt'" in module and "alone" not in module
    # What is painted around a state, or stands beside one, places the picture it is a state of.
    place = {"name": "spilt", "in": "table", "spot": [0.4, 0.4, 0.2], "tone": [1, 1, 1]}
    nested = [*states[:2], shot._replace(name="table", around={"spilt": (0.4, 0.4, 0.2)})]
    module = pictures.world(nested, [place])
    assert "'cup': { in: 'table', spot: [0.4, 0.4, 0.2]" in module and "'spilt': { over: 'cup' }," in module and "'table': {}," in module
    assert "'cup': { in: 'table', spot: [0.1, 0.1, 0.3]" in pictures.world(nested, [{**place, "name": "cup", "spot": [0.1, 0.1, 0.3]}, place])
    street = [shot._replace(name="square"), shot._replace(name="square-dusk", source="square"), shot, shot._replace(name="between", joins=("cup", "square-dusk"))]
    module = pictures.world(street, [])
    assert "'square': { beside: 'cup' }," in module and "'square-dusk': { over: 'square' }," in module and "'between': { in: 'square-dusk'" in module
    # Another hour of the whole street is a state of it, while a stretch made from the one before it stands beside that.
    dusk = [*street, shot._replace(name="cup-dusk", source="cup"), shot._replace(name="between-dusk", joins=("cup-dusk", "square-dusk"))]
    module = pictures.world(dusk, [])
    assert "'cup-dusk': { over: 'cup' }," in module and "'square-dusk': { over: 'square' }," in module and "'square': { beside: 'cup' }," in module
    week = [shot._replace(name="monday"), *(shot._replace(name=day, source="monday") for day in ("tuesday", "wednesday")), *(shot._replace(name=f"{one}-{two}", joins=(one, two)) for one, two in (("monday", "tuesday"), ("tuesday", "wednesday"), ("wednesday", "monday")))]
    module = pictures.world(week, [])
    assert "'monday': {}," in module and "'tuesday': { beside: 'monday' }," in module and "'wednesday': { beside: 'tuesday' }," in module
    module = pictures.world([*street, shot._replace(name="town", around={"square": (0.5, 0.4, 0.2)})], [{**place, "name": "square", "in": "town", "spot": [0.5, 0.4, 0.2]}])
    assert "'cup': { in: 'town', spot: [0.3, 0.4, 0.2]" in module and "'square': { beside: 'cup' }," in module  # The whole row lies in the town.
    # Four close takes become one picture of twice the size, without a seam.
    out, done = pictures.sharpen(browser, folder, look, next(shot for shot in shots if shot.name == "table"), None)
    assert done["missing"] == [] and pictures.size(out) == (3072, 2048) and "table-4.png" in asked[-1] and "One quarter of a picture" in asked[-1]
    places = [[x, y] for x in (100, 900, 1536, 2900) for y in (90, 1024, 1900)] + [[1430, 1010], [1600, 1090]]
    before, after = dots(browser, (folder / "table.png").read_bytes(), *([x // 2, y // 2] for x, y in places)), dots(browser, out.read_bytes(), *places)
    assert all(abs(a - b) <= 4 for one, two in zip(before[:12], after[:12]) for a, b in zip(one, two)), (before, after)
    text = pictures.order(look, shots[:1], folder=folder)
    assert f"in {folder} under its name" in text and "reply with only" not in text and "reply with only" in asked[0]  # An agent that has the tool goes on afterwards.
    text = pictures.order(look, [shot for shot in shots if shot.name in ("table", "rim")], mend=["table"])
    assert "An edit of frame-table.png" in text and "from 40% to 60% of the width" in text and "Repair the join" in text


@pytest.mark.parametrize("joins", [
    [("a", "b"), ("b", "c"), ("c", "b")],
    [("b", "c"), ("a", "b")],
])
def test_a_row_keeps_its_order_when_joins_double_back_or_arrive_out_of_order(tmp_path, joins):
    pictures = FORGE.design_pictures
    panels = {"a": {"shows": "Left"}, "b": {"from": "a", "shows": "Middle"}, "c": {"from": "a", "shows": "Right"}}
    seams = {left + right: {"joins": [left, right], "shows": "Seam"} for left, right in joins}
    _, shots = pictures.load(shoot_list(tmp_path, **panels, **seams))
    module = pictures.world(shots, [])
    assert "'b': { beside: 'a' }" in module and "'c': { beside: 'b' }" in module, module


def test_a_street_of_pictures_side_by_side_is_a_world_too(browser, tmp_path, run_here):
    rows = {"corner": {"shows": "A corner."}, "square": {"shows": "A square."}, "between": {"joins": ["corner", "square"], "shows": "The houses between them."}}
    (tmp_path / "shots").mkdir()
    for name, colour in (("corner", "#c02010"), ("square", "#1020c0")):
        (tmp_path / f"shots/{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    look = lambda *more: run_here("--pretty", "design", "pictures", str(shoot_list(tmp_path, **rows)), "--out", str(tmp_path / "shots"), *more)
    assert look("--print").returncode == 0 and (tmp_path / "shots/frame-between.png").is_file() and not (tmp_path / "shots/nest.js").exists()
    (tmp_path / "shots/between.png").write_bytes((tmp_path / "shots/frame-between.png").read_bytes())  # As another image tool would hand it over.
    done = look()
    world = (tmp_path / "shots/nest.js").read_text(encoding="utf-8")
    assert done.returncode == 0 and "nest.js" in done.stdout and "joins.png" not in done.stdout, done.stdout + done.stderr
    assert "'square': { beside: 'corner' }," in world and "'between': { in: 'square', spot: [-0.5, 0, 1]" in world


def test_codex_takes_the_pictures_and_a_missing_one_is_told(tmp_path, monkeypatch):
    pictures, seen = FORGE.design_pictures, {}
    png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x06\x00\x00\x00\x04\x00"

    def execute(argv, workspace, *, prompt, timeout):
        seen.update(argv=argv, prompt=prompt, timeout=timeout, turn=seen.get("turn", 0) + 1)
        (workspace / "cup.png").write_bytes(png + b"." * seen["turn"])  # Another picture each time, however coarse the clock of the disk is.
        return {"stdout": "cup.png 1536 x 1024; the other was refused", "stderr": "", "timed_out": False, "seconds": 1, "returncode": 0}

    look, shots = pictures.load(shoot_list(tmp_path, cup={"shows": "A white cup."}, plate={"shows": "A plate."}))
    monkeypatch.setattr(pictures.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(pictures.child_process, "execute", execute)
    done = pictures.make(None, tmp_path / "shots", look, shots, "a-model")
    assert done["missing"] == ["plate"] and "refused" in done["said"] and pictures.size(tmp_path / "shots/cup.png") == (1536, 1024)
    assert seen["argv"][0] == "/bin/codex" and seen["argv"][-3:] == ["--model", "a-model", "-"] and "workspace-write" in seen["argv"] and "cup.png" in seen["prompt"]
    done = pictures.make(None, tmp_path / "shots", look, shots[:1], None)
    assert done["missing"] == []
    monkeypatch.setattr(pictures.child_process, "execute", lambda *args, **more: {"stdout": "refused", "stderr": "", "timed_out": False, "seconds": 1, "returncode": 1})
    assert pictures.make(None, tmp_path / "shots", look, shots[:1], None)["missing"] == ["cup"]  # The old picture is still there, and is not the one asked for.
    monkeypatch.setattr(pictures.shutil, "which", lambda name: None)
    with pytest.raises(FileNotFoundError, match="--print"):
        pictures.make(None, tmp_path / "shots", look, shots, None)


def test_a_picture_is_graded_scaled_and_set_on_the_page_s_own_colour(browser, tmp_path, run_here):
    source = tmp_path / "cup.png"
    source.write_bytes(painted(browser, '<div style="height:200px;background:linear-gradient(90deg,#d6dada,#dfe2e1)"><div style="position:absolute;left:100px;top:60px;width:100px;height:80px;background:#203038"></div></div>'))
    done = run_raw("design", "prepare", str(source), "--ground", "#E9ECEB", "--width", "150", "--kind", "png", "--out", str(tmp_path / "web"), timeout=60)
    row = told(done)["pictures"][0]
    corner, side, thing = dots(browser, (tmp_path / "web/cup.png").read_bytes(), [0, 0], [149, 99], [75, 50])
    assert os.name == "nt" or (tmp_path / "web/cup.png").stat().st_mode & 0o044 == 0o044  # A web server may run as another user.
    assert (row["width"], row["height"]) == (150, 100) and set(row["edges"].values()) == {"#e9eceb"} and corner == side == [233, 236, 235] and max(thing) < 80
    # A sleeve reaches in from the side, and the light falls off towards the corners.
    source.write_bytes(painted(browser, '<div style="height:200px;background:radial-gradient(circle at 40% 45%,#dfe4e2,#cbd1cf)"><div style="position:absolute;left:190px;top:70px;width:110px;height:50px;background:#a03020"></div></div>'))
    done = run_here("design", "prepare", str(source), "--ground", "#E9ECEB", "--kind", "png", "--out", str(tmp_path / "reach"))
    *corners, sleeve = dots(browser, (tmp_path / "reach/cup.png").read_bytes(), [1, 1], [298, 1], [1, 198], [298, 198], [40, 100], [270, 95])
    assert done.returncode == 0 and all(max(abs(a - b) for a, b in zip(corner, (233, 236, 235))) <= 3 for corner in corners) and sleeve[0] > 140 > 70 > sleeve[2], (corners, sleeve)
    source.write_bytes(painted(browser, '<div style="height:200px;background:linear-gradient(90deg,#000,#fff)"></div>'))
    for extra, says in ((("--ground", "#E9ECEB", "--out", "web"), "one plain backdrop"), (("--tone", "loud", "--out", "web"), "Not a CSS filter"), (("--kind", "png", "--out", "."), "written over")):
        done = run_here("design", "prepare", str(source), *extra[:-1], str(tmp_path / extra[-1]))
        assert done.returncode == 2 and says in json.loads(done.stdout)["error"], done.stdout
    done = run_here("design", "prepare", str(source), "--tone", "brightness(.5)", "--kind", "png", "--out", str(tmp_path / "dark"))
    assert abs(dots(browser, (tmp_path / "dark/cup.png").read_bytes(), [299, 9])[0][0] - 127) < 3


@pytest.mark.parametrize("backdrop, ink", [(255, 0), (0, 255)])
def test_a_pure_white_or_black_backdrop_takes_the_page_colour(browser, tmp_path, backdrop, ink, run_here):
    source = tmp_path / "cup.png"
    source.write_bytes(painted(browser, f'<div style="height:200px;background:rgb({backdrop} {backdrop} {backdrop})">'
                                     f'<div style="position:absolute;inset:50px;background:rgb({ink} {ink} {ink})"></div></div>'))
    done = run_here("design", "prepare", str(source), "--ground", "#e9eceb", "--kind", "png", "--out", str(tmp_path / "web"))
    assert done.returncode == 0, done.stdout
    assert dots(browser, (tmp_path / "web/cup.png").read_bytes(), [10, 10], [150, 100]) == [[233, 236, 235], [ink] * 3]


def test_a_white_thing_stays_white_when_its_red_ground_changes(browser, tmp_path, run_here):
    (tmp_path / "mug.png").write_bytes(painted(browser, '<div style="height:200px;background:#b84a38"><div style="position:absolute;left:100px;top:60px;width:50px;height:80px;background:#f9f8f6"></div><div style="position:absolute;left:150px;top:60px;width:50px;height:80px;background:#181818"></div></div>'))
    done = run_here("design", "prepare", str(tmp_path / "mug.png"), "--ground", "#ae3427", "--kind", "png", "--out", str(tmp_path / "web"))
    ground, white, black = dots(browser, (tmp_path / "web/mug.png").read_bytes(), [20, 20], [125, 100], [175, 100])
    assert done.returncode == 0 and ground == [0xAE, 0x34, 0x27] and min(white) > 243 and max(white) - min(white) < 6 and max(black) - min(black) < 10, (ground, white, black)


def test_a_cut_out_is_cleaned_trimmed_and_split_into_its_things(browser, tmp_path, run_here):
    page = browser.page()
    try:  # Two cards, one of them thin in the middle, a speck, and a haze over everything.
        drawn = page.evaluate("""() => { const c = Object.assign(document.createElement('canvas'), {width: 400, height: 200}), p = c.getContext('2d'); p.fillStyle = 'rgba(90,90,90,.05)'; p.fillRect(0, 0, 400, 200);
          p.clearRect(40, 50, 100, 60); p.fillStyle = 'rgba(200,30,20,.8)'; p.fillRect(40, 50, 100, 60); p.clearRect(250, 60, 80, 90); p.fillStyle = '#1428c8'; p.fillRect(250, 60, 80, 90); p.fillRect(200, 10, 4, 4); return c.toDataURL('image/png').split(',')[1]; }""")
    finally:
        page.close()
    (tmp_path / "cards.png").write_bytes(base64.b64decode(drawn))
    split = told(run_here("design", "prepare", str(tmp_path / "cards.png"), "--split", "--width", "90", "--kind", "png", "--out", str(tmp_path / "web")))["pictures"]
    assert [(Path(row["picture"]).name, row["width"] - row["width"] % 10, row["height"] - row["height"] % 10) for row in split] == [("cards-1.png", 90, 50), ("cards-2.png", 80, 90)], split  # The width is each thing's own, not the sheet's.
    seen = "async data => { const image = await createImageBitmap(await (await fetch(`data:image;base64,${data}`)).blob()), c = new OffscreenCanvas(image.width, image.height).getContext('2d'); c.drawImage(image, 0, 0); return [[50, 30], [0, 0]].map(([x, y]) => [...c.getImageData(x, y, 1, 1).data]); }"
    page = browser.page()
    try:
        middle, corner = page.evaluate(seen, base64.b64encode((tmp_path / "web/cards-1.png").read_bytes()).decode())
    finally:
        page.close()
    assert middle[3] == 255 and middle[0] > 180 and corner[3] == 0  # Solid through and through, and nothing around it.
    trimmed, = told(run_here("design", "prepare", str(tmp_path / "cards.png"), "--trim", "--out", str(tmp_path / "web")))["pictures"]
    assert Path(trimmed["picture"]).name == "cards.webp" and 288 <= trimmed["width"] <= 296 and 98 <= trimmed["height"] <= 106
    (tmp_path / "wall.png").write_bytes(painted(browser, '<div style="height:200px;background:#c02010"></div>'))
    for name, extra, says in (("wall", ("--trim",), "nothing to cut along"), ("cards", ("--trim", "--ground", "#ffffff"), "keeps its transparent ground"), ("cards", ("--split", "--kind", "jpg"), "keeps its transparent ground")):
        done = run_here("design", "prepare", str(tmp_path / f"{name}.png"), *extra, "--out", str(tmp_path / "web"))
        assert done.returncode == 2 and says in json.loads(done.stdout)["error"], done.stdout


def test_the_headline_is_cast_in_the_faces_asked_for():
    chosen = FORGE.design_type.chosen
    assert chosen([], [])[0] == "Geist" and chosen([], ["Nunito"]) == ["Nunito"] and chosen(["mono"], ["Geist Mono"]).count("Geist Mono") == 1
    assert FORGE.design_type.link("Source Serif 4").startswith("https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@400")
    assert "family=Archivo:ital,wdth,wght@1,88,400&" in FORGE.design_type.link("Archivo:ital,wdth,wght@1,88,400")
    assert FORGE.design_type.styled("Archivo:ital,wdth,wght@1,88,400") == ("Archivo", "font-family:'Archivo';font-style:italic;font-stretch:88%;--weight:400")
    assert FORGE.design_type.styled("Fraunces:opsz,wght@9,500")[1].endswith("--weight:500;font-variation-settings:'opsz' 9") and FORGE.design_type.styled("Geist")[1] == "font-family:'Geist'"
    with pytest.raises(ValueError, match="as Google Fonts writes them"):
        FORGE.design_type.styled("Archivo:ital@1,88")


def test_a_sandbox_that_allows_no_browser_is_named(tmp_path, monkeypatch, capsys):
    page = tmp_path / "page.html"
    page.write_text(SOUND, encoding="utf-8")

    def refuse(*_, **__):
        raise PermissionError(1, "Operation not permitted")

    monkeypatch.setattr(FORGE.browser.socket, "socket", refuse)
    for call in (lambda: FORGE.browser.Browser().__enter__(), lambda: FORGE.design._site(tmp_path).__enter__()):
        with pytest.raises(FORGE.browser.BrowserError, match="outside it: in Codex, ask for escalated permissions"):
            call()


def test_a_browser_that_is_missing_is_no_verdict_on_the_page(tmp_path):
    page = tmp_path / "page.html"
    page.write_text(SOUND, encoding="utf-8")
    done = run_raw("design", "check", str(page), "--browser", str(tmp_path / "none"))
    assert done.returncode == 126 and json.loads(done.stdout)["error_code"] == "browser-unavailable"
