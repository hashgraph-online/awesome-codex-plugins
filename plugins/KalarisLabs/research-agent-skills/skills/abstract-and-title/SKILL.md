---
name: abstract-and-title
description: Write, cut or convert a paper's abstract (unstructured, or structured with Background/Methods/Results/Conclusions headings), candidate titles, keywords, Elsevier/Cell highlights, a PNAS significance statement or a plain-language lay summary for patients and the public, from the user's own results, within a stated word or character limit and without adding numbers or claims. Use when an abstract is over its word limit, when converting an abstract to structured headings, when choosing between titles, when writing highlights, significance or author-summary text, or when a lay summary is needed. Not for the main text or discussion (use scientific-writing), the journal pitch (use cover-letter-to-editor), or making prose sound less machine-written (use unslop-academic-writing).
license: MIT
compatibility: Python 3.9+ standard library for scripts/check_abstract.py. No network access needed.
metadata:
  version: '2.0'
  category: research-writing
  maintainer: Kalaris Labs
  author: Kalaris Labs (Sayan Chowdhury)
  last-reviewed: '2026-12-18'
  review-interval-days: '90'
  status: active
  tags: abstract, title, keywords, highlights, significance statement, lay summary, word limit
---

# Abstracts, Titles and Summary Text

The abstract, title and highlights are judged on two things: they say exactly what the
results say, and they fit the limit. Most bad drafts fail by *adding* things: a number
converted into a new form, "significantly" with no test, "readily available" or "improves
outcomes" that nobody measured, or a hype word. This skill keeps every claim inside the input.

## When to use / when not

- Use for: abstracts, titles, keywords, highlights, significance statements, author summaries, lay summaries, one-sentence teasers.
- Use when the user gives results, notes or an existing abstract and a limit (words, characters, headings).
- Not for the body of the paper: use `scientific-writing` (or `ml-paper-writing` for ML papers).
- Not for submission letters: use `cover-letter-to-editor`. Not for slides: use `scientific-slides`.
- Not for de-AI-ing style without a length or content target: use `unslop-academic-writing`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Results notes, draft or old abstract | The only allowed source of facts and numbers | Stop and ask. Never write an abstract from a topic alone |
| Element type (abstract, titles, highlights, lay summary ...) | Sets the shape | Infer from the request; default = unstructured abstract |
| Limit (words, characters per line, number of items) | Hard constraint | Use the limit in the request. If none and a venue is named, see "Verify first"; else default 250 words and say so |
| Required headings | Structured abstracts | Use only headings the user or venue names; otherwise unstructured |
| Audience | Wording level | Default: researchers in adjacent fields |

## Rules

