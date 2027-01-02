---
name: imagera-talking-video
description: "Turn one front-facing portrait photo and a short script into a lip-synced talking-head video with natural voice and captions. Use when: \"Make a talking-head video from my portrait reading this 25-word intro\", \"Turn this spokesperson photo into a captioned talking video\", \"talking video\", \"talking photo\", \"make my photo talk\", \"make the photo talk\". Runs the Imagera \"Talking video\" template (a voice, a lip-synced clip of up to 14.8 seconds and a captioned copy — a few minutes)."
---

# Talking video

Reads your script in a natural voice, syncs the photo’s lips to it and burns in word-by-word captions; set Captions to no to skip them. Lip Sync takes 5 to 14.8 seconds of speech, about 14 to 36 words; a free length check stops a script outside that range before anything is bought.

## When to use

Turn one front-facing portrait photo and a short script into a lip-synced talking-head video with natural voice and captions.

## How to run it

- Ask for a clear front-facing photo of the speaker and their exact words (14 to 36 words).
- Verify the script fits the lip-sync duration window before generating so nothing is wasted.
- Only animate portraits the user owns or has permission to use.

## Inputs

- `photo` (image) — a clear, front-facing photo of the person who speaks
- `script` (text) — what they say, 14 to 36 words
- `captions` (text, optional) — whether to burn in captions: yes or no

## Steps

1. Voice
2. Lip Sync
3. Captions

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "talking-video"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/talking-video` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
