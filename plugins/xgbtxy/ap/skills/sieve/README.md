# `sieve` (`crates/ap-sieve`) — Lossless Output Compressor & Bundled SQLite FTS5 Flight Recorder

[English](./README.md) | [简体中文](./README.zh-CN.md)

**Standalone Rust Crate (`crates/ap-sieve`) & Skill (`skills/sieve/`)** · Bundled static SQLite FTS5 · `59 tokens` idle skill cost.

## Why You Need It

Over `30,274` tool outputs in our local audit exceeded `8 KB`. `ap sieve` compresses `>1.2 KB` CI logs (**-98.8%**), JSON API dumps (**-99.6%**), **JSONL / NDJSON streams (-97.0%)**, **HTML pages + `<table>` pipe-tables (-98.4%)**, and **CSV/TSV tables** into high-signal digests while indexing raw bytes in `.sieve/index.sqlite` (`FTS5`) for `<6 ms` full-text `search` and lossless `peek` (`<1.2 KB` outputs pass through untouched at `0.0%`). The .NET test runner digest also extracts the `Failed!/Passed!` totals, failed test names, and assertion details from the default console logger format.

## Real Commands

```bash
ap sieve run -- cargo test
ap sieve run -- dotnet test --logger "console;verbosity=detailed"
git log --stat -n 50 | ap sieve pipe --label git-history
ap sieve search "upstream_gateway_timeout"
ap sieve peek <id> --lines 120:160
ap sieve peek <id> --grep "AssertionError|panicked at" -C 5
ap sieve peek <id> --json-path "42.error"
ap sieve peek <id> --grep "Failed .* \[|Error Message:" -C 5
```

## Does a passing second assembly hide the first failure?

The [replay script](../../scripts/demo_dotnet_sieve.py) generates English VSTest console output for two assemblies. One assertion fails in the first. All 300 tests in the second pass. The script checks the combined counts, failing name, expected and actual values, and source location. It then reads lines 118 and 119 from the local archive and checks both against the input. No .NET SDK is required.

Run from the repository root. On Windows use `target/debug/ap.exe` for the binary.

```sh
cargo build --locked --bin ap
python scripts/demo_dotnet_sieve.py target/debug/ap
```

The synthetic input contains 512 lines and 19,578 bytes. The 1,812-byte digest from `74abf18` retained the assertion but missed the combined counts. The new 744-byte digest reports 500 passed, 1 failed and 1 skipped. These are digest bytes. Model usage depends on the tokenizer and context.

Each complete summary counts as a run, including retries. Names are distinct and details are excerpts. This parser targets English VSTest output. Inconsistent counts fall back to ordinary log handling.

[RTK #4018](https://github.com/rtk-ai/rtk/issues/4018) inspired this example. To add another [console format](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest), send a small PR with a synthetic fixture, expected counts and a lookalike that should be ignored. Keep private build logs out of the fixture.
