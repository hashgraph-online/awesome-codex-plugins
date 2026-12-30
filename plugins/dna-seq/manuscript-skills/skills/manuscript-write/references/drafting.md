# From the claim plan to a draft

The outline comes before the prose, and the prose comes only from a locked outline (Mensh & Kording 2017, rule 9;
Whitesides 2004; DeepScientist's "lock the paper contract before heavy prose"). Changing the story means changing the
outline first, then the draft.

## The outline (`outline.yaml`)

One entry per paragraph, in order, each with the one sentence it says:

```yaml
story: S1
paragraphs:
  - section: Introduction
    says: Methylation drifts with age, and nobody knows whether function constrains it.
  - section: Results
    heading: Essential promoters drift less than random CpGs
    says: Essential promoters drift less than random CpGs in blood and cortex.
    claims: [1]          # rows of the story's matrix this paragraph carries
    figure: Figure 1
  - section: Results
    says: The shield is not an artefact of matching.
    claims: [3]          # a "needs analysis" claim: the draft marks the gap
  - section: Discussion
    says: Function constrains drift, which clocks built on random CpGs miss.
  - section: Methods
    says: Gaps are differences in standardised drift between matched sets.
figures:                 # one plan per figure or table a paragraph names
  Figure 1:
    shows: The drift gap of essential promoters against random CpGs, in blood and in cortex.
    from: [results/blood/gaps.csv, results/cortex/gaps.csv]   # results files under the repository
    script: paper/figures/draw_gaps.py                         # draws it from those files alone
    file: paper/figures/figure-1.png                           # a table's file is CSV or Markdown
```

- **Introduction** (context, the gap in named prior work, what this paper does), **Results** (one paragraph per claim
  or step, each opening with its headline; the order is the story's order of findings), **Discussion** (what it
  means, how it fits, the limits, what the reader can do), **Methods** (from the code the inventory named for each
  result). An Abstract, when wanted, is written last from the outline's sentences.
- **Each Results paragraph carries a claim** of the matrix and names its figure or table: a result without its figure
  is listed. Each claim of the matrix is carried somewhere.
- **Each figure is planned in the outline and drawn before the text.** A figure carries the story at least as much
  as the paragraph that cites it; one sentence of what it shows, the results files it comes from, the script that
  draws it from them and the file it writes. `draft.py figures` says which are drawn, and `trace` fails a draft that
  cites one that is not. Drawn, they are reviewed as printed in rounds (`figure_rounds.py start`, a fresh reviewer's
  worksheet, `check`), redrawn until no blocker or major problem is left or the last round hands the rest to the
  authors.
- **One sentence per paragraph.** If its point needs two, it is two paragraphs.

`draft.py outline FINDINGS STORIES OUTLINE --root REPO` checks it and writes `outline.lock.json`. Show the authors the
outline before drafting in interview mode: it is the cheapest place to change the paper.

## The draft

Write each paragraph from its outline sentence, which becomes its first sentence or its headline:

- **Numbers from findings only.** Each number in the Results, Discussion and Abstract is a finding's number or in a
  file a finding names. The headline number and its direction in the text; intervals, robustness variants and
  per-series numbers in a figure, a table or the supplement with a pointer (manuscript-story's "Numbers in the
  Results"). A number in the Methods that no file holds (a parameter, a version) is listed for a check by hand.
- **Gaps marked, never filled.** A claim the matrix marks "needs analysis" is written as far as the findings go, then
  marked `[Analysis needed: what to run]`, with no digits inside the bracket (so the integrity check's placeholder
  scan reads it as an unfinished fill-in). Never write the expected result.
- **Citations as the authors' notes and the inventory give them,** else `[citation needed]`: manuscript-reference-check
  finds and checks them. Never a reference from memory.
- **Plain, connected prose** under the prose-edit contract and the deslop catalogue: no packing, no stock openings.

`draft.py trace DRAFT FINDINGS --root REPO --outline OUTLINE --stories STORIES --numbers NUMBERS.json` fails an untraced
number, a "needs analysis" paragraph without its marker, an outline paragraph missing from the draft, and an outline
changed since it was locked; it writes NUMBERS.json, each number with the finding or file it came from.

## Then

The draft is the input manuscript-improve expects: its run reads it as any author's draft (the story stage's reader
panel, integrity-check's claims and placeholders, reference-check, figures, reporting-check, prose-edit, deslop,
journal-select). The gaps it leaves are the claim plan's checklist: when an analysis is run, its result becomes a
finding, the matrix row moves, and the paragraph is written again from its outline sentence.
