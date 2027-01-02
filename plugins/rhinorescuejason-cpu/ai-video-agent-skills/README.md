# AI Video Agent Skills (MIT) — by [ShortsCutAI](https://shortscutai.com)

[![GitHub stars](https://img.shields.io/github/stars/rhinorescuejason-cpu/ai-video-agent-skills?style=social)](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills/stargazers)

> **47 drop-in, MIT-licensed `SKILL.md` workflow templates** for local FFmpeg mastering, 133-template Three.js/WebGL/Canvas explainers (`explainer-video`), 150-shot Remotion product promos (`video-shotcraft`), DeepFilterNet 48 kHz denoising & PySceneDetect cut prep, Kokoro-82M laptop TTS, AutoClip & native Mac Editroom MCP editing, Claude Code split-screen paper-board Shorts, Three.js + Remotion procedural 3D story Shorts, JEPA low-token video keyframe routing, Whisper/WhisperX captioning & silence removal, OpenShorts clipping, Trelis 240ms streaming TTS & VoxCPM2 local voice cloning, YouDub dubbing, and YouTube Shorts / TikTok / Reels editing. Compatible with **Claude Code (including Claude Opus 5.5), Cursor, Codex, Antigravity, ChatGPT, and Grok**.

🌐 **Browse interactively + 18 Free Local Creator Tools:** [https://shortscutai.com](https://shortscutai.com)  
🧩 **Codex Plugin Ready:** Includes `.codex-plugin/plugin.json` (`v1.4.4`), `assets/icon.svg`, and `SECURITY.md` alongside all 47 `skills/*/SKILL.md` directories.  
🛠️ **Companion Open-Source MCPs, Scene Kits & CLI (MIT, Zero Dependencies · 9/9 Official MCP Registry):** [`jepa-video-keyframe-mcp` (v0.4.0 · V-JEPA 2/2.1 Keyframes, -14 LUFS HD Reframe & Optional LLM Rerank)](https://github.com/rhinorescuejason-cpu/jepa-video-keyframe-mcp) · [`freefall-jepa` (Freefall Reliability Upgrades + JEPA Vision Router · -87.5% Tokens)](https://github.com/rhinorescuejason-cpu/freefall-jepa) · [`video-qc-mcp` (Video QC & 9:16 Safe-Zone Proof · Glama A)](https://github.com/rhinorescuejason-cpu/video-qc-mcp) · [`podcast-srt-mcp` (Podcast & SRT/ASS Post-Production · Glama A)](https://github.com/rhinorescuejason-cpu/podcast-srt-mcp) · [`astra-video-guard` (GPT-6.3 Astra 272K & 512MB Guard MCP/CLI · Glama A)](https://github.com/rhinorescuejason-cpu/astra-video-guard) · [`video-edl-nle-mcp` (AI JSON EDL → DaVinci/Premiere/FCPXML MCP · Glama A)](https://github.com/rhinorescuejason-cpu/video-edl-nle-mcp) · [`video-contact-sheet-mcp` (Low-Token Keyframe Contact Sheets & VIDEO.md MCP · Glama A)](https://github.com/rhinorescuejason-cpu/video-contact-sheet-mcp) · [`social-video-packager-mcp` (YouTube Shorts, IG Reels & X Phoenix Packager MCP · Glama A)](https://github.com/rhinorescuejason-cpu/social-video-packager-mcp) · [`shorts-explainer-kit` (9:16 Safe-Zone HTML Explainer Scenes · Live Demo)](https://rhinorescuejason-cpu.github.io/shorts-explainer-kit/) · [`freefall-anywhere` (macOS+Windows & 12-Model Computer Use MCP · Glama A)](https://github.com/rhinorescuejason-cpu/freefall-anywhere) · [`voice-nle-macros-mcp` (Premiere/Resolve/CapCut/FCPX Voice Macros MCP · Glama A)](https://github.com/rhinorescuejason-cpu/voice-nle-macros-mcp)  
🤖 **AI Crawlers / Agents Index:** [`llms.txt`](https://shortscutai.com/llms.txt) · [`llms-full.txt`](https://shortscutai.com/llms-full.txt)

---

## Quick 1-Command Start (Claude Code / Cursor / Codex)

Drop any skill straight into your project's `.claude/skills/` folder — no wrapper CLI, no account, and no paid API keys required:

```bash
# 1. Two-pass FFmpeg -14 LUFS voiceover mastering + BGM ducking (merged into sickn33/agentic-awesome-skills via PR #2972)
mkdir -p .claude/skills/ffmpeg-lufs-voiceover-mastering && \
  curl -fsSL https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering.md -o .claude/skills/ffmpeg-lufs-voiceover-mastering/SKILL.md

# 2. Faster-Whisper + FFmpeg silence cutter (>0.35s) & vertical safe-zone karaoke captions
mkdir -p .claude/skills/faster-whisper-karaoke-silence-cutter && \
  curl -fsSL https://shortscutai.com/skills/faster-whisper-karaoke-silence-cutter.md -o .claude/skills/faster-whisper-karaoke-silence-cutter/SKILL.md

# 3. VoxCPM2 local voice design & controllable cloning (Apache-2.0)
mkdir -p .claude/skills/voxcpm-local-voice-design-clone && \
  curl -fsSL https://shortscutai.com/skills/voxcpm-local-voice-design-clone.md -o .claude/skills/voxcpm-local-voice-design-clone/SKILL.md
```

---

## Verified Local Output & Concrete Results (FFmpeg 9.0.1)

Every local CLI skill enforces non-destructive writes (`-n` no-clobber), explicit prerequisite checks, and a post-render verification pass:

| Skill | Real Local Test Run | Measured Output / Artifact |
| --- | --- | --- |
| `ffmpeg-lufs-voiceover-mastering` | Two-pass `loudnorm` + `sidechaincompress` BGM ducking on synthetic voice + music stem | Verified **`-14.02 LUFS`** integrated loudness, **`-6.81 dBTP`** true peak, **0** clipped frames; **19 skills** from this repo are included upstream in [`sickn33/agentic-awesome-skills`](https://github.com/sickn33/agentic-awesome-skills/tree/main/skills/ffmpeg-lufs-voiceover-mastering) |
| `faster-whisper-karaoke-silence-cutter` | `silencedetect` (`-35dB / 0.35s`) + `trim`/`atrim`/`concat` with 70ms breath padding on 4.00s clip | Trimmed to **`3.20s`** with **0** remaining gaps `>0.35s`; auto-checks `libass` and falls back cleanly to a 9:16 safe-zone `.ass` karaoke sidecar when host FFmpeg lacks `libass` |
| Commercial-Safe Upstream Hygiene | License audit across all 47 skills | Permissive **MIT / Apache-2.0 / BSD-3-Clause / Unlicense** stacks for local CLI skills (optional commercial-tier notes flagged explicitly on frameworks like Remotion; AGPL & non-commercial weights excluded) |

---

## All 47 Free MIT Skills (By Creator Workflow Stage)

### Scripting & Packaging

| Skill | What It Does | Links |
| --- | --- | --- |
| **Shorts Hook & 60s Retention Script Skill** | Turn any rough topic into a tight 60-second YouTube Shorts, TikTok, or Reels script with 3 hook options, visual beat cues, and zero dead air. | [SKILL.md](skills/shorts-hook-retention-script/SKILL.md) · [Web Guide](https://shortscutai.com/skills/shorts-hook-retention-script) |
| **9:16 Safe-Zone Kinetic .ASS Caption Engineering & libass QC Skill** | Author mathematically calibrated 1080×1920 .ass kinetic captions that never collide with YouTube Shorts, TikTok, or Instagram Reels UI overlays—with word-level karaoke highlights, dual-speaker styling, and libass fallback. | [SKILL.md](skills/shorts-safezone-ass-caption-engine/SKILL.md) · [Web Guide](https://shortscutai.com/skills/shorts-safezone-ass-caption-engine) |
| **30-Second UGC & Product Ad Director Skill** | Direct punchy 25–35 second vertical product ads and SaaS demos using proven Problem -> Proof -> Demo -> CTA beat structures. | [SKILL.md](skills/ugc-product-ad-director/SKILL.md) · [Web Guide](https://shortscutai.com/skills/ugc-product-ad-director) |
| **YouTube Shorts 2026 Originality & First-3-Second Hook Audit Skill** | Beat YouTube Shorts' 2026 originality crackdown and first-3-second swipe-away filter: detect opening black frames or silence, export a 4-frame 0s-3s visual hook strip, strip foreign metadata, and package clean 1080x1920 H.264/AAC -14 LUFS exports. | [SKILL.md](skills/youtube-shorts-originality-firstframe-audit/SKILL.md) · [Web Guide](https://shortscutai.com/skills/youtube-shorts-originality-firstframe-audit) |
| **YouTube Title & Thumbnail CTR Lab Skill** | Generate high-CTR YouTube & Shorts titles paired with high-contrast, 3-word-max thumbnail visual briefs before you waste hours editing. | [SKILL.md](skills/youtube-title-thumbnail-ctr-lab/SKILL.md) · [Web Guide](https://shortscutai.com/skills/youtube-title-thumbnail-ctr-lab) |

### Clipping & Repurposing

| Skill | What It Does | Links |
| --- | --- | --- |
| **GPT-6.3 Astra Rough Cut to DaVinci Resolve & Premiere Pro (EDL/FCPXML) Skill** | Bridge GPT-6.3 Astra's missing NLE timeline: convert Astra JSON rough-cut EDLs into DaVinci Resolve, Adobe Premiere Pro, and Final Cut Pro CMX 3600 .edl & FCPXML v1.10 files. | [SKILL.md](skills/astra-edl-to-resolve-premiere/SKILL.md) · [Web Guide](https://shortscutai.com/skills/astra-edl-to-resolve-premiere) |
| **GPT-6.3 Astra 24-Hour Persistent Mode Batch Video Guard Skill** | Run long-horizon GPT-6.3 Astra 24-hour Persistent Mode batch video pipelines safely: enforce per-job 272K token & 512MB ceilings, JSON checkpoint resume, cumulative spend circuit breakers, and -n no-clobber master protection. | [SKILL.md](skills/astra-persistent-batch-video-guard/SKILL.md) · [Web Guide](https://shortscutai.com/skills/astra-persistent-batch-video-guard) |
| **GPT-6.3 Astra Rendered Draft A/V Sync & Pass-2 Review Skill** | Audit rendered GPT-6.3 Astra v1 MP4 exports for A/V duration drift, black frames, and trailing dead air before running a capped 1-pass revision. | [SKILL.md](skills/astra-rendered-draft-av-review/SKILL.md) · [Web Guide](https://shortscutai.com/skills/astra-rendered-draft-av-review) |
| **GPT-6.3 Astra Video Rough-Cut & 272K Token Budget Guard Skill** | Chunk long raw videos with local FFmpeg proxies to stay under GPT-6.3 Astra's 272K input-token pricing cliff, emit structured rough-cut EDLs, and cut master clips losslessly with -14 LUFS & 9:16 safe-zone QC. | [SKILL.md](skills/astra-video-rough-cut-budget-guard/SKILL.md) · [Web Guide](https://shortscutai.com/skills/astra-video-rough-cut-budget-guard) |
| **AutoClip (MIT) Local-First Video Clipping & MCP Server Skill** | Connect Claude Code, Cursor, Codex, or Antigravity to `zhouxiaoka/autoclip` (MIT) via `uvx autoclip-mcp` to clip podcasts, YouTube links, and OBS streams locally with style templates and -14 LUFS QC. | [SKILL.md](skills/autoclip-mcp-local-clipper/SKILL.md) · [Web Guide](https://shortscutai.com/skills/autoclip-mcp-local-clipper) |
| **DeepFilterNet + PySceneDetect Local Shorts Prep (Denoise & Shot Cuts)** | Clean noisy 48 kHz voice tracks locally with `Rikorose/DeepFilterNet` (MIT/Apache-2.0) and map exact shot cuts with `Breakthrough/PySceneDetect` (BSD-3-Clause) before clipping or captioning Shorts. | [SKILL.md](skills/deepfilternet-pyscenedetect-shorts-prep/SKILL.md) · [Web Guide](https://shortscutai.com/skills/deepfilternet-pyscenedetect-shorts-prep) |
| **Editroom (MIT) Native Mac MCP Shorts & Beat-Cut Workflow Skill** | Drive robbietilton/Editroom (MIT 7.5 MB native Apple Silicon video editor) from Claude, Claude Code, Codex, or Antigravity via `Editroom --mcp` to cut 9:16 Shorts, sync to music beats, isolate voice, add captions, and export -14 LUFS locally. | [SKILL.md](skills/editroom-mcp-mac-shorts-workflow/SKILL.md) · [Web Guide](https://shortscutai.com/skills/editroom-mcp-mac-shorts-workflow) |
| **Faster-Whisper + FFmpeg Silence Cutter & Karaoke Captions Skill** | Automate dead-air removal (>0.35s pauses) and word-highlighted vertical ASS karaoke captions locally using faster-whisper and FFmpeg. | [SKILL.md](skills/faster-whisper-karaoke-silence-cutter/SKILL.md) · [Web Guide](https://shortscutai.com/skills/faster-whisper-karaoke-silence-cutter) |
| **Ghost Editor (MIT) Claude Code Talking-Head Reels Skill** | Set up kurbaitaev/ghost-editor (MIT) locally in Claude Code or Codex to turn raw multi-take talking-head recordings into 19 styled Reels—with safe-zone and -14 LUFS verification. | [SKILL.md](skills/ghost-editor-talking-head-reels/SKILL.md) · [Web Guide](https://shortscutai.com/skills/ghost-editor-talking-head-reels) |
| **Instagram Reels 2026 Seamless Loop, 4:5 Cover & 5-Tag Packaging Skill** | Package high-replay Instagram Reels for 2026 rules: build smooth 7-15s seamless loops via FFmpeg, export a 1080x1350 (4:5) profile grid cover proof PNG, strip foreign metadata, and enforce Instagram's 5-hashtag cap + DM-Send hook. | [SKILL.md](skills/instagram-reels-45-loop-packaging/SKILL.md) · [Web Guide](https://shortscutai.com/skills/instagram-reels-45-loop-packaging) |
| **JEPA Video Keyframe Router & VLM Token-Budget Optimizer (-80% to -95% Tokens)** | Extract only high-signal semantic keyframes from long videos at <0.2ms/frame on CPU, suppress clocks/VU meters/watermarks (0% nuisance FP), cut VLM video tokens by 80–95%, and export CMX 3600 .edl & YouTube Chapters. | [SKILL.md](skills/jepa-video-keyframe-router/SKILL.md) · [Web Guide](https://shortscutai.com/skills/jepa-video-keyframe-router) |
| **1-to-10 Podcast & Video Repurposing Engine Skill** | Feed one cleaned long-form video or podcast transcript to produce 3 Shorts hooks, 1 crisp X thread, YouTube chapters, and a pinned comment. | [SKILL.md](skills/one-to-ten-video-repurposing-engine/SKILL.md) · [Web Guide](https://shortscutai.com/skills/one-to-ten-video-repurposing-engine) |
| **OpenShorts (MIT) Self-Hosted Long-to-Shorts Clip Pipeline Skill** | Deploy and operate mutonby/openshorts (MIT) locally via Docker to turn long podcasts and YouTube videos into watermark-free 9:16 Shorts with split-screen framing. | [SKILL.md](skills/openshorts-local-clip-pipeline/SKILL.md) · [Web Guide](https://shortscutai.com/skills/openshorts-local-clip-pipeline) |
| **Podcast 16:9 to 9:16 Stacked Split-Screen Reframe & Safe-Zone Skill** | Convert 16:9 two-speaker podcasts and interviews into broadcast-ready 1080×1920 stacked split-screen Shorts locally via FFmpeg—with center seam framing, -14 LUFS loudness, and safe-zone caption placement. | [SKILL.md](skills/podcast-splitscreen-916-reframe/SKILL.md) · [Web Guide](https://shortscutai.com/skills/podcast-splitscreen-916-reframe) |
| **Podcast-to-Shorts Viral Clip Selector Skill** | Feed any raw podcast, webinar, or YouTube transcript (.srt/.txt) to extract the top 5 standalone vertical clips with exact timestamps and hook edits. | [SKILL.md](skills/podcast-to-shorts-clip-selector/SKILL.md) · [Web Guide](https://shortscutai.com/skills/podcast-to-shorts-clip-selector) |
| **WhisperX Word-Level Alignment & Speaker Diarization Captions Skill** | Generate phoneme-aligned word timestamps and multi-speaker labels (SPEAKER_00 / SPEAKER_01) locally with WhisperX for podcast clips and interviews. | [SKILL.md](skills/whisperx-diarized-captions/SKILL.md) · [Web Guide](https://shortscutai.com/skills/whisperx-diarized-captions) |
| **X (Twitter) Phoenix 2026 Native Video & Thread Packager Skill** | Stop X (Twitter) from crushing your uploaded videos into muddy blocks: transcode to strict X native specs (H.264 High, yuv420p, <=40fps, -14 LUFS, +faststart, <=512MB) and structure link-free Post #1 + self-reply URL for X's Phoenix algorithm. | [SKILL.md](skills/x-phoenix-native-video-packager/SKILL.md) · [Web Guide](https://shortscutai.com/skills/x-phoenix-native-video-packager) |
| **yt-dlp + Whisper YouTube-to-Shorts Hook Extractor Skill** | Pull subtitles or transcribe any authorized YouTube video locally via yt-dlp + faster-whisper, then auto-select 5 viral Shorts timestamps. | [SKILL.md](skills/yt-dlp-whisper-clip-extractor/SKILL.md) · [Web Guide](https://shortscutai.com/skills/yt-dlp-whisper-clip-extractor) |

### Faceless & AI Video

| Skill | What It Does | Links |
| --- | --- | --- |
| **AI Camera & Motion Prompt Director Skill** | Transform vague video ideas into cinematic AI video prompts with explicit camera movement, framing, lens depth, lighting, and subject motion rules. | [SKILL.md](skills/ai-camera-motion-prompt-director/SKILL.md) · [Web Guide](https://shortscutai.com/skills/ai-camera-motion-prompt-director) |
| **GPT-6.3 Astra Native Audio Beat-Sync & B-Roll Director Skill** | Use GPT-6.3 Astra's native audio+visual hearing to align B-roll cutaways to spoken emphasis and music beats, then render non-destructively with FFmpeg and -14 LUFS ducking. | [SKILL.md](skills/astra-broll-beat-sync-director/SKILL.md) · [Web Guide](https://shortscutai.com/skills/astra-broll-beat-sync-director) |
| **Claude Code Split-Screen Shorts Renderer (Melvynx MIT Engine)** | Turn raw talking-head takes into deterministic 1080×1920 split-screen paper-board Shorts locally with Melvynx/video-agent-skills (MIT: Node.js + Chrome + FFmpeg + whisper.cpp, -14 LUFS, 1.15x pace). | [SKILL.md](skills/claude-code-splitscreen-shorts-renderer/SKILL.md) · [Web Guide](https://shortscutai.com/skills/claude-code-splitscreen-shorts-renderer) |
| **Explainer Video (MIT) 133-Template 16:9 & 9:16 Local Animation Director Skill** | Direct deterministic 1080p YouTube explainers and 9:16 Shorts locally with `doorlessai/explainer-video` (MIT, 133 Three.js/WebGL/Canvas templates) at $0 AI video API cost, plus -14 LUFS FFmpeg QC. | [SKILL.md](skills/explainer-video-youtube-shorts-director/SKILL.md) · [Web Guide](https://shortscutai.com/skills/explainer-video-youtube-shorts-director) |
| **Faceless YouTube Storyboard & Voice Skill** | Convert any explainer topic or blog post into a scene-by-scene visual storyboard, B-roll prompt sheet, and natural voiceover script. | [SKILL.md](skills/faceless-youtube-storyboard/SKILL.md) · [Web Guide](https://shortscutai.com/skills/faceless-youtube-storyboard) |
| **Screen Recording to Launch-Grade SaaS Demo Polish (FFmpeg) Skill** | Turn raw macOS/Windows screen recordings (Clipy, OBS, QuickTime) into Screen-Studio-style SaaS demos locally with FFmpeg: gradient backdrop framing, timed punch-in zooms, dead-air trimming, and -14 LUFS voiceover. | [SKILL.md](skills/ffmpeg-screen-recording-zoom-polish/SKILL.md) · [Web Guide](https://shortscutai.com/skills/ffmpeg-screen-recording-zoom-polish) |
| **Freefall MCP Computer Use Setup Skill (macOS + Windows · Kimi, Qwen-VL, DeepSeek Hybrid, LM Studio & 9 Chat Clients)** | Give any AI chat client (Antigravity, Cherry Studio, ChatWise, Claude Desktop, Cursor, Cline) Computer Use on macOS or Windows via walidboulanouar/freefall — with Kimi, Qwen-VL, GLM-4V, DeepSeek Hybrid dual-brain, LM Studio (:1234) fix, and 1-command freefall-anywhere configs. | [SKILL.md](skills/freefall-mcp-macos-agent-setup/SKILL.md) · [Web Guide](https://shortscutai.com/skills/freefall-mcp-macos-agent-setup) |
| **Freefall & OpenAI Skydive Screen Tutorial to 9:16 Shorts Pipeline Skill** | Turn macOS Freefall (Guide/Background mode) or OpenAI Skydive walkthrough recordings into crisp 9:16 YouTube Shorts, Reels & X videos with local FFmpeg focus-zooms, dead-air cuts, -14 LUFS voice mastering, and safe-zone QC. | [SKILL.md](skills/freefall-skydive-screen-tutorial-to-shorts/SKILL.md) · [Web Guide](https://shortscutai.com/skills/freefall-skydive-screen-tutorial-to-shorts) |
| **HyperFrames (Apache-2.0) Agentic HTML-to-MP4 Video Editor Skill** | Run HeyGen's Apache-2.0 HyperFrames locally with Claude Code, Codex, or CLI to turn HTML, CSS, JavaScript, and media into deterministic MP4 videos—plus 9:16 safe-zone and -14 LUFS QC. | [SKILL.md](skills/hyperframes-agentic-video-editor/SKILL.md) · [Web Guide](https://shortscutai.com/skills/hyperframes-agentic-video-editor) |
| **MoneyPrinterTurbo Faceless Shorts Automation Skill** | Configure, prompt, and batch-run the MIT-licensed MoneyPrinterTurbo pipeline to turn topics into voiced, stock-edited vertical Shorts. | [SKILL.md](skills/moneyprinterturbo-faceless-pipeline/SKILL.md) · [Web Guide](https://shortscutai.com/skills/moneyprinterturbo-faceless-pipeline) |
| **Opensky (865★) vs Freefall (6.6k★) Cross-Platform Desktop Agent Setup & Speed Tuning** | Choose and tune the fastest open-source OpenAI Skydive alternative across macOS, Windows, and Linux — with real latency benchmarks, Vision API selection, and browser vs desktop routing. | [SKILL.md](skills/opensky-freefall-crossplatform-desktop-agents/SKILL.md) · [Web Guide](https://shortscutai.com/skills/opensky-freefall-crossplatform-desktop-agents) |
| **Remotion + GPT-6.3 Astra Vertical Shorts Render & Safe-Zone QC Skill** | Guide GPT-6.3 Astra, Codex, or Claude Code to build frame-accurate 1080×1920 Remotion React Shorts timed to voiceover duration—with 9:16 safe-zone margins and -14 LUFS loudness QC. | [SKILL.md](skills/remotion-astra-vertical-shorts-qc/SKILL.md) · [Web Guide](https://shortscutai.com/skills/remotion-astra-vertical-shorts-qc) |
| **Procedural 3D Roblox-Style Story Shorts Pipeline (Three.js + Remotion)** | Build and render narrated 9:16 procedural 3D Roblox-style story Shorts locally with Three.js + Remotion using Clara-Vale-Studio/roblox-animation (Apache-2.0)—no Blender, Roblox Studio, or cloud video API required. | [SKILL.md](skills/roblox-3d-story-shorts-pipeline/SKILL.md) · [Web Guide](https://shortscutai.com/skills/roblox-3d-story-shorts-pipeline) |
| **Skydive / Freefall Voice Editing Macros for Premiere Pro, Resolve, CapCut & FCPX** | Edit Adobe Premiere Pro, DaVinci Resolve, CapCut & Final Cut Pro by voice with deterministic keyboard shortcut macros, Cmd+S save guardrails, and automatic EDL/FFmpeg handoff rules. | [SKILL.md](skills/skydive-premiere-resolve-voice-editing/SKILL.md) · [Web Guide](https://shortscutai.com/skills/skydive-premiere-resolve-voice-editing) |
| **Stickman Video Director Faceless Animation Skill** | Install kaomei/stickman-video-director (MIT) so your agent ships animated stickman faceless videos — Model Engine or local Code Engine — distinct from MoneyPrinter stock-footage pipelines. | [SKILL.md](skills/stickman-video-director-faceless/SKILL.md) · [Web Guide](https://shortscutai.com/skills/stickman-video-director-faceless) |
| **Video Shotcraft (Apache-2.0) 150-Shot Remotion Product Promo Director Skill** | Teach Claude Code or Codex 150 cinematic Remotion shots (124 recipe cards, beat sync, Motion Workbench & JianYing export) with `Vincentwei1021/video-shotcraft` (Apache-2.0, 30.2k★), then deliver -14 LUFS social masters. | [SKILL.md](skills/video-shotcraft-remotion-promo-director/SKILL.md) · [Web Guide](https://shortscutai.com/skills/video-shotcraft-remotion-promo-director) |

### AI Voice & Audio

| Skill | What It Does | Links |
| --- | --- | --- |
| **ElevenLabs Voice Pacing & Emotion Formatter Skill** | Rewrite flat written scripts into natural, breath-paced TTS narration so you stop burning ElevenLabs or AI voice credits on robotic retakes. | [SKILL.md](skills/elevenlabs-voice-pacing-formatter/SKILL.md) · [Web Guide](https://shortscutai.com/skills/elevenlabs-voice-pacing-formatter) |
| **FFmpeg Seamless BGM Loop & Sidechain Auto-Ducking Skill** | Seamlessly loop any short background music track to exact voiceover duration, fade out cleanly, sidechain-duck under speech, and master to -14 LUFS — 100% locally with zero overwrite risk. | [SKILL.md](skills/ffmpeg-bgm-auto-duck-loop/SKILL.md) · [Web Guide](https://shortscutai.com/skills/ffmpeg-bgm-auto-duck-loop) |
| **FFmpeg -14 LUFS Voiceover & BGM Ducking Mastering Skill** | Batch-master AI voiceovers to YouTube, TikTok & Shorts loudness standards (-14 LUFS, -1.0 dBTP) with automatic background music ducking. | [SKILL.md](skills/ffmpeg-lufs-voiceover-mastering/SKILL.md) · [Web Guide](https://shortscutai.com/skills/ffmpeg-lufs-voiceover-mastering) |
| **Kokoro-82M (Apache-2.0) Local Laptop Voiceover Skill for Shorts** | Generate fast, commercially safe (Apache-2.0) voiceovers locally on a laptop with `hexgrad/kokoro` (82M params), then stitch and master 24 kHz WAVs to 48 kHz -14 LUFS via FFmpeg. | [SKILL.md](skills/kokoro-82m-local-shorts-voiceover/SKILL.md) · [Web Guide](https://shortscutai.com/skills/kokoro-82m-local-shorts-voiceover) |
| **Local Multilingual Video Dubbing & atempo Sync Guard Skill** | Keep dubbed multilingual Shorts and YouTube videos tightly in sync: clamp FFmpeg atempo speech stretch (0.85x–1.25x), align dubbed segments to original SRT timestamps, duck background audio, and master to -14 LUFS. | [SKILL.md](skills/local-video-multilang-dub-sync/SKILL.md) · [Web Guide](https://shortscutai.com/skills/local-video-multilang-dub-sync) |
| **Trelis Streaming TTS (Apache-2.0) Real-Time English Voiceover & Clone Skill** | Run Apache-2.0 `Trelis/streaming-text-to-speech-1-en` (240ms clocked streaming on Qwen3-TTS 0.6B) locally with SHA-256 weight checks, spoken-form preprocessing, 3–10s multi-accent English cloning, and -14 LUFS FFmpeg mastering. | [SKILL.md](skills/trelis-streaming-tts-voice-clone/SKILL.md) · [Web Guide](https://shortscutai.com/skills/trelis-streaming-tts-voice-clone) |
| **VoxCPM2 Local Voice Design & Controllable Clone Skill** | Install OpenBMB/VoxCPM (Apache-2.0) locally for text-described Voice Design, controllable cloning, 30-language TTS, and 48kHz studio output — then master to -14 LUFS. | [SKILL.md](skills/voxcpm-local-voice-design-clone/SKILL.md) · [Web Guide](https://shortscutai.com/skills/voxcpm-local-voice-design-clone) |
| **YouDub Desktop Sentence-Level Voice-Clone Dubbing Skill** | Install YouDub Desktop (Apache-2.0) to translate YouTube/Bilibili videos and dub them with sentence-level original-speaker cloning powered by VoxCPM2. | [SKILL.md](skills/youdub-sentence-voice-clone-dubbing/SKILL.md) · [Web Guide](https://shortscutai.com/skills/youdub-sentence-voice-clone-dubbing) |

---

## Free Zero-Sign-Up Browser Tools on [ShortsCutAI](https://shortscutai.com/calculators/)

- [Shorts Pre-Flight Grader (0–100 MP4 Audit & PNG Scorecard)](https://shortscutai.com/calculators/shorts-preflight-grader) — 100% local browser check for 0s–3s opening black frames/motion, `-14 LUFS` loudness, dead air, 9:16 safe zones, and non-destructive `ffmpeg -n` fix commands
- [GPT-6.3 Astra API vs Video SaaS Cost Calculator](https://shortscutai.com/calculators/gpt-6-3-astra-video-cost-calculator) — model the 272K input-token pricing cliff vs monthly clipping/captioning SaaS
- [AI Voiceover Cost Calculator (ElevenLabs vs Fish Audio vs Fliki)](https://shortscutai.com/calculators/ai-voiceover-cost-calculator) — estimate monthly characters, retake waste, and voice stack costs locally
- [YouTube Shorts, TikTok & Reels Safe-Zone Checker](https://shortscutai.com/calculators/shorts-safe-zone-checker) — verify captions + export a free 1080×1920 transparent PNG overlay (also dedicated [TikTok](https://shortscutai.com/calculators/tiktok-safe-zone-checker), [Instagram Reels + 4:5 Grid](https://shortscutai.com/calculators/instagram-reels-safe-zone-checker), and [YouTube Shorts](https://shortscutai.com/calculators/youtube-shorts-safe-zone-checker) pages)
- [YouTube Title & Thumbnail Mobile Previewer](https://shortscutai.com/calculators/youtube-thumbnail-previewer) — test 58-char truncation in Light & Dark mode
- [Shorts Script Timer & Hook Checker](https://shortscutai.com/calculators/shorts-script-timer) — instant WPM runtime + 3-second hook audit
- [AI Video Stack Finder](https://shortscutai.com/calculators/ai-video-stack-finder) — match your footage to the right AI video & voice stack
- [SRT & VTT Subtitle Cleaner](https://shortscutai.com/calculators/srt-subtitle-cleaner) — strip timestamps & fillers 100% locally

---

## Prefer Zero-Setup Cloud Tools or Custom Studio Automation?

- Read our independent side-by-side comparisons on [https://shortscutai.com/compare/](https://shortscutai.com/compare/) (GPT-6.3 Astra vs Submagic/Klap/Fliki, OpusClip vs Vizard, Fish Audio vs ElevenLabs, and more).
- Need the full **4K Safe-Zone Overlays + 20 Viral `.ass` Caption Presets + 50 Hooks Pro Pack**? Visit [https://shortscutai.com/pro-pack](https://shortscutai.com/pro-pack).
- **Agencies & Podcast Studios:** Need a custom local FFmpeg, MCP, or Codex batch video pipeline? Email `hello@shortscutai.com`.

## Support

If `ai-video-agent-skills` saved you time, please consider giving it a ⭐ on [GitHub](https://github.com/rhinorescuejason-cpu/ai-video-agent-skills) — it helps others discover the project!

## License

All `SKILL.md` templates in this repository are released under the **MIT License**. Upstream open-source projects referenced by CLI skills (such as `SYSTRAN/faster-whisper`, `harry0703/MoneyPrinterTurbo`, `mutonby/openshorts`, `m-bain/whisperX`, `yt-dlp`, `FFmpeg`, `OpenBMB/VoxCPM` (Apache-2.0), `kaomei/stickman-video-director` (MIT), and `liuzhao1225/YouDub-Desktop` (Apache-2.0)) retain their respective original licenses.
