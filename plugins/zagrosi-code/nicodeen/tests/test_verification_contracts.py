from __future__ import annotations

import random
import re
from pathlib import Path

import pytest
from forge_test_helpers import SCRIPT
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan


@pytest.fixture(scope="module")
def modules():
    return load_runtime(SCRIPT)


INSPECTION = (
    "REQ-001\nverification_mode: inspection\n"
    "Inspection: render docs/guide.md and check heading order and wrapping.\n"
    "Expected: one readable heading and no clipped lines.\n"
    "test_rationale: documentation-only wording; runtime behavior is unchanged.\n"
)


def replace_verification(planning: Path, verification: str) -> None:
    path = planning / "sections" / f"{SECTION}.md"
    before, after = path.read_text().split("## Tests first\n", 1)
    after = after.split("\n## Implementation contract", 1)[1]
    path.write_text(before + "## Tests first\n" + verification + "\n## Implementation contract" + after)


@pytest.mark.parametrize("text", [
    "REQ-001: `TestTrimEdges` expects edge whitespace removed. Run `go test ./labels`.",
    "REQ-001: `trims_label_edges` expects edge whitespace removed. Run `cargo test trims_label_edges`.",
    "REQ-001\nCase: label whitespace\nExpected: trimmed edges with internal whitespace preserved.\nCommand: ./scripts/check-labels\n",
    "REQ-001\nBehavior: trim label edges\nExpected: internal whitespace preserved.\nRun `dotnet test Labels.Tests`.\n",
])
def test_language_neutral_regression_contract_passes_compact_and_readiness(modules, tmp_path, text):
    planning = make_plan(tmp_path / "planning", "deep")
    replace_verification(planning, text)
    assert modules.evidence_text.has_verification(text)
    assert not modules.artifacts.compact_plan_findings(planning)
    findings, _ = modules.scoring.implementation_readiness_analysis(planning, 12)
    assert not findings


@pytest.mark.parametrize("text", [
    "TestTrimEdges", "Run `go test ./labels`.", "Case: label whitespace\nExpected: trim edges.",
    "verification_mode: inspection\nInspection: view the page.",
    INSPECTION.replace("Expected: one readable heading and no clipped lines.\n", ""),
    INSPECTION.replace("documentation-only wording; runtime behavior is unchanged.", "behavior change requires no tests"),
    "```text\n" + INSPECTION + "```\n",
])
def test_incomplete_verification_cannot_admit_compact_plan(modules, tmp_path, text):
    planning = make_plan(tmp_path / "planning")
    replace_verification(planning, text)
    assert not modules.evidence_text.has_verification(text)
    assert "compact-plan-no-tests" in {finding.code for finding in modules.artifacts.compact_plan_findings(planning)}
    findings, _ = modules.scoring.implementation_readiness_analysis(planning, 12)
    assert "missing-verification" in {finding.code for finding in findings}


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_recorded_inspection_passes_readiness_and_tdd_at_every_depth(modules, tmp_path, depth):
    planning = make_plan(tmp_path / "planning", depth)
    replace_verification(planning, INSPECTION)
    (planning / "spec.md").write_text("REQ-001: Clarify the guide heading without changing the documented behavior.\n")
    section = planning / "sections" / f"{SECTION}.md"
    text = section.read_text().replace("src/labels.py\ntests/test_labels.py", "docs/guide.md")
    before, after = text.split("## Implementation contract\n", 1)
    after = after.split("\n## Evidence", 1)[1]
    section.write_text(before + "## Implementation contract\nClarify the guide heading; preserve its meaning and anchor.\n\n## Evidence" + after)
    assert modules.evidence_text.has_verification(INSPECTION)
    findings, readiness = modules.scoring.implementation_readiness_analysis(planning, 12)
    assert not findings
    assert readiness["sections"][0]["files"] == ["docs/guide.md"]
    findings, extras = modules.validation.plan_analysis(planning)
    payload = modules.quality.quality_payload("plan", findings, extras, strict=True)
    assert payload["success"], payload



@pytest.mark.parametrize("plan,expected", [(None, "write the canonical implementation plan"), (Path("section.md"), "review plan and record the verdict")])
def test_next_action_does_not_require_a_duplicate_file(modules, plan, expected):
    action = modules.artifacts.next_plan_action({"plan": plan, "review": None, "section_index": Path("index.md")}, {"state": "complete"}, {})
    assert action == expected


