"""How each property is written tells a change from what only follows: neither a wider menu nor a row that came explains what somebody wrote anew."""
import re

import pytest

from design_support import FORGE, both, held, plain, site  # noqa: F401

APP = ".app{display:flex}.side{width:«200¦240»px;flex:none;background:#eef}main{flex:1;min-width:0;padding:20px;container-type:inline-size}"
MENU = "aside.side “Menu”: width 200px → 240px"


# What else may explain nearly anything: lines that run the other way, another type size and ink, and a line above.
ABOVE, MORE = "<html dir=«ltr¦rtl»>«¦<p>Above</p>»", "html{font-size:«16¦18»px}main{font-size:«16¦18»px}body{color:«#000¦#312»}"


def beside_a_wider_menu(site, room, looks, above=""):
    """What is told of an edit next to a menu that takes 40 pixels from the room, but for the menu itself and for what else was changed in all of the page."""
    own, followed, _ = site(*both(f"{above}<div class=app><aside class=side>Menu</aside><main>{room}</main></div>", APP + looks))
    assert any(line.startswith(MENU) for line in own), own
    return [line for line in own if not line.startswith((MENU, "p “Above”: new", "html: ", "body: color", "main: font-size"))], followed


# Edits that come to as many pixels as the menu takes, or to half as many, and some that no property with a name of its own tells of.
EDITS = {
    "a mark in the flow": ("<div class=card>Boats</div>", ".card::before{content:'';display:block;height:«8¦4»px;background:#246}", "div.card::before: height 8px → 4px"),
    "the gap before a mark": ("<a class=go>Buy</a>", ".go{display:inline-block}.go::after{content:'→';margin-left:«8¦16»px}", "a.go::after “→”: margin 0px 0px 0px 8px → 0px 0px 0px 16px"),
    "a mark placed by hand": ("<p class=dot>Messages</p>", ".dot{position:relative}.dot::after{content:'';position:absolute;right:«8¦28»px;top:6px;width:12px;height:12px;background:#c33}", "p.dot::after: inset"),
    "a place in the style sheet": ("<p class=pin>Pinned</p>", ".pin{position:absolute;left:«900¦860»px;top:0}", "p.pin “Pinned”: inset 0px auto auto 900px → 0px auto auto 860px"),
    "a share in the page": ("<div class=share style='--share:«40¦60»%'><i></i></div>", ".share i{display:block;width:var(--share);height:6px;background:#246}", "i: width 40% → 60%"),
    "a width in the page": ("<div class=bar style='width:«1200¦1160»px'></div>", ".bar{height:6px;background:#ccc}", "div.bar: width 1200px → 1160px"),
    "where a headline breaks": ("<h3>Ship it «<br>¦»faster with «¦<br>»far less code</h3>", "", "“Ship it ↵ faster with far less code” → “Ship it faster with ↵ far less code”"),
    "a drawing": ("<svg width=100% height=100 viewBox='0 0 600 100' aria-label=Orders><path d='M0 80L300 «20¦60»L600 40' fill=none stroke=#246 /></svg>", "", "svg “Orders”: drawn differently"),
    "the hint in a field": ("<input class=field placeholder=Quay>", ".field::placeholder{color:«#999¦#c33»}", "input.field “Quay”: ::placeholder color #999999 → #cc3333"),
    "the mark of a list": ("<ul><li class=rope>Ropes</li></ul>", ".rope::marker{color:«#999¦#c33»}", "li.rope “Ropes”: ::marker color #999999 → #cc3333"),
    "the edge of letters": ("<p class=big>Quay</p>", ".big{-webkit-text-stroke:«1¦2»px #246}", "p.big “Quay”: -webkit-text-stroke-width 1px → 2px"),
    "a class with its value in brackets": ("<h4 class='type-[«32¦40»px]'>Rope</h4>", r".type-\[«32¦40»px\]{font-size:«32¦40»px}", "h4 “Rope”: font-size 32px → 40px"),
    "one that adds a mark": ("<h5 class='before:ink-[#«246¦c33»]'>Knot</h5>", r".before\:ink-\[\#«246¦c33»\]::before{content:'';display:block;height:4px;background:#«246¦c33»}", "h5::before: background-color #224466 → #cc3333"),
    "one for a state": ("<h6 class='data-[state=open]:bold' data-state=open>Hatch</h6>", r".data-\[state\=open\]\:bold[data-state=open]{letter-spacing:«1¦3»px}", "h6 “Hatch”: letter-spacing 1px → 3px"),
    "a rule for one part of the page": ("<div class=dock><b class=crane>Crane</b></div>", "@scope (.«dock¦deck»){.crane{padding-left:«40¦40»px}}", "b.crane “Crane”: padding 0px 0px 0px 40px → 0px"),
    "how full a bar is": ("<progress max=100 value=«40¦70»></progress>", "progress{width:100%}", "progress: shows 70%, was 40%"),
    "how much a gauge says": ("<meter max=100 value=«30¦80»></meter>", "meter{width:100%}", "meter: shows 80%, was 30%"),
    "where a knob stands": ("<input type=range value=«40¦70»>", "[type=range]{width:100%}", "input “70%”: “40%” → “70%”"),
    "the colour of a bar": ("<progress class=tide value=.4></progress>", ".tide{width:100%;appearance:none}.tide::-webkit-progress-value{background:«#246¦#c33»}", "progress.tide: ::-webkit-progress-value background-color #224466 → #cc3333"),
    "how far a plain ground reaches": ("<p class=ground>Pier</p>", ".ground{padding:8px;background-color:#cde;background-clip:«border-box¦content-box»}", "p.ground “Pier”: background-image none → none content-box"),
    "where a drawing's line runs": ("<svg class=route width=100% height=60 viewBox='0 0 600 60' aria-label=Route><path d='M0 50L300 «10¦40»L600 20' fill=none stroke=#246 /></svg><script>document.querySelector('.route path').style.strokeDasharray = 900</script>", "",
                                    "svg.route “Route”: drawn differently"),
    "where a card may break": ("<p class=whole>Stern</p>", ".whole{«¦break-inside:avoid»}", "p.whole “Stern”: break-inside not set → avoid"),
    "from where a list counts": ("<ol><li value=«3¦7»>Hawser</li></ol>", "", "li “Hawser”: value 3 → 7"),
    "a box that others measure themselves by": ("<div class=hold><b class=fit>Keel</b></div>", ".hold{width:50%;«container-type:inline-size¦»}.fit{font-size:4cqi}", "div.hold “Keel”: container-type inline-size → not set"),
    "an attribute that a rule reads": ("<b class=load data-load=«60¦54»></b>", ".load{display:block}.load::before{content:'';display:block;height:4px;background:#246;width:calc(attr(data-load type(<number>)) * 1%)}", "b.load::before: width "),
    "what a value asks about": ("<b class=tank style=--full:«1¦2»></b>", ".tank{display:block}.tank::before{content:'';display:block;height:4px;background:#246;width:if(style(--full: 1): 60px; else: 54px)}", "b.tank::before: width 60px → 54px"),
    "a function of the page's own": ("<b class=part></b>", "@function --part(--of){result:calc(var(--of) * «.5¦.4»)}.part{display:block}.part::before{content:'';display:block;height:4px;background:#246;width:--part(100%)}", "b.part::before: width "),
    "where an animation ends": ("<b class=grows style=--to:«70¦60»%></b>", "@keyframes grow{to{width:var(--to)}}.grows{display:block}.grows::before{content:'';display:block;width:0;height:4px;background:#246;animation:grow 1s forwards}", "b.grows::before: width "),
    "where an animation stands still": ("<b class=shows style=--at:«80¦65»></b>", ".shows{display:block}.shows::before{content:'';display:block;height:4px;background:#246;animation:fill 100s linear calc(var(--at) * -1s) paused}@keyframes fill{from{width:0}to{width:100%}}", "b.shows::before: width "),
    "a mark in one part of the page": ("<div class='«¦late»'><b class=mole></b></div>", ".mole{display:block}.mole::before{content:'';display:block;width:60%;height:4px;background:#246}@scope (.late){.mole::before{width:50%}}", "b.mole::before: width "),
    "a part of a component": ("<x-lock «¦open»><template shadowrootmode=open><i part=gate></i></template></x-lock>", "x-lock{display:block}x-lock::part(gate){display:block}x-lock::part(gate)::before{content:'';display:block;width:60%;height:4px;background:#246}x-lock[open]::part(gate)::before{width:40%}", "i::before: width "),
    "one side of all four": ("<p class=berth>Berth</p>", ".berth{position:relative}.berth::before{content:'';position:absolute;z-index:-1;background:#def;inset:0 calc(env(safe-area-inset-right) + «20¦26»px) 0 0}", "p.berth::before: inset 0px 20px 0px 0px → 0px 26px 0px 0px"),
    "a space that holds words together": ("<button>Cast off«¦&nbsp;»</button>", "", "button “Cast off”: “Cast off” → “Cast off&nbsp;”"),
    "what a rule asks a box for": ("<div class=tone><b class=mast>Mast</b></div>", ".tone{--tone:«calm¦wild»}.mast{font-size:1.2em}@container style(--tone:wild){.mast{font-size:1.4em}}", "b.mast “Mast”: font-size 19.2px → "),
    "the root of a part of the page": ("<b class='reef«¦ late»'>Reef</b>", ".reef{font-size:1.2em}@scope (.late){:scope{font-size:1.5em}}", "“Reef”: font-size 19.2px → "),
    "what a component asks of itself": ("<x-keel «¦open»><template shadowrootmode=open><style>i{font-size:1.2em}:host([open]) i{font-size:1.6em}</style><i>Keel</i></template></x-keel>", "", "i “Keel”: font-size 19.2px → "),
    "what it asks of all around it": ("<div class='«¦dark»'><x-rib><template shadowrootmode=open><style>i{font-size:1.2em}:host-context(.dark) i{font-size:1.7em}</style><i>Rib</i></template></x-rib></div>", "", "i “Rib”: font-size 19.2px → "),
    "what a page puts in it": ("<x-hold «¦open»><template shadowrootmode=open><style>::slotted(b){font-size:1.2em}:host([open]) ::slotted(b){font-size:1.8em}</style><slot></slot></template><b>Cargo</b></x-hold>", "", "b “Cargo”: font-size 19.2px → "),
    "what it hands out": ("<x-yard «¦open»><template shadowrootmode=open><i part=arm>Yard</i></template></x-yard>", "x-yard::part(arm){font-size:1.2em}x-yard[open]::part(arm){font-size:1.9em}", "i “Yard”: font-size 19.2px → "),
    "a bar in a drawing": ("<svg class=fill width=100% height=10 aria-label=Load><rect width=100% height=10 style=width:«40¦70»% /></svg>", "", "svg.fill “Load”: drawn differently"),
    "a field with more lines": ("<textarea rows=«2¦5»>Log</textarea>", "", "textarea “Log”: rows 2 → 5"),
    "a cell that takes up two": ("<table><tr><td colspan=«1¦2»>Bow</td></tr></table>", "", "td “Bow”: colspan 1 → 2"),
    "an icon in an ink of its own": ("<svg class=buoy width=24 height=24 aria-label=Buoy><circle cx=12 cy=12 r=9 fill=«#246¦#c33» /></svg>", "", "svg.buoy “Buoy”: drawn differently"),
}


