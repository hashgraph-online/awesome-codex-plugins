# Review method

How to turn review rows into findings. Paths in this file are relative to the `app-review-analysis` skill folder. What may be shown is in `references/software-rules.md`.

The numbers below (sample sizes, minimum counts) are **this plugin's own rules of thumb**, not industry standards. Say so when the user asks how it was done.

## 1. Fix the sample

Write down for each store: app, country, language (Google Play), sort order, star filter, rows returned, oldest and newest review date, and the time fetched. Then:

- Drop duplicates by `reviewId` within a store.
- Drop rows for another app: the name search returned the wrong one, or the Spotify sample ran because the app field was missing. Say so.
- Keep reviews with no useful text for the rating counts, and leave them out of the theme counts. Say how many.
- When the App Store feed had no reviews, the Actor falls back to the App Store page, which shows Apple's own selection. How the run marks this is not documented, so read the limitations and warnings in the `OUTPUT` record and the status message. When it happened, call the sample "Apple's selection", not "the newest".

## 2. Rating counts

- Show the number of 1, 2, 3, 4 and 5 star reviews in the sample, and the sample average.
- Do not give an average for a sample taken with a star filter.
- "Most helpful" reviews are picked for being helpful. Do not describe them as typical.
- Show the store's own rating beside the sample when a row has it (`appScore` on Google Play; the `app-store-research` skill for an app that supports iPad), labelled as the store's figure.

## 3. Themes

1. Read the review text. Name each theme in the user's terms: "sync loses notes", not "issues".
2. Count **reviews**, not mentions: one review counts once per theme, and can count for several themes.
3. A theme needs at least 3 reviews. List a serious single report (lost data, a wrong charge, a security problem) under "Seen once or twice", with its count.
4. Report each theme as count, sample and direction: "14 of 96 reviews with text, mostly 1 and 2 stars".
5. Below 20 reviews with text, list what reviewers said with counts and give no percentages. Say the sample is small.
6. Give up to two short quotes for a main theme, within the limit in `references/software-rules.md`.

The App Store Actor also returns `sentiment` and `themes`, scored with short English word lists. They are a quick first look and can misread sarcasm or mixed reviews; reviews in other languages mostly count as neutral. Label them "the Actor's word-list count", keep them apart from your own count, and prefer your own reading.

## 4. Comparisons

- **Versions**: compare only versions with at least 10 reviews each in the sample. Many rows have no version: say how many. Say "reviews of version X mention Y more often in this sample", not that the release caused it.
- **Time**: with newest-first samples, say what dates the sample covers. A busy app's 50 newest reviews can all come from a day or two. Compare two periods only when the sample covers both fully.
- **Apps**: same store, country, sort order, star filter and number of reviews.
- **Stores**: show App Store and Google Play side by side, never merged.
- **Countries**: one App Store run per country. Say which languages were read and whether you translated.

## 5. Developer replies (Google Play)

- Count reviews with a reply out of the sample, and give the median days from `reviewDate` to `developerReplyDate` when at least 5 have both.
- Newest reviews often have no reply yet. For reply behavior, use `sort: "helpfulness"`, and say so.
- Describe replies in your own words. They often greet the reviewer by name.

## 6. Suggestions

When the user wants next steps, order themes by count, then by how serious they are, and tie each suggestion to its theme and count. Mark suggestions as yours. Feature requests show what these reviewers asked for, not demand in the market.
