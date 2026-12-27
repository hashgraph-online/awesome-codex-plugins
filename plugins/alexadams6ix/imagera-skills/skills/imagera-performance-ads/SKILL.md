---
name: imagera-performance-ads
description: "Create paid social performance ads across 9:16 Stories/Reels, 3:4 feed and 1:1 placements from a product photo. Use when: \"Create performance ads for my insulated water bottle for runners\", \"Make Meta and TikTok paid social ads from this product photo\", \"performance ads\", \"paid social ads\", \"meta ads\", \"tiktok ads\". Runs the Imagera \"Performance ad pack\" template (three multi-placement ad creatives, about a minute)."
---

# Performance ad pack

Creates three distinct paid-social creatives from one product photo — a 9:16 vertical Stories/Reels hook, a 3:4 portrait Instagram/Meta feed stopper and a 1:1 direct-offer graphic — each with clean space for your copy.

## When to use

Create paid social performance ads across 9:16 Stories/Reels, 3:4 feed and 1:1 placements from a product photo.

## How to run it

- Ask for the product photo, target audience, and the single clearest product benefit or offer.
- Generate the three placement-ready creatives (9:16, 3:4, 1:1) without inventing fake prices, testimonials or discounts.
- Offer to animate the 9:16 frame or spin up opening variations with Hook variants (/hook-variants) after review.

## Inputs

- `product` (image) — a clear photo of your product
- `offer` (text) — who you are targeting and the main benefit to highlight
- `headline` (text, optional) — short headline words to reserve space for (optional)

## Steps

1. 9:16 Stories & Reels hook
2. 3:4 Feed scroll-stopper
3. 1:1 Direct-offer square

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "performance-ads"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/performance-ads` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