# What nearly every page has from Tailwind: rules that name the inside of a component beside the page, and that give the parts of a field what the page has.
BASE = """*,::before,::after,::file-selector-button{border:0 solid}html,:host{line-height:1.5;tab-size:4}input,button,::file-selector-button{font:inherit;color:inherit}ul{list-style:none}li::before{content:"– "}"""


@pytest.mark.parametrize("edit, told", [("body{font-size:«16¦18»px}", "body: font-size 16px → 18px"), ("body{color:«#111¦#c33»}", "body: color #111111 → #cc3333"), ("ul{line-height:«1.5¦1.8»}", "ul “Ada”: line-height 1.5 → 1.8, 48 → 58 px tall")])
def test_base_styles_that_reach_everything_change_with_nothing(site, edit, told):
    own, _, _ = site(*both("<ul><li>Ada</li><li>Ben</li></ul><input value=Quay><input type=file><button>Go</button>", BASE + edit))
    assert own == [told], own


COMPONENT = """<sea-button kind=«calm¦wild»><b>Go</b></sea-button><script>customElements.define("sea-button", class extends HTMLElement { connectedCallback() { this.attachShadow({mode: "open"}).innerHTML =
  "<style>:host([kind=wild]) u{padding-left:40px}::slotted(b){letter-spacing:3px}</style><u>Sail</u><i part=face>Hull</i><slot></slot>"; } });</script>"""


