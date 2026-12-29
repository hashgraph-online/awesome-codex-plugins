---
name: autoclip-mcp-local-clipper
description: "Connect Claude Code, Cursor, Codex, or Antigravity to zhouxiaoka/autoclip (MIT) via uvx autoclip-mcp to clip podcasts, YouTube links, and OBS streams locally with style templates and -14 LUFS QC."
license: MIT
upstream_projects:
  - https://github.com/zhouxiaoka/autoclip (MIT local-first AI clipper & autoclip-mcp server)
  - https://github.com/rhinorescuejason-cpu/video-qc-mcp (MIT 9:16 safe-zone & -14 LUFS QC MCP)
  - https://ffmpeg.org/ (Required local FFmpeg on PATH for rendering and loudness audit)
source: https://shortscutai.com/skills/autoclip-mcp-local-clipper
---

# AutoClip (MIT) Local-First Video Clipping & MCP Server Skill

Use this runbook when turning long podcasts, interviews, courses, YouTube/Bilibili URLs, or OBS gaming recordings into vertical Shorts/Reels/TikTok locally using **AutoClip** (`zhouxiaoka/autoclip`, MIT) over its built-in **MCP server (`uvx autoclip-mcp`)**—without recurring per-clip SaaS subscriptions.

## Prerequisites & Guardrails (Confirm With User First)
1. **Local Environment Check:** Verify Python `3.10+` (`3.11` recommended), `uv` (`uvx`), and `ffmpeg` on `PATH` before installing or launching `autoclip-mcp`:
```bash
python3 --version && command -v uvx && command -v ffmpeg
```
2. **Hardware Reality:** Local Whisper transcription and FFmpeg rendering work best on **Apple Silicon Macs** or **NVIDIA CUDA GPUs**. Warn users on thin CPU-only laptops that long 1–3 hour streams take significantly longer.
3. **API Keys vs Zero-API-Key Mode:** AutoClip's `.mcp.json` forwards optional `AUTOCLIP_API_KEY` (or local Ollama/LM Studio models). When the user wants **zero external API keys**, use AutoClip's built-in `clip_zero_api_key` prompt flow (`prepare_media` -> host agent plans clips -> `render_from_plan`).
4. **Rights & Non-Destructive Rule:** Only clip local files or URLs the user owns or has explicit permission to repurpose; never delete or overwrite source recordings.

## Step 1: Register AutoClip's Local MCP Server (`uvx autoclip-mcp`)
Confirm with the user before adding MCP entries to their client config:
- **Claude Code:**
```bash
claude mcp add autoclip -- uvx autoclip-mcp
```
- **Cursor / Windsurf / Codex / Antigravity (`mcp.json`):**
```json
{
  "mcpServers": {
    "autoclip": {
      "command": "uvx",
      "args": ["autoclip-mcp"]
    }
  }
}
```
- *(Optional upstream Claude Code plugin/skill install: `npx skills add zhouxiaoka/autoclip`.)*

## Step 2: Inspect Installed Version, Styles & Local Recordings (Read-First)
Before launching any render job, run read-only discovery calls using AutoClip's verified MCP tools:
1. Call `get_version` to confirm the `autoclip-mcp` server responds cleanly.
2. Call `list_styles` to inspect available visual packaging templates (`editorial`, `street`, `news`, `cinema`, `classic`, plus any configured templates).
3. When clipping local OBS or screen captures, call `list_recordings` (`directory`, `limit`, `since_hours`) to locate the exact absolute file path sorted newest-first—never guess filenames.

## Step 3: Launch Async Clipping Job & Poll Safely
Trigger clipping via `start_quick_output` (or use AutoClip's built-in slash recipes: `clip_podcast_to_shorts`, `clip_obs_gaming_highlights`, `clip_zero_api_key`, `clone_viral_style`, `batch_repurpose_folder`).

Verified `start_quick_output` payload pattern:
```json
{
  "source": "/absolute/path/to/recording.mp4",
  "platforms": ["youtube_shorts"],
  "goal": "highlight",
  "max_clips": 5,
  "portrait_layout": "crop",
  "template": "editorial",
  "instruction": "Extract standalone 30-55s insights with clear opening hooks"
}
```
- Supported `platforms` IDs verified in upstream docs: `tiktok`, `youtube_shorts`, `instagram_reels`, `youtube_long` (>=180s), `douyin`, `xiaohongshu`, `bilibili`.
- For OBS gaming recordings, add `"replay_source": "obs"` and switch `"template": "street"`.
- Poll progress using `get_quick_output_status` (respect `poll_after_sec` and inspect `progress`, `stage`, `eta`, and final `video_path`, `cover_path`, `post`, `kit_path`).
- If the user cancels mid-render, call `cancel_job` so FFmpeg child processes terminate cleanly without deleting already-finished clips.

## Step 4: Post-Export Safe-Zone & `-14 LUFS` Quality Audit
Before publishing any exported vertical MP4 (`video_path`), verify stream specs and loudness locally:
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate -of compact ./clip_01.mp4
ffmpeg -hide_banner -i ./clip_01.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 10
```
- If integrated loudness deviates far from `-14 LUFS` (e.g., `-22 LUFS` raw podcast audio), run our MIT **ffmpeg-lufs-voiceover-mastering** skill (https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering) with `-n` no-clobber output.
- Verify burned captions stay clear of top `14%`, bottom `24%`, and right `17%` UI chrome at https://shortscutai.com/calculators/shorts-safe-zone-checker.

## Prefer Zero-Setup Browser Clipping Without Local Python/GPU?
- **Full local vs cloud comparison (AutoClip vs OpusClip, Klap & Vizard):** https://shortscutai.com/compare/autoclip-vs-opusclip
- **Fast YouTube URL-to-Shorts clipping in the browser:** https://shortscutai.com/tools/klap
- **Multi-speaker podcasts & webinars with split-screen layouts:** https://shortscutai.com/tools/vizard
- **Viral animated captions & B-roll polish:** https://shortscutai.com/tools/submagic
