"""`design compare` on real versions of a site: a branch, two folders and two addresses, what fails a gate, and what may never pass for an answer."""
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from design_support import FORGE, compare, held, server  # noqa: F401
from forge_test_helpers import SCRIPT, git_out, run_raw

HEAD = "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\"width=device-width\"><title>Shop</title><link rel=stylesheet href=styles.css>"
SHOP = {
    "index.html": f"{HEAD}<h1>Shop</h1><button class=button>Buy</button><p><a href=team.html>Team</a> <a href=/logout>Log out</a></p>",
    "team.html": f"{HEAD}<h1>Team</h1><button class=button>Invite</button> <button class=button>Ask</button>",
    "terms.html": "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\"width=device-width\"><title>Terms</title><h1>Terms</h1><p>Plain words.</p>",
    "styles.css": "body{margin:24px;font:16px/24px sans-serif}h1{font-size:32px;line-height:40px}.button{width:120px;height:40px;background:#1f6feb;color:#fff}",
    "notes.md": "Not a page.",
}
TALLER = {"styles.css": SHOP["styles.css"].replace("120px;height:40px", "120px;height:48px")}
WIDE = ("--width", 800)
FILES = f'"{sys.executable}" -m http.server {{port}} --bind 127.0.0.1'  # A server for a site that needs none.


def write(folder, files):
    for name, body in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(body, encoding="utf-8", newline="\n")
    return folder


def commit(folder, message="More"):
    git_out(folder, "add", "-A")
    git_out(folder, "-c", "user.name=Ada", "-c", "user.email=ada@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", message)


def branched(folder):
    """A repository of a small site, on a branch that has not changed it yet."""
    write(folder, SHOP)
    git_out(folder, "init", "-q", "-b", "main")
    commit(folder, "Start")
    git_out(folder, "checkout", "-q", "-b", "change")
    return folder


@pytest.fixture
def shop(tmp_path):
    return branched(tmp_path / "shop")


def says(data):
    return [(change["screens"], f"{change['element']}: {change['says']}") for change in data["changes"]]


def told_as_one(kind, facts, **screens):
    """The answer's lines for one button. Each screen gives, by width, its words and how much wider and taller it is now."""
    report, screen = FORGE.compare_report, FORGE.compare_screen
    looks = [report.Look(name, width, False, screen.Screen(changes=[
        screen.Told(kind, "p > a.button", at[width][0], "a", "button", False, False, facts, (100, 40, 100 + at[width][1], 40 + at[width][2]) if any(at[width][1:]) else None, (0, 0))] if width in at else []), None, None, False)
        for name, at in screens.items() for width in (390, 800)]
    return [line for line in report.lines(report.answer(looks, "main", notes=[])) if line.startswith("- ")]


@pytest.mark.parametrize("home, team, button", [
    (("Buy", "Buy"), ("Invite", "Invite"), "p > a.button (such as “Buy” and “Invite”)"),
    (("Buy", "Buy"), ("", ""), "p > a.button (such as “Buy”)"),
    (("Buy", "Buy"), ("", "Buy"), "p > a.button “Buy”"),
    (("Menu", "Open the menu"), ("Menu", "Open the menu"), "p > a.button “Menu”"),
    (("", ""), ("", ""), "p > a.button"),
])
def test_a_line_for_several_screens_gives_none_of_them_the_words_of_another(home, team, button):
    lines = told_as_one("own", [FORGE.compare_elements.Fact("color", "#000000", "#cc0000")], **{name: {390: (small, 0, 0), 800: (wide, 0, 0)} for name, (small, wide) in (("home", home), ("team", team))})
    assert lines == [f"- {button}: color #000000 → #cc0000"]


@pytest.mark.parametrize("kind, home, team, says", [
    ("own", {390: (0, 16), 800: (0, 16)}, {390: (0, 8), 800: (0, 16)}, "8 to 16 px taller"),
    ("own", {390: (0, 16), 800: (0, 16)}, {390: (0, 0), 800: (0, 0)}, "up to 16 px taller"),
    ("own", {390: (0, 16), 800: (0, 8)}, {390: (0, 0), 800: (0, -4)}, "up to 16 px taller or up to 4 px shorter"),
    ("own", {390: (0, 16), 800: (0, 16)}, {800: (0, 16)}, "40 → 56 px tall at every width on home, at 800 px on team"),
    ("own", {390: (0, 16)}, {800: (0, 16)}, "40 → 56 px tall at 390 px on home, at 800 px on team"),
    ("own", {800: (0, 16)}, {800: (0, 16)}, "40 → 56 px tall at 800 px"),
    ("then", {390: (2, 0), 800: (2, 0)}, {390: (0, 24), 800: (0, 24)}, "up to 2 px wider, up to 24 px taller, on every screen"),
    ("then", {390: (2, 0), 800: (2, 0)}, {800: (2, 0)}, "100 → 102 px wide at every width on home, at 800 px on team"),
    ("then", {390: (2, 0)}, {390: (2, 0)}, "100 → 102 px wide at 390 px, on every screen"),
])
def test_a_line_for_several_screens_says_of_none_of_them_what_only_another_did(kind, home, team, says):
    facts = [FORGE.compare_elements.Fact("padding", "4px", "12px")] if kind == "own" else []
    lines = told_as_one(kind, facts, **{name: {width: ("Buy", *grew) for width, grew in at.items()} for name, at in (("home", home), ("team", team))})
    assert lines == [f"- p > a.button “Buy”: {'padding 4px → 12px, ' if facts else ''}{says}"]


def test_a_branch_tells_what_it_did_to_each_screen_and_first_what_lies_outside_its_pages(shop, compare, monkeypatch):
    visits, visit = [], FORGE.compare_screen.visit
    monkeypatch.setattr(FORGE.compare_screen, "visit", lambda *args, path, **more: visits.append(path.lstrip("/")) or visit(*args, path=path, **more))
    write(shop, TALLER)
    commit(shop)
    write(shop, {"index.html": SHOP["index.html"].replace("<h1>Shop", "<h1>Our shop"), "notes.md": "Other words."})
    code, data = compare(shop, *WIDE)
    assert (code, data["changed"], data["same"], data["own"], data["through"]) == (0, ["index.html", "team.html"], ["terms.html"], ["index.html"], {"team.html": ["styles.css"]})
    assert says(data) == [(["index.html", "team.html"], "1 to 2 × button.button (such as “Buy”, “Invite” and “Ask”): height 40px → 48px, 8 px taller"), (["index.html"], "h1 “Our shop”: “Shop” → “Our shop”")]
    assert [data["looked_at"][name]["opened_before"] for name in ("index.html", "terms.html")] == [True, False] and visits.count("terms.html") == 1
    told = FORGE.compare_report.lines(data)
    assert told[0].startswith("2 of 3 screens changed, compared with ") and told[0].endswith(", where this branch left main.")
    assert told[1] == "Outside the pages that were edited: team.html changed too, through styles.css." and "No file that changed is loaded by terms.html." in told


