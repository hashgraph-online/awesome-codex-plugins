# Actor contracts

Prices are Apify Store pay-per-event prices on the FREE tier as of 2026-12-11; paid Apify plans pay the same or less, up to 40 percent less on the top tiers depending on the Actor. A record is charged when it is written to the dataset (exceptions are noted per Actor). Every run also charges one start event per started GB of the Actor's default memory. Schemas, prices and limits were read from the Actors' live default builds on 2026-12-11. The output shapes of the first eight Actors were checked against live runs on 2026-11-04; the six Actors added on 2026-12-11 are documented from their listings (see the note at the end).

All Actors belong to Apify user `muhammadafzal`. An Actor's own tool is named after the Actor ID with `/` replaced by `--`, for example `muhammadafzal--google-maps-scraper` (some apps add a server prefix, turn hyphens into underscores, or shorten a long name and add a suffix; match on the start of the Actor slug). Where no such tool exists, start the Actor with `call-actor`: `actor` is the full name `muhammadafzal/<slug>` and `input` is the input shown below. Either tool returns the run (`runId`, `status`, `storages.datasets.default.id`, `storages.keyValueStores.default.id`), not the rows. If a tool response already includes dataset items, use them; otherwise fetch them with `get-dataset-items`.

Run options (`memory`, `timeout`, `maxTotalChargeUsd`) go in the tool's `callOptions`, never inside `input`. Send only the input fields listed below. Every Actor handles its own network routing internally, so nothing else is needed.

## Shared rules

- `maxResults` is the spending control. Always set it to the number the user asked for, plus the extra rows of the step "Size the run" when every row must have a phone number or a website. Never leave the default.
- Google Maps lists about 120 places for one search. Asking for more from one search rarely adds rows; split the area into several cities, ZIP codes or neighbourhoods instead.
- Several Actors fill in a default place when the location field is omitted (BBB: Phoenix, AZ; Yellow Pages Canada: Toronto, ON; real estate: Miami, FL). Always send the location the user asked for.
- A search that finds nothing charges only the start event. Blocked requests never charge a record.
- Always compute a cost from the prices in this file. A run response can include usage or cost fields (for example `usageTotalUsd`); those depend on the account and its plan, so never report them as the cost.
- The key-value record named per Actor explains the run: how many rows were delivered, why it stopped, and warnings. Read it whenever fewer rows than requested came back.

---

## Google Maps, any niche: `google-maps-scraper`

Price: USD 0.004 per place, start USD 0.006251 (256 MB, one event). `maxResults` 1 to 200 per search (default 20), up to 200 searches per run, and `maxTotalResults` (0 to 10,000) caps the whole run. Every Apify plan, including the free plan, uses the full limits; the earlier cap of 20 places per run on free plans no longer applies. A place found by several searches is saved and charged once. Typical duration: 11 seconds for 20 places.

Input, one or more full queries:
```json
{
  "searchQueries": ["dentists in Boulder CO", "orthodontists in Boulder CO"],
  "maxResults": 50,
  "countryCode": "us",
  "languageCode": "en",
  "includePhotos": false,
  "minRating": 0
}
```
Input, one business type in several cities:
```json
{
  "searchQueries": ["plumbers"],
  "locations": ["Houston TX", "Phoenix AZ", "Chicago IL"],
  "maxResults": 50,
  "maxTotalResults": 150,
  "countryCode": "us",
  "languageCode": "en",
  "includePhotos": false
}
```
- `searchQueries`: each entry is one search. Without `locations`, write "<business type> in <place>". With `locations`, write the business type only: every query is searched in every location as "<query> in <location>". `maxResults` applies per search.
- `maxTotalResults`: cap on places saved across all searches (0 means no cap beyond `maxResults` per search). Set it to the total you want, extra rows included, whenever a run has more than one search.
- `startUrls`: optional Google Maps search URLs, as `[{"url": "https://www.google.com/maps/search/plumbers+in+Denver+CO"}]`. Single place pages are not supported.
- `countryCode`: `us`, `gb`, `ca`, `au`, `de`, `fr`, `es`, `it`, `jp`, `br`, `in`, `mx`. `languageCode`: `en`, `es`, `fr`, `de`, `it`, `pt`, `ja`, `ko`, `zh-CN`.
- `locationCoords`: optional "lat,lng" string; when set, keep only the business type in the query for exact targeting.
- `minRating`: 0 to 5; use 4 when the user wants only well-rated businesses.
- `includePhotos: false` keeps rows small (the default is true).

Dataset row (camelCase): `placeId`, `title`, `address`, `city`, `region` (state or province), `postalCode`, `countryCode`, `phoneNumber`, `website`, `rating`, `ratingCount`, `latitude`, `longitude`, `type`, `types[]`, `priceLevel`, `openingHours` (object of day to hours, or null), `description` (always null), `thumbnailUrl`, `cid`, `fid`, `googleUrl`, `isClaimed`, `searchQuery`, `scrapedAt`. No emails and no review text.

Key-value record `OUTPUT`: `status`, `stopReason`, `delivered`, `queries[]` (per query: `query`, `found`, `delivered`, `duplicates`, `filteredByRating`, `outcome`), `skippedQueries` (count), `settings` (the effective settings), `finishedAt`. When many searches in a row find no new places the run stops early and lists the skipped queries.

