---
name: imagera-bundle-shots
description: "A shop wants photos of several products sold together. Use when: \"Photo of my three candles as a gift set\", \"Bundle shot of my skincare routine\", \"bundle photo\", \"bundle shot\", \"gift set photo\", \"product bundle\". Runs the Imagera \"Bundle shots\" template (three pictures, about a minute)."
---

# Bundle shots

The products from your photos grouped as one set: a bundle on white, an open gift box and a lifestyle shot. Every product stays exactly as photographed.

## When to use

A shop wants photos of several products sold together.

## How to run it

- Ask for photos of each product; the occasion is optional.
- Never add a product that was not given.

## Inputs

- `products` (image) — photos of the products in the set
- `occasion` (text, optional) — the occasion or setting

## Steps

1. Bundle
2. Gift box
3. Lifestyle

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "bundle-shots"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/bundle-shots` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
