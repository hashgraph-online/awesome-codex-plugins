---
name: rust-convert-oracle
description: Use when verifying behavioral parity between a legacy implementation and a Rust port, investigating failing byte diffs, or setting up shadow traffic validation.
---

# 3-Loop Differential Oracle Verification

Code generation is cheap; **verification is the real bottleneck**. Passing a high share of existing unit or integration tests can still hide widespread behavioral divergence on real traffic. Use the original running system as your ground-truth oracle across three loops.

## The 3-Loop Verification Protocol

### Loop 1 — Inner Sandbox (<1s Local Differential Oracle)

Build a deterministic JSONL golden corpus covering real workloads, error paths, empty/null inputs, negative division/modulo, rounding ties (`-2.5, -0.5, 0.5, 2.5`), astral emoji/non-ASCII strings, and key ordering, then run:

```bash
npx rust-convert oracle \
  --baseline "<legacy command>" \
  --candidate "<rust command>" \
  --cases ./oracle/cases.jsonl
```

- **Fix the largest difference cluster first** (`distinctDifferences` sorted by frequency).
- Inspect the auto-classified trap (`JSON_ASCII_ESCAPE_MISMATCH`, `JSON_KEY_ORDER_MISMATCH`, `LINE_ENDING_MISMATCH`, `JSON_VALUE_MISMATCH`, `RAW_BYTE_MISMATCH`).
- Re-run the failing case, then re-run the full corpus after every fix.
- **Stop-loss rule:** If 3 consecutive edits to Rust gain zero additional matching cases, stop editing and report the exact remaining diff cluster to the user—a missing domain rule or equivalence decision is likely required.

### Loop 2 — Outer Shadow Replay (Zero-Prompt-Read Privacy)

For HTTP servers, APIs, or production-derived corpora, run the legacy server and Rust candidate on identical requests with **`--redact` enabled**:

```bash
npx rust-convert oracle --http \
  --baseline-url http://127.0.0.1:8000 \
  --candidate-url http://127.0.0.1:8001 \
  --cases ./oracle/shadow-cases.jsonl \
  --redact
```

- **Zero-Payload-Read rule:** When inputs may contain customer, auth, or production payloads, ALWAYS pass `--redact`. Diagnose mismatches strictly from `firstDiffByte`, `baselineLen`, `candidateLen`, salted SHA-256 prefixes, redacted `jsonPath` (`$.#k0`), and `diffClass` - never log or inspect raw sensitive payloads.
- Run expensive upstream dependencies (models, external APIs) **once** and feed the captured output stream identically into both legacy and Rust paths so zero nondeterminism and zero double-billing occur.

### Loop 3 — Permanent Memory Ledger (Never Repeat a Bug Class)

Whenever you fix a subtle parity bug or receive a human PR review correction, immediately record the invariant AND add a permanent regression case:

```bash
npx rust-convert memory add . \
  --rule "Escape non-ASCII characters in JSON tool payloads to match Python ensure_ascii=True" \
  --category byte-parity \
  --trap PY-JSON-ASCII
```

Future agent sessions automatically receive these rules via `.rust-convert/RULES.md` and the session hook.

## Never Loosen the Oracle Silently

Flags that relax parity (`--float-tolerance`, `--ignore-key-order`, `--ignore-json-whitespace`) require **explicit user approval** recorded in the migration plan. Never pass them on your own to make a red oracle pass.

## Fresh-Eyes Parity Audit

Before moving to cutover, dispatch the read-only `semantic-parity-auditor` reviewer agent to hunt edge cases not yet in the golden corpus.

Next skill: **REQUIRED SUB-SKILL:** `rust-convert-guard` (confirm zero test tampering), then `rust-convert-cutover`.
