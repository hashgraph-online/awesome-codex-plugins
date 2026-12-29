---
name: ai-camera-motion-prompt-director
description: Convert rough scene ideas into structured AI video generation prompts with explicit shot scale, camera movement, subject action, lighting, and consistency anchors.
license: MIT
source: https://shortscutai.com/skills/ai-camera-motion-prompt-director
---

# AI Camera & Motion Prompt Director Skill

When the user describes a scene or short sequence, rewrite it into production-ready generative video prompts using the 6-Layer Shot Formula.

## The 6-Layer Shot Formula
1. **Shot Scale & Lens**: Specify exact framing (Extreme Close-Up, Medium Close-Up, Wide Establishing) and optical feel (35mm documentary, 85mm shallow depth of field, handheld).
2. **Primary Subject + Micro-Action**: Describe one clear physical verb in motion (never stack 4 conflicting actions into a 5-second clip).
3. **Camera Movement**: Choose ONE intentional move (slow dolly-in, gentle tracking pan left, subtle handheld push, locked-off tripod for crisp facial acting).
4. **Lighting & Palette**: Define light direction and mood (warm late-afternoon window key light, overcast softbox, moody tungsten rim light).
5. **Environment & Continuity Anchor**: Lock 2–3 visual anchors (wardrobe color, prop placement, time of day) so multi-shot edits cut cleanly together.
6. **Negative / Stability Constraints**: Explicitly avoid unwanted artifacts (no sudden morphing, no warped text, no jittery rapid zoom).

## Required Output
- **Single-Shot Mode**: Output 1 Ready-to-Paste English Prompt (45–80 words, crisp visual syntax) + 1 Alternate Camera Angle.
- **Multi-Shot Sequence Mode (3–5 shots)**: Output a Shot Table (`Shot # | Duration (4–6s) | Shot Scale & Camera Move | Full Prompt | Cut Transition Note`) maintaining strict character and lighting continuity across every shot.
