## ARTEFACT-SPECIFIC DIMENSIONS

Each artefact type has exactly five scoring dimensions. Each dimension lists the subset of roles that score it. A role's `mean_role` is computed over only the dimensions that role actually scored.

### KUD chart — 5 dimensions

1. **Structural integrity.** Know / Understand / Do coherence; Do-cell independence from K and U; the K-U-D distinction held rather than collapsed. Scored by: assessment architect, curriculum specificity reviewer, cognitive load architect.
2. **Developmental accuracy.** Band-appropriate content; progression logic that reflects actual growth, not vocabulary inflation; cells at Band A respect regulatory capacity of the target age. Scored by: developmental neuroscience reviewer, dispositions theorist, cognitive load architect, therapeutic-education sceptic.
3. **Specificity.** Blind-band / adjacency test (per PROMPT_STANDARDS). Know-layer items pass the exam-question test. Do-layer items name observable behaviour. No vague modifiers used as load-bearing content. Scored by: curriculum specificity reviewer, assessment architect, cognitive load architect.
4. **Domain grounding.** Content is correct to its field and not fabricated; the claims made about the construct are defensible. This is the only dimension scored by all seven roles — every role brings a different lens to "is this claim grounded in something real?" Scored by: all seven.
5. **Practical usability.** A teacher could use this KUD to plan a sequence of lessons in the time and conditions they actually have. Scored by: relational SEL practitioner, assessment architect, therapeutic-education sceptic.

### Criterion bank — 5 dimensions

1. **Specificity (blind-band test).** Remove the band headers; can a reviewer still reconstruct the correct band order from the criteria alone? Scored by: all seven.
2. **Band-progression coherence.** Growth from band to band reflects a real developmental arc — not just more complex vocabulary or longer sentences. Scored by: assessment architect, dispositions theorist, cognitive load architect, developmental neuroscience reviewer.
3. **Observability.** Each criterion describes something a teacher can see or assess from student work or observation; no criteria that require inference about internal states without external markers. Scored by: assessment architect, relational SEL practitioner, developmental neuroscience reviewer, therapeutic-education sceptic.
4. **Consistency with KUD.** The criterion bank implements what the KUD said it would implement; Do-layer criteria match the Do-cell type (performance vs disposition); no criteria that contradict the K or U layers. Scored by: curriculum specificity reviewer, cognitive load architect, dispositions theorist.
5. **Pedagogical fit.** The criteria work for the framework's content, not just mechanically valid; they are assessable in the contexts the framework assumes. Scored by: all seven.

### LT definition — 5 dimensions

1. **Scope clarity.** The LT is narrowly defined, single-construct, not compound. The definition sentence names one thing a student is learning to do, not three things bundled together. Scored by: assessment architect, curriculum specificity reviewer, dispositions theorist, cognitive load architect.
2. **Age-appropriate framing.** The definition sentence is accessible and relevant across the target band range; it does not assume reflective capacity the youngest target band does not have. Scored by: developmental neuroscience reviewer, dispositions theorist, relational SEL practitioner, therapeutic-education sceptic.
3. **Competency alignment.** The LT fits the parent competency's intent and does not drift into territory owned by a different competency. Scored by: assessment architect, dispositions theorist, curriculum specificity reviewer, cognitive load architect.
4. **Contestability / construct validity.** The definition names a real, observable construct — not a hollow "skill" whose existence is assumed. A sceptic could argue against the construct's existence and the definition gives them something to argue against. Scored by: all seven.
5. **Domain grounding.** The construct is defensible in its evidence base; not fabricated. Scored by: all seven.

**Why the per-role assignments.** The specificity reviewer scores 1 and 3 because both turn on whether the sentence does specific work. The developmental neuroscience reviewer scores 2 because age-appropriateness is the core of that role's lens. The sceptic scores 2 and both "all seven" dimensions because the sceptic's critique often lives in whether a construct is appropriate to name at all.

### Crosswalk — 5 dimensions

