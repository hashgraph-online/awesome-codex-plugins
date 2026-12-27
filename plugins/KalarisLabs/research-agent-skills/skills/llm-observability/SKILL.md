---
name: llm-observability
description: 'Trace, evaluate and monitor LLM pipelines with Arize Phoenix (open source, self-hosted) or LangSmith (hosted). Use when debugging an LLM or RAG application with traces, running evaluations over a dataset, comparing prompt or model versions, or choosing between Phoenix and LangSmith. Covers the former phoenix-observability and langsmith-observability skills. Not for ML training-run metrics (use experiment-tracking), for building the application (use llm-app-frameworks) or for safety filtering (use llm-guardrails).'
license: MIT
compatibility: Python 3.10+; Phoenix runs locally or in Docker (no account); LangSmith needs an account, API key and network; pin per references/facts.yaml.
metadata:
  version: '1.0'
  category: ml-inference-and-ops
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: LLM observability, tracing, evaluation, Phoenix, LangSmith, OpenTelemetry
---

# LLM Observability

Traces contain prompts and outputs. Decide where that data may go before you turn tracing on.

## When to use / when not
- You need to see what an LLM pipeline did (spans, retrieved context, latency, cost) or score outputs on a dataset.
- Not for training-run curves (`experiment-tracking`) or guard filtering (`llm-guardrails`).

## Which tool
| Situation | Tool | Read |
|---|---|---|
| Local or self-hosted, open source, OpenTelemetry-based, no account | Phoenix | `references/phoenix-observability.md` (+ `phoenix-observability/advanced-usage.md`, `troubleshooting.md`) |
| Hosted platform, team datasets and evals, LangChain-centric projects | LangSmith | `references/langsmith-observability.md` (+ `langsmith-observability/advanced-usage.md`, `troubleshooting.md`) |

Default: Phoenix (data stays local).

## Intake

| Input | Why | If missing |
|---|---|---|
| Framework the app uses | Chooses instrumentation | Ask |
| Where traces may be stored (local or hosted) | Prompts and outputs may be confidential | Stop and ask; default to local Phoenix |
| Evaluation criteria and labelled sample | Judge scores are unverified without labels | Ask; default to a 20-item human-labelled sample |
| API keys | Needed for hosted services | Ask the user to set environment variables; never request the key in chat |

## Rules
- MUST get consent before sending prompts, documents or outputs to a hosted service; participant, patient or unpublished data stays on local Phoenix.
- MUST NOT put API keys in code; use environment variables set by the user.
- MUST define the evaluation criteria and a labelled sample before reading scores; LLM-as-judge scores are `unverified` until compared with human labels on at least 20 items.
- Versions per `references/facts.yaml` (verified 2026-12-22); API names change, so check `python -c "import <pkg>; help(<pkg>)"` before writing calls. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed SDK API names | the installed package | `python -c "import <pkg>; help(<pkg>)"` | - |
| arize phoenix: latest | https://pypi.org/pypi/arize-phoenix/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_observability.arize_phoenix.latest` |
| langsmith: latest | https://pypi.org/pypi/langsmith/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_observability.langsmith.latest` |

## Procedure
1. Ask: framework used by the app, where traces may be stored, what to evaluate.
2. Choose the tool; read its reference and `references/facts.yaml`.
3. Install pinned (`uv pip install <pkg>`); start Phoenix locally or set the LangSmith environment variables.
4. Instrument the app with the reference's minimal setup; run 3 requests.
5. Confirm traces appear; add evaluations on a small labelled dataset.
6. Run the gate.

## Verification gate
The 3 test requests each appear as a trace with input, output, latency and (for RAG) retrieved context; the evaluation run completes on the labelled sample and the judge agrees with human labels on at least 80% of 20 items, or the disagreement is reported. Max 2 fix loops, then report. Count traces with the tool's listing call or UI after the 3 test requests; compute agreement with `python -c "print(sum(j == h for j, h in zip(judge, human)) / len(human))"` on the 20 labelled items.

## Output contract
```
status per claim: verified | unverified | missing
tool+version | storage location | traces seen x/3 | eval criteria | judge-human agreement (n=20) | cost/latency findings
Not checked: production load, retention and access policy
```

## Stop and escalate
| Situation | Action |
|---|---|
| Sensitive data and hosted tracing requested | Stop; ask; use local Phoenix. |
| No traces appear | Check endpoint/env vars from the troubleshooting file; do not claim instrumentation works. |
| Judge disagrees with humans often | Report; do not use its scores to rank models. |

## Worked example
Input: "Trace my RAG app and tell me if answers are grounded."
1. Intake: framework, local Phoenix allowed, 20 human-labelled answers.
2. Install the pinned package, start Phoenix locally, instrument the app and send 3 requests.
3. Run the groundedness evaluation on the labelled sample and compare with the human labels.
Output: trace count, judge-human agreement (n/20), disagreements listed; status `verified` only if agreement is at least 80%.
Unverified case: "Is the judge reliable on other topics?" Answer: only the 20 labelled items are checked; status `unverified`.

## Known traps
- Auto-instrumentation can record full prompts including secrets; review what is captured (observed 2026-12-22).
- Trace sampling can hide rare failures (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| experiment-tracking | tracking training runs |
| llm-guardrails | blocking unsafe inputs/outputs |
| llm-app-frameworks | building the pipeline being traced |
