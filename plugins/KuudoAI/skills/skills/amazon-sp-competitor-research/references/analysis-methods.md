# Planning and comparison methods

## Plan only the necessary reads

Deduplicate requested identifiers within a marketplace and preserve their original order for reporting. Keep search occurrences before pooling unique products. Resolve codes and variation parents before scheduling slower checks. For a large run, share an estimated call count, the slowest operations and the choice of a smaller shortlist. State any assumptions about pages, products, audience and price scenarios.

| Work | Approximate requests before retries |
| --- | --- |
| Identifier lookup | Round up identifiers / 20 separately for each type. Allow for extra pages. |
| Keyword discovery | One request per term per page. Stop at the last token. |
| Offer samples | Round up unique products / 20 for each audience and condition. |
| Segmented or reference pricing | Round up selected products / 20. Skip when ordinary offer results suffice. |
| Feedback | One per selected child or distinct node per requested operation. |
| Fees | Round up distinct price and channel scenarios / 20. |
| Restrictions and FBA preview | One per shortlisted ASIN for each requested check. |
| Prep | Round up ASINs / 50 per destination. |

For optional checks the example counts review and return topics together per node. Adjust for any skipped operations and add extra calls for code resolution, node discovery or product definitions when needed.

Use the provider's current block limit. Subtract identity, marketplace and any other setup calls required in **each** block. Divide planned data calls by the remaining capacity and round up for a lower bound. Discovery, dependent steps and retries can require additional blocks. Recheck the plan after resolving codes or pooling search hits.

The optional [planning example](../scripts/plan_run.py) takes counts and prints JSON with no network or file access. For a full product snapshot use `--asins 40 --summary`. For a keyword landscape use `--keywords 3 --pages 1 --leaders 12`, where leaders are distinct additional products after pooling. Omit `--leaders` to model the upper bound of 20 new matches per page. Use zero for discovery alone. The estimate includes catalog lookup for direct ASINs and offer batches for all selected products. A price-only question can omit catalog lookup with `--offers-only`. Add only selected optional checks. Use `--block-limit` and `--setup-calls` together when the host's budget is known.

Per-operation wait estimates assume an unused initial burst and default rates. Five competitive-summary requests at 0.033 requests per second with burst one imply about 121 seconds of throttling delay. Actual elapsed time depends on shared quotas, response latency and scheduling. Use the current response limits when available.

## Recover without losing successful observations

- Save compact progress in the available session context with scope, operation, inputs, completed keys and outstanding pages. If a background operation is pending, resume it before submitting another request.
- Check each batch member's status and returned key. Retry only transient failed items with bounded backoff, honoring any retry interval. After repeated throttling, stop that section and report the remaining keys. Do not retry invalid inputs or access denials unchanged.
- Distinguish a successful empty response from a denied, unavailable or failed read. A batch failure does not imply a product has no offers or reviews.

## Compare like with like

Use exact money arithmetic or minor currency units appropriate to the currency. Keep currencies, pack sizes, fulfillment, audience, quantity and conditions visible. Only normalize per unit with a verified pack count. State the reference and timestamp for each price comparison.

- Delivered price = item price + buyer shipping. A GBP 17 offer with GBP 4 shipping costs GBP 21 delivered, above GBP 20 with free shipping.
- Percent below reference = 100 × (reference − comparable price) / reference. Use a positive reference on the same basis. Distinguish was price from list price and competitive price.
- For superlatives recompute the sort or count over the measured set, preserve ties and disclose exclusions. Use N/A for missing values or undefined denominators.

## Product and seller links

Use the verified Amazon store domain for the marketplace. Build `https://www.{domain}/dp/{asin}` or `https://www.{domain}/sp?seller={sellerId}` only from verified alphanumeric identifiers. Keep plain IDs if the domain or identifier is uncertain. A seller profile link is a navigation aid and does not verify the operator's name.

| Store | Domain | Store | Domain |
| --- | --- | --- | --- |
| US | amazon.com | CA | amazon.ca |
| MX | amazon.com.mx | BR | amazon.com.br |
| UK | amazon.co.uk | IE | amazon.ie |
| DE | amazon.de | FR | amazon.fr |
| IT | amazon.it | ES | amazon.es |
| NL | amazon.nl | BE | amazon.com.be |
| SE | amazon.se | PL | amazon.pl |
| TR | amazon.com.tr | AE | amazon.ae |
| SA | amazon.sa | EG | amazon.eg |
| ZA | amazon.co.za | IN | amazon.in |
| JP | amazon.co.jp | AU | amazon.com.au |
| SG | amazon.sg | | |
