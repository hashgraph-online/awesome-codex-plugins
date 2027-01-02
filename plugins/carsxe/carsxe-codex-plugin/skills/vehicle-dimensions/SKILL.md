---
name: vehicle-dimensions
description: Get a vehicle's measurements, parking category, and weight class using the CarsXE Dimensions API. Use this when a user asks how long, wide, tall, or heavy a vehicle is, or whether it fits a garage, parking space, or lift.
license: MIT
version: 1.0.0
author: CarsXE
---

When the user asks about a vehicle's size, weight, parking category, or weight class:

1. Identify the vehicle in **exactly one** way. If the user gave none of them, ask for one:
   - `vin` — costs 2 credits
   - `plate` + `state` (US plates only, 2-letter state code) — costs 7 credits
   - `year` + `make` + `model` + `trim` (all four) — billed as a Year/Make/Model call
2. Make an HTTP GET request to the CarsXE Dimensions API with only those parameters:
   ```
   GET https://api.carsxe.com/v1/vehicle/dimensions?key={CARSXE_API_KEY}&vin={VIN}&source=codex_plugin
   GET https://api.carsxe.com/v1/vehicle/dimensions?key={CARSXE_API_KEY}&plate={PLATE}&state={STATE}&source=codex_plugin
   GET https://api.carsxe.com/v1/vehicle/dimensions?key={CARSXE_API_KEY}&year={YEAR}&make={MAKE}&model={MODEL}&trim={TRIM}&source=codex_plugin
   ```
3. Present the results, and skip null values:
   - `dimensions`: length, width, height, wheelbase, bed length, and ground clearance in inches; curb weight and GVWR in pounds; cargo volume in cubic feet
   - `classification`: body style, size class, parking category, weight class, and passenger capacity
   - `fuel_and_energy` and `towing_and_hauling`
4. HTTP 409 means the trim matches several styles. Show `trim_options`, ask the user to pick one, and retry with it. If a VIN returns 404, offer to retry by year, make, model, and trim. Only HTTP 200 is charged.
5. If the user has only a photo of the plate, use the `vehicle-classify` skill.
6. If the API key is missing, tell the user to set the `CARSXE_API_KEY` environment variable (see AGENTS.md).
