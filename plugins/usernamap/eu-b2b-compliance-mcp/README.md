# EU/FR 2026 B2B Compliance & Factur-X EN 16931 — Remote MCP & REST API

[![Official MCP Registry](https://img.shields.io/badge/MCP%20Registry-tech.bltech%2Feu--b2b--compliance--api-0969da)](https://registry.modelcontextprotocol.io/v0.1/servers/tech.bltech%2Feu-b2b-compliance-api/versions/latest)
[![Glama Connector](https://img.shields.io/badge/Glama-Connector-1a7f37)](https://glama.ai/mcp/connectors/tech.bltech/eu-b2b-compliance-api)
[![MCP Protocol](https://img.shields.io/badge/MCP-2026--07--28%20Streamable%20HTTP-38bdf8)](https://compliance.bltech.tech/docs/mcp)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1.0-1f2328)](https://compliance.bltech.tech/openapi.json)

Check an invoice, convert a CSV export to XML, or validate supplier identifiers. The hosted service offers 27 tools over [MCP](https://compliance.bltech.tech/docs/mcp), [REST](https://compliance.bltech.tech/docs/api) and [A2A](https://compliance.bltech.tech/docs/mcp#a2a). This repository contains the manifests, documentation and examples for version `2.29.0`.

| Start with | English | Français | Deutsch |
|---|---|---|---|
| CSV → invoice XML | [Convert a CSV](https://compliance.bltech.tech/tools/csv-to-facturx) | [Créer un fichier Factur-X](https://compliance.bltech.tech/fr/convertir-csv-en-factur-x) | [XRechnung oder ZUGFeRD erstellen](https://compliance.bltech.tech/de/csv-zu-xrechnung-zugferd) |
| Factur-X | [Check a PDF or XML](https://compliance.bltech.tech/tools/factur-x-validator) | [Vérifier une facture](https://compliance.bltech.tech/fr/validateur-factur-x) | [PDF oder XML prüfen (EN)](https://compliance.bltech.tech/tools/factur-x-validator) |
| VIES | [Check a VAT list](https://compliance.bltech.tech/tools/bulk-vies-art138) | [Vérifier une liste de TVA](https://compliance.bltech.tech/fr/verification-tva-vies-en-lot-des) | [USt-IdNr. prüfen](https://compliance.bltech.tech/de/ust-idnr-massenpruefung-vies-zm) |
| IBAN list | [Check a list](https://compliance.bltech.tech/tools/bulk-iban-validator) | [Vérifier des IBAN](https://compliance.bltech.tech/fr/verification-iban-en-lot) | [IBANs prüfen](https://compliance.bltech.tech/de/iban-massenpruefung) |
| SEPA XML | [Check a transfer file](https://compliance.bltech.tech/tools/sepa-validator) | [Vérifier un fichier](https://compliance.bltech.tech/fr/validateur-sepa-xml-pain001) | [SEPA-Datei prüfen](https://compliance.bltech.tech/de/sepa-xml-pruefer-pain001) |
| Usage and plans | [Compare plans](https://compliance.bltech.tech/pricing) | [Voir les tarifs](https://compliance.bltech.tech/fr/tarifs) | [Preise vergleichen](https://compliance.bltech.tech/de/preise) |

### Test discovery before sending an invoice

[Run a connection test](https://compliance.bltech.tech/docs/mcp) or [use curl](examples/curl-examples.md#8-discover-the-mcp-server) to check the server identity and list all 27 tools. Both requests work without a key and consume zero paid credits. The [Python and JavaScript examples](integrations/ai-agents-mcp-recipes.md) print the catalog without invoking a model.

For MCP `2026-07-28`, use `server/discover` to check capabilities or request `tools/list` directly. Older clients can still use `initialize` with `2025-06-18` or `2025-03-26`.

[Check a SIREN and read the plan limits](examples/curl-examples.md#9-check-a-siren-with-mcp) with two requests. You can run either one without a key or an invoice.

### Decide which data to send

For a checksum, use `validate_siren` or `validate_eu_vat`. These tools run on the API server without querying a registry. To check a company's current status, use a live lookup. A combined supplier, readiness or invoice audit can also call registries.

| Live check | Data sent to the registry |
|---|---|
| VIES | The target VAT number and your requester VAT number if you supply one |
| French company search (INSEE/SIRENE) | The nine-digit SIREN, including when derived from a SIRET |
| OpenPeppol Directory | A participant identifier, or a name and optional country |

The service queries the registry for each live check. It does not store those results in a shared application cache. Technical traces can contain lookup URLs, and the registries have their own retention policies. Use sample data to evaluate the service and send only authorized business data. [See how the checks work](https://compliance.bltech.tech/status).

### Check a Peppol address

Start with the [Directory search](https://compliance.bltech.tech/tools/peppol-lookup) or [use the French form](https://compliance.bltech.tech/fr/verification-peppol). Enter one identifier or a company name. A country filters a name search only. The free button works even with an active key. The paid button uses one credit for a lookup. Clear the identifier field before you search by name.

| What you have | JSON body for `POST /v1/verify/peppol` | What to check |
|---|---|---|
| A Belgian VAT number | `{"vat":"BE0403199702"}` | The Directory is queried for both the enterprise and VAT identifiers |
| A Finnish OVT address | `{"participant_id":"0216:003701120389"}` | Keep the `0037` prefix and the exact routing suffix, if supplied |
| A name and country | `{"name":"Sample company","country":"FI"}` | Review possible matches with the recipient |

Require `valid` and `upstream_available` before using `registered_on_peppol`. In a batch, check `lookup_ok` on each row. A failed request leaves the answer unknown. A successful empty search only means the public Directory returned no listing. Publication is [voluntary](https://peppol.org/tools-support/peppol-directory/). Confirm the address, profile and routing with the recipient or access point.

The [document identifiers](https://docs.peppol.eu/edelivery/codelists/) distinguish French CII XML (`supports_facturx_france_cii`) from a hybrid PDF (`supports_facturx_france_pdf`). A listed format cannot certify a particular file. The [Finnish generator](https://compliance.bltech.tech/fi/finvoice-peppol-ovt-api) creates a UBL draft. Verify VAT, routing and totals before sending.

### Verify a response in two calls

[Try the receipt verifier](https://compliance.bltech.tech/tools/verify-receipt) or use the [two-call curl example](examples/curl-examples.md#7-verify-the-origin-of-a-response). The sample checks a SIREN, then sends the complete result back for verification. Both calls use the free quota without a key.

| `verification_status` | What you can conclude |
|---|---|
| `authenticated` | Require `server_authenticated` to be `true`. The service verified the HMAC over the original result, operation, input hash, version and timestamp. |
| `integrity_only` | The SHA-256 digest matches. The server signature has not been verified. This can happen even when `valid` is `true`. |
| `invalid` | Stop and obtain the original response again. |

Keep the full JSON with its `receipt`. Submit it only if you are authorized to share it with this service. The REST limit is 512 KiB. A verified result records a past check. Use the provider or bank to confirm payment.

### Check a file before you integrate

On the [Factur-X validator](https://compliance.bltech.tech/tools/factur-x-validator), choose the example or select a PDF or XML file. Selecting a file leaves it in the browser until you press **Validate EN 16931**. The example uses the free allowance, even with a key enabled. Changing the source clears the previous result. Use synthetic data for your first test.

### Try two sample invoices

[Try two invoices in English](https://compliance.bltech.tech/tools/csv-to-facturx#two-invoices) · [Essayer en français](https://compliance.bltech.tech/fr/convertir-csv-en-factur-x#two-invoices) · [Auf Deutsch testen](https://compliance.bltech.tech/de/csv-zu-xrechnung-zugferd#two-invoices)

Open the preview and check the two amounts. Choose **Generate Batch (.zip)** to use two free calls. Download the ZIP and compare both PDF checksums with `audit-manifest.csv`. No account or payment card is required.

[Download the CSV sample](https://github.com/usernamap/eu-b2b-compliance-mcp/raw/refs/heads/main/examples/invoice-register.csv) and open the [conversion guide](examples/csv-to-facturx.md). The preview should show **2 invoices totaling €200.00 before VAT**. Previewing a file in your browser costs no credits. Generating invoices sends the entered data to the service, one request per attempted invoice.

Before using your own spreadsheet, check the seller details and payment account. Importing a CSV clears the demo seller and bank account. If you generated documents with an earlier version, review the payment details before sending them.

### Review a payment file

If you used an older generator, check the amount, currency, beneficiary, account and any mandate against your own records before submitting a file. Discard a file that contains example details or refers to a different invoice. Never pay an example invoice.

- [Read an XML or PDF invoice](https://compliance.bltech.tech/tools/einvoice-viewer). The reader shows which document you selected. To convert your XML, open the [PDF converter](https://compliance.bltech.tech/tools/xml-to-pdf-invoice) and select it again.
- [Check a transfer file](https://compliance.bltech.tech/tools/sepa-validator) or [prepare direct debit XML](https://compliance.bltech.tech/tools/sepa-pain008). Each amount must be positive and in EUR with at most two decimal places. Check the mandate reference and signature date for each debit.
- [Create a SEPA QR](https://compliance.bltech.tech/tools/epc-sepa-qr). Choose an open amount only if you want the payer to enter it. Read the QR and compare its contents to the invoice before sharing it.

The service creates and checks files. Your bank handles authorization and execution. A file checksum confirms file integrity only.

### Check a payment balance

[Open the converter](https://compliance.bltech.tech/guides/stripe-to-facturx) · [Essayer en français](https://compliance.bltech.tech/fr/stripe-vers-factur-x) · [Node.js example](examples/stripe_webhook_to_facturx.mjs)

A €120 invoice with €40 already paid has €80 left to pay. Run the example to check the generated PDF digest and the amounts extracted from its XML. A paid invoice should show €0 due.

**Before sending an older conversion**, compare the outstanding balance, recipient account and any QR code with the latest provider record. If the invoice has been paid in whole or in part, regenerate the PDF from current data. An existing PDF keeps the original printed payment instructions.

### Try a checksum without an account

```sh
curl -fsS https://compliance.bltech.tech/v1/validate/siren \
  -H 'Content-Type: application/json' \
  -d '{"siren":"732829320"}'
```

The example returns `"valid":true` and `"normalized":"732829320"`. It checks the number’s format and checksum. Use the separate company lookup for live registry data. Start with sample data, especially for invoice and bank files.

[Connect an MCP client](llms-install.md) · [Test an API call](https://compliance.bltech.tech/docs/api) · [Download an example invoice](examples/facturx-cii-sample.xml)

### Service endpoints

- **Production Portal & Live Sandbox**: https://compliance.bltech.tech/
- **Remote MCP Endpoint (`2026-07-28`, `2025-06-18` and `2025-03-26`, Streamable HTTP)**: `https://compliance.bltech.tech/mcp`
- **A2A v0.3 Endpoint & Agent Card**: `https://compliance.bltech.tech/a2a` · https://compliance.bltech.tech/.well-known/agent.json
- **MCP Server Card**: https://compliance.bltech.tech/.well-known/mcp.json
- **Glama Ownership Manifest**: https://compliance.bltech.tech/.well-known/glama.json
- **Official MCP Registry**: `tech.bltech/eu-b2b-compliance-api` — [Live Registry Listing](https://registry.modelcontextprotocol.io/v0.1/servers/tech.bltech%2Feu-b2b-compliance-api/versions/latest)
- **Glama Connector**: https://glama.ai/mcp/connectors/tech.bltech/eu-b2b-compliance-api
- **OpenAPI 3.1 Spec**: https://compliance.bltech.tech/openapi.json
- **APIs.json Catalog (`v0.18`)**: https://compliance.bltech.tech/.well-known/apis.json
- **LLM Reference**: https://compliance.bltech.tech/llms.txt · https://compliance.bltech.tech/llms-full.txt

> **Documentation & Specification Repository Only (Pure-Web Service):** This repository hosts documentation, MCP manifests (`server.json`, `glama.json`), and sample payloads for the cloud-hosted API at `https://compliance.bltech.tech`. No local binary or CLI is distributed.

---

## Connect to the free sandbox

[Set up Cursor or VS Code](https://compliance.bltech.tech/docs/mcp#mcp-start). Choose your editor on the connection page and review the server address before you approve. You can also test the connection there without a key.

For LobeChat, use the [LobeChat Plugin Manifest](https://compliance.bltech.tech/.well-known/lobe-plugin.json).

For clients using an `mcpServers` configuration, add this entry. Other clients can use the same URL with Streamable HTTP.

```json
{
  "mcpServers": {
    "eu-b2b-compliance": {
      "type": "http",
      "url": "https://compliance.bltech.tech/mcp"
    }
  }
}
```

### Choose one terminal command

To connect the free server from a terminal, run the command for your client. If you already have a license, see [how to reference your key](llms-install.md#3-add-a-key-if-you-need-higher-quotas) first.

**Claude Code** in your project directory

```sh
claude mcp add --transport http eu-b2b-compliance https://compliance.bltech.tech/mcp
```

**Codex CLI**

```sh
codex mcp add eu-b2b-compliance --url https://compliance.bltech.tech/mcp
```

For **Claude Desktop**, add a custom connector in your account. Paste `https://compliance.bltech.tech/mcp` and choose **No sign-in** for free access. [See the setup steps by client](https://compliance.bltech.tech/docs/mcp#mcp-clients).

### Optional Claude Code plugin

If you want the invoice skill alongside the server, choose this method instead of the terminal command. Review the [marketplace](.claude-plugin/marketplace.json), [server configuration](.mcp.json) and [skill](skills/eu-einvoicing-en16931-compliance/SKILL.md) before adding them.

Enter each line separately **inside Claude Code**. Wait for the first step to finish before adding the plugin.

```text
/plugin marketplace add usernamap/eu-b2b-compliance-mcp
```

```text
/plugin install eu-b2b-compliance@eu-b2b-compliance
```

### Plans and API keys

The free sandbox accepts up to 12 requests per minute per IP, with a separate limit of 10 premium calls per 24 hours per IP. Start there to check your inputs. [Compare the plans](https://compliance.bltech.tech/pricing) before opening Polar checkout.

| Plan | Price before VAT | Calls included per paid month or pack | Items per validation batch |
|---|---|---:|---:|
| Free | €0 | Rate limited (10 premium/24h) | 3 |
| [Indie](https://buy.polar.sh/polar_cl_X7WOmiqRPzBi8Eh63LsTLugGPVlUGUFxkHzya35akp1) | €9 per month | 10,000 | 50 |
| [Prepaid pack](https://buy.polar.sh/polar_cl_3P19e7hGRDNtCfRdCD0gyBUos6TlhoNimgWyz0g0B7z) | €19 once | 5,000 | 100 |
| [Starter](https://buy.polar.sh/polar_cl_VUulhznEgTHoizRs8hsVz7QxNB8Mj6J1MOesE0C6XFK) | €29 per month | 100,000 | 100 |
| [Scale](https://buy.polar.sh/polar_cl_ka0kM1WKUXIdRJxsQmnPtJ6Hgy3m9gO8kSs0e137kmS) | €99 per month | 1,000,000 | 100 |

For 100 SIREN checks, a full batch of 100 takes one request on the prepaid pack, Starter or Scale. Indie takes two batches of 50. The free sandbox takes 34 batches of three, spread across roughly three minutes. [Try a batch](https://compliance.bltech.tech/tools/batch-validator).

> **Turnkey 48h B2B Integration (from €490 excl. VAT):** Need your Stripe, Paddle, n8n, or ERP invoicing flow wired directly to Factur-X PDF/A-3, Peppol BIS 3.0, or SEPA XML? Email [support@bltech.tech](mailto:support@bltech.tech?subject=48h%20Turnkey%20Factur-X%20%2F%20Stripe%20%2F%20Peppol%20Integration) for a fixed-scope 48h integration quote.

### Check the file size before buying more calls

The [batch](https://compliance.bltech.tech/tools/batch-validator), [IBAN list](https://compliance.bltech.tech/tools/bulk-iban-validator) and [SEPA XML](https://compliance.bltech.tech/tools/sepa-validator) examples use the free quota even if you have activated a license. Choose the paid button explicitly to use your own input with that key.

When a batch or bank file exceeds the service limits, a capacity refusal costs no paid credit. An accepted paid check uses one credit even when the data fails validation. Read `capacity_action` before retrying.

- `reduce_input` — Check the limits of your key and the file. Split independent validation rows if appropriate. Keep bank files intact for review.
- `compare_offers` — The listed plans fit the measured size. You still need to validate the contents. Verify the whole response, including any links, before using it.

After a successful Polar license check, `X-Polar-Usage-Increment` reports the requested usage increment of 0 or 1. An absent header leaves usage uncertain on a paid request. Check `GET /v1/auth/whoami` before retrying.

If a paid call times out or returns HTTP 503, check the balance with `GET /v1/auth/whoami` before retrying. This balance check costs zero credits. A 503 alone does not establish that the key was rejected or whether a request was counted.

### Track an active subscription

The first month is included with your subscription license. Each subsequent full paid month adds the plan allowance once after payment verification. Unused calls carry forward while the same subscription is active. The prepaid pack is a separate, one-time balance.

For example, after a verified Indie renewal your cumulative limit reaches 20,000 calls. If you have used 7,000 in total, you have 13,000 left.

In a paid validation batch, the combined limit for Peppol lookups, VIES checks and readiness checks is 20. XML validation is limited to 15 items and 150,000 bytes of XML in total per paid batch.

After purchase, use the license key issued by Polar. Keep it in a secret store and pass it in `Authorization: Bearer <YOUR_POLAR_LICENSE_KEY>`. Keep keys out of URLs, prompts and shared configuration files. `GET /v1/auth/whoami` checks the key without spending a call. Inspect `authenticated`, `tier`, `usage`, `limit_usage` and `remaining_calls`. A balance of `0` is exhausted. A `null` balance is unknown.

In the browser, choose **Verify and activate in this tab** only when you want tools to use that key. **Refresh balance** checks the saved key for free. A checkout return page alone does not activate the key. If a call returns `402` with `license_quota_exceeded`, refresh the balance before retrying. Failed or ambiguous provider responses never trigger a second debit attempt by the service.

---

## Free Interactive Web Validators

- **1-Call Pan-EU 2026 E-Invoicing Readiness Audit (Live INSEE GE/ETI vs PME + EU VIES Art. 138 + OpenPeppol Score 0–100 + CSV Batch)**: https://compliance.bltech.tech/tools/einvoice-readiness-2026 · [Français](https://compliance.bltech.tech/fr/test-eligibilite-facture-electronique-2026) · [Belgium](https://compliance.bltech.tech/be/peppol-readiness-check) · [Deutsch](https://compliance.bltech.tech/de/e-rechnung-check-2026)
- **Universal E-Invoice Viewer & ERP JSON Parser (XML / Hybrid PDF/A-3 -> JSON & Readable Preview)**: https://compliance.bltech.tech/tools/einvoice-viewer · [Français](https://compliance.bltech.tech/fr/lecteur-factur-x-xml) · [Deutsch XRechnung Viewer](https://compliance.bltech.tech/de/xrechnung-viewer-online) · [Nederlands UBL Lezer](https://compliance.bltech.tech/nl/ubl-factuur-lezer)
- **Dutch / Flemish Belgium 2026 Peppol & OGM Tools (NL)**: https://compliance.bltech.tech/nl/peppol-check-belgie · https://compliance.bltech.tech/nl/ogm-gestructureerde-mededeling
- **Bidirectional E-Invoice Converter (Peppol UBL 2.1 / XRechnung 3.0 ↔ Factur-X CII ↔ Printable Hybrid PDF/A-3 + EPC QR)**: https://compliance.bltech.tech/tools/ubl-to-facturx · [Français](https://compliance.bltech.tech/fr/convertir-ubl-factur-x) · [Deutsch XRechnung -> ZUGFeRD PDF](https://compliance.bltech.tech/de/xrechnung-zu-zugferd-pdf)
- **Embed invoice XML in a PDF (or generate from JSON) -> Hybrid Factur-X PDF/A-3 (EN 16931)**: https://compliance.bltech.tech/tools/pdf-to-facturx · [Français](https://compliance.bltech.tech/fr/convertir-pdf-en-factur-x) · [Stripe Guide](https://compliance.bltech.tech/guides/stripe-to-facturx) · [ZUGFeRD DE](https://compliance.bltech.tech/de/zugferd-facturx-api)
- **Live OpenPeppol Participant Lookup (BE 0208, FR 0225, EU 2026)**: https://compliance.bltech.tech/tools/peppol-lookup · [Français](https://compliance.bltech.tech/fr/verification-peppol) · [Belgium Peppol 2026](https://compliance.bltech.tech/be/peppol-2026-api)
- **ISO 20022 SEPA Credit Transfer XML Generator (`pain.001.001.03` & `.09`)**: https://compliance.bltech.tech/tools/sepa-pain001 · [Français](https://compliance.bltech.tech/fr/generateur-sepa-xml-pain001)
- **ISO 20022 SEPA `pain.001` XML Bank Rejection Pre-Flight Validator (Qonto, BNP, Sparkasse, DATEV)**: https://compliance.bltech.tech/tools/sepa-validator · [Français](https://compliance.bltech.tech/fr/validateur-sepa-xml-pain001) · [Deutsch](https://compliance.bltech.tech/de/sepa-xml-pruefer-pain001)
- **EPC069-12 / GiroCode SEPA Payment QR Code Generator (Vector SVG + PDF/A-3)**: https://compliance.bltech.tech/tools/epc-sepa-qr · [Français](https://compliance.bltech.tech/fr/generateur-qr-code-sepa-epc) · [Deutsch / GiroCode](https://compliance.bltech.tech/de/girocode-epc-qr-api)
- **German XRechnung 3.0 (`BR-DE-1..21`) & Leitweg-ID Validator / Generator**: https://compliance.bltech.tech/de/xrechnung-3-validator-api
- **Belgian OGM/VCS (`+++XXX/XXXX/XXXXX+++` Mod-97) & EU Payment References (ISO 11649 `RF`, Swiss `QRR`)**: https://compliance.bltech.tech/be/ogm-vcs-peppol-api · https://compliance.bltech.tech/tools/eu-payment-references
- **n8n / Make.com / Zapier Factur-X & SEPA Blueprint**: https://compliance.bltech.tech/guides/n8n-make-facturx-automation
- **Verify response integrity and origin (SHA-256 & HMAC)**: https://compliance.bltech.tech/tools/verify-receipt
- **Generate EN 16931 Credit Notes (TypeCode 381 + BT-25 Preceding Ref)**: https://compliance.bltech.tech/tools/credit-note-generator · [Français Avoir](https://compliance.bltech.tech/fr/generateur-avoir-factur-x) · [Deutsch Gutschrift](https://compliance.bltech.tech/de/gutschrift-xrechnung-api)
- **ERP & Banking Integration Guides (Qonto/Shine, DATEV, Odoo/Exact)**: https://compliance.bltech.tech/fr/sepa-pain001-qonto-shine-api · https://compliance.bltech.tech/de/datev-xrechnung-zugferd-api · https://compliance.bltech.tech/be/odoo-exact-peppol-api
- **Generate EN 16931 Factur-X CII & Peppol UBL 2.1 XML (JSON -> XML)**: https://compliance.bltech.tech/tools/facturx-generator · [Français](https://compliance.bltech.tech/fr/generateur-factur-x)
- **French Factur-X 2026 / EN 16931 Error Decoder**: https://compliance.bltech.tech/fr/erreurs-factur-x-en16931
- **31 European Country VAT Format & Live VIES Pages**: `/vat/fr`, `/vat/de`, `/vat/es`, `/vat/it`, `/vat/be`, `/vat/nl`, ... ([all 31 jurisdictions](https://compliance.bltech.tech/sitemap.xml))
- **Supplier KYB and IBAN consistency checks**: https://compliance.bltech.tech/tools/kyb-supplier · [Français](https://compliance.bltech.tech/fr/verification-fournisseur-kyb)
- **Bulk CSV File Upload & Multi-Column Batch Compliance Validator (Stripe/Odoo/HubSpot CSV Auto-Detect · 5 Free -> 50–100 Paid)**: https://compliance.bltech.tech/tools/batch-validator
- **Factur-X PDF/A-3 & Peppol UBL 2.1 EN 16931 Validator**: https://compliance.bltech.tech/tools/factur-x-validator
- **Validateur Factur-X 2026 PDF/A-3 & XML EN 16931 (Français)**: https://compliance.bltech.tech/fr/validateur-factur-x
- **VAT format check and dated VIES report**: https://compliance.bltech.tech/tools/eu-vat-vies · [Français](https://compliance.bltech.tech/fr/verification-tva-vies)
- **French SIREN / SIRET -> FR Intra-EU VAT & Live INSEE SIRENE**: https://compliance.bltech.tech/tools/siren-tva · [Français](https://compliance.bltech.tech/fr/siren-tva-insee)
- **Simulateur Fiscal France 2026 Micro-BNC 293 E vs SASU (Français)**: https://compliance.bltech.tech/fr/calculateur-micro-bnc-sasu-2026
- **ISO 13616 SEPA IBAN & BIC/SWIFT Validator**: https://compliance.bltech.tech/tools/iban-validator
- **Remote MCP & A2A v0.3 Setup Guide**: https://compliance.bltech.tech/docs/mcp

---

## MCP tools, resources and prompts

### 27 read-only tools (`readOnlyHint: true`, `destructiveHint: false`) + `GET /v1/auth/whoami`

| MCP Tool | REST Endpoint | Capability |
|---|---|---|
| `audit_einvoice_readiness_2026` | `POST /v1/readiness/einvoice-2026` | Combine INSEE, VIES and Peppol results. Pause automation on `PARTIAL_UPSTREAM_UNAVAILABLE` and retry later. |
| `validate_sepa_pain001` | `POST /v1/validate/sepa-pain001` | **ISO 20022 SEPA `pain.001.001.03`/`.09` Bank Pre-Flight Validator**: Catches `NbOfTxs`, cent-exact `CtrlSum`, Mod-97-10 IBAN/BIC, non-EPC Latin characters (with sanitized fix suggestions), duplicate `EndToEndId` & structured `RF`/OGM references before bank upload (`5` Free / `50` Indie / `250` Paid) |
| `convert_einvoice_format` | `POST /v1/convert/einvoice` | Convert supported invoice fields between UBL, XRechnung, CII and Factur-X PDF. Check currency, document type, VAT, total, prepayments, rounding and balance. Review references and unmapped fields before sending. |
| `verify_peppol_participant` | `POST /v1/verify/peppol` | Find advertised document types. [Interpret exact and partial results](#check-a-peppol-address). |
| `embed_facturx_pdf` | `POST /v1/embed/facturx-pdf` | Embed invoice XML in an existing PDF or generate a new page. Check visible text, currency, totals, beneficiary and QR separately on any supplied page. |
| `generate_epc_qr` | `POST /v1/generate/epc-qr` | Generate a payment QR in SVG. Use `amount_eur` for a fixed amount. Omit that field for a payer-chosen amount. Check the decoded account and amount. |
| `validate_payment_reference` | `POST /v1/validate/payment-ref` | **EU Payment & E-Invoice Routing Reference Engine**: Validate & generate Belgian OGM/VCS (`+++XXX/XXXX/XXXXX+++` Mod-97), German XRechnung 3.0 Leitweg-ID (`BT-10` ISO 7064 Mod-97-10), ISO 11649 `RF`, and Swiss 27-digit `QRR` |
| `generate_sepa_pain001` | `POST /v1/generate/sepa-pain001` | Prepare a transfer batch in EUR. Supply verified payer and payee information. Limits per file are 5 transfers free, 50 on Indie and 250 with the prepaid pack, Starter or Scale. |
| `verify_compliance_receipt` | `POST /v1/receipts/verify` | Check `verification_status` and require `server_authenticated` for verified origin. A matching digest alone cannot authenticate a response. |
| `generate_facturx_xml` | `POST /v1/generate/facturx-xml` | **JSON -> EN 16931 XML Generator**: Generates self-validated **Factur-X CII (`factur-x.xml`)**, **Peppol BIS 3.0 UBL 2.1**, or **German KoSIT XRechnung 3.0 (`BR-DE-1..21`)** XML with cent-accurate `BR-CO-10/13/15/16` totals, auto FR VAT from SIREN & SHA-256 receipt |
| `audit_eu_supplier_kyb` | `POST /v1/kyb/eu-supplier` | Check supplier identifiers and optional bank details. For a live directory lookup, include a VAT number or French identifier and set `include_peppol` to `true`. Confirm account ownership separately. |
| `audit_facturx_2026` | `POST /v1/audit/facturx-2026` | Inspect invoice amounts, document fields and available supplier and customer registry results. Confirm legal requirements independently. |
| `validate_siren` | `POST /v1/validate/siren` | French 9-digit SIREN (Luhn) + exact FR Intra-EU VAT derivation |
| `validate_siret` | `POST /v1/validate/siret` | French 14-digit SIRET (Luhn + official INSEE La Poste HQ & post-2012 mod-5 rule) |
| `validate_eu_vat` | `POST /v1/validate/vat` | Offline check-digit validation across **31/31** European jurisdictions (EU-27 + XI + GB + CH + NO) |
| `verify_eu_vies_live` | `POST /v1/verify/eu-vies` | Get a VAT status from VIES. Add your own authorized `requester_vat` to request a consultation reference. Check the returned date and reference before saving the record. |
| `enrich_fr_company_live` | `POST /v1/enrich/fr-company` | **LIVE** French Government INSEE SIRENE active/ceased status, legal name, NAF/APE, siège SIRET |
| `validate_iban` | `POST /v1/validate/iban` | Check an IBAN checksum and optional BIC. This tool ignores the deprecated `include_peppol` flag. For a directory lookup, call `verify_peppol_participant` separately. |
| `validate_facturx_xml` | `POST /v1/validate/facturx-xml` | Linear-time `O(N)` zero-ReDoS validator for **Factur-X CII & Peppol UBL 2.1** (EN 16931 `BR-16`, `BR-CO-10/13/15/16`, XXE fail-closed) |
| `validate_facturx_pdf` | `POST /v1/validate/facturx-pdf` | Native zero-dependency **Factur-X / ZUGFeRD PDF/A-3** extractor (`application/pdf` or `pdf_base64`, `FlateDecode` zlib, `512 KiB` zip-bomb hard cap) + EN 16931 audit |
| `calculate_fr_2026_fiscal` | `POST /v1/fiscal/fr-2026` | Compare the calculator’s French fiscal scenarios. Check assumptions and rates independently before using an estimate. |
| `parse_einvoice_to_json` | `POST /v1/parse/einvoice` | Extract invoice data as JSON from a supported XML or hybrid PDF. |
| `convert_stripe_invoice_to_facturx` | `POST /v1/convert/stripe-to-facturx` | Convert supported Stripe, Polar or Paddle JSON to XML or a hybrid PDF. Contradictions return HTTP 422 without a file. See the [balance checks](integrations/stripe-node-python-make-facturx-pdf.md). |
| `generate_sepa_pain008` | `POST /v1/generate/sepa-pain008` | Prepare direct debit XML in EUR with the creditor ID, each mandate reference and its signature date. Check each mandate separately before submitting the file. |
| `validate_sepa_pain008` | `POST /v1/validate/sepa-pain008` | Check direct debit XML before sending it to a bank. |
| `parse_sepa_camt_to_json` | `POST /v1/parse/sepa-camt` | Read CAMT.053 statements and CAMT.054 notifications. Check `all_balances_reconciled` separately from `valid`. |
| `validate_batch` | `POST /v1/validate/batch` | Validate up to 3 items free, 50 with Indie or 100 with Pack, Starter or Scale. Peppol, VIES and readiness share a cap of 3 live rows free or 20 paid per batch. |

### 3 MCP Resources & 2 MCP Prompts
- **Resources (`resources/list`, `resources/read`)**: `compliance://eu/factur-x-2026-rules`, `compliance://eu/vat-vies-art138-guide`, `compliance://eu/pricing-and-auth`.
- **Prompts (`prompts/list`, `prompts/get`)**: `audit_eu_b2b_supplier`, `audit_facturx_invoice`.

---

## Ready-to-Import Integrations (Stripe/Node/Python/Make, n8n, Postman, GitHub Actions)
- **AI Agents & IDE Recipes (Claude Code, Cursor, OpenAI Agents SDK, Vercel AI SDK, A2A v0.3)**: [`integrations/ai-agents-mcp-recipes.md`](integrations/ai-agents-mcp-recipes.md)
- **Stripe / Node.js / Python / Make.com / Zapier -> Hybrid Factur-X PDF/A-3 Recipe**: [`integrations/stripe-node-python-make-facturx-pdf.md`](integrations/stripe-node-python-make-facturx-pdf.md)
- [Review an incoming invoice in n8n](#review-a-supplier-invoice-in-n8n) with separate invoice and supplier receipts.
- [Run the EHF and SEPA example](examples/nordics_ehf_and_sepa_batch.mjs) with `node examples/nordics_ehf_and_sepa_batch.mjs`. Three anonymous requests generate an invoice, convert it to PDF and verify that an empty transfer batch is rejected.
- **Postman Collection v2.1** with anonymous examples and payment templates to complete: [`integrations/postman-collection-v2.1.json`](integrations/postman-collection-v2.1.json)
- [Check synthetic PDF and XML fixtures in GitHub Actions](#check-synthetic-pdf-and-xml-fixtures-in-github-actions) with explicit opt-in.

### Review a supplier invoice in n8n

1. Import [the inactive workflow](integrations/n8n-facturx-2026-and-kyb.json). Use a version of n8n that supports Form Trigger 2.8 and separate binary data. Attach a Basic Auth credential to the form, keep the URL private and use HTTPS. Check your instance’s execution history and storage settings before testing.
2. Start a test execution and upload **one synthetic hybrid PDF**, up to 2 MiB. The first call sends the PDF to this service. It can check the seller and buyer against VIES and the French company register. The second call runs only after a clear invoice check. It sends supplier identifiers and, if entered, the IBAN and requester VAT. Use only data you have permission to share.
3. Inspect the final node. `READY_FOR_ERP_REVIEW` means the technical checks passed. Confirm the document, counterparty and bank details independently before posting. `MANUAL_FINANCE_REVIEW`, a stopped execution or an empty result needs investigation. The template never authorizes payment. Without a VIES consultation number, a VAT lookup can require manual review.

**Updating an existing import?** Reimport into a separate inactive workflow. The previous template could miss the PDF field or route invoice warnings to the posting branch. It could also put the supplier hash in the invoice field. Review earlier decisions against the original documents. The new outputs separate `audit_receipt_sha256` for the invoice and `kyb_receipt_sha256` for the supplier. Update any rule that expects `READY_FOR_ERP_POSTING`. A digest alone cannot authenticate a response.

A complete run makes two live calls. For paid volumes, use n8n Header Auth on **both** HTTP nodes with the `Authorization` header and a Bearer value stored in credentials. Keep keys out of exported JSON. [Compare usage limits](https://compliance.bltech.tech/pricing) before connecting a license.

### Check synthetic PDF and XML fixtures in GitHub Actions

Copy [the sample](integrations/github-actions-facturx-ci.yml) into `.github/workflows/` in a dedicated test repository. Changes under `invoices/` trigger a check of **all** PDF and UTF-8 XML files under that directory, including nested files. The job sends their contents to `compliance.bltech.tech`. Use a repository containing only synthetic examples and restrict who can submit changes.

Set the repository variable `FACTURX_SEND_TEST_FIXTURES` to `true` only after reviewing the directory and approving these requests. The job fails before checkout without this opt-in. The template runs anonymously. Keep paid keys and customer invoices out of pull requests.

An empty set, a symlink, invalid input, warnings, an unexpected response, a digest mismatch or an HTTP error fails the job. A rate limit can also stop a run. Check the first failing fixture locally. A passing run covers these API checks only. It cannot certify PDF/A conformance or legal compliance. Earlier versions could finish without checking XML or PDFs outside a single subdirectory level.

## Examples, Ecosystem, Security & Legal
- Curated Belgium Peppol 2026 Hub (`0208`/`9925`, OGM/VCS, UBL 2.1, SEPA): https://github.com/usernamap/awesome-belgium-peppol-2026
- Curated Germany & DACH E-Rechnung 2026 Hub (XRechnung 3.0, ZUGFeRD 2.3, Leitweg-ID, GiroCode): https://github.com/usernamap/awesome-germany-erechnung-xrechnung-zugferd-2026
- Curated Pan-EU Peppol & E-Invoicing 2026 Hub (BE/FR/DE/PL/SEPA): https://github.com/usernamap/awesome-eu-peppol-einvoicing-2026
- Curated France Factur-X 2026 Hub: https://github.com/usernamap/awesome-france-facturx-2026
- cURL & JSON-RPC examples: [`examples/curl-examples.md`](examples/curl-examples.md)
- Sample EN 16931 Factur-X CII invoice: [`examples/facturx-cii-sample.xml`](examples/facturx-cii-sample.xml)
- Security disclosure: [`SECURITY.md`](SECURITY.md) & https://compliance.bltech.tech/.well-known/security.txt
- Terms / Privacy (GDPR Art. 13) / Mentions Légales (LCEN): https://compliance.bltech.tech/terms · https://compliance.bltech.tech/privacy · https://compliance.bltech.tech/mentions-legales

### ISO 20022 SEPA Direct Debit (`pain.008`) & EPC016-08 Creditor ID (`ICS` / `Gläubiger-ID`)

- **`POST /v1/generate/sepa-pain008`** (`generate_sepa_pain008`): Generate ISO 20022 `pain.008.001.02` & `pain.008.001.08` Direct Debit XML (`CORE` / `B2B`, `FRST`/`RCUR`/`OOFF`/`FNAL`, Mandate `MndtId`/`DtOfSgntr`, cent-exact `CtrlSum`, EPC016-08 Mod-97-10 Creditor Identifier verification).
- **`POST /v1/validate/sepa-pain008`** (`validate_sepa_pain008`): Pre-flight bank rejection checker for `pain.008` XML (raw `application/xml` or JSON, XXE fail-closed, Creditor ID Mod-97, IBANs, duplicate `EndToEndId`, EPC Latin charset fix suggestions).
- **Interactive Web Tools (EN / FR / DE)**: [SEPA pain.008 Generator & Validator](https://compliance.bltech.tech/tools/sepa-pain008) · [Prélèvement SEPA XML FR](https://compliance.bltech.tech/fr/prelevement-sepa-xml-pain008) · [SEPA-Lastschrift XML DE](https://compliance.bltech.tech/de/sepa-lastschrift-xml-pain008).

### ISO 20022 Bank Statement Reconciliation (`camt.053` & `camt.054`) + Live Status & Trust Center

- **`POST /v1/parse/sepa-camt`** (`parse_sepa_camt_to_json`): Stateless parser for ISO 20022 `camt.053` bank statements and `camt.054` notifications (`.02`/`.04`/`.08`/`.10`) into ERP JSON with cent-exact `OPBD`/`CLBD` balance parity and automatic Belgian OGM, Swiss QRR & ISO 11649 RF reference validation.
Try the [sample statement](examples/sample-camt053-v08.xml) in a viewer below. Its EUR 1,000 opening balance and EUR 500 booked credit give a EUR 1,500 closing balance. Read `all_balances_reconciled` before using the CSV.

| Value | Meaning | Next step |
|---|---|---|
| `true` | All statement balances match the booked entries. | Compare the entries with your own ledger. |
| `false` | At least one balance differs. | Review the entries and totals before import. |
| `null` | Evidence is incomplete, for example a missing booking status. | Obtain the booked statement. |

A batch credit of EUR 12 split into EUR 8 and EUR 4 contributes EUR 12 once. An inconsistent split returns HTTP 422 with no exportable totals. Matching balances alone cannot establish that a specific invoice was paid.

- **Interactive CAMT.053/054 Viewers & CSV Exporters (EN / FR / DE / NL)**: [EN Viewer](https://compliance.bltech.tech/tools/camt053-viewer) · [FR Lecteur](https://compliance.bltech.tech/fr/lecteur-camt053-xml) · [DE Viewer](https://compliance.bltech.tech/de/camt053-viewer-online) · [NL Lezer](https://compliance.bltech.tech/nl/camt053-lezer-belgie-nederland).
- **Enterprise Status & Trust Center**: [https://compliance.bltech.tech/status](https://compliance.bltech.tech/status) — five checks on demand for the API version, three sample calculations and the MCP catalog. Payment and registry availability are outside this test.

### E-invoice parsing and conversion (Italy FatturaPA v1.2 + Poland KSeF FA(2)/FA(3))

- **`POST /v1/parse/einvoice` & `POST /v1/convert/einvoice`** parse and convert the following XML formats into 1 canonical ERP JSON schema, Peppol BIS 3.0 UBL, Factur-X CII, or Printable Hybrid PDF/A-3 (+ vector EPC SEPA QR): Factur-X/ZUGFeRD CII, Peppol UBL 2.1, German XRechnung 3.0, **Italian FatturaPA v1.2 (FPR12/FPA12 SdI)**, and **Polish KSeF FA(2)/FA(3)**.
For supported Polish VAT invoices, the converter distinguishes the invoice total (`P_15`) from the remaining amount due. A declared payment of EUR 430 against EUR 1,230 leaves EUR 800 due. Full settlement leaves zero due and no payment QR. Inconsistent payment declarations stop conversion. [See the original KSeF sample](examples/sample-ksef-fa3.xml).

- **Interactive Localized Viewers & Converters**: [Italy FatturaPA v1.2 Viewer](https://compliance.bltech.tech/it/lettore-fattura-elettronica-xml) · [Poland KSeF FA(3) Viewer](https://compliance.bltech.tech/pl/podglad-faktury-ksef-xml).

- **Spain Facturae 3.2 / 3.2.2 (`<fe:Facturae>` FACe / Veri*Factu)**: `POST /v1/parse/einvoice` & `POST /v1/convert/einvoice` also support Spanish Facturae documents. Try the [Spanish Facturae Viewer & Converter](https://compliance.bltech.tech/es/visor-facturae-xml-online).

- **Zero-Dependency SDK Blueprints (`/docs/sdks` + `examples/`)**: Example clients in **TypeScript/Node.js, Python stdlib, PHP 8, and Go** plus runnable sample fixtures for **CAMT.053, Italy FatturaPA v1.2, Poland KSeF FA(3), and Spain Facturae 3.2.2** -> [https://compliance.bltech.tech/docs/sdks](https://compliance.bltech.tech/docs/sdks).

- **Enterprise B2G/B2B Order/Contract Refs (`BT-13`/`BT-12`) & Bulk Multi-Format E-Invoice Auditor**: Lossless `purchase_order_reference` (`BT-13`) & `contract_reference` (`BT-12`) across CII/UBL/XRechnung + drag-and-drop multi-file EU invoice ledger CSV auditor ([EN](https://compliance.bltech.tech/tools/bulk-einvoice-audit) · [FR](https://compliance.bltech.tech/fr/audit-lot-factures-2026) · [DE](https://compliance.bltech.tech/de/stapel-erechnung-pruefer)).
