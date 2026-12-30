---
name: imagera-pgc-presenter
description: "Produce polished studio-lit presenter explainers, product reviews or spokesperson videos with matching B-roll. Use when: \"Create a studio spokesperson explainer for our smart desk lamp\", \"Build a polished PGC presenter shoot for our new supplement bottle\", \"pgc video\", \"studio presenter\", \"spokesperson video\", \"presenter explainer\". Runs the Imagera \"Studio presenter video frames\" template (three matched studio production frames, about a minute)."
---

# Studio presenter video frames

Builds three matched production frames for a studio-lit presenter explainer — main talking-to-camera frame, product demonstration cutaway, and wide studio closing shot ready for voiceover and lip sync.

## When to use

Produce polished studio-lit presenter explainers, product reviews or spokesperson videos with matching B-roll.

## How to run it

- Ask for a product photo, the presenter look, and the short talking points or script.
- Generate the three matched 16:9 studio frames first, keeping lighting, wardrobe and product identical.
- If the user wants finished speech, follow up with voice generation and lip sync on the Presenter A-roll frame, then join with animated B-roll.
- For a casual handheld phone style instead of a studio set, offer Talking product review (/ugc-talking-review).

## Inputs

- `product` (image) — a photo of your product
- `presenter` (text, optional) — who presents and the look of the studio
- `topic` (text) — what the presenter is explaining or demonstrating

## Steps

1. Presenter A-roll
2. Product demo cutaway
3. Wide studio outro

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "pgc-presenter"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/pgc-presenter` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
