---
name: imagera-beauty-swatches
description: "A beauty brand wants texture and shade swatch photos of a product. Use when: \"Swatch photos of my lipstick on different skin tones\", \"Texture shot of my foundation\", \"swatch\", \"swatches\", \"texture shot\", \"shade swatch\". Runs the Imagera \"Beauty swatches\" template (three pictures, about a minute)."
---

# Beauty swatches

Three photos of your product’s colour and texture: a texture smear, arm swatches on three skin tones and a styled flat lay. The product keeps its exact shade and packaging.

## When to use

A beauty brand wants texture and shade swatch photos of a product.

## How to run it

- Ask for a clear photo of the product.
- Say the swatches are illustrations: shade accuracy must be checked against the real product before a listing uses them.

## Inputs

- `product` (image) — a photo of the product

## Steps

1. Texture
2. Skin swatches
3. Flat lay

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "beauty-swatches"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/beauty-swatches` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
