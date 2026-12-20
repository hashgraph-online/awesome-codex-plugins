---
name: imagera-nail-design-preview
description: "Someone wants to preview a nail design on their own hand. Use when: \"Show this nail art on my hand\", \"Try these nails in other colours\", \"nail art\", \"nail design\", \"nails try on\", \"manicure preview\". Runs the Imagera \"Nail design preview\" template (three pictures, about a minute)."
---

# Nail design preview

The nail design from your picture on your own hand, a close-up of the nails, and the design in two other colourways.

## When to use

Someone wants to preview a nail design on their own hand.

## How to run it

- Ask for a photo of the hand and a picture of the design; colourways are optional.

## Inputs

- `hand` (image) — a photo of your hand
- `design` (image) — a picture of the nail design
- `colours` (text, optional) — the other colourways to try

## Steps

1. On hand
2. Close-up
3. Colourways

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "nail-design-preview"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/nail-design-preview` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
