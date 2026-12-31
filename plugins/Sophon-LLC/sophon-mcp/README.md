# Sophon MCP (`sophon-mcp`)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-sophon-llc-sophon-mcp-d1662171/badge.svg)](https://www.tensorblock.co/mcp/servers/github-sophon-llc-sophon-mcp-d1662171)


Zero-dependency, MIT-licensed **Model Context Protocol (MCP)** server supporting **stdio**, **MCPB desktop bundle (`.mcpb`)**, and **Streamable HTTP** transports — published on the **[Official MCP Registry (`io.github.Sophon-LLC/sophon-mcp`)](https://registry.modelcontextprotocol.io/v0/servers?search=sophon-mcp)**.

Built by [Sophon LLC](https://sophoninc.com/) ([Cue Office](https://cueoffice.ai/) · [Cue by Sophon](https://heycue.io/) — featured by [Google DeepMind Gemmaverse](https://deepmind.google/models/gemma/gemmaverse/cue-ai/)) so developers and AI assistants (Google Antigravity, Claude Code / Desktop, ChatGPT Apps, Cursor, Codex, and MCP clients) can run **17 read-only, zero-persistence Office (`.docx`/`.xlsx`/`.pptx`) & PDF security, sanitization, and verification tools** plus an interactive **`<140 KiB` SEP-1865 MCP App Workbench**: Copy-Only OOXML Safe Sanitizer, Contract Redline & Comment Auditor, Safe LLM/RAG Pre-Flight Firewall, Layer-Aware Prompt-Injection & PII/Secret Scanners, Cross-Document Excel-to-Deck KPI Reconciler, 14-Rule Excel Formula-Graph Gate, Lineage Tracer, L3 Semantic Diff, Progressive `L0–L2` Context, PDF Fake-Redaction Audit, and 9/9 OASIS SARIF 2.1.0 CI gates — **100% offline locally (`stdio`/CLI) or stateless over HTTPS (`https://mcp.cueoffice.ai/mcp?toolset=core`)**.

## Tools (17 Strictly Read-Only Tools + 4 Resources incl. SEP-1865 & ChatGPT Apps SDK MCP App + 12 Prompts · MCP `2025-06-18`)

All tools declare explicit MCP safety annotations (`readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`). Protocol negotiation supports both `2025-06-18` and `2025-03-26`.

| Tool | Description |
| :--- | :--- |
| `audit_pdf_bytes_locally` | Single-pass `O(N)` in-memory PDF auditor inspecting raw bytes and single-stage `/FlateDecode` streams (via built-in `node:zlib`) with **ISO 32000-1 §9.10.3 `/ToUnicode` CMap**, PDF 1.5+ `/ObjStm` object-stream, and `/Encoding` (`/WinAnsiEncoding`, `/MacRomanEncoding`, `/PDFDocEncoding`, `/Differences`) decoding across real Chrome/Word/LibreOffice/CJK subsetted fonts — checking geometric text-under-dark-box redaction overlays, residual `/Info` & XMP metadata, unflattened `/Annots` `/Contents`, incremental `%%EOF` save history, unflattened `/AcroForm` fields, `/Encrypt` flags, optional content layers, and leaked canary strings (zero network uploads). |
| `audit_ooxml_locally` | Zero-dependency offline OOXML (`.docx`, `.xlsx`, `.pptx`) security & outbound leak auditor using built-in `node:zlib`. Detects VBA/XLM/ActiveX macros, Word/Excel DDE (including split-run & CDATA fields) & `WEBSERVICE`/`FILTERXML`/`RTD` formulas, external relationship beacons/remote templates/UNC targets, XML `<!DOCTYPE`/`<!ENTITY` XXE, Zip-Slip & duplicate ZIP shadowing, unaccepted tracked deletions (`<w:del>`/`<w:delText>`), vanished text (`<w:vanish>`), `veryHidden`/hidden sheets, hidden slides, speaker notes, comments, embedded files, residual metadata/`customXml`, dangling internal rels, cached Excel formula errors, and embedded invisible Unicode prompt injections. |
| `inspect_ooxml_context` | Zero-dependency **Progressive OOXML Context Protocol (`L0` Manifest / `L1` Structural Outline & Sheet Schema / `L2` Targeted Anchor Slice)** for reading `.docx`, `.xlsx`, and `.pptx` files inside tight agent token budgets (`max_tokens`, `etag_sha256`, `sec:N`, `tbl:N`, `sheet:Name!A1:F30`, `slide:1-3`). Wraps every extract in an untrusted-content security envelope (`content_trust: "untrusted_document_data"`), fails closed on Zip-Slip/duplicate ZIP shadowing, strips invisible Unicode Tag/Bidi injections by default, strictly enforces `include_hidden: false` on hidden sheets/slides/speaker notes, and returns an inline `security_summary`. |
| `diff_ooxml_documents` | Zero-dependency **`L3` Structural & Semantic OOXML Diff Engine** comparing two revisions of a `.docx`, `.xlsx`, or `.pptx` offline without RSID/XML formatting noise: DOCX paragraph LCS + table + comment diffs, XLSX sheet/cell/formula changes + explicit **`formula_hardcoded_override`** & formula-error regression detection, PPTX slide/visibility/notes diffs, plus inline `security_delta` (`risk_escalated`, `new_risks`) with untrusted-data fencing and strict `max_tokens` capping. |
| `verify_ooxml_quality` | Zero-dependency **Deterministic OOXML Quality & Financial-Model Formula-Graph Gate** (`SOPHON-VERIFY-001`–`014`) offline across `.xlsx` (shared-formula expansion, iterative DFS circular reference cycle detection, missing `<v>` formula caches & `fullCalcOnLoad` check, dangling worksheet links, vertical/horizontal R1C1 hardcoded-plug overrides, broken `<definedNames>` & external workbook links, cached errors, volatile functions), `.docx` (unresolved template placeholders, broken internal bookmark & `REF`/`PAGEREF` field links, duplicate quoted defined terms, heading skips, ragged/empty tables), and `.pptx` (placeholders, missing titles, empty slides, slide word/bullet density overflow, WCAG image alt-text, `<10pt` micro-text, brand font proliferation & broken slide-jump links). |
| `trace_ooxml_lineage` | Zero-dependency **Deterministic OOXML Lineage & Impact Tracer** (`sophon-ooxml-trace` Node + Python stdlib): traces multi-hop Excel formula precedents, downstream impact blast radius & `<definedName>` bindings (cross-sheet dependency graph, top input drivers & KPI outputs), Word quoted defined-term usage & `REF`/`PAGEREF`/hyperlink cross-references, and PowerPoint slide-jump graph, font families & WCAG accessibility hygiene with strict hidden-content fencing and `max_tokens` budgeting. |
| `reconcile_ooxml_numbers` | Zero-dependency **Cross-Document OOXML Numeric, Chart & KPI Reconciler** (`sophon-ooxml-reconcile` Node + Python stdlib, `SOPHON-RECONCILE-001`–`003`): deterministically verifies every currency figure, percentage, basis point, table cell, and embedded `<c:chart>` series in a PowerPoint deck or Word memo against a source-of-truth Excel model (resolving `xl/styles.xml` `%`/currency formats, `($M)`/`($K)`/`($B)` header scales, and period-conflict-aware label matching) with strict hidden-content fencing and SARIF 2.1.0 output. |
| `scan_document_pii_and_secrets` | Zero-dependency **Layer-Aware OOXML & PDF PII, Secret & Credential Scanner** (`sophon-doc-pii-scan` Node + Python stdlib, `SOPHON-PII-001`–`008`) across `.docx`, `.xlsx`, `.pptx`, and `.pdf`: scans both visible content AND hidden/residual layers (`<w:del>` tracked deletions, `<w:vanish>`, `veryHidden`/hidden sheets, hidden slides, speaker notes, comments, OOXML/PDF metadata, annotations, form fields, and text trapped under PDF dark redaction overlays) with mathematical validation (Luhn cards, ISO 13616 Mod-97 IBAN, SSA SSN, GB 11643-1999 China Resident ID, decoded JWT headers, PEM/API keys & credentialed URIs), **Zero-Echo Masked Output**, strict `include_hidden: false` context fencing, and OASIS SARIF 2.1.0 output. |
| `prepare_document_for_llm` | Zero-dependency **Safe LLM Document Ingestion & Unified Pre-Flight Firewall** (`sophon-doc-prepare` Node + Python stdlib, `SOPHON-GATE-001` + `SOPHON-INJ-001`–`006` + `SOPHON-PII-001`–`008`) across `.docx`, `.xlsx`, `.pptx`, and `.pdf`: runs security audit + prompt-injection firewall + layer-aware PII/secret scanner in one strictly read-only call, drops all hidden & visually concealed layers (including `<w:del>`, `<w:vanish>`, `veryHidden` sheets, hidden slides/charts, formulas, metadata, PDF `3 Tr` & cross-stream fake black-box overlays), strips invisible Unicode, simultaneously neutralizes visible injections & inline-masks PII/secrets (Zero-Echo + Zero-Reinjection), defangs fence escapes/beacons/headers, enforces policy verdicts (`rag_ingest`, `strict_zero_trust`, `external_share_gate`), and emits token-budgeted anchor-cited `safe_chunks[]` + fenced `safe_markdown` and `redaction_ledger`. |
| `audit_document_revisions_and_comments` | Zero-dependency **Deterministic Document Redline, Track-Changes & Review-Comment Audit Engine** (`sophon-doc-redline` Node + Python stdlib, `SOPHON-REDLINE-001`–`006`) across `.docx`, `.xlsx`, `.pptx`, and `.pdf`: extracts unaccepted Word tracked changes (`<w:ins>`, `<w:del>`, `<w:moveFrom>`, `<w:moveTo>`, formatting changes), DOCX comments + `commentsExtended.xml` resolution + `<w:commentRangeStart/End>` anchored quotes, Excel legacy & M365 threaded comments + shared-workbook revision logs, PowerPoint legacy & modern comments, and PDF review `/Annots` + incremental `%%EOF` saves; detects material commercial currency/percentage/duration/workbook numeric redline shifts (`SOPHON-REDLINE-003`), EN/ZH legal obligation polarity flips (`SOPHON-REDLINE-004`, e.g. `shall` ↔ `shall not`, `exclusive` ↔ `non-exclusive`, `应当` ↔ `不得`), multi-author/anonymous sign-off trails (`SOPHON-REDLINE-005`), and PII/secret or prompt-injection payloads inside redlines/comments (`SOPHON-REDLINE-006`) with **Zero-Echo + Zero-Reinjection** defanged output, objective review-hygiene verdicts (`NO_REVIEW_ARTIFACTS_DETECTED` / `REVIEW_REQUIRED` / `REVIEW_BLOCKERS_DETECTED`, static technical check only — manual review always required), and zero-mutation `accept_all` vs `reject_all` changed-paragraph previews. |
| `sanitize_ooxml_for_sharing` | Zero-dependency **Copy-Only Deterministic OOXML Safe Sanitizer & Outbound Remediator** (`sophon-ooxml-sanitize` Node + Python stdlib, pure in-memory transform in MCP — never writes to disk): resolves Word tracked changes (`accept_all` / `reject_all` / `keep`), strips `<w:vanish>`/`<w:webHidden>` runs, comments & anchors, Excel `veryHidden`/`hidden` sheets (with `localSheetId` remapping, `activeTab` clamping, `calcChain.xml` pruning & Never-Stale `<calcPr fullCalcOnLoad="1"/>`), PowerPoint hidden slides & speaker notes, VBA/ActiveX macros (downgrading macro Content-Types), Word DDE/INCLUDETEXT fields & Excel DDE/`WEBSERVICE`/`FILTERXML`/`RTD` formulas, external relationship beacons, PII metadata, embeddings, DTD/XXE, and invisible Unicode/numeric-entity stealth; runs a universal OPC consistency pass (pruning orphaned `.rels` and `[Content_Types].xml` overrides), supports `if_match_sha256` optimistic concurrency locks, and returns closed-loop `before_vs_after` verification proof (plus optional `sanitized_base64` when `include_base64: true`). |
| `scan_document_prompt_injection` | Zero-dependency **Layer-Aware OOXML & PDF Prompt-Injection & Steganographic Concealment Firewall** (`sophon-doc-injection-scan` Node + Python stdlib, `SOPHON-INJ-001`–`006`) across `.docx`, `.xlsx`, `.pptx`, and `.pdf`: catches multilingual instruction overrides & system-role hijacks, agent tool/shell/secret exfiltration & Markdown beacons, visually concealed text (`3 Tr` invisible PDF text on digital PDFs with benign OCR exemption, white-on-white & matching-background text, `<=2pt` micro-font, PPTX off-slide shapes/tables, opaque overlays), invisible Unicode Tag (`U+E0000..U+E007F`), Variation Selector & Bidi Trojan Source payloads, chat-template/XML trust-boundary spoofing, and ATS/LLM-judge bias hijacks across visible + hidden layers (`<w:del>`, `<w:vanish>`, `veryHidden` sheets, hidden slides, notes, comments, OOXML/PDF metadata, XMP, `/Annots`, `/URI`, `/AcroForm`), with guaranteed **Zero-Reinjection Defanged Output (`defanged_output: true`)**, strict `include_hidden: false` fencing, and OASIS SARIF 2.1.0 output. |
| `scan_invisible_unicode` | Offline scanner for zero-width formatters (`U+200B..U+200F`, `U+FEFF`), Bidi Trojan Source overrides (`U+202A..U+202E`, `U+2066..U+2069`), and hidden Unicode Tag payloads (`U+E0000..U+E007F`) with automatic ASCII Tag decoding and optional `cleaned_text` output. |
| `search_voice_agent_benchmarks` | Search and filter all 17 source-audited voice-agent, ASR, diarization, full-duplex, and spoken tool-use benchmarks ([Zenodo DOI `10.5281/zenodo.25570051`](https://doi.org/10.5281/zenodo.25570051)). |
| `get_voice_benchmark_by_id` | Retrieve the full 9-axis rubric, license, and audit record for one voice-agent benchmark. |
| `list_pdf_ooxml_fixtures` | Filter the 25 deterministic open-source PDF redaction & OOXML (`DOCX`/`XLSX`/`PPTX`) fidelity benchmark fixtures. |
| `open_cue_office_inspector` | Zero-argument entrypoint that opens the interactive **Cue Office Inspector** SEP-1865 + OpenAI Apps SDK MCP App workbench (`ui://cue-office/inspector.html`, MIME `text/html;profile=mcp-app`, `<140 KiB` zero-dep bundle) in Antigravity's side pane (`aux_pane`), left sidebar (`global`), Claude, and ChatGPT — featuring 11 1-click live demos (including Copy-Only Safe OOXML Sanitizer with 1-click clean download, Contract Redline & Comments Audit, Safe LLM Document Prep & Gate, Prompt-Injection & Steganographic Concealment Firewall, and Layer-Aware PII & Secret Leak Audit), client-side **9/9 OASIS SARIF 2.1.0** download/copy export (4-surface Browser RAM + SEP-1865 UI + Node CLI + Python CLI parity), local `.docx`/`.xlsx`/`.pptx`/`.pdf` dropzone + dual-file L3 Diff & Cross-Doc Reconcile pickers, L0-L2 anchor drill-down, and live invisible Unicode scanning with zero external network calls. |

- **MCP Resources (`resources/list`, `resources/read`)**: `sophon://catalog/voice-agent-benchmarks`, `sophon://catalog/pdf-ooxml-fixtures`, `sophon://guides/outbound-document-audit`, and **`ui://cue-office/inspector.html`** (self-contained `<140 KiB` zero-external-request SEP-1865 MCP App UI with client-side 9/9 OASIS SARIF 2.1.0 export).
- **MCP Prompts (`prompts/list`, `prompts/get`)**: `audit-outbound-office-file`, `read-office-document-safely`, `diff-office-revisions-safely`, `verify-office-deliverable-before-delivery`, `trace-office-impact-and-lineage`, `reconcile-deck-or-memo-against-model`, `scan-document-for-pii-and-secrets`, `scan-document-for-prompt-injection`, `prepare-document-safely-for-llm`, `audit-contract-redlines-and-comments`, `sanitize-office-document-for-sharing`, `compare-voice-agent-benchmarks`.

## Quick Start

### 1. Local `stdio` Mode (Claude Desktop, Claude Code, Cursor, Codex)

```bash
git clone https://github.com/Sophon-LLC/sophon-mcp.git
cd sophon-mcp
npm test
node src/index.mjs
```

Example MCP client config (tag-pinned `v1.14.5` tarball via `npx`, zero clone required — add `--toolset core` to cut `tools/list` schema tokens by >45%):

```json
{
  "mcpServers": {
    "sophon-mcp": {
      "command": "npx",
      "args": [
        "-y",
        "https://github.com/Sophon-LLC/sophon-mcp/archive/refs/tags/v1.14.5.tar.gz",
        "--toolset",
        "core"
      ],
      "env": {
        "SOPHON_MCP_ALLOWED_ROOTS": "/path/to/your/workspace"
      }
    }
  }
}
```

### 2. Hosted Stateless Streamable HTTP Endpoint & Self-Hosted Mode (ChatGPT Apps / Claude Connectors / Antigravity)

- **Hosted Production Endpoint (Sophon LLC, Cloudflare Workers, zero persistence):** `https://mcp.cueoffice.ai/mcp?toolset=core` *(recommended default: 8 flagship Office security/sanitization tools, >55% lower schema token overhead)* or `https://mcp.cueoffice.ai/mcp` (full 17 tools) / `?toolset=security` (7 security/remediation tools). Edge limits: `30 req/60s` RPC, `10 req/60s` heavy docs, `5 MiB` remote ceiling — run locally via stdio/CLI for unlimited offline volume.
- **SEP-1649 Server Card:** `https://mcp.cueoffice.ai/.well-known/mcp/server-card.json`
- **Antigravity Native Plugin (with SEP-1865 MCP App UI):** https://github.com/Sophon-LLC/cue-office-antigravity

Or run locally in Streamable HTTP mode:

```bash
node src/index.mjs --http --port 3333 [--toolset full|core|security]
# Health check: GET http://127.0.0.1:3333/health
# MCP endpoint: POST http://127.0.0.1:3333/mcp
```

> Security note: Over HTTP transport, `file_path` is strictly disabled across all audit/context/diff tools; pass `pdf_base64`, `ooxml_base64` (capped at 5 MiB), `before_base64`/`after_base64` (capped at 3 MiB each), or `text` (capped at 2 MiB) for stateless, sandboxed in-memory inspection. The local `--http` daemon validates `Host` and `Origin` against loopback (or `SOPHON_MCP_ALLOWED_ORIGINS`) for DNS-rebinding protection. In stdio mode, local `file_path` reads canonicalize symlinks via `fs.realpathSync`, enforce format extensions, block sensitive credential paths (`~/.ssh`, `~/.aws`, `.env*`, `*.pem`/`*.key`, etc.), and optionally confine access to `SOPHON_MCP_ALLOWED_ROOTS`.

## Related Open-Source Resources & Interactive Tools

- **Security Architecture & Real-World Benchmark Evidence**: https://cueoffice.ai/docs/security (Markdown: https://cueoffice.ai/docs/security.md)
- **15-Locale Zero-Upload Browser Tools Hub**: https://cueoffice.ai/tools ([PDF Redaction Checker](https://cueoffice.ai/tools/pdf-redaction-checker) · [OOXML Security Checker](https://cueoffice.ai/tools/ooxml-security-checker))
- **Multi-Harness MIT Agent Skills & Plugin Marketplace (16 Skills)**: https://github.com/Sophon-LLC/agent-plugins (`claude plugin marketplace add Sophon-LLC/agent-plugins` · Claude Code, Codex, Cursor, Antigravity, Gemini CLI, Windsurf, Copilot, OpenCode, OpenClaw)
- **Cue Office Agent & Developer Docs (CLI / MCP / Skills / Security)**: https://cueoffice.ai/docs ([MCP](https://cueoffice.ai/docs/mcp) · [CLI](https://cueoffice.ai/docs/cli) · [Skills](https://cueoffice.ai/docs/skills) · [Security](https://cueoffice.ai/docs/security))
- **Official Documentation (Read the Docs)**: https://sophon-mcp.readthedocs.io/en/latest/ · **Official MCP Registry**: https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Sophon-LLC%2Fsophon-mcp/versions/latest
- **Zero-Upload Browser PDF Redaction Checker (Live, 15 locales)**: https://cueoffice.ai/tools/pdf-redaction-checker ([GitHub Pages Mirror](https://sophon-llc.github.io/office-pdf-local-fidelity-benchmark/) · [Hugging Face Space](https://huggingface.co/spaces/Sophon-LLC/pdf-redaction-leak-checker) · [Read the Docs](https://office-pdf-local-fidelity-benchmark.readthedocs.io/en/latest/))
- **Zero-Upload Browser OOXML Security Checker (Live, 15 locales)**: https://cueoffice.ai/tools/ooxml-security-checker ([GitHub Pages Mirror](https://sophon-llc.github.io/office-pdf-local-fidelity-benchmark/ooxml-checker.html))
- **17 Open Voice-Agent Benchmarks Explorer**: https://sophon-llc.github.io/voice-agent-benchmark-landscape/ ([Hugging Face Space](https://huggingface.co/spaces/Sophon-LLC/voice-agent-benchmark-explorer) · [Zenodo DOI](https://doi.org/10.5281/zenodo.25570051))
- **Sophon LLC Product Verification Hub**: https://sophon-llc.github.io/ · [Cue by Sophon](https://heycue.io/) (featured in [Google DeepMind Gemmaverse](https://deepmind.google/models/gemma/gemmaverse/cue-ai/)) · [Cue Office](https://cueoffice.ai/) · [PDF AI](https://sophoninc.com/pdf-ai)

## License

MIT — see [LICENSE](LICENSE). Bundled benchmark catalogs follow their MIT / CC0-1.0 upstream datasets.

## Ecosystem Integrations (GitHub Action, pre-commit, RAG & Remediation)

Beyond MCP clients and Agent Skills, the zero-dependency offline engines ship as standalone CLIs (`sophon-pdf-audit`, `sophon-ooxml-audit`, `sophon-ooxml-context`, `sophon-ooxml-diff`, `sophon-ooxml-verify`, `sophon-ooxml-trace`, `sophon-ooxml-reconcile`, `sophon-doc-pii-scan`, `sophon-doc-injection-scan`, `sophon-doc-prepare`, `sophon-doc-redline`, and copy-only `sophon-ooxml-sanitize`), a composite multi-mode **GitHub Action** (`action.yml` with `mode: pdf | ooxml | verify | reconcile | diff | pii | injection | prepare | redline`), and **`pre-commit` hooks** (`.pre-commit-hooks.yaml`):

- **GitHub Actions PR Gate + SARIF 2.1.0 Code Scanning** ([workflow example](examples/integrations/github-actions-pdf-gate.yml)) — pin to a release tag (e.g., `@v1.14.5`) or 40-char commit SHA in production:
  ```yaml
  - uses: Sophon-LLC/sophon-mcp@v1.14.5
    with:
      mode: 'redline' # or 'pdf' (default) / 'ooxml' / 'verify' / 'reconcile' / 'diff' / 'pii' / 'injection' / 'prepare'
      policy: 'signoff_gate'
      paths: |
        docs/
        models/
      fail-on: 'block'
      allow-empty: 'false' # recommended for strict CI security gates
      sarif-file: 'sophon-doc-redline.sarif'
  ```
- **`pre-commit` Hooks** ([config example](examples/integrations/pre-commit-config.yaml)):
  ```yaml
  - repo: https://github.com/Sophon-LLC/sophon-mcp
    rev: v1.14.5
    hooks:
      - id: sophon-pdf-redaction-audit
      - id: sophon-ooxml-leak-audit
      - id: sophon-ooxml-quality-gate
      - id: sophon-doc-pii-secret-scan
      - id: sophon-doc-prompt-injection-scan
      - id: sophon-doc-safe-prepare
      - id: sophon-doc-redline-gate
  ```
- **RAG Pre-Ingestion Gate** ([Docling / RAGFlow / Dify / Open WebUI / LlamaIndex guide](examples/integrations/rag-pre-ingestion-gate.md))
- **Detect → Remediate → Re-Verify Loop** ([`qpdf` + `mat2` + `Dangerzone` + `Stirling-PDF` guide](examples/integrations/remediation-loop-qpdf-mat2.md))
- **Self-Hosted `n8n` Workflow** ([importable workflow JSON](examples/integrations/n8n-pdf-redaction-gate-workflow.json) — built-in nodes only, HTTP 200/422 pass/block gate)
- **Open WebUI Native Tool** ([paste-ready Python Tool](examples/integrations/open-webui-pdf-redaction-audit-tool.py) — pure Python stdlib, zero external dependencies)

## Optional README Badge (For Repos Running This CI Gate)

Projects that run the free MIT `Sophon-LLC/sophon-mcp` PDF redaction audit in GitHub Actions can optionally display a badge in their README:

```markdown
[![PDF Redaction Audited](https://img.shields.io/badge/PDF%20Redaction-Audited%20Offline-0f766e)](https://github.com/Sophon-LLC/sophon-mcp)
```

## Package Distribution & OIDC Trusted Publishing

- **Official MCP Registry**: `io.github.Sophon-LLC/sophon-mcp` (`publish-mcp.yml`, GitHub OIDC + Sigstore)
- **npm (`@sophon-llc/sophon-mcp`)**: `.github/workflows/publish-npm.yml` (scoped npm OIDC Trusted Publishing with `--provenance`; **never** install unscoped `sophon-mcp`)
- **PyPI (`sophon-pdf-audit`)**: `python/` zero-dependency Python stdlib package & `.github/workflows/publish-pypi.yml` (PyPI OIDC Trusted Publishing)
- **Cloudflare Workers (Remote Stateless Streamable HTTP MCP)**: `examples/remote-mcp-worker/` (`POST /mcp`, `GET /health`, `GET /.well-known/mcp.json`, no application-level document storage, `file_path` disabled over HTTP; remote processing is subject to Cloudflare edge observability logging of RPC method/tool names only)
- **Sophon Ecosystem (Desktop Companion)**: [Cue Office](https://cueoffice.ai/) (unified desktop Docs/Sheets/Slides/PDF suite) · [Cue by Sophon](https://heycue.io/) (desktop voice & screen-context AI workspace featured in [Google DeepMind's Gemmaverse May 2026 case study](https://deepmind.google/models/gemma/gemmaverse/cue-ai/), 7 months before OpenAI Skydive launched in Dec 2026 · [Cue vs OpenAI Skydive](https://heycue.io/vs-openai-skydive))
