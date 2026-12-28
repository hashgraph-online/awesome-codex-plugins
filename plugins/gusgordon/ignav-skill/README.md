# Ignav flight search and migration skills

Use [Ignav Flights](skills/ignav-flights/SKILL.md) to compare itineraries and understand which flights need separate purchases. Use [Amadeus Self-Service to Ignav](skills/amadeus-self-service-to-ignav/SKILL.md) to migrate flight offers, flexible-date searches and airport lookups.

## Install a skill

Choose the skill you need with the [skills CLI](https://skills.sh/docs).

```sh
npx skills add gusgordon/ignav-skill --skill ignav-flights
npx skills add gusgordon/ignav-skill --skill amadeus-self-service-to-ignav
```

Try “Help me migrate this Amadeus round-trip search to Ignav. Test it offline.” You can use both skills with supplied code or data. The [ChatGPT and Codex package](plugin.json) includes the skills alone. Install both skills together with Codex CLI.

```sh
codex plugin marketplace add gusgordon/ignav-skill
codex plugin add ignav-flight-tools@ignav
```

## Connect for live results

The [Claude](.claude-plugin/plugin.json) and [Cursor](.cursor-plugin/plugin.json) plugins use the [hosted MCP server](https://ignav.com/docs/mcp) at `https://ignav.com/mcp`. Connect through OAuth with a verified Ignav account. In Claude Code, use the following command or see [other client setups](examples/mcp-configs/README.md).

```text
/plugin install ignav-flights --marketplace gusgordon/ignav-skill
```

Try “Find nonstop flights from SFO to JFK for one adult 30 days from today. Show me the options before looking up links.”

- `search_airports` resolves airport names. `search_cheapest_dates` compares flexible dates.
- `search_flights` returns itineraries. For a selected itinerary, pass its `ignav_id` to `get_booking_links` on the same account.
- Each group in `booking_options` needs one purchase. Travelers choose one link per group and confirm the flights and final price on each booking site. Ignav cannot issue tickets or manage reservations.

## Developer examples

- [Convert Amadeus search parameters](https://gusgordon.github.io/ignav-skill/) to Ignav JSON or cURL in your browser. See the [migration guide](https://ignav.com/docs/amadeus-self-service-shutdown) for Python and Node.js examples.
- [API quickstart](https://ignav.com/docs/quickstart) and [OpenAPI schema](https://ignav.com/openapi.json)
- [Fare analytics in Colab](https://colab.research.google.com/github/gusgordon/ignav-skill/blob/main/examples/fare-analytics.ipynb)
- [Split booking on StackBlitz](https://stackblitz.com/github/gusgordon/ignav-skill/tree/main/examples/split-booking?file=index.html)

[Privacy policy](https://ignav.com/privacy) · [Support](mailto:gus@ignav.com)
