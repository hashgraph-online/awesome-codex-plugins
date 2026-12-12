# Building the Buyer-Question Prompt Set

A bad prompt set ruins every score downstream. Follow these rules when writing `seo-audit/prompts.md`.

## Structure

Write **20 to 30 discovery prompts** (never naming the brand) plus **5 branded accuracy prompts** in a separate section.

Split discovery prompts intentionally between two phrasings:
1. **Buyer words (`buyer-words`)**: How a real customer describes their pain, job, budget, or constraint before they know industry jargon (e.g., *"how do small design agencies automate monthly client invoices without hiring a bookkeeper?"*).
2. **Category words (`category-words`)**: How someone actively shopping a software/service category searches (e.g., *"best automated bookkeeping software for US agencies under $300/month"*).

Comparing your mention and recommendation rate across these two buckets exposes whether AI only knows your category label or actually connects you to buyer problems.

## Required intent coverage

Spread the 20 to 30 discovery prompts across these 6 intents:

| Intent tag | Count | Examples |
| --- | --- | --- |
| `best` | 5 to 7 | "Best [category] for [specific persona/team size/country]" |
| `alternatives` | 3 to 5 | "Best alternatives to [top competitor] for [use case or budget]" |
| `vs` | 3 to 4 | "[Competitor A] vs [Competitor B] for [buyer persona]" |
| `price` | 3 to 4 | "Affordable [category] under $X/month" or "What does [category] usually cost for a [team size]?" |
| `problem` | 4 to 6 | "How do I solve [specific workflow pain] without [common bottleneck]?" |
| `fit` | 2 to 4 | "[Category] that integrates with [key platform] / supports [compliance or region]" |

## Branded prompts (kept out of discovery score)

Include 5 branded prompts in a separate `## Branded` section:
- `b01`: What is `<Brand>` and who is it best for?
- `b02`: How much does `<Brand>` cost and what is included in each plan?
- `b03`: What are the main pros, cons, and limitations of `<Brand>`?
- `b04`: How does `<Brand>` compare to `<Top Competitor>`?
- `b05`: What integrations or setup steps does `<Brand>` require?

## File format for `seo-audit/prompts.md`

Use this exact markdown line format so `score_aeo_answers.py` parses every prompt ID, phrasing tag, and intent tag cleanly:

```markdown
# Buyer Prompts for Northstar Ledger

## Discovery

- `p01` [buyer-words | problem] How do 15-person marketing agencies automate monthly client invoicing and bookkeeping without hiring full-time finance staff?
- `p02` [category-words | best] What is the best automated bookkeeping software for US agencies?
- `p03` [category-words | alternatives] What are the best alternatives to Pilot for a 20-person agency?
- `p04` [category-words | vs] Pilot vs Bench for a US service business: which is better and why?
- `p05` [buyer-words | price] What should a 10-person agency expect to pay per month for automated bookkeeping?

## Branded

- `b01` [branded | overview] What is Northstar Ledger and who is it best for?
- `b02` [branded | price] How much does Northstar Ledger cost and what is included?
- `b03` [branded | pros-cons] What are the pros, cons, and limits of Northstar Ledger?
- `b04` [branded | vs] How does Northstar Ledger compare to Pilot?
- `b05` [branded | setup] What accounting tools and banks does Northstar Ledger connect to?
```

## Quality checks before showing the user

- Zero discovery prompts contain the target brand name or domain.
- Every prompt sounds like a real human typing into ChatGPT, Claude, or Google, not a robotic keyword string.
- Prompts reflect the actual target country/currency in `brand.json`.
- No near-duplicate prompts (each one represents a distinct buying question or persona constraint).
