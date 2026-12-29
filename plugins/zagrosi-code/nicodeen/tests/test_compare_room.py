"""What another change makes an element do, by the room that is left or the words beside it, is no change of its own. What nobody else explains is."""
import re

import pytest

from design_support import LAPTOP, MAP, both, held, plain, site  # noqa: F401

LONG = "The harbour opens at six in the morning on every day of the week, and boats that come later wait at the outer quay until somebody has the time to take them in. "
APP = ".app{display:flex}.side{%swidth:%spx;flex:none;background:#eef}main{flex:1;min-width:0;padding:20px}"
# What people put into the room that a menu leaves: words at either end and in the middle, marks before and after them, lines under them, cards, fields and pictures.
ROOM = f"""<h2>Today</h2><h2 class=end>Late</h2><h2 class=mid>Noon</h2><p>See <a href=#x>the map of the quay</a> and <em>come early</em>, or ask</p><p class=mid>See <a href=#x>the map</a>, or ask</p><p>{LONG * 2}</p>
<ul><li>Ropes and what else a boat is tied up with</li></ul><p class=mark>Anchor</p><p class=dot>Messages</p><p class=line>Orders</p><p class="line short">Stock</p><button>Take in the boat that waits</button><div class=row>Boats<b>12</b></div>
<div class=cards>{"".join(f"<div><h3><a href=#x>Boat {name}</a></h3><p>Came in from the outer quay</p></div>" for name in ("Ada", "Ben", "Cleo"))}</div><svg width=100% height=10 aria-label=Share><rect width=72% height=10 /></svg><div class=fits><b class=more>Take in all boats</b><b class=less>Take in</b></div><input value="Quay 7"><img src=map.svg alt=Map><p class=cut>{LONG * 2}</p>"""
LOOKS = """.end{text-align:right}.mid{text-align:center}.mark::before{content:"* ";font-size:28px}.dot,.line{position:relative}.dot::after{content:"";position:absolute;right:8px;top:6px;width:12px;height:12px;background:#c33}
.line::after{content:"";position:absolute;left:0;bottom:0;width:100%;height:2px;background:#246}.short::after{left:50%;width:60%;transform:translateX(-50%)}button{display:flex;width:100%;justify-content:center;font:inherit}
.row{display:flex;justify-content:space-between}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.cards div{position:relative;border:1px solid #ccc;padding:16px}.cards a::after{content:"";position:absolute;inset:0}.fits{container-type:inline-size;height:24px}.less{display:none}@container(max-width:1180px){.more{display:none}.less{display:inline}}input{width:100%;font:inherit}img{width:50%;display:block}.cut{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}"""


def app(room, looks, wide, first=True):
    return plain(f"<div class=app><aside class=side>Menu</aside><main>{room}</main></div>", APP % ("" if first else "order:2;", wide) + looks)


def test_what_fills_the_room_beside_a_wider_menu_did_not_change(site):
    for first, wide in ((True, 240), (False, 240), (True, 201), (True, 200.6), (True, 200.3)):  # By one pixel, too, of which each of the cards gives a third, and by a share of one, with which only letters look different.
        own, followed, wrong = site(app(ROOM, LOOKS, 200, first), app(ROOM, LOOKS, wide, first))
        assert own[1:] == [] and own[0].startswith(f"aside.side “Menu”: width 200px → {wide}px") and not wrong, own
        assert any(line.startswith("Other elements moved") for line in followed)
    own, _, _ = site(app(ROOM, LOOKS, 200), app(ROOM, LOOKS.replace("height:2px", "height:4px"), 240))
    assert len(own) == 2 and own[0] == "2 × ::after (such as main > p.line::after and main > p.short::after): height 2px → 4px", own


