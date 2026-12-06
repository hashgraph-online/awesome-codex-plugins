---
name: presenter-video
description: "Put an on-camera presenter in a property video: a stock agent, architect or designer Character, or the user's own digital twin, standing in the real rooms and speaking the script in their saved voice, intercut with tour shots. Use for a presenter, host, talking agent or 'someone walking viewers through the home'; narration with nobody on screen is voiceover."
---

# Presenter video

A saved Character (picture plus voice) presents the property. Their lines are spoken first in their voice, each presenter shot gets an approved keyframe of them in the real room, Seedance performs the shot from that frame with the line as a voice reference, and tour shots carry the rest of the script as voiceover in the same voice.

**The user provides:** a stock or own Character (or photos to make one), the script or the property facts, listing photos for the rooms the presenter stands in, language.
**They get:** a 30 to 90 second video, presenter shots intercut with tour shots, in 16:9 and 9:16, labelled "AI-generated presenter" (and "AI-enhanced" for the rooms).

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It wins over this page.
- **Real stays real.** Placing the presenter changes nothing in the room: walls, windows, views, fixtures and furniture stay as photographed.
- **Disclose.** "AI-generated presenter" is on by default, also for a digital twin of the agent, plus "AI-enhanced" for the rooms (California AB 723 and platform AI-content rules). The label comes off only when the user asks.
- **Consent.** A Character made from photos or a voice clone is only of the user, or of someone who gave explicit permission.
- **Stills before video.** Show each presenter keyframe and stop for approval.
- **Price before spending.** Before each batch, `estimate_generation` for the batch and give the total beside `get_credits_balance`.
- **One approval per batch.** Renders follow the account's Review or Auto setting. In Review, say how many approvals wait and the total, then stop.
- **No extra takes; lost is not failed.** One attempt per clip; `check_job` before resending. Give tools finished URLs, never job ids.
- **Keep the model** the user names; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | What to know |
|---|---|---|
| Presenter shots | `video/seedance-2.5` | The line goes in as a voice reference; 480p draft, then 1080p with `extras.draft_job_id`. Check its spoken languages in `get_model_params` |
| Lower cost | `video/seedance-2.5-flash` | Same inputs, 720p at most, no drafts |
| Keyframes | `image/gpt-image-2.5-sunburst` | The presenter placed into the real room; `image/seedream-5.5` as fallback |
| Voice | The Character's own engine | `speech/elevenlabs-v4` for English and most languages, `speech/deepdub-etts-4` for stock Hebrew voices. Leave `model` out to use the saved one |
| On request | `video/wan-3.0`, `video/wan-3.0-prime` | Audio references too; tokens `Image 1`, `Audio 1` |

## 1. Presenter and script

1. **The presenter.** `search_characters({ query: "<role>", language, gender, on_camera: true })` shows stock agents, architects and designers with their sheet and a voice demo; the user picks one. Their own: `characters` skill first. Confirm the Character has both a sheet and a voice.
2. **The script.** Write it, or keep the user's word for word. Split it into presenter lines (to camera, 6 to 15 s each, two to four in a video) and voiceover lines (over tour shots). Budget at most 2.5 spoken words per second plus half a second of air at each end. Describe the home, never the buyer (fair-housing rules). Numbers, prices and names as spoken words; Hebrew follows the `voiceover` skill's rules.
3. Show the script split into shots. **Stop until the user approves it.**

## 2. Plan the video

Use the listing's video project (`get_video_project`) or `create_video_project` with `character_ids: [id]`, and lay out the shots: the presenter opens, tour shots carry voiceover, the presenter returns in one or two rooms, the presenter or the end card closes. Each presenter shot:

```text
{ id: "p1", description: "Living: Maya welcomes us",
  prompt: "<below>", inputs: { character_ids: [id], audio: [{ type: "dialogue", text: "<the line>", character_id: id }] } }
```

