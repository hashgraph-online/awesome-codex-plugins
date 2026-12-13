<img src="./assets/logo.svg" width="52" alt="ap">

# ap · Help coding agents spend less time rerunning commands on Windows

**English** · [简体中文](README.zh-CN.md) · [Releases](https://github.com/xgbtxy/ap/releases) · [Contribute](CONTRIBUTING.md)

On Windows, a coding agent can trip over a Unicode error or rerun a suite because it missed a failure in a long log. ap is a local CLI that helps Codex, Pi and Antigravity handle text encoding and pick out failed tests and source locations.

One of our fixtures had a Rust failure and a Python failure. The digest only showed the Rust one. Replay the same input to check that both are visible now.

## Try it without configuring an agent

[Download the portable Windows x64 preview 3.0.0-rc.1](https://github.com/xgbtxy/ap/releases/download/windows-preview-3.0.0-rc.1/ap-x86_64-pc-windows-msvc.zip) · [Checksums and source](https://github.com/xgbtxy/ap/releases/tag/windows-preview-3.0.0-rc.1)

Extract the zip into an empty folder. Open PowerShell there and run the command below. You can skip Rust, PATH changes and `ap init`.

```powershell
.\ap.exe demo
```

The stable installer may still provide a version without `demo`. In the extracted folder, use `.\ap.exe` wherever the examples say `ap`. To build from source, run `cargo run --locked --bin ap -- demo` at the repository root.

The command replays the same [67-line synthetic log](mods/tools/cargo-pytest-sieve/fixtures/before.txt) through two local paths. Here is one Windows run.

| Result | Output bytes | Failed test names | Location and assertion | Original archive |
|---|---:|---:|---|---|
| Raw log | 2,641 | 2 | Both | Input |
| Standard digest | 762 | 2 | Both | Byte-for-byte match |
| Explicit tool Mod | 655 | 2 | Both | Byte-for-byte match |

The byte counts include the archive footer. Replay checks both failure names, the source location, the assertion and the standard digest's failure count. A failed check returns exit code 1. Temporary files are cleaned up. The demo installs no hooks, reads no chat history and makes no model calls. This experiment measures neither model retries nor billing.

```powershell
cmd.exe /d /c ".\ap.exe demo --html > local-report.html"
.\ap.exe demo --python
.\ap.exe demo --json
```

The second command also runs Python from PATH with an explicit cp1252 output environment. It compares a direct run with the same script through `ap exec`. Your system encoding stays unchanged.

For a quick look, open `report.html` from the zip. It records a build-time replay. For the result on your own machine, open `local-report.html`.

## Use it on a real task

```powershell
ap sieve run -- cargo test
ap sieve run --mod builtin:cargo-pytest-sieve -- python -m pytest -v
ap gain --observed --since-hours 24
```

- `run` runs the child once and forwards its exit code. Replace ID in `ap sieve peek ID --lines 40:70` with the archive ID from the footer.
- For an existing UTF-8 log on Windows, try `cmd.exe /d /c "ap sieve pipe < build.log"` to avoid losing Unicode in Windows PowerShell 5.1. A pipe receives the input text without the upstream process status.
- Raw logs are archived locally. For private work, set `SIEVE_HOME` to a separate directory outside version control. Keep sensitive logs out of public reproductions.

## Connect your agent

Start with `ap doctor --json`. If you have several copies, [check which build runs](docs/REPLAY.md#check-the-active-build) before changing settings. Direct CLI use needs no setup. `ap init` can write rules and skills. Hooks and MCP have separate switches. Inspect `ap init --help` before choosing them.

| Harness | First check |
|---|---|
| [Pi](docs/PI_RUNTIME.md) | Check the extension version and try a path with hyphens. |
| [Codex](mods/harnesses/codex/) | Check whether the command actually ran through ap after you connected MCP. |
| [Antigravity](mods/harnesses/antigravity/) | Identify the active hook before attributing a fix to this package. |

Configuration, invocation and task completion are different observations. For grouped measurements have the launcher set `AP_HARNESS` and `AP_MODEL_FAMILY` on the ap child process. Older unlabeled records stay `unattributed`. See the [usage and rollback guide](docs/REPLAY.md).

## Contribute a reproducible failure

What should ap tackle next? [Tell us which step got in your way](https://github.com/xgbtxy/ap/issues/new?template=windows-feedback.yml) or send a PR. A small test that reproduces a problem is a useful contribution on its own.

- **Adjacent pytest failures**. [Compare the preview and the fix on main](docs/REPLAY.md#pytest) using the same two assertions.
- **Unicode in pipelines**. Test a Chinese test name in Windows PowerShell 5.1 and PowerShell 7 and compare the input bytes with the archive.
- **Pester 5**. Add a synthetic transcript to a [tool Mod](mods/tools/). Filter repetitive successes while keeping the failed test name, expected and actual values, and line number.

Community link · [LINUX DO](https://linux.do/)

From the repository root, install a local filter. Installation verifies and copies the files. The explicit `--mod` flag selects it for one call. Omit the flag to return to the standard path.

```powershell
ap mod install mods/tools/cargo-pytest-sieve
Get-Content -Raw mods/tools/cargo-pytest-sieve/fixtures/before.txt | ap sieve pipe --mod cargo-pytest-sieve --json
```

Look for `"mode": "mod:cargo-pytest-sieve"` in the result. When a transform has no effect, exceeds the budget or drops protected signals, ap falls back to its standard path. Check `rendered` for the fallback reason.

**A useful contribution can start with three things.** Write a synthetic input, list the details that must survive and add a lookalike that should remain unchanged. Leave real sessions, client files and machine identifiers out of the submission. See the [contribution guide](CONTRIBUTING.md).

<details>
<summary><strong>More install options (Scoop, Homebrew, Docker, Official MCP Registry, Antigravity Plugin)</strong></summary>

- **Scoop (Windows):** `scoop bucket add xgbtxy-ap https://github.com/xgbtxy/ap && scoop install xgbtxy-ap/ap`
- **Homebrew (macOS/Linux):** `brew tap xgbtxy/ap https://github.com/xgbtxy/ap && brew install ap`
- **Docker / GHCR MCP (`linux/amd64` + `linux/arm64`):** `docker run -i --rm ghcr.io/xgbtxy/ap:latest`
- **Official MCP Registry:** `io.github.xgbtxy/ap` ([Glama](https://glama.ai/mcp/servers/xgbtxy/ap))
- **Antigravity Plugin:** run [`plugin/install.ps1`](./plugin/install.ps1) or [`plugin/install.sh`](./plugin/install.sh) from [`plugin/plugin.json`](./plugin/plugin.json)

</details>

## Deep Specs & Guides

| Guide | Audience & Purpose |
| :--- | :--- |
| [**`docs/PROCESS_RSI_SPEC.md`**](./docs/PROCESS_RSI_SPEC.md) · [中文](./docs/PROCESS_RSI_SPEC.zh-CN.md) | `ap relay`, `ap gain`, `ap mine`, full `ap-mod.toml` v1 schema, verification thresholds & PR Judge |
| [**`docs/ARCHITECTURE.md`**](./docs/ARCHITECTURE.md) · [中文](./docs/ARCHITECTURE.zh-CN.md) | 3-Layer Kernel, 7 isolated `crates/ap-*` + `ap-winjob`/`ap-hook`, 39 MCP tools & `ap scan` |
| [**`docs/BENCHMARKS.md`**](./docs/BENCHMARKS.md) | Full 17-row Windows 11 end-to-end A/B table + `ap mod verify --all` showcase gates |
| [**`AGENTS.md`**](./AGENTS.md) | Repo operating contract & mandatory CI gates for coding agents |
| [**`docs/PLAYBOOK.md`**](./docs/PLAYBOOK.md) · [中文](./docs/PLAYBOOK.zh-CN.md) | Everyday CLI & MCP recipes across 15+ agents |
| [**`docs/SECURITY_SCANNER.md`**](./docs/SECURITY_SCANNER.md) | Zero-token SAST, PQC CBOM, EU CRA packs & Pro Rulepack (`--rulepack`) |
| [**`CONTRIBUTING.md`**](./CONTRIBUTING.md) · [中文](./CONTRIBUTING.zh-CN.md) | 4-Source Recursive co-maintenance & PR workflow |

---

## Privacy & License

- **100% Local & Zero Upload**: `ap gain`, `ap mine`, `ap scan`, and `ap mod verify` run strictly offline on your machine. No prompts, code, host paths, or secrets leave your workstation.
- **License**: [MIT](./LICENSE). You can build the CLI and replay above from this repository. The commercial Pro Rulepack mentioned in the docs is an optional external data pack. This preview ships without it and the demo requires no purchase.
