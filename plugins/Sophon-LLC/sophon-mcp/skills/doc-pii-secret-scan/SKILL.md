---
name: doc-pii-secret-scan
description: Scan Word (.docx), Excel (.xlsx), PowerPoint (.pptx), and PDF (.pdf) documents offline across both visible AND hidden/residual layers (<w:del>, <w:vanish>, veryHidden sheets, speaker notes, comments, docProps, PDF fake black-box overlays, /Info, XMP, annotations, and AcroForm fields) for Luhn-verified payment cards, U.S. SSNs, Mod 11-2 China Resident IDs, Mod-97 IBANs, private keys, cloud/AI API tokens, JWTs, emails, phones, and internal IPs/paths with guaranteed zero-echo masked previews.
---

# Layer-Aware OOXML & PDF PII, Secret & Credential Scanner (`doc-pii-secret-scan`)

Use this skill whenever an agent prepares to share, publish, commit, or RAG-ingest a `.docx`, `.xlsx`, `.pptx`, or `.pdf` file and must verify that **neither visible text nor hidden/residual document layers** contain unredacted PII or credentials.

## Why Layer-Aware Scanning Matters

Standard plain-text DLP scanners miss secrets trapped in Office and PDF residual layers:
- **Word (`.docx`)**: `<w:del>` tracked deletions, `<w:vanish>` hidden runs, `word/comments.xml`, and `docProps/*`
- **Excel (`.xlsx`)**: `xlSheetVeryHidden` and hidden tabs, embedded formula strings, legacy/threaded comments, and `docProps/*`
- **PowerPoint (`.pptx`)**: hidden slides (`show="0"`), speaker notes (`notesSlide*.xml`), comments, and `docProps/*`
- **PDF (`.pdf`)**: live text spans trapped **underneath a visual black redaction rectangle** (`pdf_under_redaction_overlay`), `/Info` + XMP metadata, unflattened `/Annots /Contents`, and `/AcroForm` `/V` fields

## Zero-Echo Security Guarantee

Every finding emits ONLY a **masked preview** (e.g. `4111-****-****-1111`, `***-**-6789`, `AKIA************MPLE`, `DE** **** **** 3000`). Two-pass global redaction scrubs all detected secrets in each text unit *before* slicing any context snippet, and hidden-layer context stays redacted by default (`include_hidden=false`).

## Rules (OASIS SARIF 2.1.0: `SOPHON-PII-001..008`)

| Rule ID | Severity | What It Catches |
| --- | --- | --- |
| `SOPHON-PII-001` | `high` (`error`) | PEM private key headers, AWS/GitHub/Anthropic/OpenAI/Stripe/Slack/Google API tokens, non-placeholder credentialed URIs |
| `SOPHON-PII-002` | `high` (`error`) | Luhn-verified Payment Card Numbers (Visa, Mastercard, Amex, Discover, JCB, UnionPay) |
| `SOPHON-PII-003` | `high` (`error`) | SSA-validated U.S. SSNs & GB 11643-1999 Mod 11-2 China 18-digit Resident IDs |
| `SOPHON-PII-004` | `high` (`error`) | ISO 13616 Mod-97 verified bank IBAN numbers |
| `SOPHON-PII-005` | `medium` (`warning`) | Signed JWT / Bearer tokens (validated JSON header) |
| `SOPHON-PII-006` | `medium` (`warning`) | Personal & corporate email addresses (excluding RFC 2606 placeholders) |
| `SOPHON-PII-007` | `medium` (`warning`) | Formatted international E.164, US, and context-prefixed CJK phone numbers |
| `SOPHON-PII-008` | `low` (`note`) | Internal RFC 1918 private IPv4 addresses & leaked local user home paths |

## How to Run

### Via MCP Tool (`sophon-mcp` v1.9.0+)
Call `scan_document_pii_and_secrets` with `file_path` (local stdio) or `document_base64` (remote stateless HTTP Worker):
- `include_hidden`: `false` (default — still scans & flags hidden layers with masked previews, while redacting surrounding hidden prose) or `true`
- `max_tokens`: `2000` (100..16000)

### Via Zero-Install CLI (Node.js or Python stdlib)
```bash
# Node.js CLI with OASIS SARIF 2.1.0 output
npx --yes --package=https://github.com/Sophon-LLC/sophon-mcp/archive/refs/tags/v1.14.3.tar.gz sophon-doc-pii-scan \
  ./board-pack.docx --fail-on high --sarif pii-audit.sarif

# Fail on ANY hidden-layer PII/secret leak (even medium/low)
npx --yes --package=https://github.com/Sophon-LLC/sophon-mcp/archive/refs/tags/v1.14.3.tar.gz sophon-doc-pii-scan \
  ./financial-model.xlsx --fail-on hidden

# Pure Python 3.9+ stdlib CLI
python3 -m sophon_pdf_audit.doc_pii ./redacted-contract.pdf --fail-on high
```