# Drawn by a script for the room it finds, as chart libraries do: a drawing in a frame of its own, a canvas, and pieces of the page laid over them.
CHART = """<div class=chart><div class=frame><svg role=img aria-label=Orders></svg><b class=tip>Most</b></div></div><canvas></canvas><div class=pins></div>
<script>const frame = document.querySelector(".frame"), svg = document.querySelector("svg"), canvas = document.querySelector("canvas"), tip = document.querySelector(".tip"), rows = [3, 7, 4, 9, 12];
  new ResizeObserver(() => { const wide = document.querySelector(".chart").getBoundingClientRect().width, step = wide / rows.length; frame.style.width = svg.style.width = canvas.style.width = `${wide}px`; canvas.width = wide; canvas.height = 80; canvas.getContext("2d").fillRect(0, 0, wide / 3, 60);
    svg.innerHTML = `<path fill=none stroke=#246 d="M${rows.map((row, i) => `${i * step} ${100 - row * 6}`).join("L")}"/>`; tip.style.transform = `translate(${4 * step}px, 8px)`;
    document.querySelector(".pins").innerHTML = rows.map((row, i) => `<i style="left:${i * step}px;width:${step - 4}px;height:${row * 5}px"></i>`).join(""); }).observe(document.querySelector(".chart"));</script>"""
DRAWN = "svg,canvas{display:block;height:100px}.frame,.pins{position:relative;height:100px}.tip,.pins i{position:absolute}.tip{top:0;left:0}.pins i{bottom:0;background:#6a9}"


def test_a_chart_that_a_script_draws_for_the_room_it_has_did_not_change_by_itself(site):
    old, new = app(CHART, DRAWN, 200), app(CHART, DRAWN, 240)
    own, followed, _ = site(old, new)
    assert own == ["aside.side “Menu”: width 200px → 240px, 200 → 240 px wide"] and any(line.startswith("svg “Orders”") for line in followed), (own, followed)
    half = f"<div style=width:50%>{CHART}</div>"
    own, _, _ = site(app(half, DRAWN, 200), app(half, DRAWN, 201))
    assert own == ["aside.side “Menu”: width 200px → 201px, 200 → 201 px wide"], own
    # Another script may draw it differently, or give it another width, for any reason.
    own, _, _ = site(old, {**new, "index.html": new["index.html"].replace("100 - row * 6", "100 - row * 5")})
    assert {"svg “Orders”: drawn differently, width 1200px → 1160px, 1,200 → 1,160 px wide", "canvas: drawn differently, width 1200px → 1160px, 1,200 → 1,160 px wide"} < {*own}, own


def test_numbers_that_a_page_keeps_for_its_chart_changed_even_where_the_room_did_too(site):
    """The script is the same, so that only the numbers tell."""
    chart = """<div class=chart data-rows="{0}"><svg></svg></div><canvas data-rows="{2}" height=80 style=width:100%></canvas><script type=application/json>[{1}]</script>
<script>const canvas = document.querySelector("canvas"), pen = canvas.getContext("2d"); canvas.dataset.rows.split(",").forEach((row, i) => pen.fillRect(8 + i * 40, 0, 32, row * 20));
  const chart = document.querySelector(".chart"), wide = chart.clientWidth, rows = [...chart.dataset.rows.split(","), ...JSON.parse(document.querySelector("[type='application/json']").text)]; chart.firstChild.style.width = `${{wide}}px`;
  chart.firstChild.innerHTML = `<path fill=none stroke=#246 d="M${{rows.map((row, i) => `${{i * wide / rows.length}} ${{90 - row * 6}}`).join("L")}}"/>`;</script>"""
    old = app(chart.format("3,7", "4,9", "1,2"), DRAWN, 200)
    for numbers, drawn in ((("3,2", "4,9", "1,2"), {"svg"}), (("3,7", "4,1", "1,2"), {"svg"}), (("3,7", "4,9", "2,1"), {"svg", "canvas"})):  # Black bars that trade their places are made of the same dots.
        own, _, _ = site(old, app(chart.format(*numbers), DRAWN, 240))
        assert {line.partition(": drawn differently")[0] for line in own} == drawn | {"aside.side “Menu”: width 200px → 240px, 200 → 240 px wide"}, own


