---
name: imagera-remodel-preview
description: "Someone has chosen products and wants to see their room remodelled with them. Use when: \"Show my bathroom with these tiles and taps\", \"Remodel my kitchen with these cabinets\", \"remodel\", \"renovation preview\", \"materials board\", \"mood board for my room\". Runs the Imagera \"Remodel preview\" template (three pictures, about a minute)."
---

# Remodel preview

Your room remodelled with the tiles, fixtures or furniture from your photos, a materials board of those products, and a close detail. The room’s layout stays as photographed.

## When to use

Someone has chosen products and wants to see their room remodelled with them.

## How to run it

- Ask for a room photo and photos of the chosen products.
- Say it is a visual preview, not a measured plan.

## Inputs

- `room` (image) — a photo of the room
- `products` (image) — photos of the products you chose — tiles, fixtures, furniture
- `notes` (text, optional) — anything to keep or change

## Steps

1. Remodel
2. Materials board
3. Detail

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "remodel-preview"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/remodel-preview` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
