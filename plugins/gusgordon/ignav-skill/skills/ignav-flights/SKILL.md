---
name: ignav-flights
description: Use Ignav to compare flights by date, cash price or points and explain how to book a selected itinerary. Works with supplied data or a connected Ignav MCP server.
---

# Compare flights and explain checkout

Work from supplied results when available. For a live search, use connected Ignav tools with the user's authorization. If unavailable, explain the request or help interpret a supplied response. Never ask the user to paste a key into chat.

## Choose a search

- Resolve ambiguous airports with `search_airports` (`query`). Confirm ambiguous cities with the traveler. The fare and award tools accept known airport and metro codes.
- For flexible cash dates, call `search_cheapest_dates` with an inclusive `departure_date_range` of up to 31 dates (`start`, `end`). Set `stay_days` for round trips. Skip `no_price` rows. Treat the calendar as an estimate and search the chosen dates for actual itineraries.
- For exact cash dates, call `search_flights` with `origin`, `destination`, `departure_date` and optional `return_date` in YYYY-MM-DD format. For multi-city or open-jaw travel, use 1–4 ordered `legs` instead of top-level route and date fields. Preserve passenger counts, market and requested filters. Use `max_stops: 0` for nonstop.
- For points or miles, use `search_awards` for specific dates. For flexible one-way dates, call `search_award_cheapest_dates` first (up to 31 dates), then search the chosen date.
- Use `programs` for a requested [airline or card program](https://ignav.com/docs/awards#awards-programs), even without a cap. Omit it to search all programs. Codes in a list are alternatives. The calendar shows one quote per day.
- For separate balances, confirm the extra calls and search each program on its own. Set `max_points` only for a stated limit in that program. Check dates and itineraries against the same budget. Use `award.points` for airline miles. For a card, require its entry in `award.transfer_partners` and compare that entry’s estimated `points`.
- If the traveler wants to transfer a specific card’s points to a specific airline program, search that airline alone. Omit `max_points` for a card budget because the API would apply it to airline miles. Require the requested `award.program` and exclude any quote with a missing or over-budget card transfer.
- If you get `unsupported_search` (HTTP 424), check the dates, cabin, passengers and filters with the traveler before retrying.

Compare whole-party totals using `price.amount` and `price.currency` for cash searches, or `award.points`, `award.taxes` (quoted in the loyalty program's currency for that route — always read `taxes.currency`), and `award.transfer_partners` for award searches. Flag unverified quotes. Include actual airports, local departure and arrival dates, stops and any airport changes. Use `duration_minutes` for elapsed time. If no itineraries match, describe which constraints the traveler could relax.

## Hand off to the traveler

For a selected cash itinerary, call `get_booking_links` with its `ignav_id` under the same account. For a selected award itinerary from `search_awards`, call `get_award_booking_links` with its `ignav_id`. If the ID is missing or the lookup returns 404, explain that no link is available and offer a new search.

Each `booking_options` group requires a separate purchase. Show the legs covered by every group and one returned `links[].url` per group, unchanged. Links within a group are alternatives. Label `exact_flight` as preselected and `search_results` as requiring flight selection. If specificity is missing, say the selection is unknown.

Confirm availability with the airline before transferring points. Review the itinerary, taxes, baggage and refund terms on each booking site. Ignav does not transfer points, reserve, buy or cancel tickets.

[Tool reference](https://ignav.com/docs/mcp) · [Award flights API](https://ignav.com/docs/awards) · [Grouped booking links](https://ignav.com/docs/booking-links)
