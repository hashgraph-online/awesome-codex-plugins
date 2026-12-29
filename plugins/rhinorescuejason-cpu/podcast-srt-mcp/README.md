# podcast-srt-mcp

[![CI](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp/actions/workflows/ci.yml)
[![GitHub stars](https://img.shields.io/github/stars/rhinorescuejason-cpu/podcast-srt-mcp?style=social)](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp/stargazers)
[![Glama MCP Server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/podcast-srt-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/podcast-srt-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](package.json)
[![MCP 2024-11-05](https://img.shields.io/badge/MCP-stdio%20JSON--RPC%202.0-purple.svg)](src/mcp-server.mjs)

**Zero-dependency local MCP Server & CLI for podcast and subtitle (`.srt` / `.vtt` / `.ass`) post-production.**

<p align="center">
  <img src="assets/demo-preview.svg" width="840" alt="podcast-srt-mcp 6 local MCP tools overview" />
</p>

> Prefer browser utilities? Try our 100% local [SRT Cleaner](https://shortscutai.com/calculators/srt-subtitle-cleaner) and [Viral Captions Style Previewer & Safe-Zone .ASS Exporter](https://shortscutai.com/calculators/viral-captions-style-previewer).

Clean transcripts and strip spoken fillers, rank viral 25–60s Shorts/Reels hooks from long podcast episodes, shift out-of-sync subtitle timestamps, convert `.srt` to **`1080×1920` safe-zone `.ass` captions**, export YouTube chapters, and master podcast audio to **`-16 LUFS`** (stereo podcast) or **`-14 LUFS`** (YouTube Shorts) via local FFmpeg—with **0 npm dependencies** and **0 API keys**.

---

## Included MCP Tools (6 Tools · Stdio JSON-RPC 2.0)

| MCP Tool | What It Does |
| :--- | :--- |
| **`parse_clean_srt`** | Parses `.srt`/`.vtt` (file or inline), removes timestamps & fillers (`um`/`uh`/`you know`), outputs clean transcript + WPM runtime |
| **`find_short_hooks`** | Scores sliding 25–60s windows across podcast subtitles to extract top non-overlapping Shorts/Reels hooks with 3-second opener previews |
| **`shift_sync_subtitles`** | Shifts every cue by exact milliseconds (`+`/`-`) to fix subtitle drift (`-n` no-clobber) |
| **`convert_srt_to_ass_safezone`** | Converts `.srt`/`.vtt` into styled `1080×1920` `.ass` captions locked to safe-zone margins (`MarginV=480, MarginR=190`) and `<= 4`-word mobile bursts |
| **`export_youtube_chapters`** | Generates ready-to-paste `00:00` YouTube chapter timestamps & show-notes markers |
| **`master_podcast_audio`** | Two-pass linear FFmpeg `loudnorm` mastering for `podcast-stereo` (`-16 LUFS`), `podcast-mono` (`-19 LUFS`), or `youtube-shorts` (`-14 LUFS`) with verified before/after readings |

---

## Quick Setup (Claude Code / Codex / Cursor / Antigravity)

```bash
git clone https://github.com/rhinorescuejason-cpu/podcast-srt-mcp.git
cd podcast-srt-mcp
npm test   # runs real MCP stdio protocol test + 6-tool E2E test with FFmpeg
```

### Claude Code
```bash
claude mcp add podcast-srt -- node /absolute/path/to/podcast-srt-mcp/bin/podcast-srt-mcp.mjs --mcp
```

### Cursor / Antigravity / `mcp.json`
```json
{
  "mcpServers": {
    "podcast-srt": {
      "command": "node",
      "args": ["/absolute/path/to/podcast-srt-mcp/bin/podcast-srt-mcp.mjs", "--mcp"]
    }
  }
}
```

### Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.podcast_srt]
command = "node"
args = ["/absolute/path/to/podcast-srt-mcp/bin/podcast-srt-mcp.mjs", "--mcp"]
```

---

## Standalone CLI Examples

```bash
# Clean .srt/.vtt transcript and strip fillers
node ./bin/podcast-srt-mcp.mjs clean episode.srt

# Find top 5 viral 30-55s Shorts candidates from a podcast transcript
node ./bin/podcast-srt-mcp.mjs hooks episode.srt --min-sec 30 --max-sec 55 --max-clips 5

# Fix -350ms subtitle sync drift non-destructively
node ./bin/podcast-srt-mcp.mjs shift episode.srt --offset-ms -350 --out episode_synced.srt

# Export 1080x1920 safe-zone .ass captions for YouTube Shorts / TikTok / Reels
node ./bin/podcast-srt-mcp.mjs ass episode_synced.srt --out episode_9x16.ass --platform strict --max-words 4

# Generate YouTube 00:00 chapter timestamps
node ./bin/podcast-srt-mcp.mjs chapters episode.srt --count 6

# Master podcast audio to broadcast -16 LUFS (two-pass linear loudnorm)
node ./bin/podcast-srt-mcp.mjs master episode.wav --out episode_16lufs.mp3 --preset podcast-stereo
```

---

## Glama MCP Server Listing

[![rhinorescuejason-cpu/podcast-srt-mcp MCP server](https://glama.ai/mcp/servers/rhinorescuejason-cpu/podcast-srt-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rhinorescuejason-cpu/podcast-srt-mcp)

View the server listing on [Glama MCP Servers](https://glama.ai/mcp/servers/rhinorescuejason-cpu/podcast-srt-mcp) to browse all 6 tools, check its quality score, or test the schema online using [MCP Inspector](https://glama.ai/mcp/inspector).

---

## Related Open-Source MCPs & Free Browser Creator Tools

- **Pre-Publish Video QC & 9:16 Safe-Zone Proof MCP:** [rhinorescuejason-cpu/video-qc-mcp](https://github.com/rhinorescuejason-cpu/video-qc-mcp)
- **GPT-6.3 Astra 272K Token Video Budget Guard CLI:** [rhinorescuejason-cpu/astra-video-guard](https://github.com/rhinorescuejason-cpu/astra-video-guard)
- **21 Free MIT Video Agent Skills:** [rhinorescuejason-cpu/ai-video-agent-skills](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills)
- **Browser SRT/VTT Cleaner (Zero CLI Needed):** https://shortscutai.com/calculators/srt-subtitle-cleaner
- **Podcast Clipping Comparison (GPT-6.3 Astra vs Vizard.ai & OpusClip):** https://shortscutai.com/compare/gpt-6-3-astra-vs-opusclip-vizard

## Custom Pipelines & Support

- Need **20 pre-calibrated 9:16 `.ass` caption presets, 50 high-retention hooks, and 4K safe-zone overlays**? See the [ShortsCutAI Creator Pro Pack](https://shortscutai.com/pro-pack).
- **Podcast Networks & Agencies:** Need a custom local FFmpeg / MCP / Codex repurposing pipeline? Email `hello@shortscutai.com`.

## Support

If `podcast-srt-mcp` saved you editing time, please consider giving it a ⭐ on [GitHub](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp) — it helps others discover the project!

## License

[MIT](LICENSE)
