<p align="center">
  <img src="assets/og-image.png" alt="Bump.fm Artist Audio & Rig Tools MCP — All 36 Free Music Studio Tools" width="840" />
</p>

<h1 align="center">Bump.fm Artist Audio &amp; Rig Tools MCP (All 36 Tools + 8 Agent Skills)</h1>

<p align="center">
  <strong>Every single tool on <a href="https://tools.bump.fm">tools.bump.fm</a> — 36 real, deterministic, non-AI music production, mastering, cover art, stem prep, royalty audit, mix QC, DJ/stage rig, tuner and hardware tools — available over Remote Streamable HTTP MCP and modular Agent Skills.</strong>
</p>

<p align="center">
  <a href="https://registry.modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP_Registry-v3.1.0-7243ef?style=flat-square" alt="Official MCP Registry" /></a>
  <a href="https://tools.bump.fm/mcp"><img src="https://img.shields.io/badge/MCP_Tools-36%2F36_Live-99fd6a?style=flat-square&logoColor=black" alt="36 MCP Tools" /></a>
  <a href="https://skills.sh"><img src="https://img.shields.io/badge/Agent_Skills-8_Modular_Packs-111114?style=flat-square" alt="8 Agent Skills" /></a>
  <a href="https://mcpmails.com/directory/bump-tools"><img src="https://mcpmails.com/directory/badge/bump-tools.svg" alt="Listed on MCPMails Open Directory" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" /></a>
</p>

---

## Live Endpoints & Discovery

| Surface | URL |
| :--- | :--- |
| **Remote Streamable HTTP MCP** | `https://tools.bump.fm/api/mcp` |
| **Web Studio (36 Free Browser-Local Tools)** | `https://tools.bump.fm` |
| **MCP Connect Portal & Bearer Key Generator** | `https://tools.bump.fm/mcp` |
| **Free Bump.fm Artist Account Signup** | `https://bumpstart.bump.fm/submit` |
| **OAuth 2.1 Protected Resource Metadata** | `https://tools.bump.fm/.well-known/oauth-protected-resource` |
| **MCP Server Card** | `https://tools.bump.fm/.well-known/mcp/server-card.json` |
| **Official Registry Manifest** | `https://tools.bump.fm/server.json` |
| **Agent Skill (`SKILL.md`)** | `https://tools.bump.fm/SKILL.md` |
| **Agent Skills Discovery Index** | `https://tools.bump.fm/.well-known/agent-skills/index.json` |
| **`llms.txt`** | `https://tools.bump.fm/llms.txt` |

> **Authentication:** `initialize` and `tools/list` are open without auth. Calling any tool (`tools/call`) requires a **free Bump.fm Artist Account** (OAuth 2.1 PKCE or a signed `bump_mcp_v1...` Bearer key from `https://tools.bump.fm/mcp`). Zero subscriptions, zero watermarks, zero AI music generation — 100% real deterministic DSP and music engineering for human artists.

---

## Quick Install (MCP + Agent Skills)

### Install All 8 Modular Agent Skills (`skills.sh` / Claude Code / Codex / Cursor / Gemini CLI / Antigravity / OpenClaw)

```bash
npx skills add BumpIntoPresent/bump-tools-mcp
```

### Claude Code

```bash
claude mcp add --transport http bump-tools https://tools.bump.fm/api/mcp \
  --header "Authorization: Bearer YOUR_BUMP_ARTIST_MCP_TOKEN"
```

### Claude.ai / Claude Desktop / ChatGPT (OAuth 2.1)

Add a Custom Connector pointing to:

```text
https://tools.bump.fm/api/mcp
```

Your client automatically discovers OAuth 2.1 metadata at `/.well-known/oauth-protected-resource` and guides you through 1-click Bump.fm Artist verification.

