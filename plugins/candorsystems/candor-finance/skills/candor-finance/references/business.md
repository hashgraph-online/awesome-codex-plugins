> The calls below are Candor MCP tool calls. Replace placeholders such as `TRANSACTION_ID` with values from earlier responses; where an `input` names an operation instead of showing an object, `candor_schema` lists its fields.

# Business workspaces

Load this when `candor_open({})` returns `workspace_setup.kind` as `business`.

## Figures and reads

A business workspace computes its core figures in Candor rather than personal
budget tools. Read these before walking individual transactions:

```text
candor_query({
  "dataset": "cashflow",
  "reason": "Read business cash, runway, monthly profit, owner pay, and payers"
})
candor_get({
  "operation": "taxes.get",
  "reason": "Read tax safe harbor, marked tax payments, and 1099 contractor totals"
})
candor_get({
  "operation": "reports.list",
  "reason": "Read saved business pages"
})
candor_get({
  "operation": "templates.list",
  "reason": "Read available business report templates"
})
```

- `data.query` `cashflow` returns `business_cash`, `card_balances`, monthly
  `income`, `expenses`, `profit`, `owner_pay`, `tax_payments`,
  `unmatched_transfers_out`, `unmarked_transfers_out`, `months[].close`,
  `runway`, `payers` (with share, cadence, and `kind`), `tax_set_aside`, and
  `coverage.oldest_record_date`.
- `data.query` `categories` returns totals across the fixed 35-category
  Schedule C-aligned taxonomy (each with `schedule_c_line`).
- Use `candor-sort-transactions` (and its business sorting reference) for
  categories, monthly close cleanup, owner draws, gross processor payouts, and
  client/contractor confirmations.
- Use `candor-weekly-check-in` (and its business reviews reference) for weekly
  areas with attached Candor figures, period review closings, and standing
  decisions.
- Use `candor-tax-prep` (and its business taxes reference) for tax inputs,
  estimated tax payments, 1099 contractor totals, and preparer handoffs.

## Decisions

Start with the owner's goal. Tie a finding to a decision and explain what
could change the answer. A quiet business needs no manufactured problem.

- For a dated payment, query cashflow with filters.measure kind
  `available_liquidity`, through, reserve and separate dated commitments.
  Use operating cash only. Check the cushion, cards, tax funding, and
  owner draws. Count each unpaid outflow once. Include only owner-confirmed
  receipts, and rerun without them. A payer's rhythm is not a promise.
  Compare the low point with the reserve, not just the closing balance.
  Put purchases in commitments on their payment dates. Use funding_goal
  only for extra cash needed throughout. When status is needs_review or
  withheld, resolve source.uncertainty before drawing a conclusion.
- For recurring costs try `monthly_after_cost` on `business_cash_change`.
  A monthly surplus alone cannot establish affordability on a date.
- When asked to keep watch, save the confirmed definition via measures.save
  and pin the same key and revision in decisions.upsert measure_evidence and
  measure_watch with the owner's at_least threshold. Read open.measure_watches
  and decisions.list on return. The live report follows the key, the decision
  keeps the original revision. An exploratory question authorizes no writes.
- For unpaid invoices or supplier bills, read external_tables.rows for
  client_invoices or supplier_bills and inspect page.settlement. Check
  ambiguous matches with the owner. Only carry a confirmed remaining amount
  into a plan, once. An imported row is never a bank transaction.
- Use `contribution` to compare clients, projects or channels after direct
  costs. Confirm allocations and show what is unassigned. Ask for hours or
  cost records when necessary before drawing conclusions about profitability.

For owner pay, show the difference between the desired draw and the
household target. A draw that consumes savings is a shortfall. One
complete month cannot establish a sustainable draw.

Use `candor_query({"dataset":"cashflow","reason":"Check the payment date","filters":{"measure":"JSON"}})`
(or pass the same object as `filters.measure` to the cashflow query tool).

```json
{"kind":"available_liquidity","through":"YYYY-MM-DD","reserve":"USD 1500","commitments":[{"date":"YYYY-MM-DD","amount":"USD 350","source":"person_stated","label":"Supplies"}]}
```

Include confirmed incoming payments in commitments with direction `inflow`.
Check `data.measure` on each run. Correct invalid inputs and retry.

## Business report pages and links

Start from a business template instead of writing HTML from scratch whenever
one fits (`cash_ahead`, `tax_estimate`, `clients`, `costs`, `period_review`,
`for_my_preparer`):

```text
candor_get({
  "operation": "templates.get",
  "reason": "Read the Cash ahead report template",
  "args": {
    "template": "cash_ahead"
  }
})
```

When the owner asks to link a saved cash plan to `cash_ahead`, `hiring_help`
or `pay_yourself`, set `liquidity_measure_key`. Page controls leave the
plan’s assumptions unchanged.

Link business figures in saved reports to business dashboard paths:
`/cash`, `/income-expenses`, `/taxes`, `/reviews`, `/budget`, `/accounts`,
`/transactions`, `/recurring`, `/goals`, and `/reports/<report_key>`.

## Multi-workspace and kept workspaces

- When a connection spans both personal and business workspaces, pass the
  target `workspace` id on every call so records never mix. Read Personal
  only with permission for this task. Confirm what the owner wants to share
  with Business before saving only the agreed monthly total after other income
  as `household_need` on `pay_yourself`. The target stays fixed until changed.
  Never copy household details into Business.
  Link confirmed personal purchases once through costs_paid_personally.update
  from_personal. Check owner_reimbursement independently. A difference in
  period totals cannot prove what remains owed.
- A business workspace in its 90-day kept window after a plan ends is
  read-only: answer questions from stored records and reports, and never
  attempt writes.
