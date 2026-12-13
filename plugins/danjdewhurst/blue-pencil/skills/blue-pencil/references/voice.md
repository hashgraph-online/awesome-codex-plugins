# Voice, facts and drafting

## Reading the brief

Identify genre and medium, reader knowledge and next action, relationship, stakes and purpose. Respect fixed quotes, legal wording, defined terms, product names, UI labels, house style, length and dialect. Infer from context and state assumptions in one line. Ask only if an unknown would change the edit.

## Dials

Set directness, warmth, personality, density, evidence and polish from the brief. A peer email might open gently and use “I”, “you”, questions and contractions. An expert report may lead with a quantified finding, use more nouns and longer words and need precise caveats. Check the result against the brief.

## Matching a writer's voice

Word choice and syntax reveal more than labels like “friendly”. Even familiar prose can drift. Trust measurements over impressions.

1. Use one or two unaided samples of 300+ words each. An author's name alone gives no sample. Run `bluepencil.py scan sample.md`. Ask before relying on a pattern-heavy sample.
2. Run `bluepencil.py profile sample.md`. Note sentence length and spread, contractions, first and second person, hedges, stance, questions and punctuation (including absent marks). Inspect recurring phrases and sentence openings by eye.
3. Edit minimally. Keep characteristic words, asides, hedges and punctuation unless you can name a clarity problem. Repetition can be signature usage. In drafts match its frequency without bunching it.
4. Run `bluepencil.py compare source.md rewrite.md` or profile the draft against the sample. Restore original wording for drift the brief cannot justify (V4 in `patterns.md`).

## Drafting from notes

Collect the point, facts, position, examples and numbers. Ask first only if the point is missing. Otherwise draft now, marking gaps such as `[customer example needed]`. Start with two sentences the writer would say to this reader. Expand with supplied details, one idea per sentence. Run `bluepencil.py scan draft.md` to catch your own patterns.

## Making it specific without inventing

Use the supplied actor, object, action and specifics (numbers, dates, places, examples, sources). Could another project say the same? Look again. Where evidence ends, cut filler, stay vague or mark the gap.

Preserve hopes, hedges and scope words (“only”, “first”, “most”, “never”, “all”) verbatim where possible, especially in trimmed lists. “Some say prices may have contributed” establishes neither who spoke nor causation. Check the final sentence separately for invented lessons, progress, thanks, jokes or next steps. Flag suspect facts.

## Sentence craft

- Give actors verbs (“The loader parses the file”). Start from familiar information and end on the new point.
- Keep one idea per sentence. Split where a reader must reread. Use connectives only at real turns in logic.
- Emphasise at most one sentence per paragraph. Prefer literal detail. Define essential unfamiliar terms and acronyms. Cut jargon.
- Read aloud. If it sounds unlike this writer addressing this reader, return to their words.
