---
name: imagera-video-resize
description: "Adapt an existing video clip or hero frame into 9:16 vertical, 4:5 feed, 1:1 square or 16:9 widescreen. Use when: \"Resize my 16:9 product video for TikTok 9:16 and Instagram 4:5\", \"Adapt this landscape hero shot into vertical, square and widescreen\", \"video resize\", \"resize video\", \"reframe video\", \"convert to 9:16\". Runs the Imagera \"Multi-ratio video & frame resize\" template (four reframed aspect-ratio outputs, about a minute)."
---

# Multi-ratio video & frame resize

Reframes your hero visual across every social aspect ratio — 9:16 vertical, 3:4 portrait feed, 1:1 square and 16:9 widescreen — naturally extending the scene instead of awkwardly cropping your subject.

## When to use

Adapt an existing video clip or hero frame into 9:16 vertical, 4:5 feed, 1:1 square or 16:9 widescreen.

## How to run it

- If the user gives a video URL in an MCP client, call `reframe_video` (or `edit_video` with `operation: "reshape"`) directly for the requested aspect ratios.
- If the user gives an image or wants generative scene extension without black bars, generate the reframed outputs across the target aspect ratios while keeping the main subject intact.
- Verify the subject is never cut off at the edges before handing back the results.

## Inputs

- `source` (image) — the image or keyframe to adapt across aspect ratios
- `focus` (text, optional) — what subject must stay centered and untouched

## Steps

1. 9:16 Vertical (Reels / TikTok / Shorts)
2. 3:4 Portrait feed
3. 1:1 Square
4. 16:9 Widescreen (YouTube / Web)

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "video-resize"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/video-resize` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
