"""What `design compare` says of one change to a page: each fault is planted alone, and nothing but it may be told."""
import pytest

from design_support import FORGE, LAPTOP, MAP, PHONE, both, held, plain, server, site  # noqa: F401

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Team</title><link rel=stylesheet href=styles.css>
<header class=bar><a class=brand href=#>Harbour</a><button class="button primary">Invite</button></header>
<main><h1>Team</h1><p class=lead>Everyone here.</p>
<ul class=people><li class=person><b>Ada Brook</b><button class=button>Edit</button></li><li class=person><b>Ben Moss</b><button class=button>Edit</button></li><li class=person><b>Cleo Reed</b><button class=button>Edit</button></li></ul>
<section class=cards><article class=card><h2>Starter</h2><p>One berth.</p></article><article class=card><h2>Quay</h2><p>Ten berths.</p></article><article class=card><h2>Port</h2><p>All berths.</p></article></section>
<canvas id=chart width=600 height=160></canvas><img src=map.svg width=200 height=100 alt="The harbour"><p class=note>Saved as you go.</p></main>
<script>const pen = chart.getContext("2d"); pen.fillStyle = "#3a6"; [30, 60, 45, 90].forEach((v, i) => pen.fillRect(i * 100, 160 - v, 60, v));</script></html>"""
STYLE = """:root{--brand:#1f6feb;--line:#dfe3ea}*{box-sizing:border-box;margin:0;padding:0}body{font:16px/24px sans-serif;color:#16181d}
.bar{display:flex;justify-content:space-between;padding:12px 24px;border-bottom:1px solid var(--line)}main{width:min(100%,960px);margin:0 auto;padding:32px 24px}h1{margin:0 0 8px;font-size:32px;line-height:40px}h2{font-size:1.125rem}
.button{width:96px;height:40px;border:1px solid var(--line);border-radius:8px;background:#fff;font:inherit}.primary{background:var(--brand);color:#fff}.lead{margin:0 0 24px}
.people{list-style:none;margin:0 0 32px}.person{display:flex;justify-content:space-between;align-items:center;height:64px;border-top:1px solid var(--line)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin:0 0 32px}.card{padding:20px;border:1px solid var(--line);border-radius:12px;box-shadow:0 1px 3px #0001}canvas{max-width:100%;display:block}"""
FILES = {"index.html": PAGE, "styles.css": STYLE, "map.svg": MAP}
SOURCES = {"page": "index.html", "style": "styles.css", "map": "map.svg"}


def swap(name, old, new):
    """An edit of one file, in one place."""
    assert FILES[SOURCES[name]].count(old) == 1, old
    return {SOURCES[name]: FILES[SOURCES[name]].replace(old, new)}


def add(rule):
    return {"styles.css": STYLE + rule}


BEN = "<li class=person><b>Ben Moss</b><button class=button>Edit</button></li>"
CARDS = PAGE[PAGE.index("<section"):PAGE.index("</section>") + 10]
# One change to the page each, with the lines that tell of it: what changed, what only followed, and what is wrong now.
FAULTS = {
    "nothing": ({}, [], []),
    "names, wrappers and notes": ({"index.html": PAGE.replace("lead", "intro").replace("<ul", "<!-- note --><div class=box><ul").replace("</ul>", "</ul></div>"), "styles.css": STYLE.replace("lead", "intro") + "/* note */"}, [], []),
    "what nobody sees": (swap("page", "<p class=note>", "<p hidden>Secret</p><p class=note>"), [], []),
    "another unit": (add("h2{font-size:18px}"), [], []),
    "a phone's rule on a laptop": (add("@media(max-width:600px){h1{font-size:24px}}"), [], []),
    "a colour that is used twice": ({"styles.css": swap("style", "#1f6feb", "#2673ed")["styles.css"] + "h1{border-top:4px solid var(--brand);margin-top:-4px}"},
                                    ["button.primary “Invite”: background-color #1f6feb → #2673ed", "h1 “Team”: border none → top 4px solid #2673ed, right none, bottom none, left none, margin 0px 0px 8px → -4px 0px 8px, 40 → 44 px tall"], []),
    "words": (swap("page", "Invite", "Ask in"), ["button.primary “Ask in”: “Invite” → “Ask in”"], []),
    "a row that went": (swap("page", BEN, ""), ["li.person:nth-of-type(2) “Ben Moss”: gone"], ["Other elements moved 64 px up"]),
    "a row that came": (swap("page", BEN, BEN + BEN.replace("Ben Moss", "Dora Finch")), ["li.person:nth-of-type(3) “Dora Finch”: new"], ["Other elements moved 64 px down", "The page is 26 px taller"]),
    "another place": ({"index.html": PAGE.replace(CARDS, "").replace("<ul", CARDS + "<ul")}, ["section.cards “Starter”: moved up 224 px"], ["Other elements moved 122 px down"]),
    "another order": (add(".card:first-child{order:1}"), ["article.card:nth-of-type(1) “Starter”: order 0 → 1, moved right 619 px"], ["Other elements moved 309 px to the left"]),
    "what a script draws": (swap("page", "45, 90", "45, 70"), ["#chart: drawn differently"], []),
    "a picture of the same name": (swap("map", 'r="20"', 'r="26"'), ["img “The harbour”: drawn differently"], []),
    "a larger picture": (swap("page", "width=200 height=100", "width=260 height=130"), ["img “The harbour”: width 200px → 260px, height 100px → 130px, 200 × 100 → 260 × 130 px"], ["Other elements moved 30 px down"]),
    # The curves of the picture below lie across the squares the browser draws in, and come out a few shades off.
    "borders that push": (swap("style", ".card{padding:20px;border:1px", ".card{padding:20px;border:3px"),
                          ["3 × article.card (such as “Starter”, “Quay” and “Port”): border 1px solid #dfe3ea → 3px solid #dfe3ea, 4 px taller"], ["Other elements moved 4 px down"]),
    "a gap": (swap("style", ";gap:16px;margin:0 0 32px", ";gap:24px;margin:0 0 32px"), ["section.cards “Starter”: gap 16px → 24px"], ["3 × article.card (such as “Starter”, “Quay” and “Port”): 5 px narrower"]),
    "a margin": (swap("style", "h1{margin:0 0 8px", "h1{margin:0 0 20px"), ["h1 “Team”: margin 0px 0px 8px → 0px 0px 20px"], ["Other elements moved 12 px down"]),
    "room that nothing shows": (swap("page", "<section class=cards>", "<div style=height:20px></div><section class=cards>"), ["div: new"], ["Other elements moved 20 px down"]),
    "a shadow": (swap("style", "0 1px 3px #0001", "0 8px 24px #0003"),
                 ["3 × article.card (such as “Starter”, “Quay” and “Port”): box-shadow #000000 at 7% 0px 1px 3px 0px → #000000 at 20% 0px 8px 24px 0px"], []),
    "a ground": (add(".card{background:linear-gradient(120deg,#fff,#f2f6ff 40%,#e8eefc)}"),
                 ["3 × article.card (such as “Starter”, “Quay” and “Port”): background-image none → linear-gradient(120deg, #ffffff, #f2f6ff 40%, #e8eefc)"], []),
    "the size all others follow": (add("html{font-size:17px}"), ["html: font-size 16px → 17px"], []),
    "a typeface": (swap("style", "24px sans-serif", "24px serif"), ["body: font-family sans-serif → serif"], []),
    "words a rule adds": (add(".note::before{content:'Note '}"), ["main > p.note::before “Note”: new"], []),
    "a field": (swap("page", "<p class=note>", "<input value=Ada><p class=note>"), ["input “Ada”: new"], []),
    "one over another": (add(".note{position:relative;top:-60px;background:#fff}"),
                         ["p.note “Saved as you go.”: background-color transparent → #ffffff, position static → relative, moved up 60 px"], []),
}


@pytest.mark.parametrize("name", FAULTS)
def test_one_change_is_told_and_nothing_else(site, name):
    new, own, followed = FAULTS[name]
    assert site(FILES, {**FILES, **new}) == (own, followed, [])


REACH = {"index.html": """<!doctype html><meta charset=utf-8><title>Till</title><link rel=stylesheet href=styles.css><h1>Hygge type</h1><ul><li class=choice>Bread</li><li>Milk</li></ul>
<div class=deck><article class=card>Loaf<b class=flag>New</b></article></div><div class=bare><img src=map.svg width=200 height=100 alt="The harbour"></div><p class=end>End</p>""", "map.svg": MAP,
    "styles.css": "*{box-sizing:border-box;margin:0}body{font:16px/24px sans-serif;padding:40px}h1{font-size:96px;line-height:60px}ul{padding:16px 40px}.card{position:relative;width:300px;height:120px;margin:80px 0;padding:20px;"
                  "background:#fff;box-shadow:0 24px 80px #0008}.flag{position:absolute;top:-30px;right:-40px;padding:8px;background:#246;color:#fff}.bare{position:relative;height:0}.bare img{position:absolute;left:400px;top:-180px}"}


@pytest.mark.parametrize("rule, own", [
    ("h1{color:#c00}", "h1 “Hygge type”: color #000000 → #cc0000"),  # Its letters are taller than its lines.
    (".choice{color:#c00}", "li.choice “Bread”: color #000000 → #cc0000"),  # The mark stands before the item.
    (".card{opacity:.5}", "article.card “Loaf”: opacity 1 → 0.5"),  # Its flag and its shadow lie outside of it.
    (".card{box-shadow:none}", "article.card “Loaf”: box-shadow #000000 at 53% 0px 24px 80px 0px → none"),
    (".bare{opacity:.5}", "div.bare “The harbour”: opacity 1 → 0.5"),  # No box of its own to look at.
    ("h1{margin-bottom:30px}", "h1 “Hygge type”: margin 0px → 0px 0px 30px"),
])
def test_what_an_element_draws_outside_its_box_belongs_to_it(site, rule, own):
    changed = {**REACH, "styles.css": REACH["styles.css"] + rule}
    assert site(REACH, changed)[0] == [own]


def test_the_parts_that_a_rule_draws_outside_an_elements_new_box_belong_to_it(site):
    page = plain("<h2>Boats</h2><p>Ask for a <b class=tag>rope</b> here</p><div class=bubble>Words</div><p class=edge>Mail</p><nav><a class=link>Prices</a></nav>", "p,nav{margin:20px 0}.tag,.bubble,.edge{position:relative}.bubble,.edge{width:200px}"
                 "h2::after{content:'';display:block;width:60px;height:6px;margin-top:8px;background:#246}.tag::after{content:'';display:inline-block;width:16px;height:10px;background:#246}.bubble::after{content:'';position:absolute;top:100%;left:20px;border:8px solid transparent;"
                 "border-top-color:#246}.edge::after{content:'';position:absolute;top:-10px;right:-10px;width:16px;height:16px;background:#246}.link{text-decoration:underline;text-underline-offset:4px}")
    rules = "h2::after{height:2px}.tag::after{width:10px}.bubble::after{border-top-color:#c33}.edge::after{background:#c33}.link{text-underline-offset:10px}"
    own, _, _ = site(page, {**page, "styles.css": page["styles.css"] + rules})
    assert len(own) == 5 and all(any(part in line for line in own) for part in ("h2::after: height 6px → 2px", "b.tag::after: width 16px → 10px", "div.bubble::after: border", "p.edge::after: background-color", "a.link “Prices”: text-underline-offset 4px → 10px")), own


def test_room_that_somebody_put_between_two_things_is_told_beside_a_change_elsewhere(site):
    own, _, _ = site(plain("<p class=note>Note</p><p>One</p>@<p>Two</p>".replace("@", "")), plain("<p class=note>Note</p><p>One</p><div style=height:40px></div><br><br><p>Two</p>", ".note{color:#c33}"))
    assert own == ["div: new", "body: empty lines none → 2", "p.note “Note”: color #000000 → #cc3333"], own


@pytest.mark.parametrize("beside", ["", "header{color:#c33}"])
def test_what_makes_only_the_page_longer_is_told_by_name(site, beside):
    page = "<header>Top</header><div class=tall></div><footer><p class=last>Foot</p>@</footer>"
    old = plain(page.replace("@", ""), ".tall{height:1500px}")
    told = ["header “Top”: color #000000 → #cc3333"] if beside else []
    own, followed, _ = site(old, plain(page.replace("@", ""), ".tall{height:1500px}.last{margin-bottom:24px}" + beside))
    assert sorted(own) == sorted([*told, "p.last “Foot”: margin 0px → 0px 0px 24px"]) and followed == ["The page is 24 px taller"], (own, followed)
    float_ = "<div class=side><p>One</p>{}</div>"
    own, followed, _ = site(plain(page.replace("@", float_.format("")), ".tall{height:1500px}.side{float:left}"), plain(page.replace("@", float_.format("<p>Two</p>")), ".tall{height:1500px}.side{float:left}" + beside))
    assert sorted(own) == sorted([*told, "p:nth-of-type(2) “Two”: new"]) and followed == ["The page is 24 px taller"], (own, followed)


def test_a_box_put_around_others_or_taken_from_them_moved_none_of_them(site):
    page = "<h2>{}</h2>{}<table><tr><td>Ada</td></tr></table><button>Go</button>{}"
    short, long = "Open today", "Open today and on every other day of the week, from six in the morning until the last boat has come in, and in the summer for one more hour than that, as the light is good until then"
    bare, wrapped = plain(page.format(short, "", "")), plain(page.format(long, "<div class=wrap><div>", "</div></div>"))
    for old, new in ((bare, wrapped), ({**wrapped, "index.html": wrapped["index.html"].replace(long, short)}, {**bare, "index.html": bare["index.html"].replace(short, long)})):
        own, followed, _ = site(old, new)
        assert len(own) == 1 and own[0].startswith("h2 “Open today") and followed == ["Other elements moved 24 px down"], (own, followed)


def wrap(name, box="div class=wrap", more="<p class=in>{0} came in</p>"):
    """A heading and words, with a box around them in the new version."""
    return f"«¦<{box}>»<h2>{name}</h2>{more.format(name)}«¦</{box.split()[0]}>»"


def card(name, words="Came in"):
    return f"<div class=card><h2>{name}</h2><p>{words}</p></div>"


def test_what_a_box_around_others_does_to_them_is_told_beside_other_changes(site):
    boxes = {"One": "padding-left:40px", "Two": "margin-top:40px", "Three": "margin-bottom:40px", "": "", "Four": "max-width:600px", "Five": "max-width:600px;margin:auto", "Six": "display:flex", "Seven": "background:#eef"}
    page = "".join(wrap(name, f"div style='{looks}'") if name else "<p class=next>Next</p>" for name, looks in boxes.items())
    old, new = both(f"{page}<section>{wrap('Eight', 'div style=padding-bottom:40px')}</section>«¦<div style=position:relative>»<section><b class=tip>Tip</b><p>Late</p></section>«¦</div>»",
                    "h1{color:«#000¦#c33»;margin-bottom:«0¦12»px}.in{text-align:right}.tip{position:absolute;top:0;left:0}")
    for own in (site(old, new)[0], site(new, old)[0]):
        assert len(own) == 8 and all(any(says in line for line in own) for says in (
            "h1 “Till”: color", "h2 (such as “One”, “Four” and “Five”): 40 to ", "p.in (such as “One came in”, “Four came in” and “Five came in”): 40 to ", " “Two”: moved ", "p.next “Next”: moved ", "“Seven”: ", " “Eight”: ", "b.tip “Tip”: moved ")), own


# Boxes that do nothing to what is in them, wherever they stand, and an edit that moves or resizes it all.
IDLE = {
    "beside a margin": (f"{wrap('Boats')}<nav>{wrap('Ropes', 'a class=wrap', '')}</nav><div>{wrap('Knots', 'div class=near')}</div>{wrap('Sails', 'div class=clear')}«¦<div>»{wrap('Masts')}«¦</div><div class=wrap>»{card('Sloop')}«¦</div>»"
                        f"«¦<section class=list>»{card('Ketch')}{card('Yawl')}«¦</section>»<ul>«¦<li><ul>»<li class=row>Ada</li><li class=row>Ben</li>«¦</ul></li>»</ul><footer>End</footer>",
                        "h1{margin-bottom:«0¦12»px}nav{display:flex}.near{position:relative}.clear::after{content:'';display:table;clear:both}ul{padding:0;list-style:none}", ["h1 “Till”: margin"]),
    "around words that the page has elsewhere": (f"{wrap('Boats')}<div class=note>{wrap('Boats')}</div>{card('Boats')}«¦<div class=list>»{card('Boats')}«¦</div>»<footer>End</footer>", "h1{margin-bottom:«0¦12»px}", ["h1 “Till”: margin"]),
    "in what was edited around them": (f"<section class=part>{wrap('Boats')}<footer>End</footer></section><section class=grid><p>First</p>{wrap('Ropes', more='')}<p>Last</p></section><nav><b>Home</b>{wrap('Knots', more='')}<b>Help</b></nav><section class=flat>{wrap('Sails')}</section>",
                                       ".part{padding:«20¦40»px}.grid,.flat{display:grid;gap:«8¦24»px}nav{display:flex;align-items:start;padding:«8¦20»px}.flat .wrap{display:contents}", ["2 × section (such as “First” and “Sails”): gap", "section.part “Boats”: padding", "nav “Home”: padding"]),
    "in letters of another size": (f"{wrap('Boats')}<div class=note>{wrap('Ropes')}</div><footer>End</footer>", "body{font-size:«16¦20»px;line-height:1.5}h2{margin-top:1em}", ["body: font-size"]),
}


@pytest.mark.parametrize("name", IDLE)
def test_a_box_that_does_nothing_is_not_told_beside_what_moves_it(site, name):
    body, looks, told = IDLE[name]
    old, new = both(body, looks + ".card{border:1px solid #ccc;padding:4px}")
    for own in (site(old, new)[0], site(new, old)[0]):
        assert len(own) == len(told) and all(line.startswith(says) for line, says in zip(own, told)), own


def test_what_was_edited_as_it_was_put_in_a_box_is_told_and_not_the_box(site):
    page = f"«¦<div class=wrap>»{card('Sloop', 'Came «in¦out» today')}«¦</div><div class=list>»{card('Ketch')}«¦{card('Yawl')}</div>»<div class='«flex wide pale¦grid deep rich»'><div class=inner><h2>Boats</h2><p>Came in</p></div></div><footer>End</footer>"
    old, new = both(page, "h1{margin-bottom:«0¦12»px}.card{border:1px solid #ccc;padding:4px}.pale{padding:8px;background:#eef}.rich{padding:20px;background:#fee}")
    for (own, _, _), yawl, words in ((site(old, new), "new", "“Came in today” → “Came out today”"), (site(new, old), "gone", "“Came out today” → “Came in today”")):
        assert len(own) == 4 and all(any(says in line for line in own) for says in (f"“Yawl”: {yawl}", "h1 “Till”: margin", words, "“Boats”: background-color")), own


@pytest.mark.parametrize("old, new, looks, told", [
    ("<div class=stack><p>One</p><p>Two</p><p>Three</p></div>", "<div class=stack><p>One</p><div></div><p>Two</p><p>Three</p></div>", ".stack{display:grid;gap:16px}", "p:nth-of-type(2) “Two”: moved down 16 px"),
    ("<div class=high><p>One</p><p>Two</p></div>", "<div class=high><p>One</p><p class=gap></p><p>Two</p></div>", ".high{height:200px}.gap{margin:30px}", "p:nth-of-type(3) “Two”: moved down 30 px"),
    ("<button>One</button><button>Two</button>", "<button>One</button> <button>Two</button>", "", "button:nth-of-type(2) “Two”: moved right")])
def test_what_moved_for_no_reason_that_is_told_is_told_itself(site, old, new, looks, told):
    own, _, _ = site(plain(old, looks), plain(new, looks + "h1{color:#c33}"))
    assert own[0] == "h1 “Till”: color #000000 → #cc3333" and own[-1].startswith(told), own


def test_parts_of_a_drawing_that_trade_their_inks_are_told_beside_another_change(site):
    def page(ink, *lit):  # Which of three bars is lit, and how many of five stars.
        bars = "".join(f"<rect class={'on' if i == lit[0] else 'off'} x={i * 50} width=40 height=60 />" for i in range(3))
        stars = "".join(f"<circle class={'on' if i < lit[1] else 'off'} cx={12 + i * 24} cy=12 r=9 />" for i in range(5))
        return plain(f"<svg id=bars width=200 height=80>{bars}</svg><svg id=stars width=120 height=24>{stars}</svg>", ".off{fill:#ccd}.on{fill:#246}h1{color:%s}" % ink)

    assert site(page("#111", 0, 3), page("#c33", 1, 4))[0] == ["2 × svg (such as #bars and #stars): drawn differently", "h1 “Till”: color #111111 → #cc3333"]


def test_another_ink_of_the_page_changes_nothing_that_has_its_own(site):
    # Colours that are written, and those of the text only by chance, before or after; and a film that a header with words lies over.
    page = "<header>Quay</header><p class=a>Rope</p><p class=b>Knot</p><p class=c>Mast</p><p class=d>Keel</p><iframe srcdoc='<p>Film</p>' title=Film></iframe><section></section>"
    looks = "body{color:%s}header{position:sticky;top:0;z-index:2;height:50px;background:#fff}iframe{display:block;border:0;width:100%%;height:1200px}section{height:900px}.a{border:1px solid #111}.b{outline:2px solid #c33}.c{text-decoration:underline #111}.d{box-shadow:0 0 0 2px}"
    assert site(plain(page, looks % "#111"), plain(page, looks % "#c33"))[0] == ["body: color #111111 → #cc3333"]
    assert site(plain(page, looks % "#111"), plain(page, looks.replace("1px solid #111", "1px solid #c33") % "#111"))[0] == ["p:nth-of-type(1) “Rope”: border 1px solid currentcolor → 1px solid #cc3333"]


def test_a_page_that_runs_from_right_to_left_now_is_told_by_that_alone(site):
    old = plain("<ul><li>One</li></ul><p class=in>Two</p>", ".in{margin-inline-start:20px;border-inline-start:4px solid #246}")
    own, _, _ = site(old, {**old, "index.html": old["index.html"].replace("<meta charset=utf-8>", "<html dir=rtl><meta charset=utf-8>")})
    assert own == ["html: direction ltr → rtl"], own
    own, _, _ = site(*both("<html dir=«ltr¦rtl»><ul class=«wide¦far»><li>One</li></ul><table><tr><td bgcolor=«#eef¦#fee»>Two</td></tr></table>", ".wide{margin-left:20px}.far{margin-left:60px}"))
    assert len(own) == 3 and all(any(line.startswith(one) for line in own) for one in ("html: direction ltr → rtl", "ul.far “One”: margin 0px 0px 0px 20px → 0px 0px 0px 60px", "td “Two”: background-color #eeeeff → #ffeeee")), own


# Pictures of every kind that show something else now, on a page whose other ink and new line could explain that they look different.
PICTURED = """{new}<canvas data-rows="{rows}" width=200 height=60></canvas><iframe src=card.html title=Card height=60></iframe><iframe srcdoc="<p>{words}</p>" title=Note height=60></iframe><video poster={still} width=200 height=100></video>
<svg width=40 height=40 aria-label=Cart><use href=icons.svg#cart /></svg><script>const chart = document.querySelector("canvas"), pen = chart.getContext("2d"); chart.dataset.rows.split(",").forEach((row, i) => pen.fillRect(i * 40, 60 - row * 6, 30, row * 6));</script>"""


def test_a_picture_that_shows_something_else_is_told_beside_what_could_explain_it(site):
    icons, card = '<svg xmlns="http://www.w3.org/2000/svg"><symbol id="cart" viewBox="0 0 24 24"><path d="M3 4h3l3 11h9"/></symbol></svg>', "<!doctype html><title>Card</title><p>Open daily</p>"
    was = {"new": "", "rows": "3,7", "words": "Low water", "still": "map.svg"}
    old = {**plain(PICTURED.format(**was)), "icons.svg": icons, "card.html": card, "quay.svg": MAP.replace("#246", "#c33")}
    stirred = {**old, **plain(PICTURED.format(**{**was, "new": "<p>A new line</p>"}), "body{color:#246}")}
    quiet, _, _ = site(old, stirred)
    assert len(quiet) == 2 and any(line.startswith("body: color") for line in quiet) and any(line.endswith("“A new line”: new") for line in quiet), quiet
    own, _, _ = site(old, {**stirred, **plain(PICTURED.format(new="<p>A new line</p>", rows="3,2", words="High water", still="quay.svg"), "body{color:#246}"), "icons.svg": icons.replace("11h9", "14h6"), "card.html": card.replace("daily", "never")})
    assert all(any(line.startswith(one) for line in own) for one in ("2 × iframe (such as “Note” and “Card”): drawn", "canvas: drawn", "video: drawn", "svg “Cart”: drawn")), own


def test_a_film_or_a_frame_under_words_is_told_by_its_file(site):
    page = "<div class=hero><video poster=still.svg></video><h2>Boats</h2></div><div class=hero><iframe src=card.html title=Card></iframe><h2>Ropes</h2></div>"
    looks = "body{color:«#111¦#246»}.hero{position:relative;height:100px}.hero *{position:absolute;inset:0;width:100%;height:100%}"
    old, new = ({**files, "still.svg": still, "card.html": f"<!doctype html><title>Card</title><p>{word}</p>"} for files, still, word in zip(both(page, looks), (MAP, MAP.replace("#246", "#c33")), ("Low", "High")))
    assert site(old, {**new, "still.svg": old["still.svg"], "card.html": old["card.html"]})[0] == ["body: color #111111 → #224466"]
    own, _, _ = site(old, new)
    assert own == ["body: color #111111 → #224466", "video: another file under the same name", "iframe “Card”: a file of the page in it changed"], own


ICONS = {"index.html": PAGE.replace("<p class=note>", "<p class=note><svg viewBox='0 0 20 20' width=20 height=20><circle cx=10 cy=10 r=8 fill=currentColor /></svg><svg viewBox='0 0 20 20' width=20 height=20><circle class=dot cx=10 cy=10 r=8 /></svg>"),
         "styles.css": STYLE, "map.svg": MAP.replace("#cde", "none")}


@pytest.mark.parametrize("files, own, followed", [
    (add("body{color:#246}"), ["body: color #16181d → #224466"], ["Drawn differently with it: svg:nth-of-type(1)"]),  # It takes the ink of the text.
    (add(".dot{fill:#c00}"), ["svg:nth-of-type(2): drawn differently"], []),
    (add("body{background:#eef}"), ["body: background-color transparent → #eeeeff"], ["Drawn differently with it: svg:nth-of-type(1), svg:nth-of-type(2), #chart and img"]),  # They let the ground through.
    ({**add("body{background:#eef}"), "map.svg": ICONS["map.svg"].replace('r="20"', 'r="30"')}, ["body: background-color transparent → #eeeeff", "img “The harbour”: drawn differently"], ["Drawn differently with it: svg:nth-of-type(1), svg:nth-of-type(2) and #chart"]),
])
def test_a_picture_that_looks_different_with_what_holds_it_follows(site, files, own, followed):
    told = site(ICONS, {**ICONS, **files})
    assert (told[0], [line for line in told[1] if line.startswith("Drawn")]) == (own, followed)


DRAWINGS = "".join(f"<svg viewBox='0 0 24 24' width={size} height={size} fill=none stroke=#333 stroke-width=1.5>{shape}</svg>" for size in (16, 24, 40) for shape in (
    "<path d='M5 12h14M13 6l6 6-6 6'/>", "<circle cx=12 cy=12 r=3 /><path d='M12 2v4M12 18v4M4.9 4.9l2.8 2.8M2 12h4M18 12h4'/>", "<path d='M2 12c2-8 4-8 6 0s4 8 6 0 4-8 6 0'/>", "<text x=2 y=17 font-size=14 fill=#333 stroke=none>Ag9</text>"))


def test_a_drawing_at_another_part_of_a_pixel_is_the_same_drawing_until_its_ink_changes(site):
    lens = "<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='#999' stroke-width='2'><circle cx='7' cy='7' r='5'/><path d='M11 11l4 4'/></svg>"
    old = {"index.html": f"<!doctype html><meta charset=utf-8><title>Icons</title><link rel=stylesheet href=styles.css><p class=above>Above</p><div class=row>{DRAWINGS}</div><input value=Quay>", "lens.svg": lens,
           "styles.css": ".above{height:40px;background:#eee}input{margin-top:20px;padding-left:32px;background:url(lens.svg) 8px 50% no-repeat}"}
    lower = {**old, "styles.css": old["styles.css"].replace("40px", "52.4px")}
    own, followed, _ = site(old, lower)
    assert own == ["p.above “Above”: height 40px → 52.4px, 40 → 52 px tall"] and followed == ["Other elements moved 12 px down"]
    own, _, _ = site(old, {**lower, "styles.css": lower["styles.css"] + "svg:first-child *{stroke:#666}"})
    assert own[1:] == ["svg:nth-of-type(1): drawn differently"]
    assert site(old, {**lower, "lens.svg": lens.replace("#999", "#777")})[0][1:] == ["input “Quay”: drawn differently"]
    assert site(old, {**old, "styles.css": old["styles.css"] + "text{fill:#555}"})[0] == ["3 × svg (such as “Ag9”): drawn differently"]


TALL = {"index.html": "<!doctype html><meta charset=utf-8><title>Tides</title><link rel=stylesheet href=styles.css><h1>Tides</h1><i class=gap></i>"
                      + "".join(f"<section><h2>Harbour {n}</h2><p>Low water at {n}.</p></section>" for n in range(6)), "map.svg": MAP,
        "styles.css": "*{box-sizing:border-box;margin:0}body{font:16px/24px sans-serif;padding:40px}h1{font-size:40px;line-height:48px}.gap{display:block;height:30px}section{height:500px;padding-top:60px}"}


@pytest.mark.parametrize("rule, own, far", [
    ("h1{line-height:62.4px}", "h1 “Tides”: line-height 48px → 62.4px, 48 → 62 px tall", "14"),  # What lies below is smoothed anew, on every screen of the page.
    ("h1{line-height:48.4px}", "", ""),  # Too little for anyone to see.
    (".gap{height:50px}", "i.gap: height 30px → 50px, 30 → 50 px tall", "20"),  # Nothing shows that it grew.
])
def test_what_only_made_way_is_never_the_change(site, rule, own, far):
    told = site(TALL, {**TALL, "styles.css": TALL["styles.css"] + rule})
    assert told == ([own] if own else [], [f"Other elements moved {far} px down", f"The page is {far} px taller"] if far else [], [])


def test_a_drawing_over_a_photograph_shows_another_part_of_it_once_it_moved(site):
    icon = "<svg viewBox='0 0 24 24' width=24 height=24 fill=none stroke=#fff stroke-width=2><path d='M12 3v18M5 14l7 7 7-7'/></svg>"
    old = {"index.html": f"<!doctype html><meta charset=utf-8><title>Quay</title><link rel=stylesheet href=styles.css><header><h1>Quay</h1><p>Down {icon}</p></header>",
           "styles.css": "body{margin:0}header{height:600px;padding:40px;color:#fff;background:repeating-linear-gradient(170deg,#123 0 9px,#357 19px,#123 30px)}h1{height:60px;margin:0}"}
    own, followed, _ = site(old, {**old, "styles.css": old["styles.css"].replace("height:60px", "height:73.5px")})
    assert own == ["h1 “Quay”: height 60px → 73.5px, 60 → 74 px tall"] and followed == ["Drawn differently with it: svg", "Other elements moved 14 px down"]
    # One that stays in sight comes to lie on an even ground, where its own ink tells.
    pinned = {"index.html": old["index.html"].replace(icon, f"<b class=pin><i></i>{icon}</b>") + "<section></section>", "styles.css": old["styles.css"] + ".pin{position:fixed;top:200px;left:300px}i{display:block;height:0}section{height:2000px;background:#123}"}
    new = {"index.html": pinned["index.html"].replace("#fff", "#fb0"), "styles.css": pinned["styles.css"].replace("height:0", "height:10px")}
    assert "svg: drawn differently, moved down 10 px" in site(pinned, new)[0] and not any("drawn" in line for line in site(pinned, {**new, "index.html": pinned["index.html"]})[0])


def test_words_that_came_over_another_part_of_a_picture_did_not_change_by_themselves(site):
    page = """<div class=sky><canvas width=1400 height=700></canvas><header>Quay</header><ol><li>The van</li><li>Music</li><li>Chalk</li></ol></div>
      <script>const pen = document.querySelector("canvas").getContext("2d"); pen.fillStyle = "#89a"; for (let y = 115; y < 700; y += 60) pen.fillRect(900, y, 3, 9);</script>"""
    style = ".sky{position:relative;height:700px}canvas{position:absolute;top:0;left:0}header{height:%dpx}ol{padding:0;list-style:none}li{position:relative;line-height:60px}"
    own, followed, _ = site(plain(page, style % 95), plain(page, style % 99))
    assert own == ["header “Quay”: height 95px → 99px, 95 → 99 px tall"]
    assert followed == ["Drawn differently with it: li:nth-of-type(1), li:nth-of-type(2) and li:nth-of-type(3)", "Other elements moved 4 px down"]


def test_what_an_element_borrows_from_a_definition_elsewhere_is_part_of_its_look(site):
    page = """<header>Quay</header><p class=soft>Nine a month</p><img class=soft src=map.svg width=200 height=100 alt=Map><p>Cart <svg width=24 height=24><circle cx=12 cy=12 r=9 fill='url(#ink)' /></svg></p>
      <svg width=0 height=0><filter id=soft><feGaussianBlur stdDeviation={} /></filter><linearGradient id=ink href='#stops' /><linearGradient id=stops><stop stop-color='{}' /></linearGradient></svg>"""
    style = "header{height:%dpx}.soft{filter:url(#soft)}body{background:linear-gradient(170deg,#fff,#9ab)}"
    old, new = ({**plain(page.format(*given), style % tall), "map.svg": MAP} for given, tall in (((1, "#c00"), 95), ((2, "#00c"), 99)))
    assert site(old, new)[0] == ["header “Quay”: height 95px → 99px, 95 → 99 px tall", "p.soft “Nine a month”: drawn differently, moved down 4 px", "img.soft “Map”: drawn differently, moved down 4 px",
                                 "p > svg: drawn differently"]


PARTS = "".join(f"<section>Part {n}</section>" for n in range(5))
SPRITE = "<svg hidden><symbol id=cart viewBox='0 0 24 24'><path d='M3 4h3l3 11h9'/></symbol></svg><p>Cart <svg width=24 height=24 fill=none stroke=currentColor><use href='#cart'/></svg></p>"
ROWS = "<ul><li>Bread</li><li>Milk and honey</li><li>Salt</li></ul>"
FADE = ".turn{display:inline-block;width:60px;animation:turn 3s infinite}@keyframes turn{0%,100%{opacity:0}20%,80%{opacity:1}}"
# Pages on which something stands in the way of the answer: the old page, the new one, what changed, and what only followed.
SMALL = {
    "a form that hands out its fields by names of its own": (plain("<form><input type=hidden name=id value=4><input name=children value=2></form>"), plain("<form><input type=hidden name=id value=4><input name=children value=2></form>", "h1{color:#c00}"),
                                                             ["h1 “Till”: color #000000 → #cc0000"], []),
    "a form whose fields have the names of what is asked of an element": (*(plain(f"<form class=hail style='margin:8px'>{''.join(f'<input name={name}>' for name in ('style', 'attributes', 'localName', 'parentElement'))}</form><p>{word}</p>") for word in ("One", "Two")),
                                                                          ["p “Two”: “One” → “Two”"], []),
    "a file with a larger picture": (plain("<p><img src=map.svg alt=Map></p><p>End</p>"), {**plain("<p><img src=map.svg alt=Map></p><p>End</p>"), "map.svg": MAP.replace('width="200" height="100"', 'width="260" height="130"', 1)},
                                     ["img “Map”: drawn differently, 200 × 100 → 260 × 130 px"], ["Other elements moved 30 px down"]),
    "a field with more rows": (plain("<p><textarea rows=2>Words</textarea></p><p>End</p>", "textarea{font:16px/20px monospace;border:0;padding:0}"), plain("<p><textarea rows=6>Words</textarea></p><p>End</p>", "textarea{font:16px/20px monospace;border:0;padding:0}"),
                               ["textarea “Words”: rows 2 → 6, 40 → 120 px tall"], ["Other elements moved 80 px down"]),
    "a part of a drawing that lies elsewhere": (plain(SPRITE), plain(SPRITE.replace("h9", "h6")), ["p > svg: drawn differently"], []),
    "a margin that comes out of its box": (plain("<main><h2>Goods</h2><p>One</p></main>"), plain("<main><h2>Goods</h2><p>One</p></main>", "h2{margin-top:16px}"), ["h2 “Goods”: margin 0px → 16px 0px 0px"], ["Other elements moved 16 px down"]),
    "another order in a list that grew": (plain(ROWS, "ul{padding:10px}"), plain(ROWS.replace("<li>Bread</li><li>Milk and honey</li>", "<li>Milk and honey</li><li>Bread</li>"), "ul{padding:20px}"),
                                          ["ul “Milk and honey”: padding 10px → 20px, 92 → 112 px tall", "li:nth-of-type(1) “Milk and honey”: moved up 14 px and right 10 px"], []),
    "words that take turns": (plain("<p>Built <b class=turn>fast</b></p>", FADE), plain("<p>Built <b class=turn>slow</b></p>", FADE), ["b.turn “slow”: “fast” → “slow”, out of sight"], []),
    "a field whose words look like an address": (plain("<p><input placeholder='https://[your-domain]/hook'></p>", "input{background:none;border:0;width:300px}"), plain("<p><input placeholder='https://[your-domain]/hook'></p>", "input{background:none;border:0;width:300px}p{background:#def}"),
                                                 ["p “https://[your-domain]/hook”: background-color transparent → #ddeeff"], ["Drawn differently with it: input"]),
    "the end of a page": (plain(f"{PARTS}<footer>Harbour Street 4</footer>", "section{height:400px}footer{height:300px;background:#123;color:#fff}"), plain(PARTS, "section{height:400px}"), ["footer “Harbour Street 4”: gone"], ["The page is 300 px shorter"]),
    "what a box holds below its edge": (plain(f"<div class=box>{PARTS}</div>", "section{height:80px}.box{height:200px;overflow:auto}"), plain(f"<div class=box>{PARTS}</div>", "section{height:80px}.box{height:200px;overflow:auto}section:last-child{color:#c00}"),
                                        ["section:nth-of-type(5) “Part 4”: color #000000 → #cc0000, out of sight"], []),
    "a layout that comes to the same": (plain("<nav><p>Home</p></nav>", "nav{position:fixed;left:-300px;width:200px}"), plain("<nav><p>Home</p></nav>", "nav{position:fixed;left:-300px;width:200px;display:grid;z-index:3}"), [], []),
    "one that comes where another does by scrolling": (
        plain("<div class=tall></div><div class=late hidden>Late</div><script>addEventListener('scroll', () => document.querySelector('.late').hidden = scrollY < 300)</script>", ".tall{height:2400px}.late{position:fixed;top:0;right:0}"),
        plain("<div class=promo>Buy now</div><div class=tall></div><div class=late hidden>Late</div><script>addEventListener('scroll', () => document.querySelector('.late').hidden = scrollY < 300)</script>", ".tall{height:2400px}.late{position:fixed;top:0;right:0}"),
        ["div.promo “Buy now”: new"], ["Other elements moved 24 px down", "The page is 24 px taller"]),
}


@pytest.mark.parametrize("name", SMALL)
def test_nothing_on_a_page_stands_in_the_way_of_the_answer(site, name):
    old, new, own, followed = SMALL[name]
    assert site(old, new) == (own, followed, [])


@pytest.mark.parametrize("size", [LAPTOP, PHONE])
def test_an_icon_in_another_ink_is_told_wherever_it_went(site, size):
    own, followed, _ = site(ICONS, {**ICONS, **add(".dot{fill:#c00}h1{margin-bottom:30px}")}, size)
    assert own == ["h1 “Team”: margin 0px 0px 8px → 0px 0px 30px", "svg:nth-of-type(2): drawn differently"] and not any(line.startswith("Drawn") for line in followed)


def test_what_moves_by_the_clock_is_at_the_same_point_when_the_page_grew(site):
    old = {"index.html": "<!doctype html><meta charset=utf-8><title>Buoy</title><link rel=stylesheet href=styles.css><canvas id=sea width=300 height=100></canvas><section>Low</section><script>const pen = sea.getContext('2d');"
                         "(function draw(time) { pen.clearRect(0, 0, 300, 100); pen.fillRect(150 + 140 * Math.sin(time / 300), 40, 10, 10); requestAnimationFrame(draw); })(0)</script>", "styles.css": "body{margin:0}section{height:4000px}"}
    new = {"index.html": old["index.html"].replace("sea.getContext", "document.querySelector('canvas').getContext"), "styles.css": "body{margin:0}section{height:4700px}"}
    assert site(old, new)[:2] == (["section “Low”: height 4000px → 4700px, 4,000 → 4,700 px tall"], ["The page is 700 px taller"])


def test_what_is_wrong_now_is_told_first(site):
    own, followed, wrong = site(FILES, {**FILES, **swap("style", "canvas{max-width:100%", "canvas{")}, PHONE)
    assert own == ["#chart: max-width 100% → none, 342 × 91 → 600 × 160 px"] and followed == ["Other elements moved 69 px down"]
    assert wrong == ["runs 234 px past the edge of its screen"]
    assert site(FILES, {**FILES, **swap("page", "const pen", "queueMicrotask(() => { throw new Error('gone wrong'); }); const pen")}) == ([], [], ["logs Uncaught: Error: gone wrong"])


def test_a_file_that_is_missing_now_is_told_without_what_its_address_asks_for(site):
    asks = "<script>for (const _ of [1, 2]) fetch(`prices.json?sig=${Math.random()}`)</script>"  # Another address on each visit, and perhaps a key.
    own, followed, (wrong,) = site(plain("<p>Words</p>"), plain(f"<p>Words</p>{asks}"))
    assert (own, followed) == ([], []) and wrong.startswith("logs Failed to load resource: ") and wrong.endswith(" (/prices.json)")
    assert site(FILES, {**FILES, **add("@media(max-width:600px){h1{font-size:24px}}")}, PHONE)[0] == ["h1 “Team”: font-size 32px → 24px"]


@pytest.mark.parametrize("before, now, same", [
    ("matrix(0.12345, 0, 0, 1, 0, 0)", "matrix(0.12352, 0, 0, 1, 0, 0)", True), ("12.301px", "12.312px", True), ("12.3px", "12.4px", False),
    ("0.5", "0.51", False), ("12px solid", "12px dashed", False)])
def test_a_difference_of_a_hair_is_none(before, now, same):
    assert FORGE.compare_elements._by_a_hair(before, now) is same


WORDS = "<svg width=300 height=60><foreignObject width=300 height=60><p>Order is {}</p></foreignObject></svg>"
SHOWN = "<svg width=200 height=100><image href=map.svg width=200 height=100 /></svg>"
CLOSED = "<button>Open</button><dialog><img src=map.svg alt=Plan width=200 height=100></dialog>"
GROUND = "header{height:%spx}.hero{height:300px;background:url(map.svg)}"
LIST = "<select><option>One, by far the longest</option><option>Two</option>{}</select>"
OTHER = {"map.svg": MAP.replace('r="20"', 'r="26"')}
# What a picture of the page does not show, or shows only once something else moved.
FAR = {
    "a page in a drawing": (plain(WORDS.format("paid")), plain(WORDS.format("lost")), ["p “Order is lost”: “Order is paid” → “Order is lost”"]),
    "a file in a drawing": (plain(SHOWN), {**plain(SHOWN), **OTHER}, ["svg: drawn differently"]),
    "a picture in a dialog that is closed": (plain(CLOSED), {**plain(CLOSED), **OTHER}, ["img “Plan”: another file under the same name, out of sight"]),
    "a ground that moved": (plain("<header></header><div class=hero>Sea</div>", GROUND % 40), {**plain("<header></header><div class=hero>Sea</div>", GROUND % 60), **OTHER}, ["header: height 40px → 60px, 40 → 60 px tall", "div.hero “Sea”: drawn differently"]),
    "a choice in a list that is closed": (plain(LIST.format("")), plain(LIST.format("<option>Three</option>")), ["select “One, by far the longest”: options “One, by far the longest, Two” → “One, by far the longest, Two, Three”"]),
    "the title": (plain("<p>Goods</p>"), {name: body.replace("<title>Till", "<title>Shop") for name, body in plain("<p>Goods</p>").items()}, ["html: title “Till” → “Shop”"]),
    "a key in an address": (plain("", "h1{background:url('map.svg?key=one')}"), {**plain("", "h1{background:url('sea.svg?key=two')}"), "sea.svg": OTHER["map.svg"]}, ["h1 “Till”: background-image url(\"/map.svg\") → url(\"/sea.svg\")"]),
}


@pytest.mark.parametrize("name", FAR)
def test_what_a_picture_does_not_show_by_itself_is_told(site, name):
    old, new, own = FAR[name]
    assert sorted(site(old, new)[0]) == sorted(own)


def test_two_addresses_that_differ_by_a_key_alone_are_told_without_it():
    fact, told = FORGE.compare_elements.Fact, FORGE.compare_words.fact
    assert told(fact("background-image", 'url("/map?key=one")', 'url("/map?key=two")')) == "background-image another value → a new one"
    assert told(fact("words", "/map.png?key=one", "/map.png?key=two"), "img") == "shows another map.png"
    assert told(fact("words", "See /report?key=one", "See /report?key=two"), "p") == "says another “See /report”"


def test_long_words_are_told_by_the_part_that_differs():
    fact, told = FORGE.compare_elements.Fact, FORGE.compare_words.fact
    words = "The harbour opens at six in the morning on every day of the week but Sunday."
    assert told(fact("words", words, words.replace("Sunday", "Monday"))) == "“… Sunday.” → “… Monday.”"
    assert told(fact("words", words, f"{words} Bring a rope.")) == "“…” → “… Bring a rope.”"
    assert told(fact("words", words, words.replace("harbour", "port"))) == "“The harbour opens at six in the morning on ever…” → “The port opens at six in the morning on every d…”"


def test_a_fault_that_was_there_is_none_of_this_change_wherever_its_line_is_now(site):
    faults = "<script>{}\nfunction load() {{ console.error(new Error('no orders')); }} load();{}</script>"
    old = plain(faults.format("", ""))
    assert site(old, plain(faults.format("// Orders\n\n", "")))[2] == []
    (told,) = site(old, plain(faults.format("", "\nconsole.error(new Error('no goods'));")))[2]
    assert told.startswith("logs Console: Error: no goods at ") and "index.html:" in told and "\n" not in told


def test_a_colour_that_a_server_picks_is_not_compared(held):
    visits = []

    def answers(path):
        visits.append(path)
        return f"<!doctype html><title>Team</title><h1>Team</h1><i class=face style='display:block;width:40px;height:40px;background:rgb({len(visits) * 20},0,0)'></i>" if path == "/" else ""

    with server(answers) as address:
        got = FORGE.compare_screen.compare(held, address, address, LAPTOP, {}, 1_800_000_000_000, whole=True)
    assert (got.state, got.unsteady) == ("same", ["i.face"])


def test_what_differs_on_each_visit_is_not_compared_and_named(held):
    visits = []

    def answers(path):
        if path == "/":
            return "<!doctype html><title>Till</title><h1>Till</h1><p id=ticket></p><script>fetch('ticket').then(got => got.json()).then(got => ticket.textContent = `Ticket ${got}`)</script>"
        visits.append(path)
        return str(len(visits))

    with server(answers) as address:
        got = FORGE.compare_screen.compare(held, address, address, LAPTOP, {}, 1_800_000_000_000, whole=True)
    assert (got.state, got.changes, got.unsteady) == ("same", [], ["#ticket"])
    assert "Different on each visit, so not compared: #ticket." in FORGE.compare_report.rest(FORGE.compare_report.answer([FORGE.compare_report.Look("/", 1440, False, got, None, None, False)], "before", notes=[]))


def test_what_is_new_beside_a_notice_that_comes_and_goes_is_told(held):
    visits = []

    def page(more):
        def answers(path):
            if path != "/":
                return ""
            visits.append(path)
            return f"<!doctype html><title>Till</title><h1>Till</h1>{'<div class=notice>Notice</div>' if len(visits) % 2 else ''}{more}<p>End</p>"
        return answers

    with server(page("")) as before, server(page("<section>Goods</section>")) as now:
        got = FORGE.compare_screen.compare(held, before, now, LAPTOP, {}, 1_800_000_000_000, whole=True)
    assert [(change.name, change.facts[0].now) for change in got.changes if change.kind == "own"] == [("section", "new")] and got.unsteady == ["div.notice"]


def test_a_step_that_can_be_taken_once_gives_an_answer_that_says_so(held, tmp_path):
    said, left = ("Ada", "Ada Brook"), [set(), set()]

    def page(side):
        def answers(path):
            if path == "/gone":
                left[side].add(path)
                return "{}"
            return f"<!doctype html><title>Till</title><h1>{said[side]}</h1>{'' if left[side] else '<button onclick=fetch(`gone`)>Delete</button>'}" if path == "/" else ""
        return answers

    with server(page(0)) as before, server(page(1)) as now:
        got = FORGE.compare_screen.compare(held, before, now, LAPTOP, {"do": [{"click": "text=Delete"}]}, 1_800_000_000_000, whole=False, sharp=1)
    assert [(change.name, change.facts[0].now) for change in got.changes] == [("h1", "Ada Brook")] and len(got.shots) == 1
    told = FORGE.compare_report.rest(FORGE.compare_report.answer([FORGE.compare_report.Look("/", 1440, False, got, None, None, False)], "before", notes=[]))
    assert told[0].startswith("Looked at once only, so some of it may be different on each visit: on the second it could not be reached: ")


def test_a_page_that_shows_its_own_address_shows_another_one_in_each_version(site):
    old = plain("<p>Share <b id=here></b></p><input id=link><script>link.value = location.href; here.textContent = location.host</script>")
    assert site(old, {**old, "styles.css": old["styles.css"] + "h1{color:#c00}"}) == (["h1 “Till”: color #000000 → #cc0000"], [], [])
    assert sorted(site.got.unsteady) == ["#here", "#link"]
