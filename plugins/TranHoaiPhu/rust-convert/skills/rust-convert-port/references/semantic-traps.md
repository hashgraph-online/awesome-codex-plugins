# Polyglot-to-Rust Semantic Traps Reference

Consult the section for your source language BEFORE translating any unit. Every trap below causes unit tests to appear green while real traffic or boundary inputs diverge.

## Python -> Rust

- **JSON ASCII escaping (`PY-JSON-ASCII`):** `json.dumps(obj)` defaults to `ensure_ascii=True`, turning non-ASCII/emoji into `\uXXXX` / surrogate pairs (`\ud83d\udd25`), and uses `(", ", ": ")` separators. `serde_json::to_string` emits raw UTF-8 and compact separators `(",", ":")`. Verify byte parity with `rust-convert oracle`.
- **Floor division & negative modulo (`PY-FLOOR-DIV`):** `-7 // 2 == -4` and `-7 % 2 == 1` (`-7 % -2 == -1`). Rust `/` and `%` truncate toward zero (`-3`, `-1`). `rem_euclid` matches only for positive divisors; write explicit `py_floor_div` and `py_mod` helpers for signed divisors.
- **Banker's rounding (`PY-BANKER-ROUND`):** `round(2.5) == 2`, `round(0.5) == 0`. Use `f64::round_ties_even()` instead of `f64::round()`.
- **Arbitrary-precision integers (`PY-BIGINT`):** Python `int` never overflows. Use `checked_*`, `i128`, or `num-bigint` if inputs can exceed `i64::MIN..=i64::MAX`.
- **Dict insertion order (`ORDERED-MAP`):** Python 3.7+ `dict` preserves insertion order. Use `indexmap::IndexMap` or `BTreeMap` whenever keys appear in output; never `std::collections::HashMap`.
- **String indexing:** Python `len()` and slices count Unicode scalar code points (`chars()`), not UTF-8 bytes.
- **Lone surrogates:** Python `str` can hold lone UTF-16 surrogates (`errors="surrogateescape"`), which Rust `String` rejects. Handle explicitly at the PyO3 boundary if raw OS filenames/inputs can contain them.
- **Already-compiled code (`ALREADY-COMPILED`):** Numba `@njit`, Cython, PyTorch, JAX, and vectorized NumPy operations already execute native C/CUDA/LLVM machine code. Keep them in Python unless profiling shows pure-Python wrapper overhead dominates.

## TypeScript / JavaScript -> Rust

- **UTF-16 string offsets (`JS-UTF16-INDEX`):** `.length`, `.slice()`, `.substring()`, `.indexOf()`, and `.charCodeAt()` operate on UTF-16 code units. Astral characters (emoji) have JS length 2 and Rust UTF-8 byte length 4. Preserve UTF-16 index mapping if offsets are part of the public API.
- **Number semantics (`JS-LOOSE-COERCION`):** All JS numbers are IEEE-754 `f64` (`NaN`, `-0`, `Infinity`, integer precision up to `2^53 - 1`). Watch `==` coercion (`null == undefined`, `"" == 0`), `Object.is(-0, 0) === false`, and `JSON.stringify` dropping `undefined` keys and converting `NaN`/`Infinity` to `null`.
- **Regex semantics (`REGEX-BACKREF`):** JS regex supports lookbehind/lookahead/backreferences, and without the `/u` flag `\w`/`\d`/`\s` are ASCII-only. Use `fancy-regex` when lookarounds exist and explicit ASCII classes (`[A-Za-z0-9_]`) when matching non-`/u` JS regexes.
- **UI & Framework layers:** Keep React/Next/Vue/Svelte components and DOM code in TS/JS; only extract profiled pure compute kernels to `napi-rs` or `wasm-bindgen`.

## Go -> Rust

- **Benchmark first:** Go is already statically compiled; migrate to Rust only for measured GC tail-latency, RSS reduction, or C-free memory safety—never for minor microbenchmarks.
- **`cgo` overhead:** Every `cgo` call carries significant fixed latency and goroutine stack overhead. Never bridge small per-item functions over `cgo`; batch slices or migrate a whole service behind an HTTP/gRPC boundary.
- **Nil slices/maps & zero values:** Reading a `nil` Go map returns the zero value; iterating a `nil` slice does 0 iterations; JSON marshaling distinguishes `nil` slice (`null`) from empty slice (`[]`).
- **Integer overflow:** Go signed integer overflow wraps silently (two's complement). Rust panics in debug builds; use `wrapping_*` only where wraparound is part of the contract.

## Java / Kotlin / C# -> Rust

- **JIT & JNI/P/Invoke cost:** HotSpot C2 and .NET RyuJIT optimize tight scalar loops well; fine-grained JNI or P/Invoke calls are slower than JIT code. Batch payloads or migrate whole memory-heavy services.
- **UTF-16 strings & nullability:** JVM `String` and .NET `string` are UTF-16 and nullable; map nullable references explicitly to `Option<T>`.
- **Reflection / DI / ORM:** Spring Boot AOP/DI, Hibernate, and Entity Framework glue belong in the host unless replacing an entire bounded microservice.

## C / C++ -> Rust

- **Ownership & aliasing (`RAW-POINTERS`):** Do not translate raw pointer arithmetic line-by-line into `unsafe` Rust. Redesign internal structures around safe slices/ownership (`Vec`, `&[T]`, `Result`) and isolate `unsafe` strictly to thin `extern "C"` boundary shims with `// SAFETY:` proofs.
- **Signed overflow & UB:** C signed overflow and strict-aliasing violations are UB; clarify existing behavior via differential tests before locking semantics.

## Ruby / PHP / Swift / PowerShell -> Rust

- **Ruby:** `String` encoding can be binary/ASCII-8BIT; negative array indexing wraps; Rails ActiveRecord callbacks should stay in Ruby unless extracting a bounded service.
- **PHP:** Associative arrays combine ordered maps and integer-indexed lists (`IndexMap` or custom enum); loose `==` comparisons and Laravel Eloquent glue need careful boundary separation.
- **Swift:** `String.count` counts extended grapheme clusters (`unicode-segmentation`), not scalars or UTF-8 bytes; integer arithmetic traps on overflow by default.
- **PowerShell:** Case-insensitive operators (`-eq`, `-match`, hashtables) by default and implicit pipeline output unrolling require explicit normalization.
