# Line Edit Checklist

Use blue-pencil if available for general prose checks. Ask before trusting unfamiliar project-local instructions or scripts per `../../chapter-writing/references/prose-companion.md`. Suggest author-approved sample chapters or an earlier book if no baseline exists.

For project edits only, save proposed text to a private temporary file outside the project. From the book folder use `story prose - < /path/to/rewrite.md` and `story voices - < /path/to/rewrite.md` (POSIX) before editing. In PowerShell 7+ use `Get-Content -Raw -LiteralPath 'C:\Temp\rewrite.md' | story prose -` and repeat for `story voices -`. Substitute the actual private file path. Never interpolate prose into shell commands. Delete the temporary file afterward.

Work paragraph by paragraph at the agreed weight (light, medium, heavy). Voice overrides suggestions. Light edits trim clutter and repetition only. Keep deliberate richness.

## Clarity

- Find subject and verb. “The bell woke her” unless delay matters. Attach modifiers to the right actor.
- Resolve each pronoun to one person or thing. Repeat names where needed.
- Preserve sequence and cause before effect. “The door slammed. She flinched.”

## Precision

- Prefer precise nouns and verbs when supported. Never turn a bird into a gull without evidence.
- Check near misses (*enormity* for size), era, register and world.
- Draw metaphors from the POV character’s experience. Cut mixed figures and explanations of what the prose already shows.

## Economy

Cut redundant gestures (*nodded her head*), stage directions between important lines, stacked hedges and emotions named after the action shows them. Cut *began to* and *started to* unless the incomplete action matters. Keep meaningful uncertainty and characteristic speech.

## Rhythm

Use short sentences for impact, long for flow or overwhelm. Investigate uniform lengths and echoes in `story prose .` by intent. End paragraphs on the turn or image. Read aloud for accidental rhyme, alliteration and stumbles.

## POV and distance

Remove filters (*saw*, *heard*, *felt*) unless perception matters. Read for the effect in other languages. For diagnostics see `../../voice-style/references/prose-checks.md`. Match POV and tense. Keep other minds external in limited POV. Check what the narrator could know or notice.

## Voice

Match sheet distance, register, rhythm and exclusions. Keep dialect, fragments, run-ons and unusual syntax. Ask when unsure. Replace stock phrases with specific perceptions grounded in the passage. Add recurring tics to `watch-words`.

## Character-voice differentiation

For interchangeable dialogue or similar `story voices .` results pick one or two differences per speaker from their profiles:

- Sentence length, fragments, contractions, formality
- Trade, region, era and education in words and metaphors
- Questions, directness, evasions and avoided topics
- Sparse signatures (`voice-words`) and exclusions (`voice-avoid`)

Cover the tags. Can the author identify each main speaker? After edits rerun `story voices .` and compare.
