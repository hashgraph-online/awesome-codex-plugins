# LinkedIn contracts

What to send to, and read from, the two LinkedIn Actors. Paths in this file are relative to the `linkedin-lookup` skill folder. Field names are the Actors' own, read from their schemas and READMEs on 2026-12-31. Prices are in `references/price-table.md`; what may be shown is in `references/people-rules.md`.

## Which Actor

| The user has | Actor |
|---|---|
| company page links (`linkedin.com/company/...`) | `linkedin-people-company-lead-suite` |
| person profile links (`linkedin.com/in/...`) or handles | `linkedin-profile-data-extractor` |
| person links, and only name and location are needed | `linkedin-people-company-lead-suite` with `personUrls` (cheaper; no company in the fields this plugin reads) |
| a name, a job title or a company name but no link | none: neither Actor searches LinkedIn. Ask for the link |

Neither Actor reads LinkedIn searches, Sales Navigator, Recruiter, posts, groups, jobs or school pages, and neither logs in. Neither returns emails or phone numbers. **Current job titles are not returned**: the company Actor's README says so, and the profile Actor has no headline or title field.

Clean each link before sending: keep `https://www.linkedin.com/in/<handle>/` or `https://www.linkedin.com/company/<name>/`, and drop everything after `?` or `#`. Never build a link from a name.

## linkedin-people-company-lead-suite

```json
{
  "companyUrls": ["https://www.linkedin.com/company/shopify/"],
  "fallbackMode": "fallback",
  "maxResults": 1
}
```

- `companyUrls`: up to 25 company page links. `personUrls`: up to 25 `/in/` links. At least one link is needed in total. Leave out the field you do not use.
- `maxResults`: 1 to 50, default 25, companies and people together. Send the number of links.
- `fallbackMode`: `direct`, `fallback` or `providerOnly`. Always send `fallback`. The README says all 23 records it checked came through the second route (a public-data provider), and the one `direct` run returned nothing.
- `requestDelayMs`: 500 to 10000, default 1200. Leave it out.

Read with `get-dataset-items` and `fields: "recordType,linkedinUrl,name,location,industry,employeeCount,website,description,followers"`:

| Field | Use |
|---|---|
| `recordType` | `company` or `person` |
| `linkedinUrl`, `name` | link and name |
| `location`, `industry`, `employeeCount`, `website` | company facts; `website` was filled on 21 and `location` on 20 of the 22 company records the README checked |
| `description` | the company's own text: summarize it in one line, do not copy it |
| `followers` | show for a company only |

Do not read `logoUrl` (on a person it is the photo), `about`, `rawFields` or `headline` (empty on every record checked). The README checked only one person record. Rows carry **no time field**: use the run's date.

Summary record: key-value store `SUMMARY` (delivery counts, route attempts, warnings). A blocked or missing page is a warning there, not a row.

## linkedin-profile-data-extractor

```json
{
  "profiles": ["https://www.linkedin.com/in/<handle-the-user-gave>/"],
  "maxResults": 1
}
```

- `profiles` (required): up to 100 person links or handles. Duplicates are removed. Never omit it: the default is a sample person, and that row is billed. Company links are not supported.
- `maxResults`: 1 to 100, default 10. Send the number of links; with 11 or more links and no cap, the rest is dropped.
- The Actor's saved run options end a run at 300 seconds and USD 3. The README's one-profile runs took about 8 seconds.

Read with `get-dataset-items` and `fields: "profileUrl,name,location,about,experience,maskedValuesRemoved,scrapedAt"`:

| Field | Use |
|---|---|
| `profileUrl`, `name` | link and name; check that they are the person the user meant |
| `location` | city, region or country as the profile shows it |
| `experience` | list of organizations with dates, as far as LinkedIn shows them to signed-out visitors. Entry keys follow the source (`name`, `url`, `location`, `member.description`, dates). Use the organization name of an entry without an end date as "company (from the public profile)". If no entry is clearly current, write "not shown" |
| `about` | read only to see whether the person states a business role there. If so, give the role in a few words and mark it "stated in the profile". Never copy, save or summarize the rest |
| `maskedValuesRemoved` | how many values LinkedIn hid. When it is above 0, say that part of the profile is hidden |
| `scrapedAt` | when it was read (UTC) |

Never request or show `image`, `connections`, `followers`, `education`, `recentPosts`, `articles`, `activity`, `publications`, `projects`, `recommendations` or `similarProfiles`. The Actor still writes them to the user's own dataset.

Summary record: key-value store `SUMMARY` (outcome, profiles delivered, warnings, stop reason, duplicates removed).

## What a missing row means

A link without a row means the page could not be read in this run: private, removed, mistyped or blocked. It does not mean that the person or company does not exist. Check the run's status message and `SUMMARY` first, then list the link under "Not found or not readable".
