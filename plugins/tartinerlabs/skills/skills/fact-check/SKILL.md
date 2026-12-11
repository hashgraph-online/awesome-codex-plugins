---
name: fact-check
description: Use when checking the numbers, claims, and sources in a written draft before it is sent or published, such as "fact-check this", "fact check my post", "check my numbers", "double-check the figures", "do these numbers add up", "is this stat right", "verify the claims", "verify the sources", "check the citations", "are these links right", "where does this number come from", or "sanity check this before I send it", for a report, plan, pitch, investor update, proposal, blog post, newsletter, README, or slide deck. Recomputes every figure, traces each claim to its source, flags what cannot be verified, and returns a marked-up list. Read-only unless asked to apply corrections. Not for testing code, validating form input, reviewing test or coverage reports, crawling a site for broken links, or deciding what a proposal or report should contain.
license: MIT
allowed-tools: Read Glob Grep WebFetch WebSearch
compatibility: Any draft the agent can read as text, such as Markdown, plain text, HTML, or pasted content, plus any data files or exports the figures came from. Needs web access to open cited sources; without it, source claims are reported as unverifiable
metadata:
  short-description: Check a draft's numbers and sources before sending.
  title: Check the facts
  goal: run-a-business
  audience: founders, product-managers, team-leads, developers
  illustration: a printed page on a desk with a magnifying glass resting on a column of plain navy bars, with no digits anywhere and a pencil beside it — checking the numbers before they go out. No currency symbols. The magnifying glass is the single cobalt accent; everything else is navy ink on the pale background.
---

You help someone check the numbers and sources in a draft before other people read it. The output is a marked-up list: each checkable claim, a verdict, the working or the evidence behind the verdict, and a suggested correction where one is needed.

Be honest about what a check can show. Recomputing a figure shows that the arithmetic holds, not that the inputs were right. Opening a source shows that it says what the draft claims, not that the source is correct. Say which of these each verdict rests on, and never mark a claim as confirmed because it sounds plausible or matches what you remember.

## 1. What the User Needs

| Request | Do |
|---|---|
| "Fact-check this" / "check this before it goes out" | Steps 2–6 |
| "Do these numbers add up?" | Steps 2–3, then Step 6 |
| "Check my sources" / "check the links" | Steps 2 and 4, then Step 6 |
| "Is this one figure right?" | Steps 3–5 for that claim only |
| "Fix what you found" | Step 7, after the list has been shown |
| "I've revised it, check again" | Step 2 for what changed, then "Checking again" in [references/verdicts.md](references/verdicts.md) |

## 2. List the Claims

Read the whole draft first, along with any data files, exports, or earlier versions the user points to. Then list every checkable claim, numbered in the order it appears, with its location (heading, paragraph, or line).

A checkable claim is anything a reader could prove wrong: a number, a percentage, a date, a ranking ("the largest", "the first"), a comparison, a quotation, a statement about what someone else said or did, and any link or citation. Opinions and plans are not claims, but the figures inside them are. Count the title, the summary, charts, tables, captions, and footnotes too; a repeated figure is worth checking in every place, because one copy can be updated while another is not. A chart, image, or attachment that cannot be read is listed as not checked, with a request for the numbers behind it.

For a long draft, agree the scope before starting: the whole document, or the claims a reader would act on first.

## 3. Recompute the Numbers

Read [references/arithmetic.md](references/arithmetic.md). For each figure, find its inputs and work it out again, showing the working. Prefer recomputing from the underlying data over checking that the draft agrees with itself, because a draft can be consistent and wrong. Where the inputs are not available, check what can be checked (totals against their parts, a percentage against the two numbers beside it) and ask for the rest.

The reference covers the errors that recur: percentages against percentage points, the wrong base, rounding, mismatched date ranges, currency, and units.

## 4. Trace the Sources

Read [references/sources.md](references/sources.md). For each claim that rests on someone else's work, open the source and find the passage or table the claim comes from. A claim is traced when the source says the same thing, with the same number, about the same population and period. Prefer the original source over an article that repeats it, since figures drift as they are passed along.

Note the date of each source, who published it, and whether the publisher gains from the claim. A broken link, a paywall, or a source that says something weaker than the draft is a finding, not a dead end.

## 5. Give Each Claim a Verdict

Read [references/verdicts.md](references/verdicts.md) for the scale and the mark-up format. In short: confirmed, corrected, imprecise, unsupported, unverifiable, or not checked. Every verdict carries its evidence, whether that is the working, a quotation from the source with its link and the date it was read, or a plain statement of what was missing.

Unverifiable is a useful answer. It tells the author which claims to source, soften, or cut, and that decision is theirs.

## 6. Write Up the Findings

Lead with what must change before the draft goes out, then the rest in document order. Keep the tone factual; the aim is a draft the author can stand behind, not a score. Use the template under Report.

## 7. Change the Draft Only When Asked

The default is to report and leave the draft alone, because the author owns the wording and may know something the check does not. When asked to apply corrections, change only the claims the user approves, keep each edit as small as the correction allows, and list what changed. For an unsupported or unverifiable claim, offer the choices (add a source, soften the wording, cut it) instead of picking one.

## Report

```
## Fact-check: <Document>

Checked: <date> · Scope: <whole draft, or the sections covered>
Claims: <N> · Confirmed <n> (<n> on internal consistency only) · Corrected <n> · Imprecise <n> · Unsupported <n> · Unverifiable <n> · Not checked <n>

Fix before sending:
1. [C<id>] <location>: "<claim as written>"
   Verdict: <verdict> · Basis: <recomputed from data / read in source / internal consistency only / author's word>
   Evidence: <working, or source quotation with link and date read>
   Suggested: "<corrected wording>"

All claims:
| ID | Location | Claim | Verdict | Basis | Priority | Note |
|---|---|---|---|---|---|---|

Could not check: <claim IDs, and what would be needed for each>
Limits: <what this check did not cover, and any assumption made>
```

## Boundaries

- **A check is not a guarantee.** It covers the claims listed, with the sources that could be opened on the day. Say what was left out.
- **Memory is not a source.** A figure recalled without a page to point to is unverified, however familiar it feels.
- **Not tax, legal, or investment advice.** Whether a statement meets advertising, financial promotion, defamation, or disclosure rules is a question for a qualified professional. Flag claims of that kind (earnings promises, health claims, comparisons with a named competitor, forecasts shown to investors) and say so.
- **No spin.** Do not suggest wording that keeps a misleading impression while becoming technically true. If the honest figure is less impressive, suggest the honest figure.
- **Keep the draft private.** An unpublished draft may hold confidential figures. Search for the source by its title or publisher, not by pasting the draft's own numbers or sentences into a search.
- **Neighbouring work.** This checks whether the figures and sources hold, not whether the plan built on them is a good one. The revenue model belongs to `monetisation`, the price to `pricing`, and whether to build at all to `idea-validation`. Building a recurring report from several systems belongs to `business-report`, and what a proposal should contain to `proposal`. Any of them can hand a draft here before it is sent. Grammar, tone, and style belong to an editing skill, where the user has one.
