# The story contract: what a story edit may change, what it must propose, and what it never does

The story of a paper is what its reader comes away with: why the work matters, what it lets them do, the
one idea and the one number they keep. A story edit changes how the paper tells that, never what it
found, what it claims, or which story the authors chose to tell.

## The story entry

The direction is recorded in the shared [manuscript record](../../manuscript-integrity-check/references/manuscript-record.md)
under `story`. manuscript-story owns the entry; the authors confirm it.

```yaml
story:                                  # set by manuscript-story from the authors' words; the authors confirm it
  direction: "Privacy: people can read their own genome without uploading it"   # the lead theme, as the authors put it
  themes: [privacy, openness, speed]    # every theme the paper carries, lead first, in the order the authors want
  readers:                              # who the paper is for and what each wants from it
    - "bioinformaticians who might run or extend the tool: what it does, what it outputs, how to add to it"
    - "biologists curious about their own genome: what they would see, what it cannot tell them"
  remember: "A whole genome annotated on your own computer in about half a minute, against modules anyone can publish."
  argues_against: "consumer reports that ask for the genome and do not show how a result was reached"   # optional
  example: "the report for one author's published genome"   # the real output the paper shows; optional
  origin: "the first version was built for longevity research; its modules are the defaults"   # where the work came from, and so why a theme is there; optional
  confirmed: 2026-10-19                 # when the authors confirmed it; without it the entry is a draft
```

Until `confirmed` is set, edits that keep the direction apply against the direction the text has now, and a draft
entry never licenses a direction change.

## Two kinds of story edit

### Edits that keep the direction

These change how the paper tells its story, within the recorded direction:

