---
name: imagera-flat-to-lookbook
description: "Someone has a technical flat and wants sample and lookbook photos before a garment is made. Use when: \"Make lookbook photos from my flat drawing\", \"Show this tech flat as a real garment on a model\", \"lookbook\", \"flat to photo\", \"flat to lookbook\". Runs the Imagera \"Flat to lookbook\" template (four pictures, about a minute)."
---

# Flat to lookbook

A technical flat becomes a sample photo, two lookbook shots on a model and a styled flat lay. Every shot is built from the sample, so the garment matches throughout.

## When to use

Someone has a technical flat and wants sample and lookbook photos before a garment is made.

## How to run it

- Ask for the technical flat; a fabric photo and who wears it are optional.
- Say these are previews of an unmade garment, never photos of a real sample.
- Check the sample against the flat first: the lookbook shots inherit any slip.

## Inputs

- `flat` (image) — your technical flat
- `fabric` (image, optional) — a photo of the fabric, if you have one
- `model` (text, optional) — who wears it and where

## Steps

1. Sample
2. Lookbook 1
3. Lookbook 2
4. Flat lay

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "flat-to-lookbook"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/flat-to-lookbook` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
