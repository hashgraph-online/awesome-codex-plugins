---
name: collateral-score
description: Assess a vehicle as loan collateral (risk tier, suggested maximum LTV, values, depreciation forecast, title flags) using the CarsXE Collateral Score API. Use this when a lender or user asks about collateral risk or loan-to-value for one vehicle.
license: MIT
version: 1.0.0
author: CarsXE
---

When the user wants the collateral risk of a single vehicle:

1. Extract the following from the user's message, and ask for any required field that is missing:
   - `vin` (required): 17-character VIN
   - `mileage` (required): current odometer reading in miles, a whole number from 0 to 1,000,000
   - `zip` (required): 5-digit US ZIP code
   - `loan_term_months` (optional): 1–96; adds the forecast at loan maturity
2. Make an HTTP **POST** request to the CarsXE Collateral Score API:
   - **URL:** `https://api.carsxe.com/v1/vehicle/collateral-score?key={CARSXE_API_KEY}&source=codex_plugin`
   - **Headers:** `Content-Type: application/json`
   - **Body** (include only provided fields):
     ```json
     {
       "vin": "{VIN}",
       "mileage": 42000,
       "zip": "{ZIP}",
       "loan_term_months": 48
     }
     ```
3. Present the results:
   - `lending_recommendation`: risk tier (A lowest risk to D highest), suggested maximum LTV, manual review, and reasons
   - `current_values`: retail, wholesale, and trade-in
   - `depreciation_forecast`: value at 12, 24, 36, and 48 months, and at loan maturity
   - `risk_flags`: highlight any that are raised
4. A `null` value or flag means its source was unavailable, **not** that the vehicle is clean. Always list `data_gaps`.
5. The score is available on request: HTTP 404 can mean it is not enabled for the account, or that the VIN has no market value. Read `message`. Only retry a 502 or 504 when the body has `retryable: true`.
6. For many vehicles, use the `collateral-score-batch` skill.
7. If the API key is missing, tell the user to set the `CARSXE_API_KEY` environment variable (see AGENTS.md).
