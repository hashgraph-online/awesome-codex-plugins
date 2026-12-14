# ap · Local tools for coding agents

**English** · [简体中文](README.zh-CN.md) · [Download v3.0.0](https://github.com/xgbtxy/ap/releases/tag/v3.0.0) · [Measurements](docs/BENCHMARKS.md) · [Process RSI](#make-the-improvement-reusable)

**Help coding agents read fewer files, skip one-off scripts and avoid test reruns.** ap (Agent Primitives) is a local CLI and MCP server. Pick your agent for setup and a first task.

- **[Codex](docs/PLAYBOOK.md#codex)** · On one app build, tool calls fell **from 23 to 9**. Codex passed the same 6/6 checks 100.7 seconds sooner.
- **[Antigravity](docs/PLAYBOOK.md#antigravity)** · Compare a Word budget with an Excel quote in one `ap_read` call, without writing a parser.
- **[Pi + DeepSeek](docs/PLAYBOOK.md#pi--deepseek)** · One full-stack upgrade went from **483 to 271.5 seconds**. Both runs passed 8/8 checks.

Across [15 historical Windows comparisons](docs/BENCHMARKS.md), the median reduction in task time was **15.8%**. The Antigravity example is a local tool check with no timing claim.

[Download, unpack and try it offline](#try-it-with-my-agent) · No API key or agent configuration changes required.<br>
PowerShell · `.\ap.exe demo`<br>
macOS / Linux · `./ap demo`

[![Historical Codex app build. Time fell from 345.3 to 244.6 seconds and tool calls from 23 to 9. Both runs passed 6/6 checks.](assets/codex-task.svg)](docs/BENCHMARKS.md)

## How much time could my agent save?

| Agent and task | Without → with ap | Time saved | Checks passed |
|---|---:|---:|---:|
| Codex · Refactor across 14 files | 151.6 → 96.6 s | **55 s** | 7/7 → 7/7 |
| Codex · Read Word, Excel and a GBK CSV | 70.5 → 46.5 s | **24 s** | 5/5 → 5/5 |
| Codex · Upgrade a full-stack app | 333.6 → 294.3 s | **39.3 s** | 8/8 → 8/8 |
| Pi + DeepSeek · Upgrade a full-stack app | 483 → 271.5 s | **211.5 s** | 8/8 → 8/8 |
| OpenCode · Build from a one-sentence brief | 430.2 → 182.4 s | **247.8 s** | 7/8 → 8/8 |

- **Do fewer calls save as much time?** On the Codex full-stack upgrade, calls dropped from 24 to 11 while elapsed time fell by 11.8%.
- **What about tokens?** The 14-file refactor recorded 296k → 126k tokens. The table gives no breakdown by input, output or cache, so you cannot infer a bill reduction from that ratio.

The [project's earlier Windows 11 records](docs/BENCHMARKS.md) include both times for 15 of 17 tasks. Reductions ranged from 5.8% to 57.6%. These individual examples span different tasks, models and versions. Your own results will depend on your workload. Here's what you can check with v3.0.0 today.

## Try it with my agent

Unpack the archive for your platform. The executable runs without a Rust installation. The demo uses a built-in sample so you can inspect what the agent would receive.

[Windows x64](https://github.com/xgbtxy/ap/releases/download/v3.0.0/ap-x86_64-pc-windows-msvc.zip) · Linux [x64](https://github.com/xgbtxy/ap/releases/download/v3.0.0/ap-x86_64-unknown-linux-musl.tar.gz) / [ARM64](https://github.com/xgbtxy/ap/releases/download/v3.0.0/ap-aarch64-unknown-linux-gnu.tar.gz) · macOS [Apple Silicon](https://github.com/xgbtxy/ap/releases/download/v3.0.0/ap-aarch64-apple-darwin.tar.gz) / [Intel](https://github.com/xgbtxy/ap/releases/download/v3.0.0/ap-x86_64-apple-darwin.tar.gz) · [SHA256SUMS](https://github.com/xgbtxy/ap/releases/download/v3.0.0/SHA256SUMS)

In the unpacked directory run this in PowerShell. On Linux or macOS use `./ap demo`.

```powershell
.\ap.exe demo
```

The [67-line fixture](mods/tools/cargo-pytest-sieve/fixtures/before.txt) contains a Rust failure and a Python failure. The original is 2,641 bytes. The standard digest is 762 bytes. The Cargo / pytest rule returns **655 bytes, 75.2% less than the original**. The last 655 bytes show the Python 503 response but miss a Rust retry delay of 8.2 seconds against a 5-second cap. Both digests show both failures. Both archives match the original byte for byte. Output size alone cannot predict cost or task time.

**What if the error changes?** The v3.0.0 rule can mistake a Rust panic message starting with `Checking` for build progress. On that release, start with the default digest and check the archive if needed. Main adds a guard for this case. Run `cargo run --locked --bin ap -- demo` from source for the equal-byte comparison or [test two builds against the same repair criteria](docs/REPLAY.md#check-the-fix-before-comparing-speed).

**Pick a task you already plan to do.** Make `ap` available to your agent's shell or substitute the executable's full path. Replace the sample names with your own files or symbol.

| My task | Ask the agent to run | What the agent gets |
|---|---|---|
| Change a function signature | `ap atlas impact calculate_total` | Definitions, potential callers and tests to review |
| Reconcile documents and tabular data | `ap read brief.docx sales.xlsx orders.csv` | Content from three files in one call, without a parsing script |
| Diagnose a test failure | `ap sieve run --compare builtin:cargo-pytest-sieve -- cargo test` | A digest or the original short log, the exit code and an archive ID |

For a Rust project, give this instruction to an agent with terminal access.

```text
Run ap sieve run --compare builtin:cargo-pytest-sieve -- cargo test once.
Report the failed test names, source locations, errors and exit code.
If details are missing, use ap sieve peek ID --lines A:B before rerunning tests.
Use the returned ID and a range around the log line (e.g. 103:118 for L110).
```

Real commands retain their normal side effects, including file writes and network access. `sieve` stores original output locally. Set `SIEVE_HOME` outside version control for private projects. The built-in demo cleans up its temporary archives and records no usage.

## Measure the difference on your project

- **Task outcome.** Start with two clean copies of the same project. Keep the model, prompt and acceptance checks fixed. Compare checks first, then total time, tool calls and reruns. Repeat in alternating order to reduce cache and run-order effects.
- **Log output.** `ap gain --observed --since-hours 24` shows how often the shorter candidate was selected in recorded comparisons and how many bytes it saved over the standard digest. Get whole-task time and total tool calls from your agent's own records.

<details>
<summary>See a rule succeed and then fall back</summary>

`--compare` runs the target once. The candidate must be shorter, fit the budget and pass diagnostic checks. Require the assertion first, then a progress line the rule would drop.

```sh
ap demo --sample | ap sieve pipe --compare builtin:cargo-pytest-sieve --keep "503 == 200"
ap demo --sample | ap sieve pipe --compare builtin:cargo-pytest-sieve --keep "Compiling"
```

Expect `selected` first, then `missing_signal` with the standard digest. `--keep` constrains the candidate. The standard digest can also omit a line. Use `ap sieve peek ID --lines 40:70` to inspect the original. `pipe` writes a local archive and usage event and cannot infer the upstream exit code. Windows PowerShell 5.1 can change pipe bytes. See the [replay guide](docs/REPLAY.md).

</details>

<details>
<summary>Generate a local report, replay an encoding error or run from source</summary>

Run `cmd.exe /d /c ".\ap.exe demo --html > report.html"` in Windows PowerShell or `./ap demo --html > report.html` on Linux and macOS. Open the saved file. With Python installed, `ap demo --python` reproduces an encoding failure. From source, run `cargo run --locked --bin ap -- demo`.

</details>

## Make the improvement reusable

**Model builders improve the model. We improve the environment it works in and the steps it takes.**

We call this approach **process RSI (recursive self-improvement)**. Turn rework into a replayable example, compare two rules on the same input and reuse the one you can verify. The next counterexample improves both the rule and its tests. You choose which changes to keep. Model weights stay untouched.

| Layer | Where to start | How to check it |
|---|---|---|
| Execution | Run a command with `ap exec`, map code with `ap atlas`, restore edits with snapshots using `ap undo` | [Read a UTF-8 file in Windows PowerShell](docs/REPLAY.md#read-a-utf-8-file-in-windows-powershell) and check both content and exit code |
| Harness × model | Start with `ap mcp --profile core`. Explore [Codex](mods/harnesses/codex/), [Antigravity](mods/harnesses/antigravity/), [Pi](docs/PI_RUNTIME.md) + [DeepSeek](mods/packs/deepseek/), [other harnesses](mods/harnesses/) and [model presets](mods/packs/) | Set `AP_HARNESS` and `AP_MODEL_FAMILY` in your launcher. `ap gain --observed` groups recorded calls by these caller-supplied labels |
| Everyday tools | Write a [tool rule](mods/tools/) for Git, a build or your team's CLI. Exercise positive and negative cases with `ap mod verify` | Use `--compare` and check how often the rule wins and how many extra bytes it saves. Omit the flag to turn it off |

**Want to contribute?** Start with synthetic input, evidence that must survive and a similar case that should stay untouched. Try the [Git rule](mods/tools/git-compact/) from a source checkout. Installation writes to the current directory's `.ap` folder and leaves normal Git commands alone.

```sh
ap mod verify --all
ap mod install mods/tools/git-compact
ap sieve run --compare git-compact -- git status --short --untracked-files=all
```

Only explicitly selected filter and sieve tool rules run in this path. Harness manifests and model presets describe integrations. They do not launch agents or train models. We welcome fixes, features and documentation improvements. Read the [contribution guide](CONTRIBUTING.md) or [share a reproducible failure](https://github.com/xgbtxy/ap/issues/new/choose) without real sessions, private logs or machine details.

## Integration and guides

The CLI needs no initialization. For MCP, configure your client to launch ap with `mcp --profile core`. [Compare the two options](docs/PLAYBOOK.md) and [check the active build](docs/REPLAY.md#check-the-active-build).

`ap init` writes files. In a project, selecting an agent or having existing client files can update MCP configuration even without `--with-mcp`. Read `ap init --help` and try it in an empty directory first.

- [Replay, measurement and rollback](docs/REPLAY.md) · [Historical benchmarks](docs/BENCHMARKS.md)
- [Process RSI and Mod specification](docs/PROCESS_RSI_SPEC.md) · [Architecture](docs/ARCHITECTURE.md) · [Maintainer contract](AGENTS.md) · [Changelog](CHANGELOG.md)
- MCP Registry `io.github.xgbtxy/ap` · [Container](https://github.com/xgbtxy/ap/pkgs/container/ap) `docker run -i --rm ghcr.io/xgbtxy/ap:3.0.0` · [Other installation options](docs/REPLAY.md#other-installation-options)

[MIT licensed](LICENSE). All features above are free to use. The optional commercial Pro Rulepack documented separately is distributed independently.

Community · [LINUX DO](https://linux.do/)
