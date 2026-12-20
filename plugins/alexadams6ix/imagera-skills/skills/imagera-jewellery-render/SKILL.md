---
name: imagera-jewellery-render
description: "A jeweller wants a sketched piece shown as a realistic render, worn and boxed. Use when: \"Render my ring sketch in white gold\", \"Make my necklace drawing look real\", \"jewelry sketch\", \"jewellery sketch\", \"jewelry render\", \"jewellery render\". Runs the Imagera \"Jewellery from a sketch\" template (three pictures, about a minute)."
---

# Jewellery from a sketch

Your sketch becomes a photographic render of the piece, the piece worn and the piece in its gift box. Every shot is built from the render, so the design holds.

## When to use

A jeweller wants a sketched piece shown as a realistic render, worn and boxed.

## How to run it

- Ask for the sketch; the metal and stones are optional.
- Say these are renders of an unmade piece: never present them as photos of stock.

## Inputs

- `sketch` (image) — your jewellery sketch
- `material` (text, optional) — the metal and stones

## Steps

1. Render
2. Worn
3. Gift box

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "jewellery-render"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/jewellery-render` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
