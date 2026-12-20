---
name: imagera-merch-mockups
description: "A brand wants to see its logo on merchandise before ordering. Use when: \"Put my logo on a cap and a tee\", \"Merch mockups for my café logo\", \"merch mockup\", \"logo mockup\", \"logo on merch\", \"logo on a mug\". Runs the Imagera \"Logo merch mockups\" template (five pictures, about a minute)."
---

# Logo merch mockups

Your logo on an embroidered cap, a printed tee, a tote bag, a mug and a debossed notebook, each in the way that item is really decorated. The logo is reproduced exactly.

## When to use

A brand wants to see its logo on merchandise before ordering.

## How to run it

- Ask for the logo.
- Check the logo is reproduced exactly on each item; re-run any with a slip.

## Inputs

- `logo` (image) — your logo

## Steps

1. Cap
2. Tee
3. Tote
4. Mug
5. Notebook

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "merch-mockups"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/merch-mockups` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