---

## Contractor trades: `contractor-lead-scraper`

Price: USD 0.05 per enriched lead, start USD 0.00005 (one event). One trade per run in one city (`location`) or up to 50 cities (`locations`), about 120 places per search; `maxResults` 1 to 500 (default 50) applies to the whole run and is shared across the locations. **A lead is charged only when it has a phone, website or email**; leads with only a name are saved free. Apify requires `callOptions.maxTotalChargeUsd` of at least 0.05005 for this Actor, the start fee plus one lead; a lower limit is rejected before the run starts. A limit of exactly `maxResults` × 0.05 stops one lead short, so add 0.01. Website reading takes 2 to 10 seconds per lead, four leads at a time (20 leads took 6 to 45 seconds, 100 leads 164 seconds). The default run limit is 5 minutes, and a run that reaches it keeps the leads already saved: pass `callOptions.timeout: 1200` above about 100 leads.

Input:
```json
{
  "businessType": "Roofer",
  "locations": ["Tampa, FL", "Orlando, FL"],
  "maxResults": 50,
  "enrichEmails": true,
  "verifyEmails": true,
  "enrichSocials": true,
  "extractLicenseNumber": true,
  "extractServiceAreas": true,
  "outputFormat": "full"
}
```
- `businessType`: the general trades `HVAC Company`, `Plumber`, `Roofer`, `Electrician`, `General Contractor`, `Landscaper`, `Painter`, `Pest Control`; the HVAC specialties `AC Repair Service`, `Heating Contractor`, `Air Conditioning Contractor`, `Furnace Repair Service`, `Duct Cleaning Service`, `Commercial HVAC Contractor`, `Refrigeration Service`, `Indoor Air Quality Company`; the electrical specialties `Residential Electrician`, `Commercial Electrician`, `Industrial Electrician`, `Electrical Contractor`, `Solar Installer`, `EV Charging Station Installer`, `Low Voltage Electrician`, `Emergency Electrician`, `Generator Installer`; or `Custom`. With `Custom`, also send `searchQuery`: a full Google Maps query such as "concrete contractors in Tampa, FL" with one `location`, or the trade only ("pool builders") when `locations` is filled.
- `location`: one "City, ST" or ZIP code; ignored when `locations` is filled. `locations`: up to 50 cities or ZIP codes searched in one run. Any text Google Maps understands is accepted, but runs on record use US cities.
- `startUrls`: optional Google Maps search or place URLs, as `[{"url": "..."}]`; when set, `businessType`, `location` and `searchQuery` are ignored.
- `enrichEmails` opens the business website (home page plus up to two contact, about or service pages) and keeps up to 5 emails. `verifyEmails` looks up whether each email's domain can receive mail; it contacts no mail server and confirms no mailbox. Turn `enrichEmails` off when only phones are needed; the price is the same.
- `extractLicenseNumber` and `extractServiceAreas` (both default true) read the license number and the cities served from the same pages; many contractors publish neither.
- `deduplicateResults` (default true) saves one lead per phone number; it need not be sent.
- `outputFormat`: `full` for the fields below; `hubspot` or `salesforce` return columns named for those CRMs' contact imports.

Dataset row (snake_case): `business_name`, `business_type`, `category`, `services[]`, `emergency_service` (true when the website advertises 24/7 or emergency service, otherwise null), `license_number`, `service_areas[]` (at most 15), `phone`, `email`, `email_verified` (`false` when the domain cannot receive mail, otherwise null; never true), `email_verification_status` (`mx_only`: the domain has a mail server | `dns_only`: only a web address | `unverified`: it cannot receive mail, or `verifyEmails` was off | `unknown`: the lookup failed | null without an email), `email_verification_note`, `all_emails[]` of `{address, verified, status, verificationNote}`, `website`, `address`, `rating`, `review_count`, `hours` (one string, "Monday: 7 AM–7 PM; Tuesday: ..."), `facebook`, `instagram`, `linkedin`, `twitter`, `google_maps_url`, `place_id`, `latitude`, `longitude`, `scraped_at`, `source_url`. A `twitter` value of `https://twitter.com/intent/tweet?text=` is a share button, not a profile; show it as empty. An `email` on a consumer domain (gmail.com and similar) was published on the business website. The status `unknown` says nothing about the address. Website fields (`services`, `license_number`, `service_areas`, emails, socials) are null when the listing has no website.

Key-value record `OUTPUT`: `status` (`SUCCEEDED` | `BLOCKED` | `FAILED`), `searchQuery`, `leadsSaved`, `leadsCharged`, `leadsWithoutContactNotCharged`, `stopReason` (`maxResults reached` | `all Google Maps results processed` | `no matching businesses`), `error`, `finishedAt`. The run ends FAILED when Google blocked the search; nothing is charged then.

---

## Dentists, worldwide: `worldwide-dentist-scraper`

