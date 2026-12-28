# Search phrase analysis

## Descriptive pass

Start with [validated counts](sqp-metrics.md). Use a single marketplace,
period, date range and ASIN at a time. Apply all corrections before deriving
any results. Deduplicate repeated imports by scope and normalized full
query. Resolve conflicting duplicates and same-stage ASIN counts exceeding
market counts before comparing. Continue unaffected scopes separately.
Require consistent market counts and query volume for the same query across
ASINs, but never add those repeated benchmarks.

Include **all valid rows**, regardless of relevance. Keep original queries
and meaningful constraints such as size, negation and model numbers.
Generate contiguous one-, two- and three-word groups. Count each query once
per group even if a word repeats. For languages without whitespace word
boundaries, use appropriate segmentation. Keep membership IDs and collapse
identical memberships into aliases for display.

Sum counts before dividing. Compare each group's product and market on
exactly the same queries. Compute overall reach from the union of rows.
Groups overlap, so adding group totals double counts traffic. Flag missing
counts rather than silently dropping members from one side of a comparison.

## Optional Python example

Adapt or replace this example. It consumes deduplicated SQP `dataByAsin`
rows for **one validated scope**. It uses raw counts without product labels.
For instance, a row for “garage hooks” can have 377 ASIN impressions, 9
clicks and 0 purchases. Keep “hooks” and “garage hooks” as overlapping
views of that row. Zero purchases on nine clicks leaves substantial
uncertainty about conversion.

```python
from collections import defaultdict
from math import sqrt
from unicodedata import normalize

def ratio(n, d):
    return n / d if n is not None and d else None

def interval(k, n, z=1.959963984540054):
    if k is None or not n or k > n:
        return None
    p = k / n
    center = p + z*z/(2*n)
    half = z * sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((center-half)/(1+z*z/n), (center+half)/(1+z*z/n))

def funnel(rows):
    def total(section, key):
        values = [(row.get(section) or {}).get(key) for row in rows]
        return sum(values) if values and None not in values else None

    counts = {}
    for stage in ("Impression", "Click", "CartAdd", "Purchase"):
        section = stage[0].lower() + stage[1:] + "Data"
        market = "totalQuery" if stage == "Impression" else "total"
        a = total(section, "asin" + stage + "Count")
        m = total(section, market + stage + "Count")
        counts[stage] = (a, m, ratio(a, m))
    impressions, clicks, carts, purchases = (counts[key] for key in
        ("Impression", "Click", "CartAdd", "Purchase"))
    result = {"counts_and_share": counts,
              "asin_purchase_per_click_95": interval(purchases[0], clicks[0])}
    for i, scope in enumerate(("asin", "market")):
        result[scope] = {
            "ctr": ratio(clicks[i], impressions[i]),
            "cart_adds_per_click": ratio(carts[i], clicks[i]),
            "purchases_per_cart_add": ratio(purchases[i], carts[i]),
            "purchases_per_click": ratio(purchases[i], clicks[i]),
        }
    return result

def phrases(rows):
    groups = defaultdict(list)
    for row in rows:
        text = row["searchQueryData"]["searchQuery"]
        words = normalize("NFKC", text).casefold().split()
        for n in (1, 2, 3):
            grams = {" ".join(words[i:i+n]) for i in range(len(words)-n+1)}
            for gram in sorted(grams):
                groups[gram].append(row)
    return {gram: funnel(members) for gram, members in groups.items()}
```

Use `funnel(rows)` for the product and `phrases(rows)` for word groups.
Each stage tuple contains ASIN count, market count and calculated share
as a fraction. Format calculated fractions as percentages once. Keep missing
values and reasons in supporting records. For a one-off phrase, report the
underlying query without claiming recurrence.

## Before proposing a listing test

Only for a performance-driven edit, [assess the full queries](relevance-and-intent.md).
Keep the descriptive results intact. Recompute separately for compatible
exact and substitute slices. Preserve excluded and unknown members. A word
in common does not imply the same buyer need.

Compare the candidate group to the **disjoint remainder** of the same
relevance slice and scope. For each, compute ASIN purchases per click
divided by market purchases per click over those same queries. Alias only
groups with identical membership, exclusion sets and relevance. Keep
effective thresholds, source IDs and counts for [decision records](decision-records.md).

## Gates and uncertainty

| Configuration | Default | Meaning |
|---|---:|---|
| `minimum_market_impressions` | 200 | Sum of market query impressions over unique compatible members |
| `minimum_asin_clicks` | 20 | Pooled ASIN clicks |
| `minimum_queries` | 3 | Distinct queries for recurring-theme comparison |
| `minimum_asin_purchases` | 5 | ASIN purchases in each cohort; also require positive market clicks and purchases |
| `dominant_click_fraction` | 0.70 | Above this, recompute the theme without its leading query |
| `maximum_theme_index` | 0.80 | Candidate theme's ASIN/market purchase-per-click index at most this |
| `minimum_remainder_index` | 1.00 | Remainder's index at least this |

Volume requires both impressions and clicks. Theme and remainder must pass volume, recurrence and purchase gates for a localized-gap candidate. Pool thin rows before these tests. A dominant query requires the remaining theme to pass all gates and its index threshold; otherwise do not claim recurrence. Report offsetting winners/losers, not just aggregate weakness. Broad weakness in theme and remainder, or no valid remainder, does not establish a localized content problem.

In supporting output, retain 95% Wilson intervals for ASIN purchase-per-click in theme and remainder. For `p = purchases/clicks`, `z = 1.959963984540054`, center is `(p + z²/(2n))/(1+z²/n)` and half-width is `z*sqrt(p*(1-p)/n + z²/(4n²))/(1+z²/n)`. These are descriptive binomial approximations: SQP event counts do not establish independent click trials. They are unavailable for unknown counts, zero clicks or purchases exceeding clicks; retain valid event ratios and disclose that limitation. Never cap counts to force an interval.

In decision text, explain the practical consequence of uncertainty in everyday language: small purchase counts can make an apparent difference unstable, so the numbers alone do not establish a lasting problem or justify a rewrite. Keep interval values and whether they overlap in the supporting calculations; neither overlap nor non-overlap alone proves a reliable effect. Gates and intervals do not prove causation or justify a content edit without a verified gap. For the size fixture, 6/120 has an interval of 2.3–10.5%, and 12/120 has 5.8–16.7%: the edit is supported by missing confirmed dimensions, not established performance harm.

If interval calculations are unavailable, state the limitation. Keep descriptive findings even when comparison gates fail.
