---
name: video-qc-mcp
description: Run pre-publish quality control on AI-generated or edited vertical Shorts, TikTok, Reels, and YouTube videos using the local video-qc-mcp server (inspect streams, check/master -14 LUFS loudness, detect dead air & black frames, and render visual 9:16 safe-zone proof overlays).
license: MIT
repository: https://github.com/rhinorescuejason-cpu/video-qc-mcp
---

# video-qc-mcp — Pre-Publish Video QC & Safe-Zone Proof Skill

Use this workflow after generating or editing any vertical Short, TikTok, Instagram Reel, or YouTube clip (e.g., via GPT-6.3 Astra, Remotion, HyperFrames, FFmpeg, or a cloud editor) before shipping it.

## 4-Gate Pre-Publish Checklist
1. **Stream Compatibility (`inspect_video`):** Verify H.264 + `yuv420p` pixel format, expected `1080x1920` (or `1920x1080`) dimensions, and `< 0.25s` A/V duration drift.
2. **Audio Loudness (`check_loudness` → `master_loudness`):** Confirm integrated loudness sits near `-14 LUFS` (`± 1.5 LU`) and true peak `<= -1.0 dBTP`. If out of range, run `master_loudness` (non-destructive `-n`, copies video stream untouched, two-pass linear `loudnorm`).
3. **Retention Hygiene (`detect_dead_air`):** Flag any dead-air pauses `> 0.35s` or accidental black frames at intro/outro.
4. **Visual Safe-Zone Proof (`render_safezone_proof`):** Render a PNG frame overlay showing red platform UI danger zones (top search/camera bar, bottom caption block, right action rail), green safe box, cyan caption sweet-spot band, and optional amber `4:5` Instagram profile grid crop—then inspect the proof visually before upload.