def test_display_names_expand_without_changing_exact_owned_test_metadata(modules):
    text = "`TestTrimEdges`, `trims_edges`, `test_trim_edges`, `go test ./labels`."
    assert {"TestTrimEdges", "trims_edges", "test_trim_edges"}.issubset(modules.recognize_tests.test_names(text))
    assert modules.recognize_tests.section_owned_test_names(text) == ["test_trim_edges"]


REGRESSION = "REQ-001\nCase: trim label edges\nExpected: internal spaces remain.\nCommand: ./scripts/check-labels\n"


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("verification", [
    REGRESSION.replace("Case:", "Test case:"),
    REGRESSION.replace("Case:", "**Case:**").replace("Expected:", "**Expected:**").replace("Command:", "**Command:**"),
    REGRESSION.replace("Case:", "- **Case**:").replace("Expected:", "- **Expected**:").replace("Command:", "- **Command**:"),
    INSPECTION.replace("verification_mode:", "**verification_mode:**").replace("Inspection:", "**Inspection:**")
    .replace("Expected:", "**Expected:**").replace("test_rationale:", "**test_rationale:**"),
    "REQ-001: `test_trim_edges` removes edge whitespace. Run `PYTHONPATH=src pytest -q`.",
    "REQ-001: `test_trim_edges` removes edge whitespace. Run `./gradlew test`.",
])
def test_equivalent_labels_share_all_verification_gates(modules, tmp_path, capsys, depth, verification):
    planning = make_plan(tmp_path / "planning", depth)
    replace_verification(planning, verification)
    assert modules.evidence_text.has_verification(verification)
    assert not modules.artifacts.compact_plan_findings(planning)
    assert not modules.scoring.implementation_readiness_analysis(planning, 12)[0]
    assert not modules.validation.plan_analysis(planning)[0]
    findings, trace = modules.traceability.traceability_analysis(planning)
    assert not findings
    assert trace["coverage"]["REQ-001"]["section_tests"] == [f"{SECTION}.md"]
    assert modules.entrypoint.main(["implementation-packet", "--planning-dir", str(planning), "--section", SECTION]) == 0
    capsys.readouterr()


@pytest.mark.parametrize("verification", [
    "<!--\nREQ-001: `test_trim_edges`. Run `pytest -q`.\n-->",
    "<!--\n" + REGRESSION + "\n-->",
    "<!--\n" + INSPECTION + "\n-->",
    "<!--\n" + REGRESSION,
    "```markdown\n" + REGRESSION + "```",
    "```text\nREQ-001: `test_trim_edges`. Run `pytest -q`.\n```",
    "```python\ndef test_trim_edges():\n    assert trim(' a ') == 'a'\nRun `pytest -q`.\n",
    "REQ-001: `test_trim_edges`. This project uses pytest, but no command is selected.",
    "REQ-001: `business_logic`. Run `pytest -q`.",
    "REQ-001: `tests/test_labels.py`. Run `pytest -q`.",
    "REQ-001\ntest_command: pytest -q\n",
    REGRESSION + "Command: pending\n",
    REGRESSION + "test_command: ./scripts/different-check\n",
    INSPECTION + "verification_mode: automated\n",
    INSPECTION + "Expected: pending\n",
])
def test_hidden_incomplete_or_conflicting_evidence_is_not_verification(modules, tmp_path, verification):
    planning = make_plan(tmp_path / "planning")
    replace_verification(planning, verification)
    assert not modules.evidence_text.has_verification(verification)
    assert "compact-plan-no-tests" in {finding.code for finding in modules.artifacts.compact_plan_findings(planning)}
    assert "missing-verification" in {finding.code for finding in modules.scoring.implementation_readiness_analysis(planning, 12)[0]}
    findings, trace = modules.traceability.traceability_analysis(planning)
    assert "traceability-gap" in {finding.code for finding in findings}
    assert trace["coverage"]["REQ-001"]["section_tests"] == []


