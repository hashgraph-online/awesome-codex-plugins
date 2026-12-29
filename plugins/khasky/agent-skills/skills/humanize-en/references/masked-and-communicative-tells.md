# Masked contrast patterns and additional communicative tells

Pattern numbers are those of `language-patterns.md` and `communication-patterns.md`; the count still runs under The main rule in `SKILL.md`.

## Masked contrast patterns

The "it's not X, it's Y" tell (pattern #12 family) hides in split and trailing forms that plain regexes miss:

- Split sentences: "X is a symptom. Y is the cause." / "The headline isn't the speed. The real story is Y."
- Answer-reveal form: "The answer isn't X. It's Y." / "It feels like X. It's actually Y." / "stops being X and starts being Y."
- Reverse/appended order in one sentence: "It's Y, and not X." / "good for X, not for Y."
- Trailing negation fragments: "…, no guessing.", "…, no fluff."
- Multi-negation countdowns: "No X. No Y. Just Z."

Count these as #12 variants. Repair: state the positive directly; if the distinction genuinely matters, name both sides as parallel positive clauses. False-positive carve-out: necessary/sufficient-condition statements in logic, math, and formal proofs ("X holds if and only if not Y") are exempt. Also check rhythm: a run of three or more adjacent sentences of about the same length is a candidate structural signal (the rhythm check under Edit order in `references/edit-pass.md`).

## Additional communicative tells

- Fake-candor openers — "Honestly?", "Let's be honest", "Here's the thing:", "The uncomfortable truth is" as a theatrical pause-and-reveal. Flag at document level only when 2+ occur; a mid-sentence "honestly" is normal speech.
- False agency / narrator-from-a-distance — "the data tells us", "the decision emerges", "nobody designed this". Ordinary metonymy ("the paper argues") is fine.
- Content-free verdict sentences — freestanding evaluations that could close any text: "This is a noteworthy finding.", "The implications are significant."
- Asserted causation without evidence (post-hoc) — "launched in Q3, so adoption increased." Repair by adding the proof or downgrading to correlation; never patch it with a hedge.
- Summary-stamp openers (as a move, not a fixed phrase) — any label announcing a summary before delivering it: "In conclusion", "Here's the TL;DR:", "In short:", "一句话总结:". Ban the move, which catches novel variants a phrase-list misses.
- Redundant plain-language restatement — explaining a point, then re-explaining it "simply": "In other words…", "Put simply…", "简单来说…" blocks that add no new information.
- Conditional next-step menu — staged offers where the user must say a magic phrase to unlock the next action: "If you want, I can also…", "If you tell me X, I'll Y." Distinct from leftover chat turns (#22).
- Emphasis crutches — "Full stop.", "Let that sink in.", "Read that again."
- Circular/tautological definitions ("the system enables users to use the functionality") and noun stacking ("production-ready deployment system infrastructure") — 🟢 weak tells.
- Diff-anchored prose — text narrating its last revision ("has been updated to", "now uses", "previously") instead of the current state; fine in changelogs and migration guides.
- Reasoning-chain leakage — "Let me think", "Step 1:", "Breaking this down" in connected prose (extends #22); Cyrillic/Greek letter homoglyphs inside Latin words (extends the A.10 marker class).
