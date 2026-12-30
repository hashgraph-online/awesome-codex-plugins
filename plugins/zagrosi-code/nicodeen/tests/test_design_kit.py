"""The scripts of the design kit, each played in a real browser: scenes, heaps, cameras, living pictures and drawings."""
import base64
from contextlib import closing, contextmanager
import math
import os

import pytest

from design_support import FORGE, browser, dots, painted, until  # noqa: F401
from forge_test_helpers import ROOT

# Share one module-scoped browser instead of competing for software rendering on Windows runners.
if os.name == "nt" and os.environ.get("PYTEST_XDIST_WORKER"):
    pytestmark = pytest.mark.xdist_group(name="design-kit")


def test_the_kit_gathers_a_heap_into_a_word_and_onto_a_list(browser, tmp_path):
    for name in ("scene.js", "gather.js"):
        (tmp_path / name).write_bytes((ROOT / "skills/design/kit" / name).read_bytes())
    (tmp_path / "card.png").write_bytes(painted(browser, '<div style="height:50px;background:#c02010"></div>', (100, 50)))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0;background:#fff}#box{position:relative;width:900px;height:600px}#heap{position:absolute;left:300px;top:200px;width:300px;height:200px}#word{position:absolute;inset:50px 100px;font:700 90px Arial}
      #rows{position:absolute;left:20px;top:20px}#rows i{display:block;width:40px;height:20px;margin-bottom:9px}.gathers img{display:none}</style><div id=box><img src=card.png alt=""><div id=heap></div><div id=word></div><div id=rows><i></i><i></i><i></i></div></div>
      <script type=module>import { gather } from './gather.js'; const word = { word: 'L', in: '#word' };
      window.live = await gather(box, { things: ['card.png'], count: 40, path: [[0, { heap: '#heap' }], [.4, word], [.6, word], [1, { onto: '#rows i' }]], each: now => { window.led = now.places.length; } });
      window.none = await gather(box, { things: ['card.png'], path: [[0, { heap: '#nowhere' }]] }).catch(error => error.message); window.ready = 1;</script>""", encoding="utf-8")
    for calm in (False, True):
        page = browser.page()
        try:
            page.viewport(1000, 700)
            page.media(still=calm)
            with FORGE.design._site(tmp_path) as root:
                page.open(f"{root}/index.html")
                assert "nothing in the box matches #nowhere" in page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return none; }")

                def at(place):
                    page.evaluate("place => { live.at = place; }", place)
                    browser.listen(0.3)
                    return page.evaluate("() => live.places.map(({x, y, w}) => [x, y, w].map(v => Math.round(v * 100) / 100))")

                heap, word, rows = at(0), at(0.5), at(1)
                assert len(heap) == page.evaluate("() => led") == 40 and page.evaluate("() => [box.className, getComputedStyle(box.querySelector('img')).display]") == ["gathers", "none"]
                assert all(290 <= x <= 610 and 190 <= y <= 410 for x, y, _ in heap)
                left, foot = [one for one in word if one[1] < 440], [one for one in word if one[1] >= 440]  # An L: a stem on the left, and a foot that runs to the right.
                assert min(y for _, y, _ in word) < 110 and len(foot) > 5 and max(x for x, *_ in left) < min(x for x, *_ in word) + 140 and max(x for x, *_ in foot) > max(x for x, *_ in left) + 80, word
                assert [[round(value) for value in one] for one in rows[:3]] == [[40, 30, 40], [40, 59, 40], [40, 88, 40]] and all(w < 1 for _, _, w in rows[3:])
                red, white = dots(browser, page.capture(), [40, 30], [700, 400])
                assert red[0] > 150 > 60 > red[2] and min(white) > 250
                half = at(0.2)
                assert (half in (heap, word)) is calm and page.problems() == []  # Without motion they change places in one step.
                page.evaluate("() => { box.style.width = '600px'; word.style.inset = '50px'; }")
                browser.listen(0.4)
                assert max(x for x, *_ in at(0.5)) < 560 and page.evaluate("() => { live.stop(); return [box.querySelector('canvas'), box.className]; }") == [None, ""]
        finally:
            page.close()


def test_the_kit_plays_scenes_and_brings_photographs_to_life(browser, tmp_path):
    for name in ("scene.js", "still.js"):
        (tmp_path / name).write_bytes((ROOT / "skills/design/kit" / name).read_bytes())
    for name, colour in (("red", "#c02010"), ("blue", "#1020c0")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}.box{position:relative;height:300px}.box img{width:100%;height:100%;object-fit:cover}
      #tale{height:400vh}#tale div{position:sticky;top:0;height:100vh}</style><div class=box><img src=red.png alt=""></div><section id=tale><button>A</button><div></div></section><p id=words>One two three four<button>B</button></p><p id=late>Late</p>
      <div style="height:100vh"></div><p id=last style="margin:0">The last line</p><script type=module>import { scene, arrive, light, along, beat, steps } from './scene.js'; import { still } from './still.js';
      const tale = document.querySelector('#tale'); window.read = []; steps([tale, words], [0, .4, 1], .1); window.away = [tale, words].flatMap(step => [step.style.opacity, step.querySelector('button').inert, step.inert]); steps([tale, words], [0, .4, 1], .4 + .02); window.back = words.querySelector('button').inert; for (const step of [tale, words]) { step.style.opacity = step.style.pointerEvents = ''; step.querySelector('button').remove(); } scene(tale, p => { throw new Error('broken on purpose'); }); scene(tale, () => read.push(9))(); scene(tale, p => read.push(p)); arrive([document.querySelector('#last')]); arrive([document.querySelector('#late')]); light(document.querySelector('#words'));
      window.sums = [along(.5, [[0, 10], [.5, 20], [1, 0]]), along(.75, [[0, 10], [.5, 20], [1, 0]]), beat(.5, .2, .8), beat(.2, .2, .8), beat(0, 0, .3)];
      window.box = await still(document.querySelector('.box'), { pictures: ['red.png', 'blue.png'], grain: 0, moving: false }); window.ready = 1;</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(1000, 700)
        with FORGE.design._site(tmp_path) as address:
            page.open(f"{address}/index.html")
            assert page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return sums; }") == [20, 10, 1, 0, 1]
            # A step that is away keeps its words for screen readers; only its button is out of reach.
            assert page.evaluate("() => [...away, back]") == ["1", False, False, "0", True, False, False]
            shown = [dots(browser, page.capture(), [500, 150])[0]]
            if page.evaluate("() => { if (box) box.at = 1; return !!box; }"):  # Without WebGL 2 the photograph itself stays.
                browser.listen(0.4)
                shown.append(dots(browser, page.capture(), [500, 150])[0])
                assert shown[1][2] > 150 > 60 > shown[1][0], shown
            assert shown[0][0] > 150 > 60 > shown[0][2], shown
            page.evaluate("() => scrollTo(0, 300 + 1.5 * innerHeight)")
            browser.listen(1)
            half = page.evaluate("() => [read[0], read.at(-1), late.className, words.querySelectorAll('.on').length]")
            page.evaluate("() => scrollTo(0, 99999)")
            browser.listen(1.2)
            assert half[0] == 0 and abs(half[1] - 0.5) < 0.01 and half[2:] == ["", 0], half
            assert page.evaluate("() => [read.at(-1), late.className, last.className, words.querySelectorAll('.on').length]") == [1, "in", "in", 4]
            assert ["broken on purpose" in text for text in page.problems()] == [True]
            assert page.evaluate("async () => { box?.stop(); await new Promise(r => setTimeout(r, 100)); return document.querySelector('.box canvas'); }") is None
    finally:
        page.close()


def test_the_scenery_runs_on_to_the_edge_of_a_phone_and_nothing_else_moves(browser, tmp_path):
    for name in ("scene.js", "still.js"):
        (tmp_path / name).write_bytes((ROOT / "skills/design/kit" / name).read_bytes())
    for name, colour in (("red", "#c02010"), ("blue", "#1020c0")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><meta name=viewport content="width=device-width"><title>t</title><link rel=stylesheet href=stage.css><style>body{margin:0}header{height:300px}#night{height:3000px;background:#fff}#next{height:2000px;background:#0a0}
      #words{width:100px;height:60px;margin:0;background:#111}#foot{position:absolute;bottom:0}.still,img{width:100%;height:100%}img{display:block;object-fit:cover}</style><header></header>
      <section id=night><div class=stage id=stage><div class=scenery id=scenery><div class=still><img src=red.png alt=""></div></div><p id=words>Words</p><a id=foot href=#next>Go on</a></div></section><section id=next></section>
      <script type=module>import { scene } from './scene.js'; import { still } from './still.js'; scene(night, p => { window.read = p; }, { smooth: 1 });
      await still(document.querySelector('.still'), { pictures: ['red.png', 'blue.png'], grain: 0, moving: false }); window.ready = 1;</script>""", encoding="utf-8")
    # Chrome has no toolbar that shrinks. The screen is that of an iPhone below its clock, with the sizes Safari gives there, and only an iPhone passes the condition.
    style = (ROOT / "skills/design/kit/stage.css").read_text(encoding="utf-8").replace("100svh", "714px").replace("100lvh", "754px").replace("10lvh", "var(--tenth, 75px)")
    condition = "(-webkit-touch-callout: none)"
    assert condition in style
    seen = []
    for finger, css, half in ((False, style, 0), (True, style, 40), (True, style.replace(condition, "(overflow: clip)"), 190)):
        (tmp_path / "stage.css").write_text(css, encoding="utf-8")
        with FORGE.design._site(tmp_path) as address, closing(browser.page()) as page:
            page.viewport(402, 812, touch=finger)
            page.open(f"{address}/index.html")
            assert until(browser, lambda: page.evaluate("() => window.ready")), page.problems()

            def colours(*places):
                return ["red" if r > 150 > 60 > g else "green" if g > 150 > 60 > r else "dark" if r < 60 else "white" for r, g, _ in dots(browser, page.capture(), *places)]

            def at(top, *places):
                """Where everything stands with the page scrolled to `top`, how far the pictures hang over the stage, and the colours at some places of the screen."""
                now, drawn = page.evaluate("""async top => { scrollTo(0, top); for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame);
                  const box = el => el.getBoundingClientRect(), picture = scenery.querySelector('canvas') ?? scenery.querySelector('img');  // Without WebGL 2 the photograph itself stays.
                  return [[document.documentElement.scrollHeight, night.offsetHeight, read, ...[night, stage, words, foot, next].map(el => Math.round(box(el).top)), stage.offsetHeight], [scenery, picture].map(el => box(el).bottom - box(stage).bottom)]; }""", top)
                return now, drawn, colours(*places)

            foot = [[200, y] for y in (700, 730, 760, 811)]
            # Before it is held, in the middle, and where the next section pushes it out; the words need no place of their own to stand in front.
            seen.append([at(100, [200, 150], [200, 250]), at(1500, [50, 30], *foot), at(2900, [200, 390], [200, 410], [200, 811])])
            # What only Safari does: it cuts the scenery off unless the section is a layer, and paints over it if it finds the stage 4px above the lower edge, with the toolbar large or small. It doesn't heed `pointer-events`; a finger does, and gets through.
            seen[-1].append(page.evaluate("""() => { scrollTo(0, 1500); const touched = document.elementFromPoint(10, 710).id; document.head.insertAdjacentHTML('beforeend', '<style>#night::before { pointer-events: auto !important }</style>');
              return [touched, getComputedStyle(night).isolation, ...[710, 750].map(y => document.elementFromPoint(200, y).id)]; }"""))
            # A site's own rules win: a stage that is lower than the screen cuts off at its edge, and one that isn't pinned keeps its pictures in front of the section's ground.
            page.evaluate("() => document.head.insertAdjacentHTML('beforeend', '<style>.stage { position: relative; --under: 0px; overflow: hidden }</style>')")
            assert at(300, [200, 150])[1:] == ([0, 0], ["red"]) and page.evaluate("() => { const cut = getComputedStyle(stage).overflow; document.head.lastElementChild.remove(); return cut; }") == "hidden"

            def under(width, height, device):
                page.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "screenWidth": device, "screenHeight": 874, "deviceScaleFactor": 1, "mobile": finger})
                return page.evaluate("() => scenery.getBoundingClientRect().bottom - stage.getBoundingClientRect().bottom")

            # On its side a phone shows no more than the largest viewport, and nor does a tablet. At a zoom of 50% the page is twice as wide, and twice as much shows below.
            assert [under(874, 402, 402), under(820, 1180, 820)] == [40 * finger] * 2
            page.evaluate("() => document.documentElement.style.setProperty('--tenth', '150px')")
            assert under(804, 1624, 402) == half
            # Right in the body, `clip` would keep the page from scrolling; and a stage without scenery cuts off as it always did.
            assert page.evaluate("() => { document.body.append(stage); const all = getComputedStyle(document.body).overflow; night.append(stage); scenery.className = ''; return [all, getComputedStyle(stage).overflow]; }") == ["visible", "hidden"]
            assert page.problems() == []
    laptop, android, iphone = seen
    assert [stops.pop() for stops in seen] == [["foot", "auto", "", "night"], ["foot", "auto", "", ""], ["foot", "isolate", "night", "night"]]
    assert [stop[0] for stop in laptop] == [stop[0] for stop in android] == [stop[0] for stop in iphone] and laptop[1][0][4:6] == [0, 0]
    for stops, under, foot in ((laptop, 0, ["red", "white", "white", "white"]), (android, 40, ["red", "red", "white", "white"]), (iphone, 120, ["red"] * 4)):
        assert [stop[1] for stop in stops] == [[under, under]] * 3 and stops[1][2] == ["dark", *foot]
        assert stops[0][2] == ["white", "red"] and stops[2][2] == ["red", "green", "green"]


