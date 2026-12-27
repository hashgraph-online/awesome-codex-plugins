# Seller Central Business Reports

Inspect the actual CSV/XLSX headers, sheets and a bounded sample. Match the full label and confirm date range, currency, locale and grouping before calculation. A parent identifier on a child row is normal. Separate parent summary rows from child detail to avoid double counting.

## US English mapping examples reviewed 2026-12-20

These are examples for Detail Page Sales and Traffic by Child Item based on a [published field crosswalk](https://knowledge.powermyanalytics.com/application/sources/find-your-amazon-seller-central-fields-in-pma/). Exports vary by version and locale.

| Header | Meaning |
| --- | --- |
| `(Child) ASIN`, `(Parent) ASIN` | Product and parent identifiers |
| `Sessions - Total`, `Page Views - Total` | Counts, distinct from traffic share percentages |
| `Featured Offer Percentage` | Buy Box share. Check for alternate Buy Box labels. |
| `Unit Session Percentage` | Units per 100 sessions |
| `Ordered Product Sales`, `Units Ordered` | Sales amount and units |
| `Total Order Items` | Order items, distinct from units and unique orders |
| `Ordered Product Sales - B2B`, `Units Ordered - B2B` | Amazon Business subset when comparable |

For daily exports verify the `Date` column, local calendar and period granularity. Confirm whether rows are per date or per product per date. Preserve SKU and ASIN keys as text.

Parse currency symbols, locale-specific thousands and decimal separators, percent signs and accounting negatives in parentheses. Confirm ambiguous symbols such as $ against the reporting currency. Keep blanks unknown. Split mixed currencies and marketplaces before summing.
