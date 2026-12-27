# Story tests

Each test asks one question a reader answers without knowing it, says how to check it, and what to do when
the paper fails it. Report a failed test with the passage quoted and its section; the fix is an edit that
keeps the direction ([story-contract.md](story-contract.md)) or, when the fix would change the direction,
an option for the authors.

## The opening

1. **The stake.** Does the first paragraph say why the recorded readers should care, in terms of the
   paper's lead theme, before the field's background? A first sentence about how much cheaper sequencing
   has become, how fast a field is growing or how important a topic is gives the reader nothing the next
   sentence needs (the field-landscape opener, A2 in the
   [smell catalogue](../../manuscript-deslop/references/llm-smells.md)). Fix: open with the problem a
   reader has, or the consequence of not solving it, and move the background after it. A draft can also
   have no stake to move: it goes from the field straight to what was built, as if a model had been asked
   to solve a problem and write up the solution (D10 in the catalogue). An experienced referee named it
   among the recurring failures of LLM-assisted submissions in the autumn 2026 ICLR and AISTATS cycle. Then
   the test fails whatever the opening sentence says: ask the authors who has the problem, what fails today
   and what the result makes possible, and never supply a motivation yourself.
2. **One sentence.** Can the Abstract's first three sentences be read as "And, But, Therefore": what is
   known and wanted, what blocks it, what this paper does about it (Olson 2015)? A list of facts joined by
   "and" has no story. Fix: find the "but" the paper already has and put it second.
3. **The gap.** Is what is missing stated as a specific limitation of named existing work, so that the
   reader knows what the paper adds? Fix: name the closest work and what it does not do (see
   [comparisons.md](comparisons.md)); a gap with no neighbour named reads as unsupported.
4. **One idea.** Is the central contribution in the title, and is there one phrase a reader can repeat
   ("pseudoalignment"; "modules are data, not code")? A paper that pursues several contributions is less
   convincing about each (Mensh & Kording 2017, rule 1). Fix: name the idea once, early, and reuse it.

## The middle

5. **A headline per result.** Does each results section open with its finding in plain words, before the
   numbers, setup and versions? Does each statistic the headline rests on say what it means for the reader:
   is it good, how good, and compared with what? A correlation given to eight decimals needs "the two are the
   same to seven decimals"; a warning rate needs how often it changes a result. A number with no reading is a
   stumble for a reader outside the sub-field ("is that good?") and a finding of its own. Fix: a first sentence
   that says what was found and the number a reader keeps, each number with its reading in the paper's own
   terms (from its comparison, its threshold or its baseline; a reading the paper cannot support is a question
   for the authors); the run history follows or moves to the supplement.
6. **Show the output.** Does the paper show what a user actually gets: a report row, a screenshot of a
   real result, the output for a named input? For a tool or platform paper this is the single strongest
   device; its absence is the most common reason a reader cannot say what the tool does. Fix: a worked
   example from the authors' own outputs; never a constructed one.
7. **Connected sentences.** Does each sentence follow from the one before by cause, contrast or time?
   Connectedness was the narrative feature most associated with citation in one study of 732 abstracts
   (Hillier et al. 2016; correlational, small effect). Read every adjacent pair of sentences in the body,
   in every section, whatever the panel reported: readers read past a missing link more often than they stop
   at it. List each pair with no cause, contrast, time, elaboration or example between them, quoting both
   sentences; each is a finding. Fix: reorder so each sentence picks up the last one's new information, or
   state the relation the paper's own text gives; a connective word is not a connection. A relation the
   paper never states is a question for the authors.
8. **Connected paragraphs.** Does each paragraph follow from the one before? Read the Introduction and the
   Discussion paragraph by paragraph, and the first paragraph of every other section and subsection against
   what came before it. Read the same way any sentence that brings in a measure, mode, dataset or method the
   reader has not met yet: it must say why now. Test 7 reads inside a paragraph; this one reads across the
   break. Read each paragraph's first sentence right
   after the previous paragraph's last one: it should take up something that sentence said, and a reader
   should have been able to guess its topic. A paragraph that brings in a new domain, example or audience
   must say why this one. The reason is often the authors' own starting point (the domain an earlier
   version of the tool was built for, the field the worked example comes from), and it may already be in
   the paper, only later: a Methods or Results sentence on where the modules or data came from. A
   demonstrative at the opening ("such tools", "this need", "these problems") whose referent is not in the
   previous paragraph is a connective word, not a connection: it points back at nothing the reader has just
   read. Read the Discussion the same way. Fix: give the reason in the new paragraph's first sentence,
   from a fact the paper already states (bringing it forward from a later section keeps the direction), and
   make the demonstrative name what it refers to, or restore the sentence it referred to. When the paper
   never says why, ask the authors; never supply a reason. Example: after a paragraph ending on a
   comparison of 23 tools, "Recent progress in the genetics of longevity illustrates the need for such
   extensible annotation tools" leaves the reader asking why longevity, and which tools are "such". The
   paper said why only in Section 3 ("That system was built around longevity"); a first sentence saying
   that the project began in longevity research answers it where the turn happens. "Such" had pointed to
   "extensibility" at the end of the previous paragraph until a revision replaced that sentence (test
   *Accretion*).
9. **One idea per paragraph.** Can each paragraph's point be said in one sentence? Write that sentence for
   every paragraph of the Introduction, the Results and the Discussion. A paragraph whose sentence needs two
   "and"s, or has to leave out half of what the paragraph says, carries several ideas, and the reader keeps
   one of them. Models fire-hose: one referee found a single paragraph with enough claims for perhaps ten
   papers, and called such a paper excruciatingly hard to understand, let alone review (D11 in the
   catalogue). Fix: split the paragraph so each part has one idea, its evidence and its link to the
   paragraph before (test *Connected paragraphs*), and move what a reader scans rather than reads (a number
   per condition, every setting) to a table or the supplement. Dropping a claim changes what the paper says:
   offer it to the authors as an option.
