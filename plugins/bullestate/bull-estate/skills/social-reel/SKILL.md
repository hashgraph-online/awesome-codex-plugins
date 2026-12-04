---
name: social-reel
description: "Make a vertical 9:16 property reel of 15 to 30 seconds for Instagram Reels, TikTok or YouTube Shorts: hook in the first second, quick 2 to 3 second shots, on-screen text, captions, price and call to action. Use for a reel, short, TikTok, vertical or story video of a listing; a full horizontal tour is listing-video."
---

# Social reel

A reel is built for the scroll: the best thing first, quick cuts, text that works with the sound off, and the call to action before the viewer leaves. It reuses existing tour clips where it can and renders native vertical shots where cropping would lose the room.

**The user provides:** listing photos or an existing tour (video project or clips), the hook or the property's best feature, price and call to action, optional voiceover or a music track they own.
**They get:** one 9:16 reel at 1080x1920, 15 to 30 s, with hook text, captions or on-screen text, a music bed, price and CTA, and the disclosure label.

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It wins over this page.
- **Real stays real.** Never change structure, windows, views or fixed fixtures. A vertical frame may extend ceiling or floor only, and that frame is labelled.
- **Disclose.** "AI-enhanced" (or "Virtually staged") stays on screen, small, outside the app's button areas, on by default. The label comes off only when the user asks.
- **Stills before video.** Show any generated vertical frame and stop for approval.
- **Price before spending.** Before each batch, `estimate_generation` for the batch and give the total beside `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop.
- **No extra takes; lost is not failed.** One attempt per clip; `check_job` before resending. Give tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | What to know |
|---|---|---|
| Recommended | `video/seedance-2.5` | Native `9:16`. 480p draft, then 1080p with `extras.draft_job_id` |
| Lower cost | `video/seedance-2.5-flash` | 720p at most, no drafts; often enough for social |
| Cheapest | `video/seedance-2.0-mini` | 4 to 15 s, 480p or 720p |
| On request | `video/wan-3.0`, `video/wan-3.0-prime` | Native `9:16`; tokens `Image 1` |
| Vertical frames | `image/gpt-image-2.5-sunburst` | Only to extend a landscape photo's ceiling and floor |

## 1. The hook and the beats

Pick the hook from what the property does best, and confirm it in one question with the CTA:

| Hook | Opening shot | Hook text (under 8 words) |
|---|---|---|
| The view | Locked-off or push-in toward the window | "Wake up to this every day" |
| The wow room | Push-in to the kitchen island or the tub | "This kitchen though" |
| Price surprise | Hero exterior | "{Price} in {neighbourhood}?" |
| Before/after | The staging wipe from `virtual-staging` | "Same room. Watch." |
| Just listed | Front door approach | "Just listed: {beds} bed in {area}" |

| Time (30 s) | Beat |
|---|---|
| 0 to 2 s | Hook shot and hook text; motion from the first frame, no fade-in |
| 2 to 20 s | 5 to 7 shots of 2 to 3 s: the best rooms, each with one short label (room name or one fact) |
| 20 to 25 s | Price and the key facts on screen |
| 25 to 30 s | CTA end card: agent, "DM for a tour", "Link in bio" |

A 15 s reel keeps the hook, three rooms and the CTA.

## 2. Get the shots

For each beat, the cheapest source that keeps the room readable:

1. **An existing clip** (`get_video_project`, `search_assets`) whose subject sits in the centre: crop it with `scale_video({ video_url, width: 1080, height: 1920, mode: "crop" })`, then `trim_video({ video_url, start_time, end_time })` to its best 2 to 3 s. Check the crop keeps the feature.
2. **A portrait photo:** a native vertical clip. `generate_video({ model, image_url: photo, aspect_ratio: "9:16", duration: 4, resolution: "480p" })` with the listing-video shot template and a vertical move (tilt up, pedestal rise, slow push-in).
3. **A landscape photo whose feature is off-centre:** a vertical frame first. `generate_image` on Sunburst, `image_url` the photo, `aspect_ratio: "9:16"`: "Image 1 is a real photo of the {room}. Reframe it vertically around the {feature}: keep everything in Image 1 exactly as it is and only continue the ceiling above and the floor below. Add nothing else, no furniture, no openings." Show the frames and **stop for approval**; they are labelled "AI-enhanced". Then render as in 2.

Group new renders into one `create_video_project` (or the listing's project with `defaults.aspect_ratio: "9:16"`) so one estimate and one approval cover them. 4 s clips, trimmed to 2 to 3 s in the cut. Show the shot list with the estimate; **stop until approved**; then `render_video_shots({ id, what: "clips" })`, check drafts against the photos, `what: "finals"` once accepted.

## 3. Sound and text

- Most reels play muted: every beat needs readable text. Hook text, room labels, price and CTA come from `motion-graphics` as one overlay over the cut, in the brand's colours.
- Voiceover: an upbeat script at about 2.7 words per second (`voiceover`), then captions with a bold word-by-word look (`captions`, preset `bold_pop` or `one_word`).
- Music: a reel needs it more than a tour. Generate a punchy bed at the reel's length with the `music` skill (it starts on the beat and ends on a button) and put it on the timeline with `duck: true` under any voice; a track the user owns goes on the same way. Trending platform audio is added by the user in the app, not here.
- **Safe zones:** keep text out of the top tenth and the bottom fifth of the frame, where the app's buttons, captions and handle sit, and off the right edge's icons.

## 4. Assemble, check, deliver

`assemble_video({ id })` (or join prepared clips with `merge_media({ operation: "merge_videos", video_urls })`), then the label: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/ai-enhanced.png", position: "top_left", width_percent: 30 }] })` (top-left clears the platform UI at the bottom; `virtually-staged.png` when staged, `-he.png` for Hebrew). Check with `extract_frames` timeline and timestamps at 0.5 s, each cut and the end card: the hook is readable at once, no text in the safe-zone margins, nothing important cropped, total length as planned. `transcribe` any voiceover.

Deliver the reel URL, the caption copy for the post (hook, three facts, CTA, the "AI-enhanced" or "Virtually staged" note, hashtags only if asked), and say the first frame works as the cover.

## When something goes wrong

| What happened | What to do |
|---|---|
| The crop cuts off the feature | Render that shot natively vertical (path 2 or 3) |
| The reel runs long | Cut whole beats; never speed up clips |
| Text collides with the app's buttons | Move it inward; redo only the overlay |
| The hook shot starts slowly | Trim the first second off it |
