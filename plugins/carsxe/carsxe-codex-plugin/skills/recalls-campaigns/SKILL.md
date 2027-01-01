---
name: recalls-campaigns
description: Look up one or many manufacturer recall campaign codes using the CarsXE Recall Campaign API. Use this when a user has a make and a manufacturer campaign code (for example Volkswagen 37M2) and wants to know what the recall is.
license: MIT
version: 1.0.0
author: CarsXE
---

When the user has one or more manufacturer recall or service campaign codes:

1. If the vehicle make or the code is missing, ask for it before calling the API.
2. **One code** — costs 5 credits; a code that is not found returns 404 and is not billed:
   ```
   GET https://api.carsxe.com/v1/recalls-campaigns?key={CARSXE_API_KEY}&make={MAKE}&code={CODE}&source=codex_plugin
   ```
3. **Several codes of the same make** — POST 1–100 `codes`. Costs 5 credits per matched code; unmatched and repeated codes are not billed. Tell the user the maximum cost before sending a long list:
   ```
   POST https://api.carsxe.com/v1/recalls-campaigns/bulk?key={CARSXE_API_KEY}&source=codex_plugin
   Content-Type: application/json
   {"make":"volkswagen","codes":["24TT","37M2"]}
   ```
   Send one request per make. Results come back immediately; there is no batch to poll.
4. For each match present `campaign_code`, `recall_class`, `description`, `nhtsa_campaign_number`, `component`, `models`, `model_years`, and `confidence`. For bulk, also list the `unmatched` codes.
5. HTTP 404 on bulk means the lookup is not enabled for the account.
6. This explains a campaign code; it does not say whether a vehicle is affected. For a VIN use `vehicle-recalls`, for year/make/model use `recalls-ymm`, and for many VINs use `recalls-batch`.
7. If the API key is missing, tell the user to set the `CARSXE_API_KEY` environment variable (see AGENTS.md).
