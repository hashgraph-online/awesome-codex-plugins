---
name: silkline-spend
description: "Answer questions about Silkline Data spending and calls with the free account tools: what a call cost, why it came back empty, what was spent today or this month, the balance and where to add funds. Use when the user asks about cost, balance, credit, a request id, or a call that failed or seemed to be charged twice."
---

# Spending, calls and balance

Tools (all free, key needed): `get_balance`, `list_requests`, `get_usage`.

- **Balance**: `get_balance` gives paid credit, trial credit and when it expires, and `held_usd` (money held by
  calls or jobs still running, released when they end). `add_funds` is the page where the account's owner adds
  funds: give them the link; never pay for them.
- **One call**: `list_requests` with `request_id` (the `meta.request_id` of an answer, or the id in an error)
  shows the endpoint, parameters, status, records and the charge. `reason` says why a call was partial or failed.
- **Recent calls**: `list_requests` with `limit`, and `endpoint`, `status` (`ok`, `not_found`, `failed`...) or
  `from` / `to` to narrow it; page with `cursor`.
- **Per day**: `get_usage` with `from` and `to` (days like 2027-01-31) gives requests, records and USD per day and
  endpoint, and how many came back with data, empty or failed.

When a call timed out or the connection dropped, check `list_requests` before sending it again: a call that
fetched data is charged even if the answer did not arrive, and the same call sent again within 15 minutes gets
that answer without a second charge.

Charges are per record returned, with a minimum per page; "not found" answers have their own price; our own
errors and timeouts are not charged. Report amounts as they appear (`charged_usd`), not recomputed.
