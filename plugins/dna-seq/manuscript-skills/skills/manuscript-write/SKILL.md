---
name: manuscript-write
description: >-
  Find the paper in a research repository's code and results when there is no draft yet: list what the repository
  holds (results tables, figures, the scripts that write them, notes), write each result as a finding with every
  number traced to its file, build two to four candidate stories (each an And-But-Therefore sentence, a title, the
  findings it strings together and those it leaves out, its claims-evidence matrix, the analyses it still needs and
  its weakest link), and choose one with the authors (interview, the default) or alone (automatic mode), recording
  why, as a claim plan; then lock an outline and draft from it, every number traced and each missing analysis
  marked as a gap. Use when someone asks what paper their results make, or to start a manuscript from code and
  results. Use manuscript-story for how an existing draft reads, manuscript-improve for a draft's full revision, and
  manuscript-journal-select for where to submit.
---

# What paper is in these results?

Every other skill of this plugin starts from a draft. This one starts from a repository whose results are mostly
there and whose paper is not. Its first job is the story: AI writing is weakest at it, and a paper that strings
every result together in the order it was produced is correct and uninteresting. So it builds several candidate
stories from the results, each with what it still needs, and chooses with the authors before anything is written.

Then it locks an outline of the chosen story, one sentence per paragraph, and drafts from it, every number traced
to a results file and every claim still waiting on an analysis marked as a gap, never filled.

Method, formats and sources: [references/stories.md](references/stories.md) (findings, stories, the choice) and
[references/drafting.md](references/drafting.md) (the outline and the draft).

## Settings

- **Mode:** interview (the default) or automatic, from the request ("decide yourself", "no questions" is
  automatic). Interview asks the authors only what the files cannot say; automatic chooses by the rubric in
  references/stories.md and writes down why.
