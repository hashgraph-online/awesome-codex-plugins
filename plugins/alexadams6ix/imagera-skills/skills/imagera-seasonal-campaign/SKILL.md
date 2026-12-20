---
name: imagera-seasonal-campaign
description: "A brand wants one product shown across seasons or events of the year. Use when: \"Christmas, Valentine’s and summer images of my candle\", \"Seasonal campaign for my perfume\", \"seasonal campaign\", \"holiday campaign\", \"seasonal images\", \"campaign for every season\". Runs the Imagera \"Seasonal campaign\" template (four pictures, about a minute)."
---

# Seasonal campaign

Your product set for four moments of the year — each written in its own box so you can change it. The product stays exactly as photographed; no words are added.

## When to use

A brand wants one product shown across seasons or events of the year.

## How to run it

- Ask for a product photo; the four moments are editable.
- No words are added: for an offer or headline on each, offer the Static ad pack (/static-ad-pack).

## Inputs

- `product` (image) — a photo of the product
- `moment_1` (text, optional) — the first season or event
- `moment_2` (text, optional) — the second season or event
- `moment_3` (text, optional) — the third season or event
- `moment_4` (text, optional) — the fourth season or event

## Steps

1. Moment 1
2. Moment 2
3. Moment 3
4. Moment 4

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "seasonal-campaign"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/seasonal-campaign` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
