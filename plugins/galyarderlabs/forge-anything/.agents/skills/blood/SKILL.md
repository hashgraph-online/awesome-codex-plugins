---
name: blood
description: "Use when a task touches Blood code: .blood files, package.blood or workspace.blood, setting up the Blood toolchain, evaluating Blood for a new tool or service, or decoding a Blood diagnostic. Blood is Anomaly's pre-alpha language built for coding agents; read its version-matched guide before writing code, because models do not know it from training."
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Blood

Blood is a general-purpose language from Anomaly, the team behind OpenCode, designed around the coding-agent loop: the agent writes fast, so the language makes checking fast. It compiles to native code and WebAssembly, checks ownership at compile time with no garbage collector and no lifetime parameters, and ships batteries included (UI, SQL, HTTP, data formats) in the same repo as the compiler. Source: anomalyco/blood (MIT), early pre-alpha since 22 Dec 2026; this skill was written against v0.0.28.

The one fact that governs everything below: **you do not know Blood from training.** It is too new. Every Blood task starts from the guide that ships with the installed compiler, not from memory of Rust or Go with the syntax bent.

## When to use

- The task touches `.blood` files, `package.blood`, or `workspace.blood`.
- Evaluating Blood for a new small tool, CLI, or service where the check loop matters.
- Setting up the toolchain, adding packages, or decoding a compiler diagnostic.
- Migrating a project across Blood releases.

Not for: production systems, anything handling money or credentials, or rewriting a working core. See guardrails.

## Guide first, always

1. `blood --version` — know which snapshot you are writing against. Syntax moves between releases; the guide matches the installed version, this skill may not.
2. `blood guide` prints the offline guide; `blood guide <topic>` for one topic (packages, effects, concurrency, testing, http, ui, perf, upgrading, naming, style). Grep the section you need when stuck; do not dump whole guides into context upfront.
3. Before writing any reusable helper, search what exists: `blood pkg search <keyword>` (offline) and `blood map --sig 'std.*<keyword>*'`. Blood's std and first-party packages already cover retry, cache, config, rate limiting, HTTP, SQL, formats, and more. Hand-rolling a helper that exists is the most common waste.
4. `blood show --docs <symbol>` for a definition, `blood pkg info <name>` before adding a package, `blood pkg add <name> --dry-run` to preview.

## Setup

Download the installer from https://blood-lang.org/install.sh and save it as `blood-install.sh`. Read it first, and only then run it, with the operator's approval. Never pipe a remote script straight into a shell.

```sh
sh blood-install.sh
export PATH="$HOME/.blood/bin:$PATH"
blood new hello && cd hello
blood test
blood run
```

Needs Clang 16+ (macOS 15+ Apple Silicon with Xcode CLT; Linux x86-64/arm64, glibc 2.27+; Windows experimental). Older CPUs: `BLOOD_CPU=generic`. WASM builds need `wasm-ld`. The toolchain is a few hundred MB installed — check size and ask before downloading on a metered connection. `blood update` installs the latest release; a project pins its compiler version and Blood fetches that version if missing. Editor support (LSP) covers VS Code, Zed, Neovim, Sublime Text.

## The loop

- Inner loop: edit, then `blood test`. Checks are incremental — earlier results are reused and tests whose outcome cannot have changed are skipped, so a one-line change rechecks in well under a second even in a large tree. Trust the loop, run it constantly, do not batch edits to "save" checks.
- `blood test` runs tests reached by the changed code; it may skip an untested `main()`. A green run proves the reached tests, not the whole program.
- Finish: `blood check` + `blood lint`, then `blood build` for a binary. `check`, `test`, and `build` never edit files.
- Property tests are native: a test taking a seed and `std.Tape` runs generated input and shrinks failures to a small example with a `--replay` command. Use them for parsers, pagination, encoders — anywhere an invariant beats examples.
- Services are explicit: a function lists what it needs (`needs { std.sys.Fs }`), tests swap in fakes with `provide { std.sys.MemFs } { ... }`. Write code that takes its services this way; it is the language's main testability mechanism, resolved at compile time.

## Syntax traps agents hit first

