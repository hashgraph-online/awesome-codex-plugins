---
name: imagera-faceless-video
description: "Create faceless explainers, dark-history stories, documentaries or educational Shorts/Reels without showing a face on camera. Use when: \"Create a faceless short video explaining how deep-sea cables cross the ocean\", \"Make a moody documentary Reel about the history of espresso\", \"faceless video\", \"faceless short\", \"faceless youtube\", \"faceless tiktok\". Runs the Imagera \"Faceless short video scenes\" template (four cohesive 9:16 faceless story scenes, about a minute)."
---

# Faceless short video scenes

Turns any topic or narration script into four cohesive vertical 9:16 scene visuals in one chosen visual style (cinematic, documentary, illustrated or anime) ready to animate, voice and caption into a faceless short.

## When to use

Create faceless explainers, dark-history stories, documentaries or educational Shorts/Reels without showing a face on camera.

## How to run it

- Ask for the topic (or draft script), visual style, and target duration.
- Write a tight hook-first narration script first, get approval, then generate the four cohesive 9:16 scene stills.
- For a finished video in MCP, animate the stills, generate narration with `generate_voice`, join clips with `edit_video`, lay the voiceover, and burn captions.

## Inputs

- `topic` (text) — the story, fact or explainer script for the video
- `style` (text, optional) — the art style (cinematic realism, moody documentary, anime, 3D illustration)

## Steps

1. Scene 1 — Scroll-stopping hook
2. Scene 2 — Setup & context
3. Scene 3 — Turning point
4. Scene 4 — Payoff & takeaway

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "faceless-video"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/faceless-video` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
