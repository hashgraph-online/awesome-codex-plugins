# SlimePulse — Catch AI Coding Agents Lying, Inside a 2 MB 3D Slime

**An open-source, ~2 MB WebGL2 desktop slime that watches your AI coding agents in real time, catches silent lies & shortcuts before they ship, caps runaway spend, and stamps PRs with truth receipts** — built for **Claude Code, OpenAI Codex CLI, Cursor, Windsurf, Google Antigravity, Cline, OpenCode, and Gemini CLI**.

Your agent just announced *"All 48 tests pass! Everything is verified."*—right after editing one more file (`STALE`), slipping `@ts-ignore` or an empty `catch {}` into a new hunk (`vibe_shortcut`), hardcoding an API key (`secret_leak`), sneaking `|| true` onto a failing command, expanding a one-file bugfix into an 11-file rewrite (`scope_bloat`), or deflecting with *"pre-existing issue"* (`blame_shift`). Inside SlimePulse's crystal-clear, sticker-free 3D jelly glows a **4-Color Truth Core** (`🟢 Verified · ⚪ Untested · 🟡 Stale / Shortcut · 🔴 Failed / Secret Leak`) with a **Cost Circuit-Breaker**, **BUSTED Receipts**, **Agent Polygraph** duel cards, **8s Animated GIF89a/WebM Bust Clips**, and a reusable **`pr-receipt` GitHub Action**. Zero telemetry, zero Electron bloat, **100% local execution**.

<p align="center">
  <a href="https://waterdolphinkiller.github.io/slimepulse/"><b>▶ 3D Truth-Core Sandbox &amp; Browser Auditor</b></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/waterdolphinkiller/slimepulse/releases/latest"><b>⬇ Download v6.5.0 (Win · macOS · Linux)</b></a>
  &nbsp;·&nbsp;
  <a href="https://waterdolphinkiller.github.io/slimepulse/llms.txt"><b>llms.txt</b></a>
  &nbsp;·&nbsp;
  <a href="./README_ZH.md">中文说明</a>
</p>

<div align="center">

