---
name: document-to-text
description: Convert PDFs, Word, PowerPoint, Excel, HTML and scans into text or Markdown for reading, RAG and extraction. Use when you need per-token bounding boxes, layout-preserved text or OCR (LiteParse, `lit parse`) or clean structure-preserving Markdown with provenance for a literature folder (MarkItDown, `markitdown`, markitdown-mcp). Covers the former liteparse and markitdown skills. Not for building a vector index (use paper-corpus-rag) or for editing, merging or filling PDFs (no skill here covers that).
license: MIT
compatibility: Python 3.10+ and uv. Pinned versions live in the per-tool references; local conversion runs offline, OCR, cloud, URL and YouTube paths use the network.
metadata:
  version: '1.0'
  category: literature-review
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: PDF parsing, OCR, Markdown conversion, bounding boxes, RAG ingestion, LiteParse, MarkItDown
---

# Document to Text

Router for two document converters. Pick one tool from the table, read its reference, run it, then check the output with the gate.

## When to use / when not
- Converting papers, reports, slides or spreadsheets to text or Markdown before extraction, summarising or indexing.
- Need coordinates (bounding boxes) or page images for a multimodal step: LiteParse.
- Need a folder of literature as Markdown with a provenance manifest: MarkItDown.
- Not for embeddings or retrieval (`paper-corpus-rag`) and not for PDF editing: no skill in this library covers it, so use a PDF library such as `pypdf`.

## Which tool
| Need | Tool | Read |
|---|---|---|
| Bounding boxes, per-token positions, page PNGs, local-only OCR, layout-preserved JSON | LiteParse (`lit parse`) | `references/liteparse.md` |
| Markdown for LLM/RAG, Office/EPUB/ZIP/HTML/CSV inputs, batch literature conversion, streams, markitdown-ocr, markitdown-mcp | MarkItDown (`markitdown`) | `references/markitdown.md` |
| Unsure which parser | decision guide | `references/liteparse/choosing_a_parser.md` |
| Both Markdown and coordinates | run each tool separately and keep both files | both references |

## Intake

| Input | Why | If missing |
|---|---|---|
| Files or folder to convert | Chooses tool and output paths | Ask |
| Need for coordinates, Markdown or both | Decides LiteParse vs MarkItDown | Ask; default to MarkItDown for reading and RAG |
| Scanned pages or non-English OCR expected? | OCR text is unverified and may need a network path | Ask; default to local-only |
| May content leave the machine (cloud OCR, URL, YouTube)? | Papers or participant data may be confidential | Stop and ask; default to local |

## Rules
- MUST pick one tool per file type and state why in one sentence.
- MUST keep the source file untouched; write output under a different name.
- NEVER call OCR text correct; it is `unverified` until you compare 3 passages with the page image.
- Do not state package versions or install pins from memory; use the pins in the references and confirm with `uv pip index versions <pkg>`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed converter version | the CLI itself | `lit --version`; `markitdown --version` | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. List inputs: `ls -la <path>`; note extensions.
2. Choose the tool with the table; read its reference fully.
3. Install per the reference (`uv pip install ...`); confirm with `lit --help` or `markitdown --version`.
4. Convert ONE file first. LiteParse: `lit parse FILE --format json -o OUT.json`. MarkItDown: `markitdown FILE -o OUT.md`.
5. Run the gate on that output. Only then batch with `scripts/liteparse/batch_parse_dir.py` or `scripts/markitdown/batch_convert.py` (read the script's `--help` first).
6. Write the output contract. Done when every input has an output or a listed failure.

## Verification gate
For every output run `test -s OUT` (non-empty); open the first 40 lines of three outputs and confirm title and body text appear, not binary or garbage. Max 2 fix-and-rerun loops (for example `--no-ocr` or the OCR flags in the reference), then report what still fails.

## Output contract
```
file | tool | output path | status (verified|unverified|failed) | note
```
Then `Not checked:` (tables, equations, figures, non-English OCR) and the tool versions used (from `--version`).

## Stop and escalate
| Situation | Action |
|---|---|
| Password-protected or DRM file | Stop; ask for an unlocked copy. |
| Scanned file with garbled OCR | Mark `unverified`, list pages, ask before any cloud OCR (it sends content off-machine). |
| Tables or equations are the point of the task | Say the converter flattens them; ask for the source or another route. |
| Confidential or patient data and a URL/cloud/LLM option is suggested | Stay local; need explicit consent. |

## Worked example
Input: "Convert my 40 PDFs in ./papers to Markdown for RAG." Choose MarkItDown, convert one with `markitdown papers/a.pdf -o out/a.md`, pass the gate, batch with `scripts/markitdown/batch_convert.py`, report the table.
Unverified case: a scanned 1970s PDF returns garbled text. Status `unverified`, list pages, ask before using cloud OCR.

## Known traps
- LiteParse emits text or JSON, not Markdown; MarkItDown emits Markdown, not bounding boxes (per the two references, 2026-12-22).
- MarkItDown needs per-format extras (for example `markitdown[pdf,docx]`); a missing extra fails only for that file type.

## Related skills
| Skill | Switch when |
|---|---|
| paper-corpus-rag | the text is ready and you need retrieval over it |
