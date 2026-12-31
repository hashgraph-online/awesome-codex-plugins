# Result format

How rows are shown and saved. Paths in this file are relative to the `app-review-analysis` skill folder; the other skills read it as `../app-review-analysis/references/result-format.md`. What may be shown is in `references/software-rules.md`.

## Tables in chat

Show up to 15 rows, say how many more there are, and leave out a column that is empty in every row.

| Kind | Columns |
|---|---|
| Reviews | no row table by default. Show rating counts and a theme table: Theme, Reviews, Share of sample, Mostly (stars), Example (short quote, store, stars, month) |
| Apps | App (linked to `appStoreUrl`), Developer, Price (`formattedPrice` and `currency`), Rating (`averageUserRating` with `userRatingCount`), Genre, Version and its date, Minimum OS |
| Alternatives | Position, Alternative (linked to `aboutUrl`), Likes, Cost and license (`licenses`), Platforms, Origin |
| Repositories | Repository (`fullName`, linked), What it does, Stars, Forks, Open issues (issues and pull requests), Language, License, Last push |
| Questions | Question (linked), Tags, Score, Views, Answers, Accepted answer (yes or no), Asked |
| Rants | What it is about, in your words (linked), Score, Comments, Tags, Posted |
| News | Headline (linked to the article), Publisher, What it says, in your words, Section or topic, Comments (Slashdot) |

## Closing lines

End every answer that used a paid run with these lines:

```
Sample: <what was read: source, country, sort, filters, rows, dates covered>
Fetched <time, UTC> (<source>). Figures are what each site showed at that time.
Not covered: <what was asked for and not available, or "nothing left out">
Apify cost: about USD X for N rows in M runs, billed to your Apify account.
```

Work out the cost from `references/price-table.md`, never from usage figures in a run response.

- Show `scrapedAt` as a date and time with "UTC".
- Slashdot's `postedAt` is display text with no time zone: show it as given. Techmeme rows have no publication time: show the River's date heading or the time fetched.
- Show each price in its own currency. Do not rank apps across currencies.

## CSV files

Write a file when the user asks for one, or for a report. Name it `software-<kind>-<subject>-<YYYY-MM-DD>.csv` and put it in the working folder (in a chat app, offer it as a download).

| Kind | Columns |
|---|---|
| `reviews` | `store, app_name, app_id, country, review_id, rating, review_date, app_version, helpful_votes, has_developer_reply, themes, fetched_at` |
| `apps` | `app_name, app_id, developer, price, currency, rating, rating_count, genre, version, version_date, minimum_os, storefront, search_term, app_url, fetched_at` |
| `alternatives` | `alternative_to, position, name, likes, licenses, platforms, origin, sponsored, about_url, fetched_at` |
| `repos` | `repository, description, stars, forks, open_issues, language, license, archived, fork, created_at, pushed_at, repo_url, fetched_at` |
| `questions` | `title, tags, score, views, answers, accepted_answer, asked_at, last_activity_at, content_license, question_url, fetched_at` |
| `rants` | `topic_in_own_words, score, comments, tags, posted_at, rant_url, fetched_at` |
| `news` | `source, headline, publisher, section_or_topic, comments, posted_as_shown, article_url, story_url, fetched_at` |

The reviews file has no review text and no names. `review_id` lets the app's own team find a review in their store console. The full rows are in the user's Apify dataset: say so, and say that the dataset holds public names.
