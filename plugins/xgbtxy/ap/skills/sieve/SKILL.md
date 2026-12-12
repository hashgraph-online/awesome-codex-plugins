---
name: sieve
description: Compress noisy CLI/CI logs, including dotnet test counts and failures, JSON/JSONL streams, HTML tables, and CSV/TSV into deterministic digests with SQLite FTS5 search and lossless peek.
---

# Sieve — Lossless Output Compressor, Compiler/Test/Diff Digester & FTS5 Flight Recorder

Keep massive tool outputs out of the context window without losing compiler errors (`rustc`/`tsc`/`gcc`/`go`), test failures (`cargo test`/`dotnet test`/`pytest`/`jest`/`vitest`), unified `git diff` hunks, JSONL error events, or HTML/CSV table rows. .NET test digests include runner totals, failed test names, and assertion/stack excerpts. The complete raw stream remains in the local archive for exact retrieval.

## Usage

```bash
# 1. Wrap any noisy command (captures stdout+stderr+exit code losslessly)
ap sieve run -- cargo test

# Capture .NET test totals, failed test names, and failure excerpts
ap sieve run -- dotnet test --logger "console;verbosity=detailed"

# 2. Pipe local JSON, JSONL/NDJSON event streams, HTML (extracts <table>!), or CSV/TSV
git log --stat -n 50 | ap sieve pipe --label git-history

# 3. Search across ALL archived outputs from the session in <1ms via bundled SQLite FTS5
ap sieve search "upstream_timeout"

# 4. Losslessly inspect exact slices from any archived stream (zero re-execution!)
ap sieve peek <id> --lines 120:160
ap sieve peek <id> --grep "AssertionError|panicked at" -C 6
ap sieve peek <id> --json-path "16.error"

# Retrieve the archived .NET failure blocks and nearby lines
ap sieve peek <id> --grep "Failed .* \[|Error Message:" -C 5
```