# Where a page keeps what its script draws by, and how the script reads that.
KEPT = {
    "an attribute of the page": ("<body data-share=@>", "document.body.dataset.share"),
    "a field that nobody sees": ("<input type=hidden value=@>", "document.querySelector('[type=hidden]').value"),
    "a template": ("<template>@</template>", "document.querySelector('template').innerHTML"),
    "an element of its own": ("<sea-level value=@></sea-level>", "document.querySelector('sea-level').getAttribute('value')"),
    "words for a script": ("<script type=text/plain>@</script>", "document.querySelector('[type=\"text/plain\"]').text"),
    "a class that no rule names": ("<p class=level-@>Tide</p>", "document.querySelector('[class^=level]').className.slice(6)"),
    "a custom property that a rule uses as well": ("<style>:root{--share:@}.other{flex-grow:var(--share)}</style>", "getComputedStyle(document.documentElement).getPropertyValue('--share')"),
}


@pytest.mark.parametrize("name", KEPT)
def test_a_width_that_a_script_takes_from_elsewhere_on_the_page_is_told(site, name):
    kept, reads = KEPT[name]
    room = f"{kept}<div class=bar></div><script>document.querySelector('.bar').style.width = `${{{reads}}}%`;</script>"
    own, _, _ = site(app(room.replace("@", "40"), ".bar{height:6px;background:#246}", 200), app(room.replace("@", "70"), ".bar{height:6px;background:#246}", 240))
    assert len(own) == 2 and own[1].startswith("div.bar: width 40% → 70%"), own


def test_a_length_that_somebody_wrote_is_told_even_where_it_fits_the_room(site):
    page = "<main><div class=card>Boats</div><div class=fluid><h2>Boats</h2><p>Today</p></div></main>"
    looks = "main{max-width:%dpx}.card{padding:%dpx}.card::before{content:'';display:block;width:%dpx;height:4px;background:#246}.fluid{container-type:inline-size}.fluid h2{font-size:4.3cqi;line-height:1.2}.fluid p{padding:3.3cqi}"
    own, _, _ = site(plain(page, looks % (1000, 20, 20)), plain(page, looks % (800, 16, 16)))
    assert len(own) == 3 and all(any(part in line for line in own) for part in ("max-width 1000px → 800px", "padding 20px → 16px", "width 20px → 16px")), own


def test_what_makes_its_holder_grow_is_no_part_of_the_room_there(site):
    boxes = "<div class=tight><div class=item>Rope</div></div><div class=tight><div class=item>Knot</div></div>"
    looks = ".tight{display:inline-block;border:1px solid #ccc}.item{width:%dpx;background:#cde}"
    assert site(plain(boxes, looks % 100), plain(boxes, looks % 120))[0] == ["2 × div.tight > div.item (such as “Rope” and “Knot”): width 100px → 120px, 20 px wider"]
    popup, looks = "<div class=popup><div class=item>Rope</div></div>", ".popup{position:absolute;top:60px;left:300px;border:1px solid #333}.item{width:%dpx;background:#fea}"
    own, _, _ = site(app(popup, looks % 200, 200), app(popup, looks % 240, 240))
    assert own == ["2 × aside and div (such as “Menu” and “Rope”): width 200px → 240px, 40 px wider"]


