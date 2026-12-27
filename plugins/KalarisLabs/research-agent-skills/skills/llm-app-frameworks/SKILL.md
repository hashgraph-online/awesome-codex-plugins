---
name: llm-app-frameworks
description: 'Build LLM pipelines, RAG apps and agents when a research tool needs a framework: LangChain, LlamaIndex or CrewAI. Use when wiring document Q&A, retrieval chains, tool-calling agents or multi-agent crews, or choosing between LangChain, LlamaIndex and CrewAI. Covers the former langchain, llamaindex and crewai-multi-agent skills. Not for a ready-made research retrieval pipeline with citation checks (use paper-corpus-rag), for structured extraction only (use structured-llm-output), or for tracing (use llm-observability).'
license: MIT
compatibility: Python 3.10+; each framework needs a model API key or local model; pin versions per references/facts.yaml; network for hosted models.
metadata:
  version: '1.0'
  category: llm-applications
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: LangChain, LlamaIndex, CrewAI, RAG, agents, LLM applications
---

# LLM App Frameworks

Use a framework only if plain API calls plus a few functions are not enough. Frameworks change fast; always read the installed version's help.

## When to use / when not
- The user explicitly wants LangChain, LlamaIndex or CrewAI, or the task needs their loaders, indexes or agent orchestration.
- Not for the research-specific retrieval pipeline (`paper-corpus-rag`), extraction-only tasks (`structured-llm-output`), or serving (`llm-serving`).

## Which framework
| Situation | Framework | Read |
|---|---|---|
| General chains, tool-calling agents, many provider integrations | LangChain | `references/langchain.md` (+ `langchain/agents.md`, `rag.md`, `integration.md`) |
| Document ingestion, indexing, query engines over your own files | LlamaIndex | `references/llamaindex.md` (+ `llamaindex/query_engines.md`, `data_connectors.md`, `advanced-rag-patterns.md`, `agents.md`) |
| Teams of role-based agents, sequential or hierarchical processes, flows | CrewAI | `references/crewai-multi-agent.md` (+ `crewai-multi-agent/flows.md`, `tools.md`, `troubleshooting.md`) |

Default for RAG over local documents: LlamaIndex. Default for a tool-using agent: LangChain.

## Intake

| Input | Why | If missing |
|---|---|---|
| Task and data | Decides RAG, agent or pipeline | Ask |
| Model provider and cost limit | API calls cost money | Stop and ask; default to a local model |
| Tools the agent may use | Limits side effects | Ask; default to read-only tools |
| Hosting | Data leaves the machine | Ask |

## Rules
- MUST check installed versions against `references/facts.yaml` (verified 2026-12-22 from PyPI) because the references' code may predate current major versions; read `python -c "import <pkg>; help(<pkg>)"` or the package's docs before writing calls.
- MUST NOT send private documents to a hosted model without consent; MUST NOT put API keys in code or notebooks.
- MUST bound agent loops (max iterations, max tokens) and log tool calls; do not run agents with shell or file-write tools on the user's machine without confirmation.
- Do not state benchmark claims ("N× faster", "500+ integrations") from the references as facts; label `unverified`. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed framework version | the installed package | `python -c "import <pkg>; print(<pkg>.__version__)"` | - |
| langchain: latest | https://pypi.org/pypi/langchain/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llmapp.langchain.latest` |
| llama index: latest | https://pypi.org/pypi/llama-index/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llmapp.llama_index.latest` |
| crewai: latest | https://pypi.org/pypi/crewai/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llmapp.crewai.latest` |

## Procedure
1. Ask: task, data, model provider, hosting, tools the agent may use, cost limit.
2. Choose the framework; read its reference and `references/facts.yaml`.
3. Install pinned in a fresh venv (`uv venv; uv pip install <pkg>`); confirm the version.
4. Build the smallest working pipeline on 3 documents or 1 task; run it.
5. Run the gate; then scale.

## Verification gate
On 5 test questions with known answers in the source documents, the pipeline returns an answer and the retrieved source passage for each; at least 4/5 must contain the right passage. For agents: a run ends within the iteration cap and every tool call is logged. Max 2 fix loops, then report. Run the 5-question check with `python -c "print(sum(q in answer_text for q in expected) / 5)"` (your own harness); the gate passes at 4/5 or better.

## Output contract
```
status per claim: verified | unverified | missing
framework+version | model/provider | data used | test results x/5 | tool calls logged (y/n) | cost estimate
Not checked: answer faithfulness beyond the 5 tests, hallucination rate
```

## Stop and escalate
| Situation | Action |
|---|---|
| Agent needs destructive tools (delete files, send email, spend money) | Stop; ask; require confirmation per call. |
| Private or patient data and a hosted model | Stop; ask; offer a local model. |
| Needs production deployment | Say this skill covers prototypes; ask. |

## Worked example
Input: "Build a question-answering bot over 3 PDFs."
1. Intake: task, data location, model provider and cost limit, read-only tools.
2. Install the pinned framework in a fresh venv, build the smallest pipeline on the 3 documents.
3. Ask 5 questions with known answers and check the returned passage.
Output: answers with retrieved passages, 4/5 or better passage hits, versions.
Unverified case: "Will it scale to 10k documents?" Answer: not tested; status `unverified`.

## Known traps
- Import paths and package splits (core vs integration packages) differ by version; copying old snippets often fails on import (observed 2026-12-22).
- Agents loop silently without a hard cap; set limits first (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| paper-corpus-rag | you want a research-paper retrieval pipeline with citation checks |
| vector-search | the question is which vector store |
| llm-observability | you need traces and evals for the pipeline |
