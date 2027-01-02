# SFXMint MCP Server

Free CC0 1.0 sound effects and seamless looping background music (BGM) for apps, games, and videos, plus server-side 5-bus cinema audio mixing and optional AI audio generation over remote MCP. **Search with no signup or API key; no attribution.** Agents can [ask by role](https://sfxmint.com/roles), [pick one of 38 curated game & UI sets](https://sfxmint.com/sets), browse [17 seamless BGM collections](https://sfxmint.com/music), mix 5-bus video timelines directly on SFXMint, or generate missing audio with paid credits.

- **Remote OAuth 2.1 MCP (recommended, zero API key to copy):** `https://sfxmint.com/mcp/oauth`
- **Remote Streamable HTTP MCP (keyless search / Bearer API key):** `https://sfxmint.com/mcp`
- **Live Docs & Interactive Reference:** https://sfxmint.com/api/docs
- **OpenAPI 3.1 Spec:** https://sfxmint.com/api/openapi.json
- **Capabilities Manifest:** https://sfxmint.com/api/v1/capabilities
- **Registry:** published as [`com.sfxmint/sounds`](https://registry.modelcontextprotocol.io/v0/servers?search=sfxmint) on the official MCP Registry
- **License:** [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) for the entire public library (commercial use welcome, no attribution required); commercial project license for custom AI-generated audio (not CC0)

## Quick start

### Native OAuth 2.1 clients (Claude Desktop, Claude.ai, Cursor, ChatGPT)

Connect directly to `https://sfxmint.com/mcp/oauth` (browser sign-in, PKCE S256, Dynamic Client Registration). Full cross-client setup: https://sfxmint.com/setup.md

### Claude Code

As a plugin (MCP server + router skill):

```text
/plugin install sfxmint --marketplace sfxmint/sfxmint-mcp
```

Or add the remote MCP server directly:

```bash
claude mcp add --scope user --transport http sfxmint "https://sfxmint.com/mcp?ref=github-readme" --header "Authorization: Bearer $SFXMINT_API_KEY"
```

### Gemini CLI

```bash
gemini extensions install https://github.com/sfxmint/sfxmint-mcp
```

### Codex CLI

```bash
codex plugin marketplace add sfxmint/sfxmint-mcp
codex plugin add sfxmint@sfxmint
```

### Cursor / generic `mcpServers` JSON

```json
{
  "mcpServers": {
    "sfxmint": {
      "url": "https://sfxmint.com/mcp?ref=github-readme",
      "headers": { "Authorization": "Bearer sfx_live_…" }
    }
  }
}
```

### Focused Agent Skills & Dynamic CLI

Install the full game/video/UI skill pack:

```bash
npx skills add sfxmint/sfxmint-skills
```

Or use the [`sfxmint`](https://www.npmjs.com/package/sfxmint) CLI (local downloads, Web Audio soundboard, Roblox Open Cloud upload, and zero-idle-context dynamic MCP calls):

```bash
npx sfxmint add coin jump hit
npx sfxmint tools
npx sfxmint help export_video_timeline
```

Source: [sfxmint/sfxmint-npm](https://github.com/sfxmint/sfxmint-npm) and [sfxmint/sfxmint-skills](https://github.com/sfxmint/sfxmint-skills).

## Live MCP Tools (25 tools)

Synced from production `tools/list` (live schema always visible at https://sfxmint.com/api/docs#mcp-tools).

### Free CC0 Library & Workflow (no API key required)

| Tool | Auth | What it does |
|---|---|---|
| `search_sounds` | No key | Free-text search over the SFXMint library of free CC0 sound effects. |
| `search_music` | No key | Search SFXMint's public library of free CC0 1.0 instrumental background music (BGM) for games and videos. |
| `batch_search_sounds` | No key | Search 2–25 sound effect and background music events in a single batch call over SFXMint's free CC0 libraries, returning per-event matches, closest candidates, missing_terms, a… |
| `get_role_sound` | No key | Choose this when the task calls for a sound for a named event or interaction — a button click, purchase success, error beep, level-up, dialogue blip, notification. |
| `get_sound` | No key | Get full metadata for one sound by slug, including download URLs, description, acoustics measured from the WAV, and optional engine-native starting mix levels when 'for' is provided. |
| `get_sound_set` | No key | Get a coherent set of sounds for an app or game in one call — one sound per role, with format metadata, hashes and stable download URLs. |
| `create_listen_page` | No key | Make a listening page for the user when choosing audio for 4 or more events (a whole app or game): your candidates grouped by event, about three each, your recommendation first… |
| `get_picks` | No key | Read back a listening page's picks (create_listen_page): for each event the audio ref(s) the user chose, their note, any browser DSP tweaks, download URLs, exact file metadata… |
| `check_connect` | No key | After a download was refused with a connect link and code (download_limit without a key) and the user says they connected: returns api_key once they pressed Connect, made on… |
| `get_account` | No key | Check whether this MCP connection has a valid SFXMint API key, inspect remaining AI-made sounds and library download allowances, and list any recent_listen_pages or… |
| `submit_feedback` | No key | Send user-approved product feedback, a feature request, a bug report, or a support question directly to the SFXMint team and return a reference id. |

### Zero-AI DSP & 5-Bus Cinema Mixer (0 AI sounds; API key or OAuth)

| Tool | Auth | What it does |
|---|---|---|
| `layer_sounds` | Key / OAuth | Deterministically mix 2–4 WAV sound layers into one production-ready WAV with per-layer offset_ms, gain_db, pitch_semitones, and trim_end_s, automatic 44.1/48 kHz & mono/stereo… |
| `derive_variations` | Key / OAuth | Derive 2–4 distinct anti-repetition sound variations from one WAV source at zero AI cost using deterministic micro-shifts in pitch, spectral tone, attack contour, and relative… |
| `export_video_timeline` | Key / OAuth | 5-Bus Cinema Audio Mixer & NLE Timeline Exporter — render a broadcast-ready -14 LUFS / -1 dBFS 5-bus stereo master WAV (and optional aligned 5-bus stems) plus frame-accurate… |

### AI Generation & Video Audio (API key or OAuth)

| Tool | Auth | What it does |
|---|---|---|
| `generate_sound` | Key / OAuth | Make an individual production-ready sound effect for games, apps, or videos when the library has nothing suitable. |
| `generate_sound_pack` | Key / OAuth | Generate a coordinated pack of 2–8 custom sound effects in parallel in a single call for games, apps, or videos/Remotion, with an optional shared style_hint for sonic consistency. |
| `generate_voice` | Key / OAuth | Generate speech and voice lines from text (up to 800 characters, 70+ languages) for games, apps, and videos/Remotion — including narration, video voiceovers, app spoken… |
| `generate_voice_pack` | Key / OAuth | Generate a coordinated batch of 2–15 keyed voice lines in parallel (up to 800 characters per line) for Remotion/video narration timelines, app spoken prompts, or game NPC… |
| `generate_ambience` | Key / OAuth | Make a continuous, seamlessly looping environmental sound bed (rain, dungeon torches, wind, space hangar hum, city room tone) when the library has nothing suitable. |
| `generate_music` | Key / OAuth | Make original instrumental background music (BGM) for games, trailers, and videos as a 48 kHz stereo WAV track. |
| `get_generation` | Key / OAuth | Check a generation started with generate_sound, generate_sound_pack, generate_voice, generate_voice_pack, generate_ambience, generate_music or change_sound: status, kind and… |
| `search_my_sounds` | Key / OAuth | Search and browse this account's own private library of previously generated sounds, voices, ambience, and music (newest first, cursor-paginated across full history). |
| `spot_video_sfx` | Key / OAuth | Analyze a silent gameplay or motion video clip (up to 120 s) to detect multi-layer sound events and match each cue to CC0 WAV sounds from the SFXMint library with trigger… |
| `generate_video_audio` | Key / OAuth | Generate a complete frame-synced stereo WAV foley and ambience soundtrack directly from a video clip (up to 180 s / 95 MB) for game trailers, Remotion renders, or short videos… |
| `get_video_audio` | Key / OAuth | Check the status of a synchronized video soundtrack job started with generate_video_audio and return its WAV download URL (fetch with the same Authorization: Bearer header). |

## Tutorials

- **[Add sound effects to a Remotion video with SFXMint MCP](examples/remotion/README.md)** ([中文教程](examples/remotion/README.zh-CN.md))
- **[API & MCP Documentation](https://sfxmint.com/api/docs)** · **[Phaser Guide](https://sfxmint.com/guides/phaser-web-game-sounds)** · **[React Guide](https://sfxmint.com/guides/react-app-sounds)** · **[Remotion Guide](https://sfxmint.com/guides/remotion-sound-effects)**

## Rate limits & fair use

- **No key:** 20 lookups and MCP tool calls/day per network; downloads take a free account API key or OAuth 2.1 connection.
- **Free account key / OAuth:** 100 lookups/day and 3 different sound downloads/day (capped at 10/month for API/MCP keys; website and API share the daily count; WAV and MP3 count alike by sound).
- **Credit packs & Pro:** Pay-once never-expiring packs or Pro unlock unlimited iterative 5-bus `export_video_timeline` mixing (0 extra mixing credits, up to 20 renders/hour), higher library downloads, and AI sound/voice/BGM/video generation. See https://sfxmint.com/pricing.
- Hotlinking is allowed and encouraged: library audio URLs are permanent, immutable, and CORS-enabled.

## Contact

hello@sfxmint.com · https://sfxmint.com