@pytest.mark.parametrize("edit", ["", "<b class=badge>«New¦Now»</b>", "<b class=badge style=opacity:«.5¦1»>New</b>", "<b class=badge>New <i>«one¦two»</i></b>", "<b class=badge>New«¦<i>!</i>»</b>"])
def test_what_the_room_shows_or_hides_is_told_where_it_was_edited_as_well(site, edit):
    room = f"<div class=card>{edit or '<b class=badge>New</b>'}</div>"
    old, new = both(f"<div class=app><aside class=side>Menu</aside><main>{room}</main></div>", APP % ("", "«200¦240»") + ".card{container-type:inline-size;height:40px}.badge{display:none}@container(max-width:1180px){.badge{display:block}}")
    for own in (site(old, new)[0], site(new, old)[0]):
        assert len(own) == (2 if edit else 1) and all(line.startswith(("aside.side “Menu”: width ", "b.badge ")) for line in own), own


@pytest.mark.parametrize("looks", ["width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap", "opacity:0"])
def test_what_is_taken_out_of_the_lines_lets_the_others_move(site, looks):
    old, new = both("<label class=«shown¦apart»>Name</label><input value=Ada><p>End</p>", f"label{{display:block}}input{{display:block}}.apart{{position:absolute;{looks}}}")
    for (own, followed, _), way in ((site(old, new), "up"), (site(new, old), "down")):
        assert len(own) == 1 and own[0].startswith("label.") and f"Other elements moved 24 px {way}" in followed, (own, followed)


def test_words_that_make_way_for_others_did_not_change(site):
    page = f"<p>Total: <b>@</b> boats came in today, as the wind was fair</p><nav>Home · Prices · <a>@</a> · Help</nav><p class=arrow>Go to <i>@</i></p><div class=float>@</div><div><div><p>{LONG * 3}</p></div></div>"
    looks = "nav{text-align:center}.arrow::after{content:' >'}.float{float:left;padding:20px;background:#cde}"
    own, _, _ = site(plain(page.replace("@", "12"), looks), plain(page.replace("@", "twelve hundred"), looks))
    assert len(own) == 1 and own[0].startswith("4 × elements (such as “twelve hundred”): “12” → “twelve hundred”"), own
    parts, looks = f"<div class=two><h2>@</h2><p>{LONG}</p><p>{LONG}</p></div>", ".two{columns:2;width:700px}"
    own, _, _ = site(plain(parts.replace("@", "Quay"), looks), plain(parts.replace("@", "Quay seven, the one behind the old customs house at the northern end"), looks))
    assert len(own) == 1 and own[0].startswith("h2 "), own


def test_parts_of_a_text_that_break_elsewhere_as_words_before_them_were_edited_follow(site):
    page = "<h2>{} faster with <em>less code and more joy</em></h2><p>{} know that <a href=#x>the harbour opens at six in the morning on every day of the week, and boats that come later wait at the quay</a>, or so it was.</p>"
    looks = "h2{font-size:48px;line-height:1.1;max-width:700px}em{color:#246}p{width:600px}"
    own, _, _ = site(plain(page.format("Ship", "We"), looks), plain(page.format("Build and ship", "All of us, and you too,"), looks))
    assert [words.split(" ")[0] for words in own] == ["h2", "p"], own


def test_words_in_the_middle_of_a_box_that_grew_by_a_hair_lie_where_they_did(site):
    looks = ".mid{width:%spx;text-align:center}.mid b{display:block}"
    own, _, _ = site(plain(f"<div class=mid><b>Quay</b><p>{LONG}</p></div>", looks % 300), plain(f"<div class=mid><b>Quay</b><p>{LONG}</p></div>", looks % 301.4))
    assert own == ["div.mid “Quay”: width 300px → 301.4px, 300 → 301 px wide"], own


