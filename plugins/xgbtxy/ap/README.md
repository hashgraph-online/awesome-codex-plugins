# ap · Agent Primitives

[简体中文](README.zh-CN.md) · [Windows demo](#try-it-offline) · [Roadmap](#one-pc-many-agents) · [Codex](docs/PLAYBOOK.md#codex) · [Antigravity](docs/PLAYBOOK.md#antigravity) · [Pi&nbsp;+&nbsp;DeepSeek](docs/PLAYBOOK.md#pi--deepseek)

**Turn any Windows PC into a better computer for AI agents.**

Yesterday you helped Codex get Chinese text through a Windows terminal intact. Today Pi hits the same problem in another project. Why should you have to explain the fix twice?

ap is open-source software for the PC you already own. Our idea of an **Agent PC** is a Windows machine where a fix you verify with one agent can help the next one, even when you switch models.

## v3.1.0 · Resume a failing test in a new session

Shipping is free on orders of 50 or more. A customer spends exactly 50 and still pays 5 for shipping. One agent sees the test fail. The next one needs to find the line to change.

In the first session, run `ap check -- python -B -m unittest test_shipping`. Open the same project directory on the same PC in another session and look up the first failure.

```powershell
ap orient . --failure 1
```

The example shows `AssertionError: 5 != 0`, the test calling `shipping(50)` and the implementation checking `total > 50`. The comparison needs an equals sign. [Try the example with two temporary files](docs/CHECK.md#try-a-handoff).

Lookup does not run tests. Failure numbers currently work with Python unittest records that identify the full test name. ap rejects expired results and changes to watched inputs. Inspect the original output locally with `ap check last --raw`. Rerun the full suite after the fix.

| What the agent needs | Where to start |
| --- | --- |
| Find code, tests and proposed commands for a function | [`ap orient . --task "shipping" --json`](docs/PROCESS_RSI_SPEC.md#task-oriented-code-lookup) |
| Choose a Python interpreter with the required modules | [`ap exec --py-modules`](docs/PLAYBOOK.md) |
| Check Chinese text, nested values and arrays written by PowerShell | [`ap compat`](docs/COMPAT.md) |

Which setup problem keeps slowing your agent down? [Open an issue](https://github.com/xgbtxy/ap/issues) with a small example or [send a PR](CONTRIBUTING.md). Use synthetic data in place of private logs.

## Try it offline

[Download for Windows x64](https://github.com/xgbtxy/ap/releases/download/v3.1.0/ap-x86_64-pc-windows-msvc.zip) · [Checksums and other builds](#try-it-with-my-agent)

Unzip the file and open PowerShell in that folder. No API key, agent setup or real project needed.

```powershell
.\ap.exe demo
```

**Have Python on your PATH?** Run `.\ap.exe demo --python`. The demo deliberately sets the child process to `cp1252` and asks Python to print `交付成功`. The direct run fails. With `ap exec`, the demo checks both the exit code and the exact Chinese text. Your system encoding stays the same.

## One PC, many agents

*A workflow we want to support.* Imagine asking an agent to check a browser export against an Excel workbook. Both totals are 26. Two rows have swapped quantities, so a report that says “everything matches” is wrong.

1. **Check what this task can use.** Within the permissions you grant, find out which apps, file formats and interfaces (CLI, API or MCP) are available. A browser, Office, an IDE and the terminal can all be part of one job. Check CPU, GPU, memory or local model availability only when it affects the choice.
2. **Reuse the best tool for each step.** We could use Playwright to download the file, DuckDB to compare rows by ID and the model to explain the differences. Try existing open-source and Windows tools before writing new code.
3. **Check the result independently.** Use a known answer to catch the swapped rows. Test a second file where only the order changed. It should pass. Start with read-only access, preview edits and ask before irreversible actions.
4. **Keep the method on this PC.** If Codex missed the swap, save the improved check and its limits. Try it on a fresh project before suggesting it to Pi. Files, conversations, credentials and permissions stay with the original task.
5. **Retest after upgrades.** If a new model or the native tool does just as well on its own, retire the rule. Keep the test.

We call this **process RSI** (recursive self-improvement). A missed error becomes a test. The test changes how ap chooses a method next time. Model weights stay unchanged.

The same principle applies to ap's own tools. If RTK preserves the evidence an agent needs at a lower cost on a particular task, we'd want ap to recommend RTK.

## What you can verify today

<details>
<summary>Find the swapped quantities with v3.1.0, using just two CSV files</summary>

Open PowerShell in a fresh folder with only `ap.exe`. This creates two small files and compares the quantities for each ID. You supply the reference and choose the check yourself.

```powershell
& {
    New-Item ap-ref.csv -ItemType File -Value "id,qty`nA,12`nB,14" -ErrorAction Stop | Out-Null
    New-Item ap-out.csv -ItemType File -Value "id,qty`nA,14`nB,12" -ErrorAction Stop | Out-Null
    $sql = 'SELECT e.id, e.qty AS expected, x.qty AS actual FROM e JOIN x ON e.id=x.id WHERE e.qty <> x.qty'
    .\ap.exe query -f e=ap-ref.csv -f x=ap-out.csv $sql
}
```

Expect two differences, A (12 vs 14) and B (14 vs 12). For the control, rerun in a fresh folder with `ap.exe`, changing `A,14` and `B,12` in the second file to `B,14` and `A,12`. Expect zero differences. This query assumes both files contain the same unique IDs. It does not check for missing or duplicate rows.

</details>

**Run your tests once.** ap gives your agent the errors first and saves the full log locally. The agent can fetch nearby lines without rerunning the suite.

The [sample log](mods/tools/cargo-pytest-sieve/fixtures/before.txt) has two failures. Its last 655 bytes show the Python assertion but miss the Rust error. The built-in Cargo/pytest rule fits **both failures in 655 bytes**.

[![Last 655 bytes versus the ap rule. Both show that Python got 503 instead of 200. Only the rule shows that Rust waited 8200 ms against a 5000 ms cap.](assets/failure-lines.svg)](docs/REPLAY.md#what-gets-lost-at-the-end-of-the-log)

**2,641 → 655 bytes** with the rule, a **75.2%** reduction on this sample. The default report keeps both errors in 762 bytes with log line numbers. [Check the results](docs/REPLAY.md#two-local-experiments).

## Try it with my agent

Unpack the [v3.1.0 release](https://github.com/xgbtxy/ap/releases/tag/v3.1.0) for your platform. The single executable runs without Rust.

[Windows x64](https://github.com/xgbtxy/ap/releases/download/v3.1.0/ap-x86_64-pc-windows-msvc.zip) · Linux [x64](https://github.com/xgbtxy/ap/releases/download/v3.1.0/ap-x86_64-unknown-linux-musl.tar.gz) / [ARM64](https://github.com/xgbtxy/ap/releases/download/v3.1.0/ap-aarch64-unknown-linux-gnu.tar.gz) · macOS [Apple Silicon](https://github.com/xgbtxy/ap/releases/download/v3.1.0/ap-aarch64-apple-darwin.tar.gz) / [Intel](https://github.com/xgbtxy/ap/releases/download/v3.1.0/ap-x86_64-apple-darwin.tar.gz) · [SHA256SUMS](https://github.com/xgbtxy/ap/releases/download/v3.1.0/SHA256SUMS)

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

[Inspect recorded calls](docs/REPLAY.md#inspect-actual-use) with `ap gain --observed --since-hours 24`. v3.1.0 also [separates time waiting for a command from processing its output](docs/REPLAY.md#where-did-the-time-go).

### How we plan to test an Agent PC

On the same Windows PC, hold the agent, model, permissions and budget fixed. Run unseen coding, file and browser tasks three ways, resetting the workspace and starting a fresh session each time.

| Run | What it tells us |
|---|---|
| Without ap | What can the agent already do with the tools on this PC? |
| With a fresh copy of ap | What does installing ap add on day one? |
| With ap and verified methods from other projects | Does experience transfer to a task the agent has never seen? |

The main score is the **share of tasks that pass independent checks without human help**. Count incorrect work marked complete, interventions, retries and elapsed time separately. Repeat after a model or software update. Publish versions and reproducible cases, including wins for native tools and rules we retired.

<details>
<summary>Historical agent comparisons · 15 Windows tasks with paired times</summary>

The median reduction in task time was **15.8%** across the [15 timed comparisons](docs/BENCHMARKS.md). They span several earlier versions and different tasks. They cannot predict a v3.1.0 speedup.

On one app build, Codex used **23 → 9 calls** and finished 100.7 seconds sooner. Both runs passed 6/6 checks. On a separate full-stack upgrade, Pi + DeepSeek went from 483 to 271.5 seconds. Both runs passed 8/8 checks.

[![Historical Codex app build. Time fell from 345.3 to 244.6 seconds and tool calls from 23 to 9. Both runs passed 6/6 checks.](assets/codex-task.svg)](docs/BENCHMARKS.md)

</details>

<details>
<summary>Try the shorter rule on a real command</summary>

Inspect `standard.text` and `filtered.text` in `ap demo --json`. Use `ap demo --sample` to see the original log.

The default report is the starting point. To compare it with the rule on one run, use `ap sieve run --compare builtin:cargo-pytest-sieve -- cargo test`. In v3.1.0 the comparison falls back to the default report if the rule drops a recognized panic reason such as `Checking cart limit`. [Replay the fix](docs/REPLAY.md#check-the-fix-before-comparing-speed).

Use `--keep` to require specific text in the shorter candidate. Windows PowerShell 5.1 can change piped bytes. [Replay both decisions](docs/REPLAY.md#compare-two-digests-on-a-single-run) and check the original with `ap sieve peek`.

</details>

<details>
<summary>Explore code and documents</summary>

- `ap atlas impact calculate_total` lists candidate callers and tests before you change a function.
- `ap read brief.docx sales.xlsx orders.csv` reads Word, Excel and CSV in one call.
- [Preview an edit, verify the file and hand it off](docs/REPLAY.md#preview-an-edit-and-hand-it-off) with v3.1.0.

</details>

## Make the improvement reusable

**Where do you still have to take over on Windows?** [Tell us which step](https://github.com/xgbtxy/ap/issues/new?template=windows-feedback.yml) and how you would check the result. A suggestion is enough. If you can reproduce it, use invented data and include the tool versions. Leave out private logs, conversations and machine details.

[Pull requests](CONTRIBUTING.md) are welcome. A small failing example, an independent check or an adapter for an existing open-source tool all help. For a new rule, include a similar case where it should stay out of the way.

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
- MCP Registry `io.github.xgbtxy/ap` · [Container](https://github.com/xgbtxy/ap/pkgs/container/ap) `docker run -i --rm ghcr.io/xgbtxy/ap:3.1.0` · [Other installation options](docs/REPLAY.md#other-installation-options)

[MIT licensed](LICENSE). All features above are free to use. The optional commercial Pro Rulepack documented separately is distributed independently.

Community · [LINUX DO](https://linux.do/)
