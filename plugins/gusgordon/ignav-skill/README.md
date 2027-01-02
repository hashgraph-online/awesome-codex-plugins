# Ignav flight search and migration skills

[Ignav Flights](skills/ignav-flights/SKILL.md) lets you compare flights by price, points, travel time and number of stops. If a round trip needs two separate purchases, it shows you which flights to buy together.

If you used Amadeus Self-Service, [the migration skill](skills/amadeus-self-service-to-ignav/SKILL.md) converts your flight searches, date ranges and airport lookups to Ignav.

## Install a skill

Install either skill with the [skills CLI](https://skills.sh/docs).

```sh
npx skills add gusgordon/ignav-skill --skill ignav-flights
npx skills add gusgordon/ignav-skill --skill amadeus-self-service-to-ignav
```

For example, paste in an Amadeus request and ask “Can you convert this to Ignav and test it offline?”

To install both skills in Codex without the MCP server, use the [Codex plugin](plugin.json).

```sh
codex plugin marketplace add gusgordon/ignav-skill
codex plugin add ignav-flight-tools@ignav
```

## Connect for live results

The [Claude](.claude-plugin/plugin.json) and [Cursor](.cursor-plugin/plugin.json) plugins use the [hosted MCP server](https://ignav.com/docs/mcp) at `https://ignav.com/mcp`. Connect through OAuth with a verified Ignav account. In Claude Code, use the following command or see [other client setups](examples/mcp-configs/README.md).

```text
/plugin install ignav-flights --marketplace gusgordon/ignav-skill
```

Try “Compare nonstop cash fares and JetBlue points from JFK to LAX for one adult in economy 30 days from today. Match the same flight and include taxes. Wait for me to choose before looking up links.”

Resolve ambiguous airports with `search_airports`. For flexible dates, use a calendar first, then search the selected date for itineraries.

| Fare | Calendar | Exact dates | Selected itinerary |
| --- | --- | --- | --- |
| Cash | `search_cheapest_dates` | `search_flights` | `get_booking_links` |
| [Points or miles](https://ignav.com/docs/awards) | `search_award_cheapest_dates` (one-way) | `search_awards` | `get_award_booking_links` |

Pass the `ignav_id` from the search to the corresponding booking tool using the same account. If `booking_options` has two groups, you’ll need two purchases. Pick one link per group and check the total on each seller’s site before paying or transferring points.

## Developer examples

- [Convert Amadeus search parameters](https://gusgordon.github.io/ignav-skill/) to Ignav JSON or cURL in your browser. See the [migration guide](https://ignav.com/library/amadeus-self-service-shutdown) for Python and Node.js examples.
- [API quickstart](https://ignav.com/docs/quickstart) and [OpenAPI schema](https://ignav.com/openapi.json)
- [Flight tool evaluations](examples/flight-itinerary-tool-calling-evals) with 144 synthetic prompts, MCP and REST examples and an offline scorer.
- [Flight API benchmark](examples/flight-api-benchmarks) with timing, booking link coverage and an offline ranking example for 50 routes.
- [Cheapest-fare widget](examples/cheapest-fare-widget) with a [47-airport sample](https://gusgordon.github.io/ignav-skill/fares/?to=CTS) and a one-request server refresh.
- [Fare analytics in Colab](https://colab.research.google.com/github/gusgordon/ignav-skill/blob/main/examples/fare-analytics.ipynb)
- [Split booking on StackBlitz](https://stackblitz.com/github/gusgordon/ignav-skill/tree/main/examples/split-booking?file=index.html)

[Privacy policy](https://ignav.com/privacy) · [Support](mailto:gus@ignav.com)
