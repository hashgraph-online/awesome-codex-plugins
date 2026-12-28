---
name: ignav-flights
description: Use for Ignav flight searches, flexible-date comparisons, and interpreting checkout links from Ignav responses. Works with supplied data or a separately connected Ignav MCP server.
---

# Compare flights and explain checkout

Work from supplied results when available. For a live search, use connected Ignav tools with the user's authorization. If unavailable, explain the request or help interpret a supplied response. Never ask the user to paste a key into chat.

## Choose a search

- Resolve ambiguous airports with `search_airports` (`query`). Confirm ambiguous cities with the traveler. The fare tools accept known airport and metro codes.
- For flexible dates, call `search_cheapest_dates` with an inclusive `departure_date_range` of up to 31 dates (`start`, `end`). Set `stay_days` for round trips. Skip `no_price` rows. Treat the calendar as an estimate and search the chosen dates for actual itineraries.
- For exact dates, call `search_flights` with `origin`, `destination`, `departure_date` and optional `return_date` in YYYY-MM-DD format. For multi-city or open-jaw travel, use 1–4 ordered `legs` instead of top-level route and date fields. Preserve passenger counts, market and requested filters. Use `max_stops: 0` for nonstop.

Compare whole-party totals using `price.amount` and `price.currency`. Flag unverified quotes. Include actual airports, local departure and arrival dates, stops and any airport changes. Use `duration_minutes` for elapsed time. If no itineraries match, describe which constraints the traveler could relax.

## Hand off to the traveler

For the selected itinerary, call `get_booking_links` with its opaque `ignav_id` under the same account. If the ID is missing or the lookup returns 404, explain that no link is available and offer a new search.

Each `booking_options` group requires a separate purchase. Show the legs covered by every group and one returned `links[].url` per group, unchanged. Links within a group are alternatives. Label `exact_flight` as preselected and `search_results` as requiring flight selection. If specificity is missing, say the selection is unknown.

Travelers review the itinerary, price, baggage and refund terms on each booking site. Ignav does not reserve, buy or cancel tickets.

[Tool reference](https://ignav.com/docs/mcp) · [Grouped booking links](https://ignav.com/docs/booking-links)