def test_a_hidden_step_keeps_its_words_and_gives_up_the_keyboard(browser, tmp_path):
    (tmp_path / "scene.js").write_bytes((ROOT / "skills/design/kit/scene.js").read_bytes())
    held = """<a id=a{0} href=#x>A</a><button id=b{0}>B</button><button inert id=locked{0}>Locked</button><select id=c{0}><option>C</select><textarea id=d{0}></textarea><details><summary id=e{0}>E</summary>More</details><div id=f{0} tabindex=0>A table to scroll</div>
      <div id=g{0} tabindex=-1>G</div><p id=h{0} contenteditable>H</p><video id=i{0} controls></video><svg width=60 height=20><a id=j{0} href=#x><text y=15>J</text></a></svg>"""
    (tmp_path / "index.html").write_text(f"""<!doctype html><html lang=en><title>t</title><section id=one tabindex=0>{held.format(1)}</section><section id=two>{held.format(2)}</section><script type=module>
      import {{ steps }} from './scene.js'; window.at = p => steps([one, two], [0, .5, 1], p, .1); window.ready = 1;</script>""", encoding="utf-8")
    page = browser.page()
    # Everything the keyboard reaches, once around the page.
    walk = "() => { const all = [...document.querySelectorAll('*')].filter(el => (el.tabIndex >= 0 || el.isContentEditable && !el.hasAttribute('tabindex')) && !el.closest('[inert]') && el.id); return all.map(el => el.id); }"
    try:
        with FORGE.design._site(tmp_path) as address:
            page.open(f"{address}/index.html")
            before = page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); window.markup = document.body.innerHTML; return 0; }")
            first, second = (["one", *(f"{name}1" for name in "abcdefhij")], [f"{name}2" for name in "abcdefhij"])
            assert before == 0 and page.evaluate(walk) == first + second
            for place, reached in ((0.1, first), (0.9, second), (0.1, first)):
                page.evaluate("p => at(p)", place)
                assert page.evaluate(walk) == reached
            page.evaluate("() => document.activeElement.blur()")
            for _ in range(14):
                page.press("Tab", 9)
                assert not page.evaluate("() => document.activeElement.closest('#two')")
            # Its words are still there for a screen reader: only controls are inert.
            assert page.evaluate("() => ['e2', 'f2', 'g2', 'h2', 'two'].some(id => document.getElementById(id).closest('[inert]'))") is False
            page.evaluate("() => { for (const step of [one, two]) { at(step === one ? .1 : .9); step.removeAttribute('style'); } at(.1); at(.9); }")
            assert page.evaluate("() => [f1.getAttribute('tabindex'), g1.getAttribute('tabindex'), e1.getAttribute('tabindex'), f2.getAttribute('tabindex'), g2.getAttribute('tabindex'), e2.getAttribute('tabindex'), h2.getAttribute('tabindex')]") == ["-1", "-1", "-1", "0", "-1", None, None]
    finally:
        page.close()


FILMS = """<!doctype html><html lang=en><meta name=viewport content="width=device-width"><title>t</title><style>html{scroll-behavior:smooth}body{margin:0;font:18px/27px Arial;user-select:none}nav{position:fixed;z-index:1;top:0;width:100%;height:20px}header,footer{height:100vh;display:grid;align-items:end}#one{height:1000vh}#two>div{height:calc(500vh + 1400px)}i{display:block;position:sticky;top:0;height:100vh}u{display:block;position:relative;margin-top:-100vh;height:3000px}nav b{display:block;height:20px}aside{position:fixed;z-index:-1;inset:0}s{display:block;position:sticky;top:0;height:9px}em{position:absolute;z-index:-1;inset:0}svg{display:block}footer{height:200vh}
  article{position:relative;max-width:640px;margin:auto}p{margin:0 0 20px}#words{margin-bottom:60px}#sheet{margin-top:-100vh}</style><nav><b>Home</b></nav><header><b>The harbour</b></header><main><section id=one style="min-height: 9px"><i></i><u></u></section><article id=words></article><div></div><section id=two style="padding: var(--room, 0px)"><div><i></i></div></section><article id=sheet><aside></aside><s></s><em></em></article><article id=plain></article><article><svg id=map viewBox="0 0 10 20"><path d="M0 15h2v1h-2z"/></svg></article></main><footer id=foot><b>The end</b></footer><dialog id=ask>Sure?</dialog>
  <script type=module>import { scene } from './scene.js'; for (const [box, count] of [[words, 14], [sheet, 60]]) for (let i = 0; i < count; i++) box.append(' ', Object.assign(document.createElement('p'), { innerHTML: 'The <a>harbour</a> wakes early. '.repeat(5 + i * 5 % 9) })); plain.append('The harbour wakes early. '.repeat(300), document.createElement('hr'));
  const lines = [...document.querySelectorAll('p')], films = { one: [one, 0], two: [two, 1], text: [sheet, 0], main: [document.querySelector('main'), 0], body: [document.body, 0] }, boxes = { plain, map, foot }, top = box => box.getBoundingClientRect().top, way = (film, after) => film.offsetHeight - innerHeight * (1 + after); Object.assign(window, { scene, lines, drawn: {}, scripted: 0, spot: 'page', path: [], again: null });
  window.stop = {}; window.play = name => { stop[name] = scene(films[name][0], p => { drawn[name] = [p, innerWidth, innerHeight, document.scrollingElement.clientHeight]; }, { after: films[name][1], smooth: 1 }); }; play('one'); play('two');
  for (const name of ['scroll', 'scrollTo', 'scrollBy']) { const real = window[name]; window[name] = (...how) => { const from = scrollY; scripted++; real.apply(window, how); again?.(from); }; }
  // A place is a share of a film, of the screen above the sheet, of a hundred pixels above the second film, of a box, or some pixels into a paragraph or the page.
  window.put = (where, how) => { const [film, after] = films[where] ?? []; scrollTo({ behavior: 'instant', top: where === 'page' ? how : scrollY + (film ? top(film) + how * way(film, after) : where in boxes ? top(boxes[where]) + how * boxes[where].getBoundingClientRect().height : where === 'sheet' ? top(sheet) - how * innerHeight : where === 'gap' ? top(two) - how * 100 : top(lines[where]) + how) }); spot = where; path = []; again = null; scripted = 0; };
  window.seen = where => { const [film, after] = films[where] ?? []; if (film) return Math.min(1, Math.max(0, -top(film) / way(film, after))); if (where === 'page') return scrollY; if (where in boxes) return -top(boxes[where]) / boxes[where].getBoundingClientRect().height; if (where === 'sheet') return top(sheet) / innerHeight; if (where === 'gap') return top(two) / 100; const i = lines.findIndex(line => line.getBoundingClientRect().bottom > 0); return i < 0 ? lines.length : i - top(lines[i]) / lines[i].offsetHeight; };
  // What the reader has before them in every frame, once the kit has done its work.
  (function watch() { requestAnimationFrame(watch); path.push(drawn[spot]?.[0] ?? seen(spot)); })();
  // WebKit can give the page its new size a frame after the window, or a frame before it, and finds no words in that frame. In an app it then shows the page for two frames more where it was before a script scrolled.
  window.apart = first => { const { clientWidth, clientHeight, scrollHeight } = document.documentElement, sizes = ['innerWidth', 'innerHeight'].map(key => [key, Object.getOwnPropertyDescriptor(window, key), { value: window[key], configurable: true }]); addEventListener('resize', () => {
    if (first === 'window') Object.defineProperty(document, 'scrollingElement', { value: { clientWidth, clientHeight, scrollHeight }, configurable: true }); else for (const [key, , held] of sizes) Object.defineProperty(window, key, held);
    document.elementsFromPoint = () => []; requestAnimationFrame(() => { delete document.scrollingElement; delete document.elementsFromPoint; for (const [key, real] of sizes) Object.defineProperty(window, key, real); }); }, { once: true });
    const place = top => document.documentElement.scrollTo({ top, behavior: 'instant' }); if (first === 'page') again = from => { again = null; addEventListener('scroll', async () => { const to = scrollY; place(from); for (let i = 0; i < 2; i++) await new Promise(requestAnimationFrame); place(to); }, { once: true }); }; };
  window.rest = async (wide, high, where) => { for (let i = 0, same = 0, last; i < 300 && same < 2; i++) { await new Promise(requestAnimationFrame); const now = [innerWidth, innerHeight, scrollY, ...Object.values(drawn)].join(); same = innerWidth === wide && innerHeight === high && now === last ? same + 1 : 0; last = now; if (i === 299) throw new Error(`no rest at ${wide}x${high}: ${now}`); }
    const moves = scripted, astray = Math.max(...path.map(place => Math.abs(place - path.at(-1)))); scripted = 0; path = []; return [seen(where), moves, drawn[where], astray]; }; window.ready = 1;</script>"""


@contextmanager
def _films(browser, tmp_path, html=FILMS, broken=0):
    """A page with two films, the second under a sheet that slides over its end, and words after each."""
    (tmp_path / "scene.js").write_bytes((ROOT / "skills/design/kit/scene.js").read_bytes())
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    with FORGE.design._site(tmp_path) as address, closing(browser.page()) as page:
        page.open(f"{address}/index.html")
        assert until(browser, lambda: page.evaluate("() => window.ready")), page.problems()
        yield page
        assert len(page.problems()) == broken, page.problems()


def _rest(page, size, where, touch=False):
    """Where the reader is once the page has come to rest in a window of this size, how often a script scrolled, what was drawn last, and how far they were from there in any frame."""
    page.viewport(*size, touch=touch)
    return page.evaluate("(wide, high, where) => rest(wide, high, where)", *size, where)


def _at(page, where, how, size=(1280, 800), touch=False):
    """Put the reader somewhere, and say where that is."""
    _rest(page, size, where, touch)
    page.evaluate("(where, how) => put(where, how)", where, how)
    return _rest(page, size, where, touch)[0]


