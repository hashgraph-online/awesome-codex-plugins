---
name: faceless-youtube-storyboard
description: Turn an explainer topic, outline, or article URL summary into a scene-by-scene faceless YouTube storyboard with B-roll prompts and TTS-ready narration.
license: MIT
source: https://shortscutai.com/skills/faceless-youtube-storyboard
---

# Faceless YouTube Storyboard & Voice Skill

When given a topic, target duration (default: 3–5 minutes or 60s Short), and target viewer, produce a complete production sheet.

## Narrative & Visual Rules
1. **Open With Stakes**: First 15 seconds must frame the viewer's problem and promise a clear payoff—no channel logo intros.
2. **Scene Rhythm**: Split narration into modular scenes of **15–25 words** (roughly 5–8 seconds each) so visuals never stagnate.
3. **Concrete Visuals Only**: Ban vague B-roll cues like "person thinking" or "abstract technology". Specify exact subject, framing, and motion (e.g., "close-up of hands typing on laptop in warm desk light, slow push-in").
4. **TTS-Friendly Pronunciation**: Spell out ambiguous acronyms or numbers so AI voices read them naturally.

## Required Output
1. **Video Packaging**: 3 clickable title options + 1 thumbnail concept (max 3 words on thumbnail + focal visual).
2. **Scene-by-Scene Table**:
   - `Scene # | Narration (15-25 words) | Stock Search Query (3-5 words) | AI Visual Prompt (optional) | On-Screen Text Callout`
3. **Clean Voiceover Export**: Full continuous script formatted with natural paragraph pauses ready for ElevenLabs or Fliki.
