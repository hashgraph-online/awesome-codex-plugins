# Yardsticks

A yardstick is a cheap measurement of one target region, built so that it ranks edits to that region the way the full benchmark would. It prints two things: a score and a correctness flag. It never needs to agree with the full benchmark on absolute values.

## Kinds

Pick the cheapest kind that is likely to keep the ranking. When a kind gets invalidated, the next one down the list usually costs more and lies less.

| Kind | What it runs | Cost | How it lies |
|---|---|---|---|
| Static cost model | No run: an instruction count from a compiler's cost analysis, a roofline estimate, a throughput analyser over the generated machine code | Cheapest | Ignores caches, memory bandwidth, contention and anything decided at run time. Validates least often; good only for small, compute-bound kernels |
| Deterministic counter | The target under a counter that does not vary run to run: retired instructions from a hardware counter, a simulated cache profiler's instruction and miss counts | Cheap, near-zero noise | Rewards fewer instructions even when the real limit is memory or I/O; blind to parallelism, since more threads do not lower the count |
| Reduced input | The real entry point on a smaller input: fewer rows, a shorter sequence, a smaller grid, one workload out of many | Medium | Small inputs fit in cache and hide the memory behaviour that dominates at full size; a fixed setup cost dominates a tiny input and drowns the target |
| Extracted harness | The target function alone in a microbenchmark harness, fed realistic arguments recorded from the full benchmark | Medium | Warm caches, no concurrency, no neighbouring code competing for memory; inlining and allocation differ from the real call site |
| Filtered test subset | The project's own tests or benchmarks that cover the target, run alone | Medium to high | Tests check behaviour, not speed: their inputs are often tiny or degenerate, and their timings are noisy |

Record the kind beside each yardstick in the run log, because the fidelity test treats a significantly negative tau as a signal to change the kind, not to tweak the inputs.

## Making a yardstick representative

- Take its inputs from the full benchmark's own workload: the same size class, the same distribution, sampled rather than invented. Store the sample outside the code under change.
- Keep the call path: call the region the way the real code does, with the same data layout and the same surrounding allocations, where the harness allows it.
- Include the correctness flag in the same run: compare the region's output on the sample against the output the unchanged code produced, with the tolerance the correctness contract states.
- Size the input so the target dominates the yardstick's time. A yardstick whose time is mostly start-up measures start-up.

## Noise control for any timed run

These apply to the full benchmark and to every timed yardstick. Each one removes a known source of run-to-run variation; skipping one shows up as a larger `sigma` and a higher floor for what can be confirmed.

- Same machine for every run that is compared, with nothing else heavy running. A laptop on battery, a shared CI runner and a cloud VM with noisy neighbours give the widest spread.
- Warm-up before timing: runtimes with a JIT, a lazy loader or a page cache need a few runs before the steady state. Decide whether the objective is cold or warm, and time that one.
- Repeat and take the median, never a single run and never the minimum alone: the minimum hides the variance the confirmation step needs.
- Fix what can be fixed: CPU frequency scaling and turbo, the process's CPU affinity, the thread count, the random seed, the garbage collector's settings, address space randomisation where it measurably moves the result.
- Interleave the states being compared (A B A B rather than A A B B), so slow drift in the machine does not read as a difference between the states.
- Watch the clock source: time the work with a monotonic clock, and make sure the timed region contains the work and nothing that finishes after the timer stops.

## Other runtimes

The harness changes, the rules do not. Common choices: a command-line benchmarking tool for whole commands (hyperfine), Google Benchmark for C and C++, criterion for Rust, `testing.B` for Go, JMH for the JVM, BenchmarkDotNet for .NET, pyperf or pytest-benchmark for Python, a microbenchmark library such as tinybench or mitata for JavaScript. GPU and TPU kernels are timed with device-side events after synchronisation, never with the host clock around an asynchronous launch.
