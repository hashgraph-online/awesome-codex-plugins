---
name: tokenizers
description: Train, load and inspect subword tokenizers (BPE, WordPiece, Unigram) with HuggingFace Tokenizers or SentencePiece. Use when building a custom vocabulary for a new corpus or language, converting a tokenizer to transformers PreTrainedTokenizerFast, tracking token-to-character alignment, or training a reproducible multilingual/CJK model with `spm_train`. Covers the former huggingface-tokenizers and sentencepiece skills. Not for LLM fine-tuning itself (use llm-finetuning-frontends or fine-tuning-with-trl) or for counting API tokens for billing.
license: MIT
compatibility: Python 3.10+; packages `tokenizers` or `sentencepiece` (pin per the references); CPU is enough; no network needed after install.
metadata:
  version: '1.0'
  category: ml-training
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: tokenization, BPE, WordPiece, Unigram, HuggingFace Tokenizers, SentencePiece, vocabulary
---

# Tokenizers

Router for two tokenizer libraries. Choose one with the table, read its reference, then train or encode and run the gate.

## When to use / when not
- Training a tokenizer on a new domain corpus, or loading and inspecting an existing one.
- Not for fine-tuning models (`fine-tuning-with-trl`, `llm-finetuning-frontends`).

## Which tool
| Need | Tool | Read |
|---|---|---|
| Pipeline control (normalizers, pre-tokenizers, post-processors), WordPiece, offsets/alignment, `PreTrainedTokenizerFast` export | HuggingFace Tokenizers | `references/huggingface-tokenizers.md` (+ `huggingface-tokenizers/pipeline.md`, `training.md`, `integration.md`, `algorithms.md`) |
| Raw-text training without pre-tokenization, CJK/multilingual, T5/ALBERT/mBART-compatible vocab, `spm_train` | SentencePiece | `references/sentencepiece.md` (+ `sentencepiece/training.md`, `algorithms.md`) |
| Need to match an existing model's tokenizer | neither; load that model's own tokenizer files | `references/huggingface-tokenizers/integration.md` |

## Intake

| Input | Why | If missing |
|---|---|---|
| Corpus path and licence | Training text must be allowed | Stop and ask |
| Language(s) and target vocabulary size | Drives algorithm and tool | Ask; no default for vocabulary size |
| Must it match an existing model? | Then do not train: load that model's tokenizer | Ask |
| Special tokens needed | Fixed before training | Ask; default to the reference's standard set and say so |

## Rules
- MUST decide vocabulary size, algorithm and special tokens before training and write them down; do not change them after the model is trained on the vocabulary.
- MUST train only on data the user is allowed to use, and hold out a sample for the gate.
- NEVER state speed, memory or model-usage claims from memory; if the reference quotes a benchmark, label it `unverified` unless you re-ran it.
- Do not state package versions or API arguments from memory; read the reference, and check `python -c "import tokenizers; help(tokenizers.Tokenizer)"` (or `sentencepiece`) when unsure. If a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed library version and API | the installed package | `python -c "import tokenizers; print(tokenizers.__version__)"`; `python -c "import sentencepiece; print(sentencepiece.__version__)"` | - |
| Pinned versions in the references | PyPI or the project's release page | `uv pip index versions <pkg>`; no volatile fact is stored here | - |

## Procedure
1. Ask for corpus path, language(s), target vocabulary size, and whether it must match an existing model.
2. Pick the tool from the table; read its reference.
3. Install: `uv pip install tokenizers` or `uv pip install sentencepiece` (use the pin in the reference).
4. Train on the corpus with the reference's command; save to a named output folder.
5. Run the gate. Done when it passes.

## Verification gate
Run a script that (a) reloads the saved tokenizer, (b) encodes then decodes 100 held-out lines and counts exact round-trip matches (SentencePiece and byte-level BPE should round-trip; report the rate otherwise), (c) prints the vocabulary size and the 5 special tokens. Max 2 fix loops, then report failures. Round-trip check: `python -c "print(sum(tok.decode(tok.encode(l).ids) == l for l in lines) / len(lines))"` for HF Tokenizers (use the sentencepiece `encode`/`decode` equivalents otherwise); the gate fails below the rate you reported.

## Output contract
```
tokenizer: <path> | algorithm | vocab size | special tokens | round-trip rate (n/100) | unk rate on held-out
status: verified | unverified | failed
Not checked: downstream model quality
```

## Stop and escalate
| Situation | Action |
|---|---|
| Corpus has personal or licensed text with unclear permission | Stop; ask. |
| Must be compatible with a published model | Do not train; use that model's tokenizer. |
| High unk rate or failed round-trip | Report numbers; do not claim success; ask about byte-fallback or larger vocabulary. |

## Worked example
Input: "Train a 32k Unigram tokenizer on my Japanese abstracts."
1. Intake: corpus path and licence, language, 32k vocabulary, no model to match.
2. Choose SentencePiece (raw text, CJK), train with `spm_train` per the reference, save to a named folder.
3. Reload and run the round-trip gate on 100 held-out lines.
Output: vocab size, special tokens, round-trip rate, unk rate on held-out.
Unverified case: "Does it match Llama's tokenizer?" Answer: cannot know without that model's tokenizer file; status `unverified`.

## Known traps
- SentencePiece and HF Tokenizers produce different vocab files; do not mix them in one model (observed 2026-12-22).
- HF `Tokenizer` is not a `transformers` tokenizer until wrapped in `PreTrainedTokenizerFast` (see integration reference) (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| fine-tuning-with-trl | you are training the model, not the vocabulary |
| llm-finetuning-frontends | config-driven fine-tuning after the tokenizer is fixed |
