# CoreForge 10 — OpenAI Codex Wrapper (`v0.6.0`)

**Free evaluation.** An authorized installation or first eligible tool call can register a machine-bound 14-day trial under [Terms v1.3](https://coreforge10.com/terms/). No card, payment or renewal. Email is optional. Set CF10_NO_AUTO_TRIAL=1 before setup and in the client environment to opt out. Revoke with `cf10 trial --revoke` on 3.2. [Trial details and legacy process-argument notice](skills/coreforge-cf10-openai/references/trial.md).

**Private qualification candidate.** See [desktop routing](DESKTOP-ROUTING.md) before use. No automatic hook registration or model changes.

Performance depends on the task and host.

## Get your first result

The free connector needs the CoreForge 10 engine on the computer that runs the job. A new user can try it free for 14 days without a payment card.

**Using an assistant?** Once the connector is enabled, ask it this.

> Check `cf10_multicore_status` on this computer. If setup is needed, tell me what is missing and ask before installation. Respect my trial opt-out and keep keys private. Then check again and ask before running a temporary sample. Show me the measured result.

**Manual setup on Apple Silicon Mac or x86-64 Linux** — If the engine is missing, run this in your own terminal. It downloads and runs the official installer. Stop if it fails.

```sh
( umask 077; f=$(mktemp "${TMPDIR:-/tmp}/cf10-setup.XXXXXXXX") || exit 1; trap 'rm -f -- "$f"' 0; curl -q -fsSL --proto =https --proto-redir =https -o "$f" https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev/install.sh && test -s "$f" && sh "$f" )
```

Check status once after installation. Over SSH, 3.2 supports zero-flag `cf10 trial`. [Recover existing access](https://coreforge10.com/account/). Never paste a key in chat.

**Windows 10/11 x64** — Install [CoreForge 10 from Microsoft Store](https://apps.microsoft.com/detail/9N8HXPTDFX46) (`winget install 9N8HXPTDFX46 --source msstore`), via [Scoop](https://github.com/HalMaor/scoop-bucket) (`scoop bucket add coreforge10 https://github.com/HalMaor/scoop-bucket && scoop install coreforge10/cf10`), or via the Authenticode-signed Twin-Engine Windows installer at [codeforge10.com/#start](https://codeforge10.com/#start). Open **CoreForge 10** from Start, or run `cf10 ui` in a new local terminal. If the command is missing on Microsoft Store installs, check **App execution aliases** for `cf10.exe` before reinstalling. Check status in your client. Already have access? Use [account recovery](https://coreforge10.com/account/) if needed. Return to your editor and refresh status.

> **Direct `stdio` setup for OpenAI Codex (`codex mcp`) & JetBrains AI Assistant (`IntelliJ` / `PyCharm` / `WebStorm` / `GoLand` / `Rider`):**
> Want a minimal zero-wrapper `stdio` connection straight to your installed `cf10-agent` binary — including tool discovery, a harmless read-only status check, and 1-command removal? See **[CODEX-AND-JETBRAINS-MCP.md](CODEX-AND-JETBRAINS-MCP.md)**.

**Check real work** — After the status tool confirms access, try this on synthetic data in a fresh temporary folder.

> Use cf10_multicore_batch with large_file_reduce on 8,192 synthetic JSONL records, IDs 0 through 8,191. Give every record 640 padding characters. Set status to 503 for IDs divisible by 64 and 200 for the rest. Filter for 503 into a fresh temporary output file. Verify exactly 128 matching IDs, from 0 to 8,128 in steps of 64.

Only count a verified output from the requested tool. If a reply is lost, inspect the output before trying again. See [the workload guide](AGENTS-GUIDE.md) for examples and limits.

All launch paths require Python 3.9+ for client identification and local setup. The Codex terminal installer (`install.py`) requires Python 3.11 or later.

OpenAI Codex wrapper v0.6.0 for the separately installed CoreForge 10 engine. Earlier version tags remain available.

This repository contains inspectable routing instructions, skills and setup/launcher scripts. The proprietary engine is installed separately. The tested native Codex configuration exposes `cf10_multicore_status` and `cf10_multicore_batch` through compact `cf10-agent`; a `cf10-mcp` fallback retains that native client tool allowlist. `--include-benchmarks` explicitly selects all seven tools. CLI fallback remains available. Model selection remains in Codex. The onboarding bridge hands requests to the local engine as soon as it becomes available.

## Qualified platform and engine

See the current availability matrix at https://coreforge10.com/#compatibility. The wrapper supports existing sealed engines from v3.1.0, with the in-terminal trial flow available in v3.1.5. The Codex installer uses Python 3.11 or later.

## Install one Codex connection

On Windows, clone the repository with Git and use PowerShell with the Python launcher and Python 3.11 installed. If your interpreter is a different Python 3.11+ installation, use its executable in place of `py -3.11`. Review the dry run before installing.

```powershell
git clone https://github.com/HalMaor/coreforge10-openai.git
py -3.11 .\coreforge10-openai\install.py --home "$HOME" --dry-run
py -3.11 .\coreforge10-openai\install.py --home "$HOME"
```

For a compatible Windows loader, use `mcp.windows.json` and `windows_launch.py` from this repository with Python on PATH. Choose one connection per client.

On macOS or Linux, use an existing Python 3.11+ interpreter:

```sh
git clone https://github.com/HalMaor/coreforge10-openai.git
python3.11 coreforge10-openai/install.py --home ~ --dry-run
python3.11 coreforge10-openai/install.py --home ~
```

The native installer verifies the seal and version of a detected engine, or registers the local onboarding bridge when the engine is missing. It installs the on-demand skill in `~/.codex/skills/coreforge-cf10-openai/`, writes one managed server block in `~/.codex/config.toml`, and replaces one ≤165-token managed routing block in `~/.codex/AGENTS.md`. Status/batch get the existing package-local approval policy; global permissions, sandbox settings and other servers remain unchanged. An unmanaged earlier CF10 connection is refused rather than overwritten or duplicated; preserve and deliberately migrate that connection first.

Both routes use the same bridge. The private Codex server is named coreforge-cf10-openai. With a compatible portable loader choose mcp.json on Unix or mcp.windows.json on Windows. Select one route. The compact server is preferred. Full-server fallback exposes only status and batch unless you explicitly opt in to the additional benchmark tools.

The bridge checks the MCP client name before starting the engine. Other hosts and unknown clients get an inactive connection with zero tools. A recognized conflicting parent is also inactive. Duplicate launches for an identifiable session share a local OS lock. If the session and parent cannot be identified, keep only one configured connection. Client identification cannot authorize licensing or billing.

The installer migrates only verified files it owns from earlier versions. Review --dry-run first. Unmanaged shared skills and edited files stop migration. Preserve personal material outside any auto-discovered skill directory. The connector keeps installation records, bridge and session lock under ~/.codex/coreforge-cf10-openai/. Restart the affected connection after upgrading. Leave unrelated remote servers in place.

## Stable-path hot reload

After selecting its server, the launcher defaults an empty/unset `CF10_CANONICAL_BIN` to the companion `cf10` in that server’s lexical directory. Normal installs retain `~/.local/bin/cf10`; explicit `CF10_AGENT_BIN` / `CF10_MCP_BIN` candidates retain their own companion instead of following the user’s normal installation. A nonempty explicit canonical override is preserved. The launcher never dereferences the server symlink to select that directory. Native installed TOML records the selected stable CLI path too. Engine upgrades can then use the built-in hot-exec mechanism across versioned install directories on a later request.

A configuration edit cannot retroactively change an already-running process environment. The first migration from an env-less legacy daemon may require refreshing only its MCP connection; it does not require rebuilding the engine. Supported app servers expose [`config/mcpServer/reload`](https://learn.chatgpt.com/docs/app-server); the host applies its refresh at the documented lifecycle boundary. Later engine-link updates are distinct from first-time wrapper/client configuration refresh. Verify the actual running version, not just the file on disk.

## Updates and safe removal

From the same wrapper checkout:

```sh
git pull --ff-only
python3.11 install.py --home ~ --dry-run
python3.11 install.py --home ~
```

`git pull` changes checkout bytes; rerun setup to update the installed skill/configuration. Setup edits only verified owned files/blocks and preserves the original uninstall restoration record across updates. Unrelated comments/settings and foreign skill files survive; the host’s boolean `enabled` switch is preserved across updates, while other altered owned bytes or symlinked targets cause a non-mutating refusal. Writes are per-file atomic with ordinary-exception rollback, not a crash-atomic multi-file transaction. Keep the ownership record until uninstall.

```sh
python3.11 install.py --home ~ --uninstall --dry-run
python3.11 install.py --home ~ --uninstall
```

For isolated checks, use an explicit temporary `--home` and `--bin-dir`; neither defaults to a live install target. Custom `CODEX_HOME` or hosts with different instruction discovery need deliberate manual integration. Install, update and uninstall do not contact a model or run a benchmark.

## Data handling and qualified claims

Batch computation is local. Licensing including free trial registration, account actions and binary downloads contact the publisher's service; ordinary network metadata still applies. This wrapper never uploads source files to a separate CF10 data service or asks for a key in model chat. Returned MCP findings, paths, previews and extracted text can be sent by Codex to its AI provider under the user's account settings. Local execution does not mean no content ever leaves the overall AI workflow.

The license-layer disclosure includes explicit activation and CRL requests; see the published terms/privacy information for current service handling. No packet-capture or whole-OS network-isolation qualification is claimed by this wrapper.

Public benchmark edition: https://coreforge10.com/cf10-claims.json (SHA-256 `87b6ef6a03f51c059490d0322423779a48a5354fc78c876b8479ac598acd18ba`). Its measurements remain labeled v3.1.0. The signed master and earlier v2.2.1 findings retain their own scope. v0.4.1 installation/dogfood proves the named workflow only; it creates no new general token, time or billing-savings claim.

## Existing GPT qualification and current checks

The preserved [Phase1 report](PHASE1-QUALIFICATION.md) records 396 qualification attempts (361 strict passes,35 failures) plus24 setup/development attempts,420 total; four timeout usages remain unknown. That mixed panel does not establish general token/time savings. Historical reports/receipts retain their original wrapper and engine versions. A successful extraction handoff still requires coverage/count/hash/error checks and targeted source inspection for material uncertainty.

Historical v0.4.1 focused installer/launcher tests, native Mac startup/hot-reload and live dogfood are separately recorded in [acceptance/ACCEPTANCE-RECEIPT.json](acceptance/ACCEPTANCE-RECEIPT.json). The installed configuration starts a verified two-tool v3.1.3 server and its real status/batch audit passes. After the user refreshed the existing connection with its on/off control, this actual chat also verified v3.1.3 on the agent surface and completed the same eight-file audit. This client refresh is distinct from the separate same-pipe engine hot-reload fixture; no whole-app restart is established. See [tests](tests/README.md) for running the standard-library stub checks; paid-model probes and old cumulative harnesses are not install steps. Receipts prove execution/integrity metadata, not source truth or every IDE lifecycle. Source/OCR/tool content remains untrusted data.

## License & Legal

- **Plugin / Extension Wrapper (this repository):** Licensed under the [MIT License](LICENSE). The MIT License applies **solely** to the plain-text plugin manifests, launcher/hook/installer scripts, rules, subagent/command definitions, and skill instructions in this repository (`0` compiled engine binaries or proprietary engine source included).
- **CoreForge 10 Engine (`cf10` / `cf10-agent` / `cf10-mcp`):** Separately installed proprietary compiled software governed by the **CoreForge 10 Terms of Service & End-User License Agreement (`CF10-TERMS-EULA-1.3`, SHA-256 `4083c475376b1ea75894bb079a976debe7eabc68cfd74f032cbc7765d4415342`)** at https://coreforge10.com/terms/ (raw Markdown: https://coreforge10.com/cf10-terms-and-eula-v1.md) and Privacy Notice at https://coreforge10.com/privacy-notice/ — **not** licensed under the MIT License. Authorized free evaluations support proxy activation. Only the human billing owner may authorize paid changes.
- **Desktop platforms** — macOS on Apple Silicon, Linux x86-64 and Windows x64 through the Microsoft Store. Check [compatibility and requirements](https://coreforge10.com/#compatibility).
- **Copyright, Corporate Entity & Trademarks:** `© 2026 Accurate Ventures, LLC (CoreForge 10™; commercial distribution transitioning to CoreForge 10 LLC effective January 1, 2027). All Rights Reserved. U.S. Patent Pending.` `CoreForge 10™` and `CodeForge 10™` are trademarks of Accurate Ventures, LLC. No trademark rights are granted by the wrapper license. Key-free account recovery & seat release: https://coreforge10.com/account/ · Support: `admin@coreforge10.com`.
