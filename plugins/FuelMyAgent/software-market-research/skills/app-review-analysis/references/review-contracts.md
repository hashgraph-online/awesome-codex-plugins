# Review Actor contracts

What to send to, and read from, the two review Actors. Paths in this file are relative to the `app-review-analysis` skill folder. Field names are the Actors' own, read from their input and dataset schemas and READMEs on 2026-12-31. Prices are in `references/price-table.md`; what may be shown is in `references/software-rules.md`.

Neither Actor has a switch that turns reviewer names off. Always read the dataset with the `fields` list given here.

## App Store: `apple-app-store-review-intelligence`

Send:

```json
{
  "appIdOrUrl": "310633997",
  "country": "us",
  "sortBy": "mostrecent",
  "maxReviews": 100,
  "includeReviewText": true
}
```

- `appIdOrUrl` is a numeric App Store ID or an App Store URL. It is the safest choice. `appName` (up to 200 characters) works when there is no ID; the Actor takes the first app Apple returns for that name in that country. The ID wins when both are sent. Always send one of them: what happens with neither is not documented.
- `country` is one two-letter storefront code per run (default `us`). Run once per country.
- `sortBy` is `mostrecent` (default) or `mosthelpful`. If the public feed has no reviews for the app and country, the Actor falls back to the App Store page, which shows Apple's own selection.
- `maxReviews` is 1 to 500 (default 50). **The price is the same for 1 or 500 reviews**, so pick the number the question needs, not the cheapest one. 100 is the plugin's default; use up to 500 to compare versions or find rare problems. Apple's feed stops at 500 reviews per app, country and sort order, and small apps have fewer.
- `maxPages` (1 to 10, 50 reviews a page) can cut the result short. Leave it out.
- `includeReviewText` true keeps the text. With false only titles stay in the rows.
- There is no star filter and no date filter. Filter the rows after the run.

Read the rows with `limit` equal to `maxReviews` and:

`fields`: `reviewId,appId,appName,country,rating,title,content,version,updatedAt,scrapedAt`

- `rating` 1 to 5; `title` and `content` are the reviewer's words; `version` is the app version reviewed; `updatedAt` carries a time zone offset. `reviewUrl` is `null`, so there is no link to one review: link the app's page.
- Never read or show `author`.

Summary record: key-value store `OUTPUT` (the same report is saved as `SUMMARY`), with the app's details, `ratingDistribution`, `averageReviewRating`, `sentiment`, `themes`, `topPositiveReviews`, `topNegativeReviews`, the limitations and the stop reason. The two excerpt lists may carry nicknames: never repeat them.

## Google Play: `google-play-reviews-scraper`

Send:

```json
{
  "appIds": ["com.spotify.music"],
  "maxReviews": 50,
  "country": "us",
  "language": "en",
  "sort": "newest",
  "minRating": 1,
  "maxRating": 5,
  "includeDeveloperReplies": true,
  "includeAppDetails": true
}
```

- `appIds` takes package names such as `com.spotify.music`; `appUrls` takes Play Store URLs with an `id` parameter. One of them is needed: **with both empty the Actor reads Spotify and bills it.** An Apple ID does not work here.
- **`maxReviews` is per app**, 1 to 5,000 (default 20). Three apps at 50 are 150 billed reviews. Several apps in one run share one start fee.
- `country` and `language` are two-letter codes (defaults `us` and `en`). Send both.
- `sort` is `newest` (default), `helpfulness` or `rating`. There is no date filter: sort by `newest` and cut by `reviewDate` afterwards.
- `minRating` and `maxRating` (1 to 5) filter after the fetch, and reviews they drop are not charged. Use 1 and 2 for complaints. In the README's example with `maxRating` 2, the run still returned its full 20 reviews.
- `includeDeveloperReplies` and `includeAppDetails` (both true by default) have no price of their own. Leave `pageDelayMs` out.

Read the rows with `limit` equal to `maxReviews` × the number of apps and:

`fields`: `appId,appTitle,appDeveloper,appScore,appInstalls,reviewId,rating,reviewText,reviewDate,appVersion,thumbsUpCount,developerReplyText,developerReplyDate,country,language,scrapedAt`

- `appScore` and `appInstalls` are the store's own figures for the app. `appInstalls` is a range label such as "1,000,000,000+", not a download count.
- `appVersion` is often empty. `reviewTitle` is always empty on Google Play.
- `developerReplyText` often names the reviewer: sum it up, do not quote the greeting.
- Never read or show `reviewerName` or `reviewerImageUrl`. `reviewUrl` leads to one person's review: leave it out and link the app's page.

Summary record: the README names `OUTPUT` and the output schema names `SUMMARY`. Read `OUTPUT` first, then `SUMMARY` if it is missing. It holds the apps read, reviews delivered and skipped, the stop reason and warnings. If one review page fails, the reviews already collected are kept and the run moves to the next app, so check each app's count.

## Reading many rows

`get-dataset-items` returns 20 rows unless `limit` is sent, and refuses a page above about 256 KB. For more than about 200 reviews, read pages of 200 with `offset`.
