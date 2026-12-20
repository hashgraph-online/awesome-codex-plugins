---
name: imagera-hook-variants
description: "Someone has a product and wants several different opening clips for an ad, to test which first second holds attention. Use when: \"Give me three different hooks for my product ad\", \"I need opening clips to test for my skincare ad\", \"Make scroll-stopping first seconds for this product\", \"hook variants\", \"ad hooks\", \"opening hooks\", \"different hooks\". Runs the Imagera \"Hook variants\" template (three opening frames and three short clips with sound, and one file of all of them, a few minutes)."
---

# Hook variants

Three different first seconds for the same product, built from your product photo: the reveal, the extreme close-up and the hand-off. Each is a vertical opening frame and a short clip with its own sound, to put in front of the ad you already have; one extra file plays all of them back to back.

## When to use

Someone has a product and wants several different opening clips for an ad, to test which first second holds attention.

## How to run it

- Ask for one clear product photo. Nothing else is needed: the three openings are fixed and different on purpose.
- Say what they get: three short vertical clips to put in front of their ad. This does not edit or join their existing ad.
- Never promise that an opening will perform: say they are three to test, and that only their own numbers decide.
- Before handing them over, check the product matches the photo in every clip; hands holding a product can warp, so re-run a clip with a slip.
- For a whole ad from a photo, offer Product ad video (/product-ad-video); for still ads, the Static ad pack (/static-ad-pack).

## Inputs

- `product` (image) — a photo of your product

## Steps

1. Opening frames ×3
2. Opening clips ×3
3. Join

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "hook-variants"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/hook-variants` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
