---
name: virtual-staging
description: "Virtually stage empty or vacant rooms from real listing photos: furnished stills in a chosen style, before/after comparisons and short staged video clips, labelled 'Virtually staged'. Use for virtual staging, furnishing an empty apartment, decluttering, or a before/after staging reveal; a full tour of already-furnished photos is listing-video."
---

# Virtual staging

Each empty room photo gets furniture, never new architecture. The first staged room sets the style and is approved before the rest; approved stills then become the keyframes for staged video clips and a before/after comparison.

**The user provides:** photos of empty (or cluttered) rooms, the style or the buyer they want to attract, which rooms to stage, optional room sizes.
**They get:** one staged still per room beside its original, a before/after clip, optional staged video clips for the tour, all labelled "Virtually staged", with the originals kept.

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It wins over this page.
- **Real stays real.** Never change structure, walls, wall colour, windows, doors, floors, ceilings, built-in fixtures, light fittings, radiators, sockets, the view out of a window or the street. Staging adds movable things only.
- **Disclose.** Every staged still and clip carries "Virtually staged", on by default (California AB 723 and most MLS rules). Keep the originals and give their URLs. The label comes off only when the user asks.
- **Stills before video.** Show each staged still beside its original and stop for approval.
- **Price before spending.** Before each batch, `estimate_generation` for the batch and give the total beside `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop.
- **No extra takes.** One attempt per requested still or clip; a redo needs the user's word.
- **Lost is not failed.** After a timeout, `check_job` before sending anything again. Give tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | What to know |
|---|---|---|
| Recommended, stills | `image/gpt-image-2.5-sunburst` | Closest control of a photo edit. `extras.quality: "high"`. Keep the photo's own shape |
| Fallback, stills | `image/seedream-5.5` | When Sunburst moves architecture or refuses, and to hold one style across many rooms (up to 10 references). `extras.resolution: "2K"`. No 4:5 |
| Quick looks | `image/gpt-image-2.5-flare` | Only when the user wants fast style options |
| Video | `video/seedance-2.5` | 480p draft, then the approved take at 1080p with `extras.draft_job_id`. `video/seedance-2.5-flash` for lower cost |
| On request | `video/wan-3.0`, `video/wan-3.0-prime`, `image/gpt-image-2` | Wan tokens are `Image 1`, Seedance `@Image1` |

## 1. Brief

1. Get the photos in (`import_media`, `get_upload_url` + `confirm_upload`, or `upload_asset`) and tag each `original`.
2. One bundled question for what is missing: which rooms, the style (`references/staging-styles.md`), and the buyer the listing aims at. Describe the property, never the buyer's family status, religion or other protected traits (fair-housing rules).
3. Estimate each room's size from the photo (door height is about 2.1 m) or use the user's numbers. Furniture is sized to that.

## 2. Stage the first room and stop

The hero room first, usually the living room. `get_model_params({ model: "image/gpt-image-2.5-sunburst" })`, then `generate_image`:

| Setting | Value |
|---|---|
| `model` | `image/gpt-image-2.5-sunburst` |
| `image_url` | the empty room photo |
| `aspect_ratio` | the photo's shape, from the model's supported set |
| `extras` | `{ "quality": "high" }` |

```text
Image 1 is a real photo of an empty {room}, about {w} by {d} metres. Virtually stage it in {style} style: {furniture list from the style}. Keep the room exactly as photographed: the same walls and wall colour, windows and the view through them, doors, floor, ceiling, light fittings, sockets, radiators and built-ins, from the same camera position and lens. Add only movable furniture, rugs, lamps, art, plants and soft furnishings, sized to the room, leaving doors, windows and walkways clear. Photographic, natural daylight from the windows, realistic contact shadows. No people, no text, no logos, no brand names.
```

**Check before showing:** count windows, doors, sockets and light fittings against the original; the floor, walls and view are unchanged; furniture scale is believable (a sofa about 2.2 m, a queen bed 1.6 m wide); nothing blocks a door or window. A failed check is fixed once with the failed rule as the first sentence of the prompt; a second failure goes to Seedream 5.5 only with the user's yes.

Show the staged still beside the original and **stop until the user approves the style.**

## 3. The other rooms

Every further room uses the same call plus the approved room as a style reference: `extras.image_urls: ["<approved staged room>"]`, and the prompt adds "Image 2 is the approved staged {room} of the same home: use the same style, palette, wood tones and fabrics." Estimate the batch, send the rooms together, then show all pairs and **stop for approval.** Redo only the rooms the user names.

Clutter removal is "virtual decluttering", still labelled. Paint, flooring or kitchen changes are a renovation concept, only on explicit request, labelled "Virtual renovation concept: not the current condition".

## 4. Before/after

| Option | How | When |
|---|---|---|
| Wipe (default) | `generate_motion_graphics` with both stills as `reference_assets`, a vertical wipe line crossing slowly from left to right over 4 to 6 s, small "Before" and "Virtually staged" tags, `media_budget_credits: 0` | Exact pixels of both images; the honest default |
| Furnishing reveal | `generate_video` on `video/seedance-2.5`, `image_url` the empty photo, `last_frame_url` the staged still, 6 to 8 s: "Begin exactly at the empty room and end exactly at the staged room. The camera holds still. The furniture appears piece by piece, settling into place. The room itself never changes. Silent." | On request; the middle frames are invented |

## 5. Staged video clips

For a staged tour, the approved stills are the start frames. Add shots to the listing's video project (`update_video_project` with `patch_shots`, `inputs.start_frame` the staged still) or create one, using the listing-video prompt template with "Keep the furniture exactly as in the frame" added. Gentle moves only: slow dolly in, lateral slide past the sofa, push-in to the bed. Estimate, `render_video_shots({ id, what: "clips" })` as 480p drafts, check each clip against its still (furniture does not melt, slide or multiply), then `what: "finals"` once accepted.

## 6. Deliver

When there is a tour: `assemble_video({ id })` cuts the chosen takes in order and lays the timeline audio; `check_job` gives the cut. Then the two versions, each labelled after its crop. The cut takes the first clip's shape: for the 16:9 master, `scale_video({ video_url, width: 1920, height: 1080, mode: "crop" })` unless it is already 16:9; for the 9:16 version, shots made at 9:16 in the project assemble natively, otherwise the same call at 1080 × 1920. Check nothing the shot was about falls outside a crop (that shot gets a native 9:16 render in `social-reel`). Label each version: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/virtually-staged.png", position: "top_left", width_percent: 12 }] })` ("Virtually staged"; Hebrew videos use `virtually-staged-he.png` at `top_right`). Give every staged still with its original's URL, the before/after, and the clips. For stills used in a listing, remind the user once that the listing should say "Virtually staged" next to the photo and link the unaltered original.

## When something goes wrong

| What happened | What to do |
|---|---|
| A window, door or wall colour changed | Retry once with that rule first; then offer Seedream 5.5 |
| Furniture is the wrong scale | Give the room size and one or two pieces with sizes; retry that room once |
| Styles drift between rooms | Add the approved hero room as Image 2 on every room |
| A clip moves or morphs furniture | Shorter clip, smaller move, for that shot only |
| The user asks to hide the staging | Explain the disclosure rule; keep the label unless they insist, and say the decision is theirs |