10. **Autobiography.** Does the text tell how the authors did the project (the order runs were made, the
    versions tried) where it should tell why a reader should believe the result? Fix: lead with the
    result and the reason to believe it; keep the history in Methods or the supplement.

## Caveats and accretion

11. **Caveats in their place.** Sort every caveat as the contract does. Flag key sentences that end on a
    caveat (the stress position, Gopen & Swan 1990), inline caveat clauses in the Abstract and
    Introduction, and results paragraphs that end on what the result does not show. Flag the habit as one
    finding: result after result followed by a list of what it does not show ("this shows A, but it does
    not show B, C or D"; I11 in the catalogue, which `style_profile.py` counts). The referee who reported
    it found 17 in one paper's main text. A paper conveys what works: say what each result shows and its
    scope, and give the limits once, in Limitations.
    `reader_metrics.py` gives caveats per kind of section and the share of sentences ending on one.
12. **Accretion.** Against the earlier versions: what was added since, and for whom? For each addition ask
    whether it tells the reader what was found or tells a referee why an objection does not overturn it;
    the second kind belongs in the supplement or the response letter. Also list what was lost: a hook, an
    example, a voice, an argument, a link between paragraphs. The reading measures' "What moved" list is
    the starting point. Where a revision changed a paragraph's last sentence, read the next paragraph's
    opening against the new ending: a reference back to it ("such", "this", "these", a term repeated from
    the old ending) must still point at something there, or the test *Connected paragraphs* fails. Compare with the earliest version
    the project holds as well as the previous one: a link that broke two versions ago reads the same in
    the last two and shows only against the earliest.
13. **Said once.** The same disclaimer, pointer or limitation repeated in the Abstract, Introduction,
    Discussion and Conclusion. Fix: once per section, in the place a reader looks for it. A repeat that
    carries a scope or limit stays in each section that states it, and always in the Abstract and
    Introduction: the claim check counts a caveat only within its own section.

## The ending and the whole

14. **What the paper argues against.** If the recorded direction has one, is it named fairly, with a
    citation, early enough to give the reader a reason to read on? Never invent one.
15. **The ending.** Does the last paragraph end on what the reader can do (use it, try the demo, extend
    it), or on the open question the work raises, rather than on a limitation or a restatement?
16. **Memory.** After the reader panel, do the three things readers remember match `story.remember`?
17. **The boring checklist.** A satirical guide to writing boringly lists "avoid focus", "avoid
    originality and personality", "remove implications and speculations" and "use many abbreviations"
    (Sand-Jensen 2007). Read a revision against it: each point a revision moved towards is a cost to the
    reader. Acronyms in the title and Abstract also go with fewer citations (Martínez & Mammola 2021).

## Numbers

18. **Numbers in their place.** Does any Results paragraph carry three or more claims, each with its own numbers?
    `reader_metrics.py PAPER.md --check` fails while one does, and lists every dense paragraph, worst first, with
    its numbers per 100 words and its crowded sentences (more than three numbers, or more than one interval). A
    reader holds one number per claim. Fix as the contract's "Numbers in the Results" says: one claim per paragraph,
    the headline number and its direction kept, intervals, robustness variants and per-series numbers moved to a
    figure, a table or the supplement with a pointer, side analyses in one short paragraph or the supplement.
    Never compress instead (test *Accretion* and deslop's K2): a packed sentence is harder than a long one. The
    figures and the supplement keep all the data; the Results keep the discoveries that matter.

## Sources

- Gopen, G. D., & Swan, J. A. (1990). The science of scientific writing. *American Scientist*, 78(6),
  550–558.
- Gustafson, A., & Rice, R. E. (2020). A review of the effects of uncertainty in public science
  communication. *Public Understanding of Science*, 29(6), 614–633. https://doi.org/10.1177/0963662520942122
- Hillier, A., Kelly, R. P., & Klinger, T. (2016). Narrative style influences citation frequency in climate
  change science. *PLoS ONE*, 11(12), e0167983. https://doi.org/10.1371/journal.pone.0167983
- Martínez, A., & Mammola, S. (2021). Specialized terminology reduces the number of citations of scientific
  papers. *Proceedings of the Royal Society B*, 288, 20202581. https://doi.org/10.1098/rspb.2020.2581
- Mensh, B., & Kording, K. (2017). Ten simple rules for structuring papers. *PLoS Computational Biology*,
  13(9), e1005619. https://doi.org/10.1371/journal.pcbi.1005619
- Olson, R. (2015). *Houston, We Have a Narrative*. University of Chicago Press.
  https://doi.org/10.7208/chicago/9780226270982.001.0001
- Sand-Jensen, K. (2007). How to write consistently boring scientific literature. *Oikos*, 116(5),
  723–727. https://doi.org/10.1111/j.0030-1299.2007.15674.x
- Schimel, J. (2012). *Writing Science: How to Write Papers That Get Cited and Proposals That Get Funded*.
  Oxford University Press.
- van der Bles, A. M., van der Linden, S., Freeman, A. L. J., & Spiegelhalter, D. J. (2020). The effects of
  communicating uncertainty on public trust in facts and numbers. *PNAS*, 117(14), 7672–7683.
  https://doi.org/10.1073/pnas.1913678117
