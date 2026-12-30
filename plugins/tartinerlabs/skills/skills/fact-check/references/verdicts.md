# Verdicts and mark-up

The scale used for each claim, and the format of the marked-up list. One scale used the same way throughout lets the author see at a glance what needs work.

## The scale

| Verdict | Means | Needs |
|---|---|---|
| **Confirmed** | Recomputed from the data, or read in the source, and it matches | The working, or a quotation with link and date read |
| **Corrected** | The claim is wrong and the right value is known | The working or the source, and the corrected wording |
| **Imprecise** | Roughly right, but the wording, rounding, unit, period, or scope could mislead | What a reader might wrongly take from it, and tighter wording |
| **Unsupported** | No source is given, the source given does not say this, or the draft contradicts itself and the right value is not known | What was looked for and where, or which figures disagree |
| **Unverifiable** | A source or dataset exists, or the author says it does, but it could not be opened or obtained | What blocked the check, and what the author could supply |
| **Not checked** | Outside the agreed scope, or left for lack of time | Why, so that it is not mistaken for a pass |

Choosing between them:

- **Confirmed needs evidence in hand.** Plausible, familiar, or widely repeated is not confirmed. A figure derived from other numbers in the draft (a total, a percentage, a difference) can be Confirmed with the basis "internal consistency only" when the sum holds. That confirms the sum alone. The numbers it was built from are separate claims with their own verdicts, usually Unverifiable until the data is seen, and the report's count line says how many confirmations rest on this weaker footing.
- **Corrected needs the right answer.** If the claim is clearly wrong but the right value is not known, use Unsupported and say what is wrong with it.
- **Imprecise is for true statements that mislead.** A percentage where points were meant, a stale figure given as current, a figure for one group applied to all.
- **Unsupported and Unverifiable are different.** The first says the evidence is missing or does not match. The second says the check could not reach it. Do not merge them; the author's next step differs.

## The basis

Beside each verdict, state what it rests on. This is what stops a tidy list from claiming more than it knows.

| Basis | Meaning |
|---|---|
| **Recomputed from data** | Worked out again from the underlying file or export |
| **Read in source** | The cited page or document was opened and the passage found |
| **Internal consistency only** | The draft's own numbers agree with each other; the inputs were not seen |
| **Author's word** | The author stated it and nothing was available to check it against |

A claim that rests on the author's word is reported as Unverifiable, with a note of what the author said.

## Priority

Not every finding matters equally. Mark each finding that is not Confirmed with one of three levels, and lead the report with the first.

- **Fix before sending.** The error changes a conclusion, a decision, or a price; concerns a named person or company; or would embarrass the author if a reader spotted it.
- **Should fix.** Wrong or misleading, but the argument survives.
- **Minor.** Rounding, formatting, a relative date, a link that could be more specific.

Priority is a judgement about the reader and the stakes. Say what it was based on if it is not obvious, and let the author overrule it.

## The mark-up

Give each claim an ID in document order (C1, C2, and so on) and keep the IDs stable if the draft is checked again, so a second pass can refer to the first.

One finding, in full:

```
[C7] Section "Results", paragraph 2
Claim:     "<the sentence or figure exactly as written>"
Verdict:   Corrected · Priority: fix before sending
Basis:     Recomputed from data
Evidence:  <inputs with their location> → <formula in words> → <result>
Suggested: "<the corrected sentence>"
Note:      <where else in the draft the same figure appears>
```

For a sourced claim, the evidence line carries the source instead:

```
Evidence:  "<short quotation from the source>" (<publisher>, <title>, <date of data>), <URL>, read <date>
```

Keep quotations short: enough to show the match, not a copy of the page.

In the summary table, one row per claim:

```
| ID | Location | Claim | Verdict | Basis | Priority | Note |
|---|---|---|---|---|---|---|
| C1 | Summary, line 2 | "<short form>" | Confirmed | Recomputed from data | | |
| C2 | Summary, line 3 | "<short form>" | Imprecise | Read in source | Should fix | Source figure is for one country |
```

Confirmed claims stay in the table. A list of problems alone does not show what was checked and passed, and the author needs both.

## Inline mark-up, when asked

Some authors prefer the findings placed in the draft. Do this only on request, and in a copy or as comments where the format allows, so the original stays intact. Put the ID and verdict straight after the claim and keep the detail in the list:

```
Sign-ups rose 40% in the quarter [C4: corrected, see list].
```

Use the comment or suggestion feature of the document format where there is one. Otherwise use a marker that is easy to search for and remove.

## Applying corrections, when asked

- Change only what the author approved, by ID.
- Make the smallest edit that fixes the claim, and leave the author's voice alone.
- Fix every repeat of a corrected figure, including summaries, captions, and chart labels, and list each place changed.
- Where a correction changes a conclusion ("growth" becomes "decline"), stop at the figure and tell the author the sentence around it needs their decision.
- Afterwards, give a short list of changes: ID, location, before, after.

## Checking again

When a revised draft comes back, check the claims that changed and any new ones, and say that the rest were carried over from the earlier pass with its date. Sources read some time ago may have changed; reopen the ones behind the claims that matter most.