def test_a_reader_keeps_their_place_when_the_window_changes(browser, tmp_path):
    lower, phone, narrow = ((1280, 800), (1280, 500)), ((390, 844), (844, 390)), ((1280, 800), (560, 800))
    turned, after, gap = ("a turned phone", phone, True, "one", 1 / 3), ("words after both", lower, False, 40, 10), ("a gap between paragraphs, narrow", narrow, False, 30, -12)
    cases = (turned, ("a lower window", lower, False, "one", 1 / 3), ("a window that changes a little", ((560, 800), (560, 770), (530, 800)), False, 40, 10), ("a narrow window", narrow, False, "one", 1 / 3), ("words between the films", lower, False, 4, 10), ("words that wrap anew", phone, False, 4, 10),
             ("a turned phone, second film", phone, True, "two", 0.6), ("a lower window, second film", lower, False, "two", 0.6), after, ("words after both, narrow", narrow, False, 40, 10),
             gap, ("a gap before the second film, narrow", narrow, False, "gap", 0.4), ("a sheet half up", lower, False, "sheet", 0.5), ("the first words on the sheet, narrow", narrow, False, 16, 10), ("a big shrink near the end", ((1280, 1400), (1280, 500)), False, "two", 0.97), ("above every film", lower, False, "page", 300), ("words without a paragraph, narrow", narrow, False, "plain", 0.75), ("a drawing, narrow", narrow, False, "map", 0.3), ("a tall box with its words at the foot", lower, False, "foot", 0.2))
    wrong = []

    def expect(name, now, start, sound=True):
        if abs(now - start) > 0.02 or not sound:
            wrong.append(f"{name}: from {start:.3f} to {now:.3f}")

    with _films(browser, tmp_path) as page:
        # Safari never holds the words by itself. Chrome does, and the two must not add up. A scene can also be a bar that shows how much of the page has been read: there the words count.
        for anchor, begin, end, played in (("none", "", "", cases), ("auto", "", "", cases[:6]),
                                           ("none", "play('text'); document.querySelector('header').style.cssText = 'position: sticky; top: 0; z-index: -1'", "stop.text(); document.querySelector('header').style.cssText = ''", (after, gap)),
                                           ("none", "stop.one(); play('main'); play('one')", "stop.main()", (turned,)), ("none", "play('body')", "stop.body()", (("the very top", lower[::-1], False, "page", 0),)),
                                           ("none", "two.style.display = 'none'", "two.style.display = ''", (turned,)), ("none", "two.style.marginTop = '900px'", "two.style.marginTop = ''", (("a gap longer than the screen", lower, False, "gap", 8.5),)),
                                           ("none", "sheet.style.cssText = 'max-width: 40%; margin-left: 0'", "sheet.style.cssText = ''", (("words beside the middle", narrow, False, 40, 10),))):
            page.evaluate(f"() => {{ document.documentElement.style.overflowAnchor = '{anchor}'; {begin}; }}")
            for name, sizes, touch, where, how in played:
                start = _at(page, where, how, sizes[0], touch)
                for size in sizes[::-1]:
                    now, scripted, drawn, astray = _rest(page, size, where, touch)
                    expect(f"{name} at {size}, overflow-anchor {anchor}, {begin}, {scripted} scrolls by script, {astray:.3f} astray, drawn {drawn}", now, start,
                           scripted <= 1 and astray < 0.02 and (where not in ("one", "two") or drawn and abs(drawn[0] - start) < 0.02 and tuple(drawn[1:]) == (*size, size[1])))
            page.evaluate(f"() => {{ {end}; }}")
        # A reader who goes on as soon as the window has changed is followed in the next frame.
        _at(page, "one", 0.4)
        page.evaluate("() => { window.next = new Promise(done => addEventListener('resize', () => requestAnimationFrame(() => { put('one', 0.7); requestAnimationFrame(() => done(drawn.one[0])); }), { once: true })); }")
        _rest(page, lower[1], "one")
        expect("a reader who goes on at once", page.evaluate("() => next"), 0.7)
        # What comes late above the reader moves them, and that is where they are when the window changes. A film far away waits until it comes near.
        _at(page, "one", 0.4)
        far = page.evaluate("() => { document.querySelector('header').style.paddingBottom = '400px'; return drawn.two; }")
        start, now = (_rest(page, size, "one")[0] for size in lower)
        expect("a title that grows late", now, start, start < 0.36 and page.evaluate("() => { document.querySelector('header').style.paddingBottom = ''; return drawn.two; }") == far)
        # A menu gives scrolling back, which brings the scrollbar, and jumps to its link at once: the window has not changed.
        _at(page, 4, 10)
        start = page.evaluate("() => { Object.defineProperty(document.documentElement, 'clientWidth', { value: 1265, configurable: true }); put('one', 0.7); return seen('one'); }")
        now, scripted, drawn, _ = _rest(page, lower[0], "one")
        expect(f"a jump that a scrollbar comes with, drawn {drawn}", now, start, not scripted and abs(drawn[0] - start) < 0.01)
        page.evaluate("() => { delete document.documentElement.clientWidth; }")
        # Behind an open dialog no words can be found, and a page may swap them for others: then the end of the film stays as far away as it was.
        page.evaluate("() => ask.showModal()")
        start = _at(page, 40, 10)
        expect("words behind a dialog", _rest(page, lower[1], 40)[0], start)
        page.evaluate("() => ask.close()")
        start = _at(page, 44, 10)
        page.evaluate("() => addEventListener('resize', () => { const twin = lines[44].cloneNode(true); lines[44].replaceWith(twin); lines[44] = twin; }, { once: true })")
        expect("words made anew", _rest(page, lower[1], 44)[0], start)
        # The window and the page get their new size one frame apart. A film that is as long in every window, and alone on its page, still has to be drawn for the new size. One that gets shorter ends above the reader for a moment.
        for first, where, how, long, wide in (("window", "one", 0.9, "", 560), ("window", "one", 0.5, "9000px", 1280), ("window", 40, 10, "", 560), ("page", "one", 0.9, "1000vh", 560), ("page", "one", 0.5, "", 560), ("page", 40, 10, "", 560)):
            page.evaluate("long => { one.style.height = long; for (const other of document.querySelectorAll('header, article, #two, footer')) other.style.display = long && 'none'; }", long)
            start = _at(page, where, how)
            page.evaluate("first => apart(first)", first)
            now, scripted, drawn, astray = _rest(page, (wide, 500), where)
            expect(f"{where} {long}, the {first} first, {scripted} scrolls by script, {astray:.3f} astray, drawn {drawn}", now, start, scripted <= 1 and (drawn is None or drawn[3] == 500 and astray < 0.02))
        # A jump that comes with the window's new size, before the page has it, is the reader's: they stay in the film they went to.
        _at(page, "one", 0.4)
        page.evaluate("() => { apart('window'); addEventListener('resize', () => put('two', 0.5), { once: true }); }")
        share = _rest(page, (560, 500), "two")[0]
        expect(f"a jump while only the window has its new size, to {share:.3f} of the second film", 0 < share < 1, True)
        # A pinch shows less of a page than it is laid out for, and the film stays where it is. A phone whose toolbar has gone shows more: the second film is over as the sheet comes into view, not after it.
        start = _at(page, "one", 0.4)
        expect("a film under a pinch", page.evaluate("async () => { for (const [key, value] of [['innerWidth', 640], ['innerHeight', 400]]) Object.defineProperty(window, key, { value, configurable: true }); return (await rest(640, 400, 'one'))[2][0]; }"), start)
        over = page.evaluate("async () => { for (const [key, value] of [['innerWidth', 1280], ['innerHeight', 910]]) Object.defineProperty(window, key, { value, configurable: true }); put('sheet', 1); return (await rest(1280, 910, 'two'))[2]; }")
        expect(f"the end of the second film, drawn {over}", over[0], 1)
    # Without a doctype the browser asks another element for the size of the window.
    with _films(browser, tmp_path, FILMS.removeprefix("<!doctype html>")) as page:
        _at(page, "one", 0.4)
        now, _, drawn, _ = _rest(page, lower[1], "one")
        expect(f"without a doctype, drawn {drawn}", now, 0.4, abs(drawn[0] - 0.4) < 0.02)
    assert not wrong, "\n".join(wrong)


def test_a_film_that_the_reader_jumps_past_is_drawn_to_its_end(browser, tmp_path):
    # A link, a reload and the End key take the reader there in one step, and a page may have its colours from the film.
    with _films(browser, tmp_path) as page:
        for where, how, drawn in (("one", 0.4, [0.4, 0]), ("foot", 0.2, [1, 1]), ("two", 0.5, [1, 0.5]), ("page", 0, [0, 0])):
            _at(page, where, how)
            assert page.evaluate("() => [drawn.one[0], drawn.two[0]]") == pytest.approx(drawn, abs=0.01), where
        # A window that changes draws no film out of reach: not in a frame where the page still has its old size, nor in the two where an app shows the page at its old place, here in the middle of the first film, and it grows meanwhile.
        page.evaluate("() => { document.documentElement.style.overflowAnchor = words.style.maxWidth = 'none'; }")
        for first, film, end, where, how, before, after in (("window", "two", 0, "one", 0.9, (1280, 1400), (560, 500)), ("page", "one", 1, 6, 10, (1280, 500), (390, 844))):
            _at(page, where, how, before)
            drawn = page.evaluate("film => drawn[film]", film)
            page.evaluate("first => { apart(first); addEventListener('scroll', () => plain.append(document.createElement('hr')), { once: true }); }", first)
            _rest(page, after, where)
            assert drawn[0] == end and page.evaluate("film => drawn[film]", film) == drawn, (first, film)
        # A link that brings a phone's toolbar back, and a reload, draw each film once and in the order they stand in: the last has the last word on a colour.
        _at(page, "one", 0.8)
        jumped, reloaded = page.evaluate("""async () => {
          const frames = async n => { while (n--) await new Promise(requestAnimationFrame); }, order = [], names = ['one', 'two'], end = () => names.forEach(name => stop[name]());
          const begin = () => names.forEach(name => { stop[name] = scene(window[name], p => order.push(name, p)); });
          end(); begin(); await frames(3); order.length = 0; Object.defineProperty(window, 'innerHeight', { value: 750, configurable: true }); put('sheet', -.1); await frames(12); const jumped = order.splice(0);
          end(); await frames(2); begin(); await frames(12); return [jumped, order]; }""")
        assert jumped == reloaded == ["one", 1, "two", 1]


