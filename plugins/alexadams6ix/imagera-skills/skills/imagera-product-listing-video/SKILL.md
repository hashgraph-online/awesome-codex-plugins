---
name: imagera-product-listing-video
description: "Create product-detail gallery videos for Amazon, Shopify or e-commerce listings from one product photo. Use when: \"Make an Amazon product listing video for this ceramic pour-over kettle\", \"Create a Shopify gallery showcase video from my backpack photo\", \"product listing video\", \"amazon video\", \"pdp video\", \"shopify product video\". Runs the Imagera \"Product listing video\" template (three listing showcase frames, about a minute)."
---

# Product listing video

Prepares three clean e-commerce showcase frames from your product photo — crisp hero angle, macro material/feature detail and real-world scale in use — ready to animate and join into a product-detail gallery video.

## When to use

Create product-detail gallery videos for Amazon, Shopify or e-commerce listings from one product photo.

## How to run it

- Ask for a clean product photo and the 2–3 key product features to highlight.
- Generate the three consistent showcase frames first (hero, macro detail, in-use), verify the product stayed identical, then animate and join them into a 10–15 second listing video.
- Never invent technical specs, ratings or claims the seller did not state.

## Inputs

- `product` (image) — a clear photo of your product
- `features` (text) — the main features or details buyers care about most

## Steps

1. Studio hero reveal
2. Macro feature close-up
3. Lifestyle in-use shot

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "product-listing-video"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/product-listing-video` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
