---
name: imagera-label-mockups
description: "Someone has finished label art and wants it shown on the real container. Use when: \"Mock up my wine label on a bottle\", \"Show my label on a jar on a shelf\", \"label mockup\", \"packaging mockup\", \"bottle mockup\", \"jar mockup\". Runs the Imagera \"Label mockups\" template (four pictures, about a minute)."
---

# Label mockups

Your finished label on the container you name: a packshot, a three-quarter view, on a shelf and in hand. The label is reproduced exactly.

## When to use

Someone has finished label art and wants it shown on the real container.

## How to run it

- Ask for the label artwork and the container type.
- Check every word on the label against the artwork; re-run a shot with a slip.

## Inputs

- `label` (image) — your label artwork
- `container` (text) — the container — bottle, jar, can or box

## Steps

1. Packshot
2. Three-quarter
3. On shelf
4. In hand

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "label-mockups"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/label-mockups` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
