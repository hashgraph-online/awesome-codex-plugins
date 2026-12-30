---
name: imagera-fabric-swap
description: "Someone wants to see an existing garment made in a different fabric. Use when: \"Show this dress in linen\", \"Swap the fabric on my jacket to this tweed\", \"fabric swap\", \"different fabric\", \"change the fabric\", \"swap the fabric\". Runs the Imagera \"Fabric swap\" template (three pictures, about a minute)."
---

# Fabric swap

The garment from your photo remade in the fabric from your swatch: the garment, a close-up of the new fabric and the garment worn. The cut, seams and details stay as photographed.

## When to use

Someone wants to see an existing garment made in a different fabric.

## How to run it

- Ask for a photo of the garment and a photo of the swatch.
- Only the fabric changes: check the cut and trims are unchanged before handing over.

## Inputs

- `garment` (image) — a photo of the garment
- `swatch` (image) — a photo of the fabric swatch

## Steps

1. New fabric
2. Fabric close-up
3. Worn

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "fabric-swap"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/fabric-swap` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
