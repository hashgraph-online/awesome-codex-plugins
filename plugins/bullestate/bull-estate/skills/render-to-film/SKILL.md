---
name: render-to-film
description: "Turn architectural visualizations and CGI renders of a development into a cinematic launch film: aerial and facade moves, lobby and amenity sequences, unit interiors, views, narration and a developer end card, labelled as an artist's impression. Use for pre-construction, off-plan or new-development marketing videos from renders; real photos are listing-video, a floor plan is continuous-tour; a first video, or 'make me a video' from fewer than 6 renders, is get-started."
---

# Renders to a launch film

The renders are the approved design. Each one becomes a shot with a bigger, more cinematic move than a real listing allows, the shots follow a launch story, and the film ends on the developer's card. Everything is labelled as an artist's impression.

**The user provides:** exterior, aerial, amenity and interior renders, project facts (name, developer, location, completion, unit mix, amenities, starting price, sales contact), brand assets, narration language. Fewer than 6 renders, or a first video with no format named: follow `get-started`, which makes a 15-second video from what they have.
**They get:** a 60 second 16:9 launch film, a 30 second cutdown and a 9:16 reel, with narration, titles and end card, labelled "Artist's impression".

## House rules

- **The user's language.** Every reply, question, approval request and progress update is in the language the user writes in. Prompts to models may stay in English.
- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It wins over this page.
- **The design stays true.** Keep the massing, floor count, facade grid, balcony lines, materials, landscaping and surroundings exactly as rendered. No extra floors, towers, beaches or views. Sales claims (dates, amenities, prices) come only from the user.
- **Disclose.** "Artist's impression. Computer-generated images; the final design may differ." is on by default, on screen and in the end card. The label comes off only when the user asks.
- **Stills before video.** Show every generated or edited frame and stop for approval.
- **Price before spending.** Before each batch, `estimate_generation` for the batch and give the total beside `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop.
- **No extra takes.** One attempt per requested clip; a redo needs the user's word.
- **Lost is not failed.** After a timeout, `check_job` before sending anything again. Give tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | What to know |
|---|---|---|
| Recommended, video | `video/seedance-2.5` | Big moves from one render, first and last frame, up to 30 s. 480p draft, then 1080p with `extras.draft_job_id`; `4k` when the completed draft offers it |
| Lower cost | `video/seedance-2.5-flash` | Same prompts, 720p at most, no drafts |
| Alternative | `video/wan-3.0`, `video/wan-3.0-prime` | On request or when Seedance refuses. Tokens `Image 1` |
| Frames | `image/gpt-image-2.5-sunburst` | Dusk versions, lifestyle people, ratio extensions of a render |
| Frames, consistency | `image/seedream-5.5` | Several new frames that must share one look |

## 1. The brief

1. Upload the renders and assets; tag them `property:<slug>` and `original`.
2. Sort the renders: aerial and context, exterior hero (day, dusk, night), entrance and lobby, amenities (pool, gym, rooftop, gardens), unit interiors, views from units, material details, masterplan.
3. One bundled question for what is missing: audience (buyers, investors), language, length, the facts above, and whether lifestyle people may appear.

## 2. The story

| Beat | Time (60 s) | Shots | Typical move |
|---|---|---|---|
| Arrival | 0 to 8 s | Aerial or dusk hero | Slow drone orbit of 20 to 30 degrees, or a rise toward the crown |
| The building | 8 to 18 s | Facade, entrance, landscaping | Crane up the facade; slow approach to the entrance |
| Shared life | 18 to 30 s | Lobby, pool, gym, rooftop | Dolly through the lobby; slide along the pool edge |
| Home | 30 to 46 s | Living, kitchen, bedroom, bath | Push-in, lateral parallax, pedestal rise |
| The view | 46 to 52 s | View from a unit, terrace | Slow push toward the window, the view revealed |
| Close | 52 to 60 s | Night hero, then the end card | Locked-off or a slow pull-back |

A 30 second cutdown keeps arrival, two amenities, two interiors and the close. Each shot is 4 to 8 s, one move per shot.

**Moves.** Renders allow more than a photo: an orbit, a crane, a fly-in. Keep arcs under about 30 degrees and travel short, because the model invents what the render does not show. For a longer move between two renders of the same space from close camera positions, set the second as `last_frame_url`. A day-to-night shot: `image_url` the day render, `last_frame_url` the night render, "A time-lapse from late afternoon to blue hour from a locked camera: the sky darkens, the lights come on floor by floor, nothing in the building moves."

## 3. Frames that do not exist yet

Only when the story needs them and the user agrees:

- **Dusk or night hero** from a day render: `generate_image` on Sunburst, `image_url` the render: "The same building from the same camera at blue hour: deep blue sky, warm light in about two thirds of the windows, facade and landscape lighting on. The architecture, materials, floor count and surroundings stay exactly as in Image 1. No people, no text."
- **Lifestyle people**: the render as `image_url`, "Add {two residents walking by the pool}, small in frame, natural poses, in the render's lighting. Change nothing else."
- **A render in the wrong shape**: crop at assembly; extend only sky or ground, never the building.

Show them all, **stop for approval.**

## 4. Plan, estimate, render

Read `get_model_params({ model: "video/seedance-2.5" })`. One `create_video_project` with `property` (the project facts, the sales contact and brand in `property.agent`), `target_duration_s: 60`, `defaults: { model: "video/seedance-2.5", aspect_ratio: "16:9", resolution: "480p", clip_muted: true }`, and one shot per beat with a short `description` and `inputs.start_frame` the render (plus `inputs.end_frame` where a shot ends on a set frame). Prompt per shot:

```text
Animate this architectural render. {Move}, smooth and slow like a stabilized drone or crane, for {n} seconds. The building's shape, floor count, facade pattern, balconies, materials, landscaping and surroundings stay exactly as rendered. {Water moves gently in the pool. Clouds drift slowly.} No new buildings, no text, no people unless already in the frame. {Cars and people already in the frame: "the silver car drives forward, nose first, toward the left; parked cars stay parked".} Silent clip.
```

Show the shot list in the project view with `estimate_generation` for the drafts and the balance. **Stop until approved.** Then `render_video_shots({ id, what: "clips" })`, stop for the batch approval in Review.

## 5. Check, finals, finish

Check each draft with `extract_frames({ video_url, mode: "timeline" })` beside its render: count floors and facade bays, watch balconies and railings for melting, look for a second tower, a changed skyline or flicker in glass. Report and propose a fix (shorter travel, smaller arc); redo only on the user's word. Accepted drafts: estimate, then `render_video_shots({ id, what: "finals" })`.

Then, in one offer: narration (`voiceover`, a calm premium narrator), titles, amenity callouts, a location card from the user's facts and the developer end card (`motion-graphics`), captions (`captions`). `assemble_video({ id })` cuts the chosen takes in order and lays the timeline audio; `check_job` gives the cut. Then add the disclosure label: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/artists-impression.png", position: "top_left", width_percent: 12 }] })` ("Artist's impression"; Hebrew videos use `artists-impression-he.png`). For the 9:16 version: shots made at 9:16 in the project assemble natively; otherwise `scale_video({ video_url, width: 1080, height: 1920, mode: "crop" })` and check nothing the shot was about falls outside the crop (that shot gets a native 9:16 render in `social-reel`). make the 30 second cutdown as a second assembly with the chosen shots.

Deliver the cuts, what was checked, any weaker shot, and which frames were generated.

## When something goes wrong

| What happened | What to do |
|---|---|
| The building grows a floor or the facade changes | Smaller move, shorter clip, that shot only |
| A car or person moves backwards | The shot ended on its render with that object frozen there: name each moving object with the direction it faces, park the rest, or open the shot on the render; check every draft before the final |
| An orbit shows an invented back side | Cut the arc to 15 degrees, or end on a second render as `last_frame_url` |
| The render has text or watermarks | Ask for a clean render; never ask the model to remove a watermark |
| Glass flickers | Ask for a slower move; Wan for that shot on the user's yes |
