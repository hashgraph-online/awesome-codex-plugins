---
name: structured-llm-output
description: 'Get schema-valid output from LLMs for data extraction and coding with Instructor (Pydantic models and retries over API models), Outlines (grammar-constrained decoding for local models) or Guidance (regex, select and grammars). Use when extracting typed fields from papers or text, forcing JSON or regex-matching output, or choosing between Instructor, Outlines and Guidance. Covers the former guidance, outlines and instructor skills. Not for serving models (use llm-serving) or for judging whether extracted values are correct (use a verification step with a human sample).'
license: MIT
compatibility: Python 3.10+; Instructor needs a model API (network, key) or local Ollama; Outlines and Guidance need a local model backend (Transformers, llama.cpp or vLLM); pin versions per references/facts.yaml.
metadata:
  version: '1.0'
  category: llm-applications
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: structured output, JSON schema, Pydantic, Instructor, Outlines, Guidance, constrained decoding, extraction
---

# Structured LLM Output

Valid JSON is not correct JSON. Schema tools guarantee shape only; you still need to check values.

## When to use / when not
- Extracting fields (dates, sample sizes, entities) from text into a fixed schema, or forcing a regex or grammar on generated text.
- Not for serving (`llm-serving`) or document conversion (`document-to-text`).

## Which tool
| Situation | Tool | Read |
|---|---|---|
| Hosted API models (Anthropic, OpenAI) or Ollama; Pydantic models, validators, automatic retries | Instructor | `references/instructor.md` (+ `instructor/validation.md`, `error-handling.md`, `providers.md`, `provider-configuration.md`, `advanced-features.md`) |
| Local model, need output that always parses (JSON schema, Pydantic, regex, choices) | Outlines | `references/outlines.md` (+ `outlines/json_generation.md`, `backends.md`, `backend-configuration.md`) |
| Local model, regex/select/context-free grammar, token healing, interleaved control | Guidance | `references/guidance.md` (+ `guidance/constraints.md`, `backends.md`, `common-patterns.md`) |

Default for API models: Instructor. Default for local models: Outlines.

## Intake

| Input | Why | If missing |
|---|---|---|
| Source texts and privacy | Text may be confidential | Ask; default to local models if sensitive |
| Fields, types and which may be missing | Becomes the schema | Ask; mark missing fields optional |
| Model and backend | Decides the library | Ask |
| Need for supporting quotes | Quote check is part of the gate | Default to required |

## Rules
- MUST keep a human-checked sample: extract, then compare at least 20 items (or all if fewer) against the source text and report the match rate. Schema validity is not accuracy.
- MUST add an explicit `null`/`not_reported` option to every field that may be absent; NEVER let a schema force a value the text does not contain.
- MUST store each extracted value with the source span or quote it came from.
- Library APIs changed a lot between major versions (see `references/facts.yaml` for current versions verified 2026-12-22); the references' code may use older APIs. Read the reference, then `python -c "import <pkg>; help(<pkg>)"` before writing calls. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed library API | the installed package | `python -c "import <pkg>; print(<pkg>.__version__)"` | - |
| outlines: latest | https://pypi.org/pypi/outlines/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `structured.outlines.latest` |
| instructor: latest | https://pypi.org/pypi/instructor/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `structured.instructor.latest` |
| guidance: latest | https://pypi.org/pypi/guidance/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `structured.guidance.latest` |

## Procedure
1. Ask: source texts, fields and types, which fields may be missing, model and backend, privacy of the text.
2. Choose the tool; read its reference and `references/facts.yaml`.
3. Install pinned (`uv pip install <pkg>`); confirm the version.
4. Write the schema (Pydantic or JSON schema) with optional fields and descriptions; test on 3 items.
5. Run the batch; save value plus supporting quote per field.
6. Run the gate.

## Verification gate
100% of outputs parse against the schema (script: load each JSON with the Pydantic model, count failures), AND each non-null value's quote appears in the source text (substring check), AND a manual spot-check of 20 items is reported with match rate. Max 2 schema-fix loops, then report. Run a short script with `python -c "import json; [Model.model_validate(json.loads(l)) for l in open('out.jsonl')]"` (with your Pydantic `Model`) and `grep -c` each supporting quote in the source text; the gate fails on any parse error or missing quote.

## Output contract
```
status per claim: verified | unverified | missing
tool+version | model/backend | n items | schema-valid x/n | quote-in-source x/n | spot-check match rate (n=20) | fields frequently null
Not checked: items outside the sample, model bias on rare cases
```

## Stop and escalate
| Situation | Action |
|---|---|
| Text is private or patient data and the tool calls a hosted API | Stop; ask; offer a local model. |
| Spot-check match rate is low | Report it; do not present the data as clean. |
| Schema forces a categorical choice the text does not support | Add `unclear` option; ask the user. |

## Worked example
Input: "Extract sample size and outcome from 200 abstracts into JSON."
1. Intake: fields and types, `sample_size` optional, local model because texts are unpublished.
2. Write the Pydantic schema, test on 3 abstracts, run the batch saving each value with its supporting quote.
3. Validate all outputs against the schema and check each quote is a substring of its abstract.
Output: parse failures (n/200), quote mismatches (n), fields `missing` where the abstract is silent.
Unverified case: an abstract that never states a sample size. Answer: field is `missing`, never guessed.

## Known traps
- Constrained decoding can pick a valid but wrong value (it cannot say "I don't know") unless the schema allows it (observed 2026-12-22).
- Pinned examples in the references may not match the installed major version (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| llm-serving | you need the model server itself |
| document-to-text | the source is PDF or Office files |
| systematic-review-prisma | extraction feeds a systematic review (needs protocol and dual extraction) |
