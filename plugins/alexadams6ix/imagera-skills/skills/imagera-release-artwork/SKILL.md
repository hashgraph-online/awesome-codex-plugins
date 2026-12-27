---
name: imagera-release-artwork
description: "A musician wants cover art, a poster and merch for a release. Use when: \"Cover art for my new single\", \"Album cover and a tee for my band\", \"album cover\", \"single cover\", \"release artwork\", \"album art\". Runs the Imagera \"Release artwork\" template (three pictures, about a minute)."
---

# Release artwork

Square cover art from your photo with the artist name and title spelled exactly, then a tour-style poster and a printed tee built from it.

## When to use

A musician wants cover art, a poster and merch for a release.

## How to run it

- Ask for an artist photo, the artist name and the release title, exactly.
- Set only those words: no dates, venues or label names unless they add them.
- Only the artist themself or someone who agreed.

## Inputs

- `artist` (image) — a photo of the artist
- `artist_name` (text) — the artist name, exactly
- `title` (text) — the release title, exactly

## Steps

1. Cover art
2. Poster
3. Tee

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "release-artwork"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/release-artwork` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
