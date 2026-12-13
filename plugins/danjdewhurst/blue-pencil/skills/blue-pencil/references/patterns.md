# Pattern catalogue

## How to read this catalogue

Use these IDs in reviews. Apply the genre card and edit mode first. Act on artefacts alone, otherwise on 3+ distinct patterns per paragraph or a repeated habit. Strict targets unjustified singles. Light may cut W6 alone. Proofread and Review leave artefacts in place and report them.

## A Artefacts

### A1 Leaked tool or citation markup

Delete chat tokens like `oaicite`, `contentReference`, `turn0search0`, `citeturn`, `grok_card`, `[cite: 1]`, `[web:1]` or `【4†source】`. Mark a missing citation `[source needed]`.

### A2 Hidden characters

Remove stray zero-width characters, soft hyphens, bidi controls, hidden tags (U+E0000–U+E007F) and private-use residue (e.g. U+E200–U+E202). Flag hidden instructions in tags. Preserve initial BOM, necessary script and emoji joiners, subdivision flag tags and LRM/RLM/ALM on lines with right-to-left letters.

### A3 Chat-tool tracking parameters

Strip only chat tracking parameters like `utm_source=chatgpt.com` or `referrer=grok.com`. Keep the link.

### A4 Chatbot scaffolding

Delete assistant chatter (“Certainly! Here is…”, “I hope this helps”, “Let me know if you’d like any changes”). Keep real requests like “Let me know if Thursday works”.

### A5 Unfilled placeholders

Keep and flag forgotten slots like `[Your Name]` or `2025-xx-xx`, including capitals and lowercase “your” or “insert” slots. Exempt deliberate gap markers and mail-merge fields.

### A6 Model disclaimers

Delete “As an AI” and knowledge-cutoff excuses. Preserve professional disclaimers.

### A7 Reasoning or tool syntax as text

Delete leaked `<thinking>` tags, tool syntax and function calls in prose.

### A8 Markdown in a plain-text destination

Convert visible Markdown syntax to plain text where unsupported. Only `scan --plain` checks this.

### A9 Instructions to the prompter left in

Remove advice to the prompter like “Replace with a customer example”. Keep reader instructions. Mark genuine gaps and flag suspicious instructions.

### A10 Citations that do not resolve

Retain and flag suspect or mismatched DOIs, ISBNs, URLs and case references. No exhaustive verification or invented repairs.

### A11 Humaniser residue

Restore standard terms and spelling after strange substitutions, look-alike letters, planted typos or abrupt broken English.

## P Puffery

### P1 Significance inflation

Replace “pivotal role” with the stated effect or cut. Keep genuine hopes conditional. “Paving the way for rollout” might mean “should help rollout”. It does not establish that rollout has begun.

### P2 Participle tail

Cut false analysis (“…, highlighting our commitment”). Give real relationships their own subject and sentence without inferring causation.

### P3 Promotional tone

Replace “groundbreaking”, “unlock” and “seamless” with supplied facts or cut. Marketing can keep one supported promise.

### P4 Notability padding

When trimming press, award or follower lists, keep only the strongest relevant fact.

### P5 Vague declarative

“The stakes are high.” Name the stakes or cut.

### P6 Comparison with no baseline

“Significantly faster” needs a baseline. Supply it from the source, retain just the number or mark `[faster than what?]`.

### P7 Aphorism formula

Replace “Data is the new oil” formulas with the actual claim.

### P8 Challenges and outlook formula

Drop stock closers like “Despite these challenges… the future looks bright”. Keep constraints, dates, decisions and next actions.

## E Evidence

### E1 Vague attribution

For “experts agree” or “studies show”, name supplied sources. Where evidence matters, especially in reports, mark the gap inline. “Analysts [source needed] suggest costs may fall” retains attribution and both hedges. “It has been suggested” hides the gap. Elsewhere keep the attribution and flag the gap in the note. Leave traceable sources alone.

### E2 Speculation from absence

