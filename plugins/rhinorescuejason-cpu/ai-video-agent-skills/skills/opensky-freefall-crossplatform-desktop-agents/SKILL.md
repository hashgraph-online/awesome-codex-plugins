---
name: opensky-freefall-crossplatform-desktop-agents
description: Cross-platform selection, speed tuning, and safety routing guide for open-source OpenAI Skydive alternatives — walidboulanouar/freefall (6.6k★) and saadkamal/opensky (865★) across macOS, Windows, and Linux.
license: MIT
upstream_projects:
  - https://github.com/walidboulanouar/freefall (6.6k★ MIT macOS native SwiftUI + Python Brain & MCP)
  - https://github.com/saadkamal/opensky (865★ cross-platform macOS/Windows/Linux open-source Skydive alternative)
  - https://github.com/rhinorescuejason-cpu/freefall-anywhere (MIT macOS+Windows 12-VLM & 9-client configurator MCP)
  - https://github.com/rhinorescuejason-cpu/voice-nle-macros-mcp (MIT NLE keyboard-shortcut macro MCP)
source: https://shortscutai.com/skills/opensky-freefall-crossplatform-desktop-agents
---

# Opensky (865★) vs Freefall (6.6k★): Cross-Platform Desktop Agent Playbook

Use this decision & tuning playbook when setting up an open-source OpenAI Skydive alternative on **macOS, Windows, or Linux** for creator demos, software tutorials, or hands-free desktop tasks.

## 1. Pick the Right Tool for the Job (Stop Using Pixel-Clicking Everywhere)

| Task Type | Best Tool | Why |
| --- | --- | --- |
| Live macOS tutorials, Guide callouts, Private single-app masking | **`walidboulanouar/freefall` (6.6k★)** | Native macOS ScreenCaptureKit, `#N` Accessibility IDs, Background + Guide modes, built-in `freefall mcp` |
| Cross-platform Windows / Linux + macOS voice desktop control | **`saadkamal/opensky` (865★)** | Built from day one for macOS, Windows, and Linux without macOS-only SwiftUI requirements |
| Complex web forms, SaaS dashboards, Monaco/CodeMirror editors | **Playwright / Chrome DevTools MCP** | DOM selectors never miss by 5px and never stall on popups or window focus changes |
| Adobe Premiere Pro / DaVinci Resolve / CapCut / FCPX editing | **`voice-nle-macros-mcp` + `video-edl-nle-mcp`** | Deterministic keyboard shortcuts for 1–5 nudges; CMX 3600 `.edl` / FCPXML for 6+ cuts |

## 2. Speed Tuning Rules (Learned From Real Benchmarks)
1. **Use Direct API Inside the Agent, Not Step-by-Step Chat-Window MCP:**
   - Calling `observe` + `act` back and forth through a long chat window adds **10–30s per click**. Use the native app voice/text trigger or a **single** 1-shot task delegation.
2. **Pick a Non-Reasoning Vision API for Low Latency:**
   - Fast non-reasoning VLMs (`gemini-3.1-flash-lite`, `qwen-vl-plus`, OpenAI Realtime) deliver **0.4–1.5s/step**.
   - Reasoning models (e.g. `kimi-k2.7-code-highspeed` with mandatory thinking) can hit **0.38s** on simple clicks (with `temperature: 1` patch!) but spike to **~6.6s** on dense screens.
   - Local 9B VLMs (`qwen/qwen3.5-9b` via LM Studio) average **~6.7s/step** — great for 100% offline privacy, not live Skydive speed.
3. **Trim Vision Payload Size:**
   - Cap screenshots at `max_edge = 1024`, `jpeg_quality = 60`, `decider = "local"`.
4. **Prevent Popup / Occlusion Failures:**
   - Close notification banners, disable Do Not Disturb popups, turn OFF "Let the model see agent overlay", and lock to one target window before starting a multi-step run.

## 3. Security & Non-Destructive Guardrails
- Never commit API keys to `config.toml`; store secrets in `chmod 600` local env files or OS Keychain.
- Keep `dry_run = true` and `confirmations = true` for first runs on any new app.
- Never leave an unattended desktop agent running on banking, email send, or destructive delete screens.

## Companion Links
- **Honest Skydive vs Freefall vs Opensky Review:** https://shortscutai.com/compare/openai-skydive-premiere-pro-vs-freefall-opensky
- **Free Local Config Generator (216 Combinations):** https://shortscutai.com/calculators/freefall-mcp-config-generator
