# Security

<!-- krouter-status:start (source: docs/STATUS.md; run scripts/sync_status.py) -->
> **Current status of `main` (latest release v4.0.3, 2027-01-01).** One-line installs get the latest release;
> anything under "Unreleased" in CHANGELOG.md is on `main` only. Concise agent evaluation card:
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> Full tables & negative runs: [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
> - **Single 100%-offline architecture (`v4.0.3`, 0 API keys, 0 write-time LLM tokens):** Plain Markdown in Git +
>   SQLite FTS5 + vault link graph + local semantic recall (`krouter semantic setup`) + managed loopback
>   **`KRouter-Gate-2B`** (`krouter gate enable-2b`, or `--cpu` compact mode for no-GPU servers / `--ctx 2048 --parallel 1`
>   for 4 GB GPUs; `google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF, WiSE-FT `scale=0.65`, `0` outbound bytes;
>   full training/eval scripts in `bench/gate_distill/gemma4_gate/`). v4.0.3 hardens multi-rule ledger protection,
>   zero-collision stdio concurrent `run_id`s, `krouter mcp` semantic venv activation, 10k-page semantic sync & latency,
>   pre-action history regex isolation, Windows Claude plugin MCP launcher (`#103`), and JSON-RPC error guards.
> - **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1, Sets 73, 75 & 77):**
>   **Primary v4.0 offline engine (`KRouter-Gate-2B`, 0 API keys, Set 73 — 5/5 pre-registered bars PASS):**
>   **`96.0%` end-to-end (`192/200`; `95.5%` / `191/200` raw harness, `+18.0 pp` vs un-finetuned base `155/200 = 77.5%`)**,
>   **`1.7%` wrong citations (`2/115`, vs `44` errors for base)**, **`79 of 80` refused (`98.75%`; ZH `40/40 = 100.0%`
>   with `0.0%` wrong, EN `39/40 = 97.5%` with `3.4%` wrong)**, **`113 of 120` right** (`55/60` changed, `58/60` current),
>   `0` stale (`446 ms` p50 Apple M2 GPU).
>   **Internal zero-dependency lexical fallback (air-gapped / CI sandbox without `llama-server`):** KRouter 26% wrong citations
>   (`25.7%`, `48 of 80` refused, `101 of 120` right; EN `13.0%` wrong, ZH `34.1%` wrong) — vs plain BM25 (`58.3%` wrong,
>   `1/80`, `83/120`), `bm25-floor` (`21.2%` wrong at lower recall: `67/120` right, `64/80` refused), and fresh 2026-12-30
>   **`basic-memory 1.1.0`** (`75.0%` wrong default hybrid, `0/80` refused, `50/120` right; `--mode semantic` `67.5%` wrong,
>   `65/120` right, Set 75). *(2026-10-14 stored archive baselines: default claude-mem 64% [`13.39.0`] and
>   basic-memory 78% [`0.23.2`], 72 and 45 right.)*
> - **v4.0.3 entity isolation, offline hook, 7,053-Q external suite & real traffic (Sets 74, 76–80, all 100% offline retrieval):**
>   **Similar-entity isolation & superseded-body hiding (`bench/entity_isolation`, 20 zh/en Q, Set 77):** `KRouter-Gate-2B`
>   **`19/20 (95.0%)` cold / `20/20 (100%)` pre-indexed**, **`7/7 (100%)`** cross-entity refusals, **`0` wrong**, **`0` superseded body leaks** (same on `--cpu`
>   compact mode; lexical core `19/20`, `13/13` answerable, `0` leaked). **Per-message offline hook (`set45held`, 120 spoken msgs, Sets 76 & 78):**
>   **`37/48`** mentions (ZH `22/24`, unnamed `30/41`), **`23/24 (95.8%)`** changed (**ZH `12/12 = 100%`**, EN `11/12`, vs
>   legacy cloud Set 64's `22/24`), **`quiet-loud 2/48`** (EN `0/24`), **`wrong 3`** (ZH `0`, `0` old), **`0.65 s`** median.
>   **Full 7,053-Q external long-chat suite (Set 78 single-run end-to-end, 100%-offline Gate-2B Route A retrieval + cloud Flash reader/judge, `0` write tokens):**
>   **`LoCoMo` (1,986 Q): `79.81% (1,585/1,986)`** (Cat 5 adversarial `96.64% = 431/446`; Set 80 paired Wide-8 check lifted Cat 1 `+8.87 pp` to `50.0%` and Cat 3 `+10.42 pp` to `58.3%`, implying `~81.57%` composite — single-router full 1,986-Q rerun pending); **`LongMemEval-S` (500 Q): `87.8%`** (`_abs 100%`, `knowledge-update 98.7%`);
>   **`HaluMem-Medium` (3,467 Q): `64.21%` C / `15.34%` H** (`Memory Boundary 96.14%`, `Memory Conflict 3.51%` H);
>   **`BEAM-100K/1M` (1,100 Q): `57.06%` / `47.88%`** (`abstention 100% / 95.0%`). **Fresh real-traffic blind eval (Set 74 & 78, 60 Q):**
>   **`1.45 / 2.00`** vs raw BM25 **`1.15`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, statistically significant win; Route A cuts `0`-score failures from `23.3%` to `6.7%`).
> - **Verification, historical archive & stability:** AI-generated `heldout3` (separate Claude Opus session, not human-written) is supplemented by independent local-stack cross-platform
>   reproductions (`#125`, `#139`, `#144`, `#154`, incl. offline `KRouter-Gate-2B` on Debian WSL2, CentOS 7.9 CPU, 4-vCPU no-GPU Linux `v4.0.3`, Windows CPU & Vulkan)
>   and ongoing community-authored blind vaults (`#154`, `#156`, `PR #157`). Archived v3.x cloud Decision Gate runs (`LongMemEval S`,
>   `LoCoMo`, `BEAM-100K/1M`, `HaluMem-Medium`, Sets 59–70) live separately in [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md) and
>   [`HELDOUT.md`](https://github.com/krouter-memory/KRouter/blob/main/bench/memory_honesty/HELDOUT.md). One-command offline
>   check: `python3 bench/reproduce.py` (add `--gate-2b` for full v4.0 verification). On the `v4.0.x` stable line
>   ([`docs/STABILITY.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/STABILITY.md), [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)).
<!-- krouter-status:end -->

KRouter reads and writes a personal knowledge vault and can hold model API keys, so this page says exactly
where data goes and how to report a problem.

## Where your data goes

| Data | Where it goes | When |
|---|---|---|
| Router queries and answers | Nowhere: a local SQLite cache under `~/.cache/krouter/` and a local query log under `~/.local/state/krouter/` | Every query (default with no key) |
| Redacted question and up to 5 non-secret candidate excerpts (`KROUTER_GATE_2B_K`, no file paths; `secret: true` pages replaced by a placeholder) | Local loopback `llama-server` (`127.0.0.1:18080`, `KRouter-Gate-2B`) — `0` bytes leave the machine | Default when `KRouter-Gate-2B` is enabled (`krouter gate enable-2b`); remote host URLs are refused unless `KROUTER_GATE_2B_ALLOW_REMOTE=1` is explicitly set |
| Legacy cloud Decision Gate excerpts (retired from v4.0 defaults; same redacted snippets, no file paths, never `secret: true`) | Google Gemini Decisions API (`gemini-decision-2`, 0 output tokens) | **Off by default in v4.0+ even if `GEMINI_API_KEY` is set in the environment.** Only sent when a user explicitly opts in via `KROUTER_LEGACY_CLOUD_GATE=1` (plus `GEMINI_API_KEY` in `~/.dsh-krouter-keys.env`) |
| Yesterday's logs and sessions | The model lane you chose (a logged-in AI coding CLI, or an API key) | The nightly job, only if you turned it on |
| Your past Claude Code / Codex / Cursor agent sessions (questions and closing answers, redacted) | Pages in your vault, on this machine | At install and nightly, only after you said yes to the import (`import_sessions.py --consent`; `--revoke` stops it) |
| The same session excerpts | The model lane, to write "what was decided" | Only if you also said yes to distilling; the install says how many characters first |
| claude-mem's memory (`~/.claude-mem/claude-mem.db`, opened read-only) | Pages in your vault, on this machine | Only after you said yes (`import_claude_mem.py --consent`); nightly after that |
| One project's claude-mem decisions | The model lane, to sort what is still in force | Only with distilling on |
| This repository's recent distilled decisions, corrections first | The new Claude Code session's context (plugin `SessionStart` hook): up to 8 lines, each with its page. Only pages whose recorded repository path is this one; a folder name never matches | Only with the plugin, and after you said yes to importing; `KROUTER_INJECT=0` turns it off |
| Rule and topic pages, topic excerpts, unanswered queries (with, for each, up to 4 candidate pages' first 600 characters, redacted; never secret pages or `03 资料与证据`) | The same model lane | The nightly job, only if you turned it on |
| The whole vault, `.git` included, encrypted (AES-256, HMAC, test-restored) | The backup folders you named (`KROUTER_BACKUP_DIR`), and from there wherever their sync client takes it. The passphrase stays in the keys file and is never inside an archive | Nightly, only after `backup.py init --dir` |
| API keys | `~/.dsh-krouter-keys.env` (mode 600). Never the vault, never a prompt, never printed | — |
| Pages named or marked as secret (凭据 / 密钥 / 钥匙 / credential / secret / password, or `secret: true`) | Nowhere: never sent, never quoted | — |

`extras/host-daily-evolution/run.sh --dry-run` lists what the next nightly run would send, with token estimates,
and sends nothing. The one-line install asks before it installs the nightly job; without a yes it is not installed.

**What the nightly writer can see.** It depends on the lane, and the install prompt says which one you are choosing:

| Lane | Runs on this machine | Can read | Can write |
|---|---|---|---|
| **API key (recommended)** | Nothing: a direct API call | — (KRouter sends only what `--dry-run` lists) | — |
| `grok` | grok, in a kernel-enforced sandbox profile (`strict` + the router) | The vault, the router, system paths | The vault, KRouter's cache and state |
| `claude` | Claude Code, with tools allow-listed (`dontAsk`): read / edit / glob / grep inside the vault, run the router, nothing else | The vault (tool-level rule, no kernel sandbox). Up to 1.2.0 Glob and Grep were allowed without a path, and Grep could print lines from any file in the account, keys file included | The vault |
| Codex | Codex in its `workspace-write` sandbox. **Not picked on its own**: only when you name it (`KROUTER_WRITER`, `KROUTER_LEARN_CLI`) or set `KROUTER_ALLOW_CODEX=1` | **Your whole account**, keys file included | The vault |
| Others (opencode, kimi, pi, vibe, antigravity, cursor-agent) | The CLI with no confinement KRouter can set. **Never picked on its own**: only with `KROUTER_ALLOW_UNCONFINED=1` in the environment or the keys file | **Your whole account** | **Your whole account** |

The vault is where untrusted text arrives (clipped web pages, pasted chats), so a writer that can do more than
read and write the vault is one prompt injection away from acting as you. Prefer the API-key lane; if you use a CLI,
prefer grok or claude. A logged-in CLI KRouter cannot confine is skipped (a confined one further down the list is
used instead) and reported as `<kind>:unconfined` until you opt in; Codex the same way, as `codex:reads-account`. Before 0.12.0 the claude and grok writers ran with permission prompts skipped and no
sandbox — able to read and write anything in the account; an outside review pointed this out and a test confirmed
it (grok read a file outside the vault through both its file tool and its shell; under the new profile it cannot).

Text filters (`krouter_redact.py`) protect what KRouter itself prints and sends; they cannot filter what an agent
reads on its own — that is what the sandbox and the allow-list are for.

**Known limits of the text filter.** An unlabeled key that is pure hexadecimal is not masked (that is how notes record
commits and digests), nor a key split into short hyphenated groups. Put keys in `~/.dsh-krouter-keys.env`, or keep them
on a page whose name says what it is.

**Long-lived CLI token.** For the claude lane, `claude setup-token` issues a token for unattended use; put it in
`~/.dsh-krouter-keys.env` as `CLAUDE_CODE_OAUTH_TOKEN=…` (the file is mode 600, never in the vault). KRouter passes it
only to the `claude` process. It avoids the logout that happens when another program (a proxy, another machine) holds
the same keychain login and spends its single-use refresh token.

## What the install changes outside the vault

- `~/.agents/skills/krouter/` (the router), Cursor rules under `~/.cursor/rules/`.
- `~/.config/krouter/vault`: one line, the vault path, so agents and the MCP server find it.
- An MCP server named `krouter` registered with `claude` (user scope) and `codex` when they are installed:
  read-only, it runs the router and nothing else (`KROUTER_NO_MCP=1` skips it; `claude mcp remove krouter` and
  `codex mcp remove krouter` undo it).
- `~/.dsh-krouter-keys.env`: names the probe manages are updated in place; every other line is kept.
- The nightly job (launchd / systemd / cron / Windows task), only on your yes.

## Integrity of what you install

The one-line install downloads a tagged release, never `main`, and checks the package's SHA-256 against the release's
`SHA256SUMS` before unpacking (releases from v0.11.2 on; older tags fall back to the source archive and say so).
`KROUTER_TAG=vX.Y.Z` pins one release. If the release has a checksum file, a failed download or a mismatch stops the
install; a release without one installs only with `KROUTER_ALLOW_UNVERIFIED=1`.

What the checksum does and does not prove: it is published in the same release as the package, so it catches a
corrupted or truncated download, not a compromised repository or release. Releases after v1.0.3 also carry a GitHub
build-provenance attestation, signed by GitHub's workflow identity rather than stored next to the package: it says
which commit and which workflow built the file.

```bash
gh attestation verify dsh-krouter-X.Y.Z.tgz --repo krouter-memory/KRouter
```

Or compare the package with the tagged source yourself (`npm pack` on a checkout of the tag gives the same files).

## What static scanners flag

Capability scanners read the shipped code and list what it could do. dsh-xray rates the DeepSeek Harness plugin C3
("powerful capability combined with sensitive behavior"; its own page says levels are capability, not malice). All
three flags are in `extras/dsh/`, the optional DeepSeek Harness plugin; the core router, the MCP server and the
Claude Code plugin are not part of it.

| Flag | What it is | File |
|---|---|---|
| patches the dsh runtime | The plugin manifest DeepSeek Harness reads to register a plugin's tools: it inserts a `krouter` entry with read-only routes. It does not change DeepSeek Harness's own code | `extras/dsh/cordis.patch.yml` |
| command execution | The plugin spawns KRouter's router (`route_knowledge.sh`) with one of seven read-only routes; anything else is rejected before spawning | `extras/dsh/lib/route.js` |
| reads credential-class env vars | `keyPresent()` checks whether any usable key exists, in `*_API_KEY` variables or in the keys file whose *path* `KROUTER_KEYS_ENV` names, and returns yes or no; no value is printed, stored or sent | `extras/dsh/lib/index.js` |

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use GitHub's private report:
**Security → Report a vulnerability** on this repository. Include what you ran, what you expected, and what happened.
You will get an answer within a week; fixes ship as a patch release with the finding credited in `CHANGELOG.md`.