Blood looks like Rust and is not Rust. The habits that break:

- No `let mut`: plain `let`, then `i += 1`. Bare parameters borrow; `mut` is exclusive, `move` owns, and call sites spell it: `f(mut x)`, `f(move x)`.
- Effects go after the return type: `fn f(x: T) -> U needs { S } fails { E }`. Fallible calls need `?`, `?? fallback`, `catch { ... }`, or `try`; there is no `.unwrap()`.
- Variants are leading-dot: `.Some(x)`, `.None`, `.Ok(x)`, `.Err(e)`. Pattern-match with `if x is .Some(v)` or `let .Some(v) = x else { return }` instead of a two-arm match.
- `s.len()` with parens, always. `get_view` / `get_cloned` for optional access; plain indexing traps.
- Strings: interpolate with `"hi $name (${u.age + 1})"`, append with `s.push(t)`, never `+` on `str`. Conversions are methods (`x.to_u64()`), not `as` casts.
- Closures are `{ x => x.ok }`, function types are `A -> B`. No `|x|`.
- Exported items and fields are `pub`, hidden ones `priv`; a bare new item is a mistake. Copy semantics come from `@derive(Copy)` or `linear struct`.
- `pub fn main() -> u8` returns the exit code. `std.os.args()[0]` is the first argument.
- `//` comments only, one statement per line, no trailing semicolons.
- Test names share the function namespace; keep them distinct.

When a diagnostic surprises you, the guide section beats guessing: `blood guide` the topic, fix the first fault (later errors cascade), and annotate untyped literals.

## Packages and batteries

`blood pkg add|remove|update|lock|search|info` manages packages; official deps resolve from the Blood ecosystem, and `package.lock` pins them. First-party packages cover `http` (router + client generated from one `@derive(http.Api)` definition), `sql` with `sql.sqlite` / `sql.pg`, `ui` and `tui`, `grpc`, `redis`, `kv`, formats (toml, yaml, csv, proto, md), compression, regex, and more. `@derive` also generates JSON, CLI parsing, and SQL row mapping. Check the package list before building any of these by hand.

## Guardrails: pre-alpha means pre-alpha

- **No backward compatibility before 1.0.** Releases land days apart and syntax changes. Pin the compiler version per project, expect churn, and migrate with `blood rewrite --to X.Y.Z` (preview first, `--apply` to write) plus `blood guide upgrading`.
- **Ownership checker has known gaps** that let some unsafe programs through. Memory safety is a direction, not yet a proof.
- **Crypto and TLS:** the pure-Blood `crypto.Unaudited` / `tls.Unaudited` (and `std.crypto`) are unaudited — tests and experiments only. For anything real, provide the AWS-LC backends (`crypto.awslc` + `tls.awslc`, `allow_ffi: true`), which wrap an audited library; even then the thin wrapper is new. `tls.Disabled` rejects TLS outright for plain-local apps.
- **Production:** disposable tools, experiments, and benchmarks yes; production, money, and credentials no, until the language says otherwise. State this plainly when recommending Blood; never sell the speed and hide the maturity.
- Outside pull requests are not accepted upstream; report bugs as issues, security problems privately.

## Verification

A Blood change is done when `blood test` passes on the reached tests, `blood check` and `blood lint` are clean, and the built binary or `blood run` output was actually observed. Report the compiler version alongside results — a claim without its version is uncheckable in a language moving this fast. Benchmark claims need the same honesty: measure the check loop on the real tree, do not quote upstream numbers as your result.

## The Forge Mark

This skill carries the Forge value in its substance: no AI slop, work flows intention > goal > shipped > earned > hopeback, everything evidence-based, output as changes. The fast check loop is the change-maker; the observed test run at a named compiler version is the evidence. Report by work: programs written, tests passing, versions pinned, guardrails stated. Use the related skills (`coding-discipline` for the change itself, `test-driven-development` for the test-first loop Blood rewards, `verification-before-completion` before it counts as done).

## Related Skills

- `coding-discipline` - how the change itself is made
- `test-driven-development` - the loop Blood's incremental checker is built for
- `verification-before-completion` - proof before done
