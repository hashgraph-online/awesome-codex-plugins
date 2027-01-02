# Prospect format

How rows are normalized, shown and saved. Paths in this file are relative to the `linkedin-lookup` skill folder; the other skills read it as `../linkedin-lookup/references/prospect-format.md`. What may be shown about people is in `references/people-rules.md`.

## Company columns

| Column | From |
|---|---|
| Company | LinkedIn `name`; Clutch `name`; enrichment `company_name` (keep `input_company` too when they differ) |
| Website | LinkedIn `website`; Clutch `website`; enrichment `domain` |
| Industry | LinkedIn `industry`; Clutch `services` (top three); enrichment `industry` |
| Size | LinkedIn `employeeCount`; Clutch `companySize`; enrichment `company_size` |
| Location | LinkedIn `location`; Clutch `location`; enrichment `hq_location` |
| Rate, minimum project, rating, reviews | Clutch `hourlyRate`, `minimumProjectSize`, `rating`, `reviewCount` |
| Fit, reasons, confidence, sources | enrichment `icp_fit_score`, `icp_fit_reasons`, `confidence`, `citations` |
| Link | LinkedIn `linkedinUrl`; Clutch `profileUrl` |
| Source and date | the source's name with the row's time (`scrapedAt`, `enriched_at`), or the run's date for LinkedIn company rows, which carry no time |

## People columns

Name, role ("not shown" unless the user gave it or the profile states it), company, business location, profile link, source and date. Nothing else.

## Normalize

- **Match companies by website host** (lowercase, without `www.`), then by name plus location. Never merge on the name alone.
- **Keep sources apart.** When LinkedIn, Clutch and the AI model disagree on size or location, show each value with its source. Do not pick one silently, and do not overwrite a value from the user's own CRM. Put the new value beside it.
- LinkedIn `employeeCount` is a number, Clutch `companySize` and enrichment `company_size` are ranges. Do not convert one into the other.
- Keep every column of the user's own list, except columns with sensitive traits (see `references/people-rules.md`). Those stay in the user's own file and are not copied.
- Empty means "not shown". Never fill a gap from memory.
- Remove rows on the user's do-not-contact list first, and say how many.

## Layout in chat

```
## <What was looked up>: <n> companies / <n> contacts (<date>)

| Company | Industry | Size | Location | Website | Link |
<first 15 rows>

Source: <source>, read <time and zone>.
Not found or not readable: <links or leads, with the Actor's message>
Apify cost: about USD X for N rows in M runs, billed to your Apify account.
```

Add "AI-enriched values are model output, not verified facts; check the sources before you rely on them." above any table with enrichment columns.

## CSV file

When the user wants a file, or there are more than 15 rows, write `prospects-<subject>-<YYYY-MM-DD>.csv` in the working folder (in a chat app, offer it as a download) with these columns, leaving out those that are empty for every row:

`company, website, industry, size, location, source, source_date, link, hourly_rate, min_project, clutch_rating, clutch_reviews, contact_name, contact_role, contact_profile, ai_industry, ai_size, ai_hq, ai_fit_score, ai_confidence, ai_sources, opener_draft, email_domain_check`

- AI values go only in the columns that start with `ai_` and in `opener_draft`.
- Start a cell that begins with `=`, `+`, `-` or `@` with a single quote, so a spreadsheet does not run it as a formula.
- Leave out photos, About texts, posts, reviewer names and personal email addresses.
