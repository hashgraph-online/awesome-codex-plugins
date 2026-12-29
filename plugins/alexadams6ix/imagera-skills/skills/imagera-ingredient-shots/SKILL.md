---
name: imagera-ingredient-shots
description: "A skincare, food or drink brand wants hero shots of a product with its ingredients. Use when: \"Hero shot of my serum with vitamin C oranges\", \"My face oil with rosehip and lavender\", \"ingredient shot\", \"ingredient photo\", \"with its ingredients\", \"ingredients around\". Runs the Imagera \"Ingredient shots\" template (three pictures, about a minute)."
---

# Ingredient shots

Your product with the ingredients you name, three ways: a splash shot, a spa flat lay and a botanical still life. The product stays exactly as photographed.

## When to use

A skincare, food or drink brand wants hero shots of a product with its ingredients.

## How to run it

- Ask for a product photo and the ingredients to show.
- Show only the ingredients they name; never imply a claim or benefit in the picture.

## Inputs

- `product` (image) — a photo of the product
- `ingredients` (text) — the key ingredients to show

## Steps

1. Splash
2. Spa flat lay
3. Botanical

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "ingredient-shots"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/ingredient-shots` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
