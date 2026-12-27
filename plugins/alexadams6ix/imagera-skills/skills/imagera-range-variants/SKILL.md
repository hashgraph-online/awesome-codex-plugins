---
name: imagera-range-variants
description: "A brand wants to see a product extended into new flavours, shades or colours. Use when: \"Show my drink in mango, lime and berry\", \"My lipstick in three new shades\", \"flavour range\", \"flavor range\", \"shade range\", \"colour variants\". Runs the Imagera \"Range variants\" template (four pictures, about a minute)."
---

# Range variants

Your product in three new variants you name — flavours, shades or colours — each as its own packshot, plus the whole range lined up. Only the named variant changes.

## When to use

A brand wants to see a product extended into new flavours, shades or colours.

## How to run it

- Ask for a product photo and three variant names.
- Only the variant’s colours and name change; never add claims or new copy.
- Check each pack’s spelling against the names given.

## Inputs

- `product` (image) — a photo of the product
- `variant_1` (text) — the first variant — a flavour, shade or colour
- `variant_2` (text) — the second variant
- `variant_3` (text) — the third variant

## Steps

1. Variant 1
2. Variant 2
3. Variant 3
4. Line-up

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "range-variants"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/range-variants` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
