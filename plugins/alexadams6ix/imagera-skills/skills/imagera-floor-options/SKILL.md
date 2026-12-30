---
name: imagera-floor-options
description: "Someone is choosing between floors or tiles and wants to see each in their room. Use when: \"Show my kitchen with these two tiles\", \"Which of these floors suits my living room?\", \"floor options\", \"flooring options\", \"try a new floor\", \"tile options\". Runs the Imagera \"Floor options\" template (three pictures, about a minute)."
---

# Floor options

Your room with each of two floors from your photos, and both samples side by side. Everything but the floor stays as photographed.

## When to use

Someone is choosing between floors or tiles and wants to see each in their room.

## How to run it

- Ask for a room photo and two floor sample photos, in that order.

## Inputs

- `room` (image) — a photo of the room
- `floor_a` (image) — a photo of the first floor sample
- `floor_b` (image) — a photo of the second floor sample

## Steps

1. Floor A
2. Floor B
3. Samples

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "floor-options"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/floor-options` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
