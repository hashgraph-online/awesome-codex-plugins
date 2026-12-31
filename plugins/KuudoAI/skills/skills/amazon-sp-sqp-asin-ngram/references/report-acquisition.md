# Get Brand Analytics reports

Use this path when the seller needs fresh data. For an existing SQP export,
start with [scope and metrics](sqp-metrics.md). Use the connected provider's
instructions for authorization, request shapes and execution. All examples
are synthetic. Adapt the code to the client or implement the same checks
another way.

## 1. Fix the scope

Confirm the seller, one supported marketplace and the intended ASINs or brand
catalog. Both reports require the Brand Analytics role and Amazon Brand
Registry enrollment. On refusal, stop the affected requests. Name a missing
permission only if the error establishes it. Otherwise ask the seller to
check access and registration or supply an SQP export. Never substitute Ads
search terms.

Choose one complete `WEEK` (Sunday through Saturday), calendar `MONTH` or
calendar `QUARTER`. Use the same `marketplaceIds`, `dataStartTime`,
`dataEndTime` and `reportOptions.reportPeriod` on both reports. Use the
marketplace calendar and the provider's timestamp format. Keep the start
and end on the first and last days of that period.

Default to the latest week whose Saturday was at least seven calendar days
ago. This buffer allows for publication delays. On Saturday
2026-12-19 that gives 2026-12-06 through 2026-12-12. Never silently change a
requested period or combine overlapping periods.

## 2. Screen the catalog

Request `GET_BRAND_ANALYTICS_SEARCH_CATALOG_PERFORMANCE_REPORT` once.
For a catalog scan, omit the optional plural `asins`. A weekly request
uses these report options.

```json
{"reportPeriod": "WEEK"}
```

Use the [job lifecycle](#job-lifecycle) below. Check the document scope.
Read `dataByAsin[]` and keep one matching row per ASIN. Reconcile duplicate
or conflicting counts before filtering. Keep the counts alongside the ASIN.

- For a broad scan, start with `impressionData.impressionCount > 100`.
  This is an adjustable analyst default. Report the rule, total returned,
  number excluded and number selected. Missing counts are unknown, not zero.
  Do not silently exclude explicitly requested ASINs or assume an absent
  catalog row proves no activity.
- For listing comparisons, prioritize candidates using
  `clickData.clickCount` and `purchaseData.purchaseCount` too. Two disjoint
  cohorts at the [default gates](theme-analysis.md#gates-and-uncertainty)
  need at least 40 clicks and 10 purchases combined. These totals are a
  screening signal only. SQP may cover far fewer events. State any additional
  filters and exclusions. Keep requested descriptive analysis available
  regardless of volume.
- If no candidates remain, report why and offer a wider period or adjusted
  screen. Do not submit an empty batch.

## 3. Batch the query reports

Request `GET_BRAND_ANALYTICS_SEARCH_QUERY_PERFORMANCE_REPORT` once per
batch. Its required singular `asin` is a space-separated string of at most
200 characters **including spaces**. Preserve the batch-to-ASIN mapping.

```json
{"reportPeriod": "WEEK", "asin": "B000000001 B000000002"}
```

Example for validated, ten-character ASINs. Deduplicate in input order.
Eighteen IDs occupy 197 characters. Thirty-seven distinct IDs need three
jobs of 18, 18 and 1.

```python
def sqp_batches(asins):
    ids = list(dict.fromkeys(asins))
    if any(not isinstance(a, str) or len(a) != 10 or
           not a.isascii() or not a.isalnum() for a in ids):
        raise ValueError("Check the ASIN list before submitting any jobs")
    return [" ".join(ids[i:i+18]) for i in range(0, len(ids), 18)]
```

## Job lifecycle

Apply to the catalog and each query batch independently.

1. Check for an existing matching job by seller, marketplace, period, dates,
   report type and ASIN set. Reuse its result or resume polling. Save each
   new report ID immediately with that scope, status and batch membership.
   If submission times out, check for an existing job before retrying.
2. Poll with backoff while `IN_QUEUE` or `IN_PROGRESS`. If interrupted,
   retain IDs for the next turn. Record `CANCELLED` or `FATAL` separately.
   Neither establishes an empty query result.
3. On `DONE`, obtain the document by its `reportDocumentId` when ready to
   download. Fetch the signed URL immediately on the client. It expires
   after five minutes. On expiry, request a fresh URL for the same document.
   Never save or display signed URLs. If client download is unavailable,
   request the file or arrange a client handoff.
4. Decompress when `compressionAlgorithm` is `GZIP`, then parse JSON.
   Check report type, marketplace, dates, period and batch against the
   saved scope. A missing document, malformed array or scope mismatch is
   unresolved. Retain successful batches and identify incomplete coverage.

## 4. Reconcile before analyzing

Compare each valid batch's `dataByAsin[]` to its requested ASINs. Separate
returned ASINs, requested ASINs with **no SQP queries reported**, unexpected
ASINs and unresolved jobs. A valid empty array means no queries reported for
the whole batch. Never invent zero-event rows. Investigate unexpected ASINs
before including any affected data.

For each returned ASIN, deduplicate queries within scope, then divide the
sum of `impressionData.asinImpressionCount` by its matching catalog
`impressionData.impressionCount`. Report both counts and the percentage.
For example, 2,580 of 7,481 is 34.5% coverage. These queries describe part
of the product's search activity. A missing or zero denominator, incomplete
counts or no reported rows leaves coverage unavailable. Flag ratios above
100% for reconciliation.

For a combined coverage figure, divide summed numerators by summed
denominators for **the same matched ASIN set**. Name the set and explain
exclusions. Never average percentages or add market totals repeated across
ASINs. If weekly query volume is thin, give the descriptive findings and
offer a complete month or quarter before proposing an edit.