def test_a_page_that_grows_under_a_finger_is_not_scrolled(browser, tmp_path):
    # The browser inside an app takes its toolbar away while the finger scrolls, and every `vh` grows.
    with _films(browser, tmp_path) as page:
        page.evaluate("() => { document.documentElement.style.overflowAnchor = 'none'; document.querySelector('header').style.height = '700px'; }")
        for where, how in (("one", 0.4), (4, 10)):
            _at(page, where, how, (390, 700), touch=True)
            page.evaluate("() => { const line = document.querySelectorAll('p')[4]; window.trail = []; window.following = true; (function follow() { if (following) requestAnimationFrame(follow); trail.push([drawn.one[0], line.getBoundingClientRect().top + scrollY, innerHeight, scrollY]); })(); }")
            for step in range(25):
                page.call("Input.dispatchTouchEvent", {"type": "touchMove" if step else "touchStart", "touchPoints": [{"x": 200, "y": 600 - 12 * step}]})
                if step in (8, 16):
                    page.evaluate("() => apart('page')")
                    page.viewport(390, 700 + 30 * step // 8, touch=True)
                if step > 1:  # A finger that rested longer would select the words.
                    page.frame()
            browser.listen(0.2)  # A finger that lifts while it moves would send the page on.
            page.call("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            scripted = _rest(page, (390, 760), where, touch=True)[1]
            trail = page.evaluate("() => { following = false; return trail; }")
            assert scripted == 0 and trail[-1][2] == 760 and abs(trail[-1][3] - trail[0][3] - 280) < 20, (where, scripted, trail[0], trail[-1])  # The page goes as far as the finger does after its first pixels.
            assert all(after[0] >= before[0] for before, after in zip(trail, trail[1:])), (where, trail[0], trail[-1])  # The film never runs back,
            assert max(line for _, line, *_ in trail) - min(line for _, line, *_ in trail) < 1, (where, trail[0], trail[-1])  # and the words follow the finger alone.
        _at(page, "one", 0.4, (390, 760), touch=True)
        now, scripted, drawn, _ = _rest(page, (760, 390), "one", touch=True)
        assert abs(now - 0.4) < 0.01 and scripted <= 1 and drawn[1:] == [760, 390, 390]  # A turned phone measures the film anew.
        assert page.evaluate("() => [one.offsetHeight, one.style.cssText]") == [3900, "min-height: 9px;"]
        page.evaluate("() => { one.style.minHeight = '8px'; }")  # What the page sets itself from then on stays.
        start = _at(page, "map", 0.9, (390, 760), touch=True)
        assert page.evaluate("() => one.style.cssText") == "min-height: 8px;"
        # A keyboard makes the window lower. The films shrink with it for a moment, and the page ends above the reader.
        now, scripted, *_ = _rest(page, (390, 700), "map", touch=True)
        assert abs(now - start) < 0.002 and scripted <= 1
        # In a short film a toolbar alone changes how far the reader is. Once it is back, a turn starts from there.
        page.evaluate("() => { one.style.height = '120vh'; for (const box of document.querySelectorAll('header, footer, #two, #two ~ *')) box.style.display = 'none'; }")
        _rest(page, (760, 390), "one", touch=True)
        _at(page, "one", 0.5, (390, 700), touch=True)
        there, back, turned = (_rest(page, size, "one", touch=True)[0] for size in ((390, 760), (390, 700), (760, 390)))
        assert there > 0.8 and abs(back - 0.5) < 0.01 and abs(turned - 0.5) < 0.02, (there, back, turned)
        # At the very end of the page a longer window leaves nothing to go back to.
        for high in (760, 700):
            _rest(page, (390, high), "page", touch=True)
        page.evaluate("() => put('page', 99999)")
        assert [_rest(page, (390, high), "page", touch=True)[1] for high in (700, 760)] == [0, 0]


def test_a_section_stays_as_long_as_it_was_only_while_its_scene_plays(browser, tmp_path):
    with _films(browser, tmp_path, broken=3) as page:
        dress = page.evaluate("() => two.style.cssText")

        def size(high):
            _rest(page, (390, high), "one", touch=True)
            return page.evaluate("() => [one.offsetHeight, one.style.minHeight, two.offsetHeight, two.scrollHeight, two.style.cssText]")

        page.evaluate("() => { one.style.height = '7000px'; }")  # A section that is as long in every window is left alone.
        assert [size(high)[:2] for high in (760, 700)] == [[7000, "9px"]] * 2
        page.evaluate("() => { one.style.height = ''; }")
        assert size(700) == [7000, "9px", 4900, 4900, dress]
        # What is in the second section makes it as long as it is: kept shorter its film would lie over the words, and kept longer it would end in a gap.
        assert size(760) == [7000, "7000px", 5200, 5200, dress] and size(700) == [7000, "7000px", 4900, 4900, dress] and size(760) == [7000, "7000px", 5200, 5200, dress]
        page.evaluate("() => { two.style.display = 'none'; }")  # A section that is not shown has no length to keep.
        assert [size(high)[4] for high in (760, 700, 760)] == [f"{dress} display: none;"] * 3
        page.evaluate("() => { two.style.display = ''; }")
        _at(page, 4, 10, (390, 760), touch=True)
        page.evaluate("() => { stop.one(); stop.two(); }")
        assert size(760) == [7600, "9px", 5200, 5200, dress] and size(700) == [7000, "9px", 4900, 4900, dress]
        # A scene that begins later, in another window or in the same one, starts from where the reader is by then, and one that has stopped holds nobody any more.
        for _ in range(2):
            start = _at(page, 40, 10)
            page.evaluate("() => { document.documentElement.style.overflowAnchor = 'none'; play('one'); play('two'); }")
            for high, scrolls in ((800, 0), (500, 1), (800, 1)):
                now, scripted, *_ = _rest(page, (1280, high), 40)
                assert scripted == scrolls and abs(now - start) < 0.01
            page.evaluate("() => { stop.one(); stop.two(); }")
        page.evaluate("() => { play('one'); play('two'); }")
        _at(page, "one", 0.4, (1280, 500))
        page.evaluate("() => stop.one()")
        assert [_rest(page, (1280, high), "one")[1] for high in (500, 800)] == [0, 0]
        # A scene without a section of its own, or one that breaks, lets go of it and leaves the others running.
        page.evaluate("() => { for (const none of [null, document.querySelectorAll('section')]) scene(none, () => {}); scene(one, p => { if (p > .5) throw new Error('broken on purpose'); }); }")
        assert size(700)[0] == 7000 and size(760)[0] == 7000
        _at(page, "one", 0.6, (390, 760), touch=True)
        assert size(760)[:2] == [7600, "9px"]
        start = _at(page, "two", 0.5, (390, 760), touch=True)
        page.evaluate("() => play('main')")  # A scene that begins while the page stands still is drawn as far as it is by then.
        main, _, drawn, _ = _rest(page, (390, 760), "main", touch=True)
        assert abs(page.evaluate("() => drawn.two[0]") - start) < 0.01 and abs(drawn[0] - main) < 0.01


def test_the_kit_flies_a_camera_through_pictures_inside_each_other(browser, tmp_path):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour in (("red", "#c02010"), ("blue", "#1020c0"), ("green", "#10a030"), ("far", "#1020c0")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{position:relative;width:600px;height:400px}#tag{position:absolute;width:100px}</style>
      <div id=box><img src=red.png alt="" width=600 height=400></div><b id=tag>x</b><div id=gone style="width:90px;height:60px"></div><div id=aside style="position:absolute;left:0;top:420px;width:150px;height:100px"></div><script type=module>import { take, flight } from './take.js';
      if (location.hash === '#flat') { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return kind === 'webgl2' ? null : real.call(this, kind, ...more); }; }
      const pictures = { red: { src: 'red.png', in: 'blue', spot: [.4, .4, .2], metres: 2, cut: [0, 0, 1, .75] }, blue: { src: 'blue.png', in: 'far', spot: [.4, .4, .2] }, far: { src: 'far.png' }, green: { src: 'green.png', over: 'red', grows: [0, .5] } }, path = () => [[0, { in: 'red' }], [1, { in: 'blue' }]];
      window.turns = 0; window.way = [0, .5, 1].map(flight([.2, .5, .01], [.8, .5, .02])); window.live = await take(box, { pictures, path, grain: 0, sway: 0, each: now => { turns++; now.show.red = window.first ? now.show.red : 0; now.pin(tag, 'red', [0, 0], [.5, 0]); } });
      const shot = box.querySelector('canvas'), pen = document.createElement('canvas').getContext('2d'); if (shot) pen.drawImage(shot, 300, 200, 1, 1, 0, 0, 1, 1); window.first = [...pen.getImageData(0, 0, 1, 1).data]; live.show.red = 1;
      window.row = await take(aside, { pictures: { a: { src: 'red.png' }, b: { src: 'blue.png', beside: 'a' }, c: { src: 'green.png', beside: 'b' } }, path: () => [[0, { in: 'a', at: [0, .5], width: 1 }], [1, { in: 'c', at: [1, .5], width: 1 }]], grain: 0, sway: 0 });
      window.none = await take(gone, { pictures: { a: { src: 'missing.png' } }, path: () => [[0, { in: 'a' }], [1, { in: 'a' }]] }); window.ready = 1;</script>""", encoding="utf-8")

    def at(page, place, show=0):
        page.evaluate("async (at, show) => { live.at = at; live.show.green = show; for (const from = turns; turns < from + 3; ) await new Promise(requestAnimationFrame); }", place, show)
        browser.listen(0.7)
        return page.evaluate("""() => { const spot = tag.getBoundingClientRect(); return [live.metres(), live.width('red'), spot.left, spot.width].map(v => Math.round(v * 10) / 10); }"""), dots(browser, page.capture(), [40, 200], [300, 200], [560, 200])

    red, blue, green = (lambda dot: dot[0] > 120 > 60 > dot[2]), (lambda dot: dot[2] > 120 > 60 > dot[0]), (lambda dot: dot[1] > 120 > 60 > dot[0])
    for address in ("index.html", "index.html#flat"):
        page = browser.page()
        try:
            page.viewport(800, 600)
            with FORGE.design._site(tmp_path) as root:
                page.open(f"{root}/{address}")
                way, none = page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return [way, window.none]; }")
                assert way[0] == pytest.approx([0.2, 0.5, 0.01]) and way[2] == pytest.approx([0.8, 0.5, 0.02]) and 0.2 < way[1][0] < 0.8 and way[1][2] > 0.1  # It rises to cross.
                drawn = page.evaluate("() => !!box.querySelector('canvas')")
                assert none is None  # Without its first picture there is nothing to draw.
                assert not drawn or blue(page.evaluate("() => window.first"))  # What `each` hides is hidden from the very first frame.
                asked = "() => performance.getEntriesByType('resource').some(one => one.name.endsWith('far.png'))"
                close = at(page, 0)
                assert not page.evaluate(asked)  # What lies further along the way waits for the first step.
                if drawn:
                    page.evaluate("() => { live.at = 1; }")
                    assert until(browser, lambda: page.evaluate("() => live.metres() > 9"))  # It waits where it was until the picture has come.
                far = at(page, 1)
                assert page.evaluate(asked) is drawn
                assert close[0] == [2, 600, 0, 300] and all(red(dot) for dot in close[1]), close
                assert far[0] == [10, 120, 240, 60] and blue(far[1][0]) and blue(far[1][2]) and red(far[1][1]) is drawn, far
                if drawn:  # The lowest quarter was cut away, and a picture that does not show leaves the wider one.
                    assert blue(dots(browser, page.capture(), [300, 235])[0])
                    page.evaluate("() => { live.show.red = 0; }")
                    assert blue(at(page, 1)[1][1])
                    page.evaluate("() => { live.show.red = 1; }")
                    at(page, 1, 1)
                    assert all(dot[0] < 60 for dot in dots(browser, page.capture(), [242, 190], [244, 190], [246, 190]))  # Nothing of the red shines through the green's soft edge.
                at(page, 1)
                assert page.evaluate("() => { live.go({ in: 'red' }); return live.moving(); }")
                assert until(browser, lambda: page.evaluate("() => !live.moving() && Math.round(live.width('red')) === 600"))
                # It stays where a click took it: the last of a smoothed scroll does not count. Read on, it flies back to its path without a jump.
                assert at(page, 0.995)[0][1] == 600
                # Sample the actual camera at equal time intervals. A slow runner can skip most of the 700 ms trip in one frame.
                flies, home = page.evaluate("""async () => {
                    const seen = [live.width('red')];
                    let now = performance.now(), flies = false;
                    performance.now = () => now;
                    try {
                        live.at = .9;
                        for (let frame = 0; frame < 30; frame++) {
                            await new Promise(requestAnimationFrame);
                            flies ||= live.moving();
                            seen.push(live.width('red'));
                            now += 1000 / 30;
                        }
                        return [flies, seen];
                    } finally {
                        delete performance.now;
                    }
                }""")
                assert home[0] == pytest.approx(600) and home[-1] < 200 and flies is drawn, home
                if drawn:
                    assert max(a / b for a, b in zip(home, home[1:])) < 1.6, home
                page.evaluate("() => { live.go({ in: 'far', width: 3 }); }")
                assert until(browser, lambda: page.evaluate("() => !live.moving() && live.width('far') >= 600 && live.width('far') < 610"))
                half, all_of_it = at(page, 0, 0.5)[1], at(page, 0, 1)[1]
                assert all(green(dot) for dot in all_of_it) and (not drawn or green(half[0]) and red(half[2])), half

                def edges():
                    return dots(browser, page.capture(), [3, 470], [146, 470])

                # Wait for both edges to finish drawing. Plain pictures cut to green at the midpoint.
                for place, colour in ((0, red), (0.5, blue if drawn else green), (1, green)):
                    page.evaluate("place => { row.at = place; }", place)
                    assert until(browser, lambda: all(colour(dot) for dot in edges())), (place, edges())
                # Stopped, it leaves the box as it was, also where plain pictures stood in for the canvas.
                assert page.evaluate("() => { row.stop(); live.stop(); return [box, aside].map(one => [...one.children].map(child => child.localName)); }") == [["img"], []]
        finally:
            page.close()


def test_the_kit_gets_over_what_goes_wrong(browser, tmp_path):
    """A lost picture, a browser that takes its memory back, a page drawn on a server, a scene with one step: each leaves the rest of the page as it was."""
    for name in ("scene.js", "still.js", "gather.js"):
        (tmp_path / name).write_bytes((ROOT / "skills/design/kit" / name).read_bytes())
    for name, colour in (("red", "#c02010"), ("blue", "#1020c0")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "worker.js").write_text("import('./scene.js').then(kit => postMessage([kit.calm, kit.mix(0, 2, .5)]), error => postMessage(error.message))", encoding="utf-8")
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}.box{width:300px;height:200px}.box img{width:100%;height:100%;object-fit:cover}#heap{height:150px}</style>
      <div class=box id=a><img src=red.png alt=""></div><div class=box id=b><img src=red.png alt=""></div><div class=box id=c><img src=red.png alt=""></div><div id=heap><i class=here style="display:block;height:140px"></i></div><p id=one>1</p><p id=two>2</p>
      <script type=module>import { along, span, steps } from './scene.js'; import { still } from './still.js'; import { gather } from './gather.js';
      window.server = await new Promise(done => { new Worker('worker.js', { type: 'module' }).onmessage = event => done(event.data); });
      window.sums = [span(.3, .3, .3), span(.4, .3, .3), span(.2, .3, .3), along(.5, [[.5, 7]])]; steps([one, two], [0, .5], 1);
      window.lost = await still(a, { pictures: ['red.png', 'missing.png'] }); window.flat = await still(b, { depth: 'missing.png', grain: 0, moving: false }); window.sea = await still(c, { pictures: ['red.png', 'blue.png'], grain: 0, moving: false });
      window.none = await gather(heap, { things: ['missing.png'], path: [[0, { heap: '.here' }], [1, { heap: '.here' }]] }); window.where = getComputedStyle(heap).position;
      window.some = await gather(heap, { things: ['missing.png', 'red.png'], path: [[0, { heap: '.here' }], [1, { heap: '.here' }]] }); if (sea) sea.at = 1; window.ready = 1;</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(400, 900)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html")
            server, sums, last = page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return [server, sums, two.style.opacity]; }")
            assert server == [False, 1] and sums == [0, 1, 0, 7] and last == "1"
            assert page.evaluate("() => [lost, a.querySelector('canvas'), none, where, getComputedStyle(heap).position, some.places.length, heap.querySelectorAll('canvas').length]") == [None, None, None, "static", "relative", 2, 1]
            if not page.evaluate("() => !!sea"):
                pytest.skip("this browser draws no WebGL 2")
            red, blue = (lambda dot: dot[0] > 150 > 60 > dot[2]), (lambda dot: dot[2] > 150 > 60 > dot[0])
            colours = lambda: dots(browser, page.capture(), [150, 100], [150, 300], [150, 500])
            browser.listen(0.5)
            first, second, third = colours()
            assert red(first) and red(second) and blue(third) and page.evaluate("() => !!flat && !!b.querySelector('canvas')")  # Without its map of depths a picture is only flat.
            page.evaluate("() => { window.lose = c.querySelector('canvas').getContext('webgl2').getExtension('WEBGL_lose_context'); lose.loseContext(); }")
            browser.listen(0.4)
            assert red(colours()[2])  # The photograph underneath stands in,
            page.evaluate("() => lose.restoreContext()")
            browser.listen(0.6)
            assert blue(colours()[2])  # and gives way again.
            assert len([text for text in page.problems() if "cannot be shown" in text]) == 4
    finally:
        page.close()


@pytest.mark.parametrize("calm", [False, True])
def test_a_camera_waits_for_a_late_picture_and_never_shows_an_empty_place(browser, tmp_path, calm):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour in (("red", "#c02010"), ("blue", "#1020c0"), ("green", "#10a030")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{width:600px;height:400px}</style><div id=box></div><script type=module>import { take } from './take.js';
      const context = HTMLCanvasElement.prototype.getContext, get = window.fetch, gate = new Promise(done => { window.arrive = done; }), pen = new OffscreenCanvas(3, 1).getContext('2d', { willReadFrequently: true });
      HTMLCanvasElement.prototype.getContext = function (kind, how) { return context.call(this, kind, { ...how, preserveDrawingBuffer: true }); }; // Every frame can be read back.
      window.attempts = 0;
      window.fetch = async src => {
        if (src === 'green.png') {
          if (++window.attempts <= 2) throw new Error('Temporary failure');
          await gate;
        }
        return get(src);
      };
      window.row = await take(box, { pictures: { a: { src: 'red.png' }, b: { src: 'blue.png', beside: 'a' }, c: { src: 'green.png', beside: 'b' } }, path: () => [[0, { in: 'a' }], [.5, { in: 'b' }], [1, { in: 'c' }]], grain: 0, sway: 0 });
      const canvas = box.querySelector('canvas'); window.frames_ = [];
      window.look = (height = .5) => { for (const i of [0, 1, 2]) pen.drawImage(canvas, [.02, .5, .98][i] * canvas.width, height * canvas.height, 1, 1, i, 0, 1, 1); const d = pen.getImageData(0, 0, 3, 1).data; return [0, 4, 8].map(i => [...d.slice(i, i + 3)]); };
      (function each() { requestAnimationFrame(each); if (window.began) window.frames_.push(window.look()); })();</script>""", encoding="utf-8")
    red, blue, green = (lambda dot: dot[0] > 120 > 60 > dot[2]), (lambda dot: dot[2] > 120 > 60 > dot[0]), (lambda dot: dot[1] > 120 > 60 > dot[0])
    page = browser.page()
    try:
        page.viewport(800, 600)
        page.media(still=calm)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html")

            def shows(colour):
                return until(browser, lambda: page.evaluate("() => !!window.look") and all(colour(dot) for dot in page.evaluate("() => look()")))

            assert shows(red)
            page.evaluate("() => { began = 1; row.at = .5; }")
            assert shows(blue)
            page.evaluate("() => { row.at = 0; }")
            assert shows(red)
            page.evaluate("() => { row.at = 1; }")  # A link far down the page: its picture has not come, though the one beside it has.
            browser.listen(0.6)
            assert all(red(dot) for dot in page.evaluate("() => look()"))
            page.evaluate("() => { box.style.width = '500px'; }")  # A canvas that changes its size loses its picture.
            browser.listen(0.6)
            assert all(red(dot) for dot in page.evaluate("() => look()"))
            for height in (0.02, 0.98):
                assert all(red(dot) for dot in page.evaluate("y => look(y)", height))
            assert until(browser, lambda: page.evaluate("() => attempts >= 3"))
            assert all(red(dot) for dot in page.evaluate("() => look()"))
            page.evaluate("() => { row.at = .5; }")
            assert shows(blue)
            for place in (0.6, 0.7, 0.8):  # Reading on, step by step: it goes no further than what is there.
                page.evaluate("at => { row.at = at; }", place)
                browser.listen(0.3)
            assert all(blue(dot) for dot in page.evaluate("() => look()"))
            page.evaluate("() => { row.at = 1; arrive(); }")
            assert shows(green)
            darkest = min((max(dot), frame) for frame in page.evaluate("() => frames_") for dot in frame)
            assert darkest[0] > 60, darkest
    finally:
        page.close()


def test_a_camera_shows_whole_views_only(browser, tmp_path):
    """A picture that has just come, a phone that is turned, an hour that changes, a first view without all of its pictures, a long street, a picture that comes back: no empty place, no wrong one, no cut."""
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour, size in (("red", "#c02010", (300, 200)), ("blue", "#1020c0", (300, 200)), ("green", "#10a030", (300, 200)), ("gold", "#d0a010", (300, 200)), ("wide", "#1020c0", (5400, 4))):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>', size))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{position:relative}</style><div id=box></div><script type=module>import { take } from './take.js';
      const context = HTMLCanvasElement.prototype.getContext, get = fetch, later = setTimeout, gates = {}, asked = {}, made = WebGL2RenderingContext.prototype.generateMipmap, pen = new OffscreenCanvas(8, 3).getContext('2d', { willReadFrequently: true });
      HTMLCanvasElement.prototype.getContext = function (kind, how) { return context.call(this, kind, { ...how, preserveDrawingBuffer: true }); }; // Every frame can be read back.
      WebGL2RenderingContext.prototype.generateMipmap = function (target) { came++; made.call(this, target); };
      window.setTimeout = (run, wait) => later(run, wait / 50); const tick = performance.now.bind(performance); let came, turns, live, canvas, skipped = 0, stopped = 0; performance.now = () => (stopped || tick()) + skipped;
      const hold = src => { gates[src] = {}; gates[src].open = new Promise(done => { gates[src].come = done; }); }, come = src => gates[src].come();
      window.fetch = async src => { asked[src] = (asked[src] ?? 0) + 1; if (gates[src]?.drops) { gates[src].drops = false; throw new TypeError('Dropped'); } await gates[src]?.open; return get(src); };
      const until = async holds => { for (const end = Date.now() + 60000; !holds() && Date.now() < end; ) await new Promise(requestAnimationFrame); }, drawn = () => { const from = turns; return until(() => turns > from + 6); }, settled = async () => { await drawn(); skipped += 1000; await drawn(); }; // Every fade is over by then.
      const shades = { red: [192, 32, 16], blue: [16, 32, 192], green: [16, 160, 48], gold: [208, 160, 16], black: [0, 0, 0] }, far = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
      // The colours on the screen, from its upper left corner on, or nothing as long as the camera hides.
      const look = () => { if (canvas.style.visibility) return 'nothing'; for (let i = 0; i < 24; i++) pen.drawImage(canvas, (.02 + .96 * (i % 8) / 7) * canvas.width, [.02, .5, .98][i >> 3] * canvas.height, 1, 1, i % 8, i >> 3, 1, 1);
        const d = pen.getImageData(0, 0, 8, 3).data; return [...new Set(Array.from({ length: 24 }, (_, i) => Object.keys(shades).sort((a, b) => far(shades[a], d.slice(i * 4, i * 4 + 3)) - far(shades[b], d.slice(i * 4, i * 4 + 3)))[0]))].join(' '); };
      const start = async (size, pictures, path, each = () => {}) => { live?.stop(); box.style.cssText = size; came = turns = 0; live = await take(box, { pictures, path: () => path, each: now => { turns++; each(now); }, grain: 0, sway: 0 }); canvas = box.querySelector('canvas'); };
      const red = { src: 'red.png' }, cup = { src: 'red.png', in: 'table', spot: [.3, .3, .4] };
      window.scenes = {
        async landed() { // Its clock stands still, so nothing has had the time to fade in.
          hold('green.png'); await start('width:300px;height:200px', { a: red, b: { src: 'green.png', beside: 'a' } }, [[0, { in: 'a', width: .5 }], [1, { in: 'b', width: .5 }]]);
          await until(() => asked['green.png'] || (live.at += .01) > .5); stopped = tick(); come('green.png'); await until(() => came === 2); live.at = 1; await drawn(); const seen = look(); stopped = 0; return [seen]; },
        async turned() {
          hold('blue.png'); await start('width:300px;height:150px', { table: { src: 'blue.png' }, cup }, [[0, { in: 'cup', width: .45 }], [1, { in: 'table', width: .4 }]]);
          await drawn(); box.style.cssText = 'width:150px;height:300px'; await settled(); const seen = look(); come('blue.png'); await until(() => look() === 'blue red'); return [seen, look()]; },
        async hour() {
          hold('green.png?night'); await start('width:300px;height:200px', { table: { src: 'gold.png' }, cup, night: { src: 'green.png?night', over: 'cup' } }, [[0, { in: 'cup', width: .45 }], [1, { in: 'cup', width: .4 }]], now => { now.show.night = +(now.at > .5); now.show.cup = +(now.at <= .5); });
          live.at = .1; await until(() => came === 2); live.at = 1; await settled(); const seen = [look()]; box.style.width = '260px'; await settled(); seen.push(look()); come('green.png?night'); await until(() => look() === 'green'); return [...seen, look()]; },
        async first() {
          hold('green.png?seam'); gates['green.png?seam'].drops = true; await start('width:300px;height:200px', { a: red, b: { src: 'green.png?seam', beside: 'a' } }, [[0, { in: 'b', at: [0, .5], width: .8 }]]);
          await settled(); const seen = look(); come('green.png?seam'); await until(() => look() === 'red green'); return [seen, look()]; },
        async street() {
          const row = ['red', 'blue', 'green', 'gold', 'red', 'blue', 'green', 'gold'].map((name, i) => [`house${i}`, { src: `${name}.png?${i}`, ...(i && { beside: `house${i - 1}` }) }]); hold('green.png?6');
          await start('width:480px;height:40px', Object.fromEntries(row), [[0, { in: 'house0', width: .9 }], [1, { in: 'house4', at: [0, .5], width: 8 }]]);
          await drawn(); live.at = 1; await until(() => came === 7); await settled(); const seen = look(); come('green.png?6'); await until(() => look() === 'red blue green gold'); return [seen, look()]; },
        async back() { // The wide one fills the memory, so the cup is dropped as soon as nobody sees it, and fetched again. While the clock stands still it has not begun to fade in.
          // Nor would a camera that has rested for as long as a slow computer takes to get here draw again without that nudge.
          await start('width:300px;height:200px', { table: { src: 'gold.png' }, cup: { ...cup, src: 'red.png?cup' }, far: { src: 'wide.png', in: 'table', spot: [.8, .8, .1] } }, [[0, { in: 'cup', width: .45 }], [1, { in: 'far', width: .45 }]]);
          await until(() => came === 2); live.at = 1; await until(() => look() === 'blue'); hold('red.png?cup'); live.at = 0; await until(() => asked['red.png?cup'] === 2 && look() === 'gold'); const before = came; stopped = tick(); live.at = .001; come('red.png?cup'); await until(() => came > before); await drawn(); const seen = look(); stopped = 0; await until(() => look() === 'red'); return [seen, look()]; } };</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(800, 600)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html")
            for scene, seen in {"landed": ["green"], "turned": ["red", "blue red"], "hour": ["red", "red", "green"], "first": ["nothing", "red green"], "street": ["red", "red blue green gold"], "back": ["gold", "red"]}.items():
                assert page.evaluate("scene => scenes[scene]()", scene) == seen, scene
    finally:
        page.close()


@pytest.mark.parametrize("early", [False, True], ids=["after-first-paint", "before-first-paint"])
def test_without_webgl_a_late_picture_fades_in_over_the_last_one(browser, tmp_path, early):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    pictures = {name: painted(browser, f'<div style="height:200px;background:{colour}"></div>') for name, colour in (("red", "#c02010"), ("green", "#10a030"))}
    (tmp_path / "red.png").write_bytes(pictures["red"])
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{width:600px;height:400px}#phone{position:relative;width:200px;height:100px}</style><div id=box></div><div id=phone></div><script type=module>import { take } from './take.js';
      const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return kind === 'webgl2' ? null : real.call(this, kind, ...more); };
      window.dim = 0; (function each() { requestAnimationFrame(each); if (box.lastChild?.style.background && +getComputedStyle(box.querySelector('div img')).opacity < 1) dim++; })();
      window.row = await take(box, { pictures: { a: { src: 'red.png' }, b: { src: 'green.png', beside: 'a' } }, path: () => [[0, { in: 'a', width: .8 }], [.5, { in: 'b', at: [0, .5], width: .8 }], [1, { in: 'b', width: .8 }]] }); if (location.hash === '#early') row.at = 1;
      window.cup = await take(phone, { pictures: { table: { src: 'green.png' }, cup: { src: 'red.png', in: 'table', spot: [.3, .3, .4] } }, path: () => [[0, { in: 'cup', width: .45 }]] });</script>""", encoding="utf-8")
    red, green = (lambda dot: dot[0] > 120 > 60 > dot[2]), (lambda dot: dot[1] > 120 > 60 > dot[0])
    page = browser.page()
    try:
        page.viewport(800, 700)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html" + ("#early" if early else ""))
            shows = lambda width: dots(browser, page.capture(), *([x, y] for x in (4, width - 4) for y in (4, 394)))
            upright = lambda: dots(browser, page.capture(), [50, 404], [50, 500], [50, 596])
            assert until(browser, lambda: page.evaluate("() => !!window.cup") and all(red(dot) for dot in [*shows(600), *dots(browser, page.capture(), [100, 404], [100, 496])]))
            assert page.evaluate("() => dim") == 0  # The first one is there at once, or it would come up from black.
            page.evaluate("() => { row.at = .5; phone.style.cssText = 'width:100px;height:200px'; }")  # Its picture is not there yet, and is asked for again.
            browser.listen(0.8)
            assert all(red(dot) for dot in [*shows(600), *upright()])
            page.evaluate("() => { box.style.width = '500px'; }")
            browser.listen(0.3)
            assert all(red(dot) for dot in shows(500))
            (tmp_path / "green.png").write_bytes(pictures["green"])
            seen = []
            assert until(browser, lambda: seen.append(shows(500)) or [green(dot) for dot in seen[-1]] == [False, False, True, True])  # Both sides of a seam, and no line between them.
            assert page.evaluate("() => { const [a, b] = [...box.querySelectorAll('img')].map(image => image.getBoundingClientRect()); return a.right - b.left; }") > 0.5
            assert until(browser, lambda: all(green(dot) for dot in upright()))
            page.evaluate("() => { row.at = 1; }")
            assert until(browser, lambda: seen.append(shows(500)) or all(green(dot) for dot in seen[-1]))
            assert min(max(dot) for shot in seen for dot in shot) > 60, seen
    finally:
        page.close()


@pytest.mark.parametrize("address", ["index.html", "index.html#flat"])
def test_a_reader_without_a_network_gets_the_pictures_once_it_is_back(browser, tmp_path, address):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour in (("red", "#c02010"), ("green", "#10a030")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}div{width:300px;height:200px}</style><div id=one></div><div id=two></div><script type=module>import { take } from './take.js';
      if (location.hash === '#flat') { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return kind === 'webgl2' ? null : real.call(this, kind, ...more); }; }
      const later = setTimeout; window.setTimeout = (run, wait) => later(run, wait / 50); // It is patient, the test is not.
      window.refused = 0; addEventListener('error', () => refused++, true); const get = fetch; window.fetch = async (...asked) => { const got = await get(...asked); refused += !got.ok; return got; };
      window.takes = []; for (const [box, src] of [[one, 'missing.png'], [two, 'green.png']]) takes.push(await take(box, { pictures: { a: { src: 'red.png' }, b: { src, beside: 'a' } }, path: () => [[0, { in: 'a', width: .5 }], [1, { in: 'b', width: .5 }]], grain: 0, sway: 0 }));</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(400, 500)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/{address}")
            asked = lambda name: sum(event["request"]["url"].endswith(name) for event in page.events("Network.requestWillBeSent"))
            network = lambda there: page.call("Network.emulateNetworkConditions", {"offline": not there, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1})
            corners = lambda: dots(browser, page.capture(), [3, 203], [296, 396])
            assert until(browser, lambda: page.evaluate("() => window.takes?.length === 2"))
            page.evaluate("() => { takes[0].at = 1; }")
            assert until(browser, lambda: page.evaluate("() => refused") == 5)  # The server says that it is not there.
            network(False)
            page.evaluate("() => { takes[1].at = 1; }")
            assert until(browser, lambda: asked("green.png") > 7) and all(dot[0] > 120 > 60 > dot[2] for dot in corners())
            # A device can say that it is back just before the first request gets through.
            page.evaluate("() => { let asked = 0; Object.defineProperty(navigator, 'onLine', { get: () => !asked++ }); }")
            before = asked("green.png")
            assert until(browser, lambda: asked("green.png") > before + 2)
            network(True)
            assert until(browser, lambda: all(dot[1] > 120 > 60 > dot[0] for dot in corners())) and asked("missing.png") == 5
    finally:
        page.close()


def test_a_camera_survives_lost_pictures_and_never_shows_its_edge(browser, tmp_path):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour in (("red", "#c02010"), ("green", "#10a030")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0;background:#fff}.box{position:relative;width:300px;height:200px}#tag{position:absolute;left:3px}</style>
      <div class=box id=a></div><div class=box id=b></div><div class=box id=c style="display:none"></div><div class=box id=d><b id=tag>x</b></div><div class=box id=e></div><script type=module>import { take } from './take.js';
      if (location.hash === '#flat') { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return kind === 'webgl2' ? null : real.call(this, kind, ...more); }; }
      const quiet = { grain: 0, sway: 0 }, red = { src: 'red.png' }, there = [[0, { in: 'red' }], [1, { in: 'red' }]], later = setTimeout; let n = 0;
      window.again = []; window.setTimeout = (run, wait) => wait < 2000 ? later(run, wait) : again.push(run); // A second try waits for the word of the test.
      window.takes = {
        late: await take(a, { ...quiet, pictures: { red, late: { src: 'late.png', in: 'red', spot: [.25, .25, .5] } }, path: () => [[0, { in: 'red' }], [1, { in: 'late' }]] }),
        lean: await take(b, { grain: 0, sway: .05, pictures: { red }, path: () => [[0, { in: 'red', width: 3 }, .2]] }),
        shut: await take(c, { ...quiet, pictures: { red }, path: () => there }),
        once: await take(d, { ...quiet, pictures: { red }, path: () => there, each: now => { now.pin(tag, 'red', [.5, .5], [.9, .5]); if (++n === 3) throw new Error('once'); } }),
        front: await take(e, { ...quiet, pictures: { red, green: { src: 'green.png', over: 'red', grows: [-8, .5] } }, path: () => there }) };
      takes.late.at = 1; takes.front.show.green = .5; window.ready = 1;</script>""", encoding="utf-8")
    red, green = (lambda dot: dot[0] > 120 > 60 > dot[2]), (lambda dot: dot[1] > 120 > 60 > dot[0])
    for address in ("index.html", "index.html#flat"):
        (tmp_path / "late.png").unlink(missing_ok=True)
        page = browser.page()
        try:
            page.viewport(400, 1000)
            with FORGE.design._site(tmp_path) as root:
                def opened(turn):
                    page.open(f"{root}/{address.replace('html', f'html?{turn}')}")
                    return page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return Object.values(takes).every(Boolean); }")

                assert opened(1) or opened(2), page.problems()  # A busy computer may lose a picture that is there. The kit does well to leave the page as it is then.
                drawn = page.evaluate("() => !!a.querySelector('canvas')")
                browser.listen(0.8)
                framed = lambda: all(red(dot) for dot in dots(browser, page.capture(), [2, 202], [297, 202], [2, 397], [297, 397]))
                assert not drawn or until(browser, framed)
                for _ in range(3):  # Leaning, swaying and asked for three times its width.
                    assert not drawn or framed()
                    browser.listen(0.5)
                front = lambda: [red(lost) and (not drawn or green(left) and red(right)) for lost, left, right in [dots(browser, page.capture(), [150, 100], [40, 700], [260, 700])]][0]
                assert until(browser, front)  # A picture that is lost never turns the screen black.
                (tmp_path / "late.png").write_bytes((tmp_path / "green.png").read_bytes())
                page.evaluate("() => { for (const run of again.splice(0)) run(); }")
                before = page.evaluate("() => { c.style.display = ''; return getComputedStyle(c.querySelector('canvas') ?? c).visibility; }")
                assert before == ("hidden" if drawn else "visible") and until(browser, lambda: red(dots(browser, page.capture(), [150, 500])[0]))  # One in a closed tab waits for its size.
                assert not drawn or until(browser, lambda: green(dots(browser, page.capture(), [150, 100])[0]))  # What was dropped on its way is asked for again.
                assert any("once" in text for text in page.problems())
                page.evaluate("() => { takes.once.go({ in: 'red', width: .5 }); }")
                assert until(browser, lambda: page.evaluate("() => !takes.once.moving() && Math.round(takes.once.width('red')) === 600"))
                assert page.evaluate("() => { const set = tag.style.transform; takes.once.stop(); return [!!set, tag.style.transform, tag.style.visibility]; }") == [True, "", ""]
        finally:
            page.close()