- **Where its files go:** a folder `write/` in the paper's project (beside the manuscript when there is one, else at
  the repository's root), unless the authors name another. It holds `inventory.md` and `inventory.json`,
  `findings.yaml`, `stories.yaml`, `stories.md`, `CLAIMS.md`, `outline.yaml` with its lock, the draft
  (`draft.md`, unless the authors name the manuscript's file) and `NUMBERS.json`. A private repository's results stay where they are:
  the files name them by path, never copy them.

## 1. Inventory

From this skill's folder:

```bash
uv run --script scripts/inventory.py REPO --json write/inventory.json --md write/inventory.md
```

It lists results tables with their columns and rows, data and logs, figures, notes and drafts, the code that names
each output, and each file's last commit. It runs nothing. Read the notes, the README, any draft and the commit
subjects that changed the results: they say what each result was for. A project that keeps a running record (a
`RECORD.md`, a results index) is read first.

## 2. Findings

Write `write/findings.yaml`: one result per finding, one sentence a reader could repeat, every number with the file
it came from (references/stories.md). Read the numbers from the files, never from memory: the check fails a number
its file does not hold. Null and failed results are findings too.

## 3. Candidate stories

Write `write/stories.yaml`: two to four stories that argue different papers (a mechanism, a resource, a method; depth
or breadth; a different lead result or readers), the authors' own framing as one of them when their notes have one.
Each accounts for every finding (used, or left out with where it goes), carries its claims-evidence matrix, and lists
the analyses it still needs, each with why (the comparison, the control or baseline a referee will ask for) and what
a negative result does to it. Name each story's weakest link. Never build a story around a held-out or test result
picked after seeing it; if one is, `selected_on` says so.

```bash
uv run --script scripts/stories.py check write/findings.yaml write/stories.yaml --root REPO
uv run --script scripts/stories.py show write/findings.yaml write/stories.yaml --root REPO --md write/stories.md
```

`check` exits 1 on an untraced number, a finding no story accounts for, a claim with no evidence, a "needs analysis"
claim with no analysis listed, or an analysis that does not say what a negative result would mean. Fix and run again.

## 4. The choice

**Interview:** show `stories.md` (the table and each story), then ask the questions of references/stories.md one at a
time, in the chat, never in a blocking dialog on a cluster. The authors choose, merge two (write the merge into
`stories.yaml` and check again) or reject them all (write new candidates from their answers).
**Automatic:** score the candidates by the rubric and choose.

```bash
uv run --script scripts/stories.py choose write/findings.yaml write/stories.yaml --root REPO \
    --story S2 --by authors --why "their words" --out write/CLAIMS.md
```

## 5. The outline

Write `write/outline.yaml` from the claim plan (references/drafting.md): one sentence per paragraph, each Results
paragraph carrying its claims and its figure, every claim carried. In interview mode show it to the authors before
drafting: it is the cheapest place to change the paper.

```bash
uv run --script scripts/draft.py outline write/findings.yaml write/stories.yaml write/outline.yaml --root REPO
```

It fails a missing section, a paragraph of two points, a Results paragraph with no claim, a claim no paragraph
carries, and a figure or table a paragraph names with no plan under `figures:` (what it `shows`, the results files
it is drawn `from`); it lists Results paragraphs with no figure and the paragraphs that must carry a gap, and locks
the outline.

## 6. The figures and tables

Draw them now, before the text: the story often rests on a figure, and readers look at the figures first. For each
plan, write a script in the authors' repository (`script:`, `uv run --script` with its own dependencies) that draws
the figure from its `from` files alone, never from numbers typed in, at the venue's column width, and save the image
or the table (CSV or Markdown) under `file:`. A figure the results cannot yet draw is drawn as far as they go, its
caption ending `[Analysis needed: ...]`, never left out. Then:

```bash
uv run --script scripts/draft.py figures write/outline.yaml --root REPO
```

It exits 1 while a figure has no script or no file, and names a file older than the results it is drawn from. Where a
published paper of the field compares methods in a figure, consider that figure redrawn from its published data
with this paper's result placed on it (cited as adapted): readers see at once where the work stands.

Then review them as printed, in rounds, before the text rests on them:

```bash
uv run --script scripts/figure_rounds.py start write/outline.yaml --root REPO --into write/figure-rounds
uv run --script scripts/figure_rounds.py check write/outline.yaml --root REPO --into write/figure-rounds
```

`start` lays the planned figures and tables out on a sheet, renders and measures them with manuscript-figures'
inventory at the venue's widths (pass its options after `--`: `-- --column-mm 89 --min-pt 7`), and writes the round's
`review.yaml` and `brief.md`. A fresh reviewer, never the agent that drew them, fills the worksheet from the printed
images: a verdict per figure, each problem with its severity and a fix concrete enough to make without asking, and
from round 2 whether each earlier problem was fixed. `check` refuses an unfinished worksheet and a figure asked to
change whose file did not change, then says done (exit 0), draw again (exit 1: fix the scripts, redraw, start the next
round with a new reviewer) or stop (exit 2, after `--max-rounds`, default 3: what is left goes to the authors with the
figures). Show each figure to the authors as an image before drafting around it.

## 7. The draft

Write `write/draft.md` paragraph by paragraph from the locked outline: numbers only from the findings, the headline
number in the text and the rest in figures, tables or the supplement, a claim waiting on an analysis written as far
as the findings go and then marked `[Analysis needed: what to run]`, citations from the authors' notes or `[citation
needed]`, Methods from the code. Then:

```bash
uv run --script scripts/draft.py trace write/draft.md write/findings.yaml --root REPO \
    --outline write/outline.yaml --stories write/stories.yaml --numbers write/NUMBERS.json
```

It fails an untraced number, a missing gap marker, an outline paragraph missing from the draft, a figure or table the
draft cites that is not drawn, and an outline changed since it was locked (lock it again first). Methods numbers no file holds are listed to check by hand.

## 8. Hand over

Tell the authors, in a few lines: the chosen story's title and its And-But-Therefore sentence, how many claims are
supported, the gaps still marked (the analysis whose negative result would sink the story first), and where the
draft, `CLAIMS.md` and `stories.md` are. The other stories stay in `stories.yaml`.

Then the draft goes to manuscript-improve for the full revision (it reads it as any author's draft), or to the single
skills: manuscript-story for how it reads, manuscript-reference-check for its citations, manuscript-journal-select for
where it goes, manuscript-peer-review for the analyses referees will still ask for. A full improve run starts only
when the authors ask for it.

## Never

- A number in a finding or the draft that no file holds, or a result the repository does not show.
- A gap filled with the result the analysis is expected to give.
- A claim marked supported on a finding that does not say it.
- Running the analyses: they are listed for the authors or their own agents to run.
- A story chosen in interview mode without the authors' word.
