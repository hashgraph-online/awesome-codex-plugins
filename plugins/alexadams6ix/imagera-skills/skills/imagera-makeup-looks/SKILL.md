---
name: imagera-makeup-looks
description: "Someone wants to preview makeup looks on their own face. Use when: \"Show me with smoky eye makeup\", \"Try a few makeup looks on my selfie\", \"makeup look\", \"makeup looks\", \"try makeup\", \"makeup try on\". Runs the Imagera \"Makeup looks\" template (four pictures, about a minute)."
---

# Makeup looks

Four makeup looks on your photo: fresh natural, soft glam, evening and editorial colour. Your face, skin texture and features stay as photographed.

## When to use

Someone wants to preview makeup looks on their own face.

## How to run it

- Ask for a clear, front-facing photo.
- Keep skin texture and features: no slimming or smoothing beyond the makeup itself.
- Only adults, and only the person asking or someone who agreed.

## Inputs

- `photo` (image) — a clear, front-facing photo of you, bare-faced if possible

## Steps

1. Natural
2. Soft glam
3. Evening
4. Editorial

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "makeup-looks"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/makeup-looks` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
