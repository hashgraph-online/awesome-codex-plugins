---
name: eu-einvoicing-en16931-compliance
description: "Check European B2B invoice data, validate supplier identifiers, prepare SEPA files and read bank statements using the hosted EU B2B Compliance service."
---

# EU invoice, supplier and payment checks

Use `https://compliance.bltech.tech/mcp` for Streamable HTTP or the [OpenAPI document](https://compliance.bltech.tech/openapi.json) for REST. Only send data the user has authorized for this hosted service. Use sample data when testing the integration. Ask for missing account, amount, invoice or mandate details before generating a file.

## Discover the available tools

For MCP `2026-07-28`, use `server/discover` and `tools/list`. For `2025-06-18` and `2025-03-26`, start with `initialize`. Read the selected tool's `inputSchema`. The [connection test](https://compliance.bltech.tech/docs/mcp) and tool discovery use no paid credits.

## Route a task to one of 27 read-only tools

| Task | MCP tool | REST endpoint |
|---|---|---|
| Check registry and Peppol readiness | `audit_einvoice_readiness_2026` | `POST /v1/readiness/einvoice-2026` |
| Validate a transfer file | `validate_sepa_pain001` | `POST /v1/validate/sepa-pain001` |
| Convert supported invoice formats | `convert_einvoice_format` | `POST /v1/convert/einvoice` |
| Look up a Peppol participant | `verify_peppol_participant` | `POST /v1/verify/peppol` |
| Create a hybrid PDF or embed invoice XML | `embed_facturx_pdf` | `POST /v1/embed/facturx-pdf` |
| Create an EPC payment QR code | `generate_epc_qr` | `POST /v1/generate/epc-qr` |
| Check a payment or routing reference | `validate_payment_reference` | `POST /v1/validate/payment-ref` |
| Generate a transfer batch | `generate_sepa_pain001` | `POST /v1/generate/sepa-pain001` |
| Verify a service response | `verify_compliance_receipt` | `POST /v1/receipts/verify` |
| Generate invoice XML | `generate_facturx_xml` | `POST /v1/generate/facturx-xml` |
| Check supplier identifiers | `audit_eu_supplier_kyb` | `POST /v1/kyb/eu-supplier` |
| Audit a supported invoice | `audit_facturx_2026` | `POST /v1/audit/facturx-2026` |
| Check a French SIREN | `validate_siren` | `POST /v1/validate/siren` |
| Check a French SIRET | `validate_siret` | `POST /v1/validate/siret` |
| Check a VAT number format | `validate_eu_vat` | `POST /v1/validate/vat` |
| Request a VIES status | `verify_eu_vies_live` | `POST /v1/verify/eu-vies` |
| Look up a French business | `enrich_fr_company_live` | `POST /v1/enrich/fr-company` |
| Check an IBAN and BIC format | `validate_iban` | `POST /v1/validate/iban` |
| Validate supported invoice XML | `validate_facturx_xml` | `POST /v1/validate/facturx-xml` |
| Inspect a Factur-X PDF | `validate_facturx_pdf` | `POST /v1/validate/facturx-pdf` |
| Run the French fiscal scenario calculator | `calculate_fr_2026_fiscal` | `POST /v1/fiscal/fr-2026` |
| Extract invoice data | `parse_einvoice_to_json` | `POST /v1/parse/einvoice` |
| Convert a Stripe, Polar or Paddle invoice | `convert_stripe_invoice_to_facturx` | `POST /v1/convert/stripe-to-facturx` |
| Generate a direct debit file | `generate_sepa_pain008` | `POST /v1/generate/sepa-pain008` |
| Check a direct debit file | `validate_sepa_pain008` | `POST /v1/validate/sepa-pain008` |
| Read a CAMT.053 or CAMT.054 file | `parse_sepa_camt_to_json` | `POST /v1/parse/sepa-camt` |
| Validate a group of inputs | `validate_batch` | `POST /v1/validate/batch` |

## Interpret the result

- **Company records**. A valid checksum establishes the format of an identifier. For registry evidence, check the exact identifier, date and source status. Use an authorized `requester_vat` only when a VIES consultation reference is needed. Treat `PARTIAL_UPSTREAM_UNAVAILABLE` as inconclusive.
- **Invoices**. Compare currency, totals, prepayments, outstanding balance and beneficiary to the source before sharing a file. A successful conversion alone cannot establish regulatory compliance.
- **Payments**. Generating XML or an EPC QR code does not execute a payment. Confirm the beneficiary and mandate separately. For a statement, require `all_balances_reconciled` to be `true` before automatic reconciliation. A value of `null` means insufficient evidence. Use the actual provider or bank record to confirm settlement.
- **Signed responses**. Pass the original `result.structuredContent` as the `response` argument to `verify_compliance_receipt`. Require `verification_status` equal to `authenticated` and `server_authenticated` equal to `true` before attributing the result to this service. A result of `integrity_only` leaves the origin unconfirmed. Stop on `invalid`.

## Select the right check

Use `validate_siren` or `validate_eu_vat` for checksum checks without a registry request. Live checks send VAT numbers to VIES, a SIREN to the French company search or a participant ID or name and optional country to OpenPeppol. Combined audits may trigger those checks. Use only authorized data. The application does not cache lookup results across requests. URLs can appear in technical traces.

For OpenPeppol, submit one identifier or a name with an optional country. Preserve the full Finnish address (e.g. `0216:003701120389`). Check `valid` and `upstream_available` before `registered_on_peppol`, or `lookup_ok` in a batch. Treat name matches as candidates. An empty Directory search cannot rule out participation. Verify routing with the recipient.

## Check the quota

Read `capacity_action` on a batch or bank file refusal. With `reduce_input`, check the file and applicable limits. With `compare_offers`, the suggested plans fit the measured size only. Preserve all fields when verifying the response. A capacity refusal uses no paid credit. An admitted paid check uses one credit even if validation fails. Keep bank files intact. After a timeout, check `GET /v1/auth/whoami` before retrying.

The free quota is 12 requests per minute and 25 premium calls per 24 hours per IP. For a paid license, let the client inject the key from a secret store. Keep keys out of messages, logs and URLs. `GET /v1/auth/whoami` checks the remaining quota for free. Each admitted paid `tools/call` uses one credit. See the [prepaid and monthly plans](https://compliance.bltech.tech/pricing) for limits.
