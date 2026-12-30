---
name: auditdeck
description: Audit a local Git repository across 5 pillars (masked secret hygiene, dependencies/lockfiles, CI/tests, Git bus-factor, documentation) and generate Client Handover PDF, Markdown, or Jira CSV reports offline.
---

# AuditDeck Skill

Use the `auditdeck` local stdio MCP tools to perform pre-release security hygiene checks or generate boardroom-ready client handover reports without transmitting source code off-machine.

## Available Tools

1. **`auditdeck_audit_repo`** — Run a full 5-pillar technical audit (`path`, optional `repoName`, `demo`) returning `0–100` score, Grade (`A`–`F`), pillar metrics, and remediations.
2. **`auditdeck_scan_secrets`** — Scan a local directory (`path`) for committed `.env` files and leaked API keys/tokens (all secret values are masked).
3. **`auditdeck_generate_pdf`** — Generate a multi-page native PDF 1.4 Client Codebase Audit & Handover Report locally (`clientName`, optional `agencyName`, `path`, `outPath`).
4. **`auditdeck_export_report`** — Export findings as Markdown (`format: "markdown"`) or Jira/Linear-ready CSV (`format: "csv"`).

## Recommended Flow

1. Start read-only with `auditdeck_audit_repo` or `auditdeck_scan_secrets` to diagnose repository health and risks.
2. Never print or reconstruct masked credentials in logs or summaries.
3. Confirm client/agency metadata and target `outPath` with the user before writing PDF or CSV artifacts.