@pytest.mark.parametrize("verification", [
    "REQ-001: `test_trim_edges` preserves inner spaces. Run `pytest -q`.\n<!-- obsolete `test_other`: run jest -->",
    "<!--\n```python\n-->\n" + REGRESSION,
    "REQ-001: `test_html_comment` returns literal `<!--`. Run `pytest -q`.",
    "REQ-001\n```python\ndef test_trim_edges():\n    assert trim(' a ') == 'a'\n```\nRun `pytest -q`.",
    "REQ-001: `test_trim_edges` removes edges.\n```bash\npytest -q\n```",
    "REQ-001: Write red Vitest cases: `valid_callback_creates_session`. Run `npm test`.",
    "REQ-001: Write red `unauthenticated_user_cannot_update`. Run `npm test`.",
    REGRESSION + "test_command: ./scripts/check-labels\n",
])
def test_visible_and_executable_contracts_remain_valid(modules, verification):
    assert modules.evidence_text.has_verification(verification)


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("verification", ["REQ-001\n## Tests first\npytest is installed.\n", "<!--\n" + REGRESSION + "-->\n"])
def test_physical_traceability_requires_real_section_or_tdd_verification(modules, tmp_path, depth, verification):
    planning = make_plan(tmp_path / "planning", depth)
    (planning / "codex-plan.md").write_text("REQ-001: trim label edges.\n")
    (planning / "codex-plan-tdd.md").write_text(verification)
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text("REQ-001: trim label edges.\n" + verification)
    findings, trace = modules.traceability.traceability_analysis(planning)
    assert "traceability-gap" in {finding.code for finding in findings}
    assert not trace["coverage"]["REQ-001"]["covered"]


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_packet_cannot_use_a_tests_heading_as_verification(tmp_path, capsys, depth):
    from runtime_support import load_runtime
    runtime = load_runtime(Path(__file__).resolve().parents[1] / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "planning", depth)
    (planning / "codex-plan.md").write_text("REQ-001: trim label edges.\n")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text("REQ-001: trim label edges.\n## Tests first\npytest is installed.\n")
    assert runtime.entrypoint.main(["implementation-packet", "--planning-dir", str(planning), "--section", SECTION]) == 1
    assert '"tdd"' in capsys.readouterr().out
    assert not (planning / ".forge/packets").exists()


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("separator", ["", "\n", "\n### Empty labels\n\n"])
def test_multiple_complete_cases_remain_valid(modules, tmp_path, depth, separator):
    verification = REGRESSION + separator + "Case: empty label\nExpected: empty string.\nCommand: ./scripts/check-empty\n"
    planning = make_plan(tmp_path / "planning", depth)
    replace_verification(planning, verification)
    assert modules.evidence_text.has_verification(verification)
    assert not modules.artifacts.compact_plan_findings(planning)
    assert not modules.scoring.implementation_readiness_analysis(planning, 12)[0]
    assert not modules.traceability.traceability_analysis(planning)[0]


@pytest.mark.parametrize("suffix", [
    "Case: empty label\nCommand: ./scripts/check-empty\n",
    "Case: empty label\nExpected: empty string.\n",
    "Case: empty label\nExpected: empty string.\nCommand: ./scripts/check-empty\nExpected: pending\n",
])
def test_complete_case_does_not_hide_an_incomplete_or_conflicting_case(modules, suffix):
    assert not modules.evidence_text.has_verification(REGRESSION + "\n### Empty labels\n" + suffix)


def test_multiple_cases_can_share_a_command(modules):
    assert modules.evidence_text.has_verification(
        "Command: ./scripts/check-labels\nCase: trim edges\nExpected: interior spaces remain.\n"
        "Case: empty labels\nExpected: empty string.\n"
    )


@pytest.mark.parametrize("prefix", ["\\`", "\\\\\\`", "`literal\\`"])
def test_literal_or_closed_backtick_cannot_hide_a_comment_opener(modules, prefix):
    verification = prefix + "<!--\nCase: hidden\nExpected: hidden result\nCommand: ./hidden-test\n` -->\n"
    assert "Case: hidden" not in modules.markdown_layout.visible_markdown(verification)
    assert not modules.evidence_text.has_verification(verification)


@pytest.mark.parametrize("slashes", [1, 2, 3, 4])
def test_opening_backtick_respects_prose_escape_parity(modules, slashes):
    source = "\\" * slashes + "`<!-- literal -->`"
    visible = modules.markdown_layout.visible_markdown(source)
    assert ("<!-- literal -->" in visible) is (slashes % 2 == 0)


