---
name: amadeus-self-service-to-ignav
description: Migrate Amadeus Self-Service flight offers, cheapest dates or airport lookup code to the Ignav REST API when a developer requests that change.
---

# Migrate a Self-Service flight search

Identify the existing client calls and the fields their callers consume. Keep the caller's interface where feasible. Flag unsupported behavior before replacing it. Leave Enterprise integrations, order creation, ticketing and reservation management alone.

Use `https://ignav.com/api` with an `X-Api-Key` header read server-side from the application's secret store. Replace the Self-Service token exchange for these calls only. Keep keys out of chat, source control, URLs and logs. Send POST bodies as JSON.

| Existing call | Replacement |
| --- | --- |
| Flight Offers Search (`/v2/shopping/flight-offers`) | POST `/fares/one-way` or `/fares/round-trip` when a return is supplied. Rename `originLocationCode`, `destinationLocationCode`, `departureDate` and `returnDate` to `origin`, `destination`, `departure_date` and `return_date`. Keep `adults`. Map `nonStop=true` to `max_stops: 0`. |
| Flight Cheapest Date Search (`/v1/shopping/flight-dates`) | POST `/fares/cheapest-dates` with `origin`, `destination` and `departure_date_range` containing inclusive `start` and `end` dates (up to 31). Amadeus defaulted to round trips. Ignav needs `stay_days` for a round trip. Confirm a missing stay length. Each duration needs a separate request. Skip null prices. |
| Airport & City Search (`/v1/reference-data/locations`) | GET `/airports?q=…` with URL-encoded `keyword` as `q`. Drop `subType`. Read `code` from the returned airport array. Handle missing city records separately. Known metro codes work in fare search. |

Check unhandled filters individually against the [OpenAPI contract](https://ignav.com/openapi.json). A two-letter `market` determines the currency. Never pass a currency code as a market or silently relabel amounts.

Read `itineraries` instead of `data`. Map `outbound` and any `inbound` segments in order. Use `price.amount` and `price.currency` for the whole party. Keep the returned `ignav_id` with the itinerary. On traveler selection, POST a JSON object with just the `ignav_id` field to `/fares/booking-links` under the same account. Render one unchanged URL from each `booking_options` group and explain separate purchases. A 404 means no usable link.

Run the migrated caller with local fixtures for an empty result, a round trip, grouped links and a missing link. Verify passenger totals, currency and dates. Use live requests only when authorized.

[Python and Node.js examples](https://ignav.com/library/amadeus-self-service-shutdown) · [Response fields](https://ignav.com/docs/response-format)
