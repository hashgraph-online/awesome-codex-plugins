---
name: nano-banana-3
description: >-
  Guide to Google's Nano Banana 3 image model on varg (nano_banana_3): change one thing in a photo
  and keep the rest (measured pixel by pixel), exact words on labels, posters and signs,
  transparent PNGs with a real alpha channel, up to 10 reference images, masks, web and image
  search, 1K to 8K, how to phrase an edit so nothing else moves, a table of failures with their
  fixes, when GPT Image 2.6, Seedream 5.5 or Muse Image 2 is the better pick, prices, and the exact
  varg MCP and REST calls. Use when someone asks for Nano Banana 3, a transparent PNG or sticker,
  an edit that must not touch the rest of the photo, a product photo on a new background, readable
  text in an AI image, an 8K image, or how to prompt, size or price Nano Banana 3. For the older
  nano_banana_2_1 the prompt rules carry over, without the alpha channel, masks and 8K.
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-nano-banana-3
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). One image costs about 5 credits at 1K, 7 at 2K, 15 at 4K and 41 at 8K
  (varg, 2026-12-30; 1 credit = $0.01).
allowed-tools: Bash(curl:*) Bash(jq:*) Bash(ffmpeg:*) Read Write Edit
---

# Nano Banana 3 on varg

Google released Nano Banana 3 on 2026-12-08. Its strength is precision: one change to a photo with the rest left alone, words spelled as
written, and PNGs with real transparency. It is fifth on Artificial Analysis for text to image and seventh for editing (read 2026-12-30). On varg it is `nano_banana_3`.

Our images, with prompts and measurements: [references/recipes.md](references/recipes.md).

## 1. Is it the right model?

| The job | Use | Why |
|---|---|---|
| One precise edit to an approved image | `nano_banana_3` | in our sofa edit nothing outside the sofa moved |
| A transparent PNG, sticker or cutout | `nano_banana_3` | a real alpha channel, from a prompt or a photo |
| Labels, posters, signs with exact words | `nano_banana_3` | every line we quoted came out as written in four images |
| One product in many scenes | `nano_banana_3` | each scene made from the same master photo |
| More than about 5 edits in a chain | `seedream_5_5` | passed 29 of 31 rounds in one test; Nano Banana 3 passed 7 |
| Glass, smoke or liquid that must stay see-through | `gpt_image_2_6` | here the glass comes out solid, see section 7 |
| A long brief where left and right matter | `gpt_image_2_6` | Nano Banana 3 swapped the arms in one test |
| Many cheap drafts | `muse_image_2` | $0.01 an image |
| A photo pushed into a strong art style | try `nano_banana_2_1` first | Google's own score for this is higher for the older model |

## 2. What you attach

| `files` | Mode | Remember |
|---|---|---|
| none | text to image | set `aspect_ratio` |
| 1 image | edit | name the one change and what stays |
| 2-10 images | combine | write "image 1", "image 2" in the order of `files`; no `@` tags |

Give every image one job and say what to ignore: "the bag from image 2", "the room from image 1, ignore its people".

For a recurring person, first make one 3×2 sheet (front, smile, three-quarter left and right, laughing, talking) and send that sheet as the reference for every scene.

## 3. Write the prompt

A new image:

```text
{What it is for}. {Subject with 3 to 5 visible details}, {pose or arrangement}, {place}. {Framing}, {lens}, {camera height}. Lit only by {light source and side}.
Text, exactly as written: "{line 1}" in {type style}, {position}; "{line 2}" in {type style}, {position}. No other text, logos or symbols.
```

An edit:

```text
In image 1, change only {one element, by position or color} to {new state}. Keep {list of visible things} exactly as they are. Change nothing else.
```

1. **End every edit with a keep list and "Change nothing else."** One change per call.
2. **Branch from the master.** Make each variant from the approved image in one or two edits; do not edit an edit of an edit. Faces and colors drift after about ten.
3. **A keep list is not a lock.** If the rest must be identical to the last pixel, send `mask_url` (a PNG of the same size: white may change, black stays), or
   paste the edited area back onto the original. Make the mask cover the whole old object plus its shadow and reflection.
4. **Quote every word that must appear,** with a position and a size, and add "no other text". A described line ("a two-line authenticity statement") came out as
   "HEATICITY CARD", and our magazine cover got two lines nobody asked for.
5. **2K or more for anything smaller than a headline.** Split long copy into short lines.
6. **Write counts as rows:** "twelve pastries in three rows of four". Then count them.
7. **Name the light and its side:** "lit only by the amber lamp; no ceiling lights".
8. **Look facts up first** and put them into the prompt, or turn on `enable_web_search` (facts) and `enable_image_search` (what a real place or thing looks like).

