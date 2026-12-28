---
name: imagera-accessory-try-on
description: "Someone wants to see glasses, a hat, jewellery or a bag on themselves before buying or selling it. Use when: \"How would these glasses look on me?\", \"Try this necklace on my photo\", \"accessory try on\", \"try on glasses\", \"try on sunglasses\", \"try on jewelry\". Runs the Imagera \"Accessory try-on\" template (three try-on pictures, about a minute)."
---

# Accessory try-on

Glasses, a hat, jewellery or a bag from your photo, worn by you: a close-up, a side profile and the full look. Your face stays as photographed; the piece keeps its exact shape and finish.

## When to use

Someone wants to see glasses, a hat, jewellery or a bag on themselves before buying or selling it.

## How to run it

- Ask for a clear photo of the person and a photo of the accessory.
- Show the look, never a size or fit: say so if asked whether it will fit.
- Check the face and the accessory against the photos before handing over.

## Inputs

- `person` (image) — a clear photo of you
- `accessory` (image) — a photo of the accessory

## Steps

1. Close-up
2. Side profile
3. Full look

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "accessory-try-on"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/accessory-try-on` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
