# Voice, facts and drafting

Contents: [Reading the brief](#reading-the-brief) · [Dials](#dials) · [Matching a writer's voice](#matching-a-writers-voice) · [Drafting from notes](#drafting-from-notes) · [Making it specific without inventing](#making-it-specific-without-inventing) · [Sentence craft](#sentence-craft)

## Reading the brief

Before you change a word, know:

- **Genre and medium.** Email, PR comment, README, landing page, memo, post. See `genres.md`.
- **Reader.** Who reads it, what they already know, and what they need to do next.
- **Relationship.** Peer, customer, manager, stranger, friend. This sets the warmth.
- **Stakes.** A Slack message and a regulatory notice deserve different care.
- **Purpose.** Inform, ask, decide, persuade, apologise, document.
- **Fixed parts.** Quotes, legal wording, defined terms, product names, UI labels, house style, required length, and the user's dialect.

When the brief is thin, infer what you can from the text itself and say what you assumed in one line. Ask only when the answer would change the edit and you cannot infer it.

## Dials

Set these from the brief, not from a house style. They replace blanket rules such as "always be concise" or "never use passive voice".

| Dial | Low | High |
| --- | --- | --- |
| Directness | indirect, relationship first | the point in the first line |
| Warmth | formal, restrained | personal, generous |
| Personality | invisible editor | the writer's distinct view |
| Density | spacious, explained | compressed, expert-facing |
| Evidence | common sense | sourced, quantified, caveated |
| Polish | rough, human texture | publication finish |

The markers that show where a text sits: chat and email have contractions, first and second person, and questions; reports and academic prose have more nouns, longer words, and fewer contractions. Check the rewrite landed where the brief asked. `bluepencil.py profile` gives the counts.

## Matching a writer's voice

The features that identify a writer are word choice and sentence construction, not tone adjectives such as "friendly" or "punchy". Models copy surface features and slide back to their own habits underneath. So measure, edit as little as the brief allows, and measure again.

1. **Get a sample.** One or two pieces of 300 words or more that the writer wrote without AI help. More than that adds little. "Write like [famous author]" is not a sample.
2. **Check the sample.** Run `bluepencil.py scan` on it. A sample full of patterns may be AI-assisted itself; ask before you treat it as the writer's voice.
3. **Profile it.** Run `bluepencil.py profile sample.md`. Note sentence length and spread, contractions, first and second person, hedges and stance words, questions, brackets, semicolons, dashes, and what the writer never does (no exclamation marks, no semicolons). Add by eye: recurring words and phrases that are not on any pattern list, and how sentences open.
4. **Edit.** Keep the writer's hedges, stance words, idiosyncratic words, and punctuation habits unless one fails a clarity test you can name. A word the writer uses twice is theirs, not a tell. When drafting in their voice, use their recurring phrases at their rate, never all at once.
5. **Measure the result.** Run `bluepencil.py compare source.md rewrite.md`, or profile the draft against the sample. Compare flags fewer contractions, first person, hedges, or stance words, longer words, and a large move either way in sentence length, questions, exclamation marks, or brackets; `patterns.md` V4 gives the thresholds. A flagged drift needs a reason from the brief, or the original wording goes back.

People who post-edit model text tend to feel it still sounds like them while it measures closer to the model. Trust the counts over the feel.

## Drafting from notes

Cleaning up phrases cannot add missing substance. A draft built from a brief with no facts comes out generic however clean its sentences are.

- Collect the substance first: the point, the facts, the writer's position, and any example or number they have.
- Draft by default. Where a fact is missing, write a gap marker such as `[example needed: a customer who hit this]` instead of inventing one. Ask first only when the point itself is missing.
- Write the two-sentence spoken version first: what would the writer say out loud to this reader? Build the draft from that.
- Before you deliver, scan the draft with `bluepencil.py scan`. Your own drafts produce the same patterns as anyone else's model output.

## Making it specific without inventing

"Make it concrete" tempts a model to invent numbers, customers, quotes, and anecdotes. A concrete-sounding claim the source does not contain is worse than an honest vague one.

When a sentence is vague, climb this ladder and stop where the source runs out:

1. Name the actor the source names.
2. Name the object or system.
3. Name the action.
4. Use the number, date, place, example, or source the text gives.
5. Swap test: could the sentence sit unchanged in another company's or project's text? If so, it says nothing yet.
6. If the source gives nothing more, cut the sentence, keep it honestly vague, or add a gap marker: `[what did you measure here?]`.

Rules that keep facts safe:

- Keep a vague claim at its own strength. "Some say the price change may have contributed" does not become "the finance team says the price change caused it".
- Keep hopes as hopes and hedges as hedges, word for word where possible.
- Ranking and scope words are claims: only, first, most, never, all. They often vanish when a list of three is trimmed. Check they survived.
- The last sentence is where inventions cluster: a closing line about progress, a cause, or a lesson the source never stated. Read it against the source on its own.
- A next step, a thank-you, an opinion, or a joke "in the writer's manner" that the source lacks is an invention.
- Editing is not fact-checking. If a fact looks wrong, flag it. Do not correct it silently.

## Sentence craft

Tests for a sentence that reads as written, not assembled:

- **Actors as subjects, actions as verbs.** "The loader parses the file", not "parsing of the file is performed".
- **Old before new.** Open with what the reader has from the last sentence; end on what is new.
- **One idea per sentence.** If you have to re-read it to parse it, split it.
- **Connectives only where the logic turns.** If the paragraphs already hold their order, "however" and "in addition" are scaffolding.
- **Proportion.** At most one emphasised sentence (figure of speech, intensifier, punchline) per paragraph.
- **Literal beats figurative.** "Three services call the same endpoint", not "a symphony of microservices".
- **The talk test.** Would this writer say the sentence aloud to this reader? If not, go back to the writer's words.
- **Define or cut.** List the terms and acronyms the reader may not know; define the ones they need.