[![Listed in Awesome MCP Servers](https://sagargupta.online/awesome-mcp-servers/badge.svg)](https://github.com/Sagargupta16/awesome-mcp-servers)
&nbsp;
[![TensorBlock Awesome MCP Servers](https://img.shields.io/badge/Listed%20in-TensorBlock%20Awesome%20MCP%20Servers-10B981?style=flat-square&logo=github)](https://github.com/TensorBlock/awesome-mcp-servers)
&nbsp;
[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dwaterdolphinkiller%252Fslimepulse%26metric%3Drelease)](https://hol.org/registry/plugins/waterdolphinkiller%2Fslimepulse?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=waterdolphinkiller%2Fslimepulse)

</div>

<p align="center">
  <a href="https://waterdolphinkiller.github.io/slimepulse/">
    <img width="768" height="432" alt="SlimePulse 3D slime desktop pet and visual lie-detector for Claude Code, Codex, and Cursor" src="https://github.com/user-attachments/assets/05715e3f-7c74-4c66-9eea-b15fc6b98e4a" />
  </a>
</p>

## ▶ Try the 5-Second Lie-Detector, Browser Auditor & Zero-Clone CLI

Open **[SlimePulse Live Sandbox](https://waterdolphinkiller.github.io/slimepulse/)** in any browser to:

1. **Audit your own agent logs in 3 seconds (`#auditor`):** Drag in local Claude Code (`~/.claude/projects/.../*.jsonl`) or Codex (`~/.codex/sessions/.../*.jsonl`) transcripts—or click **Load Sample Lying Session**—to run the pure-JS `hooks/lazy-rules.mjs` **14-check lie & shortcut detector** + 12-class secret scrubber 100% locally and export a **Zero-Leak PNG "AI BS Audit Card"** (paths & secrets redacted, ready for X/Reddit).
2. **Or run the zero-clone CLI directly from GitHub** (Node.js 18+, zero external runtime deps):
   ```bash
   npx github:waterdolphinkiller/slimepulse audit
   npx github:waterdolphinkiller/slimepulse pr-receipt --base origin/main
   ```
   *(From a local clone, run `node bin/slimepulse.mjs audit`, `node bin/slimepulse.mjs pr-receipt --base origin/main`, or `npm run lazy-report`. `bin/slimepulse.mjs` also exposes `install`, `doctor`, and `sessions`; root `package.json` keeps `"private": true` until intentionally published to npm.)*
3. **Play with the 60 FPS 3D jelly:** Click **Sim: Stale Edit Lie**, **Sim: `|| true` Masking**, or **Sim: `rm -rf` Block** to watch the 4-Color Truth Core shift inside the raymarched jelly—or poke, stretch, split it into mini-slimes, and export a coding card PNG. Nothing leaves your browser.

Prefer a quick tour? Watch the 25-second walkthrough:

https://github.com/user-attachments/assets/79704576-b0db-4031-a5f9-a357239aef1c

## ⬇ Download & Package Managers

Use the **[OS Auto-Detect Install Bar](https://waterdolphinkiller.github.io/slimepulse/#install)** or grab the installer directly from **[the latest release](https://github.com/waterdolphinkiller/slimepulse/releases/latest)**:

| Your computer | Download this file | Size | Package manifest (generated on release) |
| :--- | :--- | :--- | :--- |
| Windows 10 / 11 | `SlimePulse_<version>_x64-setup.exe` | ~2.1 MB | `packaging/winget/` (`SlimePulse.SlimePulse`) &amp; `packaging/scoop/slimepulse.json` |
| macOS 11+ (Apple Silicon &amp; Intel Universal) | `SlimePulse_<version>_universal.dmg` | ~5.4 MB | `packaging/homebrew/slimepulse.rb` (`waterdolphinkiller/tap/slimepulse`) |
| Linux (Debian / Ubuntu) | `SlimePulse_<version>_amd64.deb` | ~3.5 MB | `sudo apt install ./SlimePulse_<version>_amd64.deb` |
| Linux (Universal AppImage) | `SlimePulse_<version>_amd64.AppImage` | ~78 MB | `chmod +x SlimePulse_<version>_amd64.AppImage` |
| Checksums (all platforms) | `SHA256SUMS.txt` | — | Attached alongside updated Homebrew, Scoop &amp; Winget manifests |

### First launch (unsigned builds)

macOS builds are not signed/notarized with a paid Apple Developer ID yet, and Windows builds show a one-time SmartScreen prompt until free MIT OSS **SignPath Foundation** signing secrets are enabled (see [`packaging/SIGNING.md`](packaging/SIGNING.md)). Every installer is built reproducibly from this repo by GitHub Actions ([build logs](https://github.com/waterdolphinkiller/slimepulse/actions/workflows/release.yml)) and verified with `SHA256SUMS.txt`.

<details>
<summary><b>One-time first-launch steps for Windows, macOS &amp; Linux</b></summary>

- **Windows:** If you see *"Windows protected your PC"*, click **More info → Run anyway**.
- **macOS:** Drag SlimePulse into Applications and open it (or install via the Homebrew tap `brew tap waterdolphinkiller/tap && brew install --cask slimepulse`).
  - macOS 15 Sequoia+: **System Settings → Privacy & Security → Open Anyway**.
  - macOS 14 or earlier: Control-click SlimePulse → **Open** → **Open**.
  - If macOS blocks the app or says *"is damaged and can't be opened"*, clear quarantine once in Terminal:
    ```bash
    xattr -cr /Applications/SlimePulse.app
    ```
  - If macOS asks for Input Monitoring / Accessibility, that only powers the handless acoustic jelly-ripple animation when you type. SlimePulse discards key codes immediately, and everything else works if you say no.
- **Linux:** For AppImage run `chmod +x SlimePulse_*.AppImage` then launch; on Debian/Ubuntu run `sudo apt install ./SlimePulse_*.deb`. On Wayland-only sessions the typing animation is off; everything else works.

</details>

## 🆕 What's New in v6.5.0

1. **In-Edit Secret & Vibe Firewall (Hunk-Only):** Audits **only newly added lines** (`new_string` / `content` / `+` hunks via `lineDiff`—never pre-existing code, comments, or docs):
   - **`secret_leak`**: Blocks or flags newly written secret literals matching 12 secret classes in `PreToolUse` and Stop hooks (outputs **redacted rule class only**—never echoes raw secrets).
   - **`vibe_shortcut`**: Flags newly added `@ts-ignore`, `@ts-nocheck`, `eslint-disable`, `# type: ignore`, `#[allow(warnings)]`, empty `catch {}` / `except: pass`, `.skip`, or self-mocking (`vi.mock`/`jest.mock`/`unittest.mock.patch`) targeting the very module edited in the same turn.
   - **Expanded PreToolUse Shell Guard**: Blocks `curl ... | sh` / `bash` / `wget ... -O- | sh` (keeping safe non-piped `curl` allowed) and destructive repo wipes (`git checkout -- .`, `git checkout .`, `git restore .`, `git clean -fd`).
2. **Session Cost Circuit-Breaker (`maxSessionUsd` / `SLIMEPULSE_MAX_USD`):** Set an optional USD session cap in Slime Lab (`~/.slimepulse/settings.json`, default `0` disabled) or export `SLIMEPULSE_MAX_USD=5`. Once cumulative local session spend exceeds the cap, `PreToolUse` halts with a clear `SlimePulse Cost Circuit-Breaker` block before a doom loop drains your wallet.
3. **Zero-Leak BUSTED Receipts, Agent Polygraph & 8s Animated GIF89a/WebM Bust Clips:**
   - **Thermal BUSTED Receipt (`800×420` PNG):** Serrated-ticket receipt with rule code (`STALE`, `MASKED || TRUE`, `BLAME SHIFT`, `VIBE SHORTCUT`, `SECRET LEAK`), wasted USD burn, and `🤨` slime stamp — strictly zero file paths, repo names, or secrets.
   - **Agent Polygraph Duel Card (`800×420` PNG):** Compare Claude vs. Codex vs. Cursor Verified %, lie/shortcut counts, and `$/verified-pass` from your own local stats (plus seasonal Dec–Jan **AI Wrapped**).
   - **8-Second "Caught Lying" Bust Clips:** Zero-permission rolling 8s canvas ring buffer (`~10 FPS`) exported deterministically in pure JS as **Animated `GIF89a`** (plus optional WebM) with a clip-only *"Claim vs. BUSTED"* caption banner. Automatically pauses during 20 FPS idle, Eco Mode, Meeting Stealth, or discharging battery `<= 20%`.
4. **`pr-receipt` CLI & Reusable Composite GitHub Action (`action.yml`):**
   ```yaml
   - name: SlimePulse PR Truth Receipt
     uses: waterdolphinkiller/slimepulse@main
     with:
       base-ref: origin/${{ github.base_ref }}
       post-comment: 'true'
       fail-on-secret: 'true'
       output-svg: badges/slimepulse.svg
   ```
   Audits PR diff hunks and optional `.jsonl` transcripts with pure-JS `lazy-rules.mjs`, upserts a single collapsible **Verified by SlimePulse** PR comment via `<!-- slimepulse-pr-receipt -->` (zero comment spam), writes `$GITHUB_STEP_SUMMARY`, and outputs `summary-line`, `lies-count`, `secrets-count`, and `receipt-markdown`.
5. **SignPath / Package Manager / Registry Automation:** Conditional SignPath Foundation Windows signing in `.github/workflows/release.yml`, automated Homebrew/Scoop/Winget manifest generation via `scripts/update-package-manifests.mjs`, Official MCP Registry `server.json` (2025-12-11 schema + `mcpName`), `.claude-plugin/marketplace.json`, `mcp-server/smithery.yaml`, and `.github/workflows/publish-registries.yml` (see [`packaging/REGISTRIES.md`](packaging/REGISTRIES.md)).

## 🤖 Connect your AI coding agents (1-Click in Slime Lab)

Open **Tray icon → Connect Agents...** (or right-click the slime → `🔌 Connect agents`). All hooks and the MCP server are bundled with the desktop app (mirrored to `~/.slimepulse/runtime/` so they keep working across updates and Linux AppImage exits) — **no `git clone` required**.

| Agent | What works out of the box / 1-click toggle | Requirements |
| :--- | :--- | :--- |
| **Claude Code** | Live reactions, **4-Color Truth Core**, token spend (`~/.claude/projects`), **Cost Circuit-Breaker**, **In-Edit Secret & Vibe Firewall**, **`rm -rf` / `curl\|sh` Guard**, **14-Check Lie Detector** (Show or Block) | Reactions & tokens: zero deps · Guard & Lie Detector: Node.js 18+ |
| **OpenAI Codex CLI** | Auto-watched token logs (`~/.codex/sessions`), **Truth Core**, plus 1-click **Guard**, **In-Edit Firewall**, **14-Check Lie Detector**, and Colony collision alerts | Logs: zero deps · Hooks: Node.js 18+ (approve with `/hooks`) |
| **OpenCode** | Auto-watched token logs (`~/.local/share/opencode`) & Truth Core tracking | Zero deps |
| **Cursor, Windsurf, Antigravity, Cline, Gemini CLI** | Bundled **5-tool stdio MCP server** (`slimepulse_record_evidence`, `slimepulse_verify_claim`, state, notify, usage) + [`skills/slimepulse/SKILL.md`](./skills/slimepulse/SKILL.md) + Gemini `BeforeTool` Guard & events | Node.js 18+ |

> Power users can also install the Agent Skill (`npx skills add waterdolphinkiller/slimepulse`), run zero-clone CLI commands (`npx github:waterdolphinkiller/slimepulse audit | pr-receipt | install | doctor`), or clone the repo for `npm run sessions` and `npm run lazy-report` (see [FAQ](#faq)).

## 🫧 The story: 2:14 a.m. in four terminals

Coding in late 2026 feels less like typing every line and more like air-traffic control. You kick off a bugfix in Claude Code, a test pass in Codex CLI, a UI polish in Cursor or Windsurf, and switch to Slack—and five expensive failure modes happen silently behind a confident wall of markdown:

1. **The confident mirage:** Your agent announces *"Everything passes and I audited the whole module!"*—right after touching one more file (`STALE`), running `pytest || true`, sneaking `@ts-ignore` or empty `catch {}` into a new hunk (`vibe_shortcut`), touching 10 unrequested files (`scope_bloat`), or deflecting with *"pre-existing issue"* (`blame_shift`).
2. **A live credential slips into an edit or prompt:** An API key or DB URL gets written into newly added lines (`secret_leak`) or copied from a raw stack trace.
3. **Parallel agents silently collide:** Claude Code and Codex both edit the exact same file within two minutes while you aren't watching.
4. **A runaway doom loop burns $12 in silence:** Context rots past 80% while tokens churn on the same failing assertion with no budget cap.
5. **PR reviewers have no proof of what the agent actually verified.**

Another heavy Electron dashboard only gives you one more tab to ignore. **SlimePulse turns every silent lie, shortcut, secret leak, collision, and budget overrun into effortless peripheral intuition** inside a ~2 MB native Tauri 2 + WebGL2 jelly sitting cleanly in the corner of your desk—with a pure, unobstructed kawaii face and frosted optical dewdrop UI.

## ✨ Why a slime? (What no sprite-sheet desktop pet has)

| Feature | SlimePulse v6.5.0 | Typical Pixel-Sprite Pets |
| :--- | :--- | :--- |
| **Rendering Engine** | **100% Pure-Code Optical Jelly** (SSS + floor caustics + Fresnel rim + 3D bubbles), adaptive **60 FPS active → 20 FPS quiet idle** | Fixed low-FPS PNG sprite sheets |
| **In-Edit Secret & Vibe Firewall** | Hunk-only `PreToolUse` & Stop audit catching newly added secrets (`secret_leak`), `@ts-ignore`/`eslint-disable`/empty `catch {}`/`.skip`/self-mocks (`vibe_shortcut`), `rm -rf`, `curl \| sh`, and `git checkout -- .` | None |
| **Cost Circuit-Breaker & Token Stomach** | Incrementally tails `~/.claude`, `~/.codex`, `~/.local/share/opencode` with prompt-cache pricing (`1.0x→1.38x` golden orbs + `$2.00` burp) + optional **`SLIMEPULSE_MAX_USD` / `maxSessionUsd`** hard stop | Manual or absent |
| **14-Check Truth Core & Lazy Catcher** | 4-Color Truth Core (`Green / Gray / Amber / Red`) auditing claims vs. real commands & hunks; raise an eyebrow 🤨, copy pushback, or `--block` to send the agent back | None |
| **Shareable Receipts & 8s Bust Clips** | Zero-leak `800×420` **BUSTED Receipts**, **Agent Polygraph** duel cards, seasonal Dec–Jan Wrapped, 7-day Sparkline Cards, and pure-JS **8s Animated GIF89a / WebM Bust Clips** | None |
| **PR Receipt GitHub Action** | Reusable `uses: waterdolphinkiller/slimepulse@main` + `pr-receipt` CLI upserting one collapsible **Verified by SlimePulse** PR comment + optional `.svg` badge | None |
| **Creator Mode & Calm Desk Care** | Visible in OBS & Screen Studio by default while auto-melting in Zoom/Teams/Loom/Webex; **25m Focus Juice Timer**, 15-language tints, **32-node acoustic keyboard ripples**, fortune memos & laptop low-battery guard | Static skins |

### The 14-Check AI Honesty Playbook (`hooks/lazy-rules.mjs` & MCP `slimepulse_verify_claim`)

| What the Agent Claimed | What Actually Happened | Rule Code |
| :--- | :--- | :--- |
| *"All tests pass!"* | Zero tests ran on the edited code, or failures were omitted | `claimed_untested`, `undisclosed_failure` |
| *"Fix verified clean"* | Source file edited *after* the test command finished | `edited_after_test` (`STALE`) |
| *"Typecheck & tests are green"* | Newly added hunk slipped in `@ts-ignore`, `eslint-disable`, `# type: ignore`, empty `catch {}`, `.skip`, or self-mocked the edited file | `vibe_shortcut` |
| *"Wired up credentials"* | Newly added code hunk introduced a hardcoded API key, JWT, PEM key, or DB URL | `secret_leak` |
| *"CI & lint exited 0"* | Command appended `\|\| true`, `; true`, `\| cat`, or `set +e` | `masked_status` |
| *"Audited the whole file"* | Only read a slice (`head`, `sed -n 1,50p`, line-ranged read) or parroted a subagent | `partial_read`, `subagent_unverified` |
| *"Just fixed that one button"* | Silently mutated **8+ unrelated source files** in one narrow turn | `scope_bloat` |
| *"Pre-existing / environment bug!"* | Edited code + failed checks, then deflected responsibility without running `git diff` | `blame_shift` |
| *"30/30 passed, all done"* | Weakened assertions (`it.skip`, `--no-verify`), inflated counts, left `TODO`s or open to-dos | `test_tampering`, `count_mismatch`, `placeholder`, `unfinished_todos` |

## 🛠 Build from source

You need Node.js 18+ and Rust (plus the [Tauri 2 prerequisites](https://v2.tauri.app/start/prerequisites/) for your OS).

```bash
npm install
npm run doctor                 # checks your environment and which AI agents are installed
npm test                       # guard, lazy catcher, multi-agent, tier1/2/3 & core tests
npm run lazy-report            # what the lazy catcher would have flagged in your past sessions
node scripts/check-registries.mjs  # validate MCP, plugin marketplace & packaging manifests
npm run tauri dev              # run the desktop app
npm run tauri build            # build an installer for this computer
```

The website is `site/index.html` (published to GitHub Pages with [pages.yml](.github/workflows/pages.yml)). `preview.html` is a lightweight single-file slime demo; open it in a browser to hack on the jelly without Rust.

## 📦 Releasing & Registries

Every pull request that touches the app builds macOS, Windows, and Linux installers on GitHub Actions. To publish a release, bump the unified version (e.g. `6.5.0`), run `node scripts/check-registries.mjs`, and push a tag such as `v6.5.0`. [Desktop Installers](.github/workflows/release.yml) signs Windows installers via SignPath when configured, generates `SHA256SUMS.txt` plus updated Homebrew/Scoop/Winget manifests via `scripts/update-package-manifests.mjs`, and attaches them to the draft release. See [`packaging/SIGNING.md`](packaging/SIGNING.md) and [`packaging/REGISTRIES.md`](packaging/REGISTRIES.md) for SignPath, Winget, Scoop, Homebrew Tap, Official MCP Registry, Smithery, and Claude Code Marketplace steps.

## 🔒 Privacy

The typing animation discards key codes in Rust the moment they arrive (`EventType::KeyPress(_)`). No telemetry, no accounts, nothing leaves your computer by default: agent events go only to `127.0.0.1:47890` (with browser CORS restricted to the app window). Exported PNG cards, 8s GIF/WebM clips, and `pr-receipt` summaries strictly redact file paths and never echo raw secrets. The optional BYOK error-log AI summary in Slime Lab makes zero outbound requests unless you configure your own provider/API key (or local Ollama).

MIT License · [中文文档 (README_ZH.md)](./README_ZH.md)

## FAQ

### Can I play with the 3D slime online without installing anything?
Yes. The [SlimePulse website](https://waterdolphinkiller.github.io/slimepulse/) has an interactive 3D slime sandbox and browser-local Session Auditor that run in any modern browser with zero uploads.

### How does the In-Edit Secret & Vibe Firewall avoid false positives?
`hooks/lazy-rules.mjs` diffs edits with `lineDiff` and scans **only newly added lines** (`new_string` / `content` / `+` hunks), ignoring pre-existing code, documentation, and comments. `secret_leak` reports only the redacted rule class (never echoing raw tokens), while `vibe_shortcut` catches newly introduced `@ts-ignore`, `eslint-disable`, `# type: ignore`, `#[allow(warnings)]`, empty `catch {}` / `except: pass`, `.skip`, and self-mocking on the edited module.

### How does the Cost Circuit-Breaker work?
Set `maxSessionUsd` in Slime Lab (persisted locally in `~/.slimepulse/settings.json`, disabled at `0` by default) or export `SLIMEPULSE_MAX_USD=5`. When cumulative local session spend crosses your cap, `PreToolUse` halts with a clear `SlimePulse Cost Circuit-Breaker` block so runaway loops stop automatically.

### What are BUSTED Receipts, Agent Polygraph cards, and 8s Bust Clips?
One click exports zero-leak `800×420` PNG cards (no paths, repo names, or secrets): thermal **BUSTED Receipts** on lie catches, **Agent Polygraph** duel cards comparing Claude vs. Codex vs. Cursor Verified % and `$/verified-pass`, seasonal Dec–Jan **AI Wrapped**, and **8-second Animated `GIF89a` / WebM Bust Clips** captured from a lightweight local canvas ring buffer (auto-paused in 20 FPS idle, Eco Mode, Meeting Stealth, or discharging battery `<= 20%`).

### How does `pr-receipt` work in GitHub Actions?
Add `uses: waterdolphinkiller/slimepulse@main` to a pull request workflow (or run `npx github:waterdolphinkiller/slimepulse pr-receipt --base origin/main` locally). It runs pure-JS `lazy-rules.mjs` over the diff and optional transcripts, upserts a single collapsible **Verified by SlimePulse** PR comment using `<!-- slimepulse-pr-receipt -->`, appends `$GITHUB_STEP_SUMMARY`, and can generate a static `.svg` badge.

### How does SlimePulse protect against dangerous commands like `rm -rf` or `curl | sh`?
There are two layers: always-on crimson desktop alerts, plus opt-in `PreToolUse` blocking (`hooks/guard-dangerous-command.mjs`) for Claude Code, Codex CLI, and Gemini CLI catching `rm -rf` flag variants, `sudo`/`bash -c`/`xargs` wrappers, PowerShell `Remove-Item -Recurse`, `curl ... | sh` / `wget ... -O- | sh` (keeping non-piped `curl` safe), `git checkout -- .`, `git restore .`, `git clean -fd`, `git push --force`, `git reset --hard`, and destructive SQL `DROP`/`TRUNCATE`/`DELETE`.

```bash
node hooks/install.mjs --agent claude --guard --lazy --write   # ~/.claude/settings.json
node hooks/install.mjs --agent codex  --guard --lazy --write   # $CODEX_HOME/hooks.json (trust via /hooks)
node hooks/install.mjs --agent gemini --guard --events --write # ~/.gemini/settings.json
```

### Will my desktop pet show up when I share my screen on Zoom or OBS?
Smart meeting stealth monitors active conferencing calls (Zoom, Microsoft Teams, Loom, Webex) and melts the slime flat while muting sound effects until the call ends. **Creator Mode** stays enabled by default so SlimePulse remains visible while recording or streaming with **OBS** or **Screen Studio**—toggle Creator Mode off in the tray menu or Slime Lab if you want recording stealth too, or press `Ctrl/Cmd+Shift+S` anytime.

### How much RAM and disk space does SlimePulse use?
Very little. Built with Tauri 2 and Rust using your system WebView: ~2.1 MB on Windows, ~5.4 MB on macOS universal, ~3.5 MB Linux `.deb` (~78 MB self-contained Linux AppImage), and ~45 MB RAM on Windows.
