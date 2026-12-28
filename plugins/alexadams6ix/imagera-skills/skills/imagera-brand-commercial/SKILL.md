---
name: imagera-brand-commercial
description: "Plan and produce a cinematic 15–30 second brand commercial or launch film from a brief and optional product photo. Use when: \"Plan a 30-second brand commercial for our electric bicycle launch\", \"Create a cinematic TVC storyboard for a luxury watch brand\", \"brand commercial\", \"tvc\", \"tv commercial\", \"launch commercial\". Runs the Imagera \"Brand commercial (TVC)\" template (four cinematic 16:9 commercial frames, about a minute)."
---

# Brand commercial (TVC)

Turns a brand brief and optional product photo into four cinematic widescreen commercial hero frames — opening atmosphere, human story beat, hero product reveal and closing end-card — ready to animate into a finished commercial.

## When to use

Plan and produce a cinematic 15–30 second brand commercial or launch film from a brief and optional product photo.

## How to run it

- Ask for the brand/product, core commercial message, visual mood, and an optional product photo.
- Generate the four widescreen commercial beats first so the client approves casting, lighting and composition before spending video credits.
- Once approved, animate each beat into short clips, generate a fitting music bed, and join them into the final commercial cut.

## Inputs

- `brief` (text) — your brand, product and the story or feeling of the commercial
- `mood` (text, optional) — the cinematic mood, lighting and location
- `product` (image, optional) — a photo of your product (optional)

## Steps

1. Beat 1 — Opening world
2. Beat 2 — Human moment
3. Beat 3 — Hero reveal
4. Beat 4 — End-card frame

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "brand-commercial"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/brand-commercial` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
