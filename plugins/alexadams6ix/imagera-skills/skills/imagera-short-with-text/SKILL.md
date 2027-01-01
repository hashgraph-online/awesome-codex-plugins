---
name: imagera-short-with-text
description: "Someone wants a vertical short for Reels, TikTok or Shorts: a planned eight-second clip with their line as a voiceover and word-by-word captions. Use when: \"Make a viral short with captions about three coffee myths\", \"A vertical short with kinetic text for my new sneaker\", \"Turn this line into a captioned YouTube short\", \"short with text\", \"short with captions\", \"short with kinetic text\", \"kinetic captions\". Runs the Imagera \"AI Director Short with Text\" template (one 4K director sheet, one eight-second vertical clip, a voiceover, a mix and captions — a few minutes)."
---

# AI Director Short with Text

Plans a 9:16 short on a director sheet, shoots an eight-second clip from it, lays your line on as a voiceover and burns word-by-word captions in the middle of the frame.

## When to use

Someone wants a vertical short for Reels, TikTok or Shorts: a planned eight-second clip with their line as a voiceover and word-by-word captions.

## How to run it

- Ask what the short is about and for the exact line the voiceover says, about 20 words; a photo of the person or product is optional and the hook style defaults to Bold Hook.
- The voice reads the line exactly as typed and the captions follow it word by word, so offer a tighter version of a long line rather than trimming it silently.
- The director sheet comes first and the clip is shot from it; both are delivered. Check the hook lands in the first second and the captions match the spoken words.
- Never invent prices, claims or results the person did not give. For a product ad with a camera move and no planning sheet, offer the Product ad video skill (/product-ad-video); to animate one photo as it is, the Photo to reel skill (/photo-to-reel).

## Inputs

- `topic` (text) — what the short is about
- `photo` (image, optional) — a photo of the person or product in it
- `hook_style` (one of: Bold Hook, Storytelling, Fast Facts, Product Demo, optional) — the hook style
- `script` (text) — the line the voiceover says, about 20 words (it is read aloud exactly and captioned word by word)

## Steps

1. Director plan
2. Director sheet
3. Clip prompt
4. Vertical clip
5. Voiceover
6. Mix
7. Kinetic captions

## Run it through Imagera

Connect the Imagera MCP server (https://mcp.imagera.ai/mcp, sign in with your Imagera account), then:

1. `run_skill` with `skill_id: "short-with-text"` and the inputs above, `confirm: false` — this returns the price in credits and starts nothing.
2. Show the price. Only after the person agrees, call `run_skill` again with `confirm: true`.
3. Poll `check_skill_run` with the returned `run_id` until it finishes; hand over the result URLs.
4. Pictures of a saved Character, Object, Location, Outfit, Digital product, Property or Style ID: `list_identities` returns each ID's sheet URL to pass as a reference image.

In Imagera itself, type `/short-with-text` in Imagera Studio Chat, or open it from https://imagera.ai/skills.
