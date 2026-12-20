---
name: imagera-seamless-print
description: "Someone wants a repeating textile print, colourways and a garment preview from one motif. Use when: \"Make a seamless pattern from my drawing\", \"Turn this flower motif into a fabric print\", \"seamless pattern\", \"repeat pattern\", \"textile print\", \"pattern maker\". Runs the Imagera \"Print and pattern\" template (three pictures, about a minute)."
---

# Print and pattern

Your motif becomes a repeating print tile, a sheet of colourways and the print on a garment. Built to repeat: check the tile edges before sending it to print.

## When to use

Someone wants a repeating textile print, colourways and a garment preview from one motif.

## How to run it

- Ask for the motif; the colourways are optional.
- The tile is designed to repeat but not guaranteed seamless: tell them to check the edges before printing.
- Never add a brand name or words to the print.

## Inputs

- `motif` (image) — the motif or artwork to repeat
- `colours` (text, optional) — the colourways to try

## Steps

1. Print tile
2. Colourways
3. On garment

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "seamless-print"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/seamless-print` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
