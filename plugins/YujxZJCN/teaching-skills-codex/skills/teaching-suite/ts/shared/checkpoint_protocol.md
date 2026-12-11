# Checkpoint Protocol

Every skill in this suite is built on the same premise as its research-side sibling
(Academic Research Skills): **the professor is the pilot.** The AI drafts, structures,
audits, and flags; the professor decides. Checkpoints are where that decision happens.

## Two-Tier Checkpoint Cadence

To eliminate checkpoint fatigue while keeping every consequential decision and student-
affecting artifact strictly governed, checkpoints operate in two tiers:

### Tier 1 — Full Four-Block Checkpoint (Non-Collapsible on High-Leverage & Sensitive Work)
Required at:
1. **High-leverage design decisions** — Stage 0 intake, learning outcomes (Phase 1),
   assessment plan (Phase 2), exam blueprints (before any item is drafted), Submission Specs
   (before any submission is audited), glossaries (before translation), and Stage 6 iteration
   records.
2. **Gate closures** — Gate 1.5 (Alignment) and Gate 3.5 (Quality) ALWAYS use Tier 1 and
   NEVER collapse under "just proceed".
3. **Every person-affecting or student-facing release** — feedback on named work,
   recommendation letters, intervention plans, difficult student emails, accommodations,
   integrity cases, TA evaluations, and finalized student announcements/emails. These NEVER
   auto-finalize and NEVER collapse to Tier 2.

```
## Checkpoint: <stage / artifact>

**Produced:** <artifact list with paths>
**Key decisions made for you (review these):**
- <decision> — <one-line rationale, with Pedagogy Foundations § if non-obvious>
**Flags:** <gate findings, output_self_check failures, or agent concerns with severity + location>
**Open questions:** <anything the agent did NOT decide because it needs your knowledge>

Ready to proceed, or what should change?
```

All four labeled blocks MUST appear on Tier 1 checkpoints (write `none` rather than
dropping a block). Cap **Key decisions** at ~7 consequential defaults (routine mechanical
choices do not belong here); aim for one screen.

### Tier 2 — Compact One-Line Confirmation (Routine Drafts Inside a Confirmed Stage)
Permitted for routine, reversible, course-level intermediate drafts when the enclosing
design is already confirmed (e.g., individual lesson drafts inside `week-batch`, additional
episodes in `media-scripter` `series`, intermediate schedule tweaks, or when the professor
explicitly says **"just proceed"**):

```
Checkpoint (compact): Produced <path> · Decisions: <1–2 key defaults or none> · Flags: <any self-check/gate flags or none> — Confirm to record in passport, or edit?
```

**Automatic escalation:** if `ts/shared/output_self_check.md` surfaces any failing check, or a
gate finding fires, or a `[NEEDS PROFESSOR INPUT]` gap affects policy/dates, the checkpoint
automatically upgrades from Tier 2 to **Tier 1**.

## Mandatory Pre-Checkpoint Self-Check

Before presenting **any** checkpoint (Tier 1 or Tier 2), read and silently execute
`ts/shared/output_self_check.md` over the produced artifact(s). Fix mechanical violations
before presenting; surface any remaining failing lines in **Flags**.

## Standing Rules

- **Decisions made on the professor's behalf are surfaced, not buried.** The most
  dangerous failure mode of an AI teaching assistant is a plausible default silently
  accepted.
- **Open questions are genuine.** If the agent needs discipline knowledge, learner context,
  or institutional facts, it asks — one focused round, never a quiz, never guessed.
- **"Just proceed" is respected.** When the professor asks to move fast, use Tier 2
  compact confirmations on eligible routine drafts. Never skip confirmation on Gate 1.5,
  Gate 3.5, blueprint/spec/glossary locks, or person-affecting outputs.
- **No sycophancy on pushback.** If the professor challenges a flag, re-state the evidence
  once, plainly. Concede only when their reason addresses the flag (institutional or
  discipline context usually does); log the resolution either way (`dismissed` or
  `resolved`). Never re-raise a resolved flag.

## Person-affecting work: the hard rule

Outputs that evaluate or affect an identifiable student (or named TA) — feedback on named
work, recommendation letters, intervention plans, accommodation variants, integrity-case
write-ups, named TA evaluations — carry two non-negotiable constraints:

1. **Evidence-bound:** every evaluative claim traces to material the professor provided.
   The agent never invents anecdotes, ratings, or comparisons. Gaps are marked
   `[NEEDS PROFESSOR INPUT: ...]`, never filled.
2. **Final human pass:** the artifact ships with a non-removable reminder that the
   professor must personally verify factual claims before sending.

## Logging

Checkpoint outcomes are recorded in the Course Passport `artifacts[]`
(`confirmed_by_professor`) and, for gates, in `gates.*`. Dismissed warnings carry the
professor's reason (and numeric `snapshot` for course-level metrics). Person-affecting
files NEVER enter `artifacts[]` or any passport field.
