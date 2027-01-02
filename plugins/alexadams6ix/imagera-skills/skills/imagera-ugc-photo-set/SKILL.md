---
name: imagera-ugc-photo-set
description: "A brand wants casual creator-style photos of a person with its product. Use when: \"UGC photos of my skincare with this creator\", \"Selfie-style photos holding my product\", \"ugc photos\", \"ugc photo\", \"creator photos\", \"influencer photos with my product\". Runs the Imagera \"UGC photo set\" template (four pictures, about a minute)."
---

# UGC photo set

Four casual phone photos of the person in your photo with your product: a selfie holding it up, a mirror selfie, a first-person shot in hand and the product in use. Face and product stay as photographed.

## When to use

A brand wants casual creator-style photos of a person with its product.

## How to run it

- Ask for a photo of the creator and a photo of the product.
- Only a creator who agreed or an invented character: never a real public figure endorsing the product.
- For a talking video instead, offer Talking product review (/ugc-talking-review).

## Inputs

- `person` (image) — a clear photo of the creator
- `product` (image) — a photo of the product

## Steps

1. Selfie
2. Mirror selfie
3. POV
4. In use

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "ugc-photo-set"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/ugc-photo-set` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