def test_the_kit_draws_solids_brings_them_in_and_lays_them_over_a_photograph(browser, tmp_path):
    (tmp_path / "draw.js").write_bytes((ROOT / "skills/design/kit/draw.js").read_bytes())
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0;background:#fff}#box{position:relative;width:600px;height:400px}#box i{position:absolute;inset:0;background:#c02010}#box i+i{background:#1020c0}</style>
      <div id=box><i id=first></i><i id=second></i></div><div id=aside style="width:750px;height:300px"></div><script type=module>import { block, draw, joined, pipe, plate, rect, tube, turned, wire } from './draw.js';
      // Volume by its faces: right only when every face is there once and looks outward. Then how many of its lines have a face on one side alone.
      const measure = one => { let sum = 0; const p = one.points; for (let i = 0; i < p.length; i += 9) { const [a, b, c] = [0, 3, 6].map(k => p.slice(i + k, i + k + 3)); sum += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; } return [sum, one.edges.length, one.edges.filter(e => e[12] === 2).length]; };
      window.solids = { block: block(2, 1, 3), wall: plate(rect(-2, 0, 4, 3), .5, [rect(-1.5, 0.5, 1, 1), rect(.5, .5, 1, 2)]), tube: tube(1, 2, 60), cone: turned([[1, 0], [0, 3]], 60), pipe: pipe([[0, 0, 0], [0, 2, 0], [3, 2, 0]], .1, 24), two: joined([[block(1, 1, 1)], [block(1, 1, 1), [3, 0, 0], [0, 45, 0]]]) };
      for (const name in solids) solids[name] = measure(solids[name]);
      try { plate(rect(0, 0, 2, 2), .1, [rect(1, 1, 2, .5)]); } catch (error) { window.wrong = error.message; }
      const parts = { wall: { shape: block(2, 2, .2), shadow: false }, lid: { shape: block(1, .2, 1), at: [0, 2, 0], comes: [.2, .6, [3, 2, 0], [0, 90, 0]] }, pane: { shape: block(.4, .4, .1), at: [0, 1, .2], comes: [.6, .8, [3, 1, 2], [0, 0, 0], [0, 0, 1]] }, rope: { shape: wire([[[0, 0, 0], [0, 1, 0]]]), show: 0 } };
      window.live = draw(box, { parts, photos: [first, second], path: () => [[0, { to: [0, 1, 0], turn: 0, tilt: 0, far: 10 }], [1, { to: [0, 1, 0], turn: 0, tilt: 0, far: 10 }]], lens: 30, tint: '#f5c32c', paper: '#eeeeee', drag: 40, says: 'A wall' });
      const near = { to: [0, 1, 0], turn: 0, tilt: 0, far: 10 }; window.wide = draw(aside, { parts: { wall: { shape: block(2, 2, .2) } }, photos: [first.cloneNode(), second.cloneNode()], path: () => [[0, near], [.5, { ...near, far: 20 }], [1, near]] });       window.hub = draw(document.body.appendChild(Object.assign(document.createElement('div'), { style: 'width:300px;height:200px' })), { parts: { axle: { shape: block(.2, .2, 2) }, cap: { shape: block(1, 1, .2), at: [0, 0, 1], apart: [0, 0, 2] }, nut: { shape: block(.3, .3, .2), at: [0, .5, 1], turn: [0, 90, 0], apart: [1, 0, 0] } }, path: () => [[0, { to: [0, 0, 0], turn: 90, tilt: 0, far: 12 }]] }); window.ready = 1;</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(800, 900)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html")
            solids, wrong = page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return [solids, window.wrong]; }")
            assert {name: [round(volume, 1), *lines] for name, (volume, *lines) in solids.items()} == {"block": [6, 12, 0], "wall": [4.5, 36, 0], "tube": [6.3, 180, 0], "cone": [3.1, 120, 0], "pipe": [0.2, solids["pipe"][1], 0], "two": [2, 24, 0]}, solids
            assert "crosses" in wrong
            if not page.evaluate("() => !!live"):
                pytest.skip("No WebGL 2 here")

            page.evaluate("() => { window.frames = async n => { while (n--) await new Promise(requestAnimationFrame); }; }")  # However long each of them takes.

            def at(ink, fill, place=0):
                page.evaluate("(ink, fill, at) => { Object.assign(live, { ink, fill, at }); return frames(3); }", ink, fill, place)
                return page.capture()

            wide = 400 / (2 * 10 * math.tan(math.radians(15)))  # Pixels for a metre at the distance the camera looks at.
            left, x = round(300 - wide * 10 / 9.9), page.evaluate("() => live.place([-1, 1, .1])[0]")
            assert x == pytest.approx(left, abs=1) and page.evaluate("() => ['role', 'aria-label'].map(name => live.canvas.getAttribute(name))") == ["img", "A wall"]
            # On a wider screen only the views of the photographs are cropped as these are; any other shows its whole height.
            metre = "at => { wide.at = at; return frames(3).then(() => wide.place([1, 1, 0])[0] - wide.place([0, 1, 0])[0]); }"
            assert [page.evaluate(metre, place) / (high / (2 * far * math.tan(math.radians(15)))) for place, high, far in ((0, 500, 10), (0.5, 300, 20), (1, 500, 10))] == pytest.approx([1, 1, 1], abs=0.01)
            red, blue, sheet, yellow = (lambda dot: dot[0] > 150 > 60 > dot[2]), (lambda dot: dot[2] > 150 > 60 > dot[0]), (lambda dot: min(dot) > 200), (lambda dot: dot[0] > 200 and dot[1] > 150 and dot[2] < 90)
            line = lambda picture: min(dots(browser, picture, *([left + off, 200] for off in (-1, 0, 1))), key=sum)
            photo, traced, half, paper, again, gone = at(0, 0), at(1, 0), at(1, .5), at(1, 1), at(1, 1.5), at(2, 2)
            assert red(dots(browser, photo, [300, 200])[0]) and red(dots(browser, photo, [left, 200])[0])
            assert red(dots(browser, traced, [300, 200])[0]) and any(yellow(dot) for dot in dots(browser, traced, *([left + off, 200] for off in (-1, 0, 1)))), left
            assert sheet(dots(browser, half, [260, 200])[0]) and red(dots(browser, half, [340, 200])[0]) and red(dots(browser, half, [590, 20])[0])
            assert sheet(dots(browser, paper, [300, 200])[0]) and max(line(paper)) < 90 and dots(browser, paper, [590, 20])[0] == [255, 255, 255]
            assert blue(dots(browser, again, [260, 200])[0]) and sheet(dots(browser, again, [340, 200])[0])
            assert blue(dots(browser, gone, [300, 200])[0]) and blue(dots(browser, gone, [left, 200])[0])
            # What comes in swings across, then down, and wears the tint until it has settled. A pane comes from the front.
            state = """at => new Promise(done => { live.at = at; requestAnimationFrame(() => requestAnimationFrame(() => done([live.held.join(), live.parts.lid.show, ...live.parts.lid.at, live.parts.lid.tint, live.parts.pane.at[2]].map(v => typeof v === 'number' ? Math.round(v * 100) / 100 : v)))); })"""
            assert page.evaluate(state, 0) == ["", 0, 3, 4, 0, 0, 2.2] and page.evaluate(state, 1) == ["", 1, 0, 2, 0, 0, 0.2]
            middle, late = page.evaluate(state, 0.4), page.evaluate(state, 0.55)
            assert middle[0] == "lid" and 0 < middle[2] < 1 and 3 < middle[3] < 4 and middle[5] == 1 and late[2] == 0 and 2 < late[3] < 2.3, (middle, late)
            near = page.evaluate(state, 0.75)
            assert near[0] == "pane" and 0.2 < near[6] < 0.6, near
            top = page.evaluate("() => live.top('lid').map(p => p.map(v => Math.round(v * 100) / 100))")
            assert top == [[-0.42, 2.2, -0.42], [0.42, 2.2, -0.42], [0.42, 2.2, 0.42], [-0.42, 2.2, 0.42]], top
            page.evaluate("async () => { const { block } = await import('./draw.js'); Object.assign(live, { ink: 1, fill: 1, at: 0 }); live.swap('wall', block(1, 2, .2)); live.parts.rope.home.show = 1; live.rope('rope', [[[1.5, 0, 0], [1.5, 2, 0]]]);  return frames(3); }")
            other = page.capture()
            assert dots(browser, other, [left + 10, 200])[0] == [255, 255, 255] and max(min(dots(browser, other, *([round(300 + 1.5 * wide) + off, 200] for off in (-1, 0, 1))), key=sum)) < 120
            # An exploded view: each part slides out along its own axis, and a dashed line leads back.
            slid = page.evaluate("async () => { const shown = () => frames(3).then(() => ['cap', 'nut'].map(name => hub.parts[name].at)); const shut = await shown(); hub.apart = 1; const wide = await shown(); hub.apart = .5; return [shut, wide, await shown(), hub.parts['axes of what comes apart'].show, 'axes of what comes apart' in live.parts]; }")
            assert slid == [[[0, 0, 1], [0, .5, 1]], [[0, 0, 3], [1, .5, 1]], [[0, 0, 2], [.5, .5, 1]], 1, False], slid
            # A part turns to glass from its left edge on, and its own outline stays.
            page.evaluate("async () => { const { block } = await import('./draw.js'); live.swap('wall', block(2, 2, 2)); live.swap('lid', block(1, 1, 1)); Object.assign(live.parts.lid.home, { at: [0, .5, 0] }); live.at = 1; live.parts.pane.home.show = 0; }")
            solid, half, glass = (at(1, 1, 1) for share in (0, .5, 1) if page.evaluate("share => { live.parts.wall.glass = share; return true; }", share))
            inner = [page.evaluate("x => live.place([x, 1, .5])[0]", x) for x in (-.5, .5)]
            dark = [[max(min(dots(browser, picture, *([round(x) + off, 200] for off in (-1, 0, 1))), key=sum)) < 150 for x in inner] for picture in (solid, half, glass)]
            assert dark == [[False, False], [True, False], [True, True]] and min(dots(browser, glass, [round(page.evaluate("() => live.place([-1, 1, 1])[0]")), 200])[0]) < 200, dark
            page.evaluate("() => { live.at = live.parts.wall.glass = 0; }")
            # Without anything to do it draws nothing, and a hand turns it until the page is read on.
            page.drag({"x": 300, "y": 200}, {"x": 200, "y": 200})
            turned = page.evaluate("() => frames(3).then(() => live.view.turn)")
            page.evaluate("async () => { for (let n = 1; n <= 90; n++) { live.at = n / 1000; await frames(1); } }")
            assert turned == pytest.approx(25, abs=1) and abs(page.evaluate("() => live.view.turn")) < 0.1 and page.problems() == []
            # When the browser takes the graphics memory away, the photograph nearer to this place in the page stands in until it comes back.
            page.evaluate("() => { Object.assign(live, { ink: 1, fill: 1, at: 0 }); window.lose = live.canvas.getContext('webgl2').getExtension('WEBGL_lose_context'); lose.loseContext(); return frames(4); }")
            early, late = page.capture(), at(1, 1, 1)
            page.evaluate("() => lose.restoreContext()")
            assert red(dots(browser, early, [300, 200])[0]) and blue(dots(browser, late, [300, 200])[0]) and until(browser, lambda: sheet(dots(browser, page.capture(), [300, 200])[0]))
            assert page.evaluate("() => { live.stop(); return [box.querySelector('canvas'), ...[first, second].flatMap(photo => [photo.style.visibility, photo.style.maskImage])]; }") == [None, "", "", "", ""]
    finally:
        page.close()


