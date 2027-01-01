---
name: maraca
description: Use maraca and maraca.dev to find, install, build, prove, audit, benchmark, and publish formally verified Rattle packages and AnTT proofs.
---

# Maraca — Formally Verified Package Manager & Build System for Rattle

Use this skill whenever working on Rattle (`.rt`) or AnTT (`.antt`) projects, searching for verified Rattle libraries on `maraca.dev`, resolving proof failures, auditing contracts/dependencies, or publishing packages.

## Quick Setup (if `maraca` is not installed yet)

- Direct install (Linux x86-64 / macOS Apple Silicon):
  ```sh
  curl -fsSL https://maraca.dev/install.sh | sh
  ```
- Homebrew:
  ```sh
  brew install apenugon/tap/maraca
  ```
- Install the Rattle + AnTT toolchain:
  ```sh
  maraca toolchain install latest
  ```

## Core Workflow

1. **Search verified libraries before writing from scratch:**
   - Use the `maraca` MCP server (`https://maraca.dev/mcp`) or `maraca search <query>` / `maraca rankings --limit 25`.
   - Inspect quality score, proof tier (`full_spec`, `proved`, `0 axioms`, `0 holes`), and benchmarks with `maraca info <seed>` or `maraca score <seed>`.
2. **Add & pin dependencies reproducibly:**
   - `maraca add <seed>` (writes `maraca.toml` + `maraca.lock` with tarball SHA-256 and proof metadata).
   - In CI or offline checks, use `maraca build --frozen`, `maraca tree --locked`, or `maraca plan --locked`.
3. **Build, prove, and test (zero-Bazel native driver):**
   - `maraca shake --brief` — fast native incremental build + AnTT proof check + Couplet contract audit + tests.
   - `maraca build --target wasm` — cross-compile to WebAssembly or native Linux/macOS targets.
4. **Harden contracts & verify zero trust gaps:**
   - `maraca audit --level full_spec` — verifies zero axioms, zero proof holes, zero `unsafe`/foreign escapes across `.rt` and `.rs` files.
   - `maraca audit --mutate --max-mutants 12` — proof-level mutation testing.
   - `maraca diff --prove --fail-on-weakening` — blocks contract or `specs/*.antt` weakening across upgrades.
   - `maraca lemmas <query>` — MePo-ranked AnTT lemma discovery for stuck proof goals.
5. **Publish & benchmark:**
   - Ask the user before publishing or logging in (`maraca login`, `maraca publish`).
   - Run `maraca bench --publish` to submit hardware-tagged performance benchmarks.

## Full Machine-Readable Reference

- Registry & docs: `https://maraca.dev`
- Compact agent guide: `https://maraca.dev/llms.txt`
- Complete API & catalog index: `https://maraca.dev/llms-full.txt`
- `cargo rattle` sparse index: `https://maraca.dev/rattle-index/`
- Bazel Central Registry (BCR): `https://maraca.dev/bcr`
