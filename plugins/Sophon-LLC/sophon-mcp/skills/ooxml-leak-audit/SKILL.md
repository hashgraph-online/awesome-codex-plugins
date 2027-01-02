---
name: ooxml-leak-audit
description: Read-only, zero-dependency offline auditor for DOCX, XLSX, and PPTX files before external sharing or RAG ingestion. Detects VBA/XLM/ActiveX macros, Word/Excel DDE & external web formulas, external relationship beacons, XML DTD/XXE, Zip-Slip & duplicate ZIP shadowing, unaccepted tracked deletions, vanished text, veryHidden sheets, comments, speaker notes, embedded objects, residual metadata/customXml, cached Excel formula errors, and invisible Unicode prompt injections.
license: MIT
compatibility: Node.js >=20 (zero external dependencies) or Python >=3.9 stdlib
metadata:
  author: Sophon LLC
  version: "1.14.5"
  homepage: "https://cueoffice.ai/docs/mcp"
  repository: "https://github.com/Sophon-LLC/sophon-mcp"
---

# OOXML (DOCX / XLSX / PPTX) Security & Outbound Leak Audit

Use this skill whenever the user wants to verify that a `.docx`, `.xlsx`, `.pptx`, `.docm`, `.xlsm`, or `.pptm` file is safe to share externally, commit to Git, or ingest into an AI agent / RAG pipeline.

## When to Invoke

- Before emailing or publishing Word contracts, Excel financial models, or PowerPoint board decks externally.
- Before feeding untrusted `.docx` / `.xlsx` / `.pptx` files into LLM prompts or RAG ingestion jobs.
- When checking CI pull requests for macros, DDE fields, external image/template beacons, tracked deletions (`<w:del>`), vanished text (`<w:vanish>`), `veryHidden` Excel sheets, internal comments, speaker notes, or hidden Unicode Tag/Bidi injections.

## How to Run (Read-Only, Zero Network Upload)

1. **Via Sophon MCP (preferred inside MCP-enabled agents)**:
   Call `audit_ooxml_locally` with `file_path` (stdio) or `ooxml_base64` (stdio/HTTP), plus optional `canary` string to verify deleted secrets are completely gone.
2. **Via CLI (Node.js >=20, zero dependencies)**:
   ```bash
   npx --yes --package=https://github.com/Sophon-LLC/sophon-mcp/archive/refs/tags/v1.14.5.tar.gz sophon-ooxml-audit --fail-on high --json path/to/file.docx
   ```
   Optional flags:
   - `--canary "SECRET-TOKEN"` — fail if the string appears anywhere in XML parts or properties
   - `--sarif ooxml-audit.sarif` — emit OASIS SARIF 2.1.0 for GitHub Code Scanning
   - `--fail-on high|medium|low|none` — exit code `1` when findings meet/exceed threshold (`2` on unreadable/invalid inputs)

## Severity Interpretation

- **`high`**: Canary found, macros/ActiveX/XLM, Word/Excel DDE or `WEBSERVICE`/`FILTERXML`/`RTD` formulas, non-hyperlink external beacons / remote templates / UNC targets, XML `<!DOCTYPE`/`<!ENTITY`, Zip-Slip or duplicate ZIP shadowing, unaccepted tracked deletions (`<w:del>`/`<w:delText>`), vanished text (`<w:vanish>`), `veryHidden` worksheets, or invisible Unicode Tag/Bidi prompt injections.
- **`medium`**: Encrypted package, comments, speaker notes, hidden sheets/slides, embedded objects (`embeddings/`), insert-only tracked changes, custom properties / `customXml` / org `app.xml` metadata, broken internal OPC relationships, cached Excel formula errors (`#REF!`, `#DIV/0!`, etc.), or uninspected ZIP entries.
- **`low`**: Core document properties (`docProps/core.xml` creator/title) or 1–2 zero-width characters.
- **`clean`**: No static security, active-content, hidden-content, or metadata issues detected.

Never claim that static auditing replaces opening encrypted files or scanning rasterized image text (OCR).
