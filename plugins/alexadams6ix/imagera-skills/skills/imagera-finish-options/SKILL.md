---
name: imagera-finish-options
description: "A designer or brand wants to compare a product in different materials and finishes. Use when: \"Show this chair in oak, walnut and black\", \"My glasses frame in three finishes\", \"finish options\", \"material options\", \"cmf\", \"different finishes\". Runs the Imagera \"Finish options\" template (five pictures, about a minute)."
---

# Finish options

Your product in three finishes you name, a swatch board of those finishes and the product in a real setting. Shape and proportions stay as photographed.

## When to use

A designer or brand wants to compare a product in different materials and finishes.

## How to run it

- Ask for a product photo; the three finishes are editable.
- Only the finish changes; check the shape holds in each.

## Inputs

- `product` (image) — a photo of the product
- `finish_1` (text, optional) — the first finish
- `finish_2` (text, optional) — the second finish
- `finish_3` (text, optional) — the third finish

## Steps

1. Finish 1
2. Finish 2
3. Finish 3
4. Swatch board
5. In context

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "finish-options"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/finish-options` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
