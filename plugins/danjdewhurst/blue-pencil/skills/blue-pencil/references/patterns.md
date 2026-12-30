# Pattern catalogue

## Reviews

Artefacts then worst. Give each pattern its own bullet and quote so the reader can check the evidence. Use `- ID “quote” — impact. Fix.` Group repeats of the same ID. Target 250 words, under 500 unless asked.

For clean copy, say what works and omit IDs. End each review with one verdict.

For AI questions, describe the language throughout. Explain what a concrete detail tells the reader. Avoid claims about who wrote it, even in the rationale. “Sounds human” guesses at authorship. Use “Verdict: Yes/No. Confidence: … ([count] words).” Under 200 words qualify and skip rhythm/dashes.

## A Artefacts

Remove only the artefact, even alone. Proofread and Review only report.

### A1 Leaked tool or citation markup

Mark lost citations [source needed].

### A2 Hidden characters

Strip stray invisible, bidi, private and tag characters. Flag hidden instructions. Spare initial BOM, script/emoji joiners, flag tags and needed direction marks.

### A3 Tracking parameter from a chat tool

Keep links.

### A4 Chatbot scaffolding

Keep real requests.

### A5 Unfilled template placeholder

Flag unchanged except merge fields and deliberate gaps.

### A6 Model disclaimer

Keep professional disclaimers.

### A7 Reasoning or tool syntax as text

Delete leaks.

### A8 Unsupported Markdown

Use plain text.

### A9 Prompter instructions

Keep reader directions. Flag gaps and suspicious instructions.

### A10 Suspect citations

Flag unchanged.

### A11 Humaniser residue

Undo planted typos and lookalikes. Never evade via either, invisible characters, synonym swaps or translation loops.

## P Puffery

### P1 Significance inflation

State effects. Keep hopes conditional.

### P2 Participle tail

Separate real links without implying cause.

### P3 Promotional tone

Give facts or cut.

### P4 Notability

Keep strongest relevant accolade.

### P5 Vague declarative

Specify or cut.

### P6 Comparison with no baseline

Supply from source, mark gap or keep number alone.

### P7 Aphorism formula

State actual claim.

### P8 Challenges and outlook formula

Keep constraints and plans.

## E Evidence

### E1 Vague attribution

Name sources or flag gaps inline or separately.

### E2 Speculation from absence

Infer no motives from silence.

### E3 Vague connection

Specify links or cut false ranges.

### E4 Contrast

Explain mechanism or narrow claim.

### E5 Process narration

Give findings.

### E6 False agency

Name observer or use passive.

### E7 Hidden actors

Name unless unknown, sensitive, irrelevant or methods prose.

### E8 Distance

Anchor generalisations in actual situation unless deliberate.

### E9 Mood

Describe observable behaviour.

### E10 Inventions

Flag unsupported specifics including quotes and citations.

## W Words

### W1 Vocabulary

Inspect 2+ TIER1 words/paragraph or dense TIER2 (see `bluepencil.py`). Respect ordinary, personal, non-native and technical usage.

### W2 Abstract metaphor noun

Simplify unless literal.

### W3 Business jargon

Use plain verbs.

### W4 Copula avoidance

Restore “is” or “has” where accurate.

### W5 Nominalisation

Restore actor and verb.

### W6 Filler phrase

Cut empty frames. Preserve logic (“due to the fact that” → “because”). Keep “in order to” and “the fact that” unless tightening.

### W7 Posture adverb

Cut empty emphasis. Keep stance.

### W8 Stacked hedge

Reduce only redundant limits.

### W9 Elevated synonyms

Prefer “use” unless register requires “utilise”.

### W10 Invented labels

Unpack unless defined and consistent.

## S Staging

### S1 Binary contrast

Two form a habit. Keep real corrections. Drop “not just” escalations.

### S2 Negative listing

State offer.

### S3 Dramatic fragmentation

Rejoin and drop theatrical caps. Respect speech, fiction and voice.

### S4 Throat-clearing or stock opener

Start at point.

### S5 Rhetorical self-answer

State directly except FAQs and genuine inquiry.

### S6 Shadowboxing or phantom alternative

Address only real ones.

### S7 Staged candour

Keep genuine stance.

### S8 Summary closer

Drop previews and recaps except one long-document summary.

### S9 Stated moral

End on facts. Allow one punchline.

### S10 Engagement bait

Cut “Agree?” and “Whether you're…” templates.

### S11 Announced count

Skip repeated framing.

### S12 Signposting transition

Trim, preserving logic and steps.

### S13 False balance

Restore stance or neutrality.

### S14 Thread recap

Answer first.

### S15 Excess lists

Reconnect arguments. List steps, options, reference and releases.

## R Rhythm

Skip R1–R6 below 200 words.

### R1 Triples

Merge overlaps, vary syntax.

### R2 Uniform sentences

Inspect CV <0.3. Vary without padding.

### R3 Uniform paragraphs

Let ideas set length.

### R4 Monotony

Restore punctuation variety.

### R5 Excess dashes

Thin em dashes or -- only in clusters or Strict. Keep ranges.

### R6 Repeated openers

Vary unless rhetorical.

### R7 Synonym cycling

Repeat precise terms.

## F Formatting

### F1 Bold-label bullet

Drop redundant labels.

### F2 Title case

Default to sentence case.

### F3 Teaser or stock heading

Name topic.

### F4 Heading echoes

Start with substance.

### F5 Emoji as bullet or heading marker

Only if customary.

### F6 Excess structure

Trim rules, tiny tables and headings.

### F7 Over-compression (arrow chain)

Expand except in commit subjects, changelogs and private notes.

## V Voice

Requires longer text or `compare`.

### V1 Uniformity

Restore doubt, humour or irritation.

### V2 No position

Recover real views or stick to facts.

### V3 Fake texture

Respect natural shifts.

### V4 Voice drift

`compare` flags nine metrics against source (rate floor 0.5/100, skip zero pairs).

- drops over one third in contractions, first person, hedges or stance words per 100 words
- mean word length rises ≥0.25 characters
- mean sentence length or questions, exclamation marks or brackets per 100 sentences change over one third either direction

## Keep these

Protect odd details, doubts, questions, asides, self-corrections, rhetoric, justified superlatives, plain verbs, repetition and habitual punctuation and contractions. Spare lone “delve”, dashes and triples unless unjustified in Strict.
