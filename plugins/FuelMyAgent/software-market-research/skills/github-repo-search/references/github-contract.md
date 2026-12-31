# GitHub repository search contract

What to send to, and read from, `github-repo-search-stars-language-topics`. Paths in this file are relative to the `github-repo-search` skill folder. Field names are the Actor's own, read from its input and dataset schemas and README on 2026-12-31. Prices are in `../app-review-analysis/references/price-table.md`; what may be shown is in `../app-review-analysis/references/software-rules.md`.

## Never handle a GitHub token

The input has an optional secret field, `githubToken`, that raises GitHub's search limit from 10 to 30 requests a minute. **Never ask for a token, never accept one in chat, and never send this field.** The search works without it.

If the user pastes a token, do not use or repeat it. Tell them to revoke it on GitHub, because it is now in the chat history. A user who needs large or frequent runs can enter a token with no scopes themselves on the Actor's page in Apify Console.

## Search

```json
{
  "searchQuery": "web scraping",
  "language": "python",
  "minStars": 100,
  "pushedAfter": "2026-06-01",
  "license": "any",
  "excludeForks": true,
  "excludeArchived": true,
  "sort": "stars",
  "order": "desc",
  "maxResults": 25
}
```

- `searchQuery` matches repository names, descriptions and READMEs. Always send it, or at least `topic` or `userOrg`: an empty search is not documented.
- **Always send `maxResults`** (1 to 1,000). The default is 100.
- `language` is one language name, for example `python`, `typescript`, `rust`. Leave it out for all languages.
- `topic` is one text with topics separated by commas, for example `"cli,automation"`. A repository must have all of them.
- `userOrg` is one account name, for example `apify`.
- `minStars`, `maxStars` and `minForks` are whole numbers.
- `license` is one of `any`, `mit`, `apache-2.0`, `gpl-3.0`, `gpl-2.0`, `bsd-2-clause`, `bsd-3-clause`, `lgpl-2.1`, `lgpl-3.0`, `mpl-2.0`, `agpl-3.0`, `unlicense`, `cc0-1.0`, `isc`, `0bsd`. It takes one value: for "MIT or Apache", use `any` and filter the rows.
- `createdAfter` and `pushedAfter` are dates as `YYYY-MM-DD`.
- `sort` is `stars` (default), `forks`, `updated` or `best-match`; `order` is `desc` or `asc`. Stars first favors big, old projects that only mention the words. Use `best-match` for a specific need, and `createdAfter` with `stars` for new projects.
- `excludeForks` and `excludeArchived` are true by default. Say so when the user looks for a project that may be archived.

## Known repositories

```json
{
  "startRepoUrls": ["https://github.com/apify/crawlee"],
  "maxResults": 1
}
```

`startRepoUrls` reads these repositories instead of searching. Set `maxResults` to the number of URLs. Whether the filters also apply here is not documented, so send none.

## Output fields to read

Read with `limit` equal to `maxResults` and:

`fields`: `fullName,url,description,ownerType,stars,forks,openIssues,language,topics,license,licenseName,isArchived,isFork,homepage,createdAt,updatedAt,pushedAt,totalResults,incompleteResults,scrapedAt`

| Field | Meaning |
|---|---|
| `fullName`, `url` | `owner/name` and its GitHub page |
| `stars`, `forks` | counts at the time shown |
| `openIssues` | open issues **and** pull requests |
| `language`, `topics` | main language and the owner's topic tags |
| `license`, `licenseName` | detected license, or `null` when GitHub detected none |
| `pushedAt` | last push to any branch: the best sign of activity here |
| `updatedAt` | last change to the repository's data, which is not the last code change |
| `totalResults` | all matches GitHub reports for the search |
| `incompleteResults` | true when GitHub's search timed out, so matches can be missing: say so |

- Do not show `watchers`: GitHub reports the star count there.
- Do not show `owner` or `ownerUrl` as separate columns.

## What it cannot give

No star history or growth, contributors, issues, commits, releases, code search, security data or the Trending page.

Summary record: key-value store `OUTPUT`, with the repositories returned, duplicates skipped, the stop reason and notes. Without a token the Actor waits and retries at GitHub's rate limit, so a large run can take long.
