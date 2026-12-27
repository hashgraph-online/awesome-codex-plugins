# Conversion grades and common failures

Read this after step 1 of the procedure. Grades come from `name.quality.json`, written by `scripts/paper_convert.py`.

| Grade | Meaning | What to do |
|---|---|---|
| `good` | No damage detected (a heuristic, not a guarantee) | Cite normally; spot-check key numbers |
| `tables-poor` | Tables flattened to loose numbers | Read table values from the PDF, never from the text |
| `math-poor` | Symbol-font or encoding damage | Treat every statistic and equation as unverified |
| `scan-poor` | Little or no text layer | OCR first (`liteparse`, `markitdown` with OCR, or a vision parser), then reconvert |

Repairs are listed in the sidecar `repairs` list (page, before, after, reason): symbol-font fixes
(`P 5 0.04` to `P = 0.04`) and ligatures. With `--abstract`, any abstract number missing from the converted text
is flagged; that is the quickest signal of damage.

Engines are tried in order: `pymupdf4llm`, then `pypdf`. With neither installed, run
`pdftotext -layout paper.pdf paper.txt` (form feeds separate pages) and convert the `.txt`.

## Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Right paper, wrong number | Damaged table or symbol font | Check the grade; read the PDF page |
| No hits for a paper you know is there | Scanned PDF with no text layer | `scan-poor`: OCR and reconvert |
| Hits are all reference lists | Old index or unconverted PDFs | `index --rebuild` |
| `built by an older version` | Index from an older script version | `index --rebuild` |
| Conceptual queries return nothing | Vocabulary mismatch | Run `embed`, use `--mode hybrid` |

## Hybrid details

Vectors are stored in the same SQLite file as float32 blobs and scanned brute-force. Rankings fuse with reciprocal
rank fusion, `score = sum 1/(60 + rank)`. `--mode auto` uses hybrid when vectors exist and says so when it falls
back to BM25; `--mode hybrid` fails loudly instead. Models with separate query and article encoders need a wrapper
around `embed_texts`. Store the model name with the index.