@pytest.mark.parametrize("span", [
    "```x```", "```make check``` runs the suite.", "   ``` `x` ``` and more", "```js `x`", "```` a```b",
])
def test_one_line_code_span_is_not_a_fence(modules, span):
    markdown = modules.markdown
    text = f"## Checks\n{span}\n<!-- hidden -->\n## Regression\n{REGRESSION}"
    assert modules.markdown_layout.markdown_fence_opening(span) is None
    assert "hidden" not in modules.markdown_layout.visible_markdown(text)
    assert [title for title, _ in markdown.markdown_h2_sections(text)] == ["Checks", "Regression"]
    assert markdown.split_markdown_fences_with_closure(text) == ([], text.splitlines())
    assert modules.evidence_text.has_verification(text)
    assert modules.evidence_text.passing_review(f"{span}\nVerdict: pass\nReviewed: the diff and its callers.\n")


def test_code_span_closing_where_a_line_starts_keeps_later_comments_hidden(modules):
    evidence, visible = modules.evidence_text, modules.markdown_layout.visible_markdown
    text = "Ran ```check\n```ok <!-- hidden ```\nVerdict: pass\nReviewed: the diff.\n" + REGRESSION + "-->\n"
    assert "Verdict: pass" not in visible(text)
    assert not evidence.passing_review(visible(text))
    assert not evidence.has_verification(text)
    assert modules.context_links.local_links("Ran ```check\n```ok``` [x](x.md) ```\n") == []


@pytest.mark.parametrize("line,opening", [
    ("```Python title", ("`", 3, "python")),
    ("  ````", ("`", 4, "")),
    ("```x~~~", ("`", 3, "x~~~")),
    ("~~~ `x` ~~~", ("~", 3, "`x`")),
])
def test_fence_openings_keep_valid_info_strings(modules, line, opening):
    assert modules.markdown_layout.markdown_fence_opening(line) == opening


@pytest.mark.parametrize(("line", "heading"), [
    ("# Title", (1, "Title")), ("   ### Rules", (3, "Rules")), ("##\tStatus  ", (2, "Status")),
    ("## Status\r\n", (2, "Status")), ("###### Six", (6, "Six")), ("##", (2, "")), ("### ###", (3, "")),
    ("## Status ##", (2, "Status")), ("## Status \t#\t", (2, "Status")), ("# Adopt C#", (1, "Adopt C#")),
    ("# Adopt \\#", (1, "Adopt \\#")), ("## a ## b", (2, "a ## b")),
    ("    ## Status", None), ("\t## Status", None), ("####### Seven", None), ("#hashtag", None),
    ("#5 bolt", None), ("", None), ("Text # not a heading", None),
])
def test_atx_headings_read_as_commonmark_does(modules, line, heading):
    assert modules.markdown_layout.atx_heading(line) == heading


def test_code_spans_that_close_on_their_own_line_never_scan_past_it(modules, monkeypatch):
    # Many spans on one long line stay linear: only a span that closes on a later line looks for fences between.
    layout, searched = modules.markdown_layout, []
    line_break = layout.LINE_BREAK
    text = " ".join(["`x`"] * 2000) + "\n`open\nclose` <!-- hidden -->\n"
    fenced = "x ```a\n```\n<!-- kept --> [x](x.md)\n```\n"  # a closing run that starts a line can open a fence
    assert "<!-- kept -->" in layout.visible_markdown(fenced) and modules.context_links.local_links(fenced) == []
    expected = layout.visible_markdown(text)
    assert "hidden" not in expected and expected.startswith("`x` `x`")

    class Spy:
        def search(self, text, position):
            searched.append(position)
            return line_break.search(text, position)

    monkeypatch.setattr(layout, "LINE_BREAK", Spy())
    assert layout.visible_markdown(text) == expected
    assert len(searched) == 1, len(searched)


