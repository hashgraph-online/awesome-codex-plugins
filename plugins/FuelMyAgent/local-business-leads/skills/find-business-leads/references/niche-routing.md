# Niche and country routing

Pick the Actor from the user's niche and country with the first matching row. "Actor" is the Actor slug; its full name is `muhammadafzal/<slug>`, and the skill's section "How to start an Actor" says which tool starts it.

| # | User asks for | Country | Actor | Why |
|---|---|---|---|---|
| 1 | dentists, dental clinics, orthodontists, pediatric or cosmetic dentists, dental implants | any | `worldwide-dentist-scraper` | practice emails and specialties; several cities per run |
| 2 | HVAC, air conditioning, AC repair, heating, furnace, duct cleaning, refrigeration | US and Canada (best), others with nulls | `contractor-lead-scraper` with `businessType: "HVAC Company"` or one of its HVAC specialties | website emails with a check of their domains, social links, services, license number; only charged for leads with a contact detail |
| 3 | plumbers, roofers, electricians (including solar, EV charger and generator installers), general contractors, landscapers, painters, pest control, or any other trade (`Custom`) | US and Canada (best) | `contractor-lead-scraper` | same enrichment; up to 50 cities per run |
| 4 | car dealerships, used car dealers, auto body shops, auto parts stores, motorcycle or RV dealers | US (checked), others untested | `auto-dealer-lead-scraper` | website email with a domain check, social links; one city per run, about 40 seconds per lead |
| 5 | lawyers, attorneys and law firms of any practice area | US (tuned), others with weaker parsing | `lawyer-lead-scraper` | firm emails with a domain check, practice areas, social links; about 15 to 20 firms per city, about 30 seconds per lead |
| 6 | real estate agents, brokers, property managers, mortgage lenders, home inspectors, title companies | US (checked), others through `countryCode` | `realtor-lead-scraper` | website emails (not verified) and social links; several cities per run, fast |
| 7 | restaurants, cafes, coffee shops, bars, bakeries, any cuisine, or "with reviews" | any | `google-maps-restaurant-scraper` | cheapest source with review text, rating breakdown, price level, menu URL |
| 8 | any other business type, or the user wants the cheapest list, or more than 12 countries | `us`, `gb`, `ca`, `au`, `de`, `fr`, `es`, `it`, `jp`, `br`, `in`, `mx` | `google-maps-scraper` | USD 0.004 per place, up to 200 searches per run, no emails |
| 9 | a second source, "also check Yellow Pages", listings Google misses, or the user wants category, years in business and the BBB-accredited flag | US | `yellow-pages-us-scraper` | directory data; an email on few listings; services and payment methods only with `includeReviews` |
| 10 | same as 9 | Canada | `yellow-pages-ca-scraper` | set `extractDetails: true` for hours, services and social links; no emails |
| 11 | same as 9, or "Yellow Pages Australia" | Australia | `yellow-pages-au-scraper` | email when the profile shows one, services, hours, ABN flag; about 15 seconds per business |
| 12 | German businesses with emails, "Gelbe Seiten", a German directory, or a second source for Germany | Germany | `gelbe-seiten-scraper` | phone, email and website from the business page at USD 0.009 per business; search in German |
| 13 | "also check Yelp", Yelp ratings, Yelp review counts, claimed status, or a second source next to Google Maps | wherever Yelp lists businesses (the listing's runs used US cities) | `yelp-scraper` | USD 0.004 per business with Yelp rating, review count, price range and claimed flag; no emails |
| 14 | BBB rating, accreditation, complaints, "is this company legit", trust check on a shortlist | US, Canada | `bbb-business-scraper` | by category plus city, by company name, or by profile URL |
| 15 | validate, verify, clean or dedupe emails before outreach | any | `email-address-validator` | USD 0.0015 per address; never sends mail |

## Rules

- **What the niche price buys.** The niche Actors in rows 1 to 6 read the same Google Maps listings as row 8 and then open each business website. That extra step is what the higher price buys:

  | Niche Actor | Per lead | Times the Google Maps price | What the extra buys |
  |---|---|---|---|
  | law firms | USD 0.025 | about 6 | firm email with a domain check, practice areas, social links, attorney name on request |
  | real estate | USD 0.04 | 10 | website emails (not verified), social links |
  | dentists | USD 0.05 | 12.5 | practice email, specialties |
  | contractors and HVAC | USD 0.05, free for leads with no contact detail | 12.5 | emails with a check of their domains, social links, services, license number, service areas |
  | car dealers | USD 0.05 | 12.5 | website email with a domain check, social links |

  The niche Actor is the default for its niche, because a lead list is normally wanted with emails. Use `google-maps-scraper` at USD 0.004 per place instead when the user asks for the cheapest list or says names, phones, websites, addresses or ratings are enough. For a niche list over 20 rows, say the trade-off in one line (the two prices and what the higher one adds) and let the user choose. All the niche Actors except the contractor one charge for every lead, with or without an email, and several find an email for only a third to a half of the businesses: say so before a paid run.
- Rows 2 and 3 use the same Actor, which takes one trade per run and up to 50 cities in `locations`; `maxResults` is shared across the cities. Start one run per trade.
- Row 4 takes one city per run and is slow: start one run per city, up to 3 at a time, and keep each run to about 25 leads.
- Row 5 returns about 15 to 20 firms per city: for a bigger list add cities or practice areas, do not raise `maxResults` alone.
- Row 8 has the same limits on free and paid Apify plans: up to 200 places per search and 10,000 per run.
- Australia: use `google-maps-scraper` with `countryCode: "au"` for the main list (dentists can use the dentist Actor). Use `yellow-pages-au-scraper` when the user asks for Yellow Pages, a second source, emails or services. Check that the returned addresses are in the requested place; if they are not, say so and keep the Google Maps list.
- Germany: use `google-maps-scraper` with `countryCode: "de"` for the cheapest list without emails, and `gelbe-seiten-scraper` when the user wants emails or a German directory. Turn `scrapeDetailPages` off (USD 0.005 instead of USD 0.009 per business) only when name, category and address are enough.
- Yelp is a second source and a rating signal, not a contact source: it returns no emails, and rows from its search-snippet fallback often lack phone, website and rating. Use it next to Google Maps when the user asks for it or wants a second set of ratings.
- Countries outside the Google Maps `countryCode` list: use the dentist Actor for dentists, otherwise `google-maps-scraper` with the closest `countryCode` and the full place name in the query, and say that results may be thinner.
- When the user gives a country-wide request ("all plumbers in Texas"), do not run one huge search. Propose the 5 to 10 biggest cities, estimate the cost, and run city by city.
- Yellow Pages rows with `isAd: true` are advertisers shown out of order; keep them but mark them, or drop them if the user wants organic listings only.

## Country and location formats

| Source | Location format | Examples |
|---|---|---|
| Google Maps (any niche) | place inside the query, or the business type in `searchQueries` and the places in `locations[]` | "plumbers in Chicago IL", "cafes near Shibuya Tokyo" |
| Contractor (all trades including HVAC) | `location` or `locations[]`: "City, ST" or ZIP | "Dallas, TX", "85001" |
| Car dealers | `location`: "City, ST", ZIP or metro area | "Houston, TX", "33101" |
| Law firms | `location` or `locations[]`: "City, ST" | "Denver, CO", "Miami, FL" |
| Real estate | `locations[]`: city, ZIP, neighbourhood or metro area, plus `countryCode` | "Austin, TX", "90210" |
| Dentists | `locations[]`: city, "City, ST", ZIP with city, or country | "Miami, FL", "London, UK", "Tokyo, Japan" |
| Restaurants | `location`: city, neighbourhood or region | "Austin, TX", "Manhattan, NY", "London, UK" |
| Yellow Pages USA | `locations[]`: "City, ST" or 5-digit ZIP | "Boston, MA", "90210" |
| Yellow Pages Canada | `locations[]`: "City, Province" | "Toronto, ON", "Vancouver, BC" |
| Yellow Pages Australia | `locations[]`: "City, ST", suburb with postcode, or postcode | "Sydney, NSW", "Melbourne, VIC 3000", "2000" |
| Gelbe Seiten | `location`: German city, postal code or region | "Berlin", "10115", "Nordrhein-Westfalen" |
| Yelp | `locations[]`: city, region or postal code | "Austin, TX", "New York, NY" |
| BBB | `location`: city, state, ZIP or postal code, plus `country` `US` or `CA`; `""` for a lookup by name | "Phoenix, AZ", "Calgary, AB" |
