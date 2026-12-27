---
name: llm-guardrails
description: 'Safety classifiers and runtime rails for LLM applications: Meta LlamaGuard (prompt/response safety classification), Prompt Guard (prompt-injection and jailbreak detection) and NVIDIA NeMo Guardrails (Colang flows, input/output checks). Use when filtering user input or retrieved documents for injection, classifying model responses as safe or unsafe, adding runtime rails to a research chatbot, or choosing between LlamaGuard, Prompt Guard and NeMo Guardrails. Covers the former llamaguard, prompt-guard and nemo-guardrails skills. Not for red-teaming research or alignment training (use fine-tuning-with-trl) or privacy redaction of datasets (use deidentification-anonymization when available).'
license: MIT
compatibility: Python 3.10+; LlamaGuard and Prompt Guard are gated models on Hugging Face (accept licence, token needed) and need a GPU or CPU with enough memory; NeMo Guardrails needs a configured LLM; pin per references/facts.yaml.
metadata:
  version: '1.0'
  category: ml-evaluation-and-safety
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: guardrails, LlamaGuard, Prompt Guard, NeMo Guardrails, prompt injection, jailbreak, content safety
---

# LLM Guardrails

Guardrails reduce risk; they do not eliminate it. Always measure false positives and false negatives on your own traffic sample.

## When to use / when not
- Adding input/output filtering or injection detection to an LLM application you operate.
- Not for adversarial red-teaming studies or alignment training, nor for removing personal data from datasets.

## Which tool
| Situation | Tool | Read |
|---|---|---|
| Classify prompts or responses as safe/unsafe across hazard categories | LlamaGuard | `references/llamaguard.md` |
| Detect prompt injection or jailbreak text, including in retrieved (RAG) documents | Prompt Guard | `references/prompt-guard.md` |
| Programmable runtime rails (Colang flows, self-check, fact-check, PII, moderation) around an LLM app | NeMo Guardrails | `references/nemo-guardrails.md` |

## Intake

| Input | Why | If missing |
|---|---|---|
| What is guarded: input, retrieved text or output | Chooses the tool | Ask |
| Threat model and latency budget | Sets thresholds | Ask |
| Labelled sample of safe and unsafe items | Thresholds come from measured rates | Ask; default to 10 hand-written examples per class |
| Hugging Face token and licence acceptance | Some models are gated | Ask the user to accept and set the token |

## Rules
- MUST check model versions in `references/facts.yaml`: as verified 2026-12-22 on Hugging Face, `meta-llama/Llama-Guard-4-12B` (2025-04-23) and `meta-llama/Llama-Prompt-Guard-2-86M` (2025-04-28) exist and are gated; the references describe earlier versions (LlamaGuard 7B v1/8B v2/v3, Prompt Guard 86M). Say which version you used.
- MUST measure on a labelled sample from the user's setting (at least 50 benign and 50 unsafe/injection items if available) and report false-positive and false-negative rates; never claim a guardrail "blocks" attacks without that.
- MUST NOT log or send user prompts to third parties without consent.
- Do not write model ids, thresholds or Colang syntax from memory; read the reference. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Model licence and gating | the model card on Hugging Face | open the model page; ask the user to accept it | - |
| nemoguardrails: latest | https://pypi.org/pypi/nemoguardrails/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_guardrails.nemoguardrails.latest` |
| llama guard 4 12b: exists | https://huggingface.co/api/models/meta-llama/Llama-Guard-4-12B | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_guardrails.llama_guard_4_12b.exists` |
| llama prompt guard 2 86m: exists | https://huggingface.co/api/models/meta-llama/Llama-Prompt-Guard-2-86M | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `llm_guardrails.llama_prompt_guard_2_86m.exists` |

## Procedure
1. Ask: what is guarded (user input, retrieved text, output), threat model, latency budget, data sensitivity, hosting.
2. Choose the tool; read its reference and `references/facts.yaml`.
3. Install pinned; accept the model licence yourself only if the user has authorised it; use their HF token from the environment.
4. Run the tool on 10 hand-written examples (both kinds); inspect labels.
5. Evaluate on the labelled sample; set thresholds from the measured trade-off, with the user's approval.
6. Run the gate.

## Verification gate
On the labelled sample, print a confusion matrix and the rates; run a script that confirms blocked items are actually blocked in the integrated app path (not only in the classifier). Max 2 threshold-tuning loops, then report. Print the matrix with `python -c "from sklearn.metrics import confusion_matrix; print(confusion_matrix(y_true, y_pred))"`; the gate fails if a known-bad item reaches the model in the integrated path.

## Output contract
```
status per claim: verified | unverified | missing
tool+model version | guarded surface | sample size | TP/FP/TN/FN | threshold | latency per item | known bypasses tried
Not checked: adaptive attackers, languages outside the sample
```

## Stop and escalate
| Situation | Action |
|---|---|
| No labelled sample available | Say rates are unmeasured; build a small sample with the user first. |
| High-stakes use (clinical, minors) | State guardrails are insufficient alone; ask for human review design. |
| Gated model licence not accepted | Stop; ask the user to accept it. |

## Worked example
Input: "Filter retrieved web pages for prompt injection in my RAG bot."
1. Intake: guard retrieved text, latency budget, 100 labelled chunks.
2. Run the chosen classifier on 10 hand-written examples, then on the 100 labelled chunks.
3. Set the threshold from the measured trade-off with the user's approval and test the blocked path end to end.
Output: TP/FP/TN/FN, threshold, latency per item, bypasses tried.
Unverified case: "Is this bot safe now?" Answer: only the measured rates on the sample are known; status `unverified` beyond that.

## Known traps
- Classifiers trained mostly on English can miss other languages and encoded attacks (observed 2026-12-22).
- Over-blocking research content (security, medicine) is common; measure FP on your domain (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| llm-observability | you need traces to find what the guard missed |
| llm-app-frameworks | wiring the rails into a LangChain or LlamaIndex app |
