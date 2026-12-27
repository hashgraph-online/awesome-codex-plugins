# Seller-facing answer patterns

Answer the specific question first. Use the fewest sections that explain the finding. Identify the marketplace, observation time and source (live Amazon snapshot or supplied evidence). Keep account identifiers and internal tool names out of seller-facing prose. Include the seller ID beside any attribution and link it when verified.

## Name the view first

Readers can't tell a keyword view from a product view by its tables, since both list ASINs and prices. Open every answer with a label line that states the focus, its exact subject, the marketplace and the date. Follow it with a title that repeats the subject. For a one-fact answer, the label line alone is enough.

| Focus | Use when the subject is | Label line | Title |
| --- | --- | --- | --- |
| Product | An ASIN, product code or named product | `**PRODUCT FOCUS** · B012345678 · Amazon US · 22 Dec 2026` | `# Who sells Acme Baking Mat, 2-pack (B012345678)` |
| Keyword | One or more search phrases or a niche | `**KEYWORD FOCUS** · “silicone baking mat” · Amazon US · 22 Dec 2026` | `# Competitors for “silicone baking mat”` |
| Market entry | Whether this account can sell a product, and its fees | `**MARKET ENTRY** · B012345678 · Amazon US · 22 Dec 2026` | `# Can you sell Acme Baking Mat, 2-pack (B012345678)?` |

Choose the focus from what the seller asked about, not from the operations used. “Who competes with my ASIN?” stays a product focus even though it searches keywords, so list those phrases under the title as “Rivals found by searching: …”. If a report needs both views, label it by the main question and start the other section's heading with its own focus, such as `## Keyword view: “silicone baking mat”`. Use the observation date for supplied data and add “supplied data” to the label line.

## Focused question

Illustrative answer for partial evidence:

> **PRODUCT FOCUS** · B012345678 · Amazon UK · 20 Dec 2026 · supplied data
>
> Seller S1 was featured for Prime shoppers at £19.99 delivered in the supplied Amazon UK snapshot on 20 December. The returned segment represents 70% of glance views. Other segments and the seller's identity remain unverified. Only a main thumbnail was visible, so the full image count is unknown.

## Product focus: comparison

Lead with the measured difference. For multiple products put the comparison table first, preserving input order. For a large set show totals, exceptions and a bounded table. Offer the full detail if useful.

| ASIN and variant | Category rank and node | Offers returned / total | Distinct sellers observed | Featured seller and segment | Delivered price and channel |
| --- | --- | --- | --- | --- | --- |
| Example child | 42 in one named node | 3 / 11 | 2 | S1, Prime | GBP 19.99, FBA |

For a single-product deep dive add requested attributes, observed creative, review topics, price references or keyword context. Label missing input codes and failed lookups. Keep category returns separate from product complaints.

## Keyword focus: landscape

Show the terms and their origin, estimated matches, actual page depth and mixed categories. Use one row per variation family with the representative child and sibling count. Compare recurring ASINs, brand presence, price band and featured sellers in the sample. Include denominators for positions, products with known prices and products with known winners. Give per-keyword findings before pooling. If the user wants demand or sales estimates, explain which evidence is missing.

## Market entry

Lead with whether this account can list the product. Separate seller-specific restrictions, FBA inbound status and destination-specific prep. For each scenario show local currency, listing price, buyer shipping, estimated fees and remainder before costs. State what to verify next for unresolved conditions. Keep observed competitor prices descriptive.
