"""The page that shows a person what changed, held to the check that every page is held to, and the text and pictures for a pull request."""
import re

import pytest

from design_support import FORGE, browser, comparing, held, pair  # noqa: F401
from test_design_compare import HEAD, SHOP, TALLER, branched, write

pytestmark = pytest.mark.xdist_group("compare-page")  # One worker builds the report, once.
PAGE = FORGE.compare_page
SLY = "</script><script>document.title = 'taken'</script> @someone ![x](https://pictures.test/x.png) `code`"  # Words that would rather be more than words.
EDITED = {
    **TALLER,  # Reaches team.html, which nobody edited.
    "index.html": SHOP["index.html"].replace("Buy", SLY.replace("<", "&lt;")).replace("<h1>", "<h1 style=\"width:420px\">"),  # Too wide for a phone.
    "terms.html": SHOP["terms.html"].replace("Plain", "Other"),
    "jobs.html": f"{HEAD}<h1>Jobs</h1>",
}


@pytest.fixture(scope="module")
def report(held, tmp_path_factory):
    """The folder that `--out` writes, and what the command answered."""
    folder = tmp_path_factory.mktemp("report")
    write(branched(folder / "shop"), EDITED)
    with pytest.MonkeyPatch.context() as patch:
        code, data = comparing(patch, held)(folder / "shop", "--width", 390, "--width", 800, "--out", folder / "out")
    assert (code, data["changed"], data["new"]) == (1, ["index.html", "terms.html", "team.html"], ["jobs.html"]), data
    return folder / "out", data


@pytest.fixture
def page(report, browser):
    page = browser.page()
    page.viewport(1440, 900)
    page.open((report[0] / "index.html").as_uri())
    yield page
    page.close()


def test_the_page_passes_the_check_that_every_page_is_held_to(report, pair):
    address = (report[0] / "index.html").as_uri()
    for found in FORGE.design_check.measure(pair, [(address, {}, True), (address, {"dark": True}, False)]):
        assert found["findings"] == [] and found["pressed"] > 5, found


def test_what_nobody_edited_stands_first_and_what_is_wrong_now_leads_to_its_picture(page):
    screens = "() => [...document.querySelectorAll('.screens h2, .screens b')].map(one => one.textContent)"
    assert page.evaluate(screens) == ["Outside the pages that were edited", "team.html", "Edited", "index.html", "terms.html", "New", "jobs.html"]
    at = "() => [document.querySelector('.bar h2').textContent, document.querySelector('#widths [aria-pressed=true]').textContent]"
    assert page.evaluate(at) == ["team.html", "800 px"]
    page.evaluate("() => document.querySelector('.wrong button').click()")
    assert page.evaluate(at) == ["index.html", "390 px"] and page.evaluate("() => document.querySelector('.wrong').textContent") == "index.html runs 54 px past the edge of its screen at 390 px"


def test_places_close_together_share_a_mark_until_their_change_is_chosen(page):
    marks = "() => [...document.querySelectorAll('.stage figure')].map(one => one.querySelectorAll('.box').length)"
    assert page.evaluate(marks) == [1, 1]  # Two buttons beside each other, before and now.
    page.press("ArrowDown", 40)
    assert page.evaluate(marks) == [2, 2] and page.evaluate("() => document.activeElement.className") == "change"
    page.press("ArrowRight", 39)
    assert page.evaluate("() => document.querySelector('.bar h2').textContent") == "index.html"


def test_the_line_and_the_flip_show_both_versions_in_one_place(page):
    show = lambda name: page.evaluate("name => [...document.querySelectorAll('#views button')].find(one => one.textContent === name).click()", name)
    seen = "() => [...document.querySelectorAll('.stage img')].map(one => one.alt)"
    show("Slide")
    assert page.evaluate(seen) == ["team.html at 800 px, before", "team.html at 800 px, now"]
    page.evaluate("() => document.querySelector('[type=range]').focus()")
    page.press("End", 35)
    assert page.evaluate("() => document.querySelector('.stage').style.getPropertyValue('--cut')") == "100%"
    show("Flip")
    assert page.evaluate(seen) == ["team.html at 800 px, now"]
    page.evaluate("() => document.querySelector('button.frame').click()")
    assert page.evaluate(seen) == ["team.html at 800 px, before"] and page.evaluate("() => document.activeElement.className") == "frame"  # So that the next press turns it back.


def test_a_small_change_is_shown_close_up_and_its_marks_can_go(page):
    state = "() => ['.part', '.box'].map(name => document.querySelectorAll(`.stage ${name}`).length)"
    assert page.evaluate(state) == [2, 2]
    page.evaluate("() => { document.querySelector('#whole').click(); document.querySelector('#marks').click(); }")
    assert page.evaluate(state) == [0, 0]


def test_the_picture_glides_only_to_another_part_of_itself(page):
    press = "name => { document.querySelector(name).click(); return getComputedStyle(document.querySelector('.view')).transform; }"
    lies = page.evaluate("() => getComputedStyle(document.querySelector('.view')).transform")
    assert [page.evaluate(press, name) for name in ("#marks", ".change")] == [lies, lies]  # It stays, and it sets off from where it is.
    page.wait(0.5)
    assert page.evaluate(press, "#widths button") != lies and page.evaluate("() => document.getAnimations().length") == 0


