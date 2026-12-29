---
name: find-shipping-location
description: Find USPS, UPS and FedEx locations near a US ZIP code, with address, distance, hours and the carrier's own page, through a paid Apify Actor published by this plugin's author (about USD 0.33 for five locations, billed to the user's Apify account; the skill shows the cost and waits for a yes before the first search). Use when the user asks "where can I drop off this package", "nearest post office", "post office near me", "post office hours", "UPS Store near me", "UPS drop off locations", "UPS Access Point near me", "FedEx drop off near me", "FedEx Office near me", "where do I pick up my package", "where can I return this parcel", or wants carrier counters, drop boxes or pickup points near a ZIP code for a held parcel, a return or a store-locator list.
---

# Find a shipping location

You find carrier locations by running the `shipping-location-finder` Actor on Apify through the **package-tracking** MCP server (some apps call it a connector). The Actor is published by this plugin's author, FuelMyAgent (Apify user `muhammadafzal`), who is paid for every run, and each run is billed to the user's own Apify account. It is not a USPS, UPS or FedEx service, and the carriers' own location finders on their websites are free. The tool name contains the Actor slug, `muhammadafzal--shipping-location-finder`, possibly with a server prefix, underscores in place of hyphens, or shortened with a suffix. The server also exposes `get-actor-run`, `get-dataset-items` and `get-key-value-store-record`.

Read the "Shipping locations" section of `../track-package/references/actor-contracts.md` before the first call. The Actor covers the United States only and lists locations; tracking a parcel belongs to the `track-package` skill.

## Steps

1. **Get the ZIP code and the carriers.** The Actor takes one five-digit US ZIP code. Take it from the address when the user gives one, drop the +4 part of a ZIP+4, and ask for the ZIP code when the user gives only a city. For a place outside the United States, say that only US locations are covered and stop. Pick the carriers from the request: "post office" means USPS; "UPS Store" or "Access Point" means UPS; "FedEx Office" or "FedEx drop off" means FedEx; for a held or returned parcel, use the carrier that has it. Search all three only when the user asks for any carrier or wants to compare.

2. **Set the cap and estimate.** Every location returned is a charged record: USD 0.065442 per location plus USD 0.006251 per run. Send `maxResults: 5` unless the user asks for more, and `radiusMiles: 10` unless the user names a distance (1 to 25). Five locations cost about USD 0.33. Never leave `maxResults` out: the Actor's own default is 50 locations, about USD 3.28.

3. **Ask before the first paid search.** Before the first location search in a conversation, even a five-location one, tell the user in one short message that the search runs Shipping Location Finder, a paid Actor published by this plugin's author on Apify and billed to their Apify account; give the estimate, for example "about USD 0.33 for up to 5 USPS locations near 10001"; mention that the carrier's own website has a free location finder; and wait for a yes. A request for a location, such as "post office near me", is not a yes. If the user declines, do not run the Actor; point them to the carrier's website instead. After a yes, ask again before any search of more than 10 locations or more than one ZIP code.

4. **Run** the Actor with `{"zipCode": "...", "carriers": [...], "radiusMiles": ..., "maxResults": ...}` and nothing else in `input`. One ZIP code per run; for several ZIP codes start one run each.

5. **Wait.** Call `get-actor-run` with the `runId` and `waitSecs: 45` until the status is `SUCCEEDED`, `FAILED`, `ABORTED` or `TIMED-OUT`. The default run timeout is 300 seconds. Never report a run as done while it is still running.

6. **Fetch** the dataset items and the `OUTPUT` key-value record, whatever the run status was.

7. **Check each carrier.** `OUTPUT` has an `outcome` and one `carrierOutcomes` entry per requested carrier with its own status and message. `partial` means at least one carrier returned nothing: name the carrier and give its message. `empty` means no location inside the radius: offer a wider radius. `rejected` means the input was refused, for example an unknown ZIP code, at no charge: give the message. `blocked` or `failed` means no carrier answered: report the messages and offer to retry once.

## Answer format

One table, nearest first: Carrier, Name, Type, Address (street, city, state, ZIP), Distance in miles, Hours, Phone, Link (`sourceUrl`). When `distanceIsApproximate` is true, mark the distance as approximate; it is then measured between ZIP-code centers, so a location in the searched ZIP code shows 0.

Then one line: "Apify cost: about USD X for N locations in M runs, billed to your Apify account." Work it out as runs × USD 0.006251 + locations × USD 0.065442. Never quote the usage or cost figures that a run response carries: they are Apify's internal platform usage, not what the search is billed at.

Rules:
- USPS `hours` are keyed by service (lobby, retail window, last collection and others). Show the hours for the service the user asked about, otherwise the main business hours, and say which they are. UPS rows carry the location's weekly hours. FedEx rows have no hours: say so and give the link.
- USPS `services` are codes such as `PASSPORTAPPT` (passport appointments) and `PICKUPHOLDMAIL` (pickup of held mail). Mention the ones that answer the user's question and leave out the rest. For UPS, `services` holds the drop-off time text.
- The data does not include holiday closures, and it does not confirm that a location accepts a given parcel or holds the user's parcel. For a held parcel, the tracking result or the carrier's notice names the location; match it to a row and give `sourceUrl` so the user can check before going.
- Never invent a location, opening hours, directions or travel times. Show only what the rows contain.

## When things go wrong

- The package-tracking server is not connected or the tool call returns an authorization error: tell the user to sign in to Apify (a free account works) for the package-tracking server in their app's connector or MCP settings, then retry. In Claude this is the plugin's Connectors tab.
- The `shipping-location-finder` tool is missing from the server: the connection was made before this Actor was added. Ask the user to disconnect and reconnect the package-tracking server.
- USPS is marked `blocked` in `carrierOutcomes`: USPS refuses some automated lookups. The UPS and FedEx rows of that run are still valid and only saved locations are charged. Offer to retry USPS alone once, with `carriers: ["USPS"]`.
- The user wants every location in a city or state: the search is capped at 25 miles and 200 locations per run. Offer one search per ZIP code, show the cost first and wait for a yes.
