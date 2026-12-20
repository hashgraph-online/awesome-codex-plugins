---
name: imagera-poster-languages
description: "Someone has a poster and wants the same design with its words in other languages. Use when: \"Make my event poster in Spanish and French\", \"Same poster, German text\", \"translate my poster\", \"poster in other languages\", \"poster in spanish\", \"poster in french\". Runs the Imagera \"Poster in other languages\" template (two posters, about a minute)."
---

# Poster in other languages

Your poster’s design kept, its words replaced with the versions you type for two more languages, spelled exactly. We never translate for you: you supply each version.

## When to use

Someone has a poster and wants the same design with its words in other languages.

## How to run it

- Ask for the poster and the full text in each language. Never translate it yourself: if they have no translation, say so and suggest a translator check it.
- Check every version letter by letter, accents included; re-run any with a slip.

## Inputs

- `poster` (image) — the poster
- `version_1` (text) — all the poster’s words in the first language, exactly as they should read
- `version_2` (text) — all the poster’s words in the second language, exactly as they should read

## Steps

1. Version 1
2. Version 2

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "poster-languages"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/poster-languages` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
