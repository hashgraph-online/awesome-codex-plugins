---
name: imagera-youtube-thumbnail
description: "Create high-CTR YouTube thumbnails and video covers with controlled A/B variants and optional face/identity preservation. Use when: \"Make three YouTube thumbnails for my video testing budget vs pro studio mics\", \"Create a bold thumbnail featuring my photo for a Tokyo travel vlog\", \"youtube thumbnail\", \"video thumbnail\", \"make a thumbnail\", \"shorts cover\". Runs the Imagera \"YouTube thumbnail pack\" template (three 16:9 YouTube thumbnail variants, about a minute)."
---

# YouTube thumbnail pack

Designs three distinct 16:9 YouTube thumbnail variants built for mobile readability — clear visual curiosity gap, expressive framing, optional face preservation, and a clean bottom-right timestamp safe zone.

## When to use

Create high-CTR YouTube thumbnails and video covers with controlled A/B variants and optional face/identity preservation.

## How to run it

- Ask for the video title/topic, optional 1–4 word overlay text, and an optional face or subject photo.
- Keep the concept truthful to the video, avoid cluttered backgrounds, and keep the bottom-right corner clear of key details (YouTube places the duration pill there).
- Generate three distinct visual concepts so the creator can pick or A/B test the strongest click-through option.

## Inputs

- `title` (text) — the video title or core curiosity hook
- `words` (text, optional) — optional 1–4 punchy words on the thumbnail (leave blank for clean visual)
- `face` (image, optional) — optional face, subject or product photo to feature

## Steps

1. Variant A — Bold close-up hook
2. Variant B — Before/after contrast
3. Variant C — Clean editorial intrigue

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "youtube-thumbnail"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/youtube-thumbnail` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
