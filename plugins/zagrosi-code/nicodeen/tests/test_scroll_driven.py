"""What scrolling drives on a page is at another point of its run once the page is longer, and only a change of its own is told."""
from design_support import LAPTOP, MAP, PHONE, TABLET, held, plain, site  # noqa: F401

SCENE = """<!doctype html><meta charset=utf-8><title>Dive</title><link rel=stylesheet href=styles.css><header class=bar><b id=depth>0 m</b><i class=far></i></header><h1>Down</h1>
<section class=scene><div class=held><img src=map.svg width=200 height=100 alt="The harbour"><p>One</p><p>Two</p><p>Three</p><div class=late hidden>Deep</div></div></section><p class=end>There</p>
<script>const scene = document.querySelector(".scene"), draw = () => { const run = scene.offsetHeight - innerHeight, share = Math.min(1, Math.max(0, (scrollY - scene.offsetTop) / run)); depth.textContent = Math.round(share * 4000) + " m";
  document.querySelector("img").style.transform = `translateX(${share * 700}px) scale(${1 + share / 4})`; document.querySelectorAll(".held p").forEach((one, i) => { one.style.opacity = share * 3 > i ? 1 : .2; }); document.querySelector(".late").hidden = share < .5; document.querySelector(".far").style.width = `${scrollY / (document.documentElement.scrollHeight - innerHeight) * 1000}px`; }; addEventListener("scroll", draw); draw();</script>"""
SEA = "*{box-sizing:border-box;margin:0}body{font:16px/24px sans-serif}.bar{position:fixed;inset:0 0 auto;background:#fff}h1{padding:80px 24px 24px;font-size:40px;line-height:48px}.scene{height:3000px}.held{position:sticky;top:0;height:100vh;padding:200px 24px}.end{height:600px}.far{display:block;height:4px;background:#246}.late::before{content:'So ';color:#246}"


def test_what_scrolling_drives_is_no_change_when_the_page_above_it_grew(site):
    old = {"index.html": SCENE, "styles.css": SEA, "map.svg": MAP}
    assert site(old, {**old, "styles.css": SEA + "/* What comes into the page on the way is known in both. */"}) == ([], [], [])
    own, followed, _ = site(old, {**old, "styles.css": SEA.replace("line-height:48px", "line-height:85px")})
    assert own == ["h1 “Down”: line-height 48px → 85px, 152 → 189 px tall"]
    assert followed == ["What scrolling drives is at another point of its run: i.far", "Other elements moved 37 px down", "The page is 37 px taller"]
    # A scene that runs another way is a change, whatever the scroll does.
    own, _, _ = site(old, {**old, "index.html": SCENE.replace("share * 700", "share * 300")})
    assert own and all(line.startswith("img “The harbour”: transform ") for line in own)


def test_a_new_look_of_what_scrolling_drives_is_told_though_the_page_grew(site):
    bar = "<header>Shop</header>{}<div class=tall></div><script>addEventListener('scroll', () => document.querySelector('header').classList.toggle('scrolled', scrollY > 10))</script>"
    style = "header{position:fixed;inset:0 0 auto;padding:20px;background:#eee}header.scrolled{background:%s;color:%s}.tall{height:2400px;padding-top:80px}.news{padding-top:80px}"
    old, new = plain(bar.format(""), style % ("#fff", "#111")), plain(bar.format("<p class=news>Open again</p>"), style % ("#111", "#fff"))
    own, followed, _ = site(old, new)
    assert sorted(own) == ["header “Shop”: color #111111 → #ffffff, background-color #ffffff → #111111", "p.news “Open again”: new"], own
    assert "Other elements moved 104 px down" in followed
    assert site(old, {**new, "styles.css": old["styles.css"]})[0] == ["p.news “Open again”: new"]


# A menu that marks the part in the middle of the screen, and stays in sight.
SPY = """<nav><a>Price</a><a>Team</a><a>Help</a></nav><div class=intro>Intro</div><section>Price</section><section>Team</section><section>Help</section>
<script>const spy = () => { const at = [...document.querySelectorAll("section")].findLastIndex(part => part.getBoundingClientRect().top < innerHeight / 2); document.querySelectorAll("a").forEach((one, i) => one.classList.toggle("on", i === at)); };
  addEventListener("scroll", spy); spy();</script>"""
