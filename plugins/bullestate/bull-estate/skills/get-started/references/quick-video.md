# The quick first video

A 15-second narrated video from 3 to 5 of the user's photos or renders, or from a home made up for them. `get-started` uses it when the user has a few images and no format, has nothing yet, or has not bought credits and the chosen skill's full film needs them. It takes a few minutes.

## Defaults

| | Default |
|---|---|
| Length and shape | 15 seconds, 16:9 (9:16 when they say reel, TikTok or Instagram) |
| Video | `video/seedance-2.5`, one generation with 3 to 5 shots cut inside it, silent (`generate_audio: false`) |
| Narration | `speech/gemini-3.8-flash-tts`, its default voice, any language, `extras.style` "warm, calm". About 25 words in English, 20 in Hebrew: nothing in the first second, done by 14 s |
| Music | `music/elevenlabs-music-v2.5`, 15 s, instrumental, a calm bed, ducked under the voice |
| Label | Real photos: `ai-enhanced.png`. Renders, a plan or a made-up home: `artists-impression.png`. Hebrew: the `-he` versions |

## The images

**Their photos or renders.** Get them in (`import_media` opens the upload card; local files and links as in `bull-estate`). Pick the 3 to 5 strongest in walking order: an exterior or the hero room first, the best view or exterior last. Skip blurry, dark or duplicate photos and ones with people or licence plates; say which. Photos that look like different homes: ask which home this is before anything else. Ask the address or name and one or two highlights only if the narration needs them; otherwise narrate what the images show.

**Nothing (a made-up home).** At most one question: what kind of property and where ("a modern villa near the sea", "a city apartment"). With no answer, pick one. Read `get_model_params({ model: "image/seedream-5.5" })` and make four stills at 1.5K in the video's shape, one call each: the exterior at golden hour, the living room, the kitchen, the best view or the main bedroom. Same architecture, materials and light in every prompt, so they read as one home. Show them with `show_media`, one item each, about 4 credits a still. A made-up home is never presented as a real listing.

## One message, one yes

Show, in one message: the shots in order (which image, and the move), the narration script, the voice and music in a line, the label, and the price: `estimate_generation` for the clip plus about 5 credits of narration and 8 of music, beside `get_credits_balance`. For a made-up home, the four stills come first: their price goes in this message, and the yes makes the stills; the video's yes is "go" after the user sees them. **Stop until the user says go.**

## Make it

1. `create_video_project` with `name`, `property` (whatever is known: `address`, `property_type`, `highlights`, `language`), `target_duration_s: 15`, `defaults: { model: "video/seedance-2.5", aspect_ratio: "16:9", clip_muted: true }` and one shot: `{ id: "s1", description: "First video", durationS: 15, prompt, inputs: { image_refs: [<URLs in shot order>], start_frame: null } }`.
2. Send these together:
   - `generate_video({ model: "video/seedance-2.5", prompt, image_urls, duration: "15", aspect_ratio: "16:9", extras: { generate_audio: false }, film_shot: { film_id, shot_id: "s1" } })`
   - `generate_music({ model: "music/elevenlabs-music-v2.5", prompt, music_length_ms: 15000, force_instrumental: true, film_track: { film_id, kind: "music", label: "Music", start: 0, volume: 0.6, fade_out: 2, duck: true } })`
3. The narration waits for the clip (next section). The music finishes in seconds; the clip takes a few minutes. In Review, say one card waits for Generate and stop until it is pressed. In Auto, say the clip takes a few minutes and keep the turn: `check_job({ job_ids })` waits up to 15 seconds a call. If the turn ends first, say what is running and finish when the user is back.

Sequence prompt (one block per shot, 3 to 5 seconds each, a different move per shot). Every move stays inside the image: a push-in, a slight drift or a small arc. A slide, pan or rise past the edge makes the model invent what lies beyond it.

```text
@Image1, @Image2 and @Image3 are {real photos of a home | renders of one project}: every wall, window, door, floor, fixture and view stays exactly as shown in each.
[0s-5s] Opening on @Image1: {framing}, slow push-in at eye level.
[5s-10s] Cut to @Image2: {framing}, slight drift right, staying inside the frame.
[10s-15s] Cut to @Image3: {framing}, slow push-in toward the view.
Vertical lines stay vertical. No people, no text, no new rooms or openings. Silent clip.
```

## Finish

When the clip is done: `extract_frames({ video_url, mode: "timeline" })` and compare each shot with its image (a changed window, wall or view, a room that grew, bent verticals, a person or text). A shot that drifted is named in the delivery; a redo needs the user's word. Then the narration: the approved lines in the order the shots actually play (the model sometimes reorders or retimes them), `generate_speech({ model: "speech/gemini-3.8-flash-tts", text, extras: { style }, film_track: { film_id, label: "Narration", start: 1 } })`; when `check_job` has it, `assemble_video({ id })`, `check_job` for the cut, and the label: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/<label>", position: "top_left", width_percent: 12 }] })` (`top_right` for Hebrew).

Deliver the video URL, the original images' URLs, what is AI-made, and the credits left. A made-up home: say it is a concept, not a real home, and keep its label.

## When something goes wrong

| What happened | What to do |
|---|---|
| A tool says the clip needs a purchase | Relay its message and link and ask; never switch model or length silently |
| Not enough credits for the stills or narration | Nothing started. Relay the message; make the video without that part only on the user's word |
| The shots play in another order or length | The narration follows what is on screen; a redo of the clip needs the user's word |
| The narration runs past 14 s | Cut a line and record it again (about 4 credits); never speed up the voice |
| The clip plays as one long move instead of cutting | Fewer shots, at least 4 s each, every block starting "Cut to"; a redo needs the user's word |
| Two photos merge into one invented room | Those photos don't share a place: keep one, or cut them apart in the full `listing-video` |
| A response is lost | `get_video_project` or `check_job`; send nothing again until known |