def test_code_spans_end_where_reading_each_later_line_of_their_paragraph_ends_them(modules, monkeypatch):
    # Generated texts read the same when each span checks every later line through its closing run, so the shortcut
    # for a span that closes on its own line changes nothing.
    layout, links = modules.markdown_layout, modules.context_links

    def line_by_line(text, run, position, next_line, containers=()):
        close = re.compile(rf"(?<!`){run}(?!`)").search(text, position)
        if close is None:
            return None
        rows, start = [], 0
        for row in text.splitlines(keepends=True):
            if next_line <= start <= close.start():
                rows.append(row.rstrip("\r\n").expandtabs(4))
            start += len(row)
        return None if any(layout._ends_span(row, containers) for row in rows) else close.end()

    pieces = ["`", "``", "```", "x", " ", "\n", "\n\n", "# h\n", "~~~\n", "<!--", "-->", "[x](x.md)", "- ", "    ", "> ",
              "* * *\n", "---\n", "=\n", ">", "\n>", "\n  ", "\n     # h", "\t", "\r"]
    generator = random.Random(118)
    texts = ["".join(generator.choices(pieces, k=generator.randint(1, 24))) for _ in range(5000)]
    expected = [(layout.visible_markdown(text), links.local_links(text)) for text in texts]
    monkeypatch.setattr(layout, "code_span_end", line_by_line)
    assert [(layout.visible_markdown(text), links.local_links(text)) for text in texts] == expected


@pytest.mark.parametrize("marker", ["", ">", "1. "])
def test_code_spans_that_never_close_do_not_read_the_rest_for_each(modules, monkeypatch, marker):
    # Anyone may write runs of 60 lengths, each inside other containers, that all close only behind a long paragraph.
    layout, asked = modules.markdown_layout, []
    ends_span = layout._ends_span
    monkeypatch.setattr(layout, "_ends_span", lambda *line: asked.append(line) or ends_span(*line))
    runs = ["`" * length for length in range(1, 61)]
    text = "".join(f"{marker * depth} a{run}\n" for depth, run in enumerate(runs)) + "a\n" * 2000 + "\n" + " ".join(runs)
    assert "hidden" not in layout.visible_markdown(f"{text}\n<!-- hidden -->")
    assert len(asked) < 10_000


@pytest.mark.parametrize("text", [
    "-   Example:\n\n    ~~~\n\n    <!-- code -->\n    ~~~\n\n    <!-- note -->\n",
    "- ~~~\n  <!-- code -->\n  ~~~\n  <!-- note -->\n",
    "   - ~~~\n     <!-- code -->\n     ~~~\n<!-- note -->\n",
    "- Nested:\n  - ~~~\n    <!-- code -->\n    ~~~\n<!-- note -->\n",
    "-   Example:\n\n    ~~~\n    <!-- code -->\n<!-- note -->\n",
    "-   Example:\n\n    ~~~\n    x\nText <!-- note -->\n\n    <!-- code -->\n",
    "-   Text\n        - ~~~\n          <!-- note -->\n\n~~~\n<!-- code -->\n~~~\n",
    "- ~~~\n  <!-- code -->\n\t ~~~\n  <!-- note -->\n",
    "- Nested:\n  - Item:\n\n        <!-- code -->\n\n    <!-- note -->\n",
], ids=["closes-at-the-item-content", "on-the-marker-line", "marker-three-columns-in", "nested-marker-line",
        "ended-by-the-item", "item-ends-with-it", "marker-four-columns-in-continues-the-text",
        "tab-indented-closing-fence", "indented-code-in-a-nested-item"])
def test_fences_in_list_items_open_and_close_at_the_item_content(modules, text):
    # A line less indented than the item ends the item and the fence in it, so indented code after it starts from
    # the page margin again.
    visible = modules.markdown_layout.visible_markdown(text)
    assert "<!-- code -->" in visible and "note" not in visible, visible


def test_a_list_item_closes_its_earlier_siblings(modules, monkeypatch):
    # The open items stay as many as the list is deep, however long it runs, so each line reads in the same time.
    layout, sizes = modules.markdown_layout, []
    continued = layout._continued

    def spy(expanded, containers):
        sizes.append(len(containers))
        return continued(expanded, containers)

    monkeypatch.setattr(layout, "_continued", spy)
    text = "- a\n  - b\n" * 1000 + "- c\n\n  ~~~\n  <!-- code -->\n  ~~~\n"
    assert "<!-- code -->" in layout.visible_markdown(text)
    assert len(sizes) > 2000 and max(sizes) <= 2, max(sizes)