- A stake or hook in the first sentences of the Abstract or the Introduction that serves the recorded lead
  theme, built from facts the paper already has. A hook built on a fact from outside the paper (a source that
  `manuscript-reference-check` verified) adds a fact, so it is a proposal under `conservative`. A fact brought
  forward from a later section brings its claim, a rounded figure at most and a pointer; the measured counts and
  the setup of a comparison stay where they were measured
  ([section roles](../../manuscript-integrity-check/references/section-roles.md#rounded-figures-and-pointers)).
- A headline sentence, in plain words, before a result's numbers, in that result's paragraph: it names no
  number, citation or term the paragraph does not have and claims no more than the paragraph does, so the
  claim check passes it; one number the reader keeps.
- Connected sentences: each follows from the last by cause, contrast or time.
- Connected paragraphs: a paragraph that brings in a new domain, example or audience says why in its first
  sentence, with a reason the paper already states elsewhere, brought forward as a claim and a pointer (its
  counts stay where they are measured); a "such" or "this" names what it refers to. A reason the paper does not state is a question for the authors, never an edit.
- A worked example of real output in the text (a report row), built from the authors' own files or runs,
  replacing an abstract description of the same thing. It adds numbers the text did not have, so it is a
  proposal under `conservative` and applied under `apply`. A new or moved figure, such as one of what a user
  sees, is a proposal for the authors, since which figures the paper has is their decision
  ([manuscript-figures](../../manuscript-figures/SKILL.md)).
- Caveats moved within their section to where they cost the reader least (below), and defensive detail
  moved, whole, to the supplement or the response letter.
- Intervals, robustness variants and per-series numbers moved from a Results paragraph to the supplement, the
  sentence keeping its headline number and a pointer, and a paragraph of several claims split ("Numbers in the
  Results", below).
- Repetition cut: the same disclaimer, the same pointer to a companion paper, said once in each section (a
  caveat repeated in another section stays there, and always in the Abstract and Introduction).
- An ending on what the reader can do, or on the open question the paper raises, with the main limit in
  Limitations.
- A lineage or positioning sentence from the comparisons ([comparisons.md](comparisons.md)).

| `edits` setting | Edits that keep the direction | A worked example, an outside fact in a hook | Direction changes |
|---|---|---|---|
| `apply` (default) | applied, each listed in the changes workbook and the consequential ones shown before/after in the chat | applied, shown the same way | proposed as options |
| `conservative` | applied, each shown as before/after text in the chat | proposed | proposed as options |
| `propose` | proposed | proposed | proposed as options |

The shared [author priorities](../../manuscript-integrity-check/references/author-priorities.md#readers-first-referees-second)
record why `apply` and `conservative` apply these: the authors decided that story edits which keep their direction
and pass the three gates are routine for this skill. A story edit that also changes a claim, adds a number or
a fact, or changes the Abstract's purpose is not routine: a worked example and an outside fact are proposals
under `conservative`, and a claim or the Abstract's purpose follows the shared rules for those.

### Direction changes

Always proposed, whatever the setting, and applied only after the authors choose:

- A different lead theme, or a different order of themes, in the title, the Abstract's first sentences,
  the Introduction's last paragraph or the Conclusion.
- A theme added or dropped as a main claim (making the AI-assistant interface the headline; dropping the
  biological application).
- Different readers (a technical venue's audience instead of the curious researcher, or the reverse).
- A new title, or a different thing the paper argues against.
- Any restructuring whose effect is one of the above, such as moving the benchmark to the front.

Offer two or three options, never one. For each give a draft title, the Abstract's first two sentences,
the readers and the venues on the authors' ladder it suits, and what it costs (which theme it demotes,
which readers it loses, which section it shortens). Include "keep the current direction" as an option when
the current text has one. List the options with the authors' other decisions.

## Where caveats go

Keep every caveat. Sort each one by what it does for the reader:

1. **A doubt about the central claim** (the evidence is one genome; the effect is not replicated) stays
   with the claim, as the last sentence of that result or paragraph, said once with its number. In the
   Abstract and Introduction only a verbal hedge may move out of a claim: an inline aside such as "albeit on
   four genomes" becomes a sentence of its own at the end of the claim's paragraph, keeping its limiting
   word ("The comparison holds, albeit on four genomes."), so the claim reads first.
   A scope condition never moves out of an Abstract or Introduction claim: the model system, cohort,
   ancestry, self-reported or predicted data, the reference build and "in this study" stay in the sentence
   they bound, whatever the Results or Limitations also say. A hedge that sets the claim's strength ("may",
   "suggests") is not moved at all.
2. **A scope condition** elsewhere (GRCh38 only; tested on four call sets) moves within its section, to the
   end of its result or to the section's own limitations paragraph, where a reader who needs it looks for
   it. It does not move to another section: the claim check counts a caveat as stated only within its own
   section, and so does "said once" (a repeat in another section stays).
3. **Defensive detail for a referee** (why a design choice is not a flaw, every version of a rerun)
   moves to the supplement or the response letter.
4. **Filler** that qualifies nothing ("it should be noted that") is cut.

Do not end a key sentence on a caveat: the end of a sentence is its stress position, where the reader puts
the emphasis (Gopen & Swan 1990). "The benchmarks, albeit on four genomes, show faster annotation" makes
the reader remember "four genomes". State a limit with its number rather than a hedge; quantified
uncertainty costs little trust, vague verbal hedging costs more (van der Bles et al. 2020; Gustafson &
Rice 2020). When a referee or a co-author asks for an addition, check the paragraph it lands in for what
can now go, and ask of every sentence whether it tells the reader what was found or tells a referee why an
objection does not overturn it. Never move out of the main text evidence that would change a reader's
conclusion.

Moving a caveat is checked by the guard's `--relocated` mode: a caveat that another sentence of the same
top-level section states about the same thing, in a new, changed or existing sentence, is reported as moved.
One lost from an Abstract or Introduction claim's scope, or found only in another section or the supplement,
fails. A caveat rewritten on the way, so that its wording is gone, is a claim change the authors must see before
and after.

## Numbers in the Results

The figures and the supplement keep all the data; the Results keep the discoveries that matter. A Results
paragraph that reads as a table in words is hard to read: five claims, each with its own list of intervals, can
grow one paragraph to 1,000 words and about 60 numbers. Every interval and robustness variant reads as a caveat,
so the cheapest edit the guard allows leaves them all inline, and only a measure (test *Numbers in their place*)
catches it. The rule:

- **One claim per paragraph** (test *One idea per paragraph*), opened by its headline in plain words.
- **The headline number with its direction stays** (an effect, a correlation, a count, with n where it matters):
  the one number the reader keeps.
- **Intervals, robustness variants and per-series numbers go to a figure, a table or the supplement**, the sentence
  keeping its point estimate (or its direction and claim) and a pointer ("Supplementary Table S4", "Figure 2b").
  A variant that changes the conclusion is not a robustness variant: it is a doubt about the claim and stays beside
  it ("Where caveats go", 1). Side analyses take one short paragraph or go to the supplement.
- **Split before you pack.** Shortening by packing (noun stacks, numbers in parentheses chained by semicolons) makes
  the text harder, not easier (deslop's K2 and C17): relocate and split, never compress.
- **Measured.** `reader_metrics.py PAPER.md` lists the Results paragraphs dense with numbers, worst first (above
  four numbers per 100 words, three or more sentences carrying their own numbers, or a sentence with more than three
  numbers or more than one interval), and `--check` fails while a paragraph holds three numbered claims (test
  *Numbers in their place*). Numbers per 100 words and the share of crowded sentences now read harder when they
  rise outside the Methods.
- **Checked.** The move is an edit under `apply` and `conservative` when what leaves the main text goes, word for
  word, into the supplement file and the sentence keeps a pointer to it; run the guard with `--moved-to
  SUPPLEMENT.md` (and `--relocated`): a number found only there is a warning ("in_other_file"), and a pointer to an
  item the paper or the supplement holds is not a new number ("pointer"). A pointer to an item nothing holds, or an
  interval that left the main text for no file, still fails. A new supplementary table or figure is the authors'
  decision, as a new figure is: a proposal.
- **On a preprint.** A preprint has no word limit, which is no reason to keep the numbers inline: the same rule
  holds. Where the supplement lives differs. bioRxiv and medRxiv publish supplementary files beside the PDF, as
  separate downloads that the PDF does not contain; arXiv has no separate supplement, so it is an appendix after the
  references in the same PDF. So for a preprint the supplement is released with the paper (the round's files on
  Drive, the upload's supplementary files) and every pointer names an item that release holds; for arXiv the
  pointers name the appendix ("Appendix Table A4"). When the paper later moves to a journal, manuscript-journal-adapt
  renames the items to the venue's form (Extended Data, Supplementary Information) and their pointers with them.

## Never invent

- A worked example is real output: from the authors' files, a run they made, or one the skill made with
  their tools and data and showed them. Never a constructed or "illustrative" result presented as real.
- A hook fact, a number or a quotation has a source that `manuscript-reference-check` verified, or is
  already in the paper.
- No reader, user or patient anecdote the authors did not supply. No invented opponent: what the paper
  argues against is named fairly and cited.
- When the story needs something the authors have and the text does not (a screenshot, a user count, a
  download figure), ask for it under "Then the writing", as a comment; the rest of the story edit goes ahead
  without it.

## The gates, and what to do when they disagree with the story

Run in order on the edited text: science (guard with `--relocated`, the record's claims and non-claims,
reference-check for new citations, `section_roles.py --before` for detail brought out of its section), the journal (format, limits, abstract headings, required sections;
editors' screening signals), AI-written prose (`style_profile.py --check` and a reading against its list).
Every failure is fixed by restoring the wording or dropping the edit, and listed; none becomes a question for
the authors.

The order of precedence is science, then the journal's format, then the story. When the story loses, offer
it where it fits instead of dropping it:

| Conflict | Offer instead |
|---|---|
| A report figure would exceed the figure limit | Replace the weakest figure, or put the example in the supplement and one sentence of it in Results |
| A structured Abstract has fixed headings | Put the stake in the first heading (Motivation, Background) |
| The word limit leaves no room for the lineage | Two sentences in the Introduction, the rest in the supplement |
| A hook needs a fact no source supports | Use a fact the paper already establishes, or ask the authors |
| The vivid version raises a claim | Keep the claim at its strength; make it vivid with its number or an example instead |

## What a story edit never does

- Raise a claim's certainty, causality, novelty, generality or scope, or move a caveat away from the claim
  it qualifies.
- Add hype or promotional wording ("revolutionary", "game-changing", "unprecedented"), "first", "only" or
  "no existing tool" claims without the support `manuscript-integrity-check` requires, or advice about
  health, medicines, diet or treatment.
- Manufacture vividness: rhetorical questions, "imagine a world", second-person scenes, a dramatic arc the
  results do not have.
- Change the direction the authors chose, or decide between themes for them.
- Edit to move a reading measure; edit for a concrete reading problem.