PARTS = "nav{position:sticky;top:0;height:50px;background:#fff}a{color:#777}a.on{color:%s}.intro{height:%dpx}section{height:900px}"
# Cards that light up while they are in sight, and only then.
CARDS = """<div class=hero>Boats</div><main>{}</main><script>const eye = new IntersectionObserver(found => found.forEach(one => one.target.classList.toggle("on", one.isIntersecting)));
  document.querySelectorAll("article").forEach(card => eye.observe(card));</script>"""
LIT = "article{height:220px;margin:20px;background:#dde;opacity:0;transform:translateY(12px)}article.on{opacity:1;transform:none}.hero{height:%dpx}"


def cards(*names):
    return CARDS.format("".join(f"<article id={name.lower()}>{name}</article>" for name in names))


FLEET = ("Ada", "Ben", "Cleo", "Dora", "Finn", "Gwen", "Hal")


def test_a_mark_that_moves_with_the_reader_has_a_new_colour_though_it_lies_between_the_old_ones(site):
    own, _, _ = site(plain(SPY, PARTS % ("#000", 700)), plain(SPY, PARTS % ("#444", 760)))
    assert own == ["3 × a (such as “Price”, “Team” and “Help”): color #000000 → #444444", "div.intro “Intro”: height 700px → 760px, 700 → 760 px tall"]
    own, followed, _ = site(plain(SPY, PARTS % ("#000", 700)), plain(SPY, PARTS % ("#000", 1500)))
    assert own == ["div.intro “Intro”: height 700px → 1500px, 700 → 1,500 px tall"], own


def test_a_bar_tells_a_new_look_from_another_point_of_its_run_on_a_page_of_two_screens(site):
    page = "<header>Quay</header><div class=intro></div><script>addEventListener('scroll', () => { %s })</script>"
    switched, run = page % "document.querySelector('header').classList.toggle('on', scrollY > 40)", page % "document.querySelector('header').style.opacity = 1 - scrollY / 1000"
    style = "header{position:sticky;top:0;height:60px}header.on{background:rgba(20,40,200,%s)}.intro{height:%dpx}"
    assert site(plain(switched, style % (.9, 1300)), plain(switched, style % (.3, 1360)))[0] == [
        "div.intro: height 1300px → 1360px, 1,300 → 1,360 px tall", "header “Quay”: background-color #1428c8 at 90% → #1428c8 at 30%"]
    own, followed, _ = site(plain(run, style % (1, 1300)), plain(run, style % (1, 1360)))
    assert own == ["div.intro: height 1300px → 1360px, 1,300 → 1,360 px tall"] and followed[0] == "What scrolling drives is at another point of its run: header"


def test_a_card_that_slid_out_of_the_first_screen_was_not_hidden(site):
    # Its first line is on a screen 1,410 px high, and it stays lit there once somebody has been further down.
    style = LIT.replace("12px", "60px")
    own, followed, _ = site(plain(cards(*FLEET), style % 366), plain(cards(*FLEET), style % 426), TABLET)
    assert own == ["div.hero “Boats”: height 366px → 426px, 366 → 426 px tall"] and followed[0] == "What scrolling drives is at another point of its run: #finn"


def test_a_card_that_came_or_that_never_lights_up_is_told_among_those_that_do(site):
    old = plain(cards(*FLEET), LIT % 400)
    own, _, _ = site(old, plain(cards(*FLEET[:5], "Eve", *FLEET[5:]), LIT % 400))
    assert own == ["#eve “Eve”: new"]
    own, _, _ = site(old, {**old, "index.html": plain(cards(*FLEET), "")["index.html"].replace("(card => eye", "(card => card.id !== 'finn' && eye"), "styles.css": old["styles.css"].replace("400px", "430px")})
    assert own == ["div.hero “Boats”: height 400px → 430px, 400 → 430 px tall", "#finn “Finn”: hidden now, opacity 1 → 0, transform none → translate(0px, 12px)"]


def test_a_mark_on_the_first_screen_goes_by_what_lies_there(site):
    page, short = SPY.replace("<script>", "<footer></footer><script>"), PARTS.replace("900px", "200px") + "footer{height:1500px}"
    for size, before, now in ((LAPTOP, 150, 330), (PHONE, 900, 1080)):  # A phone shows 2,120 px of a page that was not made for it.
        own, followed, _ = site(plain(page, short % ("#000", before)), plain(page, short % ("#000", now)), size)
        assert own == [f"div.intro “Intro”: height {before}px → {now}px, {before:,} → {now:,} px tall"] and followed[0].startswith("What scrolling drives is at another point of its run: a")


