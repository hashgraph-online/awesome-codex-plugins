---
name: imagera-shopfront-sign
description: "A shop owner wants to see signage with their logo on their own premises. Use when: \"Show my logo on my bakery front\", \"Mock up a lit sign for my shop\", \"shop sign\", \"storefront sign\", \"shopfront sign\", \"signage mockup\". Runs the Imagera \"Shop sign mockups\" template (four pictures, about a minute)."
---

# Shop sign mockups

Your logo on your own shopfront from a photo: a fascia by day and lit at night, a hanging blade sign and window lettering. The building stays as photographed.

## When to use

A shop owner wants to see signage with their logo on their own premises.

## How to run it

- Ask for a photo of the shopfront and the logo.
- Say it is a visual preview: real signs need local permission and a sign maker’s drawings.

## Inputs

- `shopfront` (image) — a photo of the shopfront
- `logo` (image) — your logo

## Steps

1. Fascia day
2. Fascia night
3. Blade sign
4. Window vinyl

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "shopfront-sign"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/shopfront-sign` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
