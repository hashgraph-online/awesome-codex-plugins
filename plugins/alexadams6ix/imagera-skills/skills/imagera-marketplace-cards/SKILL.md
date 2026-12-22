---
name: imagera-marketplace-cards
description: "Build a complete set of marketplace product cards (compliant pure-white main image, secondary feature cards and A+ visuals). Use when: \"Create Amazon product listing cards for this stainless steel French press\", \"Make a 5-image marketplace gallery set for my leather wallet\", \"marketplace cards\", \"amazon cards\", \"amazon a+ images\", \"listing gallery cards\". Runs the Imagera \"Marketplace product cards\" template (five marketplace product cards, about a minute)."
---

# Marketplace product cards

Produces five structured e-commerce listing gallery images from one product photo — pure-white main image, key-benefit spotlight, detail & craft zoom, lifestyle-in-use scene and gift/bundle showcase.

## When to use

Build a complete set of marketplace product cards (compliant pure-white main image, secondary feature cards and A+ visuals).

## How to run it

- Ask for a clear product photo and the 2–3 real features the seller wants highlighted.
- Ensure Card 1 stays strictly on pure white with zero extra props or text so it passes marketplace main-image rules.
- Leave clean negative space on Card 2 so callout text stays readable without overlapping the product.

## Inputs

- `product` (image) — a clear photo of your product
- `highlights` (text) — the top 3 selling points or materials buyers should notice

## Steps

1. Card 1 — Pure-white main image
2. Card 2 — Key benefit spotlight
3. Card 3 — Material & detail macro
4. Card 4 — Lifestyle & scale in use
5. Card 5 — Presentation & bundle view

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "marketplace-cards"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/marketplace-cards` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
