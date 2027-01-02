---
name: imagera-apparel-product-views
description: "A shop needs clean product views of a garment for its listing. Use when: \"Ghost mannequin photo of this shirt\", \"Clean shop photos of my hoodie\", \"ghost mannequin\", \"invisible mannequin\", \"hanger shot\", \"apparel product photo\". Runs the Imagera \"Apparel product views\" template (three pictures, about a minute)."
---

# Apparel product views

Three shop views of the garment in your photo: an invisible-mannequin shot, a hanger shot and a fabric close-up. The garment keeps its colour, print and details.

## When to use

A shop needs clean product views of a garment for its listing.

## How to run it

- Ask for one clear photo of the garment.
- Never change the colour or print: a listing must show what ships.

## Inputs

- `garment` (image) — a photo of the garment

## Steps

1. Invisible mannequin
2. On hanger
3. Detail

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "apparel-product-views"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/apparel-product-views` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
