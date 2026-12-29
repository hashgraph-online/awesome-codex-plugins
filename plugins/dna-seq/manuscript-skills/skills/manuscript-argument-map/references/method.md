# Building a paper's argument map

The map is the paper's own argument, not your view of it: what it claims, what it offers for each claim, and what
it says against itself. Every node quotes the paper. Judgement comes later, from `argmap.py check`, which reads only
the map's structure; so the map must say what the paper says and no more, and leave out nothing the paper offers
for a claim.

What the paper offers for a claim is its argument; how the work was done is not. A Methods sentence that says what
was done (a step, a setting, a tool, a loss function, a threshold) is no node, unless the paper offers it as the
reason to believe a claim ("we hold out the same folds for every method", offered for a fair comparison, is
evidence for that comparison). A design choice the paper explains ("to address this, we sample by density") is no
claim to support either: map it only when a claim of the Results or Discussion rests on it. A map of a typical
paper has tens of nodes, not hundreds; one that grows past the Results' claims and their support has mapped the
procedure.

## Nodes

Each node is one statement the paper makes, quoted word for word (`quote`), with its section and a short
paraphrase (`text`) in your own plain words.

- `kind`:
  - `claim`: a statement the paper asks the reader to accept: a finding, an interpretation, a conclusion.
  - `evidence`: something the paper reports having measured, computed or observed itself, with its figure,
    table or number where it gives one (`shown_in: "Figure 2B"`). Evidence the paper reports and never shows (no
    figure, table or number: "our own experiments confirm") takes `shown_in: none`, and the check flags it.
  - `citation`: support the paper takes from other work.
  - `assumption`: something the argument needs and the paper states without support.
  - `caveat`: what the paper says against or around its own claims: a limitation, a conflicting result, an
    alternative explanation, a statement that limits scope (one temperature, one strain, a curve added from
    another figure). A caveat is never typed as a claim; it reaches a claim through `attacks` or `qualifies`.
