---
name: imagera-photo-to-anime
description: "Someone wants their photo redrawn in anime, manga and chibi styles. Use when: \"Make me an anime character\", \"Turn this photo into manga\", \"photo to anime\", \"anime version of me\", \"turn me into anime\", \"manga version\". Runs the Imagera \"Photo to anime\" template (three pictures, about a minute)."
---

# Photo to anime

You or your photo as an anime film still, a black-and-white manga panel and a chibi sticker, each recognisably the same person.

## When to use

Someone wants their photo redrawn in anime, manga and chibi styles.

## How to run it

- Ask for a clear photo.
- Only the person asking or someone who agreed; never a real public figure.

## Inputs

- `photo` (image) — a clear photo of the person

## Steps

1. Anime still
2. Manga panel
3. Chibi

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "photo-to-anime"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/photo-to-anime` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
