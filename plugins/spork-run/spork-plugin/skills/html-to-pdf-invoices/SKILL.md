---
name: html-to-pdf-invoices
description: "Generate print-ready A4 and Letter PDF invoices, receipts, and reports from HTML or URLs with clean @page CSS, page-break hygiene, zero Puppeteer cold-start overhead, and zero-storage streaming."
maintainer: Spork
---

# Print-Ready HTML to PDF (Invoices, Reports & Zero-Retention Docs)

Use this workflow when building PDF invoices, receipts, contracts, or executive briefs from HTML/CSS without bundling a 250 MB Chromium binary inside serverless functions (Vercel, Cloudflare Workers, AWS Lambda).

## Print CSS Best Practices

1. **Declare explicit `@page` geometry.** Set `size: A4;` (or `letter`) and consistent margins in `@page { margin: 16mm 14mm; }` instead of relying on browser defaults.
2. **Prevent ugly mid-row splits.** Apply `break-inside: avoid; page-break-inside: avoid;` to invoice line-item rows, summary totals, signature blocks, and callout cards. Repeat table headers across pages with `thead { display: table-header-group; }`.
3. **Preserve backgrounds and colors.** Enable `print_background: true` and `-webkit-print-color-adjust: exact; print-color-adjust: exact;` so shaded table headers and status badges render identically to screen previews.
4. **Use system or embedded fonts cleanly.** Prefer reliable system stacks or inlined `@font-face` WOFF2 data URLs so documents never fall back mid-render.
5. **Stream sensitive documents with zero retention.** For invoices, medical/legal PDFs, or PII, avoid storing rendered files in cloud object storage — stream raw PDF bytes straight back to your app (`store: false`).

## Rendering With Spork

Spork renders HTML or live URLs via managed Chromium at `POST /v1/pdf` (1 credit = $0.005, failed calls cost $0) with native `store: false` binary streaming ($0 surcharge) over REST, 7 zero-dependency SDKs, CLI, and OAuth 2.1 MCP (`https://mcp.spork.run/mcp`).

### Zero-Storage Binary PDF in TypeScript (`@spork-run/sdk`)
```ts
import { SporkClient } from "@spork-run/sdk";

const spork = new SporkClient({ autoIdempotencyKey: true });

const pdfBytes = await spork.htmlToPdfBinary({
  html: `<!doctype html>
<html>
  <head>
    <style>
      @page { size: A4; margin: 16mm; }
      body { font-family: system-ui, sans-serif; color: #141413; }
      tr, .totals { break-inside: avoid; }
    </style>
  </head>
  <body><h1>Invoice #1042</h1><p>Total due: $240.00</p></body>
</html>`,
  format: "A4",
  print_background: true,
  store: false,
});
```

### Over MCP (AI Agents)
- Call `html_to_pdf` with `{ "html": "...", "format": "A4", "print_background": true }`.
- Returns a 24-hour signed HTTPS download link without bloating agent context.

### Over CLI (`@spork-run/cli`)
```bash
npx @spork-run/cli pdf ./invoice.html --format A4 --print-background -o invoice.pdf
```

## References
- Avoiding Vercel 250 MB Puppeteer OOMs: https://spork.run/guides/vercel-puppeteer-250mb-oom-html-to-pdf
- HTML to PDF invoices playbook: https://spork.run/guides/html-to-pdf-invoices-without-puppeteer
- HTML to PDF API docs: https://spork.run/tools/html-to-pdf-api
