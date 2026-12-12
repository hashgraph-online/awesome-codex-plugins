<img src="./assets/logo.svg" width="52" alt="ap">

# ap · Help coding agents spend less time rerunning commands on Windows

**English** · [简体中文](README.zh-CN.md) · [Releases](https://github.com/xgbtxy/ap/releases) · [Contribute](CONTRIBUTING.md)

Your agent fixes a Rust test and runs the suite again. Only then does it spot a Python failure that was in the same log all along.

We found that exact problem in one of our own fixtures. The first thing you can do with `ap` is check the digest yourself.

## Try it without configuring an agent

```powershell
ap demo
```

This page describes a **v3 development preview**. If your installed `ap --help` does not list `demo`, run `cargo run --locked --bin ap -- demo` from the root of this branch. The stable installer may ship a different version. Examples below use the preview binary.

The command replays the same [67-line synthetic log](mods/tools/cargo-pytest-sieve/fixtures/before.txt) through two local paths. Here is one Windows run.

| Result | Output bytes | Failed test names | Location and assertion | Original archive |
|---|---:|---:|---|---|
| Raw log | 2,641 | 2 | Both | Input |
| Standard digest | 716 | 2 | Both | Byte-for-byte match |
| Explicit tool Mod | 655 | 2 | Both | Byte-for-byte match |

The byte counts include the archive footer. Replay checks both failure names, the source location, the assertion and the standard digest's failure count. A failed check returns exit code 1. Temporary files are cleaned up. The demo installs no hooks, reads no chat history and makes no model calls. This experiment measures neither model retries nor billing.

```powershell
ap demo --html | Set-Content -Encoding utf8 report.html
ap demo --python
ap demo --json
```

The second command also runs Python from PATH with an explicit cp1252 output environment. It compares a direct run with the same script through `ap exec`. Your system encoding stays unchanged.

## Use it on a real task

```powershell
ap sieve run -- cargo test
ap sieve run --mod builtin:cargo-pytest-sieve -- python -m pytest -v
ap gain --observed --since-hours 24
```

- `run` runs the child once and forwards its exit code. Replace ID in `ap sieve peek ID --lines 40:70` with the archive ID from the footer.
- For existing logs, try `Get-Content -Raw build.log | ap sieve pipe`. Use UTF-8 text. A pipe receives the input text without the upstream process status.
- Raw logs are archived locally. For private work, set `SIEVE_HOME` to a separate directory outside version control. Keep sensitive logs out of public reproductions.

## Connect your agent

Start with `ap doctor --json`. Direct CLI use needs no setup. `ap init` can write rules and skills. Hooks and MCP have separate switches. Inspect `ap init --help` before choosing them.

| Harness | First check |
|---|---|
| [Pi](docs/PI_RUNTIME.md) | Check the extension version and try a path with hyphens. |
| [Codex](mods/harnesses/codex/) | Check whether the command actually ran through ap after you connected MCP. |
| [Antigravity](mods/harnesses/antigravity/) | Identify the active hook before attributing a fix to this package. |

Configuration, invocation and task completion are different observations. For grouped measurements have the launcher set `AP_HARNESS` and `AP_MODEL_FAMILY` on the ap child process. Older unlabeled records stay `unattributed`. See the [usage and rollback guide](docs/REPLAY.md).

## Contribute a reproducible failure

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
- **License**: [MIT](./LICENSE)
