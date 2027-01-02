---
name: vehicle-tco
description: Project the total cost of owning a vehicle (depreciation, energy, insurance, maintenance, registration) from its VIN using the CarsXE TCO API. Use this when a user asks what a car costs to own or run, or wants to compare ownership costs.
license: MIT
version: 1.0.0
author: CarsXE
---

When the user asks about the cost of owning or running a vehicle:

1. Extract the following from the user's message, and ask for any required field that is missing:
   - `vin` (required): 17-character VIN
   - `zip` (required): 5-digit US ZIP code
   - `annual_miles` (required): miles driven per year, a whole number from 0 to 1,000,000
   - `years` (optional): years to project, 1–30 (default 5)
2. Make an HTTP GET request to the CarsXE TCO API. A successful report costs 25 credits:
   ```
   GET https://api.carsxe.com/v1/vehicle/tco?key={CARSXE_API_KEY}&vin={VIN}&zip={ZIP}&annual_miles={ANNUAL_MILES}&source=codex_plugin[&years={YEARS}]
   ```
3. Present the results in US dollars:
   - `tco_summary`: total cost, monthly average, cost per mile and per km, and the percentile against its segment
   - `cost_breakdown`: each cost category
   - `ev_comparison`: the EV and the cost difference, if it is not null
4. Explain that these are projections in constant dollars. HTTP 422 means the vehicle's weight class, specifications, or MSRP do not allow a projection; it is not billed.
5. For today's value only, use the `market-value` skill.
6. If the API key is missing, tell the user to set the `CARSXE_API_KEY` environment variable (see AGENTS.md).
