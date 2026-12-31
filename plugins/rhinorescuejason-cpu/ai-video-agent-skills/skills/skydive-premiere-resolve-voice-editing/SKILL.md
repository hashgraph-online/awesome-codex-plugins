---
name: skydive-premiere-resolve-voice-editing
description: Voice-to-keyboard-shortcut editing runbook for Adobe Premiere Pro, DaVinci Resolve, CapCut Desktop & Final Cut Pro with OpenAI Skydive, Freefall, or Opensky — eliminating timeline pixel drift and destructive ripple-delete mistakes.
license: MIT
upstream_projects:
  - https://github.com/rhinorescuejason-cpu/voice-nle-macros-mcp (MIT zero-dependency Voice NLE Macros MCP & CLI, Official MCP Registry)
  - https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp (MIT Glama A-rated CMX 3600 .edl & FCPXML v1.10 exporter)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT Glama A-rated -14 LUFS & 9:16 safe-zone QC MCP)
source: https://shortscutai.com/skills/skydive-premiere-resolve-voice-editing
---

# Voice Video Editing for Premiere Pro, DaVinci Resolve, CapCut & FCPX (Skydive / Freefall / Opensky)

Use this workflow whenever a creator wants hands-free voice editing inside an NLE without suffering from tiny-icon pixel misses, slow screenshot loops, or accidental timeline wipes.

## Core Rule: Keyboard Shortcuts Over Pixel Clicks
Never ask a vision desktop agent to pixel-click a 14px razor blade or drag a trim handle on a dense timeline when a 1-key NLE shortcut exists:

| Spoken Intent | Premiere Pro (macOS / Win) | DaVinci Resolve (macOS / Win) | CapCut (macOS / Win) | Final Cut Pro (macOS) |
| --- | --- | --- | --- | --- |
| Save checkpoint | `Cmd+S` / `Ctrl+S` | `Cmd+S` / `Ctrl+S` | `Cmd+S` / `Ctrl+S` | `Cmd+S` |
| Play / Pause | `Space` | `Space` | `Space` | `Space` |
| Split at playhead | `Cmd+K` / `Ctrl+K` | `Cmd+B` / `Ctrl+B` | `Cmd+B` / `Ctrl+B` | `Cmd+B` |
| Ripple trim start | `Q` | `Cmd+Shift+[` / `Ctrl+Shift+[` | `Q` | `Opt+[` |
| Ripple trim end | `W` | `Cmd+Shift+]` / `Ctrl+Shift+]` | `W` | `Opt+]` |
| Add hook/B-roll marker | `M` | `M` | `M` | `M` |
| Undo immediately | `Cmd+Z` / `Ctrl+Z` | `Cmd+Z` / `Ctrl+Z` | `Cmd+Z` / `Ctrl+Z` | `Cmd+Z` |
| Open Export dialog | `Cmd+M` / `Ctrl+M` | `Shift+8` | `Cmd+E` / `Ctrl+E` | `Cmd+E` |

## Step 1: Install & Run `voice-nle-macros-mcp` (Zero Dependencies)
```bash
git clone https://github.com/rhinorescuejason-cpu/voice-nle-macros-mcp ~/Projects/voice-nle-macros-mcp
cd ~/Projects/voice-nle-macros-mcp

# Translate a spoken request into exact Premiere shortcuts
node ./bin/voice-nle-macros-mcp.mjs translate --nle premiere --os macos --command "split here, ripple trim start, and add marker"

# Audit risky commands before running
node ./bin/voice-nle-macros-mcp.mjs audit --commands "ripple delete|export"

# Decide: keep in voice desktop agent vs hand off to EDL/FFmpeg MCP
node ./bin/voice-nle-macros-mcp.mjs handoff --clips 15 --captions --lufs --safezone
```

## Step 2: Enforce 3 Non-Negotiable Safety Guardrails
1. **Checkpoint First:** Always execute `Cmd+S` / `Ctrl+S` before any `ripple delete` or batch trim.
2. **Single-App Focus Lock:** Enable Freefall's **Private (single-app) mode** or lock Opensky to the NLE window so global keystrokes (`Q`, `W`, `Space`, `Shift+Delete`) never leak into Slack, Finder, or Chrome.
3. **Emergency Stop Ready:** Keep **`Cmd+Z` / `Ctrl+Z`** and **`Esc` x2 within 1 second** ready at all times.

## Step 3: Automatic EDL / Cloud Handoff Threshold
- **1–5 interactive timeline nudges, hook markers, or accessibility playback:** Stay in Skydive / Freefall / Opensky with keyboard macros.
- **6+ cuts, 30+ min podcasts, -14 LUFS loudness, or 9:16 safe-zone proof:** Switch immediately to deterministic local `video-edl-nle-mcp` (CMX 3600 `.edl` / FCPXML v1.10) + `video-qc-mcp`, or drop into Submagic / Vizard.ai for 3-minute animated social Shorts.

## Companion Links
- **Honest Review:** https://shortscutai.com/compare/openai-skydive-premiere-pro-vs-freefall-opensky
- **MCP Server (MIT):** https://github.com/rhinorescuejason-cpu/voice-nle-macros-mcp