@pytest.mark.parametrize("text", [
    "Press ` to start.\n\nSee <!-- R-OLD-001 --> and use `x`.\n",
    "Press ` to start.\n### Notes\nSee <!-- R-OLD-001 --> and use `x`.\n",
], ids=["blank-line", "heading"])
def test_a_code_span_never_closes_past_its_paragraph(modules, text):
    # A stray backtick stays text when its paragraph ends first, so the comment after it still hides what it holds.
    visible = modules.markdown_layout.visible_markdown(text)
    assert "R-OLD-001" not in visible and visible.endswith("`x`.\n"), visible


@pytest.mark.parametrize("text", [
    "> ~~~\n> <!-- code -->\n> ~~~\n<!-- note -->\n",
    "> > ~~~\n> > <!-- code -->\n> > ~~~\n<!-- note -->\n",
    "> ~~~\n>\n> <!-- code -->\n> ~~~\n<!-- note -->\n",
    "> ~~~\n> > ~~~\n> <!-- code -->\n> ~~~\n<!-- note -->\n",
    "> - ~~~\n>   <!-- code -->\n>   ~~~\n> <!-- note -->\n",
    "> ~~~\n> <!-- code -->\nText <!-- note -->\n",
], ids=["quoted", "nested-quotes", "quoted-blank-line", "deeper-quote-inside", "list-item-in-a-quote",
        "ended-by-the-quote"])
def test_fences_in_block_quotes_open_and_close_inside_the_quote(modules, text):
    visible = modules.markdown_layout.visible_markdown(text)
    assert "<!-- code -->" in visible and "note" not in visible, visible


# How a container's first line, the lines that continue it and a blank line in it start.
CONTAINERS = {
    "list-item": ("- ", "  ", ""),
    "block-quote": ("> ", "> ", ">"),
    "quote-in-a-list-item": ("- > ", "  > ", "  >"),
    "list-item-in-a-quote": ("> - ", ">   ", ">"),
    "nested-quotes": ("> > ", "> > ", "> >"),
}
# Each block as lines that open the container, continue it, are blank in it or sit outside it.
BLOCKS = {
    "backtick-fence": [("open", "```"), ("in", "<!-- code -->"), ("in", "```"), ("in", "<!-- note -->")],
    "tilde-fence": [("open", "~~~"), ("in", "<!-- code -->"), ("in", "~~~"), ("in", "<!-- note -->")],
    "fence-with-a-blank-line": [("open", "~~~"), ("blank", ""), ("in", "<!-- code -->"), ("in", "~~~"),
                                ("in", "<!-- note -->")],
    "fence-ended-by-a-line-outside": [("open", "~~~"), ("in", "<!-- code -->"), ("out", "<!-- note -->")],
    "indented-code": [("open", "Example:"), ("blank", ""), ("in", "    <!-- code -->"), ("blank", ""),
                      ("in", "<!-- note -->")],
    "indented-code-opening-the-container": [("open", "    <!-- code -->"), ("in", "<!-- note -->")],
    "indented-code-opening-the-container-after-text": [("out", "Text"), ("open", "    <!-- code -->"),
                                                       ("in", "<!-- note -->")],
    "indented-code-ended-by-a-line-outside": [("open", "Example:"), ("blank", ""), ("in", "    <!-- code -->"),
                                              ("out", "<!-- note -->")],
    "code-span": [("open", "`<!-- code -->` and <!-- note -->")],
    "lazy-paragraph": [("open", "Text `<!-- code -->`"), ("out", "continues lazily"), ("in", "    <!-- note -->")],
    # A thematic break or a heading ends the paragraph above it and opens no list, so indented code may follow.
    "code-after-a-thematic-break": [("open", "Text"), ("in", "* * *"), ("in", "    <!-- code -->"), ("blank", ""),
                                    ("in", "<!-- note -->")],
    "code-after-spaced-dashes": [("open", "Text"), ("in", "- - -"), ("in", "    <!-- code -->"), ("blank", ""),
                                 ("in", "<!-- note -->")],
    "code-after-underscores": [("open", "Text"), ("in", "___"), ("in", "    <!-- code -->"), ("blank", ""),
                               ("in", "<!-- note -->")],
    "code-after-a-setext-heading": [("open", "Title"), ("in", "---"), ("in", "    <!-- code -->"), ("blank", ""),
                                    ("in", "<!-- note -->")],
    "code-after-an-atx-heading": [("open", "## Notes"), ("in", "    <!-- code -->"), ("blank", ""),
                                  ("in", "<!-- note -->")],
    "break-ending-a-lazy-paragraph": [("open", "Text"), ("out", "* * *"), ("out", "    <!-- code -->"),
                                      ("out", "<!-- note -->")],
    "dashes-ending-a-lazy-paragraph": [("open", "Text"), ("out", "---"), ("out", "    <!-- code -->"),
                                       ("out", "<!-- note -->")],
    # A code span ends with its paragraph at a thematic break or an underline, but runs on through lazy text.
    "code-span-ended-by-a-break": [("open", "Text `<!-- note -->"), ("in", "* * *"), ("in", "`<!-- code -->`")],
    "code-span-ended-by-an-underline": [("open", "Text `<!-- note -->"), ("in", "==="), ("in", "`<!-- code -->`")],
    "lazy-equals-continue-a-code-span": [("open", "Text `<!-- code -->"), ("out", "==="), ("out", "x`")],
}


