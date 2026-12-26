---
name: imagera-garment-flats
description: "Someone needs technical flat drawings, colourways or construction details from a photo of a garment. Use when: \"Make a tech pack flat of this shirt\", \"Front and back flats from my garment photo\", \"technical flat\", \"tech pack\", \"fashion flat\", \"flat sketch\". Runs the Imagera \"Garment flats\" template (four flat drawings, about a minute)."
---

# Garment flats

Clean line drawings of the garment in your photo, front and back, a colourway sheet and a sheet of construction close-ups. Drawn from the photo: check seams and measurements before they go to a factory.

## When to use

Someone needs technical flat drawings, colourways or construction details from a photo of a garment.

## How to run it

- Ask for a clear photo of the garment; a photo of the back and the colourways are optional.
- The drawings carry no labels or measurements: never invent sizes, specs or callout text.
- Say plainly the flats are drawn from a photo and must be checked before they go to a factory.

## Inputs

- `garment` (image) — a clear photo of the garment, laid flat or on a hanger
- `back` (image, optional) — a photo of the back, if you have one
- `colours` (text, optional) — the colourways to show

## Steps

1. Front flat
2. Back flat
3. Colourways
4. Details

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "garment-flats"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/garment-flats` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
