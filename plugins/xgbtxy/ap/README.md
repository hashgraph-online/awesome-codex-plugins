# ap · Short test logs for coding agents

[简体中文](README.zh-CN.md) · [Codex](docs/PLAYBOOK.md#codex) · [Antigravity](docs/PLAYBOOK.md#antigravity) · [Pi&nbsp;+&nbsp;DeepSeek](docs/PLAYBOOK.md#pi--deepseek)

**Run your tests once.** ap is a local CLI and MCP server. It gives your agent the errors first and saves the full log. The agent can fetch nearby lines without rerunning the suite.

**[Download v3.0.1](#try-it-with-my-agent)** and unpack it. Try the demo offline without an API key or agent setup.<br>
PowerShell · `.\ap.exe demo`<br>
macOS / Linux · `./ap demo`

The [sample log](mods/tools/cargo-pytest-sieve/fixtures/before.txt) has two failures. Its last 655 bytes show the Python assertion but miss the Rust error. The built-in Cargo/pytest rule fits **both failures in 655 bytes**.

[![Last 655 bytes versus the ap rule. Both show that Python got 503 instead of 200. Only the rule shows that Rust waited 8200 ms against a 5000 ms cap.](assets/failure-lines.svg)](docs/REPLAY.md#what-gets-lost-at-the-end-of-the-log)

**2,641 → 655 bytes** with the rule, a **75.2%** reduction on this sample. The default report keeps both errors in 762 bytes with log line numbers. [Check the results](docs/REPLAY.md#two-local-experiments).

## Try it with my agent

Unpack the [v3.0.1 release](https://github.com/xgbtxy/ap/releases/tag/v3.0.1) for your platform. The single executable runs without Rust.

[Windows x64](https://github.com/xgbtxy/ap/releases/download/v3.0.1/ap-x86_64-pc-windows-msvc.zip) · Linux [x64](https://github.com/xgbtxy/ap/releases/download/v3.0.1/ap-x86_64-unknown-linux-musl.tar.gz) / [ARM64](https://github.com/xgbtxy/ap/releases/download/v3.0.1/ap-aarch64-unknown-linux-gnu.tar.gz) · macOS [Apple Silicon](https://github.com/xgbtxy/ap/releases/download/v3.0.1/ap-aarch64-apple-darwin.tar.gz) / [Intel](https://github.com/xgbtxy/ap/releases/download/v3.0.1/ap-x86_64-apple-darwin.tar.gz) · [SHA256SUMS](https://github.com/xgbtxy/ap/releases/download/v3.0.1/SHA256SUMS)

The demo uses a built-in log and removes its temporary archives. To try a real project, put `ap` on your shell's PATH or use its full path. Give your agent the command for your project.

Rust

```sh
ap sieve run -- cargo test
```

Python

```sh
ap sieve run -- python -m pytest
```

`sieve run` preserves the command's exit code. Ask the agent to report the failing test, source location and error. If the report says `L50`, use the archive ID from that run to read the surrounding **log** lines.

```sh
ap sieve peek ID --lines 48:51
```

Replace `ID` and the range with your own. Real test commands can write files or access the network. For private projects, set `SIEVE_HOME` to a private directory outside the repository before running tests.

**Using MCP?** Start Agent Primitives with `ap mcp --profile core` in your client's server settings. [Check one real call](docs/PLAYBOOK.md#check-the-connection).

## Measure the difference on your project

Start with the same task, model and acceptance checks in two clean copies. Compare correctness first, then elapsed time, tool calls and reruns. Repeat in alternating order. Fewer output bytes alone tell you little about completion time or cost.

[Inspect recorded calls](docs/REPLAY.md#inspect-actual-use) with `ap gain --observed --since-hours 24`. v3.0.1 also [separates time waiting for a command from processing its output](docs/REPLAY.md#where-did-the-time-go).

<details>
<summary>Historical agent comparisons · 15 Windows tasks with paired times</summary>

The median reduction in task time was **15.8%** across the [15 timed comparisons](docs/BENCHMARKS.md). They span several earlier versions and different tasks. They cannot predict a v3.0.1 speedup.

On one app build, Codex used **23 → 9 calls** and finished 100.7 seconds sooner. Both runs passed 6/6 checks. On a separate full-stack upgrade, Pi + DeepSeek went from 483 to 271.5 seconds. Both runs passed 8/8 checks.

[![Historical Codex app build. Time fell from 345.3 to 244.6 seconds and tool calls from 23 to 9. Both runs passed 6/6 checks.](assets/codex-task.svg)](docs/BENCHMARKS.md)

</details>

<details>
<summary>Try the shorter rule on a real command</summary>

Inspect `standard.text` and `filtered.text` in `ap demo --json`. Use `ap demo --sample` to see the original log.

The default report is the starting point. To compare it with the rule on one run, use `ap sieve run --compare builtin:cargo-pytest-sieve -- cargo test`. In v3.0.1 the comparison falls back to the default report if the rule drops a recognized panic reason such as `Checking cart limit`. [Replay the fix](docs/REPLAY.md#check-the-fix-before-comparing-speed).

Use `--keep` to require specific text in the shorter candidate. Windows PowerShell 5.1 can change piped bytes. [Replay both decisions](docs/REPLAY.md#compare-two-digests-on-a-single-run) and check the original with `ap sieve peek`.

</details>

<details>
<summary>Explore code and documents</summary>

- `ap atlas impact calculate_total` lists candidate callers and tests before you change a function.
- `ap read brief.docx sales.xlsx orders.csv` reads Word, Excel and CSV in one call.
- [Preview an edit, verify the file and hand it off](docs/REPLAY.md#preview-an-edit-and-hand-it-off) with v3.0.1.

</details>

## Make the improvement reusable

Model builders improve the model. We improve the environment it works in and the steps it takes. We call this **process RSI** (recursive self-improvement).

**Did the report miss an error?** [Share a small reproducer](https://github.com/xgbtxy/ap/issues/new/choose) with synthetic input, the missing line and the ap version. Leave out private logs, session text and machine details. We welcome [pull requests](CONTRIBUTING.md) that keep the failure visible and test a similar case where the rule should stay inactive.

<details>
<summary>Build and test a rule for a tool you use</summary>

Feed one input to the old and new rules, check which diagnostics survive and reuse the better result. You choose what to keep. Model weights stay unchanged.

| Layer | Where to start | How to check it |
|---|---|---|
| Execution | Run a command with `ap exec`, map code with `ap atlas`, restore edits with snapshots using `ap undo` | [Read a UTF-8 file in Windows PowerShell](docs/REPLAY.md#read-a-utf-8-file-in-windows-powershell) and check both content and exit code |
| Harness × model | Start with `ap mcp --profile core`. Explore [Codex](mods/harnesses/codex/), [Antigravity](mods/harnesses/antigravity/), [Pi](docs/PI_RUNTIME.md) + [DeepSeek](mods/packs/deepseek/), [other harnesses](mods/harnesses/) and [model presets](mods/packs/) | Set `AP_HARNESS` and `AP_MODEL_FAMILY` in your launcher. `ap gain --observed` groups recorded calls by these caller-supplied labels |
| Everyday tools | Write a [tool rule](mods/tools/) for Git, a build or your team's CLI. Exercise positive and negative cases with `ap mod verify` | Use `--compare` and check how often the rule wins and how many extra bytes it saves. Omit the flag to turn it off |

[Try the Git rule](mods/tools/git-compact/) from a source checkout. Installation writes to the current directory's `.ap` folder. Only explicitly selected rules run.

```sh
ap mod verify --all
ap mod install mods/tools/git-compact
ap sieve run --compare git-compact -- git status --short --untracked-files=all
```

</details>

## Integration and guides

The CLI needs no initialization. See [DeepSeek Harness setup](docs/PLAYBOOK.md#deepseek-harness) or [check the active build](docs/REPLAY.md#check-the-active-build).

`ap init` writes files. In a project, selecting an agent or having existing client files can update MCP configuration even without `--with-mcp`. Read `ap init --help` and try it in an empty directory first.

- [Replay, measurement and rollback](docs/REPLAY.md) · [Historical benchmarks](docs/BENCHMARKS.md)
- [Process RSI and Mod specification](docs/PROCESS_RSI_SPEC.md) · [Architecture](docs/ARCHITECTURE.md) · [Maintainer contract](AGENTS.md) · [Changelog](CHANGELOG.md)
- MCP Registry `io.github.xgbtxy/ap` · [Container](https://github.com/xgbtxy/ap/pkgs/container/ap) `docker run -i --rm ghcr.io/xgbtxy/ap:3.0.1` · [Other installation options](docs/REPLAY.md#other-installation-options)

[MIT licensed](LICENSE). All features above are free to use. The optional commercial Pro Rulepack documented separately is distributed independently.

Community · [LINUX DO](https://linux.do/)
