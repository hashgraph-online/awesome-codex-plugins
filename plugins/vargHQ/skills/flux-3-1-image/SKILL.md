---
name: flux-3-1-image
description: >-
  Guide to Black Forest Labs' FLUX 3.1 Image on varg (flux_3_1_image and flux_3_1_image_fast):
  Quality vs Fast, 1K/2K/4K and how to ask for them, edits that leave every other pixel untouched
  (measured), up to 10 reference images for one consistent person, product or pet, layouts placed
  with bounding boxes, readable text, measured prices and times next to Nano Banana 2.1 and GPT
  Image 2.6, the exact varg MCP and REST calls, and the prompts that spread on X in launch week,
  each credited to its author. Use when someone asks for FLUX 3.1, flux 3.1 image, BFL's newest
  model, a fast or cheap image model, an edit that must not change the rest of the photo, several
  reference images in one picture, a poster laid out box by box, or how to prompt, size or price
  FLUX 3.1. Not for FLUX 3 video (flux_3) or for animating the result (varg-ai).
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-flux-3-1-image
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). One image costs 2-3 credits at 1K, 4-6 at 2K and 11-28 at 4K on
  varg (measured 2026-12-06).
allowed-tools: Bash(curl:*) Bash(jq:*) Read Write Edit
---

# FLUX 3.1 Image on varg

