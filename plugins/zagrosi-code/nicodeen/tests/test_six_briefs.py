"""Pages for unlike clients that look alike are named, whatever their words; a page that did not load never counts."""
import json

import pytest

from design_support import browser  # noqa: F401
from forge_test_helpers import ROOT, load_zagrosi_module

PLAIN = "<!doctype html><title>t</title><body style='background:{}'><h1>{}</h1>"
OTHER = "<!doctype html><title>t</title><body style='background:white'><h1 style='margin:300px 0 0;text-align:center;font:300 20px serif'>Book 4</h1><a href=#>Tickets</a>"


@pytest.fixture
def tool(monkeypatch):
    monkeypatch.syspath_prepend(ROOT / "tools")
    import six_briefs
    return six_briefs


def test_pages_with_the_same_look_are_named_and_those_with_another_layout_or_other_colours_are_not(tool, browser, tmp_path):
    pages = [*(PLAIN.format("white", f"Book {i}") for i in range(4)), OTHER, PLAIN.format("black", "Book 5")]
    for i, text in enumerate(pages):
        (tmp_path / f"{i}.html").write_text(text, encoding="utf-8")
    with load_zagrosi_module().design._site(tmp_path) as site:
        pairs = tool.compare(browser, [f"{site}/{i}.html" for i in range(6)])
    assert len(pairs) == 15
    assert {tuple(row["briefs"]) for row in pairs if row["alike"]} == {pair for pair in map(tuple, (row["briefs"] for row in pairs)) if not {"minimal", "typography"} & set(pair)}
    apart = {tuple(row["briefs"]): row for row in pairs}
    assert apart["editorial", "minimal"]["colour_distance"] <= tool.COLOUR and len(apart["editorial", "minimal"]["differ"]) > tool.CUES
    assert apart["editorial", "typography"]["colour_distance"] > tool.COLOUR and not apart["editorial", "typography"]["differ"]


def test_an_error_page_never_counts_as_a_design(tool, browser, tmp_path, capsys):
    (tmp_path / "index.html").write_text(PLAIN.format("white", "Books"), encoding="utf-8")
    with load_zagrosi_module().design._site(tmp_path) as site:
        done = tool.main([f"{site}/missing.html", *[f"{site}/index.html"] * 5, "--browser", str(browser.path)])
    report = json.loads(capsys.readouterr().out)
    assert done == 1 and "404" in report["error"] and "pairs" not in report
