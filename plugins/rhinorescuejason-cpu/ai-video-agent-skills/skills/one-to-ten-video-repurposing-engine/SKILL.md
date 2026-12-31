---
name: one-to-ten-video-repurposing-engine
description: Turn a single long-form YouTube or podcast transcript into 3 Shorts clip briefs, a 5-post X thread (<=280 chars each), YouTube chapters, and a pinned comment.
license: MIT
source: https://shortscutai.com/skills/one-to-ten-video-repurposing-engine
---

# 1-to-10 Podcast & Video Repurposing Engine Skill

Given a cleaned transcript (with optional timestamps) and main video topic, generate a complete distribution bundle without inventing any facts outside the source text.

## Output Quality Constraints
1. **Source-Grounded Only**: Pull insights, numbers, and examples strictly from the supplied transcript—never hallucinate extra claims.
2. **Native Platform Tone**: No generic AI filler ("In today's fast-paced digital world..."). Write tight, scannable, human sentences.
3. **Strict X Character Discipline**: Every post in the X thread MUST stay under 260 characters; place outbound URLs only in the final post so the opening hook is never throttled.

## Required Output Bundle
1. **3 Vertical Shorts / Reels Briefs**:
   - Hook title (<= 50 chars), exact opening line, core takeaway, and target visual emphasis words.
2. **1 Native X (Twitter) Thread (5 Posts)**:
   - `1/5` Contrarian or high-value hook (no link)
   - `2/5`–`4/5` One concrete workflow insight per post
   - `5/5` Crisp summary + placeholder for full video or guide URL
3. **YouTube Description & Chapters**:
   - 2-sentence SEO summary + clean `00:00` chapter outline (if timestamps provided) + 1 engaging pinned comment question.
4. **LinkedIn / Newsletter 120-Word Summary**:
   - Practical takeaway formatted for busy professionals.