def test_a_component_is_told_by_the_rules_that_reach_into_it(site):
    own, _ = beside_a_wider_menu(site, COMPONENT, "sea-button::part(face){margin-left:«8¦48»px}")
    assert len(own) == 2 and "u “Sail”: padding 0px → 0px 0px 0px 40px" in own[0] and "i “Hull”: margin 0px 0px 0px 8px → 0px 0px 0px 48px" in own[1], own
    own, _ = beside_a_wider_menu(site, COMPONENT.replace("«calm¦wild»", "calm").replace("3px", "«3¦4»px"), "")
    assert len(own) == 1 and "b “Go”: letter-spacing 3px → 4px" in own[0], own


@pytest.mark.parametrize("above, more", [("", ""), (ABOVE, MORE)], ids=["a wider menu", "all of the page"])
def test_an_edit_is_told_beside_others_that_could_explain_it(site, above, more):
    room, looks = ("".join(parts) for parts in zip(*((html, css) for html, css, _ in EDITS.values())))
    own, _ = beside_a_wider_menu(site, room, looks + more, above)
    for name, (_, _, says) in EDITS.items():
        assert any(says in line for line in own), (name, own)
    # And without any of them, all of it only follows.
    room, looks = (re.sub("«(.*?)¦.*?»", r"\1", text) for text in (room, looks))
    assert beside_a_wider_menu(site, room, looks + more, above)[0] == []


