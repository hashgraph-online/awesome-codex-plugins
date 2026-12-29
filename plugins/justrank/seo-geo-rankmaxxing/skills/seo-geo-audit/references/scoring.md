# Scoring

## Weights

| Category | Weight |
|---|---|
| Indexing | 18 |
| AI access | 14 |
| Rendering | 12 |
| Structured data | 10 |
| On-page | 12 |
| Performance | 10 |
| Security | 6 |
| Entity | 8 |
| Citability (includes agent readiness) | 10 |

The nine weights sum to 100. Ecommerce, Local and International add 10 each when they apply; then
rescale the total back to 100.

## Category score

Each check in a category is pass (1), partial (0.5) or fail (0). Category score = average times
its weight. A problem on one template counts once, as partial or fail by how many pages it hits.

A check or a whole category marked "not checked" leaves both the points and the maximum. Final
score = points earned / maximum checked, times 100, rounded. List what was not checked.

## Caps and stops

- Blocked by WAF for a normal browser request: give no score. Report the block.
- Home page `noindex`, or robots.txt blocking all search engines: score at most 30.
- Content invisible without JavaScript: content checks (on-page text, citability) are "not checked",
  Rendering is 0, score at most 50.

## Priorities

- P1: stops indexing, crawling or reading of content.
- P2: clearly limits ranking, citation or conversion.
- P3: polish.