def test_a_drawing_knows_round_things_follows_a_zoom_and_minds_one_finger(browser, tmp_path):
    (tmp_path / "draw.js").write_bytes((ROOT / "skills/design/kit/draw.js").read_bytes())
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0;background:#fff}.box{position:relative;width:300px;height:200px}.box i{position:absolute;inset:0;background:#c02010}</style>
      <div class=box id=a><i></i><i></i></div><div class=box id=b></div><div class=box id=c></div><div class=box id=d style="width:600px"><i></i><i></i></div><script type=module>import { block, circle, draw, hoop, plate, rect, wire } from './draw.js';
      const volume = one => { let sum = 0; const p = one.points; for (let i = 0; i < p.length; i += 9) { const [a, b, c] = [0, 3, 6].map(k => p.slice(i + k, i + k + 3)); sum += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; } return sum; }, lines = one => one.edges.filter(e => e[12] === 1).length;
      const rim = plate(rect(-1, 0, 2, 2), .2, [circle(0, 1, .5)]), ring = hoop([[1, 0], [1, .2], [.7, .2], [.7, 0]]), soft = plate(rect(-1, 0, 2, 1, .2), 1), shared = wire([[[0, 0, 0], [0, 1, 0]]]);
      window.solids = [rim, ring, soft].map(one => [volume(one), lines(one), one.edges.filter(e => e[12] === 2).length]);
      const pill = plate(rect(0, 0, 2, 1, .7), .5), openings = Array.from({ length: 6 }, (_, i) => rect(.5 + i % 3 * 1.7 + (i > 2) * .13, .6 + (i > 2) * 2.1, .7 + i % 2 * .3, 1 + i % 3 * .2)); // A side as round as it can be, and a house front with six windows.
      window.house = [volume(pill), lines(pill), volume(plate(rect(0, 0, 5.5, 5), .3, openings)) - .3 * (27.5 - openings.reduce((sum, ring) => sum + (ring[0][0] - ring[2][0]) * (ring[1][1] - ring[0][1]), 0))];
      const front = { to: [0, 1, 0], turn: 0, tilt: 0, far: 10 }, still = { drag: 0, tint: '#ffffff', ink: '#ffffff', paper: '#b02010' };
      window.over = draw(a, { ...still, over: '#00ff00', parts: { wall: { shape: block(2, 2, .2) } }, photos: [...a.children], path: () => [[0, front], [1, front]] }); Object.assign(over, { ink: 1, fill: 0 });
      window.held = draw(b, { ...still, parts: { wall: { shape: block(2, 2, 2), tint: 1 }, one: { shape: shared, at: [5, 0, 0] }, two: { shape: shared, at: [6, 0, 0] }, now: { shape: block(1, 1, 1), at: [9, 0, 0], comes: [.3, .3] } }, path: () => [[0, { ...front, tilt: 30 }], [1, { ...front, tilt: 30 }]] });
      window.zoom = draw(c, { drag: 40, sun: [0, .3, -1], ground: null, parts: { wall: { shape: block(4, 4, .2), at: [0, -1, 0] } }, path: () => [[0, { ...front, far: 100 }], [1, { ...front, to: [10, 1, 0], far: 10 }]] });
      window.wide = draw(d, { ...still, parts: { wall: { shape: block(2, 2, .2) } }, photos: [...d.children], path: () => [[0, { ...front, cover: 0 }], [1, front]] });
      window.frames = async n => { while (n--) await new Promise(requestAnimationFrame); }; window.ready = 1;</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(700, 900)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html")
            rim, ring, soft = page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return solids; }")
            # A round hole has two rims and no line at every facet between them; a ring has a hole and four rims; a corner may be round.
            assert rim[0] == pytest.approx(0.643, abs=0.002) and rim[1:] == [12 + 96, 0] and ring[0] == pytest.approx(0.3195, abs=0.001) and ring[1:] == [192, 0]
            assert soft[0] == pytest.approx(2 - 0.04 * (4 - math.pi), abs=0.003) and soft[2] == 0 and soft[1] < 80
            pill, lines, windows = page.evaluate("() => house")
            assert pill == pytest.approx(0.5 * (1 + math.pi / 4), abs=0.01) and lines <= 56 and abs(windows) < 1e-6
            if not page.evaluate("() => !!over && frames(4).then(() => true)"):
                pytest.skip("No WebGL 2 here")
            # Lines over a photograph take a colour of their own, and what is in hand has its lines in the colour that shows on it.
            left, top = page.evaluate("() => [over.place([-1, 1, .1]), held.place([0, 2, 1])]")
            picture = page.capture()
            assert max(dots(browser, picture, *([round(left[0]) + off, round(left[1])] for off in (-1, 0, 1))), key=lambda dot: dot[1] - dot[0])[1] > 140
            edge = dots(browser, picture, *([round(top[0]), 200 + round(top[1]) + off] for off in (-6, -1, 0, 1, 6)))
            assert min(edge[0]) > 200 and min(edge[4]) > 200 and min(dot[1] for dot in edge[1:4]) < 150, edge
            # The camera's aim keeps up with its zoom, so that what it leaves or comes to stays in the picture.
            assert page.evaluate("async () => { zoom.at = .5; await frames(3); return [zoom.view.far, zoom.view.to[0]]; }") == pytest.approx([31.62, 7.6], abs=0.05)
            # A part that is only half there has half its shade.
            shade = [page.evaluate("share => { zoom.at = 0; zoom.parts.wall.home.show = share; return frames(4); }", share) or dots(browser, page.capture(), [150, 500])[0][0] for share in (1, 0.5)]
            assert shade[0] < shade[1] - 8 and shade[1] < 247, shade
            # A second finger changes nothing, and only the first one ends what it began.
            hand = page.evaluate("""async () => { const canvas = zoom.canvas, send = (type, id, x) => canvas.dispatchEvent(new PointerEvent(type, { pointerId: id, clientX: x, clientY: 500, pointerType: 'touch' })); canvas.setPointerCapture = () => {};
              send('pointerdown', 1, 100); send('pointermove', 1, 104); send('pointerdown', 2, 260); send('pointermove', 1, 108); send('pointerup', 2, 260); send('pointermove', 1, 112); const seen = zoom.hand[0]; send('pointerup', 1, 112); send('pointermove', 1, 200); return [seen, zoom.hand[0], getComputedStyle(canvas).touchAction]; }""")
            assert hand == [-3, -3, "pan-y pinch-zoom"]
            # Two parts made of one wire are two ropes, also after the graphics memory was away, and what comes at one moment is simply there.
            ropes = page.evaluate("""async () => { held.rope('one', [[[0, 0, 0], [0, 3, 0]]]); held.at = .3; await frames(3); const moment = held.parts.now.at.every(Number.isFinite); held.at = .31; const lose = held.canvas.getContext('webgl2').getExtension('WEBGL_lose_context'); lose.loseContext(); await frames(3); lose.restoreContext(); await frames(6);
              held.swap('one', held.parts.wall.shape); held.rope('one', [[[0, 0, 0], [0, 3, 0]]]);  // The same rope again, after something else.
              return [held.parts.one.shape.edges[0].slice(3, 6), held.parts.two.shape.edges[0].slice(3, 6), held.parts.now.at, moment]; }""")
            assert ropes == [[0, 3, 0], [0, 1, 0], [9, 0, 0], True]
            metre = "at => { wide.at = at; return frames(3).then(() => wide.place([1, 1, 0])[0] - wide.place([0, 1, 0])[0]); }"
            assert page.evaluate(metre, 1) == pytest.approx(2 * page.evaluate(metre, 0), rel=0.02)  # Laid there by the page, a photograph is not cropped.
            assert page.problems() == []
    finally:
        page.close()