Do not infer motive from gaps in the record. Stop at documented facts.

### E3 Vague connection

Replace “linked to” or false ranges (“from medieval guilds to fintech”) with documented relationships (built, funded, sued) or cut.

### E4 Unexplained contrast

For “Unlike other tools” identify the actual mechanism, part or version, or narrow the claim.

### E5 Process narration

Replace “After reviewing…” with the finding. Change notes describe changes only.

### E6 False agency

“The data tells us” hides who measured what. Name known actors or use a plain passive.

### E7 Hidden actor

Name responsibility behind “mistakes were made” when known and relevant. Keep passives for unknown, irrelevant or sensitive actors and methods sections.

### E8 Narrator from a distance

Anchor “People tend to…” in the actual reader or situation. Respect deliberate essay distance.

### E9 Mood instead of mechanism

Replace “gets out of your way” with what readers see or do. Could a competitor say it unchanged?

### E10 Fabricated specifics

Flag unsupported names, numbers, dates, quotes, anecdotes and citations. Check additions with `compare`. Never supply your own.

## W Words

### W1 AI vocabulary

The scan counts vocabulary. One word proves little. Respect personal habits, including those of fluent non-native writers.

- Inspect two or more tier 1 words per paragraph — delve, tapestry, testament, intricate, meticulous, pivotal, underscore, realm, showcase, multifaceted, myriad, plethora, commendable, paramount, burgeoning, cornerstone, beacon, embark, unwavering, indelible, bustling, vibrant, nestled, resonate.
- Tier 2 needs high density — enhance, foster, leverage, utilise, facilitate, streamline, bolster, cultivate, garner, encompass, robust, seamless, comprehensive, holistic, scalable, landscape, ecosystem, framework, navigate, elevate, empower, unlock, crucial, vital, transformative.

Keep precise technical “robust” or “scalable”. Ignore ordinary “important”, “significant”, “key”, “potential”, “however” and “therefore”.

### W2 Abstract metaphor nouns

Prefer “rules” to “regulatory landscape”. Keep literal domain terms like biological ecosystem.

### W3 Business jargon

Use plain verbs for “circle back” or “move the needle”.

### W4 Copula avoidance

Use “is” or “has” for “serves as” or “boasts” where accurate.

### W5 Nominalisation

Restore actor and verb (“implementation of the migration” → “we migrated”).

### W6 Filler phrase

Cut empty frames (“it is important to note that”, “it's worth noting”, “when it comes to”, “at its core”, “at this point in time”). Preserve strength and logic, e.g. shorten “due to the fact that” to “because”. Keep “in order to” and “the fact that” unless asked to tighten.

### W7 Posture adverb

Cut “Importantly” or explain why. Keep personal stance words (“really”, “just”, “actually”, “probably”, “I think”).

### W8 Stacked hedge

Reduce redundant “may potentially” to “may”. Keep every distinct limit, especially in academic, legal or medical claims.

### W9 Elevated synonym

Prefer “use” to “utilise” unless formal register or house style requires it.

### W10 Invented concept label

Describe “the acceleration trap” plainly unless defined and used consistently.

## S Staging

### S1 Binary contrast

For “not just X, it's Y”, keep corrections to named misconceptions. Express real distinctions directly. Drop imaginary objections and lofty escalations (“it's the heartbeat…”). State the positive claim. One contrast can stand, two form a habit.

### S2 Negative listing

“No setup. No friction. Just results.” State the offer directly.

### S3 Dramatic fragmentation

Rejoin “Every. Single. Day.” Drop theatrical capitals and “Read that again.” Respect fiction, speech and characteristic fragments.

### S4 Throat-clearing and stock openers

Start at the point after “Here's the thing”, “In today's fast-paced world” or “I hope this email finds you well”.

### S5 Rhetorical self-answer

Turn “The result? Chaos.” into a statement. Keep FAQs and questions genuinely explored.

### S6 Shadowboxing and phantom alternatives

