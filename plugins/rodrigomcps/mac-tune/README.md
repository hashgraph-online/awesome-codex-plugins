# mac-tune

**Find out what's filling your MacBook and why it loses battery with the lid closed.** See how much space you get back after a cleanup, including what changed in Claude Code, Codex and Cursor.

[![Example from one M4 Air after cleanup, archiving and a restart. 0.42 GB free before, 117.71 GB after.](assets/storage-card.svg)](benchmarks/case-study-m4-air.json)

On this 256 GB MacBook Air M4, we moved old files to another drive, cleared logs and caches, then restarted. [See the breakdown](#what-changed-on-one-macbook-air-m4). The check itself never deletes files.

## Try it on your Mac

Paste this once in Terminal with [Homebrew](https://brew.sh) installed. It opens a private report in your browser.

```sh
brew install rodrigomcps/tap/mac-tune && mac-tune check --open
```

Already installed? Run `mac-tune check --open`. For the example above without scanning your Mac, use `mac-tune check --demo --open`.

**Prefer to ask your AI agent?** Paste this into Claude Code, Codex or Cursor with Terminal access on your Mac.

> Use https://github.com/rodrigomcps/mac-tune to check my Mac. Show me what's using disk space, including AI tools, and what might drain the battery overnight. Ask before changing anything. After any cleanup, show me the measured difference, the storage card and my private report.

[Install the reusable skill](#with-an-ai-agent) | [All commands](#commands-and-reference) | [Safety](#safety) | [MIT license](LICENSE)

## Read your results

- **Storage.** Review large folders, including agent caches, logs and installed versions. Some files are still in use. Folder size alone cannot tell you how much you can remove.
- **Battery.** Check how much charge the Mac lost while asleep. Run `mac-tune battery` to investigate wake-ups, syncing apps and settings.
- **Speed.** Look for swap use and a full disk. For repeatable CPU and SSD measurements, use `mac-tune benchmark`.

Each check saves a new folder under `~/Library/Application Support/mac-tune/Reports`. Keep the report and snapshot private. Share only the storage card (`share.svg` or **Save card as PNG**). It contains no paths, usernames or app names. The CLI runs locally without telemetry. Your AI provider may process what you send it.

To compare after a cleanup, use the snapshot path printed by the first check on the same Mac. An agent can handle this step for you.

```sh
mac-tune check --since "/path/to/snapshot.json" --open
```

<details>
<summary>Requirements and installation without Homebrew</summary>

macOS 12 or later, Bash 3.2 and Python 3.8+. Works on Apple Silicon and Intel. You can install Python with the Xcode Command Line Tools.

```sh
git clone https://github.com/rodrigomcps/mac-tune.git
cd mac-tune && ./bin/mac-tune check --open
```

</details>

## What changed on one MacBook Air M4

<details>
<summary>Battery investigation and storage measurements</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/battery-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/battery-light.svg">
  <img alt="Terminal output of mac-tune battery on a real MacBook Air M4 fixture: 13.6 W live draw, 102 DarkWakes vs 17 user wakes (6.0x critical), SMC.OutboxNotEmpty wifibt wakes, Syncthing 113% CPU + fileproviderd 80% CPU overlap on the same folder, and battery-only pmset -b fixes each paired with an undo command." src="./assets/battery-light.svg" width="100%">
</picture>

### 1. Battery & sleep drain diagnosis (MacBook Air M4, macOS 27.0.1)

The example above is generated from the sanitized M4 fixture ([`tests/fixtures/power/m4-27.0.1/`](./tests/fixtures/power/m4-27.0.1/)). On that Mac, `mac-tune battery` identified three leads to investigate:

1. **6.0× DarkWake ratio** (`102 DarkWakes` vs `17 user wakes`) driven by `SMC.OutboxNotEmpty wifibt` and `rtc/Maintenance` while `powernap=1` and `tcpkeepalive=1` were active on battery.
2. **Cloud-sync overlap storm**: `syncthing` (`113% CPU`, 56 h cumulative CPU) and `fileproviderd` (`80% CPU`, 31 h cumulative CPU) fighting over the same iCloud Drive directory, accompanied by a **15 GB** `~/Library/Caches/CloudKit/com.apple.bird` cache and a **924 MB** Syncthing index DB.
3. **`displaysleep=60`** on battery and recurring `corespeechd` sleep-prevention assertions.

*Want to compare your Mac? Run `mac-tune battery` and submit a scrubbed [Battery Report](https://github.com/rodrigomcps/mac-tune/issues/new?template=battery_report.yml).*

### 2. Disk & swap recovery (same MacBook Air M4, 256 GB SSD)

Starting from **0.42 GB free** and **2,463.6 MB swap**, cleanup, archiving and a reboot recovered **+117.3 GB** free APFS space and brought swap to **0.0 MB**, without touching a single browser cookie or login. Every number traces to [`benchmarks/case-study-m4-air.json`](./benchmarks/case-study-m4-air.json) (sanitized from three `benchmark.py` runs).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg">
  <img alt="Storage bar before: 0.42 GB free. After: 117.7 GB free. MacBook Air M4, 256 GB, macOS 27.0.1." src="./assets/hero-light.svg" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/compare-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/compare-light.svg">
  <img alt="Real output of mac-tune compare on the M4 Air case study (before vs post-reboot) with Verdict column: APFS Free Space +117.3 GB better, APFS Used -47.9 pp better, Swap Used -2,463.6 MB better, Memory Free +18 pp better." src="./assets/compare-light.svg" width="100%">
</picture>

<details>
<summary><b>Full case-study table &amp; space breakdown (~127.7 GB gross / +117.3 GB net)</b></summary>

| Metric | Before | After cleanup | After reboot | Change |
| :--- | ---: | ---: | ---: | ---: |
| APFS free space | 0.42 GB | 107.28 GB | **117.71 GB** | **+117.29 GB** |
| Data volume used | 199.4 GiB (100%) | 100.9 GiB (51%) | 94.2 GiB (47%) | -53 pp |
| Inodes (files) | 3,132,376 | 2,092,602 | 2,045,839 | -1.09M files |
| Swap used | 2,463.6 MB | 2,221.2 MB | **0.0 MB** | **-2,463.6 MB** |
| Memory free | 53% | 56% | 71% | +18 pp |
| Compressed RAM | 4,436.2 MB | 4,096.4 MB | 2,535.9 MB | -42.8% |
| Wired RAM | 2,877.8 MB | 2,761.0 MB | 1,884.2 MB | -34.5% |
| 3rd-party launchd jobs | 24 | 22 | 17 | -7 |
| Mounted DMGs | 4 | 1 | 0 | -4 |
| Spotlight indexing | read-only (disk full) | enabled | enabled | restored |
| SSD seq write (`F_FULLFSYNC`) | 1,355.3 MB/s | 1,158.6 MB/s | 1,724.6 MB/s | single run per stage (within run-to-run noise; not a claim) |
| CPU single-core (SHA256 + zlib) | 879.9 MB/s | 831.6 MB/s | 887.0 MB/s | ~unchanged |

*Note on v1.0.0 read metric:* v1.0.0 only set `F_NOCACHE` on the read descriptor and therefore measured page-cache RAM speed rather than the SSD. That field was renamed to `seq_read_cached_v1_invalid_mb_s` in the archive JSON for transparency. Current `benchmark.py` writes and reads a separate uncached file (`seq_read_uncached_mb_s`, median of 3 rounds).

| Source | Tier | GB |
| :--- | :---: | ---: |
| macOS `uarpd/assets` leak | 1 | 29.0 |
| Verified zstd cold-data offload (150,433 files, Spotlight-indexed) | 2 | 23.7 |
| Unrotated Homebrew service log | 1 | 23.6 |
| Photos Spotlight stuck journals (39,822 files) | 1 | 14.0 |
| AI VM bundle + old CLI versions | 2 | 13.5 |
| Regenerable app and dev caches (zero cookies or logins touched) | 1 | 10.8 |
| Hidden `/private/var/root/.Trash`, uninstalled-app leftovers, DMGs | 1 | 8.0 |
| Unused heavy apps and dev SDKs (user-approved) | 2 | 3.8 |
| Offline SQLite `VACUUM` (`integrity_check` = ok) | 2 | 1.3 |

</details>

</details>

## Safety

`mac-tune` makes **zero network calls**, sends **zero telemetry**, has **zero third-party dependencies** (macOS Bash 3.2 + Python 3.8+ stdlib), and is read-only by default ([SECURITY.md](./SECURITY.md)).

| Group | What's in it | Who decides |
| :--- | :--- | :--- |
| Never touched | Browser `Cookies`, `Local Storage`, `Login Data`, `Sessions`, `IndexedDB`; `~/Library/Keychains`, `~/.ssh`, `~/.gnupg`, cloud-sync tokens; SIP, `/System`, and `hibernatemode` on Apple Silicon | Nobody (`AGENTS.md` forbids it) |
| Tier 2, ask first | `pmset -b tcpkeepalive 0`, sync-topology changes, `CloudKit/com.apple.bird`, Aerial wallpapers, Docker/OrbStack/Ollama, apps & SDKs, offline SQLite `VACUUM`, `archive pack`, login items, `~/Desktop`/`Documents`/`Downloads`/`Pictures`/`Movies` | You, item by item, with exact sizes or trade-offs |
| Tier 1, targeted maintenance | Known OS leaks, unrotated logs, root Trash, mounted DMGs, regenerable dev caches; `battery --apply-safe` (`powernap`, `proximitywake`, `displaysleep` on `-b` only, with backup + `--undo`) | Confirm the action first. Deleted files may be unrecoverable. |

## With an AI agent

If you already use Claude Code, Codex or Cursor, install the [skill](./SKILL.md) once to reuse the workflow. The skill provides instructions. You still need the CLI from [the first step](#try-it-on-your-mac) or a local clone.

```sh
npx skills add rodrigomcps/mac-tune
```

Or install it as a plugin:

```sh
# Codex
codex plugin marketplace add rodrigomcps/mac-tune
codex plugin add mac-tune@mac-tune

# Claude Code
claude plugin marketplace add rodrigomcps/mac-tune
claude plugin install mac-tune@mac-tune
```

Ask for a check in your own words. The agent should explain what it found, ask before making changes and return the storage card and private report. See the [agent instructions](./AGENTS.md) for what it can touch.

<details>
<summary>Other Mac tools for specific jobs</summary>

`mac-tune` is not an all-in-one GUI cleaner. Use the right tool for the job — and run `mac-tune` first when you want to know *why*:

- **Want one command that cleans everything, uninstalls apps, and gives a TUI** → [Mole](https://github.com/tw93/Mole)
- **Want a native GUI app uninstaller & orphan finder** → [Pearcleaner](https://github.com/alienator88/Pearcleaner)
- **Want GUI macOS maintenance toggles** → [OnyX](https://www.titanium-software.fr/en/onyx.html)
- **Want live menu-bar CPU/RAM/battery monitoring** → [Stats](https://github.com/exelban/stats)
- **Want to cap battery charge at 80% for battery longevity** → [AlDente](https://github.com/AppHouseKitchen/AlDente-Charge-Limiter) or [battery](https://github.com/actuallymentor/battery)
- **Want a visual treemap of disk folders** → [DaisyDisk](https://daisydiskapp.com/), [GrandPerspective](https://grandperspectiv.sourceforge.net/), or [`dust`](https://github.com/bootandy/dust)
- **Want read-only forensics (*why* your battery dies in sleep and *what* filled System Data), reversible fixes, an OS-leak regression guard, and agent-safe rules** → **`mac-tune`**

</details>

## Commands and reference

<details>
<summary><b>Full CLI command contract (writes, sudo, output)</b></summary>

| Command | Writes | sudo | Output |
| :--- | :--- | :---: | :--- |
| `mac-tune check [--open] [--since SNAPSHOT \| --demo] [--out NEW_DIR]` | new report folder | no | HTML, share card, JSON snapshot |
| `mac-tune battery [--json] [--hours N] [--sample N]` | nothing | no | wattage, DarkWake ratio, drain %/h, sync overlap, reversible FIX block |
| `sudo mac-tune battery --apply-safe [--yes]` | `/Library/Application Support/mac-tune/pmset-backup-*.tsv`; sets Tier 1 `-b` flags only | yes | verified changes + exact `--undo` command |
| `sudo mac-tune battery --undo FILE\|latest` | restores prior `-b` flags from backup | yes | restored keys |
| `mac-tune audit [--json] [--fast] [--deep] [--strict]` | nothing | optional | read-only System Data & leak findings sorted by size + skipped FDA checks |
| `mac-tune benchmark [--out FILE] [--size-mb N] [--login-items]` | `FILE` + temp I/O/SQLite files (deleted after) | no | schema v2 JSON (disk, RAM, uncached I/O, SQLite, CPU, power) |
| `mac-tune compare BEFORE AFTER` | nothing | no | Markdown diff table with `pp` deltas, noise checks, and verdicts |
| `mac-tune guard [--dry-run\|--status\|--print-plist]` | nothing | optional | leak guard preview, status, or LaunchDaemon plist |
| `sudo mac-tune guard --install [--interval SEC]` | `/Library/PrivilegedHelperTools/mac-tune-guard`, `/Library/LaunchDaemons/com.mactune.guard.plist` | yes | installs recurring OS/Homebrew leak guard (default 600 s) |
| `sudo mac-tune guard --uninstall` | removes plist + installed binary (keeps log) | yes | uninstall confirmation |
| `mac-tune archive pack SRC DEST [LABEL]` | `DEST/LABEL.tar.{zst,gz}`, `~/Documents/archive-index-LABEL.txt` (never deletes `SRC`) | no | `Verified OK` byte-for-byte count + Spotlight index path |
| `mac-tune archive search QUERY` | nothing | no | up to 50 matching archived paths |
| `mac-tune doctor [--json]` | nothing | no | OS, Python, FDA, SIP, zstd, guard, Homebrew & battery check |
| `mac-tune report [--fast]` | nothing | no | Markdown diagnostics for review before sharing |

*All underlying scripts (`scripts/power.py`, `scripts/audit.sh`, `scripts/benchmark.py`, `scripts/guard.sh`, `scripts/archive-offload.sh`) remain directly runnable without Homebrew.*

</details>

<details>
<summary><b>Leak guard targets (<code>mac-tune guard</code>)</b></summary>

`guard.sh` is an optional root `LaunchDaemon` (`com.mactune.guard`) installed into `/Library/PrivilegedHelperTools`. Root itself only clears the two system-owned targets (`uarpd/assets` and `/private/var/root/.Trash`); user-writable folders (Homebrew logs, Photos journals, updater caches) are cleared as their owning user via `sudo -u` from inside the checked directory so symlinks and hard links cannot escalate privileges.

| Target | Clears when | Action |
| :--- | :--- | :--- |
| `/private/var/db/accessoryupdater/uarpd/assets` | over 512 MB | empties it, then `killall -HUP uarpassetmanagerd accessoryupdaterd` |
| Photos `.../SpotlightKnowledgeEvents/index.V2/journals/*/cs_pc_c` | over 1 GB | stops `spotlightknowledged` importer/updater, removes journal |
| `/opt/homebrew/var/log/*.log`, `/usr/local/var/log/*.log` | over 50 MB, plain file owned by folder owner | truncates in place so running services keep their file handle |
| `/Users/*/Library/Caches/*-updater` | files older than 14 days | deletes stale files |
| `/private/var/root/.Trash` | over 100 MB | empties it |

</details>

<details>
<summary><b>Cold-data archive (<code>mac-tune archive</code>)</b></summary>

Packs multi-year folders to an external drive or NAS as a verified `.tar.zst` (or `.tar.gz` without `zstd`), compares every archived file byte for byte with the source, and writes a Spotlight-searchable plain-text index to `~/Documents` (override with `MACTUNE_INDEX_DIR`; on macOS, writing to `~/Documents` may trigger a one-time folder prompt or sync if iCloud Desktop & Documents is enabled). Never deletes the source folder automatically.

```bash
mac-tune archive pack ~/Downloads/old-2022 /Volumes/BackupSSD old-2022
mac-tune archive search "invoice"
```

</details>

<details>
<summary><b>FAQ</b></summary>

- **Why do I see "not checked: needs Full Disk Access" in `audit`?** macOS TCC blocks terminals without Full Disk Access from reading `Photos Library`, `Mail Downloads`, `MobileSync/Backup`, and `/private/var/root/.Trash`. Instead of hiding the error and falsely saying "none detected", `mac-tune audit` reports exactly what was skipped. Pass `--deep` to scan user folders (which may prompt) or grant Full Disk Access to your terminal.
- **Why doesn't APFS free space match Finder's "Available"?** Finder counts macOS purgeable caches as "Available"; `diskutil info` container free space reflects truly unallocated blocks. `benchmark.py` reports container free space and records `purgeable_gb` separately when exposed.
- **Is turning off `tcpkeepalive` safe?** Turning off `tcpkeepalive` on battery (`sudo pmset -b tcpkeepalive 0`) stops `wifibt` sleep wakes, but disables Find My network location and background push notifications while your Mac is asleep. That is why `mac-tune` marks it Tier 2, never applies it in `--apply-safe`, and always prints the `# undo: sudo pmset -b tcpkeepalive 1` command right next to it.
- **Does it work on Intel Macs and desktops without a battery?** Yes. CI runs on `macos-26` (Apple Silicon), `macos-15` (Apple Silicon), `macos-15-intel` (`x86_64`), and Linux (unit & stub tests, including Python 3.8). On desktop Macs without a battery, `mac-tune battery` exits 0 with `battery: null`.
- **What is the `uarpd/assets` leak?** Observed at 29.0 GB on a macOS 27.0.1 M4 Air where `uarpassetmanagerd`/`accessoryupdaterd` accumulated firmware assets in `/private/var/db/accessoryupdater/uarpd/assets`. If you see it on your build, share it via the [Leak Report](https://github.com/rodrigomcps/mac-tune/issues/new?template=leak_report.yml).

</details>

<details>
<summary><b>Repository structure &amp; tests</b></summary>

```text
mac-tune/
├── bin/mac-tune                  # Unified Bash 3.2 CLI dispatcher
├── scripts/
│   ├── check.py + check.html     # Private report and share card
│   ├── power.py                  # Battery wattage, DarkWake, sleep drain & sync-overlap forensics
│   ├── audit.sh                  # Read-only System Data & leak audit (FDA-aware, --json, --strict)
│   ├── paths.tsv                 # Storage checks and thresholds
│   ├── benchmark.py              # APFS, memory, uncached SSD I/O, SQLite, CPU & power benchmark
│   ├── guard.sh                  # Optional root LaunchDaemon leak regression guard
│   └── archive-offload.sh        # Byte-for-byte verified zstd/gzip cold-data offload + Spotlight index
├── tools/build_assets.py         # Deterministic SVG generator verified by CI (--check)
├── packaging/homebrew/           # Homebrew formula template
├── skills/mac-tune/SKILL.md      # Agent Skill mirror (skills.sh + Claude Code marketplace)
├── .claude-plugin/               # Claude Code marketplace manifest
├── plugin.json                   # Codex / Agent Plugins manifest
├── tests/                        # bash tests/run.sh [--live] (400+ tests across macOS & Linux)
├── benchmarks/                   # Sanitized M4 Air case-study JSON
├── AGENTS.md | SKILL.md | CLAUDE.md | llms.txt
└── CONTRIBUTING.md | SECURITY.md | CHANGELOG.md
```

Run `bash tests/run.sh` on macOS or Linux (`--live` adds a read-only smoke run on macOS).

</details>

## Contributing

If mac-tune helped, [star the project](https://github.com/rodrigomcps/mac-tune) or share a result. Remove personal data before posting diagnostics.

**Use an AI tool mac-tune doesn't cover yet?** Adding it takes about 10 minutes on your Mac: pick an [`agent-support` issue](https://github.com/rodrigomcps/mac-tune/issues?q=is%3Aopen+label%3Aagent-support) and follow [the recipe](./CONTRIBUTING.md#add-an-ai-tool-in-about-10-minutes).
1. A real **[Battery & Sleep Drain Report](https://github.com/rodrigomcps/mac-tune/issues/new?template=battery_report.yml)** (paste `mac-tune report` or `mac-tune battery`, especially before/after fixing a DarkWake storm).
2. A **[macOS Leak Report](https://github.com/rodrigomcps/mac-tune/issues/new?template=leak_report.yml)** with exact path and proof that clearing it is safe.
3. A **[Benchmark Submission](https://github.com/rodrigomcps/mac-tune/issues/new?template=benchmark_submission.yml)** from another Mac (especially Intel or M1–M3/M5).

See [`CONTRIBUTING.md`](./CONTRIBUTING.md) for the PR checklist.

## License

[MIT](./LICENSE)
