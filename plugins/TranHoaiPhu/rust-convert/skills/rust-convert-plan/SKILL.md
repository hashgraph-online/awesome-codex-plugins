---
name: rust-convert-plan
description: Use when designing a Rust migration roadmap, choosing between FFI bindings and a strangler front-door, ordering dependency waves, or mapping external libraries to Rust crates before writing Rust code.
---

# Architecture-First Rust Migration Planning

Design the boundary, verification oracle, dependency substitutions, and rollback switch **before** creating any Rust crate.

## Hard Gate

Nothing gets built (`cargo init`, `src/*.rs`, bindings, or dependency installs) until the user approves the migration plan, the Keep-in-Host ledger, and the first wave's target end state.

## Planning Recipe

1. **Generate the measured baseline plan:**
   ```bash
   npx rust-convert plan .
   ```
   Review `.rust-convert/RULES.md` (`npx rust-convert memory list .`) so previously established invariants shape the design.

2. **Choose the Boundary Architecture explicitly** (state why rejected alternatives do not fit):
   - **`strangler-hot-path`:** Rust owns the entry point (CLI binary or HTTP/SSE front-door proxy) and forwards unported routes/commands to the legacy process. Mandatory when hot loops stream per token/event or span multiple tightly coupled modules.
   - **`coarse-batch-ffi`:** Host runtime stays the entry point and invokes Rust (`PyO3`, `napi-rs`, `C ABI`, `JNI`, `magnus`) across coarse batch calls with GIL/threadpool release. Specify end state per unit: `replace`, `bindings`, or `scaffold`.
   - **`do-not-convert`:** Recommend keeping the system in the host language if no high-ROI unit exists.

3. **Order Dependency Waves & Handle Cycles:**
   - Port leaves first (`Wave 1 -> Wave N`) so migrated units never call back into host code.
   - Treat circular dependency clusters as **one cohesive Rust unit**. Never introduce bidirectional host-to-Rust-to-host FFI callbacks.

4. **Produce the Required Plan Sections (in order):**
   1. **Boundary Choice & Trade-offs** (including why per-item FFI is rejected if streaming exists)
   2. **Dependency Waves** (units, LOC, traps at `file:line`, target end state)
   3. **Keep-in-Host Ledger** (every excluded module and why it stays)
   4. **Blocked Ledger** (dynamic code / host-only deps requiring redesign or waiver)
   5. **Crate Substitution Matrix** (explicitly flag every `none` and `unknown` fit—never plan to silently hand-roll a missing library)
   6. **Equivalence Contract** (exact bytes vs normalized whitespace/key order vs `--float-tolerance`; exit codes and error types)
   7. **Kill-Switch & Rollback Design** (env toggle / routing switch that restores legacy execution in seconds)
   8. **Pre-Port Gate** (`npx rust-convert guard lock .` + golden oracle corpus plan)

5. **Optional fresh-eyes check for multi-wave migrations:**
   Dispatch the read-only `portability-skeptic` and `ffi-boundary-architect` reviewer agents on the draft plan before presenting it to the user.

6. **Stop for User Approval:**
   Ask the user to approve the boundary strategy, Wave 1 scope, equivalence contract, and any `none`/`unknown` dependency decisions before loading `rust-convert-port`.

## Common Mistakes

- **Silently hand-rolling unmapped dependencies:** If a host package has fit `none` or `unknown`, research primary crate docs or keep that surface in host—never assume a drop-in exists.
- **Unplanned equivalence bar:** Deciding *after* failures whether float tolerance or JSON ASCII escaping matters leads to ad-hoc test weakening. Lock the equivalence bar in the plan.
- **Skipping the kill switch:** Every wave must have a zero-redeploy rollback switch until cutover completes.

Next skills after plan approval: **REQUIRED SUB-SKILL:** `rust-convert-guard` (lock baseline first), then `rust-convert-port`.
