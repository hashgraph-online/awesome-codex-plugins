---
name: sfxmint
description: "Lightweight router skill for SFXMint (CC0 1.0 sound effects, seamless BGM, curated sets, and optional AI audio/voice/video foley). Connects Remote OAuth 2.1 MCP, discovers live cloud capabilities, and routes to focused game, video, or UI audio skills."
---

# SFXMint — audio skill router

SFXMint (`https://sfxmint.com`) provides free CC0 1.0 sound effects and seamless looping BGM (WAV, MP3, OGG, `?trim=1` cuts with measured acoustics/LUFS/SHA-256), zero-AI-cost DSP tools (`layer_sounds`, `derive_variations`, and `export_video_timeline` — a 5-Bus Cinema Audio Mixer & NLE Timeline Exporter rendering `-14 LUFS` stereo masters + optional 5-bus stems with `mix_preset`, `bgm:<track_id>` sidechain ducking, DaVinci FCPXML / Premiere XML / Remotion JSON), plus optional AI generation for custom SFX, packs, locked character voices, ambience, seamless BGM, and video foley.

## 1. Live cloud access (auto-sync, never rely on memorized lists)

- **Remote OAuth 2.1 MCP (recommended, zero API key to copy)**: connect `https://sfxmint.com/mcp/oauth` (full cross-client onboarding at `https://sfxmint.com/setup.md`). Follow live MCP `tools/list`, `initialize` instructions, and MCP resources (`sfxmint://capabilities`, `sfxmint://skills/*`) so newly added tools, sets, and workflows work automatically.
- **Thin Dynamic CLI (zero idle MCP context tokens)**: `npx sfxmint tools`, `npx sfxmint help <tool>`, `npx sfxmint guide`, `npx sfxmint call <tool> '<json>'`, or `npx sfxmint add --set <id>`.
- **Keyless REST discovery**: `GET https://sfxmint.com/api/v1/capabilities` (current live counts, sets, BGM collections, tools, and hosted skills), plus `/api/v1/sets`, `/api/v1/roles`, `/api/v1/music/collections`, `/api/v1/search?q=...&response=structured&via=skill`, and `https://sfxmint.com/llms.txt`.

## 2. Load the focused skill for this project

Install the official skill pack (`npx skills add sfxmint/sfxmint-skills`) or read the hosted Markdown / MCP resource directly:

- **Games (2D/3D web, Godot, Unity, Roblox, Pygame)**: `https://sfxmint.com/skills/game-audio.md` (`sfxmint://skills/game-audio`)
- **Videos & motion graphics (Remotion, Motion Canvas, FFmpeg, shorts)**: `https://sfxmint.com/skills/video-foley.md` (`sfxmint://skills/video-foley`)
- **Web & desktop apps (React, Next.js, Electron, Tauri UI)**: `https://sfxmint.com/skills/ui-sounds.md` (`sfxmint://skills/ui-sounds`)

## 3. Universal guardrails

1. **Free CC0 library first & never invent URLs**: use live roles, sets, `batch_search_sounds`, `search_sounds`, and `search_music` before paid AI generation; prefer `trimmed_wav_url` (`?trim=1`) for tight hits/clicks and `loop_wav_url` for seamless loops; use only URLs returned live.
2. **Scale auditioning**: for 1–3 events, pick and download one best cue per event directly; for 4+ events, create one zero-credit `/listen` page (`create_listen_page`) with ~3 candidates per event.
3. **Never pay silently or substitute oscillator beeps**: ask before paid AI generation, relay any `429` / `connect_url` / `pay_url` / `buy_url` verbatim, and wire permanent CORS-enabled `trimmed_mp3_url` / `mp3_url` in web prototypes awaiting local download auth (browser playback is free and uncounted).
4. **Provenance & disclosure**: record downloaded originals, `page_url` (never temporary signed `g=` URLs), license (`CC0-1.0` for library; commercial project license for AI takes), and SHA-256 hashes in `SOUNDS.md`; note AI disclosure for Steam/itch.io (`https://sfxmint.com/guides/steam-ai-disclosure-sound-effects`).
5. **Visual game assets**: for transparent 512px icons, 9-slice UI kits, and VFX particle masks, use SFXMint's sister site GFXMint via Remote MCP (`https://gfxmint.com/api/mcp?ref=sfxmint`, docs at `https://gfxmint.com/mcp`).