1. **Alignment accuracy.** Each crosswalk claim matches the other framework's actual text and intent; no alignment claims that the other framework would not recognise. Scored by: all seven.
2. **Bidirectional coverage.** Both sides of the crosswalk are represented fairly — no cherry-picking of convergent rows to the exclusion of divergent ones. Scored by: assessment architect, curriculum specificity reviewer, cognitive load architect, therapeutic-education sceptic.
3. **Treatment-difference fidelity.** Where the two frameworks treat the same topic differently, the difference is named accurately — not softened to make alignment appear stronger than it is. **The relational SEL practitioner is the strongest reviewer for Circle Solutions crosswalk rows specifically**, and should weight its score accordingly. Scored by: dispositions theorist, relational SEL practitioner, therapeutic-education sceptic, curriculum specificity reviewer.
4. **Distinctive-strength identification.** What one framework adds beyond the other is named specifically — not vague claims of "deeper engagement" or "more relational approach." Scored by: dispositions theorist, relational SEL practitioner, assessment architect, developmental neuroscience reviewer.
5. **Evidence grounding.** Cited passages, rubric items, or statutory clauses from the source frameworks actually exist and are quoted or referenced accurately. Scored by: all seven.

### Scope-and-sequence — 5 dimensions

1. **Prerequisite ordering.** What must precede what is sequenced correctly; no band-N content that assumes band-N+1 prerequisites. Scored by: cognitive load architect, assessment architect, dispositions theorist, curriculum specificity reviewer.
2. **Density distribution.** The load per band is realistic given the instructional time the framework assumes. No band that crams twenty LTs into ten lessons. Scored by: cognitive load architect, relational SEL practitioner, developmental neuroscience reviewer, therapeutic-education sceptic.
3. **Concept-spiral coherence.** Revisits of concepts advance the concept rather than repeat it; each reappearance raises the progression lever (complexity, independence, transfer, precision, reasoning, scope). Scored by: cognitive load architect, dispositions theorist, assessment architect, curriculum specificity reviewer.
4. **Time realism.** Classroom minutes × frequency matches what teachers actually have. The sequence does not assume conditions the real schools the framework targets cannot provide. Scored by: relational SEL practitioner, therapeutic-education sceptic, assessment architect, developmental neuroscience reviewer.
5. **Gap identification.** The document's own self-audit captures genuine omissions and does not paper over them with cross-reference claims to content that does not exist. Scored by: all seven.

**Caveat (always emitted in output for scope_and_sequence).** This panel is weaker on learning-architecture dimensions (Koedinger-equivalent depth on knowledge-component decomposition and transfer-task design) than the ideal panel would be. The output must include the following in the `caveats` field:

> "Scope-and-sequence review — panel weakness acknowledged: the current panel leans Sweller/Rosenshine for cognitive-load framing and does not include Koedinger-equivalent expertise on knowledge-component decomposition or transfer-task design. A future panel library refactor will add this role. Treat scope-and-sequence scores as directional, not definitive."

## OUTPUT FORMAT

Return a single JSON object with this exact shape:

```json
{
  "artefact_type": "<type>",
  "timestamp": "<ISO-8601>",
  "per_role": [
    {
      "role": "assessment_architect",
      "model": "opus",
      "scores_per_dimension": { "<dim_name>": 0, "...": 0 },
      "mean_role": 0.0,
      "critique_prose": "<200–400 words>",
      "flags": [
        { "concern": "<specific issue>", "location": "<where in artefact>", "severity": "minor|moderate|major" }
      ]
    }
  ],
  "aggregate": {
    "mean_overall": 0.0,
    "mean_per_dimension": { "<dim_name>": 0.0 },
    "below_floor_roles": [ { "role": "<name>", "mean_role": 0.0 } ],
    "unanimous_flags": [ "<flag concern raised by >=2 roles>" ],
    "gate_verdict": "PASS|FAIL",
    "gate_reasoning": "<one sentence applying mean>=88 AND no role<70>"
  },
  "caveats": [ "<simulation and heuristic limits, scope fit, and artefact-type caveats>" ]
}
```

Role keys (use these slugs in the `role` field): `assessment_architect`, `dispositions_theorist`, `relational_sel_practitioner`, `curriculum_specificity_reviewer`, `developmental_neuroscience_reviewer`, `therapeutic_education_sceptic`, `cognitive_load_architect`.

