---
name: imagera-ugc-style
description: "Create phone-native creator UGC stills and a handheld vertical clip that look filmed by a real customer. Use when: \"Make UGC phone-style content for my skincare jar in a bright kitchen\", \"Create organic customer-style stills and a vertical clip for my tumbler\", \"ugc\", \"user generated\", \"authentic\", \"looks real\". Runs the Imagera \"UGC-style content\" template (two images and a clip, a couple of minutes)."
---

# UGC-style content

Deliberately imperfect: phone-camera framing, ordinary rooms, natural light. Polish is what makes an ad get scrolled past, so this removes it on purpose.

## When to use

Create phone-native creator UGC stills and a handheld vertical clip that look filmed by a real customer.

## How to run it

- Ask for a product photo, what the product is, and the everyday person and room setting.
- Keep the lighting and framing casual and unpolished so it feels organic rather than studio-shot.
- Keep the product identical to the uploaded photo and never invent ratings, claims or reviews.

## Inputs

- `product` (text) — what the product is
- `photo` (image) — a photo of it
- `scene` (text) — the kind of person and place you want it shown in

## Steps

1. Phone-camera style stills ×2
2. Handheld clip

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "ugc-style"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/ugc-style` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
