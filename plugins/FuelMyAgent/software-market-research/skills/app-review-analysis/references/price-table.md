# Price table

This is the only price list for the plugin. Every skill works out costs from this file. Paths in this file are relative to the `app-review-analysis` skill folder; the other skills read it as `../app-review-analysis/references/price-table.md`. The prices are Apify Store pay-per-event prices on the FREE tier, read from each Actor's price record on the public Apify API on 2026-12-31. All Actors belong to Apify user `muhammadafzal`.

Paid Apify plans pay the same or less. From the GOLD tier up, every Actor here costs about 20 percent less per row. The start fee is USD 0.005 on every tier for AlternativeTo and Stack Overflow; for the others it falls from USD 0.006251 to USD 0.005 at GOLD.

Every run charges a start event for each started GB of the Actor's memory. **The start fee column below is the total per run at the Actor's default memory**; every Actor here runs at one start event by default. A row is charged when it is delivered, so a search that finds nothing usually charges only the start fee.

Always estimate as **runs × start fee + rows × price per row**. For App Store reviews the "row" is the whole report: one charge per run, however many reviews it reads. A run response can include usage or cost fields (for example `usageTotalUsd`). Those are Apify's internal platform usage, not what the run is billed at, so never report them as the cost.

## Prices

| Actor (tool slug) | Source | Charged per | Price per row | Start fee per run | Result cap field (default, maximum) | Plugin default | Example |
|---|---|---|---|---|---|---|---|
| `apple-app-store-review-intelligence` | Apple App Store reviews | **one report per run** (one app, one country, any number of reviews) | USD 0.020001 per run | USD 0.006251 | `maxReviews` (50, max 500) | 100 reviews | 1 app in 1 country: about USD 0.03, for 1 or for 500 reviews |
| `google-play-reviews-scraper` | Google Play reviews | review | USD 0.005001 | USD 0.006251 | `maxReviews` (20, max 5,000), **for each app** | 50 reviews per app | 50 reviews: about USD 0.26; 100: about USD 0.51 |
| `ipad-app-store-scraper` | iPad App Store listings | app | USD 0.005001 | USD 0.006251 | `maxResults` (25, max 200, across all keywords and IDs) | 20 apps | 1 app looked up: about USD 0.01; 20 apps: about USD 0.11 |
| `alternativeto-scraper` | AlternativeTo alternatives lists | alternative | **USD 0.02** | USD 0.005 | `maxResults` (20, max 500, across all products); `maxPagesPerSoftware` (3, max 25; about 12 alternatives a page) | 20 alternatives, 2 pages; 12 per product with 1 page when comparing products | 20 alternatives: about USD 0.41 |
| `github-repo-search-stars-language-topics` | GitHub repositories | repository | USD 0.003201 | USD 0.006251 | `maxResults` (**100**, max 1,000) | 25 repositories | 25 repositories: about USD 0.09 |
| `stack-overflow-questions-scraper` | Stack Overflow questions | question | **USD 0.02** | USD 0.005 | `maxResults` (25, max 500) | 20 questions | 20 questions: about USD 0.41 |
| `devrant-scraper` | devRant rants | rant | USD 0.003001 | USD 0.006251 | `maxResults` (25, max 500) | 20 rants | 20 rants: about USD 0.07 |
| `techmeme-scraper` | Techmeme homepage or River | story | USD 0.002553 | USD 0.006251 | `maxResults` (50, max 200) | 30 homepage stories, or 50 River headlines | 30 stories: about USD 0.08; 50 headlines: about USD 0.13 |
| `slashdot-scraper` | Slashdot section pages | story | USD 0.007687 | USD 0.006251 | `maxResults` (50, max 500); `maxPages` (5, max 50; about 15 stories a page) | 15 stories, 1 page | 15 stories: about USD 0.12 |

The plugin defaults are this plugin's own choices, not the Actors' defaults; the skills always send them.

## Lowest spending cap a run accepts

Each price record has a minimum for the spending cap (`maxTotalChargeUsd`) a caller may set on a run. It is not a minimum charge. When a user or a schedule caps a run, use at least the estimate for the run, and never less than this figure:

| Actor | Lowest cap |
|---|---|
| `apple-app-store-review-intelligence` | USD 0.026252 |
| `google-play-reviews-scraper` | USD 0.011252 |
| `ipad-app-store-scraper` | USD 0.011252 |
| `alternativeto-scraper` | USD 0.00155 (one row and the start fee need USD 0.025) |
| `github-repo-search-stars-language-topics` | USD 0.009452 |
| `stack-overflow-questions-scraper` | USD 0.00105 (one row and the start fee need USD 0.025) |
| `devrant-scraper` | USD 0.009252 |
| `techmeme-scraper` | USD 0.008804 |
| `slashdot-scraper` | USD 0.013938 |

## Typical jobs

- iOS reviews of one app in one country, up to 500 reviews: USD 0.026252, about USD 0.03. Three countries (three runs): about USD 0.08.
- Google Play reviews of one app: 50 about USD 0.26, 100 about USD 0.51, 200 about USD 1.01.
- One app on both stores (App Store 100, Google Play 50): about USD 0.28.
- Three competing apps on both stores (three App Store runs, one Google Play run with 50 reviews each): about USD 0.84.
- iPad App Store search, 20 apps: about USD 0.11. Checking one app by ID: about USD 0.01.
- Alternatives to one product, 20 rows: about USD 0.41. Three products compared, 12 rows each: about USD 0.73.
- GitHub search, 25 repositories: about USD 0.09. The Actor's own default of 100: about USD 0.33.
- Stack Overflow, 20 questions: about USD 0.41. With 20 devRant rants: about USD 0.47.
- Tech news brief (30 Techmeme stories and 15 Slashdot stories): about USD 0.20.
- One topic in the news (the Techmeme River, up to 160 headlines): about USD 0.41.
- A report on one app (App Store lookup, 100 App Store reviews, 50 Google Play reviews, 20 alternatives): about USD 0.70.
- A report on a developer tool (20 alternatives, 25 repositories, 20 Stack Overflow questions, 20 rants): about USD 0.96.
- A report comparing three apps (3 looked up, both stores with 50 Google Play reviews each, 20 alternatives to the main one): about USD 1.26.

## Defaults that cost money or hide results

Several Actors run a sample or a broad job when a field is missing, and that job is billed. Always send the search field and the cap:

- **Billed when the search field is missing**:
  - Google Play reads Spotify (`com.spotify.music`), 20 reviews, about USD 0.11, when both `appIds` and `appUrls` are empty.
  - The iPad App Store search uses the keyword "productivity", 25 apps, about USD 0.13.
  - Stack Overflow searches "typescript", 25 questions, about USD 0.51. This also happens on a tag browse or a URL lookup when `searchQuery` is left out, so send `searchQuery: ""` there.
  - devRant returns the all-time top rants, 25 rows, about USD 0.08.
  - Techmeme reads the homepage, up to 50 stories, about USD 0.12 for the 44 stories its README saw.
  - Slashdot reads the technology section, 50 stories over 5 pages, about USD 0.39.
  - App Store reviews, AlternativeTo and GitHub do not document what an empty input does. Always send the app, the product or the query.
- **Caps that bill more than expected**:
  - Google Play `maxReviews` is per app: five apps at 100 reviews are 500 reviews, about USD 2.51.
  - GitHub returns up to 100 repositories and Slashdot 50 stories when no cap is sent.
- **Defaults that hide or change results**:
  - The iPad App Store Actor drops iPhone-only apps, and leaves out results Apple marks explicit.
  - GitHub leaves out forks and archived repositories, and sorts by stars, not relevance.
  - Google Play and the App Store read the US storefront; Google Play asks for English.
  - AlternativeTo leaves out sponsored listings (`includeSponsored` false): keep it so.
  - Techmeme adds links to posts on X, LinkedIn, Bluesky, Mastodon and forums (`includeRelatedLinks` true): send false.
  - Slashdot `searchKeywords` returns nothing at the moment, because Slashdot refuses its search pages; the start fee is still charged.
- **Rows filtered afterwards are still charged**: Stack Overflow has no "unanswered" switch, the App Store has no star filter, and no review source has a date filter. The skills filter those after the run. Google Play's own star filter is different: reviews it drops are not charged.