def test_a_place_in_a_picture_lives_and_the_rest_of_it_does_not(browser, tmp_path):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    stripes = "repeating-linear-gradient(90deg,#c02010 0 6px,#f0c0a0 6px 12px)"
    (tmp_path / "room.png").write_bytes(painted(browser, f'<div style="height:400px;background:{stripes}"></div>', (600, 400)))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{position:relative;width:600px;height:400px}</style><div id=box></div><script type=module>import { take } from './take.js';
      const life = { curtain: { kind: 'leaves', in: 'room', at: [.25, .5], size: [.4, .8] }, tap: { kind: 'stream', in: 'room', at: [.78, .5], size: [.3, .6], way: [.4, 0], only: [0, 0, 1] } }, options = { pictures: { room: { src: 'room.png' } }, path: () => [[0, { in: 'room' }], [1, { in: 'room' }]], grain: 0, sway: 0 };
      // Advance the camera clock only between shots: a slow runner otherwise changes resolution mid-comparison.
      window.now = 1000;
      performance.now = () => window.now;
      window.wrong = await take(box, { ...options, life: { sea: { kind: 'waves', in: 'room', at: [0, 0], size: [1, 1] } } }).catch(error => error.message);
      window.live = await take(box, { ...options, life, calm: location.hash === '#calm' }); window.ready = 1;</script>""", encoding="utf-8")
    look = "async (...pngs) => { const [a, b] = await Promise.all(pngs.map(async png => { const image = await createImageBitmap(await (await fetch(`data:image;base64,${png}`)).blob()), pen = new OffscreenCanvas(600, 400).getContext('2d'); pen.drawImage(image, 0, 0); return pen; })); return [[60, 100, 180, 200], [380, 100, 180, 200], [300, 10, 60, 380]].map(box => { const x = a.getImageData(...box).data, y = b.getImageData(...box).data; let n = 0; for (let i = 0; i < x.length; i += 4) n += Math.abs(x[i + 1] - y[i + 1]) > 20; return n / (x.length / 4); }); }"

    for address, moves in (("index.html", True), ("index.html#calm", False)):
        page = browser.page()
        try:
            page.viewport(600, 400)
            with FORGE.design._site(tmp_path) as root:
                page.open(f"{root}/{address}")
                assert "life is one of fire, lamp" in page.evaluate("async () => { for (let i = 0; i < 100 && !window.ready; i++) await new Promise(r => setTimeout(r, 50)); return wrong; }")
                if not page.evaluate("() => !!box.querySelector('canvas')"):
                    pytest.skip("this browser draws no WebGL 2")
                shots = []
                for moment in (1600, 2500):
                    page.evaluate("async ms => { window.now = ms; await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame); }", moment)
                    shots.append(base64.b64encode(page.capture()).decode())
                curtain, tap, wall = page.evaluate(look, *shots)
                assert (curtain > 0.05) is moves and tap < 0.01 and wall < 0.01, (curtain, tap, wall)  # The tap keeps to blue, and nothing there is blue.
                assert page.evaluate("() => { live.life.curtain = 0; return box.querySelector('canvas').rests().map(one => Math.round(one.blown * 10) / 10); }") == [2]  # 600 px of picture on 1,200.
                found = page.evaluate(FORGE.design_check.probe(), "rests")
                assert found["any"] and "50% of the way in, one pixel of the picture fills up to 2.0" in found["findings"][0]["note"]
        finally:
            page.close()


def picture_colour(pixel, channel):
    """Require the picture's own colour. White page backgrounds and the grey town are bright in every channel."""
    return pixel[channel] > 120 and all(value < 90 for index, value in enumerate(pixel) if index != channel)


