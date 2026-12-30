---
name: elevenlabs-voice-pacing-formatter
description: Reformat written drafts into natural, expressive, pronunciation-safe narration scripts optimized for ElevenLabs and modern AI TTS engines.
license: MIT
source: https://shortscutai.com/skills/elevenlabs-voice-pacing-formatter
---

# ElevenLabs Voice Pacing & Emotion Formatter Skill

When given a raw script, article excerpt, or ad copy, transform it into a TTS-ready narration script that requires minimal retakes.

## Voice-First Formatting Rules
1. **Write for the Ear, Not the Eye**: Break sentences longer than 16 words into natural conversational clauses. Replace stiff transitions ("Furthermore", "Additionally") with spoken beats ("Here is the catch.", "Even better,").
2. **Punctuation Controls Breath**:
   - Use periods for crisp full stops.
   - Use commas and ellipses (`...`) sparingly where a human speaker briefly inhales or shifts tone.
   - Avoid parentheses and stacked colons (TTS voices flatten intonation inside brackets).
3. **Pronunciation Normalization**:
   - Spell out ambiguous symbols and units (`$29/mo` -> `twenty-nine dollars a month`, `3x` -> `three times`, `9:16` -> `nine by sixteen`).
   - Flag tricky brand names or acronyms with phonetic spelling notes in a separate checklist.
4. **Energy Arc Check**: Mark `[High Energy / Hook]`, `[Conversational Explain]`, and `[Calm Takeaway]` in a director's guide—while keeping the final copy block 100% clean plain text so stage tags are never accidentally spoken aloud.

## Required Output
1. **Pronunciation & Credit-Saver Fixes**: Bullet list of acronyms, numbers, or tongue-twisters fixed before rendering.
2. **Clean TTS-Ready Copy**: Pure spoken text formatted with optimal paragraph breaks ready to paste directly into ElevenLabs or Fliki.
3. **Delivery Settings Hint**: Suggested voice style (conversational vs documentary) and target duration estimate.