# What was on one side and is on the other now, as it is where lines run the other way, and what is not that.
SIDES = [
    ("margin", "0px 0px 0px 20px", "0px 20px 0px 0px", True), ("margin", "0px 0px 0px 20px", "0px 0px 0px 60px", False), ("padding", "8px", "8px 0px", False), ("padding", "1px 2px 3px", "1px 2px 3px 2px", True), ("text-align", "left", "right", True), ("text-align", "center", "right", False),
    ("inset", "0px 0px 0px calc(50% + 2em)", "0px calc(50% + 2em) 0px 0px", True), ("inset", "auto", "0px", False), ("border-radius", "8px 0px 0px 8px", "0px 8px 8px 0px", True), ("border-radius", "8px 0px 0px", "0px 0px 8px", False),
    ("border-radius", "8px 0px 0px / 4px 0px 0px", "0px 8px 0px 0px / 0px 4px 0px 0px", True), ("border", "top none, right none, bottom none, left 4px solid rgb(34, 68, 102)", "top none, right 4px solid rgb(34, 68, 102), bottom none, left none", True),
    ("border", "top none, right none, bottom none, left 4px solid rgb(34, 68, 102)", "top none, right 8px solid rgb(34, 68, 102), bottom none, left none", False), ("border", "2px solid rgb(1, 2, 3)", "3px solid rgb(1, 2, 3)", False)]


@pytest.mark.parametrize("name, before, now, same", SIDES)
def test_a_side_is_the_other_one_where_lines_run_the_other_way(name, before, now, same):
    assert FORGE.compare_elements._reversed(name, before, now, False) is same


def test_the_room_that_a_browser_gives_a_list_is_on_the_other_side_then(site):
    assert [FORGE.compare_elements._reversed("padding", *sides) for sides in (("0px 0px 0px 20px", "0px 40px 0px 20px", True), ("0px 0px 0px 20px", "0px 40px 0px 20px", False), ("40px", "0px", True))] == [True, False, False]
    own, _, _ = site(*both("<html dir=«ltr¦rtl»><ul class=tight><li>One</li></ul><ol class=«wide¦far»><li>Two</li></ol><dl><dd class=note>Three</dd></dl>", ".tight{padding-left:20px}.wide{margin-left:20px}.far{margin-left:60px}.note{border-inline-start:4px solid #246}"))
    assert len(own) == 2 and own[0] == "html: direction ltr → rtl" and own[1].startswith("ol.far “Two”: margin 0px 0px 0px 20px → 0px 0px 0px 60px"), own


