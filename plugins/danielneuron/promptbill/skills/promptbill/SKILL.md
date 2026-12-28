---
name: promptbill
description: Attribute local Codex CLI, Claude Code, Gemini CLI, Cline, and Roo Code AI coding token costs to Git repositories and export client-ready PDF, CSV, Xero, or QuickBooks invoices offline.
---

# PromptBill Skill

Use the `promptbill` local stdio MCP tools to analyze AI coding spend per Git repository and prepare pass-through client invoices without uploading logs or source code off-machine.

## Available Tools

1. **`promptbill_scan_usage`** — Scan local AI coding session logs (`days`, `fromDate`, `repos`, `demo`) and return per-repository token counts, models, sessions, and USD cost.
2. **`promptbill_repo_spend`** — Compute detailed spend and pass-through billing estimate (`repo`, `days`, `markupPercent`, `taxPercent`, `demo`) for a target Git repository.
3. **`promptbill_generate_invoice_pdf`** — Write a native PDF 1.4 client invoice locally (`clientName`, optional `repos`, `laborHours`, `laborRate`, `markupPercent`, `taxPercent`, `currency`, `includeAuditAppendix`, `outPath`).
4. **`promptbill_export_csv`** — Export standard repository CSV (`format: "csv"`) or accounting CSV (`"xero"` / `"quickbooks"`).

## Recommended Flow

1. Always start with `promptbill_scan_usage` (`days: 30`) to inspect active repositories and costs.
2. For a specific client repo, run `promptbill_repo_spend` so the user confirms markup and tax assumptions before creating an invoice PDF or CSV.
3. Only write files via `promptbill_generate_invoice_pdf` or `promptbill_export_csv` after confirming client name, target repositories, and output path.
