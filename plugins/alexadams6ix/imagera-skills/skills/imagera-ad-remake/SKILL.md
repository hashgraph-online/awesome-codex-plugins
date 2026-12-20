---
name: imagera-ad-remake
description: "Remake a winning ad concept for a new product, creator, setting or audience. Use when: \"Remake this winning skincare ad for my vitamin C serum\", \"Adapt a vertical ad concept for my new coffee brand\", \"remake this ad\", \"ad remake\", \"recreate this ad\", \"adapt ad\". Runs the Imagera \"Ad remake\" template (three vertical ad remake frames, about a minute)."
---

# Ad remake

Turns one product photo and an ad angle into three fresh remake frames — an eye-catching opening hook, a creator-in-use scene and a clean closing offer frame ready to animate or run as feed ads.

## When to use

Remake a winning ad concept for a new product, creator, setting or audience.

## How to run it

- Ask for a clear product photo and what should change from the original ad (new product, setting, creator, or hook angle).
- Keep every claim truthful to what the user supplied — never invent discounts, ratings or before/after promises.
- Deliver the three keyframe beats first so the user can approve the look before animating any beat into video.
- For generating five different opening hooks on one ad, also offer Hook variants (/hook-variants).

## Inputs

- `product` (image) — a clear photo of your product
- `angle` (text) — the ad concept, target audience and new setting
- `headline` (text, optional) — a short closing headline for the final frame

## Steps

1. Opening hook frame
2. Creator in-use scene
3. Closing offer frame

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "ad-remake"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/ad-remake` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
