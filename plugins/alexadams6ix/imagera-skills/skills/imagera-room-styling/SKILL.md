---
name: imagera-room-styling
description: "Someone wants to see an empty or furnished room styled in different looks. Use when: \"Stage this empty living room\", \"Show my bedroom in a few different styles\", \"virtual staging\", \"room makeover\", \"restyle my room\", \"stage this room\". Runs the Imagera \"Room styling\" template (four pictures, about a minute)."
---

# Room styling

Your room, empty or furnished, styled four ways. Walls, windows, floor and camera stay as photographed; each style is written in its own box so you can change it.

## When to use

Someone wants to see an empty or furnished room styled in different looks.

## How to run it

- Ask for a photo of the room; the four styles are editable.
- The room itself stays: for a property listing, say staged photos must be labelled as virtually staged where the listing site requires it.

## Inputs

- `room` (image) — a photo of the room
- `style_1` (text, optional) — the first style
- `style_2` (text, optional) — the second style
- `style_3` (text, optional) — the third style
- `style_4` (text, optional) — the fourth style

## Steps

1. Style 1
2. Style 2
3. Style 3
4. Style 4

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "room-styling"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/room-styling` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