def test_a_gate_fails_on_what_nobody_meant(shop, compare):
    write(shop, TALLER)
    code, data = compare(shop, "--meant", "Index", *WIDE)
    assert code == 1 and FORGE.compare_report.lines(data)[0].startswith("team.html changed in ways that were not meant, through styles.css, compared with ")
    assert [(change["screens"], change["meant"]) for change in data["changes"]] == [(["team.html"], False), (["index.html"], True)]
    code, data = compare(shop, "--meant", "index.html", "--meant", ".button", *WIDE)
    assert code == 0 and FORGE.compare_report.lines(data)[0].startswith("Only what was meant changed, compared with ")
    assert compare(shop, "--meant", "nothing", "team.html", *WIDE)[0] == 1
    write(shop, {"styles.css": SHOP["styles.css"] + "/* Only a note. */"})
    code, data = compare(shop, "--meant", "nothing", *WIDE)
    assert code == 0 and FORGE.compare_report.lines(data)[:6] == [
        f"Nothing in sight changed on 3 screens, compared with {data['compared_with']}.", "styles.css changed all the same.", FORGE.compare_report.UNSEEN, "",
        "Meant to change: nothing.", "Looked at index.html, team.html and terms.html at 800 px."]


def test_a_gate_takes_a_new_page_a_lost_one_and_a_name_that_fits_nothing_for_what_they_are(shop, compare):
    write(shop, {"about/index.html": SHOP["terms.html"].replace("Terms", "About")})
    commit(shop, "About")
    write(shop, {"help.html": SHOP["terms.html"].replace("Terms", "Help"), "about/index.html": SHOP["terms.html"].replace("Terms", "About us")})
    (shop / "team.html").unlink()
    code, data = compare(shop, "--before", "HEAD", "--meant", "about", "--meant", ".buton", *WIDE)
    first, second = FORGE.compare_report.lines(data)[:2]
    assert code == 1 and first == f"help.html is new, which was not meant, and team.html no longer opens, compared with {data['compared_with']}."
    assert second == "Meant, but no screen and no element here fits: .buton."
    # `index` is the start page alone, and no page of a folder.
    assert compare(shop, "--before", "HEAD", "--meant", "index", "--meant", "help", "--meant", "team", *WIDE)[1]["stray"] == ["about/index.html"]
    code, data = compare(shop, "--before", "HEAD", "--meant", "about", "--meant", "help", *WIDE)
    assert code == 1 and FORGE.compare_report.lines(data)[0].startswith("Only what was meant changed, but team.html no longer opens, ")
    assert compare(shop, "--before", "HEAD", "--meant", "about", "--meant", "help", "--meant", "team", *WIDE)[0] == 0
    code, data = compare(shop, "--meant", " ", *WIDE)
    assert code == 2 and data["error"].startswith("--meant names nothing.")


def test_what_is_wrong_now_fails_without_a_gate(shop, compare):
    write(shop, {"styles.css": SHOP["styles.css"] + "h1{min-width:500px}", "help.html": SHOP["terms.html"].replace("Terms", "Help"), "index.html": SHOP["index.html"] + "<script>undefined.shop</script>"})
    (shop / "terms.html").unlink()
    code, data = compare(shop, "--width", 390)
    assert (code, data["new"], data["lost"]) == (1, ["help.html"], ["terms.html"])
    wrong = {(row["screen"], row["says"].split(":")[0].split(" px")[0]) for row in data["wrong"]}
    assert {("index.html", "runs 134"), ("team.html", "runs 134"), ("index.html", "logs Uncaught"), ("terms.html", "can no longer be opened")} == wrong
    assert compare(shop, "--width", 390, "--meant", "terms", "terms.html")[0] == 0  # It was meant to go.


def test_only_the_dark_look_changed(shop, compare):
    write(shop, {"styles.css": SHOP["styles.css"] + "@media(prefers-color-scheme:dark){body{background:#111;color:#eee}}"})
    commit(shop, "Dark")
    write(shop, {"styles.css": SHOP["styles.css"] + "@media(prefers-color-scheme:dark){body{background:#111;color:#9cf}}"})
    code, data = compare(shop, "--before", "HEAD", "index.html", "--width", 390, *WIDE)
    assert code == 0 and says(data) == [(["index.html"], "body: color #eeeeee → #99ccff in the dark at 800 px")]
    assert data["compared_with"].endswith(", the last commit") or "HEAD" in data["compared_with"]


def test_folders_and_addresses_give_the_answer_that_git_gives(tmp_path, compare):
    old, new = write(tmp_path / "old", SHOP), write(tmp_path / "new", {**SHOP, **TALLER, "index.html.bak": SHOP["index.html"]})
    code, folders = compare(tmp_path, "--before", "old", "--after", "new", *WIDE)
    assert code == 0 and folders["changed"] == ["index.html", "team.html"] and folders["through"] == {"index.html": ["styles.css"], "team.html": ["styles.css"]}
    assert compare(tmp_path, "team.html", "--before", "old", "--after", "new", *WIDE)[1]["changed"] == ["team.html"]
    (new / "terms.html").unlink()
    code, gone = compare(tmp_path, "--before", "old", "--after", "new", *WIDE)
    assert (code, gone["lost"], gone["new"]) == (1, ["terms.html"], [])
    write(new, {"terms.html": SHOP["terms.html"]})
    with FORGE.design._site(old) as before, FORGE.design._site(new) as now:
        # From the start page to what it links to, but not to the address that logs a visitor out.
        code, running = compare(tmp_path, "--before", before, "--after", now, *WIDE)
        assert (code, running["changed"], running["same"]) == (0, ["/", "/team.html"], [])
        assert [text for _, text in says(running)] == [text for _, text in says(folders)] == ["1 to 2 × button.button (such as “Buy”, “Invite” and “Ask”): height 40px → 48px, 8 px taller"]
        code, one = compare(tmp_path, f"{now}/team.html", "--before", before, *WIDE)
        assert (code, one["changed"]) == (0, ["/team.html"]) and one["looked_at"]["/team.html"]["opened_before"]


def test_a_page_that_neither_version_shows_never_passes_for_one_that_did_not_change(compare, tmp_path):
    def answers(path):
        return {"/": "<!doctype html><title>Shop</title><h1>Shop</h1><a href=/broken>Broken</a><a href=/old>Old</a><a href=/export>Export</a>", "/broken": 500, "/export": 204}.get(path, "")

    with server(answers) as address:
        both = ("--before", address, "--after", address, *WIDE)
        code, data = compare(tmp_path, *both)
        assert (code, data["same"], data["blocked"], data["absent"]) == (1, ["/"], {"/broken": "cannot be opened in either version: the server answers 500"}, ["/old", "/export"])
        said = FORGE.compare_report.lines(data)
        assert said[0].startswith("Nothing in sight changed, but /broken could not be compared. Compared with ") and "Opens in neither version: /old and /export." in said and "Looked at / at 800 px." in said
        assert compare(tmp_path, "/", "/old", *both)[1]["blocked"] == {"/old": "cannot be opened in either version: the server answers 404"}  # Somebody asked for it.
        for page, wanted in (("/broken", 126), ("/old", 2), ("/export", 2)):
            code, data = compare(tmp_path, page, *both)
            assert code == wanted and data["error"].startswith(f"Nothing was compared: {page} cannot be opened in either version: the server answers "), data
    code, data = compare(tmp_path, "/list?page=2", *both)
    assert (code, data["error"]) == (126, "Nothing was compared: /list?page=2 cannot be opened in either version: net::ERR_CONNECTION_REFUSED. Is its server running?")


