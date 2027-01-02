# Source routing

Which Actor answers which question. Paths in this file are relative to the `app-review-analysis` skill folder; the other skills read it as `../app-review-analysis/references/source-routing.md`.

| Question | Actor | Skill |
|---|---|---|
| What do iPhone and iPad users say about an app? | `apple-app-store-review-intelligence` | `app-review-analysis` |
| What do Android users say, and does the developer answer? | `google-play-reviews-scraper` | `app-review-analysis` |
| Which iPad apps exist for a keyword; price, rating, version of an app | `ipad-app-store-scraper` | `app-store-research` |
| What are the alternatives to a product; which are open source or self-hosted | `alternativeto-scraper` | `software-alternatives` |
| Which repositories exist for a topic, language or license; is a project active | `github-repo-search-stars-language-topics` | `github-repo-search` |
| What do developers ask about a technology | `stack-overflow-questions-scraper` | `developer-questions` |
| What do developers complain or joke about | `devrant-scraper` | `developer-questions` |
| What is in tech news now | `techmeme-scraper` | `tech-news` |
| Which tech stories draw discussion | `slashdot-scraper` | `tech-news` |
| What will it cost | none | `software-research-cost-estimate` |

## What identifies the subject

| Source | Needs | When the user gives only a name |
|---|---|---|
| App Store reviews | App Store ID or URL (best), or an app name | `appName` works, and the first app Apple returns is used. Check the name in the result |
| Google Play reviews | package name or Play Store URL | there is no search by name. Ask for the Play Store link, or name the package you expect and have the user confirm it |
| iPad App Store | keywords, or App Store IDs or URLs | search mode |
| AlternativeTo | the product's slug or its AlternativeTo page | there is no search. See the contract in the `software-alternatives` skill |
| GitHub | keywords, topic, owner or repository URLs | search |
| Stack Overflow | keywords, tags or question URLs | search |
| devRant | a word, or nothing for the feed | the word filters the feed |
| Techmeme, Slashdot | a page | no keyword search. Filter the rows afterwards |

## Not covered

- Google Play search, listings, prices or screenshots. The reviews Actor adds only the app's title, developer, score and install range.
- iPhone-only apps in the App Store search. Their reviews still work.
- Downloads, revenue, in-app purchase prices, keyword ranks and store chart history.
- Reviews on G2, Capterra, Trustpilot, Product Hunt, Reddit, the Mac App Store, the Microsoft Store or Steam.
- GitHub code search, issues, commits, contributors, star history and the Trending page.
- Stack Overflow answers and comments. Only questions are returned.
- devRant and Slashdot comment text; Slashdot archive search, which Slashdot refuses at the moment.
- Tech news by keyword or by past date, and the text of the linked articles.
- Vendor websites, security checks and license advice.

Say what is not covered instead of guessing. The user can also look at every one of these sites by hand, without Apify.
