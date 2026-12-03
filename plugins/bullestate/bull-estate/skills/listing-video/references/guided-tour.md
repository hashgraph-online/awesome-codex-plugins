# Guided walkthrough: one continuous tour

Use this only for real listing photos without a floor plan, when the user wants a continuous walk rather than cuts between rooms. If there is a floor plan, do not use this page: a continuous walk from a plan is `continuous-tour` (a hosted Blender model and camera route, Seedance guided by the Blender video). It costs more, needs generated in-between views, and every generated view is labelled. The cut-per-room tour in `SKILL.md` stays the default for photos.

## 1. Place every photo on the plan

Look at each photo and the plan. For each photo note the room, where the camera stood and which way it faced. Without a plan, list the rooms in walking order and ask the user to confirm it.

Tell the user which views the walk needs and the photos lack, usually: the entrance seen from the front door, each doorway between rooms seen from both sides, the far side of each main room, and the balcony itself rather than only its view. Ask for those photos first; generated views are the fallback.

## 2. Overview image

`get_model_params({ model: "image/gpt-image-2.5-sunburst" })`, then one `generate_image` call:

| Setting | Value |
|---|---|
| `model` | `image/gpt-image-2.5-sunburst` |
| `image_url` | the floor plan |
| `extras.image_urls` | the room photos, up to the model's limit |
| `aspect_ratio` | `16:9` |

```text
Image 1 is the floor plan of this home; Images 2 onward are real photos of its rooms. Make a clean top-down plan view of exactly this layout: the same walls, doors and windows as Image 1, each room labelled with its name, each floor coloured like its photo. Draw a numbered camera path through real door openings only, from the front door to the {last room}, with a small camera icon at each stop pointing the way that stop looks. No furniture that the photos do not show. No other text.
```

The user checks the layout and the path. **Stop until they approve it.**

## 3. Missing views

For each stop on the path with no real photo, one `generate_image` on Sunburst: `image_url` the nearest real photo of that room, `extras.image_urls` the other photos of the same room and the overview. Prompt: "Image 1 is a real photo of the {room}. Show the same room from {position}, looking {direction}: the same walls, floor, windows, doors and fixtures as the photos, nothing that they do not show. Eye level, natural daylight, no people, no text." Show all generated views together, say which are generated, and **stop until each is approved.**

## 4. The walk

`get_model_params({ model: "video/seedance-2.5" })`. One `generate_video` call, or a shot in the video project with these inputs:

| Setting | Value |
|---|---|
| `model` | `video/seedance-2.5` |
| `image_urls` | the overview first, then every real and approved view in walking order (up to 30) |
| `extras.omni_reference_task_type` | `"reference"` |
| `extras.generate_audio` | `false` |
| `duration` | up to 30 s; a longer tour is two shots split at a doorway, the second starting where the first ends |
| `aspect_ratio` | `16:9` |
| `resolution` | `480p` draft, then the approved take at 1080p with `extras.draft_job_id` |

```text
A smooth {n}-second eye-level walk through the home, following the numbered path in @Image1. Start just inside the front door in the hall (@Image2), looking in. Walk forward into the living room (@Image3, @Image4) and pause on the view. Turn left through the doorway into the kitchen (@Image5) ... End on the balcony looking out (@Image9). Every room must match its reference photos exactly: the same walls, windows, doors, floors and fixtures. Do not invent rooms, openings or furniture. No people. Steady natural daylight. Silent.
```

Cite every image in walking order; keep the tokens exactly. Estimate first and stop for the approval.

## 5. Check and label

Compare the draft with the plan and the photos: door positions, which rooms connect, windows, fixtures. Point out any invented space and offer a focused correction (a shorter stretch, a split at a doorway); no extra takes without the user's word. The delivery says "AI-enhanced walkthrough: some views generated" and keeps the label on screen, and the generated views are listed with the originals.