def test_a_page_that_leads_to_another_one_in_both_versions_was_not_compared(compare, tmp_path):
    page = "<!doctype html><html lang=en><title>Shop</title><h1>Shop</h1>"
    pages = {"/": "/en/", "/en/": f"{page}<a href=/account>Account</a><a href=/bills>Bills</a>", "/login": page, "/account": "/login?next=/account", "/bills": f"{page}<meta http-equiv=refresh content='0;url=/login'>"}
    with server(lambda path: pages.get(path.split("?")[0], "")) as address:
        both = ("--before", address, "--after", address, *WIDE)
        code, data = compare(tmp_path, *both)
        assert (code, data["same"], data["led"], data["blocked"]) == (0, ["/", "/login"], ["/account", "/bills"], {}), data
        said = FORGE.compare_report.lines(data)
        assert said[0].startswith("Nothing in sight changed on 2 screens, ") and said[-3:] == ["Not compared: /account and /bills lead to /login.", "Looked at / and /login at 800 px.", "/ leads to /en/."]
        # Somebody asked for this very page, by its address or in a plan.
        code, data = compare(tmp_path, "/account", *both)
        assert (code, data["error"]) == (2, "Nothing was compared: /account leads to /login in both versions. Name that page, or give design.json a state whose steps lead past it.")
        write(tmp_path, {"design.json": json.dumps({"version": 1, "screens": {"account": {"open": "/account", "states": {"past it": {"do": [{"wait": 100}]}}}}})})
        code, data = compare(tmp_path, *both)
        assert (code, data["same"], [*data["blocked"]]) == (1, ["account (past it)"], ["account"]), data


def test_a_page_that_a_script_shows_by_its_route_is_compared(compare, tmp_path):
    def answers(words):
        return lambda _: f"<!doctype html><title>Shop</title><h1></h1><script>document.querySelector('h1').textContent = location.hash === '#/prices' ? '{words}' : 'Shop'</script>"

    with server(answers("Prices")) as before, server(answers("Our prices")) as after:
        code, data = compare(tmp_path, "/", "/#/prices", "--before", before, "--after", after, *WIDE)
    assert (code, data["same"], says(data)) == (0, ["/"], [(["/#/prices"], "h1 “Our prices”: “Prices” → “Our prices”")]), data


def test_an_edited_page_that_leads_to_another_one_never_passes_for_one_that_did_not_change(shop, compare):
    page = SHOP["terms.html"].replace("Terms", "Account") + "<script>location.replace('team.html')</script>"
    write(shop, {"account.html": page})
    commit(shop, "Account")
    write(shop, {"account.html": page.replace("<h1>", "<h1 style=color:#c00>")})
    code, data = compare(shop, "--before", "HEAD", *WIDE)
    assert (code, data["same"], data["blocked"]) == (1, ["index.html", "team.html", "terms.html"], {
        "account.html": "was edited, but leads to /team.html in both versions, so nobody saw what that did. Give design.json a state whose steps lead past it."}), data


@pytest.mark.parametrize("asked, there, leads, still", [
    ("/", "/en/", "/en/", True), ("/", "/#/home", "/#/home", True), ("/", "/index.html", "", None), ("/about", "/About/index.php", "", None), ("/our%20team.html", "/our team", "", None), ("/about", "/en-gb/about/", "/en-gb/about/", True),
    ("/en/about", "/about", "/about", True), ("/me", "/login?next=/me", "/login", False), ("/me", "/", "/", False), ("/account", "/account/login", "/account/login", False), ("/#/account", "/#/login", "/#/login", False),
    ("/list?page=2", "/list?page=2&sort=new", "", None), ("/list?page=2", "/list", "", None), ("/shop.php?page=account", "/shop.php?page=login", "/shop.php?page=login", False), ("/app/", "/app/#!/start", "/app/#!/start", True)])
def test_a_page_leads_elsewhere_where_its_address_names_another_one(asked, there, leads, still):
    for base in ("", "/v1"):
        assert FORGE.site_pages.led(f"http://localhost:5000{base}{asked}", f"http://127.0.0.1:5000{base}{there}", base) == leads
    assert still is None or FORGE.site_pages.itself(asked, leads) == still
    for other in (f"http://localhost:8000{asked}", f"https://login.example.com{asked}", "chrome-error://chromewebdata/"):
        assert (elsewhere := FORGE.site_pages.led(f"http://localhost:5000{asked}", other)) and not FORGE.site_pages.itself(asked, elsewhere)


def test_a_page_that_another_one_leads_to_takes_its_place_among_the_linked_ones():
    leads = {"/": ("", ["/docs", "/blog/1", "/blog/2", "/blog/3", "/blog/start", "/blog/4"]), "/docs": ("/blog/start", [])}
    found, more = FORGE.site_pages.linked(lambda steps: [leads.get(step.args[1], ("", [])) for step in steps], ["http://127.0.0.1:1"])
    assert (found, more) == (["/", "/docs", "/blog/1", "/blog/2", "/blog/3", "/blog/start"], 1)  # Though three of its folder are there.


def test_an_old_page_that_its_server_refused_is_no_new_one(compare, tmp_path):
    page = "<!doctype html><title>Shop</title><h1>Shop</h1>"
    old = {"/": page, "/prices": 500, "/orders": 403}
    with server(lambda path: old.get(path, "")) as before, server(lambda _: page) as after:
        code, data = compare(tmp_path, *old, "/help", "--before", before, "--after", after, "--meant", "/help", *WIDE)
        assert (code, data["same"], data["new"], data["blocked"]) == (1, ["/"], ["/help"], {name: f"cannot be compared, as the old version cannot be opened: the server answers {old[name]}" for name in ("/prices", "/orders")})


