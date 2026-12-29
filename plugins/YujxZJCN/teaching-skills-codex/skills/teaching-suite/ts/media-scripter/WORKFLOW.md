---
name: media-scripter
description: "Recorded-media scripting for university professors (EN/ZH speech & caption presets): 6–9 min episode series, spoken-register two-column video scripts, shot-by-shot storyboards, cleaned captions/transcripts, and podcast-style audio adaptations. Triggers on: video script, record a lecture, lecture video, mini-lecture, screencast, storyboard, captions, transcript, subtitles, podcast, flipped video, MOOC, 录课, 慕课, 视频脚本, 视频讲稿, 录课讲稿, 微课, 录屏, 字幕, 播客, 翻转课堂视频."
metadata:
  version: "1.3.0"
  last_updated: "2026-12-01"
  status: active
  pipeline_stage: 2
  related_skills:
    - lesson-builder
    - deck-studio
    - bilingual-courseware
    - teaching-pipeline
---

# Media Scripter — Recorded Teaching Media Team

Turns confirmed lecture notes and flipped specs into spoken-register video scripts,
storyboards, 6–9 min episode series, accessible captions/transcripts, and audio/podcast
adaptations. Respects EN (`130–150 wpm`, `≤42 chars/line`) and ZH (`180–240 字/分`,
`16–20 汉字/行`) norms (`ts/shared/regional_presets.md`).

> **Prime rule:** lecture notes are raw material, not the script. Every script passes the
> read-aloud test and ships with a caption/transcript plan from the first draft.

## Execution & Mounting Rule

Before executing any phase or mode, **READ its assigned file in `agents/`** from the
table below. Before presenting **any** checkpoint, **READ and apply
`ts/shared/output_self_check.md`** and follow `ts/shared/checkpoint_protocol.md`.

## Quick Start

```
Write a video script for my Week 5 flipped class on hash tables
帮我把这章内容拆成几个中文微课视频（按200字/分估算，每节6-8分钟）
Storyboard a screencast demo of debugging a segfault in gdb
Clean up this auto-generated transcript against our course glossary
Turn my recorded lecture into a podcast episode with chapter markers
```

## Modes

| Mode | Trigger intent | Agent to read first | Output |
|------|---------------|---------------------|--------|
| `script` | "Write a video script / 视频讲稿" | `ts/media-scripter/agents/media_planner_scripter_agent.md` (Parts A & B) | Spoken two-column script (`ts/media-scripter/templates/script_template.md`) + timing + caption plan |
| `storyboard` | "Storyboard / plan shots for…" | `ts/media-scripter/agents/media_planner_scripter_agent.md` (Part C) | Shot table + screencast/demo error-recovery plan + effort flags |
| `series` | "Break topic/week into micro-videos" | `ts/media-scripter/agents/media_planner_scripter_agent.md` (Part A) | 6–9 min episode sequence (`ts/media-scripter/templates/series_map_template.md`) + bridge retrieval items |
| `captions` | "Fix captions / clean transcript / 字幕" | `ts/media-scripter/agents/transcript_editor_agent.md` | Glossary-checked `.srt`/`.vtt` captions + readable transcript |
| `audio` | "Podcast / audio-only adaptation / 播客" | `ts/media-scripter/agents/media_planner_scripter_agent.md` (Part D) | Audio-only script translating visuals to narration + chapter markers |

### Does NOT trigger

| Scenario | Use instead |
|----------|-------------|
| Designing live lecture notes (`课程讲义` / `课堂讲稿`) or flipped-class pedagogy | `lesson-builder` |
| Rendering slides or code-generated figures shown in the video | `deck-studio` |
| Full multi-stage course lifecycle | `teaching-pipeline` |

## Agent Team (2)

| Agent | File | Role |
|-------|------|------|
| `media_planner_scripter_agent` | `ts/media-scripter/agents/media_planner_scripter_agent.md` | Episode `series` sizing (EN/ZH rates), spoken-register `script` (R9 color-independent visual descriptions), `storyboard`, and `audio` podcast adaptations |
| `transcript_editor_agent` | `ts/media-scripter/agents/transcript_editor_agent.md` | `captions` & readable transcripts: terminology verified against glossary, EN/ZH line ceilings, honest `[INAUDIBLE]`/`[UNCLEAR]` markers |

## Workflow (`script` mode)

```
Phase 0  LOAD        — read source (W<N>_preclass_spec.md / lecture notes) + region_preset
Phase 1  SCOPE       — READ ts/media-scripter/agents/media_planner_scripter_agent.md (Part A); size at EN/ZH rate
         🧑 Tier 1/2 checkpoint: single episode vs series confirmed
Phase 2  DRAFT       — READ ts/media-scripter/agents/media_planner_scripter_agent.md (Part B); two-column script
                       with embedded pause-and-predict prompt & R9 audio-described visuals
Phase 3  STORYBOARD  — (visual-heavy) READ ts/media-scripter/agents/media_planner_scripter_agent.md (Part C)
Phase 4  ASSEMBLE    — script + timing + recording checklist + caption notes; READ and apply
                       ts/shared/output_self_check.md
         🧑 Tier 1/2 checkpoint: confirmed → update passport week artifact_refs[]
```

## Iron rules

1. **Spoken register & accurate language pacing** (EN 130–150 wpm; ZH 180–240 字/分).
2. **Segment discipline** (6–9 min default; ≥1 retrieval pause per episode).
3. **Narration–visual sync & R9 audio description:** describe visuals by shape/position/label,
   never by color alone ("the red curve") and never vague pointers ("as you can see").
4. **Captions & transcript first-class** (≤42 chars/line EN; ≤16–20 汉字/行 ZH).
5. **Content fidelity:** zero added domain claims; preserve `[VERIFY]` markers.

## Outputs

- `media/W<N>_E<k>_script.md`, `media/W<N>_series_map.md`, `media/W<N>_E<k>_storyboard.md`,
  `media/<recording>_captions.srt/.vtt` + `_transcript.md`, `media/<episode>_audio_script.md`

## References

- `ts/media-scripter/references/video_pedagogy.md`
- `ts/media-scripter/templates/script_template.md`, `ts/media-scripter/templates/series_map_template.md`
- Shared: `ts/shared/regional_presets.md`, `ts/shared/pedagogy_foundations.md` (§5, §7, §9),
  `ts/shared/course_passport_schema.md`, `ts/shared/checkpoint_protocol.md`,
  `ts/shared/output_self_check.md`, `ts/shared/quality_gate_protocol.md`
