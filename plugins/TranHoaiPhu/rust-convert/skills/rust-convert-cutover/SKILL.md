---
name: rust-convert-cutover
description: Use when a Rust port appears complete and before enabling the Rust path, removing legacy fallbacks, publishing performance claims, or declaring a migration done.
---

# Safe Cutover & Verification Before Completion

Never declare a Rust migration complete or switch live traffic over based on unit tests alone. Every claim of parity, speedup, and rollback safety requires fresh command output from the current commit.

## Mandatory Cutover Gates (All Must Pass)

1. **Test & Oracle Integrity Gate:**
   ```bash
   npx rust-convert guard verify .
   ```
   Confirm `PASS` with `0` violations (zero weakened assertions, zero dropped/skipped tests, zero fixture tampering, zero stubs, zero undocumented `unsafe`).

2. **Rust Compiler & Lint Gate:**
   Run and read fresh output of:
   - `cargo fmt --check`
   - `cargo clippy --all-targets -- -D warnings`
   - `cargo test`

3. **Differential Parity Proof:**
   ```bash
   npx rust-convert oracle ... [--redact]
   ```
   - Confirm `100%` parity (or quote every explicitly approved exception/tolerance verbatim on the first line of your report).
   - For HTTP/service migrations, verify shadow parity on realistic traffic with `--redact` before routing live traffic.

4. **End-to-End Performance Proof (Bridge Overhead Included):**
   - Measure baseline vs Rust **through the actual caller boundary** (including PyO3/napi-rs/cgo/HTTP proxy marshalling).
   - If the Rust port is **slower** than the host after bridge overhead, **do NOT ship it silently**—report the measured regression and either keep the unit in host or expand the Rust boundary to eliminate FFI crossings.

5. **Tested Runtime Kill Switch & Rollback:**
   - Verify an environment variable or routing flag (e.g. `RUST_CONVERT_MODE=original` or upstream proxy toggle) immediately routes traffic back to the legacy implementation without rebuilding.
   - Keep the legacy code intact beside the Rust path during initial rollout until production metrics stabilize.

6. **Loop-3 Memory Capture:**
   - Verify every parity trap and review lesson from this migration is recorded in `.rust-convert/memory.json` (`npx rust-convert memory list .`).

## Final Report Contract

Report only verified evidence from this session:
- **Converted Units** (files, boundary mechanism, end state)
- **Kept in Host / Blocked Units** (confirmed untouched)
- **Gate Results** (exact `guard verify`, `cargo`, and `oracle` counts—mark anything unexecuted `NOT VERIFIED`)
- **Measured Performance** (baseline vs Rust end-to-end latency/CPU/RAM with bridge overhead)
- **Rollback Procedure** (exact kill-switch command/env var)
- **Recorded Memory Rules** (IDs in `.rust-convert/RULES.md`)