def test_a_mark_and_its_number_are_whole_wherever_they_lie(page):
    page.media(still=True)
    page.viewport(390, 844)
    lost = """box => {
        const all = data.screens[0].looks[at.look];
        all.rows = [all.rows[0], all.rows[0]]; all.shots = [{...all.shots[0], marks: [{row: 0, before: box, now: box}, {row: 1, before: [60, 500, 300, 80], now: [60, 500, 300, 80]}]}]; draw();
        const frame = document.querySelector(".frame").getBoundingClientRect(), marks = [...document.querySelectorAll(".frame")].flatMap(one => [...one.querySelectorAll(".box, .number")]);
        return [marks.length, marks.filter(one => one.closest(".picture")).length, [...document.querySelector(".frame").querySelectorAll(".number")].filter(one => {
            const {left, top, right, bottom} = one.getBoundingClientRect();
            return left < frame.left || top < frame.top || right > frame.right || bottom > frame.bottom;
        }).length];
    }"""
    for box in ([20, 200, 760, 24], [0, 0, 800, 20], [0, 300, 30, 30], [770, 300, 30, 30], [770, 0, 30, 20], [0, 0, 20, 20]):
        assert page.evaluate(lost, box) == [8, 0, 0], box


def test_what_no_picture_shows_is_told_on_the_page_and_in_the_pull_request(browser, tmp_path):
    screen, report = FORGE.compare_screen, FORGE.compare_report
    told = screen.Told("own", "nav > a", "Home", "a", "", False, True, [FORGE.compare_elements.Fact("color", "oklch(0.62 0.2 25)", "#cc0000")], None, (0, 0))
    left = screen.Told("then", "header", "Quay", "header", "", False, False, [FORGE.compare_elements.Fact("stays", "in sight", "")], None, (0, 0))
    looks = [report.Look("index.html", 800, False, screen.Screen("changed", changes=[told, left]), ["index.html"], "index.html", False)]
    PAGE.write(tmp_path / "out", looks, report.answer(looks, "main", notes=[]), "shop", lambda jobs: jobs)
    text = (tmp_path / "out" / PAGE.TEXT).read_text(encoding="utf-8")
    assert "\n1. `nav > a “Home”`: `color oklch(0.62 0.2 25) → #cc0000`, `out of sight`\n\nAs a result: `header “Quay”: no longer stays in sight while the page scrolls`\n" in text and "![" not in text
    page = browser.page()
    page.open((tmp_path / "out/index.html").as_uri())
    assert page.evaluate("() => [document.querySelector('.stage').textContent, document.querySelectorAll('.fact .chip').length, document.querySelectorAll('.fact').length]") == ["No picture shows this", 2, 2]
    page.close()


def test_no_word_of_a_page_is_more_than_a_word(report, page):
    title, scripts, here = page.evaluate("() => [document.title, document.scripts.length, [...document.images].every(one => one.src.startsWith('data:'))]")
    assert (title, scripts, here) == ("shop: 3 of 4 screens changed, and index.html is wrong now", 2, True)
    page.press("ArrowRight", 39)
    assert "</script><script>" in page.evaluate("() => document.querySelector('.list').textContent")
    text = (report[0] / "pull-request.md").read_text(encoding="utf-8")
    assert "@someone" in text or "</script>" in text
    bare = re.sub(r"(`+) .*? \1(?!`)|`[^`\n]*`", "", re.sub(r"(?s)```text\n.*?\n```\n|</?(details|summary)>", "", text))
    assert not re.search(r"[`@<]|https?:", bare), bare


def test_a_pull_request_gets_the_pictures_its_text_names(report):
    out, data = report
    text = (out / "pull-request.md").read_text(encoding="utf-8")
    named = re.findall(r"\]\(\./([^)]+)\)", text)
    assert sorted(named) == sorted(path.name for path in out.glob("*.png")) == ["page-before.png", "page-now.png", "team-before.png", "team-now.png", "terms-before.png", "terms-now.png"]
    assert "\nNew: `jobs.html`.\n" in text and "\n- `index.html runs 54 px past the edge of its screen at 390 px`\n" in text
    assert text.endswith("Looked at index.html, jobs.html, terms.html and team.html at 390 and 800 px.\n```\n\n</details>\n")
    person, reviewer = data["files"]
    assert person == f"For a person: {out / 'index.html'}" and reviewer.startswith("For a pull request that is open: gh pr comment --body-file ") and reviewer.count("--attach ") == 6


def test_words_with_code_marks_stay_one_piece_of_code():
    assert [PAGE._code(words) for words in ("a", "a `b` c", "``")] == ["`a`", "`` a `b` c ``", "``` `` ```"]


def test_with_a_gate_what_nobody_meant_stands_first():
    changes = [{"meant": True, "screens": ["home", "prices"]}, {"meant": False, "screens": ["prices"]}]
    data = {"gate": True, "stray": ["prices", "jobs"], "changed": ["home", "prices"], "changes": changes, "new": ["jobs", "team"], "lost": ["old"], "own": ["home"], "through": {"prices": ["a.css"]}}
    assert PAGE._groups(data) == [("Can no longer be opened", ["old"]), ("Not meant", ["prices", "jobs"]), ("Meant", ["home"]), ("New", ["team"])]