@pytest.mark.parametrize("block", BLOCKS)
@pytest.mark.parametrize("container", CONTAINERS)
def test_every_block_reads_the_same_inside_every_container(modules, container, block):
    # Each line is read inside its containers first, so code there keeps a comment opener as text, a blank line in a
    # container stays in it, a line outside ends a fence or code with the container, and a paragraph runs on lazily.
    opener, inside, blank = CONTAINERS[container]
    starts = {"open": opener, "in": inside, "blank": blank, "out": ""}
    text = "".join(f"{starts[where]}{line}\n" for where, line in BLOCKS[block])
    visible, unclosed = modules.markdown_layout.visible_markdown(text), modules.markdown_layout.markdown_visible_lines(text)[1]
    assert "<!-- code -->" in visible and "note" not in visible and unclosed == [], (text, visible, unclosed)


def test_a_lone_dash_underlines_only_the_text_above_it(modules):
    # With no text above it, a lone `-` opens an empty list item, so the comment two columns into it is no code.
    visible = modules.markdown_layout.visible_markdown("-\n    <!-- note -->\nText\n-\n    <!-- code -->\n")
    assert "<!-- code -->" in visible and "note" not in visible, visible


def test_markdown_readers_take_headings_indented_up_to_three_spaces(modules, tmp_path):
    markdown = modules.markdown
    text = f"  ## Checks\nRun the suite.\n\n   ## Regression\n{REGRESSION}"
    assert [title for title, _ in markdown.markdown_h2_sections(text)] == ["Checks", "Regression"]
    assert markdown.markdown_headings(" # Plan\n#hashtag\n## Goal ##\n    # Code\n") == ["Plan", "Goal"]
    assert markdown.largest_part("Intro.\n\n  ## One\nword\n\n  ## Two\nmany more words here\n") == ("`## Two`", 5)
    assert modules.evidence_text.passing_review("Verdict: pass\n#42 fixed in the retry path.\n", allow_legacy=True)
    assert not modules.evidence_text.passing_review("  ## Review\n\nVerdict: pass\n", allow_legacy=True)  # headings are no body
    contract = "  ## Retry contract\nKeep retries idempotent.\n## Next\nOther.\n"
    assert modules.context_links.heading_contract(contract, "retry-contract") == (0, 2)
    spec = tmp_path / "codex-spec.md"
    spec.write_text("REQ-001: trim label edges.\n\n  ## Spec deltas\n\n- REQ-001 changed: trim once.\n")
    assert modules.planning_contract.spec_delta_requirements(tmp_path) == {"REQ-001"}
    plan = ("## Contract\n\n   ### REQ-001\nSource: codex-spec.md#L1\nBehavior: trims label edges.\n"
            "Expected: trimmed labels.\nCommand: `pytest -q tests/test_labels.py`\n")
    assert modules.planning_contract.analyze_contract(spec, plan, tmp_path)["source_spans"] == {"REQ-001": (1, 1)}