Black Forest Labs released FLUX 3.1 Image on 2026-12-03: "The fastest frontier image model in the
world… generate and edit images in 3 seconds", with multi-reference consistency and "precise,
pixel-perfect edits" ([@bfl_ai](https://x.com/bfl_ai/status/2128552176729694556)). Artificial
Analysis ranked it #7 in text to image and #8 in image editing on launch day, the highest models
outside OpenAI and Microsoft AI, at $30 per 1,000 images in Quality mode and $15 in Fast
([@ArtificialAnlys](https://x.com/ArtificialAnlys/status/2128584872960888950)). On varg it is
`flux_3_1_image` (Quality) and `flux_3_1_image_fast` (Fast), live since 2026-12-05.

What people did with it in launch week, with the prompts: [references/recipes.md](references/recipes.md).

## 1. Quality or Fast

| | `flux_3_1_image` (Quality) | `flux_3_1_image_fast` (Fast) |
|---|---|---|
| Price at 1K / 2K / 4K | 3 / 6 / 28 credits | 2 / 4 / 11 credits (fal bills 1.5¢ at 1K, charged as 2) |
| Text to image, end to end on varg | 6.8 s | 5.6-7.7 s |
| One edit, end to end on varg | 9.6-12.6 s | 9.8 s |
| BFL says it is for | "Typography, fine detail, multi-reference consistency, and 4K outputs" | "High-volume generation and editing, interactive previews" |

Prices are what fal bills, passed through with no markup (measured with `x-fal-billable-units`,
2026-12-05). Times were measured on varg's production API, from the request to the file in the
library, 2026-12-05/06. BFL's "3 seconds" is the time on their side: queueing and copying the file
add 4-9 seconds. More references take longer: 12.7-19.9 s with three.

On one three-ink poster prompt both modes spelled both text lines right and kept the palette. Draft
in Fast, then make the final in Quality when the picture has small text, a face that must match a
reference, or goes to 4K.

## 2. Sizes: aspect ratio at the top, resolution in provider_options

```json
{"model": "flux_3_1_image", "prompt": "…", "aspect_ratio": "16:9",
 "provider_options": {"fal": {"resolution": "2k"}}}
```

| `aspect_ratio` | 1K size we got | 2K |
|---|---|---|
| `1:1` | 1024×1024 | |
| `16:9` | 1360×768 | 2736×1536 |
| `9:16` | 768×1360 | |
| `3:4` | 880×1184 | |
| `4:5` (via `provider_options.fal.aspect_ratio`) | 912×1152 | |

- **Ask for 2K or 4K inside `provider_options.fal.resolution`** (`1k`, `2k`, `4k`). A top-level
  `resolution` field is dropped by the image tool today: on 2026-12-06 a call with
  `"resolution": "1080p"` came back 1360×768 and was charged 3 credits, while `estimate_cost`
  priced the same input at 6. Price the size you want with `estimate_cost` and check the pixels.
- The top-level `aspect_ratio` takes `16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `21:9` and `auto`. fal also
  takes `2:1`, `3:2`, `7:5`, `5:4`, `4:5`, `5:7`, `2:3` and `1:2`: put those in
  `provider_options.fal.aspect_ratio`.
- The price depends only on the resolution. The aspect ratio and the number of reference images do
  not change it (fal's model page).

## 3. Edits that leave the rest of the picture alone

Send the picture in `files` and write the change as an instruction that names what changes and
what stays. Without any mask, FLUX 3.1 kept everything outside the edited object bit for bit:

| The same edit on the same 1360×768 room ("Change only the sofa: make it deep emerald-green velvet. Keep the room, the window, the trees, the table, the vase, the light and the camera exactly the same.") | Pixels changed at all | Changed visibly (by more than 12 of 255) | Where |
|---|---|---|---|
| FLUX 3.1 Image, 3 credits | 18.4% | 9.6% | only inside the sofa's box |
| GPT Image 2.6, 7 credits | 99.4% | 23.7% | the whole frame |
| Nano Banana 2.1, 5 credits | 98.4% | 32.7% | the whole frame |

Measured on varg 2026-12-06 by comparing each result with the input pixel by pixel. Two more FLUX
edits: adding a sleeping cat to the sofa changed 3.1% of the pixels, all inside the cat's box;
rewriting a chalkboard sign changed 8.4%, all around the sign. BFL's docs say the same: "Local edits
… automatically preserve untouched areas without clipping overhangs or cast shadows"
([BFL docs](https://docs.bfl.ml/flux_3_1/flux31_image_edit.md)).

So you can chain edits on one picture without the drift other models add each round: the sofa,
then the cat, then the next change, each from the previous result. A change of light or season
("make it evening") rewrites every pixel, as it should; do it last.

How to word an edit (BFL's single-reference guide and our runs):

1. Name the object and the one change: "Change only the sofa: …".
2. List what must stay: the room, the window, the light, **the camera**.
3. Colours as names plus hex codes; new text in quotes.
4. One change per call. Chain calls for several changes.

## 4. Up to 10 references: one person, one product, one pet in every scene

Pass the references in `files`, in order, and call them "image 1", "image 2"… in the prompt. Say
what each one supplies and what must match:

```json
{"model": "flux_3_1_image", "aspect_ratio": "16:9",
 "prompt": "The young man from image 1 (same face, copper curls, freckles and mustard knit sweater) wears the white sneakers with the orange stripe from image 2 and walks the border collie puppy from image 3 on a leash along a sunny city sidewalk, full body, candid street photo, 35mm.",
 "files": [{"url": "<person.jpg>"}, {"url": "<sneaker.jpg>"}, {"url": "<puppy.jpg>"}]}
```

That call kept the face, the sweater, the stripe on the sneaker and the puppy's markings for 3
credits in 12.7 s. GPT Image 2.6 kept them too for 9 credits; Nano Banana 2.1 was stopped by
varg's moderation (below). Up to 10 images, 20 MB each; extra references do not cost more.

- Clean references work best: one subject per image, plain background, the face or the product
  large in the frame.
- Repeat the identifying details in words ("copper curls, freckles", "orange stripe"): the words
  tell the model which part of each image matters.
- Put the scene image first when you want the result to keep its framing.

## 5. Layouts box by box

`provider_options.fal.bounding_boxes` places each element in a box (0-1 of the width and height)
and ties it to a word in the prompt written in angle brackets. Up to 32 boxes:

```json
{"model": "flux_3_1_image",
 "prompt": "Minimalist exhibition poster on warm textured bone paper. Large bold deep-charcoal grotesque headline reading \"MONOLITH\" <title_1> spans the top, a sculpted fluted terracotta arch <arch_1> stands in the center, a date block reading \"DEC 03 - FEB 18\" <dates_1> at lower left and a venue credit reading \"BASEL PAVILION\" <venue_1> at lower right.",
 "provider_options": {"fal": {"aspect_ratio": "4:5", "bounding_boxes": [
   {"label": "title_1", "box": {"x_min": 0.08, "y_min": 0.06, "x_max": 0.92, "y_max": 0.22}, "description": "Bold charcoal sans-serif headline reading \"MONOLITH\"."},
   {"label": "arch_1", "box": {"x_min": 0.2, "y_min": 0.26, "x_max": 0.8, "y_max": 0.78}, "description": "Fluted matte terracotta architectural arch."},
   {"label": "dates_1", "box": {"x_min": 0.08, "y_min": 0.84, "x_max": 0.44, "y_max": 0.93}, "description": "Clean sans-serif text reading \"DEC 03 - FEB 18\"."},
   {"label": "venue_1", "box": {"x_min": 0.56, "y_min": 0.84, "x_max": 0.92, "y_max": 0.93}, "description": "Clean sans-serif text reading \"BASEL PAVILION\", right-aligned."}]}}}
```

All four elements landed inside their boxes with the text spelled right (3 credits, 912×1152,
2026-12-06; the prompt is BFL's own example). Use the fal shape above: `label`, `box` with
`x_min/y_min/x_max/y_max`, `description`. BFL's own API shape (`id`, `bbox: [y_min, x_min, y_max,
x_max]`, `desc`) is rejected with a 422. On the edit route a box can also move or remove an object:
`source_box` with `source_image_index` for where it is, `target_box` for where it goes.

Give every line of text its own box and quote the words in its description. Send the same aspect
ratio the boxes were drawn for.

## 6. What is not on varg

FLUX 3.1 runs on varg through fal, which does not expose BFL's painted masks, web grounding,
exact `width`/`height` or `match_first_image`. For a strict pixel lock, the instruction edit in
section 3 already keeps the untouched areas; for an exact size, generate at the nearest ratio and
crop.

## 7. Calls

MCP (`https://mcp.varg.ai/mcp`, OAuth): `generate_image` with `model: "flux_3_1_image"` and
`reference_image` for one input picture; `call_tool` with `tool: "image"` for several references,
2K/4K or bounding boxes:

```json
{"tool": "image", "input": {"model": "flux_3_1_image", "prompt": "…", "aspect_ratio": "16:9",
  "files": [{"url": "https://…/room.jpg"}]}}
```

REST:

```bash
curl -s -X POST https://api.varg.ai/v2/tools/image/call \
  -H "Authorization: Bearer $VARG_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"flux_3_1_image_fast","prompt":"…","aspect_ratio":"1:1"}'
# 202 with a job id → GET https://api.varg.ai/v2/jobs/<id> until status is completed
```

With no `files` the job goes to the text-to-image route; with `files` to the edit route. Price
any call first with `POST /v2/estimate` (or `estimate_cost` on the MCP). New accounts start with
free credits (`check_balance` shows them), and a FLUX 3.1 image costs 2-3 of them.

## 8. When it goes wrong

| What happens | Fix |
|---|---|
| A harmless prompt with several references is refused as "nudity or sexual content" | varg's own moderation over-flags some multi-reference scenes ("sits on a park bench… puppy asleep at his feet", "leaps over a puddle" on 2026-12-05). Reword the action and resend; nothing is charged |
| 2K or 4K came back at 1K | `resolution` must go in `provider_options.fal`, see section 2 |
| A 422 about `bounding_boxes` | Use the fal shape (`label`, `box`, `description`) |
| The face drifts from the reference | Quality mode, a closer and cleaner reference, the identifying details written out |
| A global change ("evening", "winter") changed everything | Expected: relighting rewrites every pixel. Make local edits first, the global one last |

## Sources

- Black Forest Labs launch post, 2026-12-03: https://x.com/bfl_ai/status/2128552176729694556
- BFL docs, FLUX 3.1 Image: https://docs.bfl.ml/flux_3_1/flux31_image_overview.md, edit and
  control: https://docs.bfl.ml/flux_3_1/flux31_image_edit.md, bounding boxes:
  https://docs.bfl.ml/flux_3_1/flux31_image_bounding_boxes.md
- Artificial Analysis rankings, 2026-12-03: https://x.com/ArtificialAnlys/status/2128584872960888950
- fal model pages (prices): https://fal.ai/models/blackforestlabs/flux-3.1/text-to-image
- varg model spec: https://varg.ai/models/flux_3_1_image.md
- Our measurements: varg production jobs, 2026-12-05/06 (sizes, prices, times, pixel comparison).
