---
name: listing-video
description: "Turn real listing photos of a home into a cinematic property tour video, a 16:9 master plus a 9:16 cut, with slow dolly, push-in, reveal and parallax moves that keep every room exactly as photographed. Use for a listing video, house tour, property tour or 'animate my listing photos'; staging empty rooms is virtual-staging, a floor plan (with or without photos) is continuous-tour; a first video, or 'make me a video' from fewer than 6 photos, is get-started."
---

# Listing video from real photos

The user's photos are the keyframes. Each photo becomes one short clip with one gentle camera move that stays inside what the photo shows; the clips are cut in walking order, narrated if wanted, labelled, and exported as a 16:9 master and a 9:16 cut.

**The user provides:** 6 to 25 listing photos (exterior, rooms, view), optional floor plan, property facts (address, beds, baths, size, price, highlights), optional brand kit and narration wishes. Fewer than 6 photos, or a first video with no format named: follow `get-started`, which makes a 15-second video from what they have.
**They get:** a 30 to 60 second 16:9 tour and its 9:16 version, both labelled, with the original photos' URLs; optional voiceover, captions and overlays from the other skills.

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It returns settings, limits, reference tokens and the directing guide, and it wins over this page.
- **Real stays real.** Never change structure, walls, windows, doors, floors, ceilings, built-in fixtures, the view out of a window or the street. Only what the user asked for changes.
- **Disclose.** Generated or enhanced media carries an "AI-enhanced" label (staged rooms: "Virtually staged"), on by default (California AB 723 and most MLS rules). Keep the original photos and give their URLs with the delivery. The label comes off only when the user asks.
- **Stills before video.** Show each generated keyframe and stop for approval.
- **Price before spending.** Before each batch, `estimate_generation` for the whole batch and give the total beside `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop.
- **No extra takes.** One attempt per requested clip; a redo needs the user's word.
- **Lost is not failed.** After a timeout, `check_job` before sending anything again. Give tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | What to know |
|---|---|---|
| Recommended | `video/seedance-2.5` | Best fidelity to the photo. 4 to 30 s. Draft at `480p`, then the same take at 1080p with `extras.draft_job_id`. Reference tokens `@Image1` |
| Lower cost | `video/seedance-2.5-flash` | Same prompts, 720p at most, no drafts |
| Cheapest | `video/seedance-2.0-mini` | 4 to 15 s, 480p or 720p; for a timing test |
| Alternative | `video/wan-3.0` (`video/wan-3.0-prime` faster, dearer) | On request or when Seedance refuses a shot. 2 to 30 s. Tokens are `Image 1`, with a space |

## 1. Gather the photos

1. Get the photos in (`import_media`, or `get_upload_url` then `confirm_upload`, or `upload_asset` for links). Ask for the facts in one message, only those the narration or titles need; without them, narrate what the photos show. Reuse the room tags from the upload card; otherwise name each room only from what the photo shows. Several photos of one room are angles of the same space: keep them together.
2. Skip photos that are blurry, dark, duplicates or show people, personal items or licence plates; say which and why.

## 2. Plan the shots

Walking order: arrival exterior, entry, living, kitchen, dining, bedrooms (main first), bathrooms, outdoor space or view, closing exterior or hero. One photo per shot, one move per shot, 4 to 6 seconds each. Pick each move from `references/camera-moves.md` by the room and what the photo shows, and alternate direction between neighbouring shots (a slide left, then a push-in, then a slide right).

**Never chain photos into one continuous move.** A clip made from one photo knows the room from one angle; a camera that turns a corner, goes through a door or circles the room invents walls and windows. Plain cuts between rooms. A true walkthrough needs a floor plan and more angles: `references/guided-tour.md`.

| Delivery | Default |
|---|---|
| Standard tour | 9 to 12 shots, 45 to 60 s, 16:9 master plus a 9:16 cut |
| Short tour | 6 or 7 shots, 30 s |
| Clip shape | `aspect_ratio: "auto"`: each clip keeps its photo's shape, so nothing is stretched or invented. The assembled cut takes the first clip's shape; step 6 crops it to 16:9 and 9:16 |
| Sound | Silent clips; narration and music go on the timeline later |

## 3. Save the plan and stop

Read `get_model_params({ model: "video/seedance-2.5" })`, then one `create_video_project` call:

```text
create_video_project({
  name: "<address> listing tour",
  property: { address, property_type, bedrooms, bathrooms, area: "120 m²", price, highlights, language,
              agent: { name, phone, brokerage, logo_url, colors } },
  target_duration_s: 45,
  defaults: { model: "video/seedance-2.5", aspect_ratio: "auto", resolution: "480p", clip_muted: true },
  shots: [{ id: "s1", description: "Exterior: front facade", durationS: 5,
            prompt: "<from the template below>", inputs: { start_frame: "<photo URL>" } }, ...]
})
```

Shot prompt template (fill the room and the move's sentence from the reference):

```text
Animate only what is visible in this photo of the {room}. {Move sentence}, slow and steady, at eye level, for {n} seconds. Keep every wall, window, door, floor, ceiling and fixture exactly as photographed, and the view through the windows unchanged. Vertical lines stay vertical. No new rooms, openings, furniture or decorations. No people. The light stays as photographed. Silent clip: no music, no speech, no sound effects.
```

Show the video project (it opens a view; `get_video_project` after edits) with the shot list: room, photo, move, length. Give `estimate_generation` for the draft batch and the balance, and in the same line what the 1080p finals of those shots will cost, so the draft is approved knowing both. **Stop until the user approves the shot list.**

## 4. Drafts, check, finals

1. `render_video_shots({ id, what: "clips" })`: every shot as a 480p draft. In Review one approval covers the batch: say the count and total, then stop.
2. Check each draft: `extract_frames({ video_url, mode: "timeline" })` and compare it with its photo. Report a shot when a wall, window, door, fixture or view changed, a room grew, verticals bent, a person or text appeared, or the move is not the one planned. Propose one focused fix (a smaller move, a shorter clip, Wan for that shot); redo with `render_video_shots({ id, what: "clips", shot_ids, redo: true })` only on the user's word.
3. When the user accepts the drafts: `estimate_generation` for the finals, then `render_video_shots({ id, what: "finals" })` makes the same takes at 1080p. Flash and Mini have no drafts: their clips are final.

## 5. Narration, captions, overlays

Offer once, in one message: a voiceover (`voiceover`), an on-camera presenter (`presenter-video`), a music bed (`music`), captions (`captions`), and branded titles, price and agent card (`motion-graphics`). Narration is written to the shot order and lengths. Music comes after the narration is placed, at the project's length, with `duck: true` so it dips under the voice; a track the user owns can go on the timeline the same way.

## 6. Assemble and deliver

`assemble_video({ id })` cuts the chosen takes in order and lays the timeline audio; `check_job` gives the cut. Then the two versions, each labelled after its crop. The cut takes the first clip's shape: for the 16:9 master, `scale_video({ video_url, width: 1920, height: 1080, mode: "crop" })` unless it is already 16:9; for the 9:16 version, shots made at 9:16 in the project assemble natively, otherwise the same call at 1080 × 1920. Check nothing the shot was about falls outside a crop (that shot gets a native 9:16 render in `social-reel`). Label each version: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/ai-enhanced.png", position: "top_left", width_percent: 12 }] })` ("AI-enhanced"; `virtually-staged` when any shot is staged; Hebrew videos use `ai-enhanced-he.png` at `top_right`). Captions go on last, over the labelled cut (`captions`).

Check every cut: timeline frames show every shot in order, nothing cropped out of the 9:16 cut that the shot was about (a shot whose feature falls outside the vertical crop gets a native 9:16 render in `social-reel`), the label shows, the length is right, and narration is intact (`transcribe`).

Deliver both URLs, the original photos' URLs, which shots were redone and any weaker shot. A tour made from photos is a visualization: if it looks like gimbal or drone footage, say no such footage was captured.

## When something goes wrong

| What happened | What to do |
|---|---|
| A clip invents space or moves a window | Report the shot; offer a smaller move or a shorter clip for that shot only |
| The camera barely moves | Name the move and its direction more plainly; never add a second move |
| The photo is too dark or tilted | Ask for a better photo; an edit to fix it is "AI-enhanced" and needs the user's yes |
| Not enough credits | Nothing started. Relay the message; run the same step again afterwards |
| A response is lost | `get_video_project` or `check_job`; send nothing again until known |
