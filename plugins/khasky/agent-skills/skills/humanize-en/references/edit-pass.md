# The edit pass: order, rhythm, anchors

Read before the first change in an edit, and for the rhythm check alone in a review.

## Edit order: structure, then rhythm, then vocabulary

Fix the discourse layer first, sentence rhythm second, word choice last. Each earlier layer changes what the later ones have to work on, and the order is not interchangeable: paraphrasing a text whose skeleton is machine-shaped leaves the structural cues intact and the vocabulary cues *more* prominent to expert readers. `references/structure-pass.md` carries the discourse patterns (#26–31), the two-stage protocol they require, and the over-correction advisory; it applies to anything longer than a few paragraphs.

Restructure sentence rhythm second, then fix word choice — rhythm carries most of the remaining achievable improvement, and deleting an intensifier *without* restructuring makes the shortened sentence fit AI cadence even better.

- Rhythm check (editorial inference, no numeric threshold). What is measured is the *spread* of sentence lengths: human text varies more within a passage than instruction-tuned output does, in every study that measured it (`references/sources.md`). The mean is not a signal — it flipped between model generations — and no study prints a within-text figure to set a cutoff from, so none is set here. Look for runs of three or more adjacent sentences of about the same length; "three" and "about the same" are reading conventions. A run is a candidate signal that counts only alongside other tells. Fix by moving words, never by adding them: split one long sentence, merge two short ones, delete a clause; a run of long sentences wants one short one, a run of short ones wants one long one. Do not shorten everything — uniformly short is the same defect from the other side. The check needs running prose of at least paragraph length: a one-line reply, a bullet list, a table or a commit-style changelog has no rhythm to measure, and the report says `none`. Re-check after rewriting; word swaps do not change rhythm.
- Removing transition crutches must not produce choppy asyndeton — a run of short, connector-less sentences is itself a tell of automated cleanup. Repair menu: substitute a natural connective, echo a key noun from the previous sentence, or merge the sentences. Decision test per connective: does it inflate meaning (delete) or make logic explicit (keep)?
- Hedge calibration is bidirectional: stacked hedges collapse to one, but an over-assertive causal claim built on observational evidence gets a cushion added.

## Anchor verification (meaning preservation)

For standard/deep/voice-match edits on texts longer than a couple of sentences:

1. Before editing, extract up to 3 semantic anchors per paragraph — Claim, Polarity, Causation, Quantifier, Negation. Internal working notes; never shown to the user.
2. After editing, verify each anchor. Soft failures — specific→vague ("revenue up 30%" → "up significantly"), precision loss ("p<0.05" → "statistically significant"), causation→correlation, assertion→hedge — get exactly one retry, applied to the *original* sentence with the anchor as an explicit constraint. Hard failures — anchor deleted or polarity flipped — restore that span from the original.
3. Run the editing-trace tests in `references/edit-trace.md`: strike every word you added (still parses, same meaning → it was filler, delete it) and revert every replacement (the old wording was sound and shorter → keep the old). Repair stays; the passage must not end longer than it began unless the author supplied real specificity.
4. Re-scan your own rewrite as if it were fresh input, with your own model's fingerprint layer loaded (Model identity, Working rules in `SKILL.md`); in-session self-scoring inflates — treat it as a signal, not a verdict. If more than ~50% of tokens changed in a standard edit, that is over-editing: reconsider before delivering.