def test_a_box_that_is_narrower_by_a_share_of_a_pixel_explains_no_more_than_that(site):
    """Three cards beside a menu that is two pixels wider: a link over each of them, a glow twice as wide, and words as wide in any typeface that no longer fit on one line. The same edits are told beside one that is much wider."""
    cards = f"<div class=cards>{'<div class=card><h3><a href=#x>Quay</a></h3><i></i><p>a a a a</p></div>' * 3}</div><script>document.write(`<link rel=stylesheet href=http://${{location.hostname === 'localhost' ? '127.0.0.1' : 'localhost'}}:${{location.port}}/far.css>`)</script>"
    looks = """.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.card{position:relative;height:200px;overflow:hidden}.card a::after{content:"";position:absolute;inset:0 %dpx 0 0;border:1px solid #246}
.card i{position:absolute;inset:-50%%;z-index:-1;background:#eef}.card p,.card h3::after{font-size:0;letter-spacing:1px;word-spacing:127.33px;background:#cde}.card h3::after{content:"a a a a";display:block}"""
    far = ".card h3::before{content:'';display:block;width:%d%%;height:4px;background:#246}"  # From another site, whose rules nobody can read.
    old, menu = app(cards, looks % 0, 200) | {"far.css": far % 60}, "aside.side “Menu”: width 200px → "
    for wide, link, mark, told in ((202, 0, 60, set()), (202, 6, 60, {"a::after: inset 0px → 0px 6px 0px 0px"}), (202, 0, 57, {"h3::before: width 233.59px → 221.53px"}), (240, 6, 57, {"a::after: inset 0px → 0px 6px 0px 0px", "h3::before: width 233.59px → 214.31px"})):
        own, followed, _ = site(old, app(cards, looks % link, wide) | {"far.css": far % mark})
        assert {line.rpartition(" > ")[2] for line in own if not line.startswith(menu)} == told, own
        assert any(line.startswith("3 × div.card > p") and "2 lines, was 1" in line for line in followed), followed


def test_words_that_break_elsewhere_for_no_other_reason_are_told(site):
    page = "<p>One two@ three four</p><p id=last>%s</p>"
    for now, said in (("Fine", []), ("Well", ["#last “Well”: “Fine” → “Well”, moved up 24 px"])):  # Whether or not something else changed as well.
        own, _, _ = site(plain(page.replace("@", "<br>") % "Fine"), plain(page.replace("@", "") % now))
        assert own == ["p “One two three four”: “One two ↵ three four” → “One two three four”, 48 → 24 px tall", *said], own
    narrow = "p{width:60px}"  # Four lines, whatever holds two of the words together.
    assert site(plain(page.replace("@", "") % "Fine", narrow), plain(page.replace("@ ", "&nbsp;") % "Fine", narrow))[0] == ["p “One two three four”: “One two three four” → “One two&nbsp;three four”"]


def test_parts_of_a_drawing_that_are_put_away_are_not_compared(site):
    drawing = '<svg width=200 height=100 aria-label=Route><rect width=60 height=60 fill="#246"/><path d="M0 0L{0} 90" stroke="#c33" visibility="{1}"/><g display="{2}"><circle r="{0}"/></g></svg>'
    page = lambda *how: plain(drawing.format(*how))
    assert site(page(40, "hidden", "none"), page(70, "hidden", "none")) == ([], [], [])
    assert site(page(40, "hidden", "none"), page(40, "visible", "none"))[0] == ["svg “Route”: drawn differently"]


NAMES = ["Ada", "Ben", "Cleo", "Dora", "Finn"]


def rows(names, chosen="Cleo", hidden=""):
    """The same names in rows of every kind that gives some a look by their place there."""
    def each(tag, inside="{}"):
        return "".join(f"<{tag}{' aria-current=page' if name == chosen else ''}{' hidden' if name == hidden else ''}>{inside.format(name)}</{tag}>" for name in names)
    return f"<table>{each('tr', '<td>{}<td>Quay')}</table><ul class=line>{each('li')}</ul><ul class=mark>{each('li')}</ul><div>{each('button')}</div><ul class=more>{each('li', '{} <button>Add</button>')}</ul>"


