---
name: rust-convert-assess
description: Use when evaluating whether an existing codebase or module should be converted to Rust, when someone requests a full rewrite in Rust, or before proposing FFI bindings or porting scope.
---

# Honest Rust Portability Assessment

Not every codebase—or every module inside a codebase—belongs in Rust. Your job is to measure first, separate genuine Rust hot paths from host-only layers, and tell the user plainly what **should NOT** be converted.

**Violating the letter of these rules violates their spirit.**

## Hard Gate

Do **NOT** write Rust starter code, `Cargo.toml`, PyO3/napi-rs snippets, or refactor code during assessment. Complete the assessment, present the Keep-vs-Port breakdown, and wait for scope approval.

## Mandatory Sequence

1. **Run the deterministic analyzer first:**
   ```bash
   npx rust-convert assess .
   ```
   Use `--json` if you need structured unit metrics, traps, dependency fits, and wave order.
2. **Verify every unit against the 4 verdicts** (read the actual `file:line` samples flagged by `assess`—never rubber-stamp static output blindly):

| Verdict | Criteria | Action |
| --- | --- | --- |
| `port-hot-path` | High compute/parsing density, latency-sensitive streaming (SSE/WebSocket/token loops), or circular coupled core | Port the **entire cohesive hot path** behind a strangler front-door or service boundary. **Never** call FFI per token/chunk. |
| `port-batch-ffi` | Pure/bounded compute or data transformation callable on coarse batches (arrays, documents, buffers) | Bridge via PyO3 / napi-rs / C ABI / JNI **only at a coarse batch boundary**; benchmark with bridge cost included. |
| `keep-in-host` | UI/JSX/CSS/templates, I/O-bound ORM/CRUD controllers, framework glue (Django/Rails/Laravel/Next.js), already-compiled native kernels (Numba `@njit`, Cython, PyTorch, JAX, vectorized NumPy), or tiny low-compute helpers | **Refuse to port.** Explain the concrete engineering reason and cost/benefit to the user. |
| `blocked` | Dynamic `eval`/`exec`, runtime plugin loading, monkeypatching, reflection, or host-only dependency lock-in | Flag exact `file:line` blocker; require architectural redesign or explicit keep decision before porting. |

3. **Apply the Streaming vs. Batch FFI Test:**
   - **Real-time streaming (SSE, token streams, per-event parsers):** Crossing FFI per token multiplies marshalling and GIL/V8 overhead and erases CPU gains, while batching tokens degrades Time-To-First-Token (TTFT). Therefore, **either port the full streaming hot path to Rust or keep it in the host language**. Do not propose a Python loop calling `parse_chunk(token)` or a latency-adding token batcher.
   - **Offline/bulk throughput (scoring lists, parsing large payloads, compression):** Coarse batch FFI (`Vec<Item>` once per request) amortizes crossing cost and is valid.

4. **Report explicitly to the user** in four sections:
   - Overall recommendation (`full-hot-path-migration`, `selective-migration`, `do-not-convert`, or `already-rust`)
   - **Convert** units (with boundary strategy and wave order)
   - **Do NOT Convert (`keep-in-host`) & `blocked`** units (with concrete reasons)
   - High-severity semantic & FFI traps (`file:line`)

## Rationalizations to Reject

| Excuse | Reality |
| --- | --- |
| "The stakeholder asked to rewrite everything in Rust by Friday" | Rewriting UI, ORM CRUD, or PyTorch/Numba kernels burns the schedule and often slows the system down. Push back with evidence. |
| "Let me include PyO3/napi-rs starter code to be helpful" | Writing code during triage locks in unapproved boundaries. Hard-gate stops at assessment. |
| "Just bridge the inner parser function first as a quick win" | Calling Rust inside a hot host loop multiplies FFI marshalling and GIL/V8 overhead. Port the enclosing path or batch coarsely. |
| "Just batch the SSE tokens in Python to amortize PyO3" | Buffering tokens adds TTFT latency on streaming APIs. Move the full stream hot path to Rust instead. |
| "ORM / CRUD code is 8,000 LOC so Rust must make it faster" | Database round-trip I/O dominates wall time; rewriting ORM glue yields negligible gain. |
| "Numba / Cython / PyTorch would be cleaner in Rust" | Those kernels already execute compiled C/CUDA/LLVM machine code. Do not port without a profiler proving wrapper overhead dominates. |

## Red Flags — STOP

- Recommending Rust for every folder in a polyglot repository
- Proposing FFI inside a `for token/row/chunk` loop
- Emitting `.rs` code before scope and boundary approval
- Skipping `npx rust-convert assess .` and guessing portability from filenames

Next skill after scope approval: **REQUIRED SUB-SKILL:** `rust-convert-plan`.
