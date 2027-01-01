# Enrichment contract

What to send to, and read from, `ai-lead-enrichment`. Paths in this file are relative to the `lead-enrichment` skill folder. Field names are the Actor's own, read from its schemas and README on 2026-12-31. Prices are in `../linkedin-lookup/references/price-table.md`; what may be shown is in `../linkedin-lookup/references/people-rules.md`.

## Input

```json
{
  "leads": [
    { "company": "Datadog", "domain": "datadoghq.com" },
    { "company": "Twilio", "domain": "twilio.com" }
  ],
  "icpDescription": "",
  "offerContext": "",
  "useWebSearch": true,
  "webSearchResults": 3,
  "maxLeads": 2
}
```

- `leads`: objects with any of `company`, `domain`, `fullName`, `role`, `location`, `notes`. Prefer company **and** domain. Never omit it: the default is a sample company, and it is billed.
- `icpDescription`: the user's ideal customer (industry, size, region, needs). **Always send it.** When the user gave none, send `""`: the default is a sample text about web scraping companies, and every lead would be scored against it. `""` skips the score.
- `offerContext`: what the user sells. **Always send it.** When the user gave none, send `""`: the default is a sample text that sells a proxy platform. `""` skips the opener.
- `useWebSearch`: send true. Without it the answer comes from the model's memory, is less current and usually has no citations. The price is the same.
- `webSearchResults`: 1 to 10, default 3. Raise it to 5 for small or new companies; the price does not change.
- `maxLeads`: 1 to 5,000, default 50. Send the number of leads. Extra leads are ignored and not charged.

**Batch size.** The Actor works on three leads at a time and its run stops at 300 seconds. README runs took 5 to 8 seconds for three companies and 31 seconds for one. Send at most **25 leads per run** (this plugin's own limit); split a longer list and count one start fee per run.

## People in the leads

- Send `fullName` and `role` only for contacts the **user** supplied, with a company and a stated business purpose. When company data is all that is needed, leave the person out and join the row back by company.
- Never use `notes` for personal details, sensitive traits, or a request to find people, emails or phone numbers.
- For a company-only lead the AI may add a person's name it found. **Drop `person_name`, `role_title` and `seniority` on every row where the user gave no name**, and do not mention the person. Leave the name out of `summary`, `icp_fit_reasons` and `personalized_opener` too.
- An ICP must describe companies and job functions. If it asks for age, gender, origin, religion, health or any other sensitive trait, remove that part, say so, and do not send it.

## Output fields to read

| Field | Meaning |
|---|---|
| `input_company`, `input_domain`, `input_name`, `input_role` | the lead as sent: join rows back on these |
| `company_name`, `domain` | what the model resolved. If the domain differs from `input_domain`, treat the row as a possible wrong company |
| `industry`, `company_size`, `hq_location`, `founded_year`, `company_description` | company data; `company_size` can be a sentence with an older date ("as of December 31, 2025"), so show that date |
| `person_name`, `role_title`, `seniority` | only for contacts the user supplied; the role is the model's finding, not the person's statement |
| `summary` | short AI summary |
| `icp_fit_score`, `icp_fit_reasons` | 0 to 100 and why; null without an ICP |
| `personalized_opener` | one draft line; null without an offer |
| `citations` | source links; can be empty |
| `confidence` | `high`, `medium` or `low`, given by the model itself |
| `error` | why a lead failed; failed leads are not charged |
| `enriched_at` | when (UTC) |

There is no summary record. The run's **status message** gives the number of leads enriched and, when the run stopped early, how many were not processed.

## How far to trust a row

These lines are this plugin's own reading aid.

| Row | Say |
|---|---|
| `high` with two or more citations | "AI-enriched, sources given" |
| `medium`, or one citation | "AI-enriched, check the source" |
| `low`, or no citations, or another domain | "weak: check by hand", and keep it out of any ranking |

Open a citation yourself only when the app has a free page reader and the user wants the check. A citation shows where the model looked. It does not prove the value.