def test_a_key_in_the_address_of_a_page_is_written_nowhere(compare, tmp_path):
    keys = ["k7" * 12, "m4" * 12]

    def answers(words):
        links = "".join(f"<a href='/invite?token={key}'>Come in</a>" for key in keys)
        return lambda path: f"<!doctype html><title>Shop</title><h1>Shop</h1>{links}" if path == "/" else f"<!doctype html><title>Come in</title><h1>{words}</h1>"

    with server(answers("Welcome")) as before, server(answers("Come aboard")) as after:
        both = ("--before", before, "--after", after, *WIDE)
        code, data = compare(tmp_path, *both, "--out", "report")
        assert (code, data["changed"]) == (0, ["/invite?token=…", "/invite?token=… (2)"])
        code, gate = compare(tmp_path, *both, "--meant", f"{after}invite?token={keys[0]}", "--meant", f"/invite?token={keys[1]}", "--out", "gate")
        assert (code, gate["meant"], gate["stray"]) == (0, [f"{after}invite?token=…", "/invite?token=…"], []), gate
        refused = [compare(tmp_path, *args)[1]["error"] for args in ((f"{after}invite?token={keys[0]}", *WIDE), (*both, "--meant", f"/none?token={keys[1]}"))]
    assert all("?token=…" in words for words in refused), refused
    written = json.dumps([data, gate, refused]) + "".join(f"{file.name} {file.read_bytes().decode(errors='replace')}" for folder in ("report", "gate") for file in (tmp_path / folder).iterdir())
    assert "invite-token-2-now.png" in written and not any(key in written for key in keys)


def test_a_new_page_that_was_meant_still_fails_for_what_is_wrong_with_it(shop, compare):
    write(shop, {"help.html": SHOP["terms.html"].replace("Terms", "Help") + "<div style=width:900px>Wide</div><script>console.error('No answers')</script>"})
    code, data = compare(shop, "help.html", "--meant", "help.html", *WIDE)
    assert (code, data["new"], data["stray"]) == (1, ["help.html"], []) and [row["says"].split(" at ")[0] for row in data["wrong"]] == ["runs 108 px past the edge of its screen", "logs Console: No answers"], data


def test_a_page_that_nobody_can_read_leaves_the_answer_for_the_others(shop, compare, monkeypatch):
    visit, asked, stuck = FORGE.compare_screen.visit, [], {}

    def visits(browser, site, *args, path, **more):
        if path == "/team.html":
            asked.append(site)  # The new version is asked first.
            if stuck.get(side := "now" if site == asked[0] else "before"):
                stuck[side] -= 1
                raise FORGE.browser.Unanswered("Runtime.evaluate did not finish within 60 seconds.")
        return visit(browser, site, *args, path=path, **more)

    monkeypatch.setattr(FORGE.compare_screen, "visit", visits)

    def answer(which, *args, times=9):
        asked.clear()
        stuck.update({"now": 0, "before": 0} | dict.fromkeys(which, times))
        return compare(shop, *args, *WIDE)

    write(shop, TALLER)
    slow = "it did not answer within 60 seconds"
    for which, state, why in ((("now", "before"), "unread", f"cannot be read in either version: {slow}"), (("now",), "lost", f"can no longer be read: {slow}"),
                              (("before",), "unread", f"cannot be compared, as the old version cannot be read: {slow}")):
        code, data = answer(which)
        assert (code, data["changed"], data[state]) == (1, ["index.html"], ["team.html"]), (which, data)
        assert why in [*data["blocked"].values(), *(row["says"] for row in data["wrong"])]
    code, data = answer(("now", "before"), "team.html")
    assert code == 126 and data["error"] == f"Nothing was compared: team.html cannot be read in either version: {slow}."
    # A busy computer may lose a frame, and then nothing is wrong with the page.
    code, data = answer(("now", "before"), "team.html", times=1)
    assert (code, data["changed"], data["blocked"], data["wrong"]) == (0, ["team.html"], {}, [])


def test_versions_that_lie_below_a_path_are_told_apart_by_it(compare, tmp_path):
    def answers(path):
        version, _, page = path.lstrip("/").partition("/")
        size = {"v1": 32, "v2": 40}.get(version)
        links = f"<a href=/{version}/team style='background:url(/{version}/map.svg)'>Team</a><a href=/help>Help</a>"
        return f"<!doctype html><title>Shop</title><h1 style='font-size:{size}px;line-height:48px'>{page or 'Shop'}</h1>{links}" if size and page in ("", "team") else ""

    with server(answers) as address:
        both = ("--before", f"{address}v1", "--after", f"{address}v2/", *WIDE)
        code, data = compare(tmp_path, *both)
        assert (code, data["changed"], data["absent"]) == (0, ["/", "/team"], []) and [text for _, text in says(data)] == ["h1 (such as “Shop” and “team”): font-size 32px → 40px"], data
        assert compare(tmp_path, f"{address}v2/team", *both)[1]["changed"] == ["/team"]
        code, data = compare(tmp_path, f"{address}v2/team", "--before", f"{address}v1", *WIDE)
        assert code == 2 and data["error"].endswith("v1 lies below a path of its server, so say with --after where the new version starts.")


def test_a_password_in_an_address_stays_out_of_the_answer(compare, tmp_path):
    word = "-".join(("harbour", "lamp", "7421"))
    with server(lambda path: "<!doctype html><title>Shop</title><h1>Shop</h1>" if path == "/" else "") as address:
        code, data = compare(tmp_path, "/", "--before", address.replace("//", f"//ada:{word}@"), "--after", address, *WIDE)
    assert code == 0 and data["compared_with"].startswith("http://ada:") and word not in json.dumps(data)


def test_a_file_is_missing_in_the_same_words_whatever_lies_beside_it(tmp_path):
    write(tmp_path, {"docs/notes.txt": "No page."})
    with FORGE.design._site(tmp_path) as address:
        said = []
        for path in ("docs/", "none.css", "none/none.css", ".git/config"):
            with pytest.raises(HTTPError) as failed:
                urlopen(f"{address}/{path}")
            said.append((failed.value.code, failed.value.reason))
    assert said == [(404, "Not Found")] * 4


@pytest.mark.skipif(os.name == "nt", reason="Windows lets few people make links")
def test_packages_borrowed_from_another_checkout_are_served_and_nothing_else_of_it(tmp_path):
    main = write(tmp_path / "main", {"node_modules/.pnpm/frame@1/node_modules/frame/frame.css": "b{}", "node_modules/plain/plain.css": "i{}", "secret/plan.css": "u{}", "secret/node_modules": "file"})
    (main / "node_modules/frame").symlink_to(".pnpm/frame@1/node_modules/frame", target_is_directory=True)
    (main / "node_modules/stray").symlink_to("../secret", target_is_directory=True)
    tree = write(tmp_path / "tree", {"index.html": SHOP["index.html"]})
    (tree / "node_modules").symlink_to(main / "node_modules", target_is_directory=True)
    (tree / "assets").symlink_to(main / "secret", target_is_directory=True)
    with FORGE.design._site(tree) as address:
        assert [urlopen(f"{address}/node_modules/{name}").read() for name in ("frame/frame.css", "plain/plain.css")] == [b"b{}", b"i{}"]
        for path in ("node_modules/stray/plan.css", "assets/plan.css"):
            with pytest.raises(HTTPError):
                urlopen(f"{address}/{path}")


