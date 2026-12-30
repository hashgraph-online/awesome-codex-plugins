# Acquire and normalize Sales and Traffic

Both live routes require the Brand Analytics role. Use the authorized seller and one marketplace. On access denial, report the actual error and offer a Seller Central export. Ads data cannot replace seller traffic.

## Data Kiosk

Submit each needed selection as a separate query. Replace the illustrative US marketplace and dates with the confirmed scope. Use the same window for both. Trim fields to the question while keeping identifiers, dates, currency, denominators and any fields needed to validate the analysis.

```graphql
{
  analytics_salesAndTraffic_2024_04_24 {
    salesAndTrafficByDate(aggregateBy: DAY, marketplaceIds: ["ATVPDKIKX0DER"],
                          startDate: "2026-12-01", endDate: "2026-12-14") {
      marketplaceId startDate endDate
      sales {
        orderedProductSales { amount currencyCode }
        orderedProductSalesB2B { amount currencyCode }
        unitsOrdered unitsOrderedB2B totalOrderItems
      }
      traffic { sessions pageViews buyBoxPercentage unitSessionPercentage }
    }
  }
}
```

```graphql
{
  analytics_salesAndTraffic_2024_04_24 {
    salesAndTrafficByAsin(aggregateBy: CHILD, marketplaceIds: ["ATVPDKIKX0DER"],
                          startDate: "2026-12-01", endDate: "2026-12-14") {
      marketplaceId startDate endDate parentAsin childAsin
      sales {
        orderedProductSales { amount currencyCode }
        orderedProductSalesB2B { amount currencyCode }
        unitsOrdered unitsOrderedB2B totalOrderItems
      }
      traffic { sessions pageViews buyBoxPercentage unitSessionPercentage }
    }
  }
}
```

Both queries above require `marketplaceIds`. A child row covers the whole window. A null SKU is expected at CHILD. For SKU work request `aggregateBy: SKU`, select `sku` and retain that key. For individual ASIN trends use the dataset's `salesAndTrafficTrends` with `asinAggregation: CHILD`, `dateAggregation: DAY` and marketplace and child ASIN `filters` or a dated product export. Joining portfolio dates to period rankings cannot reconstruct an ASIN time series.

## Reports API

Request `GET_SALES_AND_TRAFFIC_REPORT` with the confirmed `marketplaceIds`, `dataStartTime` and `dataEndTime` as ISO timestamps covering the requested reporting days. Set `reportOptions` explicitly.

```json
{"dateGranularity":"DAY","asinGranularity":"CHILD"}
```

Choose PARENT or SKU for that requested grain. WEEK and MONTH can change the effective boundaries. Check returned dates and keep daily calculations off for those aggregations.

## Retrieve and check either result

1. Keep the job ID with scope and selection. Poll each existing job with backoff. Resume pending jobs by ID. On cancellation or failure report the affected view and diagnostic. Never count an unavailable view as empty or automatically submit duplicate jobs.
2. On completion, obtain the document for the result ID. Use a permitted download capability promptly. Keep signed URLs private. If a link expires, refresh document access with the existing ID. Use available verified views if another is blocked.
3. Process in memory. Reports indicates compression via `compressionAlgorithm`, Data Kiosk via HTTP `Content-Encoding`. Some clients already decode gzip. Decompress remaining gzip bytes (`1f 8b`) once before UTF-8 parsing. Never persist unencrypted query results, including temporary files.
4. Parse Reports as a JSON object and validate `reportSpecification` (type, marketplace, times and options) and both arrays. Parse Data Kiosk as one JSON object per nonblank line. Check the returned marketplace, dates, granularity, duplicate keys and currency against the request before combining views. Reject mismatched scopes. Report partial coverage and missing fields.
5. For DAY rows, compare the distinct reporting dates against the inclusive interval from `reportSpecification.dataStartTime` through `dataEndTime` or the Data Kiosk query's `startDate` through `endDate`. With compact inputs, verify the first and last dates, distinct day count and absence of duplicates. For example, January 2–3 alone cannot be reconciled with January 1–3 product totals, even though the two observed days are consecutive.

## Common views

Keep source, job IDs, dates, marketplace and grain alongside the rows. For Data Kiosk derive this metadata from the queries. Preserve nulls and distinguish omitted fields from zeros.

| View | Data Kiosk | Reports JSON |
| --- | --- | --- |
| Daily | `startDate`, `sales`, `traffic` | `salesAndTrafficByDate[]` with `date`, `salesByDate`, `trafficByDate` |
| Product | product identifiers, `sales`, `traffic` | `salesAndTrafficByAsin[]` with the same identifiers, `salesByAsin`, `trafficByAsin` |

Nested counts, percentages and money objects retain their names in the selections above. Use `orderedProductSales.amount` with its `currencyCode`. Buy Box and unit session percentages are already percentages. For matching views compare sums across sources if both were supplied. Never add them together.

For example, to reuse the Reports calculations on validated Data Kiosk DAY and CHILD rows in memory, map the two parsed iterables as follows. The synthetic specification describes the helper's input shape only. Preserve Data Kiosk provenance in the answer.

```python
def as_report(days, products, marketplace, start, end):
    return {
        "reportSpecification": {
            "reportType": "GET_SALES_AND_TRAFFIC_REPORT",
            "marketplaceIds": [marketplace],
            "dataStartTime": start, "dataEndTime": end,
            "reportOptions": {"dateGranularity": "DAY", "asinGranularity": "CHILD"},
        },
        "salesAndTrafficByDate": [
            {"date": r["startDate"], "salesByDate": r["sales"], "trafficByDate": r["traffic"]}
            for r in days
        ],
        "salesAndTrafficByAsin": [
            {"parentAsin": r["parentAsin"], "childAsin": r["childAsin"],
             "salesByAsin": r["sales"], "trafficByAsin": r["traffic"]}
            for r in products
        ],
    }
```

The [optional example](../scripts/compute_metrics.py) exposes `compute_metrics(report)` for complete selections like these. For a single view pass an empty array for the unused view and skip reconciliation. For partial field selections compute only supported measures. For a supplied plain or gzip Reports file, Python 3.10+ can print compact JSON with `python3 scripts/compute_metrics.py --input report.json`. Use `--input -` for standard input. Group the screened products by `buy_box_exposure` and evaluate positive shares against the stated baseline before inferring adequate exposure. Use `--metrics-out` only for an authorized fresh output path.

See Amazon's [query and download guide](https://developer-docs.amazon/sp-api/docs/request-and-filter-data-with-graphql), [GraphQL schema](https://github.com/amzn/selling-partner-api-models/blob/main/schemas/data-kiosk/analytics_salesAndTraffic_2024_04_24.graphql) and [Sales and Traffic Business Report](https://developer-docs.amazon/sp-api/docs/report-type-values-analytics#sales-and-traffic-business-report).
