---
name: twilight-luxury
description: "Give exterior and view shots a luxury finish: day-to-dusk twilight conversion, sky replacement, glowing windows, moving clouds and water, a slow drone-feel rise, and a day-to-night time-lapse, with before/after and an 'AI-enhanced' label. Use for twilight photos, blue hour, replacing a grey sky, cinemagraph clouds or a drone-style exterior; interior staging is virtual-staging."
---

# Twilight and luxury exteriors

The building stays exactly as photographed; only the sky, the light and what moves naturally (clouds, water, trees) change. Each look is made as a still first, approved beside the original, and only then animated.

**The user provides:** daytime exterior photos (front, rear garden, pool, terrace, view), the look they want, optional aerial photos.
**They get:** an enhanced still per photo beside its original, a 5 to 8 s cinematic clip per still, an optional day-to-night time-lapse, all labelled "AI-enhanced: sky and lighting".

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It wins over this page.
- **Real stays real.** The building, roof, windows, paint, landscaping, pool shape, driveway, fences, neighbouring buildings, power lines, poles and the street stay as photographed. Never remove a permanent off-site feature: it is a material fact for buyers. Only lights that exist are switched on.
- **Disclose.** "AI-enhanced: sky and lighting" is on by default (California AB 723 and most MLS rules). Keep the originals and give their URLs. The label comes off only when the user asks.
- **Stills before video.** Show each enhanced still beside its original and stop for approval.
- **Price before spending.** Before each batch, `estimate_generation` for the batch and give the total beside `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop.
- **No extra takes; lost is not failed.** One attempt per request; `check_job` before resending. Give tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | What to know |
|---|---|---|
| Recommended, stills | `image/gpt-image-2.5-sunburst` | Relighting while holding the architecture. `extras.quality: "high"`; keep the photo's shape |
| Fallback, stills | `image/seedream-5.5` | When Sunburst moves the building; `extras.resolution: "2K"` |
| Recommended, video | `video/seedance-2.5` | Locked-off cinemagraphs, slow rises, first and last frame time-lapses. 480p draft, then 1080p |
| On request | `video/seedance-2.5-flash`, `video/wan-3.0`, `video/wan-3.0-prime` | Wan tokens `Image 1` |

## 1. The look

1. Upload the photos; tag them `original`.
2. Choose the look from `references/looks.md` (blue-hour twilight is the default for a hero exterior; a clean blue sky for a dull daytime photo). One question if the user did not say.
3. Skip a photo whose sky is mostly hidden by trees or that is shot into the sun; say why.

## 2. The still and stop

`get_model_params({ model: "image/gpt-image-2.5-sunburst" })`, then `generate_image` with `image_url` the photo, the photo's shape as `aspect_ratio`, `extras.quality: "high"`, and the look's prompt from `references/looks.md`, which always ends:

```text
The building, roof, windows, paint, landscaping, pool, driveway, fences, neighbouring buildings, power lines and the street stay exactly as in Image 1, from the same camera position. Only light fittings that exist in Image 1 are lit. No people, no cars added, no text.
```

**Check:** walls, rooflines, window count and frames, trees and neighbours unchanged; window glow inside real windows only; reflections in glass and pool follow the new sky; no halo along the roofline. One retry with the failed rule first; then Seedream on the user's yes.

Show each still beside its original. **Stop until approved.**

## 3. Motion

| Shot | Inputs | Move sentence | Length |
|---|---|---|---|
| Cinemagraph | `image_url` the still | "The camera holds completely still. Clouds drift slowly from left to right, {the pool water ripples gently / the trees sway slightly}. The building and every light stay perfectly still" | 6 to 8 s |
| Slow push | `image_url` the still | "The camera pushes in slowly toward the front door at standing height while clouds drift slowly" | 5 to 6 s |
| Drone-feel rise | `image_url` the still | "The camera rises slowly and smoothly a few metres, like a stabilized drone, revealing a little more of the roof and garden while clouds drift" | 6 s |
| Day-to-night time-lapse | `image_url` the original, `last_frame_url` the twilight still | "A time-lapse from a locked camera, beginning exactly at the first frame and ending exactly at the last: the sun sets, the sky turns deep blue, the window and garden lights come on one by one. Nothing in the building moves" | 6 to 8 s |
| View cinemagraph (from a terrace) | `image_url` the still | "The camera holds still on the view; clouds and the sea move slowly, city lights twinkle softly" | 6 s |

Prompt: the move sentence, then "Keep the building, windows, roof, landscaping and surroundings exactly as in the frame. No people, no cars, no birds, no text; cars already in the frame stay parked. Silent clip: no music." A drone-feel rise is a few metres from where the photo was taken, never a flyover: a flyover invents the roof and the back garden. With a real aerial photo as the still, a slow arc of up to 20 degrees is fine.

Estimate the batch, then render: shots in the listing's video project (`update_video_project` with `patch_shots`, `inputs.start_frame` the still, `inputs.end_frame` for the time-lapse) and `render_video_shots({ id, what: "clips" })`, or single `generate_video` calls with `model: "video/seedance-2.5"`, `resolution: "480p"`, `extras.generate_audio: false`. Stop for the batch approval in Review.

## 4. Check and deliver

`extract_frames({ video_url, mode: "timeline" })` beside the still: the building does not wobble or breathe, window lights do not flicker, clouds move one way, no birds or planes appeared. Accepted drafts: estimate, then finals (`render_video_shots({ id, what: "finals" })`, or `extras.draft_job_id` on single calls).

Label each accepted clip: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/ai-enhanced.png", position: "top_left", width_percent: 12 }] })` (Hebrew: `ai-enhanced-he.png` at `top_right`). Deliver each still with its original, each clip, and the label used. Offer the before/after wipe from `motion-graphics` (both stills, exact pixels) for the listing's social posts. If a clip reads as drone footage, say that none was captured.

## When something goes wrong

| What happened | What to do |
|---|---|
| The roofline or trees changed | Retry once with that rule first; then Seedream |
| Windows glow where there are none | Retry with "light only inside the existing windows" first |
| The building breathes or warps in the clip | Locked-off cinemagraph instead of a move; shorter clip |
| The user asks to remove power lines or a neighbour's house | Explain it hides a material fact; do it only if they insist, and label it "Digitally altered" |