def test_what_only_the_dark_shows_further_down_is_told(shop, compare):
    drawing = "<svg xmlns='http://www.w3.org/2000/svg' width='300' height='200'><style>rect{fill:#cde}@media(prefers-color-scheme:dark){rect{fill:%s}}</style><rect width='300' height='200'/></svg>"
    write(shop, {"terms.html": SHOP["terms.html"] + "<div style=height:2000px></div><img src=map.svg alt=Map>", "map.svg": drawing % "#123"})
    commit(shop, "Map")
    write(shop, {"map.svg": drawing % "#f00"})
    code, data = compare(shop, "--before", "HEAD", "terms.html", *WIDE)
    assert code == 0 and says(data) == [(["terms.html"], "img “Map”: drawn differently in the dark at 800 px")]


def test_a_pixel_that_is_a_shade_off_is_no_look_for_the_dark(shop, compare):
    # Chrome draws one and the same page like that now and then. No element tells of what a picture has in it.
    dot = "<img src=dot.svg alt=Dot>"
    write(shop, {"terms.html": SHOP["terms.html"] + dot, "dot.svg": "<svg xmlns='http://www.w3.org/2000/svg' width='300' height='60'><style>rect{fill:#808283}@media(prefers-color-scheme:dark){rect{fill:#818283}}</style><rect width='5' height='5'/></svg>"})
    commit(shop, "Dot")
    write(shop, {"terms.html": SHOP["terms.html"].replace("<h1>Terms", "<h1>Our terms") + dot})
    code, data = compare(shop, "--before", "HEAD", "terms.html", *WIDE)
    assert code == 0 and says(data) == [(["terms.html"], "h1 “Our terms”: “Terms” → “Our terms”")] and data["looked_at"]["terms.html"]["at"] == ["800 px"]


def test_a_file_that_only_the_dark_look_loads_is_no_file_that_no_screen_loads(shop, compare, tmp_path):
    sign = "<svg xmlns='http://www.w3.org/2000/svg' width='90' height='30'><rect width='90' height='30' fill='%s'/></svg>"
    was = {**SHOP, "day.svg": sign % "#246", "night.svg": sign % "#9cf", "terms.html": SHOP["terms.html"] + "<picture><source srcset=night.svg media='(prefers-color-scheme:dark)'><img src=day.svg alt=Logo></picture>"}
    write(tmp_path / "old", was)
    write(shop, was)
    commit(shop, "Logo")
    write(shop, {"night.svg": sign % "#fc9"})
    for before in ("HEAD", str(tmp_path / "old")):
        code, data = compare(shop, "--before", before, "--meant", "nothing", *WIDE)
        assert code == 1 and says(data) == [(["terms.html"], "img “Logo”: drawn differently in the dark at 800 px")], data
        assert data["notes"] == [] and data["looked_at"]["index.html"]["at"] == ["800 px"]  # It has no look for the dark.


def test_a_submodule_is_compared_with_the_commit_that_it_was_at(shop, compare, tmp_path):
    theme = write(shop / "theme", {"theme.css": "h1{color:#246}"})
    git_out(theme, "init", "-q", "-b", "main")
    commit(theme)
    write(shop, {"team.html": SHOP["team.html"].replace("styles.css", "theme/theme.css")})
    commit(shop, "Theme")
    git_out(shop, "config", "diff.ignoreSubmodules", "all")  # As a project may do to keep `git status` short.
    write(shop, {"team.html": SHOP["team.html"].replace("styles.css", "theme/theme.css").replace("<h1>Team", "<h1>Our team")})
    code, data = compare(shop, "--before", "HEAD", "team.html", *WIDE)
    assert code == 0 and says(data) == [(["team.html"], "h1 “Our team”: “Team” → “Our team”")]
    was = git_out(theme, "rev-parse", "HEAD").strip()
    write(theme, {"theme.css": "h1{color:#c00}"})
    for step in (lambda: None, lambda: commit(theme)):  # Edited, and then at another commit.
        step()
        code, data = compare(shop, "--before", "HEAD", "team.html", *WIDE)
        assert code == 0 and says(data) == [(["team.html"], "h1 “Our team”: “Team” → “Our team”, color #224466 → #cc0000")], data
    (theme / ".git").rename(tmp_path / "elsewhere")
    git_out(theme, "init", "-q", "-b", "main")
    commit(theme)
    code, data = compare(shop, "--before", "HEAD", *WIDE)
    assert (code, data["same"], data["blocked"]) == (1, ["index.html", "terms.html"], {
        "team.html": f"loads theme/theme.css, whose old version is out of reach: the commit that theme was at is not here. Fetch it with `git -C theme fetch origin {was}`."})
    (shop / "news").mkdir()
    code, data = compare(shop / "news", "../team.html", "--before", "HEAD", *WIDE)  # As it has to be typed there.
    assert code == 2 and data["error"].endswith(f"the commit that theme was at is not here. Fetch it with `git -C ../theme fetch origin {was}`."), data
    code, data = compare(shop, "/team.html", "--before", "HEAD", "--serve", FILES, *WIDE)  # Where only the server knows which page takes what from it.
    assert (code, data["changed"], data["blocked"]) == (1, ["/team.html"], {
        "theme": f"changed, but its old version is out of reach, so both copies have it as it is now: the commit that theme was at is not here. Fetch it with `git -C theme fetch origin {was}`."})


def test_a_submodule_that_is_not_here_or_lies_in_another_one_was_not_compared(shop, compare):
    theme, base = write(shop / "theme", {"theme.css": "h1{color:#246}", ".gitignore": "dist"}), write(shop / "theme/base", {"base.css": "h1{color:#246}"})
    pages = {name: SHOP["team.html"].replace("styles.css", f"theme/{style}") for name, style in {"index.html": "base/base.css", "team.html": "theme.css", "terms.html": "dist/app.css"}.items()}
    write(shop, pages)
    for repo in (base, theme):
        git_out(repo, "init", "-q", "-b", "main")
        commit(repo)
    commit(shop, "Theme")
    write(theme, {"base/base.css": "h1{color:#c00}", "dist/app.css": "h1{color:#c00}"})
    commit(base)
    again = "Check the old version out beside this one, with its submodules, and name its folder, or the address where it runs, with --before."
    code, data = compare(shop, "--before", "HEAD", *pages, *WIDE)
    assert data["blocked"].pop("terms.html").startswith("loads theme/dist/app.css, which Git does not keep, so there is no old one to compare with.")
    assert (code, data["same"], data["blocked"]) == (1, ["team.html"], {"index.html": f"loads theme/base/base.css, whose old version is out of reach: theme/base is a submodule in a submodule. {again}"}), data
    code, data = compare(shop, *(f"/{name}" for name in pages), "--before", "HEAD", "--serve", FILES, *WIDE)
    assert (code, data["same"], data["blocked"]) == (1, ["/index.html", "/team.html"], {
        "theme/base": f"changed, but its old version is out of reach, so both copies have it as it is now: theme/base is a submodule in a submodule. {again}",
        "/terms.html": "loads theme/dist/app.css, which Git ignores, so neither copy has it. Have the --serve command build it before it starts the server."}), data
    commit(theme)
    commit(shop, "Red")
    theme.rename(shop.parent / "away")  # Windows deletes none of the files that Git keeps for itself.
    theme.mkdir()  # As a clone has it before anybody asks for its submodules.
    lost = "loads theme/theme.css, whose old version is out of reach: the commit that theme was at is not here."
    code, data = compare(shop, "--before", "HEAD~1", "team.html", *WIDE)
    assert code == 2 and data["error"] == f"Nothing was compared: team.html {lost} Fetch it with `git submodule update --init theme`."
    git_out(shop, "rm", "-q", "--cached", "theme")
    write(shop, {"team.html": SHOP["team.html"]})  # What only the old page asks for counts as well.
    code, data = compare(shop, "--before", "HEAD~1", "team.html", *WIDE)
    assert code == 2 and data["error"] == f"Nothing was compared: team.html {lost} {again}"


