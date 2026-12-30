# Normalized lead schema

Every source is mapped to these columns so lists from different Actors can be merged, deduplicated and exported the same way. Keep the source's original row available for the user on request, but present and export the normalized columns.

| Column | Type | Google Maps | Contractor / HVAC | Dentist | Restaurant | Yellow Pages US / CA | BBB |
|---|---|---|---|---|---|---|---|
| `name` | string | `title` | `business_name` | `business_name` | `restaurant_name` | `name` / `businessName` | `business_name` |
| `category` | string | `type` | `category` or `business_type` | `category` | `cuisine_type` | `primaryCategory` | first of `categories` |
| `phone` | string | `phoneNumber` | `phone` | `phone` | `phone` | `phone` | `phone` |
| `email` | string | null | `email` | `email` | null | `email` (US, rare; always empty for Canada) | null (BBB hides emails) |
| `emailStatus` | string | null | `email_verification_status` | null | null | null | null |
| `website` | string | `website` | `website` | `website` | `website` | `website` | `website` |
| `address` | string | `address` | `address` | `address` + city, state, postal | `address` + city, state, postal | `addressFormatted` | `address` |
| `city` | string | `city` | parsed from `address` | `city` | `city` | `address.city` | parsed |
| `postalCode` | string | `postalCode` | parsed | `postal_code` | `postal_code` | `address.postalCode` | parsed |
| `country` | string | `countryCode` | US unless stated | `country` | `country` | US / CA | `country` |
| `rating` | number | `rating` | `rating` | `rating` | `rating` | `rating` | `review_rating` |
| `reviewCount` | integer | `ratingCount` | `review_count` | `reviews_count` | `review_count` | `reviewCount` | `review_count` |
| `hours` | string | `openingHours` flattened | `hours` | `opening_hours` | `opening_hours` flattened | `hours` flattened | `hours` flattened |
| `socials` | string | null | `facebook`, `instagram`, `linkedin`, `twitter` joined | null | null | `socialLinks` joined | null |
| `trust` | string | `isClaimed` | `license_number` | null | `is_open` | `claimed`, `bbbAccredited`, `yearsInBusiness` (US only) | `bbb_rating`, `is_accredited`, `complaint_count` |
| `sourceUrl` | string | `googleUrl` | `google_maps_url` | `google_maps_url` | `google_maps_url` | `profileUrl` | `profile_url` |
| `source` | string | google-maps | contractor / hvac | dentist | restaurant | yellow-pages-us / ca | bbb |
| `placeId` | string | `placeId` | `place_id` | null | `place_id` | `yellowPagesId` | null |

The sources added on 2026-12-11 map the same way:

| Column | Car dealers | Law firms | Real estate | Yellow Pages AU | Gelbe Seiten | Yelp |
|---|---|---|---|---|---|---|
| `name` | `business_name` | `name` | `name` | `name` | `businessName` | `name` |
| `category` | `category` or `business_type` | `category` | `category` or `businessType` | `primaryCategory` | `category` | first of `categories` |
| `phone` | `phone` | `phone` | `phone` | `phone` | `phone` | `phone` |
| `email` | `email` | `email` | `email` | `email` | `email` | null |
| `emailStatus` | `domain ok` when `email_verified` is true, `no mail server` when false | `email_verification_status` | `emailVerificationStatus` | null | null | null |
| `website` | `website` | `website` | `website` | `website` | `website` | `website` (drop Yelp redirect links) |
| `address` | `address` | `address` | `address` | `addressFormatted` | `street`, `postalCode` and `city` joined | `address` |
| `city` | parsed from `address` | parsed | parsed | `address.city` | `city` | parsed |
| `postalCode` | parsed | parsed | parsed | `address.postalCode` | `postalCode` | parsed |
| `country` | US unless stated | US unless stated | the `countryCode` sent (US by default) | AU | DE | from the searched location |
| `rating` | `rating` | `rating` | `rating` | `rating` | `rating` | `rating` |
| `reviewCount` | `review_count` | `review_count` | `reviewCount` | `reviewCount` | `reviewCount` | `reviewCount` |
| `hours` | `hours` | null | null | `hours` flattened | `openingHours` flattened | null |
| `socials` | `facebook`, `instagram`, `linkedin`, `twitter` joined | `social_links` joined | `socialLinks` joined | `socialLinks` joined | null | null |
| `trust` | null | null | null | `claimed`, `abnRegistered`, `yearsInBusiness` | `partnerStatus` | `isClaimed` |
| `sourceUrl` | `google_maps_url` | `maps_url` | `mapsUrl` | `profileUrl` | `detailUrl` | `yelpUrl` |
| `source` | auto-dealer | law-firm | real-estate | yellow-pages-au | gelbe-seiten | yelp |
| `placeId` | null (its `place_id` is a Google feature ID, not comparable) | null | `placeId` | `yellowPagesId` | null | null |

Notes on the two tables:
- Ratings come from different sites: Google for the Google Maps, contractor, dentist, restaurant, car dealer, law firm and real estate sources, the directory's own reviews for Yellow Pages, Gelbe Seiten and Yelp, and BBB customer reviews for BBB. When a merged row has ratings from two sites, keep the Google rating in `rating` and put the other in Notes with its site name.
- `emailStatus` is the source's own word. No source checks mailboxes. `mx_only` (contractors), `deliverable` (law firms) and `domain ok` (car dealers) mean the domain has a mail server, `dns_only` (contractors) means it has only a web address, and `unknown`, `unverified` and `not_verified` mean nothing was confirmed. When a contractor row has `email_verified` = `false`, write `no mail server`: that address cannot receive mail. The email validator's `valid`, `risky` or `invalid` replaces the source status once it has run.
- Niche extras without a normalized column (contractor `services`, `service_areas` and `emergency_service`, law-firm `practice_areas`, dentist `specialties`, Yelp `priceRange`, Gelbe Seiten `district`) go in the Notes column of the answer, and become extra CSV columns when the user asks for them.
- Named people (`attorney_name` from law firms, `management_contacts` from BBB) are left out unless the user asks for a named contact at the business.

## Deduplication

Two rows are the same business when any of these match after normalization:
1. same `placeId` (compare Google place IDs with each other and Yellow Pages IDs with each other, never across the two);
2. same phone after stripping everything except digits (compare the last 10 digits);
3. same website host (strip `http(s)://`, `www.`, trailing slash and paths);
4. same name after lowercasing and removing punctuation, within the same city.

When merging duplicates, keep the row with the most filled columns, and fill gaps from the others (a Yellow Pages or Gelbe Seiten email, or a Yelp phone number, can complete a Google Maps row). Record which sources contributed in `source` as "google-maps+yellow-pages-us".

## Export

CSV columns in this order: `name`, `category`, `phone`, `email`, `emailStatus`, `website`, `address`, `city`, `postalCode`, `country`, `rating`, `reviewCount`, `hours`, `socials`, `trust`, `sourceUrl`, `source`. When you can write files (a coding agent or a desktop workspace), write `<niche>-<city>-leads-<YYYY-MM-DD>.csv` in the working folder; in a chat-only app give a downloadable file, or a code block if that is not possible. For HubSpot or Salesforce imports, rename columns to `Company name`, `Phone number`, `Email`, `Website URL`, `Street address`, `City`, `Postal code`, `Country/Region`, or ask the contractor, car dealer, law firm or real estate Actor for `outputFormat: "hubspot"` or `"salesforce"` directly.