## 4. Transparent PNGs

Set it in the call, not in the words:

```json
"provider_options": { "fal": { "background": "transparent", "output_format": "png" } }
```

- In the prompt write "isolated subject, clean edges". **Never write "checkerboard" or "white background"**: the model paints it into the picture.
- `transparent` needs `png` or `webp`; with `jpeg` Google returns an error.
- An opaque PNG can still say RGBA, so check the alpha: `ffmpeg -i cut.png -vf "alphaextract,signalstats,metadata=print" -f null -`. YMIN near 0 and YMAX near 255 is a real cutout. Then look at it on black and on white.

## 5. Calls

MCP (varg, OAuth), `call_tool`:

```json
{ "tool": "image", "input": {
  "model": "nano_banana_3",
  "prompt": "Die-cut sticker of a red fox holding a steaming mug, thick even white border, generous margin on all sides, no cast shadow, no text",
  "aspect_ratio": "1:1",
  "provider_options": { "fal": { "resolution": "1K", "background": "transparent", "output_format": "png" } } } }
```

REST, an edit:

```bash
curl -s https://api.varg.ai/v2/tools/image/call -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"nano_banana_3","aspect_ratio":"16:9",
       "prompt":"Change only the sofa: make it deep banana-yellow velvet. Keep the room, the cushions, the window, the table, the light and the camera exactly the same.",
       "files":[{"url":"https://…/room.png"}],
       "provider_options":{"fal":{"resolution":"2K"}}}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id>?wait=30 until status is completed
```

- `prompt` up to 2,000 characters. `aspect_ratio` 16:9, 9:16, 1:1, 4:3, 3:4, 21:9 or `auto`.
- **The size goes in `provider_options.fal.resolution`** (`1K`, `2K`, `4K`, `8K`, capital K). A top-level `resolution` is ignored and you get 1K.
- `provider_options.fal` also takes `num_images` (1-4), `mask_url`, `enable_web_search`, `enable_image_search`, `seed`.
- Options belong to one provider. To be sure they apply, pin the route: `"model": "fal:google/nano-banana-3"` (text) or `"fal:google/nano-banana-3/edit"` (with images).

## 6. Price and time

| Size | Charged | Pixels at 16:9 |
|---|---|---|
| 1K | $0.05 | not measured |
| 2K | $0.07 | 2720×1530 |
| 4K | about $0.15 | not measured |
| 8K | $0.41 | 10880×6120 |

About 15 seconds an image. 4K and 8K are upscaled tiers: approve the picture at 2K first. An 8K run is a new generation, so to enlarge an
approved picture use an upscaler. An 8K PNG can reach 100 MB: set `"output_format": "jpeg"` (ours was 40 MB).

## 7. When it goes wrong

| You see | Do this |
|---|---|
| Grey and white squares instead of transparency | `background: "transparent"`, `png`, and take "checkerboard" out of the prompt |
| Glass in a cutout is solid | expected: we asked for semi-transparent glass and 0.2% of the pixels were; use `gpt_image_2_6`, or place the product in the scene with an edit instead of a cutout |
| Left and right are swapped | give sides of the frame: "the arm nearest the left edge" |
| The face or a color drifts | back to the master, one or two edits; long chains on `seedream_5_5` |
| Small text is gibberish | quote it, 2K or more, or "no other text" |
| A logo you did not ask for | mask the area and replace it with plain material |
| People look plastic | ask for pores and fine lines, and say how the light of the room falls on them |
| An object will not move | describe the whole layout from scratch, or mask the old and the new position |

## 8. Good to know

- Every output carries Google's SynthID watermark and C2PA metadata.
- Splitting an image into layers and layered SVG are Gemini API tasks that varg does not offer for this model.
- The comparisons with other models are one run per prompt, by companies that resell these models.

## Sources

Google: [image generation docs](https://ai.google.dev/gemini-api/docs/image-generation), [model card](https://deepmind.google/models/model-cards/nano-banana-3/),
[prompting guide](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana). Tests by others:
[Atlas Cloud](https://www.atlascloud.ai/blog/nano-banana-3-vs-seedream-5-5-vs-gpt-image-2-6-review), [Overchat](https://overchat.ai/ai-hub/nano-banana-3-vs-gpt-image-2-6),
[Runware](https://runware.ai/docs/models/google-gemini-nano-banana-3/guides/editing-images.md). Boards: [text to image](https://artificialanalysis.ai/image/leaderboard/text-to-image),
[editing](https://artificialanalysis.ai/image/leaderboard/editing). "Ours" is varg production, 2026-12-10. Live spec: <https://varg.ai/models/nano_banana_3.md>.
