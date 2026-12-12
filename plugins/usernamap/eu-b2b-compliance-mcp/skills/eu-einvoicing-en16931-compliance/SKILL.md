---
name: eu-einvoicing-en16931-compliance
description: "Deterministic and live-registry Pan-EU 2026 B2B compliance workflows via hosted Streamable HTTP MCP (https://compliance.bltech.tech/mcp): 6-format EU e-invoice parsing & conversion (Factur-X/ZUGFeRD PDF/A-3, Peppol BIS 3.0 UBL, German XRechnung 3.0, Italian FatturaPA v1.2, Polish KSeF FA(2)/FA(3), Spanish Facturae 3.2.2), ISO 20022 SEPA pain.001/pain.008/CAMT.053 reconciliation, live INSEE SIRENE, EU VIES Art. 138 consultation proofs, and OpenPeppol reachability."
---

# EU & France 2026 B2B E-Invoicing, Peppol & SEPA Compliance

Use the hosted, stateless, zero-LLM Remote MCP server (`https://compliance.bltech.tech/mcp`) or REST API (`https://compliance.bltech.tech/openapi.json`) whenever an application, ERP, SaaS billing pipeline, or AI agent needs deterministic validation, conversion, or official registry verification for European B2B invoicing and payments.

## Quick Tool Routing (`23` Read-Only Tools)

| Task | MCP Tool | REST Endpoint |
| :--- | :--- | :--- |
| Audit any EU company's 2026 e-invoicing readiness (INSEE + VIES + OpenPeppol score 0–100) | `audit_einvoice_readiness_2026` | `POST /v1/readiness/einvoice-2026` |
| Parse incoming Factur-X / Peppol UBL / XRechnung 3.0 XML or PDF/A-3 -> ERP JSON | `parse_einvoice_to_json` | `POST /v1/parse/einvoice` |
| Convert Peppol UBL / XRechnung 3.0 ↔ Factur-X CII ↔ Hybrid PDF/A-3 (+ EPC QR) | `convert_einvoice_format` | `POST /v1/convert/einvoice` |
| Embed `factur-x.xml` + ISO 19005-3 XMP into any PDF (or render from JSON) | `embed_facturx_pdf` | `POST /v1/embed/facturx-pdf` |
| Extract & validate Factur-X / ZUGFeRD PDF/A-3 or EN 16931 XML (`BR-16`, `BR-CO-10..16`) | `validate_facturx_pdf` / `validate_facturx_xml` | `POST /v1/validate/facturx-pdf` / `/v1/validate/facturx-xml` |
| Generate EN 16931 Factur-X CII, Peppol BIS 3.0 UBL, or German XRechnung 3.0 XML | `generate_facturx_xml` | `POST /v1/generate/facturx-xml` |
| Live OpenPeppol Directory lookup (BE `0208`, FR `0225`, DE `9930`, EU-27) | `verify_peppol_participant` | `POST /v1/verify/peppol` |
| 1-call EU/FR Supplier KYB (Live INSEE + Live VIES Art. 138 + SEPA IBAN risk score) | `audit_eu_supplier_kyb` | `POST /v1/kyb/eu-supplier` |
| Generate or pre-flight validate ISO 20022 SEPA `pain.001` XML (`.03`/`.09`) | `generate_sepa_pain001` / `validate_sepa_pain001` | `POST /v1/generate/sepa-pain001` / `/v1/validate/sepa-pain001` |
| Generate EPC069-12 / GiroCode SEPA Payment QR SVG | `generate_epc_qr` | `POST /v1/generate/epc-qr` |
| Validate/generate BE OGM/VCS, DE Leitweg-ID (`BT-10`), ISO 11649 `RF`, CH `QRR` | `validate_payment_reference` | `POST /v1/validate/payment-ref` |
| Validate 31/31 European VAT check digits + live EU VIES Art. 138 proof | `validate_eu_vat` / `verify_eu_vies_live` | `POST /v1/validate/vat` / `/v1/verify/eu-vies` |
| Validate FR SIREN / SIRET + live INSEE SIRENE enrichment | `validate_siren` / `validate_siret` / `enrich_fr_company_live` | `POST /v1/validate/siren` / `/v1/enrich/fr-company` |
| Atomic CSV / batch validation (`5` free, up to `100` items/call with Polar Key) | `validate_batch` | `POST /v1/validate/batch` |
| Verify cryptographic SHA-256 / HMAC compliance receipt | `verify_compliance_receipt` | `POST /v1/receipts/verify` |

## Key 2026 European Regulatory Rules

1. **Belgium (Live since Jan 1, 2026)**: Mandatory structured B2B e-invoicing over Peppol (`0208:<10-digit KBO>` or `9925:be<10-digit VAT>`). Verify recipients live with `verify_peppol_participant` or `audit_einvoice_readiness_2026` before dispatch.
2. **France (Sept 1, 2026 reception for all; Sept 2026 GE/ETI & Sept 2027 PME/TPE emission)**: Validate EN 16931 `BR-CO-10/13/15/16` math, check INSEE `company_category` (`GE`/`ETI` vs `PME`/`TPE`), and embed `factur-x.xml` into existing PDFs via `embed_facturx_pdf`.
3. **Germany (Mandatory B2B e-invoicing reception live since Jan 1, 2025; emission phasing 2027/2028)**: Validate XRechnung 3.0 `BR-DE-1..21` and `BT-10` Leitweg-ID or convert incoming XRechnung XML to readable hybrid ZUGFeRD PDF/A-3 with embedded GiroCode EPC QR via `convert_einvoice_format`.
4. **Zero-Credit Quota Check**: Call `GET https://compliance.bltech.tech/v1/auth/whoami` to check remaining quota (consumes zero credits).

## Authentication & Limits

- **Free Tier-0 Sandbox**: Zero signup (`12 req/min`, `25` live/KYB/PDF calls per 24h, `5` items/batch, `5` SEPA transfers/file).
- **Production Keys**: Pass `Authorization: Bearer <POLAR_LICENSE_KEY>` (Indie `9 EUR/mo`, Prepaid 5k Pack `19 EUR` one-time, Starter `29 EUR/mo`, Scale `99 EUR/mo`) from https://compliance.bltech.tech/.

- **SEPA Direct Debit `pain.008` + Creditor ID (`ICS` / `Gläubiger-ID`)**: `POST /v1/generate/sepa-pain008` (`generate_sepa_pain008`) & `POST /v1/validate/sepa-pain008` (`validate_sepa_pain008`) — EPC016-08 Mod-97-10 validation, CORE/B2B, FRST/RCUR/OOFF/FNAL, cent-exact CtrlSum.
- **ISO 20022 Bank Statement Reconciliation (`camt.053` & `camt.054`)**: `POST /v1/parse/sepa-camt` (`parse_sepa_camt_to_json`) — stateless XML -> ERP JSON, OPBD/CLBD balance parity, auto-validated Belgian OGM / Swiss QRR / ISO 11649 RF refs.