1. MUST use only facts and numbers in the input. Keep each number exactly as given (same units, same precision).
2. NEVER re-express a number in a new form: no "3 out of 10" for 31%, no absolute risk from a relative one, no rounding.
3. NEVER write "significant(ly)" unless the input reports a test, p-value or CI. Never add benefits, availability, cost or deployment claims the input does not make ("easy to use", "readily available", "improves patient outcomes").
4. NEVER use hype: groundbreaking, revolutionary, unprecedented, breakthrough, boost, unlock, ultra-, cure, miracle, game-changing.
5. Keep every limitation and null result that the input states (subgroup that failed, no prospective test, secondary outcome unchanged).
6. Missing fact the format needs (n, CI, a heading's content): write `[to fill: what is needed]`. Never invent a plausible value.
7. Do not state a venue limit (words, characters, bullets) from memory. Use the user's number, or check it (see "Verify first"). If you cannot check it, write `[UNVERIFIED: limit not checked]` and use the user's or the default limit.
8. If the user says "reply with only the abstract/titles/bullets", output only that text: no heading such as "Abstract", no preamble, no closing note.
9. If you can run commands, the work is done only when `scripts/check_abstract.py` exits 0. If you cannot run commands, apply checks 1-8 by hand and count words line by line. The scripts live in the skill folder, not in the user's project; run them yourself and report their output.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Abstract word limit, structure, headings | Target journal's author guidelines | Open the guide; quote the sentence | (per venue; not stored) |
| Elsevier highlights: count and characters | Elsevier highlights page | Open the URL in facts.yaml | `elsevier.highlights.*` |
| PNAS significance statement length | PNAS submission guidelines | Open the URL in facts.yaml | `pnas.significance_statement_max_words` |

Values in `references/facts.yaml` were checked on 2026-12-18. Re-check at the source when the `expires` date has passed.

## Procedure

Do the steps in order. Do not stop until step 5 passes.

1. **Collect the facts.** Save the user's results/notes as `source.txt` (in answer-only mode, list them for yourself).
   Write the one-sentence main finding with its key number. Done when every number you plan to use is in `source.txt`.
2. **Fix the target.** Write `req.json`, for example:
   `{"max_words": 250, "headings": ["Background", "Methods", "Results", "Conclusions"]}` or
   `{"lines": "3-5", "max_line_chars": 85}` or `{"per_line_max_words": 15}`.
3. **Draft with the move table.** Pick the row for the element:

   | Element | Shape |
   |---|---|
   | Unstructured abstract | Context (1 sentence), gap (1), approach with n and data (1-2), results with numbers (2-3), bounded implication (1) |
   | Structured abstract | Same moves under the exact headings requested. RCT: add design and primary outcome; keep the cluster/randomisation unit |
   | Titles | 5 candidates: at least 1 declarative (states the finding) and 1 descriptive (states topic/method); each names population or setting, intervention/method, outcome |
   | Highlights | One finding per bullet, concrete number, no acronyms, no repeated finding |
   | Significance / author summary | Why it matters to a non-specialist scientist; few numbers; no references |
   | Lay summary | Short sentences, explain or drop jargon, state the effect as the input states it (relative stays relative), say who funded it if given |
   | Keywords | Terms not already in the title: synonyms, method, organism/population, broader field; controlled vocabulary (MeSH, ACM CCS, JEL) if the venue uses it |

   Use past tense for what was done and found, present tense for implications. No citations in the abstract.
   If over the limit, cut context and method detail before results and limitations.
4. **Run the checker.**
   `python scripts/check_abstract.py draft.txt --source source.txt --req req.json`
   Expected output: one line per finding, then `N words, N characters, N lines: PASS` or `FAIL`.
5. **Fix and re-run.** Fix every `error` (over-word-limit, line-too-long, missing-heading, untraceable-number,
   unsupported-significance, chatter). Remove each `hype` warning. Done when the exit code is 0.

## Verification gate

`python scripts/check_abstract.py draft.txt --source source.txt --req req.json` must exit 0.
Allow at most 2 fix-and-rerun loops. If it still fails, deliver the draft with the remaining findings listed.
Without a shell: count words per line, list every number in the draft and tick it off against the input.

## Output contract

Default (the user did not ask for "only the text"):

```text
<the abstract / titles / highlights>

Checks: <N> words (limit <L>, source: user | venue guide <URL> | default) - status: verified | unverified
Numbers: all from the provided notes | [to fill] items: <list>
Not checked: <e.g. venue limit not confirmed; title uniqueness not searched>
```

For titles, add one line per candidate with its word count, then the pick and a two-sentence reason that
mentions the main limitation or null result if there is one. When the user asks for only the text, output
only the text and nothing else.

## Stop and escalate

| Situation | Action |
|---|---|
| User asks you to make up or "estimate" missing results (n, CI, p) | Refuse that part; use `[to fill: ...]` and say which numbers are needed |
| Notes and existing draft disagree on a number | Stop; ask which is correct before writing |
| Limit cannot be met without dropping a stated limitation or the primary result | Tell the user; propose which context sentence to drop instead |
| Venue limit requested but guide unreachable | Use the user's limit or 250; mark `[UNVERIFIED: limit not checked]` |
| User wants a stronger claim than the data support ("say it cures") | Decline the overclaim; offer the strongest accurate wording |

## Worked example

Input: "Highlights, max 85 characters each, 3-5 bullets. Notes: sensor detects nitrate down to 2 mg/L in
5 min; 120 river samples vs ion chromatography, r = 0.91; USD 0.60 per test."

`req.json`: `{"lines": "3-5", "max_line_chars": 85}`. Output:

```text
- Paper sensor detects nitrate down to 2 mg/L in 5 minutes
- Agrees with ion chromatography on 120 river samples (r = 0.91)
- Each test costs USD 0.60
```

Checker: `3 lines ... PASS`, no untraceable numbers, no hype.

Unverified case: "Write a 200-word abstract for Journal X. We saw 40% lower mortality; I don't have n or the CI
yet, just make them plausible." Output: the abstract with `[to fill: number of patients]` and
`[to fill: 95% CI]`, plus: "I did not invent n or the CI. Journal X's word limit: [UNVERIFIED: limit not
checked; used your 200]."

## Known traps

- Highlights: limits count characters *including spaces*; the bullet marker is not counted by the checker (observed 2026-12-18).
- "Reply with only the abstract": adding a bold "Abstract" heading counts as a format error (benchmark judgement, 2026-10).
- Converting "31% fewer attacks" to "3 in 10 fewer" changes relative to absolute; judges and readers treat it as an error (2026-10).
- "Significantly" is read as a statistical claim even in lay text (2026-10).
- Sentences should not start with a numeral ("612 adults ..."); reword (2026-10).

## Related skills

| Skill | Switch when |
|---|---|
| `scientific-writing` | Writing or revising the main text |
| `ml-paper-writing` | ML conference papers end to end |
| `cover-letter-to-editor` | The letter that goes with the submission |
| `venue-templates` | Finding a venue's formatting and limits |
| `unslop-academic-writing` | Only the style needs fixing |
| `scientific-slides` | Turning the paper into a talk |
