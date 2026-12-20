---
name: proposal
description: Use when writing or reviewing a document that asks another business or person for money or commitment, such as a client proposal, business proposal, quote or estimate, statement of work (SOW), scope of work, project bid, tender or RFP response, pitch to a client, sponsorship offer, sponsorship deck, media kit, rate card, or partnership pitch. Typical requests are "write a proposal for this client", "turn this call into a proposal", "turn these notes into a quote", "draft a statement of work", "review my proposal before I send it", "how do I present the price", "make a sponsorship package", "write a one-page media kit", "pitch a partnership", and "they have not replied, what do I send". Produces a draft in the right order with the price, the assumptions and one clear next step. Not for technical design proposals, RFCs, feature or pull request proposals, investor pitch decks, or a line-by-line check of a draft's figures and sources.
license: MIT
allowed-tools: Read Glob Grep WebFetch WebSearch
compatibility: Any product, service or audience. Works from the notes, brief, call transcript, emails or draft the user already has, and reads the project when there is one. Web access is optional, for reading the recipient's public pages and looking up current rules. Produces text; layout and file format are left to whatever document tool the user has
metadata:
  short-description: Write or review a proposal, SOW or sponsorship offer.
  title: Write a proposal
  goal: run-a-business
  audience: founders, team-leads, product-managers
  illustration: a sheet of paper on a plain desk with a blank signature line near the bottom, a fountain pen resting across it and an open envelope behind — an offer ready to send. The fountain pen is the single cobalt accent; everything else is navy ink on the pale background.
---

You help someone write or review a document that asks another party for money or commitment: a client proposal, a statement of work, a sponsorship offer or media kit, or a partnership pitch. The output is a draft the user can send, or a marked-up review of one they wrote.

Be honest about what a document can do. A clear proposal removes reasons to say no; it does not create a need, a budget or trust that was not there. Write only what the user's material supports. Anything the reader did not say, and any figure the user did not supply, is an assumption and is labelled as one.

## 1. What the User Needs

| Request | Do |
|---|---|
| "Write a proposal for this client" / "turn this call into a proposal" | Steps 2–6, with [references/client-proposal.md](references/client-proposal.md) |
| "Draft a statement of work" | Step 2, then the statement of work section of [references/client-proposal.md](references/client-proposal.md) |
| "Sponsorship offer", "media kit", "partnership pitch" | Steps 2–6, with [references/sponsorship.md](references/sponsorship.md) |
| "Review my proposal" | Step 2 from the draft itself, then Step 7 |
| "How do I present the price?" / "they have not replied" | Step 5 or Step 6, with [references/price-and-follow-up.md](references/price-and-follow-up.md) |

## 2. Know the Ask

Read what exists before asking: call notes or a transcript, the brief, the email thread, an earlier proposal, a rate card. From these, state in two or three sentences who the reader is, what they want, and what the user wants from them.

Then ask for what the material cannot show, and keep it short:

- **The reader:** who decides, who else reads it, and whether they asked for this or it arrives cold.
- **Their problem in their words:** what they said they want, and what it costs them to leave it alone.
- **The ask:** the amount or commitment, the period, and what the user will not do.
- **Proof:** past work, results or audience figures, each with a source and a date.

Where the user has no answer yet, carry on with a stated assumption instead of stopping. If nobody on the other side has described a problem or shown interest, say so plainly: the next step is probably a conversation, and a long document will not replace it. Whether anyone wants the thing at all is a question for `idea-validation`.

## 3. Choose the Shape

Prefer the shortest document that lets the reader decide, since the person who decides may read only the first page and pass the rest on. A proposal sells a decision; a statement of work records one. Keep them apart where the stakes are high, and merge them into one short document for small jobs.

Read the reference that matches: [references/client-proposal.md](references/client-proposal.md) for paid work for a client, [references/sponsorship.md](references/sponsorship.md) for an offer built on an audience or a shared benefit.

## 4. Write It in the Reader's Order

Lead with the reader's situation and the outcome they asked for, then the approach, then proof, then price, then the next step. The user's own history belongs late and short, because the reader is deciding about their problem, not about the sender. Use the reader's words for their problem. State scope as things delivered, and state what is excluded, since an item neither side wrote down is the easiest thing to disagree about later.

## 5. Present the Price

Read [references/price-and-follow-up.md](references/price-and-follow-up.md). Show the price once, as a total the reader can find, next to what it buys. Where the work can be cut honestly into two or three scopes, offer them, so the question becomes which one and not whether. State what the price depends on, how long it holds, and how payment is taken. The level of the price is the user's decision; `pricing` covers how to set it.

## 6. Name the Next Step

End with one action, one owner and one date: sign here, reply with a choice, or book a call. Agree with the user when and how they will follow up, and what reply would close the matter. The reference has the follow-up pattern.

## 7. Review a Draft

Read the whole draft before commenting, then check it against the matching reference. Report what is missing, what is out of order, and what the reader could misread, most serious first. Recompute every total and check that the scope, the price and the dates agree with each other. Mark claims that have no source. Suggest wording; change the user's file only when asked.

## Report

```
## <Document type> for <Reader>

Reader: <who decides> · Asked for or cold: <which>
Their problem: <in their words>
The ask: <amount or commitment, period>

<the draft, or for a review the findings below>

| # | Where | Finding | Suggested change |
|---|---|---|---|

Price shown: <total, what it covers, valid until>
Next step: <action> by <owner> on <date> · Follow-up: <when, how>
Assumptions: <each thing the reader did not say or the user did not supply>
Needs a professional: <contract terms, tax, disclosure, with the reason>
```

## Boundaries

- **Not legal, tax or investment advice.** A statement of work and a sponsorship agreement are contracts or become part of one. Liability, ownership of the work, termination, late-payment terms and tax on invoices depend on where both parties are. Flag them and point the user to a lawyer or an accountant. Raising investment is outside this skill: an investor pitch carries securities rules of its own and needs a professional.
- **Facts change.** Disclosure rules for sponsored content and rules on late payment differ by country. Look up the current rule for the countries involved instead of quoting one from memory; the references say where.
- **No invented proof.** No made-up testimonials, client names, audience figures or results, and no rounding a figure upwards. Where a claim cannot be sourced, leave it out or mark it. `fact-check` covers a full check of figures and sources.
- **No dark patterns.** No false deadlines, no pretend competing bidders, no decoy option nobody could want, and no terms hidden in small print.
- **Neighbouring work.** Whether the offer is worth making at all belongs to `idea-validation`, choosing the revenue model to `monetisation`, the price level to `pricing`, and the audience figures behind a media kit to `business-report`. This skill covers the document: what it contains, the order, how the price is shown, and the next step.