Price: USD 0.05 per listing, start USD 0.005 (256 MB, one event). Several locations per run; each location is one Google Maps search of about 120 places; `maxResults` 1 to 5,000 (default 20) applies to the whole run. **Charged whether or not an email was found** (about half of the practices in the listing's 20-practice Austin run had one). Duplicates across searches are delivered once. Free and paid plans have the same limits. Allow 1 to 4 seconds per listing with email extraction on.

Input:
```json
{
  "searchQuery": "dentist",
  "locations": ["Denver, CO", "Boulder, CO"],
  "maxResults": 40,
  "language": "en",
  "includeEmails": true
}
```
- `searchQuery`: `dentist`, `orthodontist`, `pediatric dentist`, `cosmetic dentist`, `dental implants` and similar.
- Use `locations` for one or more places; `location` (single string) is ignored when `locations` is set. Works in any country; `language` picks the text language (`en`, `es`, `fr`, `de`, `pt`, `it`, `ja`, `ko`, `zh-CN`, `ar`, `hi`, `ru`, `nl`, `pl`, `tr`).
- `startUrls`: optional Google Maps search URLs (not single-place URLs).
- `includeEmails: false` is faster but costs the same.

Dataset row (snake_case): `business_name`, `category`, `specialties`, `address`, `city`, `state`, `postal_code`, `country`, `phone`, `email`, `website`, `google_maps_url`, `rating`, `reviews_count`, `latitude`, `longitude`, `opening_hours` (one string, "Monday: 8 AM–5 PM, Tuesday: ..."), `accepts_new_patients` (always null: Google Maps does not show it), `scraped_at`, `source_url`. `specialties` is one comma-separated string.

Key-value record `OUTPUT`: `status`, `delivered`, `requestedMaxResults`, `searches`, `failedSearches`, `stopReason`, `warnings[]`, `emails` (stats, or null when extraction was off), `finishedAt`.

---

## Restaurants: `google-maps-restaurant-scraper`

Price: USD 0.004001 per restaurant, start USD 0.006251 (256 MB). One search per run, `maxResults` 1 to 120. Default run timeout is 180 seconds; pass `callOptions.timeout: 600` for more than 40 restaurants with reviews. Blocked or empty searches charge nothing.

Input:
```json
{
  "searchQuery": "pizza",
  "location": "Boulder, CO",
  "maxResults": 40,
  "scrapeReviews": true,
  "maxReviewsPerPlace": 5,
  "scrapePhotos": false,
  "language": "en"
}
```
- `searchQuery`: cuisine, type or name ("sushi", "vegan restaurants", "coffee shops"). `location`: city, neighbourhood or region; for a ZIP code include the city.
- Google shows at most 5 reviews per place to logged-out visitors; values above 5 return 5.

Dataset row (snake_case): `restaurant_name`, `place_id`, `address` (may start with the restaurant name), `city`, `state`, `postal_code`, `country`, `latitude`, `longitude`, `phone`, `website`, `menu_url`, `rating`, `review_count`, `price_level`, `cuisine_type`, `opening_hours` (object), `is_open`, `photos[]`, `description`, `google_maps_url`, `rating_distribution` (1 to 5 star counts), `reviews[]` of `{author, rating, date, text, ownerReply}`, `scraped_at`, `source_url`. No emails.

Key-value record `OUTPUT`: `status` (`DATA` | `EMPTY` | `BLOCKED` | `REJECTED` | `FAILED`), `message`, `query`, `requestedResults`, `effectiveLimit`, `resultsFound`, `resultsDelivered`, `reviewsDelivered`, `placesWithReviews`, `detailsFailed`, `warnings[]`, `finishedAt`. `REJECTED` means the user's maximum cost per run allows fewer than one result. `resultsFound` above `resultsDelivered` means more restaurants exist than were requested.

---

## Car dealers and auto businesses: `auto-dealer-lead-scraper`

Price: USD 0.050001 per lead, start USD 0.006251 (one event). One search per run: one `location` (required), so start one run per city. `maxResults` 1 to 500 (default 50); one Google Maps search lists about 120 places. **Charged whether or not an email was found.** Slow: leads are enriched and saved one at a time, about 40 seconds per lead (3 leads took about 2 minutes). Pass `callOptions.timeout` of about 45 seconds per requested lead plus 120 (for example 1250 for 25 leads); when less than two minutes of run time remain the run stops cleanly and keeps every saved lead.

Input:
```json
{
  "businessType": "Used Car Dealer",
  "location": "Miami, FL",
  "maxResults": 25,
  "enrichEmails": true,
  "verifyEmails": true,
  "enrichSocials": true,
  "outputFormat": "full"
}
```
- `businessType`: `Car Dealership`, `Used Car Dealer`, `Auto Body Shop`, `Auto Parts Store`, `Motorcycle Dealer`, `RV Dealer`, or `Custom`. With `Custom`, also send `searchQuery`, a full Google Maps query such as "Ford dealerships in Houston, TX".
- `location`: "City, ST", a ZIP code or a metro area. The search is not limited to the US, but the listing's checks used US cities.
- `enrichEmails` scans the dealer homepage and up to two contact, about, staff, team or sales pages and returns the first email found. Many dealer sites use contact forms only (one of three Houston dealers in the listing's test run had a public email), so treat the email as a bonus. `verifyEmails` is a DNS mail-server check of the email's domain, not of the mailbox.
- `outputFormat`: `full` for the fields below; `hubspot` or `salesforce` for those CRMs' import columns.

Dataset row (snake_case): `business_name`, `business_type`, `category`, `phone`, `email`, `email_verified` (true: the email's domain accepts mail; false: it has no mail server; null: no email or the lookup failed), `website` (with any tracking parameters Google shows), `address`, `rating`, `review_count`, `hours` (one string, "Monday: 9 AM–7 PM; ...; Sunday: Closed"), `facebook`, `instagram`, `linkedin`, `twitter`, `google_maps_url`, `place_id` (a Google feature ID such as `0x8640bd8762a5c033:0x7799b4c2e8296b4b`, not the `ChIJ...` place ID the other Google sources return), `latitude`, `longitude`, `scraped_at`, `source_url`. Places are deduplicated by name within a run.

Key-value record: none documented. Use the dataset count and the run's status message. A search that finds no places charges only the start events; if Google Maps cannot be loaded the run ends FAILED and no lead is charged.

---

## Law firms: `lawyer-lead-scraper`

Price: USD 0.025001 per lead. A start event is listed at USD 0.00739, but the listing says current runs charge only the lead event: estimate with the lead price and add at most USD 0.00739 per run. Several locations per run; each search stops after about 15 firms, so expect 15 to 20 leads per location and add locations for a bigger list. `maxResults` 1 to 2,000 (default 50) applies to the whole run. **Charged whether or not an email was found.** About 30 seconds per lead (a 3-lead run took 116 seconds). The default run timeout is 300 seconds, which fits about 8 leads: pass `callOptions.timeout` of about 35 seconds per requested lead plus 60 (for example 950 for 25 leads). The run stops starting new leads about 45 seconds before its timeout and keeps every saved lead.

Input:
```json
{
  "businessType": "Family Lawyer",
  "locations": ["Denver, CO", "Boulder, CO"],
  "maxResults": 30,
  "enrichEmails": true,
  "verifyEmails": true,
  "enrichSocials": true,
  "extractAttorneyNames": false,
  "outputFormat": "full"
}
```
- `businessType`: `Personal Injury Lawyer`, `Criminal Defense Attorney`, `Family Lawyer`, `Immigration Lawyer`, `Bankruptcy Attorney`, `Estate Planning Attorney`, `Corporate Lawyer`, `Employment Lawyer`, `Divorce Attorney`, `DUI Attorney`, `Real Estate Attorney`, or `Custom`. With `Custom`, also send `searchQuery` with the practice area only ("workers compensation lawyer"); it is searched in each location.
- `location`: one "City, ST"; ignored when `locations` is filled. `locations`: several cities, each searched separately. The search works wherever Google Maps does, but address and phone parsing are tuned for US listings.
- `startUrls`: optional Google Maps search URLs (read as results pages) or place URLs (each becomes one lead), as `[{"url": "..."}]`; when set, `businessType` and the locations are ignored.
- `enrichEmails` reads the firm's home, contact, about, team and attorneys pages (at most five). `verifyEmails` looks up the mail (MX) records of the email's domain; it sends no mail and tests no mailbox.
- `extractAttorneyNames` adds `attorney_name` and `attorney_title` from the firm's site (best effort, often null). Send `false` unless the user asks for a named contact at each firm.
- `deduplicateResults` (default true) and `maxWebsitePages` (default 5; higher values add nothing) need not be sent. `outputFormat`: `full`, `hubspot` or `salesforce`.

Dataset row (snake_case): `name`, `category`, `phone`, `address`, `website`, `email`, `email_verified`, `email_verification_status` (`deliverable` | `undeliverable` | `unknown` | `not_verified`), `email_verification_note`, `all_emails[]` of `{address, verified, status, verificationNote}` (up to 10), `practice_areas[]` (up to 10), `attorney_name`, `attorney_title`, `social_links` (object with facebook, instagram, linkedin, twitter, youtube, tiktok), `rating`, `review_count` (both null when the results list does not show them), `maps_url`, `source_url`, `scraped_at`. `deliverable` means the email's domain has a mail server, so the address can still bounce. Emails are usually shared inboxes such as `info@` or `intake@`.

Key-value record `SUMMARY`: the leads saved and whether the run stopped early for its timeout; the run's status message says the same.

---

## Real estate agents and brokerages: `realtor-lead-scraper`

Price: USD 0.040001 per lead, start USD 0.006251 (256 MB, one event). Several locations per run, about 120 places per search; `maxResults` 1 to 1,000 (default 50) for the whole run and `maxResultsPerLocation` 0 to 120 (0 means no per-location cap). **Charged whether or not an email was found** (one of three leads in the listing's Miami run had one). Fast: 3 leads with website visits took about 8 seconds.

Input:
```json
{
  "businessType": "Real Estate Agent",
  "locations": ["Austin, TX", "Phoenix, AZ"],
  "maxResults": 40,
  "maxResultsPerLocation": 20,
  "enrichEmails": true,
  "enrichSocials": true,
  "outputFormat": "full"
}
```
- `businessType`: `Real Estate Agent`, `Real Estate Broker`, `Property Manager`, `Mortgage Lender`, `Home Inspector`, `Title Company`, or `Custom`. With `Custom`, also send `searchQuery`, a full Google Maps query such as "commercial real estate brokers in Chicago, IL".
- `locations`: cities ("City, ST"), ZIP codes, neighbourhoods or metro areas. Always set it: when omitted the Actor searches Miami, FL.
- `countryCode` (default `us`) and `languageCode` (default `en`) localize the search, for example `ca` or `gb`; the listing's runs were all US searches.
- `enrichEmails: false` returns Google Maps data only and is faster; the price is the same. `verifyEmails` need not be sent: mailboxes cannot be checked from the platform.
- `outputFormat`: `full`, `hubspot` or `salesforce`.

Dataset row (camelCase): `name`, `category`, `businessType`, `address`, `location` (the place searched), `latitude`, `longitude`, `phone`, `website`, `rating`, `reviewCount`, `email`, `allEmails[]`, `emailVerified` (always false), `emailVerificationStatus` (`unknown` for a found email, `not_verified` when none was found), `emailVerificationNote`, `socialLinks` (object with facebook, instagram, linkedin, twitter, youtube, tiktok), `mapsUrl`, `placeId`, `sourceUrl`, `scrapedAt`. Emails are collected as the website shows them and are never mailbox-verified. The main email is sometimes the website platform's address, not the agent's: compare its domain with `website` before presenting it.

Key-value record `OUTPUT`: the status, leads delivered, stop reason, searches and the email check outcome.

---

## Yellow Pages USA: `yellow-pages-us-scraper`

Price: USD 0.0112 per listing, start USD 0.018836 (256 MB, one event). Several terms and locations per run (every term is crossed with every location); `maxResults` caps the whole run (default 20, 0 means up to 10,000, same on free plans); `maxPagesPerSearch` 1 to 50 (default 3) with about 30 listings per page. Fast: a few seconds per page.

Input:
```json
{
  "searchTerms": ["plumber"],
  "locations": ["Boston, MA"],
  "maxResults": 60,
  "maxPagesPerSearch": 3,
  "sortBy": "default",
  "includeReviews": false
}
```
- `locations`: "City, ST" or 5-digit ZIP. `startUrls`: yellowpages.com search, city-category or profile URLs instead of terms.
- `sortBy`: `default`, `distance`, `name`, `rating`. `includeReviews: true` opens each profile (slower) and adds `reviews[]` (`maxReviewsPerBusiness`, default 10, 0 for all), map coordinates, `services[]` and `paymentMethods[]`; without it `coordinates` holds nulls and those two lists are empty.

Dataset row (camelCase): `name`, `phone`, `email` (rare: Yellow Pages shows an email for few businesses), `website`, `address` (object) and `addressFormatted`, `coordinates`, `categories[]`, `primaryCategory`, `services[]`, `paymentMethods[]`, `hours` (object such as `{"mo-su": "open 24 hours"}`), `rating`, `reviewCount`, `reviews`, `socialLinks` (object with facebook, instagram, linkedin, twitter, youtube), `logo`, `photos[]`, `claimed`, `bbbAccredited`, `yearsInBusiness`, `description`, `tagline`, `isAd`, `yellowPagesId`, `profileUrl`, `sourceUrl`, `searchTerm`, `searchLocation`, `scrapedAt`. Drop rows where `isAd` is true unless the user wants advertisers.

Key-value record `OUTPUT`: `ok`, `status` (`succeeded` | `empty` | `blocked` | `invalid_input`), `message`, `deliveredCount`, `chargedCount`, `stopReason` (`completed` | `result_limit` | `charge_limit` | `time_limit` | `aborted`), `pagesFetched`, `warnings[]`, `finishedAt`. Blocked or invalid runs end FAILED with no record charges.

---

## Yellow Pages Canada: `yellow-pages-ca-scraper`

Price: USD 0.005001 per listing, start USD 0.006251 per GB (2 GB default, so USD 0.0125). Several terms and locations per run; `maxResults` caps the run (default 20, 0 means no cap up to 10,000 page requests); `maxPagesPerSearch` 1 to 100, about 50 listings per page. Default timeout 300 seconds; pass `callOptions.timeout: 900` for more than 200 listings or when `extractDetails` is on.

Input:
```json
{
  "searchTerms": ["plumber"],
  "locations": ["Toronto, ON"],
  "maxResults": 60,
  "maxPagesPerSearch": 3,
  "extractDetails": false,
  "sortBy": "default"
}
```
- `locations`: "City, Province" such as "Vancouver, BC". When empty the Actor searches Toronto, ON, so always set it.
- `extractDetails: true` opens each listing page and adds coordinates, hours, services, payment methods, social links and logo, and roughly doubles the run time; `includeReviews` needs it too (`maxReviewsPerBusiness`, default 30).
- `sortBy`: `default`, `distance`, `name`, `rating`.

Dataset row (camelCase): `businessName`, `phone`, `email`, `website`, `address` (`{street, city, province, postalCode}`), `addressFormatted`, `coordinates`, `categories[]`, `primaryCategory`, `rating`, `reviewCount`, `hours`, `socialLinks`, `logo`, `photos[]`, `services[]`, `paymentMethods[]`, `yearsInBusiness`, `claimed`, `profileUrl`, `yellowPagesId`, `searchTerm`, `searchLocation`, `sourceUrl`, `scrapedAt`, `reviews[]`. `email`, `yearsInBusiness` and `claimed` exist but stay empty: YellowPages.ca business pages do not show them, so this source adds no emails.

Key-value record: none. Use the dataset count and the run's `statusMessage` ("Saved N Canadian business listings ...; stop reason: ...; charged N business-scraped events").

---

## Yellow Pages Australia: `yellow-pages-au-scraper`

Price: USD 0.005001 per business, start USD 0.011256 (1 GB default, one event). Several terms and locations per run (every term is crossed with every location); `maxResults` caps the whole run (default 100, 0 means no cap up to 100,000, so always set it); `maxPagesPerSearch` 1 to 50 (default 5). Every business profile is opened, so runs are slow: about 15 seconds per business (a 10-business search took about 2.5 minutes). Pass `callOptions.timeout` of about 15 seconds per requested business plus 120; when less than about 75 seconds of the timeout remain the Actor opens no new pages and finishes with the businesses already saved.

Input:
```json
{
  "searchTerms": ["plumber"],
  "locations": ["Sydney, NSW"],
  "maxResults": 20,
  "maxPagesPerSearch": 2,
  "sortBy": "default",
  "includeReviews": false
}
```
- `locations`: "City, ST" ("Sydney, NSW"), a suburb with postcode ("Melbourne, VIC 3000") or a postcode ("2000"). `startUrls`: yellowpages.com.au search, location-category, national category or profile URLs instead of terms.
- `sortBy`: `default`, `distance`, `alpha`, `rating` (`alpha`, not `name` as in the US and Canada Actors). `includeReviews: true` adds `reviews[]` (`maxReviewsPerBusiness`, default 30, 0 for all) and makes the run slower.

Dataset row (camelCase): `name`, `phone`, `email`, `website`, `address` (`{street, city, state, postalCode, country}`), `addressFormatted`, `coordinates` (`{lat, lng}`), `categories[]`, `primaryCategory`, `services[]`, `paymentMethods[]`, `hours` (object), `rating`, `reviewCount`, `reviews`, `socialLinks` (object with facebook, instagram, linkedin, twitter, youtube), `logo`, `photos[]`, `claimed`, `abnRegistered` (null when the profile shows no ABN reference), `yearsInBusiness`, `description`, `tagline`, `isAd`, `yellowPagesId`, `profileUrl`, `sourceUrl`, `searchTerm`, `searchLocation`, `scrapedAt`. `email` is filled only when the profile shows one; many listings do not. Duplicates across searches are saved and charged once.

Key-value record `SUMMARY`: `status` (`SUCCEEDED` | `EMPTY` | `BLOCKED` | `FAILED` | `TIME_LIMIT`), `stopReason`, `delivered`, `chargedResultEvents`, `duplicatesSkipped`, `blockedRequests`, `failedRequests`, `pagesSkippedForTimeLimit`, `timeLimitReached`. When the site refuses every requested page the run ends FAILED with no result charges.

---

## Gelbe Seiten, Germany: `gelbe-seiten-scraper`

Price: USD 0.009 per business with detail pages on (the default), or USD 0.005 per business with detail pages off. Each business is charged once, at one of the two prices, never both. Start USD 0.005 (256 MB, one event). One search per run (`searchQuery` plus `location`) or `startUrls`; `maxResults` 1 to 10,000 (default 50). Requests are paced to about 60 per minute: 10 businesses took 21 to 35 seconds with detail pages and 6 seconds without.

Input:
```json
{
  "searchQuery": "Zahnarzt",
  "location": "Hamburg",
  "maxResults": 20,
  "scrapeDetailPages": true
}
```
- `searchQuery`: a branch, profession or business name in German ("Rechtsanwalt", "Maler", "Restaurant", "Kfz-Werkstatt"). Translate the user's niche into the German branch word and say which word you used.
- `location`: a German city, postal code or region ("Berlin", "München", "10115", "Nordrhein-Westfalen").
- `startUrls`: gelbeseiten.de search-result URLs (`/branchen/...`) or business pages (`/gsbiz/...`), as `[{"url": "..."}]`, instead of a search.
- `scrapeDetailPages: true` opens each business page for phone, email, website, opening hours, description and coordinates. With `false` the rows carry name, category, address, open status and rating only, and the contact fields are usually null.

Dataset row (camelCase): `businessName`, `category`, `street`, `postalCode`, `city`, `district`, `phone`, `phoneSecondary`, `email`, `website`, `openingHours` (object by weekday with German text such as "Ruhetag"), `openStatus`, `rating`, `reviewCount`, `description`, `paymentMethods`, `partnerStatus`, `latitude`, `longitude`, `detailUrl`, `sourceUrl`, `scrapedAt`. Fields are null when the business does not list them; email, website, rating and payment methods are often missing. Duplicates are removed within a run.

Key-value record `OUTPUT`: the outcome, stop reason, businesses requested and delivered, charged events, failed requests and warnings.

---

## Yelp: `yelp-scraper`

Price: USD 0.004114 per business, start USD 0.006251 (1 GB default, one event). Several terms and locations per run; `maxResults` 1 to 500 (default 25) caps the whole run; `maxPagesPerSearch` 1 to 20 (default 3), requested one after another with a short delay.

Input:
```json
{
  "searchTerms": ["plumbers"],
  "locations": ["Austin, TX"],
  "maxResults": 30,
  "maxPagesPerSearch": 3,
  "includeReviews": false
}
```
- `locations`: cities, regions or postal codes. `startUrls`: full `https://www.yelp.com` search or business URLs, as `[{"url": "https://www.yelp.com/biz/..."}]`, for businesses you already know.
- `includeReviews: true` adds the first visible reviews of each business (`maxReviewsPerBusiness` 1 to 20, default 5) and makes the run slower. It is not the full review history.

Dataset row (camelCase): `name`, `yelpUrl`, `rating`, `reviewCount`, `priceRange`, `categories[]`, `phone`, `website` (can be a Yelp redirect link when that is the only public link), `address` (one string), `latitude`, `longitude`, `isClaimed`, `reviews[]`, `providerDescription`, `sourceQuery`, `sourceLocation`, `scrapedAt`, `_warnings[]`. No emails. When Yelp refuses the page, the Actor falls back to public search-result snippets for the same search: those rows carry a note in `_warnings` and often lack the rating, phone and website. Present such rows as partial and never fill the gaps yourself.

Key-value record `OUTPUT`: `outcome` (`data` | `empty` | `rejected` | `blocked`), the businesses requested and delivered, warnings, the stop reason, charged business events and the route that delivered.

---

## BBB profiles: `bbb-business-scraper`

Price: USD 0.025 per profile, start USD 0.005 (256 MB, one event). `maxResults` 1 to 1,000 (default 10); `maxPagesPerSearch` 1 to 25 (default 3). About 35 seconds for a 3-profile keyword search, 20 to 30 seconds per profile URL. Pass `callOptions.timeout: 900` for more than 15 profiles. One row per business even when BBB lists several locations.

Input, keyword search:
```json
{
  "searchQuery": "plumber",
  "location": "Phoenix, AZ",
  "country": "US",
  "maxResults": 10,
  "maxPagesPerSearch": 2,
  "includeReviews": false,
  "includeComplaints": false
}
```
Input, known businesses: `startUrls` with bbb.org `/us/.../profile/...` or `/ca/.../profile/...` URLs, or a `searchQuery` set to the company name, phone number, website or email with `"location": ""`. Send the empty string explicitly: the field's default is "Phoenix, AZ", so an omitted `location` narrows the lookup to Phoenix. `country`: `US` or `CA`.

Dataset row (snake_case): `business_name`, `profile_url`, `country`, `address`, `phone`, `email` (always null: BBB obscures profile emails), `website`, `categories[]`, `description`, `bbb_rating` (letter grade such as `A+`, or null when BBB shows none), `is_accredited`, `years_in_business`, `bbb_file_opened`, `business_started`, `entity_type`, `local_bbb`, `review_rating`, `review_count`, `complaint_count`, `reviews[]`, `complaints[]`, `management_contacts[]` (strings such as "Mr. J. Smith, Owner"; show them only when the user asks who runs the business), `additional_websites[]`, `payment_methods[]`, `hours`, `scraped_at`, `source_url`.

Key-value record `OUTPUT`: `status` (`SUCCEEDED` | `BLOCKED`), `stop_reason`, `records_emitted`, `records_charged`, `search_pages_visited`, `profile_urls_discovered`, `failed_requests`, `completed_at`. A profile that BBB has removed is skipped and not charged. If every request fails the run ends FAILED with no charges.

---

## Email validation: `email-address-validator`

Price: USD 0.001501 per address checked (about USD 1.50 per 1,000), start USD 0.006251 (one event). Up to 10,000 unique addresses per run (`maxEmails`, default 1,000). Every processed address is charged, including invalid ones. A 3-address run took about 2 seconds; allow about 0.5 seconds per address. It never sends mail and never logs in anywhere.

Input:
```json
{
  "emails": ["info@example.com", "sales@example.org"],
  "checkDns": true,
  "checkMx": true,
  "allowDisposable": false,
  "allowRoleAccounts": true,
  "outputInvalidOnly": false,
  "maxEmails": 1000
}
```
- `emailText`: optional pasted text; every address found in it is added. Duplicates are removed case-insensitively.
- `outputInvalidOnly: true` writes only invalid rows (all are still charged).

Dataset row (camelCase): `email`, `normalizedEmail`, `isValid`, `status` (`valid` | `risky` | `invalid`), `confidence` (0 to 1), `syntaxValid`, `domain`, `domainAscii`, `localPart`, `dnsChecked`, `domainHasDns`, `mxChecked`, `mxRecords[]`, `hasMx`, `isDisposable`, `isRoleAccount`, `isFreeProvider`, `reasons[]`, `checkedAt`.

Status meaning: `invalid` fails a hard check (syntax, no DNS, no MX, disposable domain). `risky` is usable but lower quality: a consumer free-provider domain (gmail.com, outlook.com, yahoo.com always come back `risky` with confidence 0.65), a role account when `allowRoleAccounts` is false, or a run with DNS or MX checks off. `valid` passed every enabled check. For business lists, keep `valid` and `risky` rows and flag `risky`; drop `invalid`.

Key-value record `OUTPUT`: `summary` (`total`, `valid`, `risky`, `invalid`, `chargedEvents`, `estimatedPpeCostUsd`, `stopReason`, `notStored[]`, `checkedAt`), `datasetUrl`.

---

## Cost formula

cost = runs × start fee + charged rows × per-row price.

Price table (FREE tier):

| Actor | Per row | Start per run | Runs needed |
|---|---|---|---|
| `google-maps-scraper` | USD 0.004 | USD 0.006251 | one run holds up to 200 searches |
| `google-maps-restaurant-scraper` | USD 0.004001 | USD 0.006251 | one per search |
| `yelp-scraper` | USD 0.004114 | USD 0.006251 | one run holds several terms and locations |
| `yellow-pages-ca-scraper` | USD 0.005001 | USD 0.0125 | one run holds several terms and locations |
| `yellow-pages-au-scraper` | USD 0.005001 | USD 0.011256 | one run holds several terms and locations |
| `gelbe-seiten-scraper` | USD 0.009 with contact data, USD 0.005 without | USD 0.005 | one per search |
| `yellow-pages-us-scraper` | USD 0.0112 | USD 0.018836 | one run holds several terms and locations |
| `bbb-business-scraper` | USD 0.025 | USD 0.005 | one per search, or one for a list of profile URLs |
| `lawyer-lead-scraper` | USD 0.025001 | none charged today (listed at USD 0.00739) | one run holds several locations |
| `realtor-lead-scraper` | USD 0.040001 | USD 0.006251 | one run holds several locations |
| `worldwide-dentist-scraper` | USD 0.05 | USD 0.005 | one run holds several locations |
| `contractor-lead-scraper` | USD 0.05, only for leads with a phone, website or email | USD 0.00005 | one per trade, up to 50 locations |
| `auto-dealer-lead-scraper` | USD 0.050001 | USD 0.006251 | one per city |
| `email-address-validator` | USD 0.001501 | USD 0.006251 | one per 10,000 addresses |

Examples on the FREE tier: 20 Google Maps places ≈ USD 0.086; 100 Google Maps places in 2 queries ≈ USD 0.41; 25 contractor or HVAC leads ≈ USD 1.25; 30 dentists ≈ USD 1.505; 40 restaurants with reviews ≈ USD 0.166; 25 car dealers ≈ USD 1.26; 20 law firms ≈ USD 0.50; 40 real estate leads ≈ USD 1.61; 60 Yellow Pages US listings ≈ USD 0.69; 60 Yellow Pages Canada listings ≈ USD 0.31; 20 Yellow Pages Australia listings ≈ USD 0.11; 20 Gelbe Seiten businesses with contact data ≈ USD 0.185; 30 Yelp businesses ≈ USD 0.13; 10 BBB profiles ≈ USD 0.255; validating 200 emails ≈ USD 0.31.

Quote costs as "about": contractor and HVAC leads without any contact detail are free, empty searches charge only the start fee, and the user's Apify plan tier may be discounted.

## Verification note

Live runs on 2026-11-04 (2 to 4 rows each, minimal input) confirmed the dataset fields and key-value records for the first eight Actors: Google Maps (3 dentists in Boulder, `OUTPUT` as listed), contractor (3 roofers in Tampa, emails and `OUTPUT` as listed), dentist (3 in Boulder, `OUTPUT` as listed), restaurant (3 pizza places in Boulder with 6 reviews, `OUTPUT.status` was `DATA`), Yellow Pages USA (3 plumbers in Boston, `OUTPUT` as listed), Yellow Pages Canada (3 plumbers in Toronto with `extractDetails`, no record), BBB (2 plumbers in Phoenix, `OUTPUT` as listed) and the email validator (4 addresses, `OUTPUT` as listed).

On 2026-12-11 the input schema, prices, limits and README of all fourteen Actors were re-read from their live listings, and this file was brought in line. Changes since November: Google Maps lost its free-plan cap and gained `locations`, `startUrls`, `maxTotalResults` and the `region` field; the contractor Actor gained `locations` (up to 50 cities per run), HVAC and electrical specialties, `services`, `emergency_service`, `license_number` and `service_areas`; the BBB start fee fell to USD 0.005 and its `email` is always null; the dentist Actor's `accepts_new_patients` is always null; Yellow Pages Canada returns no emails.

On 2026-12-25 the contractor Actor was read again and run twice (3 HVAC companies in Dallas, 20 roofers in Tampa). Its smallest accepted charge limit fell from USD 1.00 to USD 0.05005, its default run limit is 5 minutes, and its email check now covers the domain only: `mx_only` is new, and `smtp_verified` is gone because Apify's servers cannot connect to mail servers, so no run ever returned it.

The six Actors added on 2026-12-11 (car dealers, law firms, real estate, Yellow Pages Australia, Gelbe Seiten, Yelp) are documented from their live input schema, dataset schema and README. Their output has not yet been checked against a live run through this plugin, so trust the rows over this file where they differ. Yellow Pages Australia returned unrelated nationwide listings for a Sydney plumber search in the 2026-11-04 test; its listing reports the search repaired that day. Check that the rows' `address` matches the requested location, and if it does not, say so and fall back to Google Maps with `countryCode: "au"`.

The former HVAC and electrician lead Actors are merged into the contractor Actor: route those requests there.