def test_state_first_notes_and_drafts_read_indented_headings(modules, tmp_path):
    state_first = modules.state_first
    brief = tmp_path / "brief.md"
    brief.write_text(" # Trim labels\n\nREQ-001: trim label edges.\n")
    assert state_first.draft(brief).startswith("# Plan: Trim labels\n")
    state_first.append_note(tmp_path, "build", "verified", "Ran the suite.\n  ## Inner\n# Top\n### Deep\n####### Seven")
    notes = tmp_path / state_first.NOTES
    assert "Ran the suite.\n  ### Inner\n### Top\n### Deep\n####### Seven\n" in notes.read_text()
    notes.write_text(notes.read_text() + "\n  ## 2026-12-04 | user | asked | host\n\nKeep edges.\n")
    first, last = state_first.latest_notes(tmp_path)
    assert "### Inner" in first["text"]
    assert last == {"heading": "2026-12-04 | user | asked | host", "text": "Keep edges."}


def test_state_first_notes_keep_the_line_right_under_their_heading(modules, tmp_path):
    state_first = modules.state_first
    (tmp_path / state_first.NOTES).write_text(f"{state_first.NOTES_HEADER}\n## Hand note\nKeep edges.\nTrim both.\n")
    assert state_first.latest_notes(tmp_path) == [{"heading": "Hand note", "text": "Keep edges.\nTrim both."}]


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("hidden_artifact", ["spec.md", "codex-plan.md"])
def test_hidden_requirement_cannot_disagree_between_traceability_and_packet(tmp_path, capsys, depth, hidden_artifact):
    from runtime_support import load_runtime
    runtime = load_runtime(Path(__file__).resolve().parents[1] / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "planning", depth)
    (planning / "codex-plan.md").write_text("REQ-001: trim label edges.\n")
    (planning / "codex-plan-tdd.md").write_text(REGRESSION)
    (planning / hidden_artifact).write_text("<!-- REQ-001: hidden requirement -->\n")
    findings, trace = runtime.traceability.traceability_analysis(planning)
    assert findings
    assert not trace["coverage"].get("REQ-001", {}).get("covered", False)
    assert runtime.entrypoint.main(["implementation-packet", "--planning-dir", str(planning), "--section", SECTION]) == 1
    assert '"coverage_gaps"' in capsys.readouterr().out


@pytest.mark.parametrize("command", [
    "PYTHONPATH=src pytest -q",
    'PYTHONPATH="src packages" LABEL="a=b" pytest -q',
    "env PYTHONPATH=src pytest -q",
    "./gradlew test",
    "/usr/local/bin/pytest -q",
    '"/path with spaces/python3.12" -B -m unittest discover -s tests',
    "PYTHONPATH=src /venv/bin/python -X dev -m pytest -q",
    "./tools/uv run pytest -q",
    "uv run --with pytest python -m pytest",
    "uv run --with=pytest python -m pytest",
    "uv run --with 'pytest>=8' --with=hypothesis python -m pytest -q",
    "poetry run pytest -q",
    "npx vitest run",
    "./node_modules/.bin/vitest run",
])
def test_shell_command_prefixes_preserve_regression_contracts(modules, command):
    assert modules.evidence_text.has_verification(f"`test_trim_edges` removes edge whitespace. Run `{command}`.")


@pytest.mark.parametrize("command", [
    "PYTHONPATH=src",
    'PYTHONPATH="src pytest -q',
    "PYTHONPATH = src pytest -q",
    "echo PYTHONPATH=src pytest -q",
    "./gradlew build",
    "env PYTHONPATH=src",
    "python -c 'print(\"pytest\")'",
    "python scripts/check.py -m pytest",
    "python -m ./pytest",
    "python -m env pytest",
    "uv run --with",
    "uv run --with= python -m pytest",
    "uv run --with --help python -m pytest",
    "uv run --with pytest python -m pip",
    "This project uses pytest",
])
def test_command_prefix_support_does_not_accept_non_test_commands(modules, command):
    assert not modules.evidence_text.has_verification(f"`test_trim_edges` removes edge whitespace. Run `{command}`.")


def test_prefixed_commands_in_hidden_evidence_do_not_count(modules):
    assert not modules.evidence_text.has_verification("<!-- `test_trim_edges` removes edges. Run `PYTHONPATH=src pytest -q`. -->")