Tour shots follow the listing-video template and camera moves.

## 3. Lines first

`render_video_shots({ id, what: "audio" })` voices every line in its Character's voice (or `generate_speech({ text, character_id })` per line). Check each: `transcribe` with its language code and compare with the script; the length is the last word's `endSeconds` in `wordTimings`. Set each presenter shot's `durationS` to the line plus about one second, rounded up (`update_video_project` with `patch_shots`). Play the first line to the user before any paid video.

## 4. Presenter keyframes and stop

Per presenter shot, `get_model_params({ model: "image/gpt-image-2.5-sunburst" })` once, then `generate_image`:

| Setting | Value |
|---|---|
| `image_url` | the room photo |
| `character_ids` | `[id]` |
| `aspect_ratio` | the delivery ratio (`16:9`; `9:16` for a vertical-first video) |

```text
Image 1 is a real photo of the {room}. Place {name}, the presenter from the Character's sheet, standing {by the window / at the island}, facing the camera, framed {waist up / medium shot}, relaxed and welcoming, dressed {wardrobe}. Same face, hair and build as the sheet. The room stays exactly as photographed: the same walls, windows and view, furniture, fixtures and light. The presenter is lit by the room's own light, with a natural shadow. No other people, no text.
```

Check: one person, the sheet's likeness, believable scale (eye line about 1.6 m), the room unchanged. Show all keyframes together. **Stop until approved**, then set each shot's `inputs.start_frame` to its keyframe.

## 5. Clips

Presenter shot prompt (the server adds the line as `@Audio1`):

```text
Medium shot at eye level, opening on the approved frame: {name} speaks to camera with small natural gestures, warm and confident. Use @Audio1 for the exact words, voice, pauses and timing; do not translate, rephrase or add speech. The camera pushes in slowly over the shot. The room stays exactly as in the frame. In the last second {name} smiles and nobody speaks. No music, no captions.
```

If the language is not documented for the model's native speech (Hebrew may not be), say before paying that lips can drift from the words, and keep presenter lines short. `estimate_generation`, then `render_video_shots({ id, what: "clips" })` as 480p drafts; stop for the batch approval.

## 6. Check, finals, assemble

- `transcribe` each presenter clip: the words match the line, nothing added. Look at frames (`extract_frames` timeline): one face, the same person, the room unchanged.
- Words and timing right but the voice drifted: mute the clip (`clip_muted: true` on that shot) so the finished line on the timeline is heard.
- Words wrong: report it and offer, on the user's word, one redo of that shot or turning the line into voiceover over a tour shot.
- Accepted: estimate, `render_video_shots({ id, what: "finals" })`.
- Voiceover lines go on the timeline under the tour shots (`voiceover` skill). Captions are recommended (`captions`).
- `assemble_video({ id })` cuts the chosen takes in order and lays the timeline audio; `check_job` gives the cut. Then the two versions, each labelled after its crop. The cut takes the first clip's shape: for the 16:9 master, `scale_video({ video_url, width: 1920, height: 1080, mode: "crop" })` unless it is already 16:9; for the 9:16 version, shots made at 9:16 in the project assemble natively, otherwise the same call at 1080 × 1920. Check nothing the shot was about falls outside a crop (that shot gets a native 9:16 render in `social-reel`). Label each version: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/ai-presenter.png", position: "top_left", width_percent: 12 }] })` ("AI-generated presenter"; Hebrew videos use `ai-presenter-he.png` at `top_right`). Then deliver the cuts, the script, and what was checked.

## When something goes wrong

| What happened | What to do |
|---|---|
| The presenter's face drifts | Fix the keyframe, not the prompt; add the sheet's clean face portrait as a reference |
| The presenter appears twice or a stranger appears | Retry that keyframe once with "exactly one person" first |
| A line is heard twice | Mute the clip or the timeline line, whichever the user keeps |
| The Character has no voice | Give it one in `characters` before any line |