def test_a_folder_within_a_site_takes_its_styles_from_above(shop, compare):
    write(shop, {"news/first.html": SHOP["team.html"].replace("styles.css", "../styles.css")})
    commit(shop, "News")
    write(shop, TALLER)
    for args in ((), ("first.html",)):
        code, data = compare(shop / "news", "--before", "HEAD", *args, *WIDE)
        assert (code, data.get("changed"), data.get("through")) == (0, ["news/first.html"], {"news/first.html": ["styles.css"]}), data


@pytest.mark.skipif(os.name == "nt", reason="Git makes no links on Windows by default")
def test_a_file_behind_a_link_out_of_the_site_counts_as_changed(tmp_path, compare):
    shop = write(tmp_path / "shop", {"shared/styles.css": SHOP["styles.css"], "site/index.html": SHOP["index.html"].replace("styles.css", "assets/styles.css")})
    (shop / "site/assets").symlink_to("../shared")
    git_out(shop, "init", "-q", "-b", "main")
    commit(shop)
    write(shop, {"shared/styles.css": TALLER["styles.css"]})
    code, data = compare(shop, "--root", "site", *WIDE)
    assert (code, data["changed"], data["through"], data["notes"]) == (0, ["index.html"], {"index.html": ["assets/styles.css"]}, [])
    # Git has another name for it here too, and the answer must not say that no page loads that one.
    code, data = compare(shop, "site/index.html", "--root", ".", *WIDE)
    assert (code, data["through"], data["notes"]) == (0, {"site/index.html": ["site/assets/styles.css"]}, [])


def test_a_large_project_and_a_clone_without_history(tmp_path, compare):
    shop = branched(write(tmp_path / "shop", {f"articles/a-long-name-for-an-article-{number}.txt": "Words." for number in range(400)}))
    write(shop, TALLER)
    commit(shop, "Taller")
    clone = tmp_path / "clone"
    git_out(tmp_path, "clone", "-q", "--depth", "1", "--branch", "change", shop.as_uri(), str(clone))
    git_out(clone, "checkout", "-q", "--detach")
    git_out(clone, "branch", "-D", "change")
    code, data = compare(clone, "team.html", *WIDE)
    assert (code, data["changed"]) == (0, []) and data["notes"][0].startswith("No remote branch, main or master is known here")
    code, data = compare(clone, "team.html", "--meant", "nothing", *WIDE)
    assert code == 2 and data["error"].endswith("A checkout in CI needs the whole history, which actions/checkout gets with fetch-depth: 0.")
    git_out(clone, "fetch", "-q", "--depth", "1", "origin", "main:refs/remotes/origin/main")
    code, data = compare(clone, "team.html", "--meant", "nothing", *WIDE)
    assert (code, data["changed"], data["stray"]) == (1, ["team.html"], ["team.html"])


def test_the_report_takes_the_place_of_nothing_but_an_earlier_one(shop, compare):
    write(shop, TALLER)
    code, data = compare(shop, "--out", ".", *WIDE)
    assert code == 2 and "holds something else, which the report could overwrite" in data["error"] and (shop / "index.html").read_text(encoding="utf-8") == SHOP["index.html"]
    assert compare(shop, "team.html", "--out", "compared", *WIDE)[0] == 0
    assert {path.name for path in (shop / "compared").iterdir()} == {".gitignore", "index.html", "pull-request.md", "team-before.png", "team-now.png"} and "compared" not in git_out(shop, "status", "--short")
    write(shop, {"compared/.gitignore": "# Ours\n*\n"})
    # A second run finds no page in the first one's report, not even where Git has nothing to say, and leaves none of its pictures.
    code, data = compare(shop, "--before", ".", "index.html", "terms.html", "--out", "compared", *WIDE)
    assert (code, data["same"]) == (0, ["index.html", "terms.html"]) and {path.name for path in (shop / "compared").iterdir()} == {".gitignore", "index.html", "pull-request.md"}
    assert list(compare(shop, "--before", ".", *WIDE)[1]["looked_at"]) == ["index.html", "team.html", "terms.html"]
    write(shop, {"styles.css": SHOP["styles.css"]})
    assert compare(shop, "--out", "compared", *WIDE)[1]["changed"] == [] and [path.name for path in (shop / "compared").iterdir()] == [".gitignore"]
    assert (shop / "compared/.gitignore").read_text(encoding="utf-8") == "# Ours\n*\n"


def test_a_plan_gives_the_screens_and_their_states(shop, compare):
    menu = "<button id=menu onclick='list.hidden = !list.hidden'>Menu</button><ul id=list hidden><li class=choice>Bread</li></ul>"
    screens = {"home": {"open": "index.html", "states": {"menu open": {"do": [{"click": "#menu"}]}}}, "team": {"open": "team.html"}}
    write(shop, {"index.html": SHOP["index.html"] + menu, "design.json": json.dumps({"version": 1, "screens": screens})})
    commit(shop, "Menu")
    write(shop, {"styles.css": SHOP["styles.css"] + ".choice{color:#c00}"})
    code, data = compare(shop, "--before", "HEAD", *WIDE)
    assert (code, data["changed"], data["same"]) == (0, ["home (menu open)"], ["home", "team"]) and says(data) == [(["home (menu open)"], "li.choice “Bread”: color #000000 → #cc0000")]
    write(shop, {"index.html": SHOP["index.html"] + menu.replace("id=menu", "id=other")})
    code, data = compare(shop, "--before", "HEAD", "--screen", "home (menu open)", *WIDE)
    assert (code, data["lost"], list(data["looked_at"])) == (1, ["home (menu open)"], ["home (menu open)"]) and "can no longer be reached" in data["wrong"][0]["says"]
    commit(shop, "Other menu")
    write(shop, TALLER)
    code, data = compare(shop, "--before", "HEAD", "--screen", "home (menu open)", "--screen", "team", *WIDE)
    assert (code, data["changed"], [*data["blocked"]]) == (1, ["team"], ["home (menu open)"])  # Somebody asked for it.
    code, data = compare(shop, "--screen", "till")
    assert code == 2 and data["error"].endswith("has no screen named till.")


