# Competitive landscape

## Choose terms and the comparison set

Use supplied phrases as written. Ask for keywords only if the user wants a keyword comparison and the intended market is unclear. When the seller asks who competes with their product, look up that ASIN first. Search two or three derived terms, then add `similarItems` from `getCompetitiveSummary`. That list is short and can miss the category leader, so do not rely on it alone. Price up to about ten close matches, and read reviews for the seller's product and the top three rivals first, because lower-ranked products rarely have enough recent mentions to compare. Remove the product's own family from the rivals. Mention same-brand listings outside the family separately, since they can undercut the seller. Prefer rivals that match on size, pack and use over those that only rank well. Check that the connected account has an offer on the ASIN. If not, say so and ask which seller ID is theirs, because the featured price may not be their price. For an ASIN-led landscape, suggest terms from the local title, browse classification, item type keyword and product type. Record which were supplied and which were derived. Keep a suggested set small, usually a broad category, a product phrase and a distinguishing feature or size.

Preserve accents, scripts, meaningful hyphens and units. Remove a verified brand prefix only for a generic comparison. For example, “Acme Non-Stick Baking Sheet, 17 x 11 in” could yield “non-stick baking sheet” and “17 x 11 in baking sheet”. Keep “Küchenmesser” or “水筒” intact in their markets. Never substitute an English internal product type for a local shopping phrase without labeling it.

## Sample the catalog

1. Use `searchCatalogItems` v2022-04-01 for one phrase per request, with `keywords: [phrase]`, one `marketplaceIds` entry, `pageSize: 20` and `includedData` of `summaries`, `salesRanks`, `productTypes` and `relationships`. Keep identifiers out of this search. Use `keywordsLocale` if needed. Apply brand or classification filters only for a scoped question and record them.
2. Label `numberOfResults` and brand and classification refinement counts as estimated catalog matches. A term can span categories. Check the returned classifications before grouping. Do not add overlapping keyword counts, assume refinement counts are exhaustive or use them to estimate units sold.
3. Start with the first page. For deeper coverage pass `pagination.nextToken` as `pageToken` with the other parameters unchanged until the requested depth, exhaustion or the 1,000-result limit. Record the actual rows examined and whether the search stopped early. An absent ASIN is “not observed in the first N results examined”. Avoid assigning it a rank.
4. Keep one row per keyword and observed position with the ASIN, category, brand and comparable rank. Count positions across pages from actual rows seen. Catalog order can differ from retail search results. Label first-page products as sampled matches. A lower numerical sales rank within a comparable category is a separate observation.
5. Group ASINs by the `VARIATION` parent in `relationships`, ignoring `PACKAGE_HIERARCHY`. Siblings often fill several positions with one shared rank. Choose one child per family for the shortlist, usually the pack or size closest to the seller's product, and note the siblings it stands for.
6. Pool unique ASINs for enrichment while preserving each occurrence for position metrics. For a price or seller comparison use the [product snapshot](product-research.md) on the requested leaders. If no shortlist was specified and the pool is large, show the sample and agree on a bounded selection before deeper calls. Keep missing offers visible in the denominator for coverage.
7. When category definitions matter, `searchDefinitionsProductTypes` takes `marketplaceIds` and either `keywords` or `itemName`. It may suggest multiple product types or none. Validate against the products and browse nodes actually returned. Use [customer feedback](customer-feedback.md) for recurring complaints within the relevant category.

## Calculate and report

- Brand presence = positions occupied by the brand / all observed positions. Keep unknown brands visible. For 3 positions out of 12 and 2 out of 8, pooled presence is 5/20 or 25%. Report missing pages or filtered rows.
- Relevant competitors = families left after removing results that do not match the phrase, such as another material or a personalized gift. Add `attributes` to `includedData` when the title does not settle it. List what was removed and why. If asked for “real competitors”, give brands and product families.
- A family can also mix uses, such as pastry mats and oven liners sharing one rank. Say so beside the rank.
- One browse node can mix uses, such as oven liners and pastry mats. Split them when that changes who the seller really competes with.
- “Who leads” has two answers: the best shared sales rank and the most positions. Give both.
- To pick “top” products, order by a sales rank they all share, usually the display group rank, and say so.
- Family count = distinct variation parents, plus ASINs with no parent. Report it beside the position count, such as “20 positions, 15 product families”.
- Product recurrence = distinct sampled terms containing the ASIN / terms successfully sampled. Count one occurrence per term here. Report failed terms separately.
- For seller coverage, count distinct products with that seller featured in a defined segment over products with a known winner in that segment. Give the known-winner count over the full shortlist too. Multiple segments can have different winners.
- If asked about market size, separate observable assortment, prices and concentration from unavailable demand or revenue. State what additional evidence would be needed. Never convert match counts or category ranks into sales.
