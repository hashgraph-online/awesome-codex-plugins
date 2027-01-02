# iPad App Store contract

What to send to, and read from, `ipad-app-store-scraper`. Paths in this file are relative to the `app-store-research` skill folder. Field names are the Actor's own, read from its input and dataset schemas and README on 2026-12-31. Prices are in `../app-review-analysis/references/price-table.md`; what may be shown is in `../app-review-analysis/references/software-rules.md`.

The Actor reads Apple's public catalog for one country and returns **apps that support iPad**. iPhone-only apps are dropped and not charged.

## Search by keyword

```json
{
  "mode": "search",
  "searchTerms": ["note taking"],
  "country": "US",
  "maxResults": 20,
  "includeExplicit": false,
  "language": "en_us"
}
```

- `mode`, `country` and `maxResults` are required by the schema.
- `searchTerms` takes 1 to 20 keywords of up to 100 characters. **Left out, it searches "productivity" and bills it.** A developer's name is not guaranteed to work as a keyword.
- `maxResults` (1 to 200, default 25) is the total for the run. How it is shared between keywords is not documented, so to compare keywords run each one on its own.
- Results are de-duplicated across keywords: `searchTerm` names one keyword even if several find the app.

## Look up known apps

```json
{
  "mode": "lookup",
  "appIds": ["425073498", "1232780281"],
  "country": "US",
  "maxResults": 2
}
```

- `appIds` takes up to 200 IDs. Send them as strings of digits. `appUrls` takes App Store URLs as objects, for example `[{"url": "https://apps.apple.com/us/app/procreate/id425073498"}]`. Send at least one: a lookup with neither is not documented.
- Set `maxResults` to the number of apps.
- To compare countries, run the same lookup once per `country`.

`country` is a two-letter storefront code. `language` is `en_us` or `ja_jp` only. `includeExplicit` (default false) works in search mode. Leave `maxRequestRetries` out.

## Output fields to read

Read with `limit` equal to `maxResults` and:

`fields`: `appId,appName,developerName,appStoreUrl,primaryGenre,genres,price,formattedPrice,currency,isFree,averageUserRating,userRatingCount,currentVersionAverageRating,currentVersionUserRatingCount,version,releaseDate,currentVersionReleaseDate,minimumOsVersion,fileSizeBytes,contentAdvisoryRating,features,storefrontCountry,searchTerm,scrapedAt`

Add `description`, `releaseNotes` or `languageCodes` only when the question needs them; they are long.

| Field | Meaning |
|---|---|
| `price`, `formattedPrice`, `currency`, `isFree` | price to download in that country. `isFree` is true when the price is exactly zero |
| `averageUserRating`, `userRatingCount` | all versions, in that country. The average is `null` while an app has no ratings |
| `currentVersionAverageRating`, `currentVersionUserRatingCount` | the current version only |
| `version`, `currentVersionReleaseDate`, `releaseDate` | current version, its date, and the first release |
| `minimumOsVersion`, `fileSizeBytes`, `contentAdvisoryRating` | requirements, size in bytes, age rating |
| `features` | Apple's flags, for example `iosUniversal` for an app that also runs on iPhone |
| `scrapedAt` | time of the read, UTC |

`developerName` is the developer as the store shows it. Leave out `developerId`, `developerUrl` and `sellerName`.

## What it cannot give

- **No in-app purchase or subscription prices.** There is no such field. "Free" means free to download: say so every time.
- No downloads, revenue, keyword rank or chart position. Apple ranks and limits the results; never present the row order as a rank.
- A keyword can return fewer apps than the cap.
- No review text (see the `app-review-analysis` skill) and nothing about Google Play.

Summary record: key-value store `SUMMARY`, with the status, requests that succeeded and failed, candidates found, apps delivered, stop reason and warnings. Results from keywords that worked are kept when others fail.