- `root: true` on each claim of the title and the Abstract, and on each claim of the Discussion's conclusion (its
  last paragraph, or a section headed Conclusion). A root may also stand in the Results when the Abstract repeats
  it. A sentence that states what is already known, what others found or the gap the paper fills ("Ageing is
  universal", "X has long been established", "GIST lacks a dedicated resource") is no root, even in the Abstract:
  give that claim (never a root, evidence or a citation) `background: true`, link its citations to it, and the check asks nothing of it. Its own claim about the
  gap ("no dedicated resource exists") stays a root when the paper's own work (a search, a screen) is offered for it.
- `type` on a claim, as the wording makes it:
  - `causal` (causes, drives, fuels, is required for, mediates, because, helps, improves). "The main driver of
    the variation" or "the primary determinant" read off a variance decomposition or a principal component is
    `descriptive`: it says how much variation goes with a factor, not that changing it would change the outcome;
  - `comparative` (differs, more than, specific to, unlike, outperforms);
  - `general` (in all, universal, establishes X as a determinant, across, robust);
  - `novel` (first, unprecedented, previously unknown, new);
  - `descriptive` (anything else).
- `strength` on a claim: `strong` (establish, demonstrate, prove, unprecedented, strictly), `plain`, or `hedged`
  (suggest, may, could, might, we posit, consistent with). A hedged causal claim below the roots ("could reflect a
  more restrained practice") is a guess the paper already words as one, and the check leaves it alone; type it as
  the paper words it all the same.
- On a `comparative` claim, `compares`: the groups or conditions it sets against each other, in short names
  (`[male daf-2, hermaphrodite daf-2]`).
- On evidence, `about`: the groups or conditions it measured, in short names; `design`: `intervention` (the paper
  changed something and measured the effect: a mutant, a treatment, an ablation, a knock-down) or `observation` (it
  measured without manipulating it); `system`: the model, strain, allele, dataset or cohort it was measured in (a list when several);
  `spans`: when one dataset covers several systems, how many and of what, in the paper's words ("34 tissue groups",
  "12 cohorts of a consortium"), so the claim is not read as resting on one.
  A citation that reports a compared group (a Dutch cohort's 63 %) takes `about` too: the cited side is then
  measured, by others, and whether the two are comparable is the referees' question, not a missing side.
  The check matches the names of `compares` and `about` loosely (case, plurals, hyphens and word order aside, and a
  name whose words all occur in the other: "Cellpose" is measured by "Cellpose-SAM"; but a name that adds "no",
  "non", "without" or "untreated" is the opposite group), so use the paper's own words for each group and the same
  head word each time.
- `quantity` on any node that states a number for something the paper states elsewhere too: `{name: short name,
  value: "4", unit: fold}`. Use the same name each time the paper speaks of the same quantity, and a different name
  for a different statistic or sample: the median and the mean of one comparison are two quantities ("male lifespan
  extension, median"), as are one measure in two experiments or cohorts (wild-type median in Figure 1 and in
  Figure 4) and one share over two denominators (of those referred, of those who attended). A total the paper gives
  with its parts (PC1 and PC2 "together 68.35%", phenotype groups that make up the cohort) takes `parts: [name,
  name, ...]`, the names of the parts' own quantities, and the check adds them up. Write the value as
  the paper writes it ("fourfold", "408", "38.1"); the check compares numbers with their units, so "fourfold" and
  "408 %" agree, as do 38 % and 38.1 %, while "twofold" and 153 % do not (rounding at the coarser value written, at
  most 5 % of it). Percentages and folds compare as ratios; any other unit only with itself. Number words are read
  ("Eighteen", "twenty-five", "nearly fourfold"), a range as its middle ("95–97%"); a value the check cannot read
  as a number raises no conflict, so write the paper's words and let it compare what it can.

## Links

- `supports`: the source node gives a reason to accept the target. Add `warrant`: one sentence on why it bears on
  it, in the paper's terms. Add `design` when the evidence bears differently on this claim than on another: a
  genotype comparison is an intervention for "the mutant lives longer" and an observation for "lipids drive the
  longevity", since the lipids were never changed. Without `design` on the link the evidence node's own counts.
  `design` also goes on a link from one claim to another when that step was never manipulated: yeast that test a
  variant are an intervention for "the variant abolishes function", but the step from there to "loss of function
  causes the patient's disease" is `design: observation`. On each route from a claim down to its evidence, the
  design written nearest the claim decides.
- `attacks`: the paper itself states something against the target: a caveat, a conflicting result, a limitation,
  an alternative explanation it raises. Add `answered_by` with the nodes where the paper answers it, or leave it
  empty when the paper does not. A sentence of future work ("further studies are needed") or upkeep ("will need
  maintenance") that does not weigh against the claim is `qualifies`, not `attacks`. An answer that only reads the
  attacked result again at a looser threshold ("significant at a 90% confidence level" after "not significant at
  95%") is no answer; name it in `answered_by` as the paper offers it, and the check still asks. Several statements that make one point against one claim (four statistics of one
  test) each get their link; the check gives the claim one flag for all of them.
- `qualifies`: the source limits the target's scope (one strain, one temperature, under these conditions).

Link to the most specific claim a node bears on. A root claim is reached through the Results claims that carry
it, not straight from the evidence, unless the paper itself goes straight there. Most papers argue in three or
more levels: a conclusion, the findings it rests on, the measurements under each finding. Build those levels as
the paper gives them; a map that is one level deep, or deep under one root and bare under another, is read by the
check as a sign of a leap in the paper, so make the map's depth the paper's, never your shortcut. A claim that
carries others with nothing under it (a "110-day ceiling" no Results sentence gives) is flagged too.

## Rules

- Name each node in words, lower case joined by hyphens, so that the name says what the node is about
  (`bin-width-causes-swap`, `males-live-fourfold-longer`); never a code of a letter and a number (C12, E5): readers
  meet tens of nodes and remember none of the codes. The check refuses a code.
- Quote; never paraphrase into `quote`. A quote is short (one clause to one sentence), occurs in the paper and has
  at least three words, so the finding can quote it.
- Map what the paper offers, not what it should have offered: a missing control is visible as a comparative claim
  whose evidence covers one group, never as a node you add.
- Every claim of the Abstract is a root, its background aside. Every Results subsection gives at least one
  claim. A list in a title or Abstract claim ("microcephaly, developmental delay, hypotonia") stays one node; the
  check reads the paper's Results section for each item and flags one the Results never name.
- `shown_in: none` is for a measurement or experiment the paper says it did and gives no figure, table or number
  for. A clinical finding stated in a case description ("he has delayed speech") is shown by that sentence: give it
  `shown_in: text`.
- Do not mark a link `supports` unless the paper presents it as support; a node the paper never ties to a claim is
  left unlinked, and the check lists it. A node named only in `answered_by` counts as tied.
- Use `assumption` only for what the argument needs and the paper states; an assumption it never states is not in
  the map.

## The file

```yaml
paper: paper.md
nodes:
  - {id: males-live-fourfold-longer, kind: claim, root: true, type: comparative, strength: strong, section: Abstract,
     compares: [male daf-2, hermaphrodite daf-2], quantity: {name: male lifespan extension, value: fourfold},
     quote: "...", text: "..."}
  - {id: male-median-lifespan-408, kind: evidence, section: Results, design: intervention, system: daf-2(e1370),
     about: [male daf-2, male wild type], shown_in: Figure 1,
     quantity: {name: male lifespan extension, value: "408", unit: "%"}, quote: "...", text: "..."}
  - {id: ageing-is-universal, kind: claim, background: true, section: Abstract, quote: "...", text: "..."}
  - {id: males-groom-less, kind: evidence, section: Results, shown_in: none, quote: "...", text: "..."}
  - {id: housing-density, kind: caveat, section: Discussion, quote: "...", text: "..."}
links:
  - {from: male-median-lifespan-408, to: males-live-fourfold-longer, type: supports, warrant: "..."}
  - {from: male-median-lifespan-408, to: lipids-drive-longevity, type: supports, design: observation, warrant: "..."}
  - {from: housing-density, to: sex-determines-longevity, type: attacks, answered_by: []}
```