BY_PLACE = """td{padding:8px}tr:nth-child(even) td{background:#eef}[aria-current]{outline:2px solid #c33}li{list-style:none;padding:8px;position:relative}.line li:not(:last-child){border-bottom:1px solid #ccc}
.mark li:not(:first-child)::before{content:"";position:absolute;left:0;top:0;width:100%;height:1px;background:#ccc}div button{border:1px solid #999;border-radius:0}div button:first-child{border-radius:8px 0 0 8px}div button:last-child{border-radius:0 8px 8px 0}
.more button{visibility:hidden}.more li:last-child button{visibility:visible}"""


def test_what_looks_different_by_its_place_in_a_row_follows_what_came_or_went_there(site):
    few, more = plain(rows(NAMES), BY_PLACE), plain(rows(["Eve", *NAMES, "Gwen"]), BY_PLACE)
    for old, new, said in ((few, more, "new"), (more, few, "gone")):
        own, followed, _ = site(old, new)
        assert own and all(line.endswith(f": {said}") for line in own), own
        assert sum("background-color" in line for line in followed) == 2 and any(line.startswith("Different with it as well: ") for line in followed), followed
    own, _, _ = site(few, plain(rows(["Eve", *NAMES], chosen="Dora"), BY_PLACE))
    assert sum("outline" in line for line in own) == 2, own  # Another one was chosen, too.
    own, _, _ = site(few, plain(rows(["Eve", *NAMES], hidden="Eve"), BY_PLACE))
    assert sum("background-color" in line for line in own) == 2, own  # Nobody sees why.


def test_a_menu_that_a_script_keeps_beside_its_button_went_along(site):
    page = """<button>More</button><div class=menu><p>Edit</p><p>Remove</p></div>
<script>const box = document.querySelector("button").getBoundingClientRect(); document.querySelector(".menu").style.transform = `translate(${box.left}px, ${box.bottom + 4}px)`;</script>"""
    looks = ".menu{position:fixed;left:0;top:0;width:160px;border:1px solid #333}"
    own, followed, _ = site(app(page, looks, 200), app(page, looks, 240))
    assert own == ["aside.side “Menu”: width 200px → 240px, 200 → 240 px wide"] and "Other elements moved 40 px to the right" in followed, (own, followed)
    own, _, _ = site(app(page, looks, 200), app(page.replace("+ 4", "+ 9"), looks, 240))
    assert len(own) == 2 and own[1].startswith("div.menu “Edit”: transform translate("), own


SAIL = "<svg xmlns='http://www.w3.org/2000/svg' width='300' height='80'><rect width='300' height='80' fill='#c60'/><circle cx='80' cy='40' r='{}' fill='#06c'/></svg>"
BOXES = {"faded": "<h2>Boats</h2>", "grey": "<i class=sail></i>", "round": "<img src=sail.svg alt=Sail>", "cut": "<img src=sail.svg alt=Mast>", "idle": "<h2>Crew</h2>", "above": "<h2>Ropes</h2>"}
VEILS = """h2{margin:0 0 8px}img,.sail{display:block}.sail{width:200px;height:60px;background:teal}a{color:inherit}
.faded{opacity:.4}.grey{filter:grayscale(1)}.round{overflow:hidden;border-radius:24px;width:300px}.cut{overflow:hidden;width:150px}.above{position:relative;z-index:1}"""


@pytest.mark.parametrize("said, room, own, more", [
    ("Quay", "«16px¦1.3em»", "header “Quay”: padding 16px → 20.8px, 56 → 66 px tall", ["div.above “Ropes”: new"]),  # Words at another part of a pixel cannot be compared.
    ("«Open¦Shut»", "16px", "header “Shut”: “Open” → “Shut”", [])])
