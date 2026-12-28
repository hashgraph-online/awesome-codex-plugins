---
name: imagera-sneaker-concept
description: "Someone wants to design an original sneaker and see it from every side. Use when: \"Design a running shoe in sage and cream\", \"Make a sneaker concept from these references\", \"sneaker design\", \"shoe design\", \"design a sneaker\", \"design a shoe\". Runs the Imagera \"Sneaker concept\" template (four pictures, about a minute)."
---

# Sneaker concept

A sneaker designed from your references and brief, shown from the side, from above, from below and on foot. Every view is built from the side view, so the design holds.

## When to use

Someone wants to design an original sneaker and see it from every side.

## How to run it

- Ask for reference pictures and a short brief: type, colours, materials.
- Make an original design: never copy another brand’s logo, stripes or trademarked shapes.
- Check the side view first; the other views inherit it.

## Inputs

- `references` (image) — reference pictures — shoes, materials, colours you like
- `brief` (text) — what the shoe is — type, colours, materials

## Steps

1. Side view
2. Top view
3. Outsole
4. On foot

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "sneaker-concept"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/sneaker-concept` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