def test_what_runs_with_its_own_place_on_the_screen_is_read_at_the_same_place(site):
    # The first picture runs from the start, the second only while it is near, and keeps where that left it. The gauge comes into sight on the way.
    page = """{}<div class=hero><img id=one src=map.svg alt=Buoy></div><div class=gap></div><div class=hero><img id=two src=map.svg alt=Boat></div><div class=gap></div><aside><i></i></aside><script>const near = box => box.top < innerHeight && box.bottom > 0,
      run = () => {{ for (const one of document.querySelectorAll("img")) {{ const box = one.parentNode.getBoundingClientRect(); if (one.id === "one" || near(box)) one.style.transform = `translateY(${{((box.top + box.height / 2 - innerHeight / 2) * -.09).toFixed(2)}}px)`; }}
        const all = document.documentElement.scrollHeight - innerHeight; document.querySelector("aside").style.cssText = `opacity:${{scrollY > 300 ? 1 : 0}};--run:${{scrollY / all}}`; }}; addEventListener("scroll", run); run();</script>"""
    style = ".hero{height:500px;padding:100px}img{display:block;width:400px;height:200px}.gap{height:1100px}aside{position:fixed;right:20px;top:200px;width:9px;height:176px;background:#ccc}i::after{content:'';position:absolute;right:0;width:20px;height:2px;background:#246;top:calc(var(--run)*176px)}.news{height:64px;background:%s}"
    own, _, _ = site(plain(page.format(""), style % "#7a7a7a"), plain(page.format("<div class=news>Open today</div>"), style % "#7a7a7a"))
    assert own == ["div.news “Open today”: new"], own
    own, _, _ = site(plain(page.format("<div class=news>Open today</div>"), style % "#7a7a7a"), plain(page.format("<div class=news>Open today</div>").replace("* -.09", "* -.2"), style % "#7a7a7a"))
    assert len(own) == 2 and all("transform translateY(" in line or "transform translate(" in line for line in own), own


NEWS = "<div class=news>Open today</div>"
# A button that comes on the way down, a hint that goes as soon as somebody scrolls, and a list that is loaded where it comes into sight.
COMES = """<h1>Boats</h1>{0}<p class=hint>Scroll</p><section>One</section><section>Two</section><section>Three</section><ul></ul><section>Four</section>
<script>const up = document.createElement("a"); up.className = "up"; up.textContent = "Up"; let more = false;
  addEventListener("scroll", () => {{ document.querySelector(".hint")?.remove(); scrollY > 900 ? document.body.append(up) : up.remove();
    if (!more && scrollY > 1500) {{ more = true; document.querySelector("ul").innerHTML = "<li>Ada</li><li>Ben</li>"; }} }});</script>"""
FOUND = "section{height:900px;padding:40px}.news{height:64px;background:#fea}.hint{position:fixed;left:20px;bottom:20px;color:%s}.up{position:fixed;right:20px;bottom:20px;padding:12px;background:%s;color:#fff}li{padding:%s}"


def test_what_a_script_puts_on_the_page_or_takes_from_it_on_the_way_is_compared_like_the_rest(site):
    looks, news = FOUND % ("#777777", "#0066cc", "8px"), "div.news “Open today”: new"
    old = plain(COMES.format(""), looks)
    assert site(old, plain(COMES.format(NEWS), looks))[0] == [news]
    assert site(old, plain(COMES.format(NEWS), FOUND % ("#cc3333", "#cc3333", "12px")))[0] == [
        "2 × li (such as “Ada” and “Ben”): padding 8px → 12px, 8 px taller", news, "a.up “Up”: background-color #0066cc → #cc3333", "p.hint “Scroll”: color #777777 → #cc3333, until somebody scrolls the page"]
    for was, now, said in (("scrollY > 900", "scrollY > 90000", "a.up “Up”: gone"), ('document.querySelector(".hint")?.remove();', "", "p.hint “Scroll”: shown now"), ("<li>Ben</li>", "", "li:nth-of-type(2) “Ben”: gone")):
        assert site(old, plain(COMES.format(NEWS).replace(was, now), looks))[0] == [news, said]


