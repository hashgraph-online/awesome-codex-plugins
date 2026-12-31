# Clutch contract

What to send to, and read from, `clutch-agency-leads-intelligence`. Paths in this file are relative to the `agency-finder` skill folder. Field names are the Actor's own, read from its schemas and README on 2026-12-31. Prices are in `../linkedin-lookup/references/price-table.md`; what may be shown is in `../linkedin-lookup/references/people-rules.md`.

## Input

```json
{
  "startUrls": [{ "url": "https://clutch.co/web-developers/denver" }],
  "maxResults": 10,
  "maxPages": 1,
  "includeReviews": false
}
```

- `startUrls`: up to 50 Clutch directory or agency profile links, each as an object with `url`. Never omit it: an empty list runs the digital agencies directory and is billed.
- `maxResults`: 1 to 100, default 10. It is the total for the run and the number of agencies you pay for.
- `maxPages`: 1 to 10 directory pages per directory link, default 2. Profile links ignore it. Raise it only when one page gave fewer agencies than the cap.
- `includeReviews`: default true. Send **false**. Send true only when the user asks what clients say, and then follow "Reviews" below. It adds no charge and returns about 10 reviews per agency, from the first profile page.

There is **no input** for a keyword, budget, hourly rate, team size, rating or sort order. The directory link decides the service and the city; everything else is filtered from the rows afterwards.

## Links

| Form | Status |
|---|---|
| `https://clutch.co/agencies/digital` | documented by the Actor |
| `https://clutch.co/agencies/digital-marketing/denver` | documented by the Actor |
| `https://clutch.co/web-developers/denver` | documented by the Actor |
| `https://clutch.co/profile/<agency>` | documented form for one agency |
| another city or service in the same form | **a guess**: tell the user, use `maxResults` 3 first, and check `services` and `location` |
| any directory page the user pastes | best: ask the user to open the service and city on clutch.co and paste the address |

Whether filters in a pasted link are kept is not documented. Check the rows. How Clutch orders a directory, and whether the first agencies are paid placements, is not in the data: never call the first rows "the best" or "the top".

## Output fields to read

Use `get-dataset-items` with `fields: "name,website,location,foundedYear,companySize,hourlyRate,minimumProjectSize,rating,reviewCount,services,industries,specializations,description,profileUrl,sourceUrl,scrapedAt,warnings"`. Add `reviews` only for a review request.

| Field | Meaning |
|---|---|
| `name`, `website`, `profileUrl` | agency, its own site, its Clutch page |
| `location` | main location on the profile. An agency in a city directory can have its main location elsewhere: check it |
| `companySize`, `foundedYear` | employee range and year |
| `hourlyRate`, `minimumProjectSize` | bands as Clutch shows them; often empty. Empty means "not listed", not "cheap" |
| `rating`, `reviewCount` | Clutch rating out of 5 and number of reviews: always show both together |
| `services`, `industries`, `specializations` | lists from the profile |
| `description` | the agency's own text: summarize it in a few words |
| `scrapedAt`, `warnings` | when it was read, and what could not be read |

Never read `logoUrl`. The Actor returns **no email addresses or phone numbers**, because Clutch does not publish them.

## Reviews

- Each review has `rating`, `project`, `budget`, `industry`, `reviewDate`, `text`, `pros`, `cons`, `reviewUrl`, `reviewerName`, `reviewerRole` and `company`.
- Never show or save `reviewerName`, `reviewerRole` or `company`. Describe the client by `industry` and `budget` only.
- Summarize in your own words, with the number of reviews read. Quote at most one short sentence per agency, with the `reviewUrl`.
- **Do not send Clutch reviews to `analyze-agency-reviews`.** That Actor is for review text the user has the right to process, and it skips records that point to review directories. Never remove a source link to get around that.

## Run behavior

- README run times: 2 agencies in 68 seconds, 5 in 48 and in 116 seconds, 3 with reviews in 46. The run stops at 600 seconds. **Keep one run to 20 agencies at most** (this plugin's own limit, from those times). For more, use a second directory link, such as another city or service. There is no offset field, so a second run of the same link can return the same agencies.
- Summary record: key-value store `OUTPUT`, with a status of `DATA`, `PARTIAL`, `EMPTY`, `BLOCKED`, `TIMEOUT` or `REJECTED`, delivered and attempted counts, the stop reason and warnings.
- `BLOCKED` means that Clutch showed a browser check on every page. It is a failed run, not "no agencies". Only the start fee is charged. Offer to try again later.
