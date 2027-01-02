> The calls below are Candor MCP tool calls. Replace placeholders such as `TRANSACTION_ID` with values from earlier responses; where an `input` names an operation instead of showing an object, `candor_schema` lists its fields.

# Business taxes and preparer handoff

Load this when `workspace_setup.kind` is `business`.

## Start from Candor's tax and cashflow figures

Read Candor's computed tax state, cashflow, and Schedule C-aligned category
totals before scanning raw transactions:

```text
candor_get({
  "operation": "taxes.get",
  "reason": "Read tax safe harbor, marked tax payments, and 1099 contractor totals"
})
candor_query({
  "dataset": "cashflow",
  "reason": "Read business profit and tax set-aside figures"
})
candor_query({
  "dataset": "categories",
  "reason": "Read business totals by Schedule C line",
  "filters": {
    "since": "YEAR-01-01",
    "until": "YEAR-12-31"
  }
})
```

`taxes.get` returns:
- `taxes`: prior-year safe-harbor inputs, federal quarterly checkpoints, marked
  and recorded payments, and unmarked `tax_payment` transactions.
- `tax_set_aside`: profit and self-employment tax pacing for the tax year.
- `contractor_totals`: confirmed 1099 payees split into card-account payments
  vs non-card payments (`paid_otherwise`), threshold status, and `to_sort`
  counts waiting on sorting.

For an S corporation, partnership, or C corporation, Candor withholds
safe-harbor and self-employment estimates and frames category totals for the
preparer's company return.

## Save tax inputs and mark payments

Never guess missing tax inputs. Copy known values from saved context once and
ask the owner for the rest, then save with `taxes.update` (include `started_on`
when the business launched mid-year so pacing covers only active months):

```text
candor_write({
  "operation": "taxes.update",
  "reason": "Save business tax inputs",
  "input": "<taxes.update input object; candor_schema lists its fields>"
})
```

Mark each `tax_payment` transaction with its `tax_year` and federal/state
jurisdiction, or record payments made outside the business accounts and
prior-year overpayments applied:

```text
candor_write({
  "operation": "taxes.payments.update",
  "reason": "Mark tax payments with tax year and jurisdiction",
  "input": "<taxes.payments.update input object; candor_schema lists its fields>"
})
```

Confirm 1099 contractors so `contractor_totals` stays complete:

```text
candor_write({
  "operation": "counterparties.confirm",
  "reason": "Confirm contractor for 1099 totals",
  "input": "<counterparties.confirm input object; candor_schema lists its fields>"
})
```

## Supporting documents

`preparer_handoff.supporting_documents` counts what the workspace keeps for
the tax year, and how many documents have no tax year. Set a missing one with
`documents.update` when the document itself states it. The count never means
every receipt is there. See [the packet](packet.md#supporting-documents) for
finding, keeping, and attaching documents to `for_my_preparer`.

## Preparer pages and accountant export

Use Candor's templates when the owner wants a saved page for quarterly pacing
or their accountant:

```text
candor_get({
  "operation": "templates.get",
  "reason": "Read the quarterly tax estimate template",
  "args": {
    "template": "tax_estimate"
  }
})
candor_get({
  "operation": "templates.get",
  "reason": "Read the preparer handoff template",
  "args": {
    "template": "for_my_preparer"
  }
})
```

For spreadsheets, point the owner to Export in Candor Settings
(`https://app.candor.money/settings`), which packages annual business category
totals with Schedule C lines, monthly income and expenses, payers, and marked
tax payments. State safe-harbor and set-aside assumptions plainly; final tax
treatment belongs to the preparer.
