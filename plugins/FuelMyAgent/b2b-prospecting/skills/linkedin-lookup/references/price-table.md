# Price table

This is the only price list for the plugin. Every skill works out costs from this file. Paths in this file are relative to the `linkedin-lookup` skill folder; the other skills read it as `../linkedin-lookup/references/price-table.md`. The prices are Apify Store pay-per-event prices on the FREE tier, read from each Actor's public Apify API record on 2026-12-31. All Actors belong to Apify user `muhammadafzal`.

Paid Apify plans pay less per row. On the top tiers (GOLD and above) that is about 20 percent less for five Actors and about 36 percent less for the disposable email checker. Start fees are about 20 percent lower on the top tiers too, except the disposable email checker's, which is the same on every tier.

Always estimate as **runs × start fee + rows × price per row** (plus the email event for agency reviews). The start fee column is the total per run at the Actor's documented default memory. A run response can include usage or cost fields (for example `usageTotalUsd`). Those are Apify's internal platform usage, not what the run is billed at, so never report them as the cost.

| Actor (tool slug) | What it returns | Charged per | Price per row | Start fee per run | Smallest run charge limit accepted | Cap field (default, maximum) | Plugin default | Example |
|---|---|---|---|---|---|---|---|---|
| `linkedin-people-company-lead-suite` | LinkedIn company pages (and basic person records) from links | record | USD 0.010001 | USD 0.006251 | USD 0.016252 | `maxResults` (25, max 50); up to 25 company and 25 person links | company links only, cap = number of links | 1 company: about USD 0.02; 10: about USD 0.11; 25: about USD 0.26 |
| `linkedin-profile-data-extractor` | public LinkedIn person profiles from links | profile | **USD 0.025** | USD 0.00625 | USD 0.00625 | `maxResults` (10, max 100); up to 100 links | cap = number of links | 1 profile: about USD 0.03; 10: about USD 0.26; 25: about USD 0.63 |
| `clutch-agency-leads-intelligence` | Clutch agency profiles | agency | **USD 0.080001** | USD 0.010001 | USD 0.090002 | `maxResults` (10, max 100); `maxPages` (2, max 10) | 10 agencies, 1 page, `includeReviews: false` | 5 agencies: about USD 0.41; 10: about USD 0.81; 20: about USD 1.61 |
| `analyze-agency-reviews` | themes in review text the user supplies | agency analyzed | **USD 0.100001**, plus **USD 0.050001** for each agency where a business email is found | USD 0.006251 (two of them, USD 0.012502, above 64 agencies) | USD 0.106252 (use 0.11) | `maxAgencies` (25, max 500) | cap = number of agencies, `websiteEnrichment: false` | 1 agency: about USD 0.11, or 0.16 with an email found; 5: about USD 0.51, or up to 0.76 with emails; 10: about USD 1.01, or up to 1.51 with emails |
| `ai-lead-enrichment` | AI-written company data, fit score and opener draft | lead enriched | **USD 0.050001** | USD 0.010001 | USD 0.060002 | `maxLeads` (50, max 5,000) | cap = number of leads, 25 a run at most | 1 lead: about USD 0.06; 10: about USD 0.51; 25: about USD 1.26 |
| `disposable-email-domains-scraper` | throwaway-domain check | row returned | USD 0.011 | USD 0.00005 | USD 0.00015 | `maxResults` (100, max 150,000); up to 10,000 `queries` | `operation: "check"`, cap = number of domains | 10 domains: about USD 0.11; 100: about USD 1.10; 1,000: up to about USD 11.00 |

The plugin defaults are this plugin's own choices, not the Actors' defaults; the skills always send them. "Smallest run charge limit accepted" matters only when the user or the app sets a maximum charge for a run: a lower limit is refused. For the LinkedIn profile Actor that figure covers the start fee only, so leave room for at least one profile (USD 0.03125).

**Memory note.** Every start fee is charged once per started GB of memory. The LinkedIn company Actor's saved run options name 4,096 MB, but a test run on 2026-12-31 used 512 MB and counted one start fee. The agency review Actor's memory grows with `maxAgencies`: one start fee up to 64, two above that.

## What is and is not charged

- **LinkedIn**: a link that cannot be read is not charged. A run that delivers nothing pays the start fee.
- **Clutch**: a blocked or rejected run pays the start fee only. Reviews add no charge.
- **Agency reviews**: records that point to a review directory are skipped and not charged. The email event is charged only when an email is found and the run's charge limit covers it.
- **Lead enrichment**: a lead that fails is not charged, and a lead repeated in one run is charged once. Web search does not change the price.
- **Disposable email check**: every returned row is charged, including `not-listed` rows. With `includeNotListed: false` only matches are returned and charged.

## Typical jobs

- Ten LinkedIn company pages: about USD 0.11. Ten person profiles: about USD 0.26.
- A shortlist of 10 Clutch agencies: about USD 0.81.
- The same shortlist with AI enrichment of all 10 companies: about USD 1.32 (0.81 plus 0.51).
- Themes in the user's own reviews of 5 agencies: about USD 0.51.
- Enrichment of a 25-company list: about USD 1.26.
- 100 email domains checked: about USD 1.10 with a row for each, less with matches only.

## Defaults that cost money

Several Actors run a sample when their main field is missing, and the sample is billed. Always send the main field and the cap.

- **`linkedin-profile-data-extractor`**: without `profiles` it reads one sample person's profile (about USD 0.03).
- **`clutch-agency-leads-intelligence`**: without `startUrls` it reads Clutch's digital agencies directory, 10 agencies (about USD 0.81). `includeReviews` defaults to true, which adds reviewer names to the dataset at no charge: send false.
- **`analyze-agency-reviews`**: without `agencyRecords` it analyzes a fictional demo agency (about USD 0.11). `websiteEnrichment` defaults to true and can add USD 0.050001 per agency: send false unless the user wants a contact email.
- **`ai-lead-enrichment`**: without `leads` it enriches Apify (about USD 0.06). `icpDescription` and `offerContext` also have sample texts about web scraping and proxies. When they are missing, every lead is scored against someone else's customer profile and gets an opener for someone else's product. Send the user's text, or an empty string `""` to skip the score or the opener.
- **`disposable-email-domains-scraper`**: `operation` defaults to `scrape`, which exports 100 list rows (about USD 1.10) instead of checking anything. Always send `"check"` with `queries`. A full export is about 98,500 rows, about USD 1,083.50 at the FREE tier. Never run one: the list is open source and free to download on GitHub.
- **`linkedin-people-company-lead-suite`**: needs at least one link and has no sample default in its schema. `maxResults` defaults to 25.
