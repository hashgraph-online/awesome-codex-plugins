---
name: imagera-product-angles
description: "A shop wants a product shown from every side on white. Use when: \"Show my bag from every angle\", \"360 views of my bottle\", \"360 product\", \"product angles\", \"every angle\", \"all angles of my product\". Runs the Imagera \"Product angles\" template (six pictures, about a minute)."
---

# Product angles

Six views of your product on white: front, back, both sides, top and three-quarter. Sides your photo does not show are inferred; add a photo of the back for the most faithful set.

## When to use

A shop wants a product shown from every side on white.

## How to run it

- Ask for a product photo; a photo of the back makes the set more faithful.
- Say plainly that sides the photos do not show are inferred and must be checked before a listing uses them.
- For the same product across many later images, offer Object ID (/object-id).

## Inputs

- `product` (image) — a photo of the product
- `back` (image, optional) — a photo of the back, if you have one

## Steps

1. Front
2. Back
3. Left side
4. Right side
5. Top
6. Three-quarter

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "product-angles"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/product-angles` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
