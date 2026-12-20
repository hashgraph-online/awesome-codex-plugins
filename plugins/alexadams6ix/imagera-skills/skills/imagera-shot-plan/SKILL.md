---
name: imagera-shot-plan
description: "Plan a consistent multi-shot sequence (wide, medium, close-up, hero) and preview visual keyframes before rendering video. Use when: \"Plan four consistent shots of a chef plating ramen in a late-night Tokyo kitchen\", \"Create a multi-angle shot plan for a hiker reaching a misty summit\", \"shot plan\", \"smart shot\", \"shot list\", \"multi angle shots\". Runs the Imagera \"Multi-angle shot plan\" template (four matched multi-angle keyframes, about a minute)."
---

# Multi-angle shot plan

Breaks one scene idea into four consistent camera angles — wide establishing, medium action, close-up detail and hero finish — so you approve visual continuity and framing before spending video credits.

## When to use

Plan a consistent multi-shot sequence (wide, medium, close-up, hero) and preview visual keyframes before rendering video.

## How to run it

- Ask for the scene, subject, visual style, and an optional reference photo.
- Deliver a concise camera shot table (shot number, lens, framing, camera movement, duration) alongside the four matched keyframe images.
- Wait for the user to approve the keyframes before animating any shot into video.

## Inputs

- `scene` (text) — the character, setting and action happening in the scene
- `style` (text, optional) — the visual look, lens feel and lighting
- `reference` (image, optional) — an optional subject or location reference photo

## Steps

1. Shot 1 — Wide establishing (24mm)
2. Shot 2 — Medium action (50mm)
3. Shot 3 — Close-up detail (85mm)
4. Shot 4 — Hero reverse / finish (35mm)

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "shot-plan"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/shot-plan` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