### Cursor / Windsurf (`~/.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "bump-tools": {
      "url": "https://tools.bump.fm/api/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_BUMP_ARTIST_MCP_TOKEN"
      }
    }
  }
}
```

### VS Code Copilot (`.vscode/mcp.json`)

```json
{
  "servers": {
    "bump-tools": {
      "type": "http",
      "url": "https://tools.bump.fm/api/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_BUMP_ARTIST_MCP_TOKEN"
      }
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)

```toml
[mcp_servers.bump-tools]
url = "https://tools.bump.fm/api/mcp"
bearer_token_env_var = "BUMP_MCP_TOKEN"
```

### Cline / Roo Code / OpenCode / Antigravity / Zed

Configure a Streamable HTTP MCP server with URL `https://tools.bump.fm/api/mcp` and header `Authorization: Bearer YOUR_BUMP_ARTIST_MCP_TOKEN`.

---

## Included Agent Skills (8 Modular Packs)

| Skill Slug | Tools | Focus |
| :--- | :---: | :--- |
| `bump-tools-mcp` | 36 | Bump.fm Artist Audio & Rig Tools MCP (All 36 Tools) |
| `bump-mastering-release` | 8 | Bump Mastering & Release Readiness (8 Tools) |
| `bump-royalty-music-business` | 4 | Bump Music Business, Royalties & Smart Links (4 Tools) |
| `bump-mix-audio-repair` | 6 | Bump Mix Translation, Audio Repair & Analysis (6 Tools) |
| `bump-production-songwriting` | 8 | Bump Stem Prep, Production & Songwriting (8 Tools) |
| `bump-dj-live-stage` | 2 | Bump DJ Libraries & Live Stage Rig (2 Tools) |
| `bump-guitar-hardware-rig` | 4 | Bump Guitar Rig, Tuner, Serials & DAW Plugins (4 Tools) |
| `bump-promo-clips-editing` | 4 | Bump Promo Clips, Lyric Captions & Editing (4 Tools) |

---

## All 36 Live MCP Tools (100% Parity with `tools.bump.fm`)

### Release & Mastering (8)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_track_report` | [Track Report](https://tools.bump.fm/track-report) | Full pre-release song check in one call: LUFS, true peak, clipping, stereo/mono, silence, Fake-FLAC cutoff, BPM, key and best 15s hook. |
| `bump_quick_master` | [Quick Master](https://tools.bump.fm/quick-master) | Stereo mastering chain (tone, glue compression, warmth, width, true-peak limiter) with Clean/Warm/Open/Loud presets and optional WAV output. |
| `bump_lufs_loudness_meter` | [LUFS Loudness Meter](https://tools.bump.fm/lufs-loudness-meter) | EBU R128 integrated/short-term LUFS, loudness range, 4x true peak, Spotify/Apple/YouTube/Tidal/Amazon/Deezer playback deltas and WAV normalization. |
| `bump_release_readiness_checker` | [Release Readiness & Splits](https://tools.bump.fm/release-readiness-checker) | Distributor master & cover audit (TuneCore/CD Baby/Spotify), streaming payout estimator, and printable 100% collaborator Split Sheet PDF. |
| `bump_cover_art_studio` | [Cover Art Studio](https://tools.bump.fm/cover-art-studio) | Check JPG/PNG cover artwork against store rules (3000²/4000², CMYK, zoom, banned URLs/handles/prices/store names) + safe zones for all 7 social/Canvas sizes. |
| `bump_music_metadata_tagger` | [Metadata & Cover Art](https://tools.bump.fm/music-metadata-tagger) | Read and write lossless MP3 ID3v2, WAV RIFF, FLAC Vorbis and M4A tags + embedded cover art without re-encoding audio. |
| `bump_audio_converter` | [Lossless Audio Converter](https://tools.bump.fm/audio-converter) | Filtered WAV sample-rate conversion (44.1–96 kHz), 16-bit dithered / 24-bit depth conversion, mono/stereo fold-down and clipping guard. |
| `bump_release_planner` | [Release Planner](https://tools.bump.fm/release-planner) | Turn any release date into a dated rollout checklist (mix, upload, Spotify playlist pitch deadlines) and export an `.ics` calendar. |
### Business & Distribution (4)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_royalty_ledger` | [RoyaltyLedger](https://tools.bump.fm/royalty-ledger) | Parse DistroKid/CD Baby/TuneCore/LANDR/RouteNote CSV/TSV statements, flag $0 payouts & YouTube Red gaps, reconcile splits, draft SoundExchange LOD & ISRC diffs. |
| `bump_playlist_forensics` | [Playlist Forensics](https://tools.bump.fm/playlist-forensics) | Spotify for Artists daily CSV Z-score bot-spike audit, save-rate/SPL anomaly check, distributor/Spotify dispute drafts and playlist tracklist risk checks. |
| `bump_click_bridge` | [ClickBridge](https://tools.bump.fm/click-bridge) | Compile a <15KB standalone release smart-link HTML page, audit store links, build Meta Pixel + CAPI deduplicated payloads and calculate Cost-Per-Stream. |
| `bump_direct_beat` | [DirectBeat](https://tools.bump.fm/direct-beat) | Mix audible TagLock watermarks into WAV beat previews, measure separation resilience and generate 0%-commission lease/exclusive beat license templates. |
### Analysis & Mixing (6)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_mix_translate` | [MixTranslate](https://tools.bump.fm/mix-translate) | Check mono compatibility band-by-band, phone/laptop/car/TV/club tonal translation, room resonance modes and Room EQ Wizard (REW) `.txt` analysis. |
| `bump_zerowup_dsp` | [ZeroWUP Audio Repair](https://tools.bump.fm/zerowup-dsp) | Detect and remove 50/60 Hz mains hum, steady noise, clicks and clipping via 2048-pt Hann STFT DSP with vocal/podcast/vinyl/mix presets. |
| `bump_audio_spectrogram_inspector` | [Spectrogram & Phase](https://tools.bump.fm/audio-spectrogram-inspector) | FFT spectrum inspection, 16 kHz lossy MP3 transcode detection, strongest frequency peaks and per-band stereo phase correlation. |
| `bump_bpm_key_finder` | [BPM & Key Finder](https://tools.bump.fm/bpm-key-finder) | Detect tempo, musical key, Camelot code, tuning cents and compute harmonic DJ mashup pitch/speed plan for two songs. |
| `bump_bpm_delay_calculator` | [Delay & Reverb Times](https://tools.bump.fm/bpm-delay-calculator) | Straight, dotted and triplet ms/Hz delay matrices, reverb pre-delay/RT60 times and polyrhythm beat grids from any BPM. |
| `bump_vocal_range_finder` | [Vocal Range Finder](https://tools.bump.fm/vocal-range-finder) | Detect sustained vocal notes from WAV audio or classify lowest/highest notes into octave span, tessitura and voice type. |
### Production & Writing (8)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_stem_prep` | [Stem Prep](https://tools.bump.fm/stem-prep) | Audit multitrack stems for clipping, silence, DC offset, duplicates, rate/length mismatches; auto-group & rename files; generate mixer session sheets. |
| `bump_beat_chopper_sampler` | [Beat Chopper](https://tools.bump.fm/beat-chopper-sampler) | Slice WAV loops into 9 MPC pads via transient detection, equal grid or Rhythm Roulette with pad timings and chop exports. |
| `bump_audio_to_midi` | [Audio to MIDI](https://tools.bump.fm/audio-to-midi) | Transcribe monophonic melodies and chords from WAV audio into quantized MIDI notes and Base64 Standard MIDI (`.mid`) files. |
| `bump_chord_progression_generator` | [Chord Progressions](https://tools.bump.fm/chord-progression-generator) | Generate voice-led genre chord progressions in any key and tempo with downloadable Standard MIDI (`.mid`) output. |
| `bump_lyric_rhyme_studio` | [Lyric & Rhyme Studio](https://tools.bump.fm/lyric-rhyme-studio) | Count syllables per line, measure meter/cadence consistency, map rhyme schemes and find perfect/slant/multi-syllable rhymes (55k+ dictionary). |
| `bump_crate_vault` | [CrateVault](https://tools.bump.fm/crate-vault) | Classify WAV samples (one-shot/loop, BPM, key), locate missing DAW samples across file lists and build non-destructive duplicate cleanup scripts. |
| `bump_raw_take` | [RawTake Vocal Review](https://tools.bump.fm/raw-take) | Review a solo vocal recording for per-note pitch accuracy, drift, scoops, vibrato (without penalizing vibrato) and mic/AGC problems. |
| `bump_slow_tab` | [SlowTab Practice Plan](https://tools.bump.fm/slow-tab) | Build progressive tempo speed-ramp schedules, compute slowed/transposed tuning math and format structured practice sheets. |
### DJ & Live Stage (2)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_stick_bridge` | [StickBridge](https://tools.bump.fm/stick-bridge) | Convert DJ libraries between Rekordbox XML, Traktor NML, VirtualDJ XML, M3U8 and CSV; audit CDJ USB compatibility, FAT32 names and Fake-FLAC WAVs. |
| `bump_stage_cue` | [StageCue](https://tools.bump.fm/stage-cue) | Transpose ChordPro/lyric charts, find capo positions, write Nashville numbers and synthesize stereo L-backing / R-click+chime live WAV stems. |
### Hardware & Rig Lab (4)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_tuner` | [Tuner & Drone](https://tools.bump.fm/tuner) | 41 tunings across 9 instruments at any A4 (415–466 Hz), single-note WAV pitch/cents detection and pure/equal-temperament practice drone synthesis. |
| `bump_rig_physics` | [RigPhysics Workbench](https://tools.bump.fm/rig-physics) | Validate pedalboard power (238 pedals, 25 PSUs), solve multi-scale string tension, sum DIY BOMs and generate true-size enclosure drill SVG/DXF templates. |
| `bump_serial_bench` | [SerialBench Lookup](https://tools.bump.fm/serial-bench) | Decode serial numbers across 18 guitar/bass/pedal/amp/drum/brass brands with source rules, hands-on counterfeit checklists and post-repair valuation. |
| `bump_plugin_capsule` | [PluginCapsule](https://tools.bump.fm/plugin-capsule) | Extract plugin lists from Ableton `.als`, Reaper `.rpp`, DAWproject, Studio One/FL/Cubase & Pro Tools exports and diff against installed plugins. |
### Promo, Clips & Editing (4)

| MCP Tool | Web Studio | Capabilities |
| :--- | :--- | :--- |
| `bump_viral_hook_clipper` | [Hook Clipper](https://tools.bump.fm/viral-hook-clipper) | Rank highest-energy 15s, 30s and 60s TikTok/Reels/Bumpstart promo hooks and export faded WAV clips. |
| `bump_music_visualizer` | [Lyric Captions & Visualizer](https://tools.bump.fm/music-visualizer) | Generate timed `.LRC`, `.SRT` and `.VTT` lyric captions plus 9:16/16:9 audio visualizer plans. |
| `bump_pitch_speed_changer` | [Pitch, Speed & Reverb](https://tools.bump.fm/pitch-speed-changer) | Semitone/tempo transposition math (Slowed+Reverb, Nightcore) and WSOLA time-stretched WAV rendering. |
| `bump_audio_trimmer_looper` | [Trimmer & Looper](https://tools.bump.fm/audio-trimmer-looper) | Zero-crossing audio trimming, cosine fade-in/out curves and equal-power crossfaded seamless loops. |

---

## License & Security

- License: [MIT](LICENSE)
- Security & Disclosure Policy: [SECURITY.md](SECURITY.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)
