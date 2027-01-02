---
name: collateral-score-batch
description: Submit and retrieve collateral scores for many vehicles using the CarsXE Collateral Score Batch API. Use this when a lender wants to score or re-score a loan book, portfolio, or list of vehicles at once.
license: MIT
version: 1.0.0
author: CarsXE
---

When the user wants collateral scores for many vehicles (a loan book, a portfolio, or a CSV):

1. **Submit** — POST 1–500 `vehicles`. Each needs `vin`, `mileage`, and a 5-digit US `zip`; `loan_term_months` (1–96) is optional:
   ```
   POST https://api.carsxe.com/v1/vehicle/collateral-score/batch?key={CARSXE_API_KEY}&source=codex_plugin
   Content-Type: application/json
   {"vehicles":[{"vin":"...","mileage":42000,"zip":"...","loan_term_months":48}],"webhook_url":"..."}
   ```
   `webhook_url` is optional and must be a public HTTPS URL. Include only provided fields.
   Before submitting, tell the user how many vehicles will be scored: usage is billed per vehicle, and hard-capped and prepaid plans are charged for every vehicle at submit.
   Return `batch_id`, `status`, and `total`. HTTP 409 means another batch is still processing; one batch runs per account at a time. Do not resubmit after a timeout without asking the user, because the batch may already be running and charged.
2. **Status and results** — poll the same path every 30–60 seconds until `status` is `completed`:
   ```
   GET https://api.carsxe.com/v1/vehicle/collateral-score/batch?key={CARSXE_API_KEY}&batch_id={BATCH_ID}&source=codex_plugin
   ```
   While it is `processing`, present progress (`processed` / `total`).
3. Once complete, present `succeeded` and `failed`, then each entry of `results` in order: VIN, risk tier, suggested maximum LTV, and raised flags. For failures show `message`, and offer to resubmit only the vehicles with `retryable: true`.
4. A `null` value or flag means its source was unavailable, **not** that the vehicle is clean.
5. The score is available on request: HTTP 404 can mean it is not enabled for the account. For a single vehicle, use the `collateral-score` skill.
6. If the API key is missing, tell the user to set the `CARSXE_API_KEY` environment variable (see AGENTS.md).