def test_a_state_that_only_a_phone_can_reach_is_there_in_both_versions(shop, compare):
    menu, styles = "<button id=burger onclick='list.hidden = false'>Menu</button><ul id=list hidden><li class=choice>Bread</li></ul>", SHOP["styles.css"] + "@media(min-width:600px){#burger{display:none}}"
    plan = {"home": {"open": "index.html", "states": {"menu": {"do": [{"click": "#burger"}]}}}}
    write(shop, {"index.html": SHOP["index.html"] + menu, "styles.css": styles, "design.json": json.dumps({"version": 1, "screens": plan})})
    commit(shop, "Menu")
    write(shop, {"styles.css": styles + ".choice{color:#c00}"})
    code, data = compare(shop, "--before", "HEAD", "--width", 390, *WIDE)
    assert (code, data["changed"], data["same"], data["absent"], data["notes"]) == (0, ["home (menu)"], ["home"], [], ["Neither version has home (menu) at 800 px."]), data
    assert FORGE.compare_report.lines(data)[0].startswith("1 of 2 screens changed") and data["looked_at"]["home (menu)"]["at"] == ["390 px"]


def test_a_file_that_git_does_not_have_is_named_and_never_passed_over(shop, compare):
    write(shop, {".gitignore": "dist\n", "index.html": SHOP["index.html"].replace("styles.css", "dist/app.css"), "team.html": SHOP["team.html"].replace("styles.css", "gone.css")})
    commit(shop)
    write(shop, {"dist/app.css": SHOP["styles.css"], "index.html": SHOP["index.html"].replace("styles.css", "dist/app.css") + "<p>More</p>"})
    code, data = compare(shop, "--before", "HEAD", "index.html", *WIDE)
    assert code == 2 and data["error"].startswith("Nothing was compared: index.html loads dist/app.css, which Git does not keep, so there is no old one to compare with. If it is built, give the command")
    (shop / "dist/app.css").unlink()  # Nor is it any better where nobody has built it.
    code, data = compare(shop, "--before", "HEAD", "index.html", *WIDE)
    assert code == 2 and data["error"].startswith("Nothing was compared: index.html loads dist/app.css, which Git ignores and which is not here. Have a --serve command make it in both versions, or make it here"), data
    write(shop, {"team.html": SHOP["team.html"].replace("styles.css", "gone.css") + "<p>More</p>"})
    code, data = compare(shop, "--before", "HEAD", "team.html", *WIDE)
    assert code == 0 and "Neither version has gone.css, which a page asks for. If they lie elsewhere, name the folder the site is served from with --root." in data["notes"]
    write(shop, {"team.html": "<!doctype html><title>Team</title><script type=module src=main.ts></script>", "main.ts": "const one: number = 1"})
    code, data = compare(shop, "--before", "HEAD", "team.html", *WIDE)
    assert code == 2 and data["error"].startswith("Nothing was compared: team.html loads main.ts, which no browser can run before it is built, so this site needs its server. Add --serve")


def test_a_page_with_styles_of_an_installed_package_says_that_only_todays_are_here(shop, compare):
    write(shop, {".gitignore": "node_modules\ndist\n", "package-lock.json": "1", "node_modules/kit/kit.css": "h1{color:#246}", "dist/built.html": SHOP["terms.html"],
                 "team.html": SHOP["team.html"].replace("styles.css", "node_modules/kit/kit.css")})
    commit(shop)
    code, data = compare(shop, "--before", "HEAD", "dist/built.html", *WIDE)  # Though no file that Git has is another one.
    assert code == 2 and data["error"].startswith("Nothing was compared: dist/built.html is a page which Git does not keep, so there is no old one to compare with."), data
    write(shop, {"package-lock.json": "2"})
    said = "package-lock.json changed, and both versions ran with the packages that are installed now."
    for page, notes in (("team.html", [said]), ("index.html", [])):
        code, data = compare(shop, "--before", "HEAD", page, *WIDE)
        assert (code, data["same"], data["notes"]) == (0, [page], notes), data


def test_a_folder_of_a_site_that_git_does_not_have_never_passes_for_one_that_did_not_change(shop, compare):
    built = SHOP["index.html"].replace("styles.css", "app.css")
    write(shop, {".gitignore": "dist\npublic/app.css\n", "public/index.html": built, "public/terms.html": SHOP["terms.html"]})
    commit(shop, "Built")
    write(shop, {"src/app.scss": "h1 { color: red }", "dist/index.html": built, "dist/app.css": SHOP["styles.css"], "public/app.css": SHOP["styles.css"]})
    for folder, args in ((shop, ("--root", "dist")), (shop / "dist", ())):
        code, data = compare(folder, "--before", "HEAD", *args, *WIDE)
        assert code == 2 and data["error"].startswith(f"Found no page in {(shop / 'dist').resolve()} but index.html, which Git does not keep, so there is no old one to compare with. If it is built, give"), data
    code, data = compare(shop, "--before", "HEAD", "--root", "public", *WIDE)  # The page is Git's, and its styles are not.
    assert (code, data["same"], [*data["blocked"]]) == (1, ["terms.html"], ["index.html"]) and data["blocked"]["index.html"].startswith("loads app.css, which Git does not keep, "), data