def test_a_value_that_two_got_at_once_was_written_for_both(site):
    own, _, _ = site(*both("<div class=card>Boats</div><p>Quay</p>", "body,.card{font-size:«16¦18»px}"))
    assert own == ["2 × body and div (such as “Boats”): font-size 16px → 18px"], own


def test_a_mark_is_written_as_it_was_though_the_page_takes_its_time_to_go(site):
    mark = ".card::before{content:'';display:block;width:60%;height:4px;background:#246}"
    assert beside_a_wider_menu(site, "<div class=card>Boats</div>", "html{transition:all .3s allow-discrete}" + mark)[0] == []
    # What a script takes away as one scrolls, or marks by where the reader is. And a mark by the room and the type size, in a sheet of another site.
    page = "<a class=one href=#x>Low</a><a class=two href=#y>High</a><p class=load>Loading</p><section id=x></section><section id=y></section><script>addEventListener('scroll', () => { document.querySelector('.load')?.remove(); document.querySelector(scrollY > 900 ? '.two' : '.one').classList.add('on'); })</script>"
    assert beside_a_wider_menu(site, page, "main{font-size:«16¦18»px}section{height:900px}.on::after,.load::before{content:'';display:block;height:4px;width:60%;background:#246}")[0] == []
    page = "<div class=card>Boats</div><script>document.write(`<link rel=stylesheet href=http://${location.hostname === 'localhost' ? '127.0.0.1' : 'localhost'}:${location.port}/far.css>`)</script>"
    far, versions = {"far.css": ".card::before{content:'';display:block;width:calc(50% + 2em);height:4px;background:#246}"}, both(f"<div class=app><aside class=side>Menu</aside><main>{page}</main></div>", APP + "main{font-size:«16¦18»px}")
    own, _, _ = site(*({**files, **far} for files in versions))
    assert [line.partition(": ")[0] for line in own] == ["aside.side “Menu”", "main"], own


# A state, a class or an attribute that a rule asks for besides a place among others. Each time something new stands there too, by which alone such a rule may fit others.
NEW = "«¦<li>New</li>»"
ASKED = {
    "a box that is ticked": ("<div>«¦<p>New</p>»<input type=checkbox«¦ checked»><label>Ropes</label></div>", "input:checked + label{color:#c33}", "label “Ropes”: color #111111 → #cc3333"),
    "more room between rows": (f"<ul class=rows-«4¦8»>{NEW}<li>Ada</li><li>Ben</li></ul>", ".rows-4>*+*{margin-top:16px}.rows-8>*+*{margin-top:32px}", "li:nth-of-type(3) “Ben”: margin 16px 0px 0px → 32px 0px 0px"),
    "a table that got stripes": ("<table class='«¦striped»'>«¦<tr><td>New</td></tr>»<tr><td>Cleo</td></tr><tr><td>Dora</td></tr></table>", ".striped tr:nth-child(even) td{background:#eef}", "td “Cleo”: background-color transparent → #eeeeff"),
    "a button that is open": ("<div>«¦<p>New</p>»<button aria-expanded=«false¦true»>More</button><p class=more>Words</p></div>", "[aria-expanded=true] + .more{padding-left:24px}", "p.more “Words”: padding 0px → 0px 0px 0px 24px"),
    "a row that holds what is ticked": ("<ul class=picks>«¦<li>New</li>»<li>Quay <input type=radio«¦ checked»></li></ul>", ".picks li:has(:checked){background:#efe}", "li:nth-of-type(2) “Quay”: background-color transparent → #eeffee"),
    "a badge without a number": ("<p>«¦<b>New</b> »<b class=badge>«3¦»</b> boats</p>", ".badge{display:inline-block;width:20px;height:20px;background:#246}.badge:empty{background:#c33}", "b.badge: "),
}


@pytest.mark.parametrize("name", ASKED)
def test_what_a_rule_asks_for_besides_a_place_is_no_place(site, name):
    body, looks, says = ASKED[name]
    own, _, _ = site(*both(body, "body{color:#111}ul,ol{padding:0;list-style:none}" + looks))
    assert any(says in line for line in own), own


