---
name: imagera-packaging-design
description: "Someone wants packaging concepts built around their logo. Use when: \"Design packaging for my coffee brand\", \"Box and pouch concepts with my logo\", \"packaging design\", \"design my packaging\", \"package design\", \"packaging concept\". Runs the Imagera \"Packaging concepts\" template (four pictures, about a minute)."
---

# Packaging concepts

A label designed around your logo, then that label on a box, a pouch and a shop shelf. The logo is the only text; the packs are built from the label, so they match.

## When to use

Someone wants packaging concepts built around their logo.

## How to run it

- Ask for the logo and what the product is; the look is optional.
- The logo is the only text: never add product names, claims, ingredients or barcodes.
- Check the label first; the packs inherit it.

## Inputs

- `logo` (image) — your logo
- `product` (text) — what the product is
- `look` (text, optional) — the look — colours, mood

## Steps

1. Label
2. Box
3. Pouch
4. On shelf

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "packaging-design"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/packaging-design` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
