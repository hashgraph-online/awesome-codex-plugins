---
name: imagera-garment-design
description: "A designer wants to see a sketched or referenced garment as a flat, a sample, worn, and in other colours. Use when: \"Turn my dress sketch into a sample photo\", \"Make my jacket design real from this drawing\", \"fashion sketch\", \"garment from sketch\", \"sketch to garment\", \"design a garment\". Runs the Imagera \"Garment from a sketch\" template (four pictures, about a minute)."
---

# Garment from a sketch

Your sketch or reference becomes a technical flat, a sample on a dress form, the sample on a model and a colour range. The later pictures are built from the sample, so the design holds.

## When to use

A designer wants to see a sketched or referenced garment as a flat, a sample, worn, and in other colours.

## How to run it

- Ask for the sketch or reference; a fabric photo and a one-line description are optional.
- Keep to what the sketch shows: never add logos, prints or trims it does not have.
- Check the sample against the sketch before the model and colour shots, which are built from it.

## Inputs

- `sketch` (image) — your sketch or a reference picture of the design
- `fabric` (image, optional) — a photo of the fabric, if you have one
- `garment` (text, optional) — what the garment is

## Steps

1. Technical flat
2. Sample
3. On model
4. Colour range

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "garment-design"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/garment-design` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