def test_a_picture_that_git_lfs_holds_comes_from_its_store(shop, compare, monkeypatch):
    red, blue = (f'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="60"><rect width="80" height="60" fill="{ink}"/></svg>' for ink in ("#c00", "#00c"))
    oid = hashlib.sha256(red.encode()).hexdigest()
    pointer, page = f"version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize {len(red)}\n", SHOP["terms.html"] + "<img src=sign.svg alt=Sign>"
    for name, value in {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}.items():  # As on a computer without Git LFS. Its filter would put a note in the place of each picture here.
        monkeypatch.setenv(name, value)
    write(shop, {".gitattributes": "*.svg filter=lfs\n", "sign.svg": pointer, "terms.html": page, "apps/web/sign.svg": pointer, "apps/web/terms.html": page})
    commit(shop, "Sign")
    write(shop, {"sign.svg": blue})
    code, data = compare(shop, "--before", "HEAD", "terms.html", *WIDE)
    assert code == 2 and data["error"] == "Nothing was compared: terms.html loads sign.svg, whose old version is out of reach: Git LFS has it elsewhere. Fetch it with `git lfs fetch --all`."
    code, data = compare(shop, "--before", "HEAD", "index.html", "terms.html", *WIDE)
    assert (code, data["same"], [*data["blocked"]], data["notes"]) == (1, ["index.html"], ["terms.html"], [])
    served = ("--before", "HEAD", "--serve", FILES, *WIDE)
    code, data = compare(shop, "/terms.html", *served)
    assert code == 2 and data["error"].startswith("Nothing was compared: /terms.html loads sign.svg, whose old version is out of reach: Git LFS has it elsewhere.")
    code, data = compare(shop, "/index.html", *served)
    assert (code, data["same"], data["blocked"]) == (0, ["/index.html"], {}) and data["notes"][0].startswith("No old version was there of sign.svg, which no page asked for by that name.")
    write(shop, {f".git/lfs/objects/{oid[:2]}/{oid[2:4]}/{oid}": red})
    for args, page in ((("--before", "HEAD", "terms.html", *WIDE), "terms.html"), (("/terms.html", *served), "/terms.html")):
        code, data = compare(shop, *args)
        assert code == 0 and says(data) == [([page], "img “Sign”: drawn differently")]
    write(shop, {"apps/web/sign.svg": red})
    code, data = compare(shop / "apps/web", "--before", "HEAD", *WIDE)  # The rule for LFS lies above the site.
    assert (code, data.get("same"), data.get("blocked")) == (0, ["terms.html"], {}), data
    write(shop, {"note.py": f"import sys\nsys.stdin.buffer.read()\nsys.stdout.buffer.write({pointer.encode()!r})\n"})
    git_out(shop, "config", "filter.lfs.clean", f'"{sys.executable}" note.py')  # With its filter Git sees by itself that the picture is the one that it has a note of.
    code, data = compare(shop / "apps/web", "--before", "HEAD", *WIDE)
    assert (code, data["changed"], data.get("same")) == (0, [], None), data
    git_out(shop, "config", "--unset", "filter.lfs.clean")
    theme = write(shop / "theme", {".gitattributes": "*.svg filter=lfs\n", "sign.svg": pointer})
    git_out(theme, "init", "-q", "-b", "main")
    commit(theme)
    write(shop, {"terms.html": SHOP["terms.html"] + "<img src=theme/sign.svg alt=Sign>"})
    commit(shop, "Theme")
    write(theme, {"sign.svg": blue})
    code, data = compare(shop, "--before", "HEAD", "terms.html", *WIDE)  # A submodule has a store of its own.
    assert code == 2 and data["error"].endswith("theme/sign.svg, whose old version is out of reach: Git LFS has it elsewhere. Fetch it with `git -C theme lfs fetch --all`."), data
    write(theme, {f".git/lfs/objects/{oid[:2]}/{oid[2:4]}/{oid}": red})
    code, data = compare(shop, "--before", "HEAD", "terms.html", *WIDE)
    assert code == 0 and says(data) == [(["terms.html"], "img “Sign”: drawn differently")], data


def test_what_cannot_be_compared_is_said_before_a_page_is_opened(shop, compare, tmp_path):
    code, data = compare(shop)
    assert code == 0 and FORGE.compare_report and data["changed"] == []
    write(shop, TALLER)
    (tmp_path / "bare").mkdir()
    (shop / "css").mkdir()
    for folder, args, words in (
            (shop, ("css",), "css is a folder. Name the pages in it"),
            (shop, ("--before", "main", "--after", "change"), "change is no folder and no address. To look at another branch, check it out beside this one"),
            (shop, ("--meant", "a["), "--meant a[ is neither a screen here nor a CSS selector. The screens: index.html, team.html and terms.html."),
            (shop, ("--meant", "a[title='::b']:before, .sm\\:before\\:flex::after"), "which no selector finds. Name the element itself: a[title='::b'], .sm\\:before\\:flex"),
            (shop, ("--before", "nowhere"), "nowhere names no commit here."),
            (shop, ("--after", "."), "--after goes with a --before"),
            (shop, ("none.html",), "There is no none.html, neither now nor before."),
            (shop, (f"none.html?token={'k7' * 12}",), "There is no none.html?token=…, neither now nor before."),
            (shop, (f"{'n' * 300}.html?token={'k7' * 12}",), f"There is no {'n' * 300}.html?token=…, neither now nor before."),  # No system has room for such a name, as Windows has none for a `?` in one.
            (shop, ("--before", "n" * 300), f"{'n' * 300} names no commit here."),
            (shop, ("--root", f"away?code={'k7' * 12}"), "away?code=…"),
            (shop, ("http://localhost:1/",), "http://localhost:1/ shows one version only."),
            (shop, ("--width", 10), "Widths run from 200 to 3840 pixels."),
            (shop, ("--screen", "home"), "--screen names a screen of a plan, and there is none here."),
            (shop, ("--before", str(shop), "--serve", "true"), "--serve starts both versions from Git."),
            (tmp_path, (), "is in no Git repository, so say with --before where the old version is"),
            (tmp_path, ("--before", "bare", "--after", "bare"), "Found no page in ")):
        code, data = compare(folder, *args)
        assert code == 2 and words in data["error"], (args, data)


def test_a_branch_goes_before_a_folder_of_its_name(shop, compare):
    write(shop, TALLER)
    write(shop / "main", {"team.html": SHOP["team.html"], "styles.css": TALLER["styles.css"]})
    code, data = compare(shop, "--before", "main", "team.html", *WIDE)
    assert (code, data["changed"], data["notes"][0]) == (0, ["team.html"], "There is a folder named main here too. Write ./main for that one.")
    assert compare(shop, "--before", "./main", "team.html", *WIDE)[1]["changed"] == []


@pytest.mark.skipif(os.name == "nt", reason="Windows has no signal that a program cannot see coming")
def test_no_copy_of_the_old_version_outlives_a_command_that_was_killed(shop, tmp_path):
    write(shop, TALLER)
    copies = tmp_path / "copies"
    copies.mkdir()
    asked = subprocess.Popen([sys.executable, str(SCRIPT), "design", "compare", *map(str, WIDE)], cwd=shop, env={**os.environ, "TMPDIR": str(copies)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 60
        while not (there := [*copies.glob("*/checkout/terms.html")]) and time.monotonic() < deadline:
            time.sleep(0.01)
        assert there
    finally:
        asked.send_signal(signal.SIGKILL)
        asked.wait()
    deadline = time.monotonic() + 30
    while there[0].exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not there[0].exists()


def test_a_command_that_somebody_stops_says_so_and_nothing_else(shop, monkeypatch, capsys):
    def stop(*_, **__):
        raise KeyboardInterrupt

    monkeypatch.setattr(FORGE.design_compare, "versions", stop)
    monkeypatch.chdir(shop)
    assert FORGE.entrypoint.main(["design", "compare"]) == 130
    said = capsys.readouterr()
    assert (said.out, said.err) == ("", "Stopped.\n")


def test_the_command_starts_its_own_browser_and_answers_in_words(shop):
    write(shop, TALLER)
    done = run_raw("--pretty", "design", "compare", "team.html", "--width", "800", "--meant", "nothing", cwd=shop, timeout=120)
    if done.returncode == 126 and not os.environ.get("CI"):
        pytest.skip(done.stdout)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "- 2 × button.button (such as “Invite” and “Ask”): height 40px → 48px, 8 px taller" in done.stdout
