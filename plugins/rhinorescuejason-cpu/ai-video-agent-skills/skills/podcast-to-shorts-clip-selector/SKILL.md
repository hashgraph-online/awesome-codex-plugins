---
name: podcast-to-shorts-clip-selector
description: Analyze a timestamped podcast, webinar, or YouTube transcript and extract the top 5 standalone 35-65s Shorts/Reels clips.
license: MIT
source: https://shortscutai.com/skills/podcast-to-shorts-clip-selector
---

# Podcast-to-Shorts Viral Clip Selector Skill

Given a raw transcript or `.srt` subtitle file, identify the **5 highest-retention standalone clips**.

## Selection Rubric (Score 1–10 each)
1. **Zero-Context Standalone**: Can a cold viewer understand the clip in 3 seconds without knowing who the guest is?
2. **Hook Punch**: Does the opening sentence contain a strong claim, surprising number, story turn, or practical rule?
3. **Clean Resolution**: Does the segment end on a punchline, lesson, or clear takeaway (not trailing off into "yeah, totally...")?
4. **Duration Fit**: 30 to 65 seconds after trimming filler.

## Required Output for Each of the 5 Clips
- **Clip Title** (<= 55 chars, curiosity + specificity)
- **Exact Timestamps**: `Start -> End` (plus optional mid-clip filler cut ranges to remove)
- **Cold-Open Line**: Exact first 10 words spoken (suggest a 1-line text overlay hook if the spoken opener starts slow)
- **Why It Works** (1 concise sentence)
- **Caption Emphasis Words**: 5–8 high-impact words to highlight in animated captions (e.g., in Klap, Vizard.ai, or Submagic)
- **Cut Risks**: Note if a speaker change or visual chart is needed for 9:16 framing.