# What a build names anew each time, for the same look.
BUILT = {"modules": ("<li class=row_{0}>", ".row_{0}"), "scoped": ("<li class='row svelte-{0}'>", ".row.svelte-{0}"), "marked": ("<li class=row data-v-{0}>", ".row[data-v-{0}]")}


@pytest.mark.parametrize("name", BUILT)
def test_a_build_that_names_its_classes_anew_changed_no_stripe(site, name):
    row, rule = BUILT[name]
    old, new = (plain(f"<ul>{''.join(row.format(build) + one for one in names)}</ul>", "li{list-style:none}" + f"{rule.format(build)}:nth-child(even){{background:#eef}}{rule.format(build)}:not(:last-child){{border-bottom:1px solid #ccc}}")
                for build, names in (("x7y8z9", ["Ada", "Ben"]), ("a1b2c3", ["Eve", "Ada", "Ben"])))
    own, followed, _ = site(old, new)
    assert len(own) == 1 and own[0].endswith("“Eve”: new") and sum("background-color" in line for line in followed) == 2, (own, followed)


# Ways to write one rule: for the letters in an element of that class, whose size goes by the room there is.
KINDS = {
    "plain": "p.plain>b{font-size:@}", "nested": ".nested{>b{font-size:@}}", "layer": "@layer base{.layer>b{font-size:@}}", "media": "@media(min-width:900px){.media>b{font-size:@}}", "supports": "@supports(display:grid){.supports>b{font-size:@}}",
    "container": "@container(min-width:900px){.container>b{font-size:@}}", "list": ":is(.list,.other)>b{font-size:@}", "md:w-1/2": r".md\:w-1\/2>b{font-size:@}", "attribute": "[title='a, b']>b{font-size:@}", "token": ".token{--size:@}.token>b{font-size:var(--size)}",
}
# The same in a component: in its own rules, in rules that reach out of it, and in a sheet that a script adopts.
PART = """<quay-boat><b>slotted</b></quay-boat><script>customElements.define("quay-boat", class extends HTMLElement { connectedCallback() { const root = this.attachShadow({mode: "open"}), sheet = new CSSStyleSheet();
  root.innerHTML = "<style>i{font-size:@}::slotted(b){font-size:@}</style><i>inside</i><u>adopted</u><slot></slot>"; sheet.replaceSync("u{font-size:@}"); root.adoptedStyleSheets = [sheet]; } });</script>"""


def test_letters_that_go_by_the_room_follow_however_their_rule_is_written(site):
    room = "".join(f"<p class='{name}' title='a, b'><b>{name}</b></p>" for name in KINDS) + "<p style='font-size:@' class=inline>inline</p>"
    looks = "".join(KINDS.values())
    assert beside_a_wider_menu(site, room.replace("@", "3cqi"), looks.replace("@", "3cqi"))[0] == []
    own, _ = beside_a_wider_menu(site, room.replace("@", "«3¦2.5»cqi"), looks.replace("@", "«3¦2.5»cqi"))
    assert len(own) == 1 and own[0].startswith(f"{len(KINDS) + 1} × ") and "font-size 36px → 29px" in own[0], own
    assert beside_a_wider_menu(site, PART.replace("@", "3cqi"), "")[0] == []
    own, _ = beside_a_wider_menu(site, PART.replace("@", "«3¦2.5»cqi"), "")
    assert len(own) == 1 and own[0].startswith("3 × ") and "font-size 36px → 29px" in own[0], own


def test_what_goes_by_the_type_size_follows_it_and_a_number_that_somebody_wrote_does_not(site):
    own, _, _ = site(*both("<p class=mark>Rope</p>", "body{line-height:«1.5¦1.6»}.mark::before{content:'+ '}"))
    assert own == ["body: line-height 1.5 → 1.6"], own  # Of what comes before a word the browser gives only pixels.
    looks = "html{font-size:«16¦18»px}.em{padding:1.5rem;border-radius:.5rem;box-shadow:0 .25rem 1rem #0003;letter-spacing:.02em}.em::before{content:'';display:block;width:1em;height:1em;background:#246}.own{padding:«24¦27»px}"
    own, _, _ = site(*both("<div class=em>Boats</div><div class=own>Quay</div>", looks))
    assert own == ["html: font-size 16px → 18px", "div.own “Quay”: padding 24px → 27px, 72 → 78 px tall"], own