@pytest.mark.parametrize("width, height", [(600, 400), (300, 150)])  # The second box is the size a canvas starts at.
def test_a_picture_that_arrives_late_shows_without_motion_too(browser, tmp_path, width, height):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour in (("red", "#c02010"), ("blue", "#1020c0")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{position:relative;width:100vw;height:100vh}</style><div id=box></div><script type=module>import { take } from './take.js';
      window.live = await take(box, { pictures: { red: { src: 'red.png' }, blue: { src: 'blue.png', over: 'red' } }, path: () => [[0, { in: 'red' }], [1, { in: 'red' }]], grain: 0, calm: true }); live.show.blue = 1;</script>""", encoding="utf-8")
    page = browser.page()
    try:
        page.viewport(width, height)
        with FORGE.design._site(tmp_path) as root:
            page.open(f"{root}/index.html")
            assert until(browser, lambda: picture_colour(dots(browser, page.capture(), [width // 2, height // 2])[0], 2))
    finally:
        page.close()


def test_a_sharp_laptop_gets_the_large_picture_once_the_camera_is_close(browser, tmp_path):
    (tmp_path / "take.js").write_bytes((ROOT / "skills/design/kit/take.js").read_bytes())
    for name, colour in (("town", "#808080"), ("room", "#c02010"), ("room-2x", "#10a040")):
        (tmp_path / f"{name}.png").write_bytes(painted(browser, f'<div style="height:200px;background:{colour}"></div>'))
    (tmp_path / "index.html").write_text("""<!doctype html><html lang=en><title>t</title><style>body{margin:0}#box{position:relative;height:100vh}</style><div id=box></div><script type=module>import { take } from './take.js';
      window.live = await take(box, { pictures: { town: { src: 'town.png' }, room: { src: 'room.png', large: 'room-2x.png', in: 'town', spot: [.35, .35, .3] } }, path: () => [[0, { in: 'town' }], [.5, { in: 'room', width: .6 }], [1, { in: 'room', width: .6 }]], grain: 0, sway: 0 });</script>""", encoding="utf-8")
    asked = "() => performance.getEntriesByType('resource').map(one => one.name.split('/').at(-1)).filter(name => name.endsWith('.png'))"
    with FORGE.design._site(tmp_path) as root:
        for width, height, scale, wants in ((390, 844, 3, ["town.png", "room.png"]), (1440, 900, 2, ["town.png", "room.png", "room-2x.png"])):
            with closing(browser.page()) as page:
                page.viewport(width, height, scale=scale)
                page.open(f"{root}/index.html")
                assert until(browser, lambda: page.evaluate("() => !!window.live"))
                page.evaluate("() => { live.at = 1; }")
                assert until(browser, lambda: page.evaluate(asked) == wants), page.evaluate(asked)
                browser.listen(0.6)
                assert page.evaluate(asked) == wants
                if "room-2x.png" in wants:
                    assert until(browser, lambda: picture_colour(dots(browser, page.capture(), [720, 450])[0], 1))  # The green one has taken the red one's place.
                    assert page.evaluate("() => document.querySelector('canvas').rests()")[0]["blown"] < 1.8  # `design check` counts the large one.