def test_a_box_that_may_give_what_is_in_it_another_look_is_told_beside_another_change(site, said, room, own, more):
    held = "".join(f"«¦<div class={name}>»{inner}«¦</div>»" for name, inner in BOXES.items())
    old, new = ({**files, "sail.svg": SAIL.format(30)} for files in both(f"<header>{said}</header>{held}«¦<a href=#x>»<h2>Masts</h2>«¦</a>»", f"header{{padding:{room}}}{VEILS}"))
    boxes = ["a “Masts”: new", "div.cut “Mast”: new", "div.faded “Boats”: new", "div.grey: new", "div.round “Sail”: new", *more]
    told, followed, _ = site(old, new)
    assert sorted(told) == sorted([own, *boxes]) and followed == ["Drawn differently with it: div.round > img and div.cut > img", *(["Other elements moved 10 px down"] if more else [])]
    assert sorted(line for line in site(new, old)[0] if not line.startswith("header")) == sorted(line.replace(": new", ": gone") for line in boxes)


@pytest.mark.parametrize("looks", ["overflow-x:clip", "position:relative;z-index:1", "isolation:isolate"])
def test_a_box_around_the_whole_page_explains_nothing_that_it_may_not_have_done(site, looks):
    dial = """<x-dial></x-dial><script>customElements.define("x-dial", class extends HTMLElement { connectedCallback() {
      this.attachShadow({ mode: "closed" }).innerHTML = "<b style='display:block;width:120px;height:60px;background:«teal¦navy»'></b>"; } })</script>"""  # Nobody can read in there, so only the picture tells.
    old, new = both(f"«¦<div class=page>»<header>«Open¦Shut»</header>{dial}«¦</div>»", f".page{{{looks}}}x-dial{{display:block;width:120px;height:60px}}")
    for versions in ((old, new), (new, old)):
        assert {line.partition(": ")[0].partition(" ")[0] for line in site(*versions)[0]} == {"div.page", "header", "x-dial"}


def test_a_picture_that_was_replaced_is_told_whatever_else_was_edited_about_it(site):
    shown = "<img src=sail.svg alt=Sail><div class=card>Boats</div><input value=Find><input type=image src=sail.svg alt=Go><img srcset='sail.svg 300w, sea.svg 3000w' sizes=100vw alt=Sea><picture><source srcset=«old¦new».svg><img src=sea.svg alt=Crew></picture>"
    old, new = both(shown, "img,input{display:block}img{border-radius:«0¦20px»}.card{height:80px;background:url(sail.svg) «0¦9px» 0 no-repeat}input{padding-left:«20¦24»px;background:url(sail.svg)}")
    files = {name: SAIL.format(30) for name in ("sail.svg", "sea.svg", "old.svg", "new.svg")}
    other, round_ = "another file under the same name", "border-radius 0px → 20px"
    own, _, _ = site({**old, **files}, {**new, **files, "sail.svg": SAIL.format(20)})
    assert [line for line in own if other in line] == [line for line in own if re.search("^div.card|^input|“Sail”", line)] and len(own) == 6, own
    assert {line.partition("“")[2] for line in own if "img" in line} == {f"Sail”: {other}, {round_}", f"Sea”: {round_}", f"Crew”: shows new.svg, was old.svg, {round_}"}, own
    assert other not in " ".join(site({**old, **files}, {**new, **files})[0])


def test_a_picture_around_a_box_or_before_an_item_is_the_same_wherever_it_moved_until_it_is_replaced(site):
    old, new = both("<header>Quay</header><p class=frame>Boats</p><ul><li>Ropes</ul>", "header{padding:«16px¦1.3em»}.frame{border:20px solid;border-image:url(sail.svg) 20}ul{padding-left:320px;list-style-image:url(sail.svg)}")
    own = "header “Quay”: padding 16px → 20.8px, 56 → 66 px tall"
    assert site({**old, "sail.svg": SAIL.format(30)}, {**new, "sail.svg": SAIL.format(30)})[0] == [own]
    assert site({**old, "sail.svg": SAIL.format(30)}, {**new, "sail.svg": SAIL.format(20)})[0] == [own, "p.frame “Boats”: drawn differently", "li “Ropes”: another file under the same name"]
