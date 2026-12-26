---
name: freefall-mcp-macos-agent-setup
description: Cross-platform (macOS 14+ & Windows 10/11) verified setup runbook to give Antigravity, Cherry Studio, ChatWise, Claude Desktop, Cursor, Windsurf, Cline, Claude Code, or Codex Computer Use via walidboulanouar/freefall—with honest Skydive speed comparison, API-first tuning, Kimi temperature=1 fix, LM Studio (:1234) fix, and 9 chat clients.
license: MIT
upstream_projects:
  - https://github.com/walidboulanouar/freefall (MIT open-source alternative to OpenAI Skydive with macOS app, Windows Win32 CLI & MCP server)
  - https://github.com/rhinorescuejason-cpu/freefall-anywhere (MIT zero-dependency 12-model x 9-client x macOS/Windows configurator, MCP server & vision probe)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated Video QC MCP for recorded screen demos)
source: https://shortscutai.com/skills/freefall-mcp-macos-agent-setup
---

# Universal Freefall Computer Use Setup (macOS + Windows · Honest Speed Guide · Any Model · 9 Chat Clients)

Follow this battle-tested, safety-first runbook when setting up **[`walidboulanouar/freefall`](https://github.com/walidboulanouar/freefall)** across **macOS 14+ or Windows 10/11** with **[`freefall-anywhere`](https://github.com/rhinorescuejason-cpu/freefall-anywhere)**.

---

## Honest Reality Check: How to Get Closest to OpenAI Skydive Speed (API-First, Not Chat-Window Round-Trips)
Be upfront with the user before they start—**open-source Freefall does not match OpenAI Skydive's native streaming latency if driven step-by-step from a chat window**:

1. **Fastest Path (0.4s–1.5s/step): Direct Cloud Vision API in Freefall's Brain (`Freefall.app` `⌃Space` or 1-shot `freefall_run_task`)**
   - Configure a fast **non-reasoning** cloud Vision API (`gemini-3.1-flash-lite`, Gemini Live, OpenAI Realtime, or `qwen-vl-plus`), set `max_edge = 1024`, `jpeg_quality = 60`, and `decider = "local"` in `config.toml`.
   - Either talk/type directly inside **`Freefall.app` (`⌃Space`)** or send **one** `freefall_run_task(text="...")` MCP call so Freefall executes the full multi-step sequence locally without chat-window latency.
2. **Why Step-by-Step Chat-Window MCP (`freefall_observe` + `freefall_act`) Feels Slow:**
   - Sending screenshots back and forth through a long chat session adds 10–30s per click and burns context tokens. Reserve `freefall_observe` + `freefall_act` for surgical one-off checks; never pixel-click complex web code editors (use Playwright / Chrome DevTools MCP for browsers, and Freefall for native desktop apps without APIs).
3. **Local 9B Models = Privacy, Not Speed:**
   - Local LM Studio (`qwen/qwen3.5-9b`) averages **~6.7s/step**—great for 100% offline privacy, too slow for live Skydive-like interaction.
4. **Text-Only DeepSeek Hybrid Dual-Brain:**
   - DeepSeek-R1/V3 cannot read raw screenshots directly. Run DeepSeek inside Cherry Studio / ChatWise / Cline to issue high-level `freefall_run_task` goals while Freefall's Brain uses a fast Vision API as its eyes.

---

## 4 Real Pitfalls We Hit & Exact Fixes
1. **Kimi K2.5 / K2.7 / K3 HTTP 400 (`invalid temperature: only 1 is allowed`):**
   - Upstream `src/freefall/providers/openai_compatible.py` hardcodes `"temperature": 0.2`. Patch it to `"temperature": 1 if model.lower().startswith("kimi-") else 0.2` and set `max_tokens = 1600` (since Kimi K2.7/K3 reasoning models do not allow `thinking: disabled`).
   - Real macOS test (`kimi-k2.7-code-highspeed`): **0.38s** first click, **1.18s** form fill, **11.65s** total for an 8-step browser submission; complex pages can still trigger ~6.6s reasoning chains.
2. **LM Studio (`:1234`) Instant `error` on GUI `Local`:**
   - Freefall's macOS GUI `Local` hard-maps to Ollama (`:11434`). Map both `ollama` and `lmstudio` to `http://localhost:1234/v1` under `[base_urls]` in `~/.config/freefall/config.toml`.
3. **`mode unavailable on this client` When Switching to `drive`:**
   - Enabling `Allow Drive mode` in Settings only unlocks the option—you must also switch the menu-bar popover from `Dry-run` to `Drive` (and reconnect/restart `Freefall.app` if an older session is still open).
4. **5px Coordinate Misses on Dense UIs:**
   - Turn on **Private (single-app) mode** so Freefall exposes macOS Accessibility element IDs (`press #12`, `type #5 "..."`) instead of guessing raw pixels.

---

## Step 1: Install Freefall in an Isolated Folder (macOS or Windows)

### macOS 14+ (Native SwiftUI Menu-Bar App + Python Brain)
```bash
mkdir -p ~/Projects
git clone --depth 1 https://github.com/walidboulanouar/freefall ~/Projects/freefall
cd ~/Projects/freefall
make app && make doctor
open ~/Projects/freefall/app/build/Freefall.app
```
*(Do **not** move the ad-hoc signed `Freefall.app` after granting macOS TCC permissions.)*

### Windows 10 / 11 (Experimental Win32 Python CLI + `freefall mcp`)
```powershell
mkdir $HOME\Projects -Force
git clone --depth 1 https://github.com/walidboulanouar/freefall "$HOME\Projects\freefall"
cd "$HOME\Projects\freefall"
python -m venv .venv
.\.venv\Scripts\pip install -e .
.\.venv\Scripts\freefall.exe doctor
.\.venv\Scripts\freefall.exe run --provider fake:demo --decider local --text "show me a dry run"
```

---

## Step 2: Generate Speed-Tuned `config.toml` & MCP Config (`freefall-anywhere`)
```bash
git clone https://github.com/rhinorescuejason-cpu/freefall-anywhere ~/Projects/freefall-anywhere
cd ~/Projects/freefall-anywhere

# Generate speed-tuned config.toml (max_edge=1024, jpeg_quality=60, decider=local) + MCP JSON
node ./bin/freefall-anywhere.mjs generate --os macos --provider gemini --client antigravity
node ./bin/freefall-anywhere.mjs generate --os windows --provider kimi-cn --client cherry-studio
node ./bin/freefall-anywhere.mjs generate --os windows --provider deepseek-hybrid --client cline

# Probe vision support & latency with a 68-byte 1x1 PNG before going live
node ./bin/freefall-anywhere.mjs check-vision --provider kimi-cn --model kimi-k2.7-code-highspeed
```

---

## Step 3: Mandatory Safety Guardrails (Both OSes)
1. Never store plaintext API keys in `config.toml`; export env vars (`GEMINI_API_KEY`, `MOONSHOT_API_KEY`, `DASHSCOPE_API_KEY`) or keep them in a `chmod 600` local env file.
2. Keep `dry_run = true` and `confirmations = true` until your first test passes; turn **OFF** `Let the model see Freefall`; use **Private mode** with cloud APIs.
3. **Universal Emergency Stop:** Press **`Esc` twice within 1 second** on macOS or Windows.

## Companion Links
- **100% Local Web Config Generator:** https://shortscutai.com/calculators/freefall-mcp-config-generator
- **Universal CLI & MCP Server (`freefall-anywhere`, MIT):** https://github.com/rhinorescuejason-cpu/freefall-anywhere
- **Honest Freefall vs OpenAI Skydive Review:** https://shortscutai.com/compare/freefall-vs-openai-skydive-for-video-creators
