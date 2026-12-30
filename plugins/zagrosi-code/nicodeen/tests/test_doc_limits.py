"""Documentation stays short: every page has a word limit, and the ceilings of longer pages only go down."""
from forge_test_helpers import ROOT, limits_on_main

# Words, as `wc -w` counts them.
LIMIT = 1_000
# Pages over the limit, at their current size. A cut lowers a page's ceiling, and nothing raises one: new text replaces
# old text, or moves to the topic's own page.
CEILINGS = {
    "AGENTS.md": 1_124,
    "docs/attestations.md": 1_547,
    "docs/collaboration.md": 1_580,
    "docs/project-ledger.md": 1_395,
    "docs/review-packet.md": 1_400,
    "docs/rules.md": 1_410,
    "docs7/guardrails.mdx": 1_040,
    "docs7/update.mdx": 1_085,
    "skills/implement/references/compatibility.md": 1_805,
    "skills/implement/references/detached-protocol.md": 3_177,
    "skills/implement/references/finish-review.md": 2_583,
    "skills/nicodeen/references/hooks.md": 1_530,
    "skills/nicodeen/references/providers.md": 1_681,
}
# The changelog grows with every release, and Git ignores docs/development.
UNLIMITED = ("docs/releases.md", "docs/development/")


def page_sizes():
    pages = [ROOT / "README.md", ROOT / "AGENTS.md",
             *(path for folder in ("docs", "docs7", "skills", "agents") for path in sorted((ROOT / folder).rglob("*.md*")))]
    sizes = {path.relative_to(ROOT).as_posix(): len(path.read_text(encoding="utf-8").split()) for path in pages}
    return {page: words for page, words in sizes.items() if not page.startswith(UNLIMITED)}


def test_every_page_keeps_to_its_word_limit():
    sizes = page_sizes()
    assert len(sizes) > 50 and CEILINGS.keys() <= sizes.keys(), sorted(CEILINGS.keys() - sizes.keys())
    problems = []
    for page, words in sizes.items():
        limit = CEILINGS.get(page, LIMIT)
        if words > limit:
            advice = "replace or cut text"
        elif limit > LIMIT >= words:
            advice = "remove its ceiling"
        elif limit > max(words, LIMIT):
            advice = f"lower its ceiling to {words:,}"
        else:
            continue
        problems.append(f"{page} has {words:,} words and a limit of {limit:,}: {advice}.")
    assert not problems, "\n".join(problems)


def test_ceilings_only_go_down():
    """Compared with the commit this branch left main at, no ceiling rises and no page gains one."""
    before = limits_on_main("tests/test_doc_limits.py")
    ceilings, limit = before["CEILINGS"], before["LIMIT"]
    raised = [f"{page}: {ceilings.get(page, limit):,} to {words:,} words" for page, words in CEILINGS.items()
              if words > ceilings.get(page, limit)]
    assert LIMIT <= limit and not raised, "A ceiling may only go down:\n" + "\n".join(raised)
