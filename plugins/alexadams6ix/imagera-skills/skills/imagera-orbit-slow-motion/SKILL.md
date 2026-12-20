---
name: imagera-orbit-slow-motion
description: "Someone wants a glossy slow-motion clip of themselves with the camera circling them. Use when: \"Make a slow-motion orbit video of me\", \"A glam robot-arm shot from my photo\", \"orbit shot\", \"slow motion orbit\", \"robot arm shot\", \"slow-mo of me\". Runs the Imagera \"Slow-motion orbit\" template (a hero still and one short slow-motion clip, a few minutes)."
---

# Slow-motion orbit

A glossy hero still of you built from your photo, then a slow-motion clip that opens on it as the camera sweeps around you. Your face stays as photographed.

## When to use

Someone wants a glossy slow-motion clip of themselves with the camera circling them.

## How to run it

- Ask for a clear photo; the place and outfit are optional.
- Only the person asking or someone who agreed; never a real public figure.
- Check the face in the still before the clip, which opens on it.

## Inputs

- `photo` (image) — a clear photo of you
- `look` (text, optional) — the place and outfit

## Steps

1. Hero still
2. Orbit clip

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "orbit-slow-motion"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/orbit-slow-motion` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
