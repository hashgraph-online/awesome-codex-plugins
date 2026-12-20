---
name: imagera-product-photoshoot
description: "Run a brand-quality multi-mode product photoshoot (studio, lifestyle, hands close-up, hero banner, conceptual CGI) from one product photo. Use when: \"Run a full product photoshoot for this olive oil bottle\", \"Shoot my ceramic mug in studio, lifestyle, hands and hero banner styles\", \"product photoshoot\", \"brand photoshoot\", \"studio photoshoot\", \"lifestyle product shoot\". Runs the Imagera \"Multi-mode product photoshoot\" template (five commercial photoshoot styles, about a minute)."
---

# Multi-mode product photoshoot

Runs a complete five-mode commercial photoshoot from a single product photo — clean studio packshot, real-world lifestyle scene, close-up hands demonstration, wide website hero banner and sculptural conceptual studio art.

## When to use

Run a brand-quality multi-mode product photoshoot (studio, lifestyle, hands close-up, hero banner, conceptual CGI) from one product photo.

## How to run it

- Ask for a clear product photo and the desired brand mood or photoshoot mode(s).
- If the user only wants one specific mode (studio, lifestyle, closeup_with_hands, moodboard_pin, hero_banner, social_carousel, ad_pack, virtual_tryon, conceptual, restyle), call `product_photoshoot` or generate just the requested mode.
- Inspect every shot to make sure the product shape, label and colours stayed faithful to the upload.

## Inputs

- `product` (image) — a clear photo of your product
- `brand` (text, optional) — your brand look, materials and ideal environment

## Steps

1. Studio packshot
2. Lifestyle scene
3. Close-up with hands
4. Wide hero banner
5. Conceptual studio art

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "product-photoshoot"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/product-photoshoot` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