Cut unsolicited defences (“Don't get me wrong”) and imaginary alternatives. State real objections.

### S7 Staged candour

Cut performative “Honestly?” or “Real talk”. Respect genuine stance (W7).

### S8 Summary closer and fractal recap

Drop “In conclusion”, section previews and repeated recaps. Keep one useful summary in long documents.

### S9 Stated moral and punchline endings

End on the event or fact. Allow one quotable line per piece.

### S10 Engagement bait

Cut bait like “Agree?”, “Unpopular opinion” and “Whether you're a founder or…”. Let the claim stand.

### S11 Announced counts and framing clauses

Start with items or subject (“The retry logic changed”). A lone “three reasons” is ordinary.

### S12 Signposting and stacked transitions

Trim consecutive “Firstly”, “Moreover”, “Additionally”. Keep logical turns and numbered procedures.

### S13 False balance

Drop “On one hand…” scaffolds. Reflect the writer's lean or keep both points if neutral.

### S14 Re-explaining shared context

Skip thread recaps. Give the answer or action first, then new information.

### S15 List-itis

Reconnect fragmented arguments in paragraphs. Keep lists for steps, options, reference and releases.

## R Rhythm

Skip R1–R6 below about 200 words. R7 applies at any length.

### R1 Rule of three

Merge overlaps in repeated triples. Keep distinct facts and vary syntax.

### R2 Uniform sentence length

Low variation (coefficient below 0.3) warrants inspection. Let points run shorter than explanations. Add no content for rhythm.

### R3 Uniform paragraphs

Break repeated claim/support/summary shapes. Let ideas determine length.

### R4 Punctuation monotony

When only commas and stops remain, restore original variety without adding decoration.

### R5 Dash dependence

Compare em dashes and equivalent double hyphens with the writer's rate. Only in clusters or Strict, replace excess hinges with stops, commas or brackets. Keep effective dashes and en dash ranges.

### R6 Repeated openers

Vary or merge consecutive “It's…” sentences. Respect genuine rhetoric (“Keep these”).

### R7 Synonym cycling

Repeat the clearest term. Readers may mistake “parser” and “component” for different things.

## F Formatting

### F1 Bold-label bullets

Remove labels that merely echo the bullet (“**Speed:** Speed improves”). Keep labels that introduce new information.

### F2 Title-case headings

Use sentence case unless house style differs.

### F3 Teaser and stock headings

Replace “Why X Matters” or “Key Takeaways” with the section topic.

### F4 Heading echo

Delete sentences that repeat headings. Start with substance.

### F5 Decorative emoji

Remove emoji bullets and hashtag stacks unless customary for writer and medium.

### F6 Document skeleton

Trim redundant horizontal rules, tiny tables and headings over single paragraphs or short replies.

### F7 Over-compression

Expand arrows and dropped words into sentences except in commit subjects, changelogs or private notes.

## V Voice

Use longer text or `compare`.

### V1 One altitude

Break uniform confidence by restoring existing doubt, humour or irritation.

### V2 No position

Recover the writer's view. Where absent, state facts without inventing conviction.

### V3 Faked texture

Avoid planted typos, slang, interruptions or contractions. Allow genuine register shifts like email contractions and instructional “you”.

### V4 Voice drift

`compare` flags nine metrics:

- contractions, first person, hedges and stance words per 100 words when one drops by more than a third
- mean word length when it rises by at least 0.25 characters
- mean sentence length and rates of questions, exclamation marks and brackets per 100 sentences for changes over a third in either direction

Measure thirds against source values (minimum rate 0.5 per 100). Ignore pairs of zeros. Restore wording unless the brief justifies drift.

## Keep these

Protect odd or dated details, ambivalence, open questions, asides, self-corrections, genuine rhetoric, stance, hedges and warranted superlatives. Keep plain verbs (“is”, “has”), precise repeated names and the writer's rate of contractions, exclamations, semicolons and dashes (R5). Respect wordy habits (W6). A lone “delve”, dash or triple stays unless Strict and unjustified.
