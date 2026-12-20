---
name: imagera-dish-photos
description: "A restaurant or cook wants better photos of a dish from a phone shot. Use when: \"Make my burger photo look professional\", \"Menu photos of this pasta\", \"food photo\", \"dish photo\", \"food photography\", \"menu photo\". Runs the Imagera \"Dish photos\" template (six pictures, about a minute)."
---

# Dish photos

Your dish from a phone photo, shot six ways: a menu hero, overhead, a delivery-app tile, bright and minimal, moody, and fine-dining plating. The food stays the dish you made.

## When to use

A restaurant or cook wants better photos of a dish from a phone shot.

## How to run it

- Ask for a phone photo of the dish; the venue look is optional.
- Keep the dish honest: never add ingredients or enlarge the portion, as customers order from these.

## Inputs

- `dish` (image) — a phone photo of the dish
- `venue` (text, optional) — the look of the place

## Steps

1. Menu hero
2. Overhead
3. Delivery tile
4. Minimal
5. Moody
6. Fine dining

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "dish-photos"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/dish-photos` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
