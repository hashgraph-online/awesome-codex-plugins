> The calls below are Candor MCP tool calls. Replace placeholders such as `TRANSACTION_ID` with values from earlier responses; where an `input` names an operation instead of showing an object, `candor_schema` lists its fields.

# Business first session

Load this when `workspace_setup.kind` is `business`.

## Order of work

Follow the opening's `agent_brief` in order alongside steps 1, 2, 3, and 7 of
`candor-get-started`:

1. **Read what they already told Candor.** Business sign-up answers arrive in
   `agent_context` (entity setup, tax set-aside habits, business context). Do
   not ask them again. Reuse answers from this conversation too. If the
   owner already described their draws, ask only what they want to change.
2. **Give the business first look.** On a first opening, use `first_pass`; on
   later openings, read business figures instead of personal budget tools:

```text
candor_query({
  "dataset": "cashflow",
  "reason": "Read business cash, runway, monthly profit, and payers"
})
candor_get({
  "operation": "taxes.get",
  "reason": "Read business tax inputs, safe harbor, and contractor totals"
})
candor_get({
  "operation": "reports.list",
  "reason": "Read saved business reports"
})
candor_get({
  "operation": "templates.list",
  "reason": "Read available business report templates"
})
```

   Connect the strongest supported finding to the owner's stated goal.
   State exact coverage dates. Distinguish profitable work from the timing
   of payments. Read `first_pass.accounts` by column, including
   `rate_percent`, `required_payment` and `due_date`. Check `terms_withheld`
   before quoting a term. Ask only for the fact most likely to change the answer.
   If a real decision emerges, use the Business reference for dated cash,
   client contribution and watches. Offer to keep the plan before saving it.
3. **Settle what the records support.** Ask for owner inputs while building the first page that needs them. Save settings using the
   typed operations the opening names rather than burying them in notes:
   - Tax inputs (`taxed_as`, `started_on`, `reserve` as `{ account_id }`,
     `{ held_outside: true }`, or `null`, `set_aside_share`,
     `prior_year_total_tax`, `prior_year_agi_over_threshold`,
     `expected_withholding`) via `taxes.update` (follow the opening's
     continuation for the exact safe-harbor inputs needed)
   - Account roles (`operating_cash`, `cash_reserve`, business card/loan) via
     `accounts.policy.set`
   - Client, contractor, and processor roles via `counterparties.confirm`.
     Check every name the owner confirmed, including one-time clients.
   - Operating cash cushion or tax set-aside target as a goal. For months
     of spending, keep the owner's account and `measure.kind: "cover"` with
     `measure.target_months`. Check `measure.monthly_spending` with the owner.
     It includes owner pay. If they mean costs alone or a different draw,
     show that calculation separately and confirm the basis before saving.
     Only save a fixed amount when that is the owner's rule.

   If the owner declines a setting, save that choice in a note so later
   sessions do not ask again.
4. **Offer pages that fit.** Ask what the owner wants to watch closely.
   If requested or agreed, build one or two live pages from `saved_state.reports.suggested_templates`
   or `templates.list` (`cash_ahead`, `pay_yourself`, `contribution`, `clients`, `costs`),
   tailored to their values and iterated until they are happy with them.
   Before every save, including a values change or edit, send the entire
   proposed input to `reports.preview`. Check the resulting text, errors
   and unfinished reads. Fix issues and preview again. Pass the same
   input to `reports.save`, including the summary and any values. Pin to the
   sidebar or place on Today only as requested or already agreed.
   Share the title and link,
   say what you saved, and tell the owner where to find it. Only mention a
   sidebar pin or Today tile after that step succeeds.
5. **Acknowledge the opening** when `open.acknowledge` is offered.

## Kept workspaces

If the business workspace is in its 90-day read-only kept window after a plan
ends, answer from stored records and reports without attempting writes.
