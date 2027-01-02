---
name: vector-search
description: 'Choose and use a vector store for research retrieval and RAG: FAISS or Chroma locally, Qdrant or Pinecone hosted or at scale. Use when storing embeddings, running nearest-neighbour or hybrid search, filtering by metadata, or deciding between FAISS, Chroma, Qdrant and Pinecone for a corpus of papers or data. Covers the former chroma, faiss, pinecone and qdrant-vector-search skills. Not for building the whole paper-retrieval pipeline with citations (use paper-corpus-rag) or for producing the embeddings (use sentence-transformers).'
license: MIT
compatibility: Python 3.10+; faiss-cpu or chromadb run offline; Qdrant can run local or in Docker; Pinecone needs an account, API key and network. Pin packages per references/facts.yaml.
metadata:
  version: '1.0'
  category: knowledge-and-rag
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: vector database, FAISS, Chroma, Qdrant, Pinecone, embeddings, similarity search, RAG
---

# Vector Search

One decision table, four stores. Default to a local store; move to a hosted one only for a stated reason.

## When to use / when not
- You have embeddings (or will make them) and need top-k similarity search with or without metadata filters.
- Not for the end-to-end retrieval pipeline over papers (`paper-corpus-rag`) or for choosing an embedding model (`sentence-transformers`).

## Which store
| Situation | Store | Read |
|---|---|---|
| Pure similarity search, large arrays, no metadata, in-process | FAISS | `references/faiss.md` (+ `faiss/index_types.md`) |
| Prototype or small corpus with metadata filters, local persistence | Chroma | `references/chroma.md` (+ `chroma/integration.md`) |
| Production-style, hybrid search with filtering, self-hosted or cloud | Qdrant | `references/qdrant-vector-search.md` (+ `qdrant-vector-search/advanced-usage.md`, `rag-integration.md`, `troubleshooting.md`) |
| Managed serverless service, team already pays for it, namespaces | Pinecone | `references/pinecone.md` (+ `pinecone/deployment.md`) |

Default: Chroma for under a few hundred thousand chunks with metadata, FAISS for a plain vector matrix; recommend a hosted store only when the user asks for multi-user access or persistence you cannot provide.

## Intake

| Input | Why | If missing |
|---|---|---|
| Corpus size and embedding model with dimension | Decides the store and index type | Ask |
| Metadata filters or hybrid search needed | Not every store supports them | Ask |
| Data sensitivity and hosting | Hosted stores receive the vectors | Stop and ask; default to local |

## Rules
- MUST fix the embedding model, dimension and distance metric first and store them with the index; a query must use the same model.
- MUST NOT upload private, patient, or unpublished data to a hosted service without explicit consent.
- MUST check packages in `references/facts.yaml`: the `pinecone-client` package is deprecated on PyPI (verified 2026-12-22); the references' `pip install pinecone-client` lines may be outdated, so confirm the current package and API in the Pinecone docs before use.
- Do not write client APIs from memory; read the reference, then `python -c "import <pkg>; help(<pkg>)"`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed client version | the installed package | `python -c "import <pkg>; print(<pkg>.__version__)"` | - |
| pinecone client: status | https://pypi.org/pypi/pinecone-client/json | re-open the source; recorded value `deprecated; use package `pinecone`` (verified 2026-12-22) | `quant.pinecone_client.status` |

## Procedure
1. Ask: corpus size, embedding model and dimension, need for metadata filters or hybrid search, data sensitivity, hosting.
2. Pick the store; read its reference and `references/facts.yaml`.
3. Install pinned (`uv pip install <pkg>`); confirm import and version.
4. Build the index from a 100-item sample, with ids and metadata.
5. Run the gate; then index the full corpus.

## Verification gate
Query with 5 items that are in the index (use their own vectors): each must return itself at rank 1 (self-retrieval = 5/5). Then run 3 real queries and show top-3 results with id and score for the user to judge. Max 2 fix loops (dimension or metric mismatch, normalization), then report. Run the self-retrieval check with `python -c "print(sum(search(v)[0].id == i for i, v in sample) / 5)"` (your own `search`); the gate passes only at 5/5.

## Output contract
```
status per claim: verified | unverified | missing
store+version | embedding model/dim/metric | n indexed | persistence path or service | self-retrieval x/5 | sample queries with top-3
Not checked: recall against exact search, latency at full scale
```

## Stop and escalate
| Situation | Action |
|---|---|
| Hosted store requested for sensitive data | Stop; ask; offer local FAISS/Chroma. |
| Embedding dimension differs between index and query model | Stop; rebuild the index; do not pad or truncate. |
| Need exact recall guarantees on approximate index | Say ANN is approximate; offer an exact (flat) index for comparison. |

## Worked example
Input: "Index 50k abstracts and search by meaning with metadata filters."
1. Intake: 50k items, embedding model and dimension, filters on year, local hosting.
2. Pick the store from the table, build an index from a 100-item sample with ids and metadata.
3. Run the self-retrieval check (5/5), then 3 real queries, then index the full corpus.
Output: store and version, index parameters, self-retrieval 5/5, top-3 results with id and score.
Unverified case: "Which store is fastest?" Answer: not measured on this corpus; status `unverified`.

## Known traps
- Chroma and FAISS persist differently (folder vs serialized index file); loading with the wrong call returns an empty store, not an error (observed 2026-12-22).
- Cosine vs inner-product vs L2 give different rankings unless vectors are normalized (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| paper-corpus-rag | you need ingestion, retrieval and citation checking over papers |
| document-to-text | PDFs must be converted before chunking |
| sentence-transformers | you need to pick or run an embedding model |
