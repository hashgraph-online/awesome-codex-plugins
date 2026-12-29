---
name: editroom-mcp-mac-shorts-workflow
description: "Drive robbietilton/Editroom (MIT native Apple Silicon video editor) from Claude, Claude Code, Codex, or Antigravity via Editroom --mcp to cut Shorts, sync to music beats, isolate voice, apply captions, and export -14 LUFS locally."
license: MIT
upstream_projects:
  - https://github.com/robbietilton/Editroom (MIT native macOS Apple Silicon video editor with built-in MCP server)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT 9:16 safe-zone & -14 LUFS QC MCP)
  - https://ffmpeg.org/ (Optional FFmpeg/FFprobe post-export loudness verification)
source: https://shortscutai.com/skills/editroom-mcp-mac-shorts-workflow
---

# Editroom (MIT) Native Mac MCP Shorts & Beat-Cut Workflow Skill

Use this workflow when working on an **Apple Silicon Mac (`macOS 14+`)** with **Editroom** (`robbietilton/Editroom`, MIT, ~7.5 MB native Swift/Metal editor) connected to **Claude Desktop**, **Claude Code**, **ChatGPT/Codex**, or **Antigravity** over Editroom's built-in MCP server (`Editroom --mcp`).

## Requirements & Guardrails (Confirm With User First)
1. **Platform Check:** Editroom requires **macOS 14 or later on Apple Silicon** (Local on-device Magic requires macOS 26+ Apple Intelligence; external MCP control works via your existing Claude, Claude Code, ChatGPT/Codex, or Antigravity client with no extra API keys).
2. **Non-Destructive Timeline Edits:** Every Editroom MCP tool call is recorded as a reversible undo step via `history` (`action: "undo"` / `"redo"`). Always save a copy or confirm target project file (`.room`) before overwriting exports.
3. **Never Guess Asset or Clip IDs:** Always inspect the open timeline (`get_project`) and library (`list_media`) before calling mutating edit tools.

## Step 1: Connect Editroom's Built-In MCP Server (`Editroom --mcp`)
Download the latest signed DMG from `https://github.com/robbietilton/Editroom/releases/latest`, drag **Editroom** to `/Applications`, open **Settings > Magic**, and click Connect for your agent client:
- **Claude Desktop:** Editroom generates and opens a `.mcpb` extension automatically.
- **Claude Code:** Editroom runs `claude mcp add` to register `Editroom --mcp`.
- **ChatGPT / Codex:** Editroom adds `[mcp_servers.editroom]` to `~/.codex/config.toml`.
- **Antigravity:** Editroom adds `editroom` to `~/.gemini/config/mcp_config.json`.

## Step 2: Inspect Project, Import Footage & Analyze Moments (Read-First)
Start every agent session by reading timeline and library state using Editroom's verified MCP tools:
1. Call `get_project` to inspect current sequence size, frame rate, tracks, markers, and existing clips (or `new_project` / `open_project` to open a `.room` file).
2. Call `list_media` (or `import_media` on the user's approved local media folder) to obtain exact `asset_id` values.
3. For talking-head footage, call `get_transcript` (on-device transcription) and `analyze_media` (best visual moments scored for focus/exposure) or `search_media` to locate key scenes without uploading raw video to the cloud.
4. For vertical Shorts/Reels/TikTok, call `set_sequence` to configure `1080×1920` (`30fps` or source frame rate) before laying down clips.

## Step 3: Assemble Cut, Beat-Sync, Voice Isolation & Captions via MCP
Execute structured timeline operations (each reversible with `history`):
1. **Rough Cut / Beat-Sync Montage:** Use `auto_edit` (builds a cut from best moments and cuts to music beats) or place specific segments precisely with `add_clip`, `trim_clip`, `split_clip`, `remove_range`, and `set_speed_ramp`.
2. **Framing & Visual Polish:** Use `set_transform` (position/scale/zoom for 9:16 subject framing), `set_grade` / `list_looks`, and `set_transition` (dissolve, dip to black, wipe).
3. **Audio Cleanup & Captions:** Enable voice isolation via `set_effects`, tune track/clip levels and fades with `set_audio` / `set_track`, and generate word-timed captions with `set_captions` (plus opening hook banners via `add_title` / `set_title_style`).
4. **Spot-Check Frames:** Call `get_frame` at the opening (`t=0.5s`), mid-clip, and caption peak to confirm framing and safe-zone clearance before exporting.

## Step 4: Export With `-14 LUFS` Target & Verify Output
1. Call `save_project`, then trigger background rendering with `export` (targeting `-14 LUFS` for YouTube Shorts/TikTok/Reels) and poll completion with `export_status`.
2. Verify the exported MP4 locally with `ffprobe` and `ffmpeg` `ebur128` (or `video-qc-mcp`):
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate -of compact ./export_9x16.mp4
ffmpeg -hide_banner -i ./export_9x16.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 10
```
3. Preview vertical safe-zone margins free at https://shortscutai.com/calculators/shorts-safe-zone-checker (keep captions clear of top `14%`, bottom `24%`, and right `17%` UI chrome).

## On Windows/Linux or Prefer Zero-Setup Cloud Shorts?
- **Full comparison (Editroom vs Descript, Submagic & Vizard):** https://shortscutai.com/compare/editroom-vs-descript-submagic-vizard
- **3-minute viral animated captions & B-roll (any OS):** https://shortscutai.com/tools/submagic
- **Automated talking-head highlight clipping (any OS):** https://shortscutai.com/tools/klap
- **Multi-speaker podcast clipping & auto-reframing (any OS):** https://shortscutai.com/tools/vizard
