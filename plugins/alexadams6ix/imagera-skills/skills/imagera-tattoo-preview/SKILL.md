---
name: imagera-tattoo-preview
description: "Someone wants to preview a tattoo design on their own skin before getting it. Use when: \"How would this tattoo look on my forearm?\", \"Preview this design on my shoulder\", \"tattoo preview\", \"tattoo on me\", \"see a tattoo\", \"tattoo placement\". Runs the Imagera \"Tattoo preview\" template (three pictures, about a minute)."
---

# Tattoo preview

The design from your picture on the spot from your photo: freshly done, healed, and smaller. Your skin and body stay as photographed.

## When to use

Someone wants to preview a tattoo design on their own skin before getting it.

## How to run it

- Ask for a photo of the placement and the design.
- Only adults, and only their own skin.
- Say the healed look is an illustration: real healing depends on the skin and the artist.

## Inputs

- `spot` (image) — a photo of where the tattoo goes
- `design` (image) — the tattoo design

## Steps

1. Fresh
2. Healed
3. Smaller

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "tattoo-preview"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/tattoo-preview` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