def test_a_look_that_lasts_until_somebody_scrolls_is_told_as_that(site):
    tabs = """<nav><a class="{0}">One</a><a class="{1}">Two</a></nav>{2}<h1>Boats</h1><section>A</section><section>B</section><section>C</section>
<script>addEventListener("scroll", () => document.querySelectorAll("a").forEach((one, i) => one.classList.toggle("on", i === (scrollY > 900 ? 1 : 0))))</script>"""
    looks = "nav{position:sticky;top:0;background:#fff}a{color:#777}.on{color:#0066cc}section{height:900px}.news{height:48px}"
    old, until = plain(tabs.format("on", "", ""), looks), "until somebody scrolls the page"
    marks = [f"a “One”: color #0066cc → #777777, {until}", f"a.on “Two”: color #777777 → #0066cc, {until}"]
    assert site(old, plain(tabs.format("", "on", ""), looks))[0] == marks
    assert site(old, plain(tabs.format("", "on", NEWS), looks))[0] == ["div.news “Open today”: new", *marks]
    assert site(old, plain(tabs.format("on", "", NEWS), looks))[0] == ["div.news “Open today”: new"]


def test_a_pinned_scene_that_scrolled_away_is_not_looked_for_where_it_was(site):
    page = """<header>Quay</header><main><section class=scene><div class=held><h2>Down to the harbour</h2></div></section>
      <section class=end><h3>Prices</h3><p>Nine a month.</p><img src=map.svg width=200 height=100 alt="The harbour"></section></main>"""
    style = "header{height:%dpx}.held{position:sticky;top:0;height:100vh;padding:300px 24px}.scene{height:1700px}.end{height:900px;padding:420px 40px 0}h2{font-size:48px;line-height:200px}.end p{line-height:%dpx}"
    old = {**plain(page, style % (75, 24)), "map.svg": MAP}
    own, _, _ = site(old, {**plain(page, style % (83, 40)), "map.svg": MAP})
    assert own == ["header “Quay”: height 75px → 83px, 75 → 83 px tall", "p “Nine a month.”: line-height 24px → 40px, 24 → 40 px tall"]
    # Nor does it lie over what is there now.
    own, _, _ = site(old, {**plain(page, style % (75, 40)), "map.svg": MAP.replace("#246", "#a24")})
    assert own == ["p “Nine a month.”: line-height 24px → 40px, 24 → 40 px tall", "img “The harbour”: drawn differently"]


def test_a_header_that_no_longer_stays_in_sight_is_told_though_nobody_touched_it(site):
    page = "<main><header>Quay</header>{}</main>".format("<section>Boats</section>" * 6)
    looks, away = "header{position:sticky;top:0;height:60px;background:#fff}section{height:500px}", "header “Quay”: no longer stays in sight while the page scrolls"
    old = plain(page, looks)
    for styles, said in (("main{overflow:hidden}", "main: overflow visible → hidden"), ("main{height:400px}", "main: height auto → 400px, 3,060 → 400 px tall")):
        own, followed, _ = site(old, plain(page, looks + styles))
        assert own == [said] and followed[0] == away
    assert site(plain(page, looks + "main{overflow:hidden}"), old)[1] == ["header “Quay”: stays in sight now while the page scrolls"]
    assert site(old, plain(page, looks.replace("sticky", "relative")))[0] == [away.replace("no longer", "position sticky → relative, no longer")]
    # A box of its own around it, which is as short as it is, says nothing of itself.
    own, followed, _ = site(old, plain(page.replace("<header>Quay</header>", "<div class=bar><header>Quay</header></div>"), looks + "section{color:#c33}"))
    assert away in own and "sight" not in " ".join(followed), (own, followed)
    # It is at the same place on a page that only became longer, and a scene that lasts longer goes by what holds it.
    assert "sight" not in " ".join(site(old, plain(page, looks.replace("500px", "540px")))[1])
    scene = {"index.html": SCENE, "styles.css": SEA, "map.svg": MAP}
    own, followed, _ = site(scene, {**scene, "styles.css": SEA.replace(".scene{height:3000px}", ".scene{height:4200px}")})
    assert own[0] == "section.scene “The harbour”: height 3000px → 4200px, 3,000 → 4,200 px tall" and "sight" not in " ".join(own + followed)
