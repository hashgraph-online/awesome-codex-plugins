---
name: property-film
description: "Turn whatever raw material the client has for one property (renders, real photos, phone or WhatsApp pictures, plans, brochures, a logo, a project page) into a short edited ad with a script: understand what is being sold, ask the user and research the property online, write a short coherent script, record the narration first, then make Seedance 2.5 sequences with bold camera moves cut to the narration, and close on the project's hero frame with its logo and phone. Use for a property or project film from mixed materials, a story-driven marketing film or ad, or 'make a film about this property' when the material is not only listing photos, not only renders and not a floor plan tour."
---

# Property film from raw material

The film starts from understanding, not from the files. First work out what the property is and what is being sold, then write a short script and record its narration, then shoot it as a few Seedance 2.5 sequences of 10 to 30 seconds, cut to the narration's words. Each sequence has several shots with cuts inside one generation, so the light, the look and the pacing stay continuous. The film ends on the project's most impressive frame in one very slow move, with the project logo and the phone number over it.

**The user provides:** any mix of renders, real photos, phone pictures, plans, brochures, the project and company logos, links or a project name; a few answers about the property.
**They get:** an approved property brief and script, then a 30 to 90 second 16:9 film (a 9:16 version on request) with narration and music or music only, captions, a closer, labelled.

**Not this skill:** only real listing photos and a room-by-room tour is `listing-video`; only renders and a classic launch film is `render-to-film`; a floor plan that should become a walkthrough is `continuous-tour`.

## House rules

- **The user's language.** Every reply, question, approval request and progress update is in the language the user writes in. Prompts to models may stay in English.
- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation. It wins over this page.
- **The client's material only.** The film is built only from what the user supplied: renders, photos, logos, documents, their own footage. An earlier ad of the agency, or a film the user likes, is a reference for style, structure, pacing and music feel, never a source of shots or audio. Music is always newly generated.
- **Real stays real, renders stay as designed.** Never change structure, facade, floor count, windows, views or fixed fixtures of what a photo or render shows. A shot shows only what its source image shows.
- **Facts come from the user.** Facts found online enter the script only after the user confirms them. Prices, dates, sizes, amenities and legal lines are never invented; a translation keeps every fact word for word.
- **Disclose.** Any render in the film: "Artist's impression" label (or the client's own wording, such as "For illustration purposes only"). Photos only: "AI-enhanced". On by default; off only when the user asks.
- **Script before pictures, stills before video.** Nothing is generated before the brief and script are approved, and no video before its frames are approved.
- **Price before spending, one approval per batch, no extra takes.** `estimate_generation` for each batch beside `get_credits_balance`; in Review say how many approvals wait and stop; a redo needs the user's word.
- **Lost is not failed.** After a timeout, `check_job` before sending anything again. Give tools finished URLs, never job ids.

## Models

| | Model | What to know |
|---|---|---|
| Recommended | `video/seedance-2.5` | Up to 30 s and up to 30 reference images per clip, several shots with cuts in one take. 480p draft, then the same take at 1080p with `extras.draft_job_id` |
| Lower cost | `video/seedance-2.5-flash` | Same prompts, 720p at most, no drafts |
| One shot per image | `video/magi-2` | Strong single continuous takes, 1080p only, about 16 credits a second (about six times cheaper than Seedance at 1080p), no drafts, slow (10 to 25 minutes a clip). `image_url` the image as the first frame (optionally `last_frame_url`), or `image_urls` as references, never both. One image-to-video shot per image instead of a multi-shot sequence |
| Alternative | `video/wan-3.0` | On request or when Seedance refuses a sequence. Tokens `Image 1` |
| Missing frames | `image/gpt-image-2.5-sunburst` | A blue-hour version of the hero frame, a ratio extension of sky or ground, lifestyle people on the user's yes |

## 1. Collect and sort the material

1. Get everything into the library (`import_media`, `get_upload_url` and `confirm_upload`, `upload_asset` for links; PDFs come back as pages). Tag `property:<slug>` and `original`.
2. Look at every image (attached ones are already in view; open the rest with `load_image`). Sort each by **kind** (render, professional photo, phone photo, composite, plan, brochure page, map, logo, video) and by **place** (aerial, facade, entrance, lobby, amenity, living, kitchen, bedroom, bathroom, balcony, view, street, neighbourhood, **landmark nearby, not for sale**). Name a place only from what the image shows. A **composite** is a real photo with the design rendered into it (a real aerial with the project pasted in): it is one shot of its own, labelled "Artist's impression". A **landmark** (a famous villa, a beach, a square) is shown as the neighbourhood, never as the property: the script names it by its own name, its prompt calls it "a landmark nearby, not part of the development", and its shot gets a location title.
3. **The client's own video** (drone, site or show-flat footage) is client material too: sort it like an image, and use it as a shot as it is (step 8), instead of generating that shot.
4. Decide **what the property is**: a single apartment, a house or villa, a new development, a renovation or urban-renewal project, commercial space, land. Note the state each image shows (existing, under construction, finished design). A real photo of the old building and a render of the new one are two states of the property, never one shot.
5. Set aside images that are blurry, duplicates, or have watermarks or text, and real photos that show licence plates or personal items; say which and why. People in renders (lifestyle figures) stay; the client often wants them.

## 2. Ask the user

One bundled message, only what the material did not answer:

- Where is it (address or neighbourhood, city) and what is its name? (A project and its company often have different names; ask which the film uses.)
- Who sells it (developer, agency, private) and at what stage (off-plan, under construction, ready, for rent)?
- Who is the film for (buyers, investors, tenants) and where will it run?
- Language, length (30, 45, 60 or 90 s) and shape (16:9, also 9:16).
- **Sound: narration and music, or music only?** For narration: a stock narrator, a presenter or their own voice (`characters`). For Hebrew, say up front that stock Hebrew voices sound read aloud and that a cloned voice of a real narrator, with consent, sounds real (`voiceover`).
- Facts to say or show: price, sizes, unit mix, amenities, completion date.
- **For the closer:** the project logo (transparent PNG or SVG), the company logo, the phone or call to action, and the legal line in the client's own wording. Check the logo for built-in text (a slogan in another language) before using it in the film's language.
- When the images cannot show what "the whole project" is (several buildings, phases), ask which image shows all of it.
- A reference they like (an earlier ad, a song): used only for style, pacing and music feel.

## 3. Research the property

When the client has web search, search the project name, the address and the developer. Look for the project page, news, the neighbourhood (transport, schools, parks, sea, centres) and what the developer is known for. Gather facts with their source links. Use the web only for facts: images found online are not used as references or frames unless the user says they own them.

Show the findings as a short list with sources, marked "to confirm". Only what the user confirms goes into the script. Without web search, say so and rely on the user's answers.

## 4. The property brief and the script

One message for approval:

- **Brief:** what the property is, who it is for, the one feeling the film should leave, the confirmed facts, and a table of the usable material by place and kind.
- **Script:** a one-line logline, then 3 to 5 sequences. A script or reference film the client brought is inspiration for the order and the feeling, not a binding shot list; say where you depart from it. Beats no image can show are left out or flagged. Each sequence: its purpose in the story, its shots (2 to 5) with the source image of each shot, and either its narration lines or its on-screen titles.

| Typical story (45 s) | Sequence | Material |
|---|---|---|
| Place | 8 to 12 s | Neighbourhood, street, aerial, facade |
| The building or the home | 8 to 12 s | Facade, entrance, lobby, garden |
| Life inside | 10 to 15 s | Living, kitchen, bedroom, balcony |
| Amenities and the neighbourhood | 6 to 10 s | Lounge, gym, courtyard, the streets nearby |
| Closer | 8 to 10 s | The hero frame (step 5), from the last line of narration to the end |

**Length:** the shots set it. Count about 4.5 s per shot plus the closer (8 to 10 s); when the user wants every image in, show that sum (10 shots and a closer are about 54 s) and agree the length or the cut. Narration is short: use the pace table in `voiceover` (about 2.2 words a second for calm luxury, about 2 in Hebrew), and silence on the first second. The words describe the property and the life it allows, never the buyer ("mornings with family on the terrace", not "perfect for grandparents"), even when the brief names the audience. Music only: the story is carried by the order of the shots and by 3 to 5 short titles. Group shots into one sequence when they share a place or a time of day; a change of place or state (old to new, day to night) is a cut between sequences. When a word in the source is vague (a size without its unit), ask; report any rewording made for rhythm.

**Stop until the brief and script are approved.**

**Narration first.** With narration, record the approved script now as one continuous take (`voiceover`, an audition of one line in two or three voices before the full take) and take its word timings. The words set the film: each shot starts a beat before the phrase it shows and lasts until the next one, at least 4 to 5 s per beat. Plan every shot about one second longer than it plays, as a handle, so the cut never needs slowing. When the take is shorter than the picture, split it at sentence ends into separate timeline tracks (the same URL with `trim_in` and `duration`), each on its shot, with music-only beats between; the last words end at least a second before the film does. With music only, take the shot lengths from the music's bars (`music` first).

## 5. Frames and the hero frame

Every shot opens on an approved image. Use the user's own image for the shot whenever one exists. Make a new frame only where the script needs one and the user agrees (a dusk version of a render, a sky extended for 16:9, people in a lifestyle shot): `generate_image` on Sunburst with the source as reference, "change nothing else", and the "Artist's impression" label applies.

**The hero frame** carries the closer. First condition: it shows **the whole project** (every building, top to bottom), never a corner or a courtyard. Among the frames that pass, rank by light (blue hour, golden hour, lit windows), depth and symmetry, and a quiet area for the graphics (sky, a plain wall). Show the user the top two or three with one line each and let them choose. When the whole-project frame exists only by day, make a blue-hour version of it (a golden-hour frame can stay as it is; offer the blue-hour version as an option) (Sunburst: "the same view at blue hour, warm light in the windows, street lights on, change nothing else") and compare it with the source side by side: building count, floor count, facade grid.

**Realism pass on renders** (when the user wants renders to look photographed): one Sunburst edit per frame at the film's ratio, about 7 credits each: "Turn it into a real photograph of the same scene, shot on a full-frame cinema camera with a {24/35}mm lens: {the light}, physically real materials ({the materials}), gentle depth of field, subtle film grain, true-to-life colour", keep the people already there and add none, then "Preserve exactly:" every building, floor, opening, fixture and piece of furniture by name, and where the ratio changes "extend only sky, ground, floor or ceiling". Compare each result with its render side by side: floor count, facade grid, openings, furniture; a wider or tighter framing is fine, an invented floor or opening is not.

Show new frames one by one with `show_media`, **stop for approval.**

## 6. Plan the sequences, estimate, render

Read `get_model_params({ model: "video/seedance-2.5" })`. One `create_video_project` with `property`, `brief` (the approved brief and script, the narration lines included), `target_duration_s`, `defaults: { model: "video/seedance-2.5", aspect_ratio: "16:9", resolution: "480p", clip_muted: true }` and **one shot per sequence**: `durationS` the sequence length from the narration timing plus the handles, `inputs.image_refs` the shot frames in shot order (at most 12) and `inputs.start_frame: null`. Keep the narrator out of `character_ids` and leave `narration` empty on these shots: the project turns narration into spoken lines and voice references for the clip, and a cast member can appear on camera. The narration goes on the timeline in step 8.

Render each sequence with `generate_video` (`image_urls` the frames in order, `duration`, `aspect_ratio: "16:9"`, `resolution: "480p"`, `extras: { generate_audio: false, omni_reference_task_type: "reference" }`, `film_shot: { film_id, shot_id }`), which saves the take to its sequence. `render_video_shots` would first make storyboards and spoken lines that this film does not use.

**Cost.** Seedance 2.5 at 480p is about 18.6 credits a second. The 1080p final of the same take is about 100 credits a second (a 15-second sequence about 1,500). A 45-second film needs about 850 credits of drafts and about 4,500 more for 1080p finals and the closer. Say this with the script, before any frame is made.

Sequence prompt:

```text
@Image1, @Image2 and @Image3 are real images of {property}: every building, wall, window, material and view stays exactly as shown in each.
Format: {n} seconds, 16:9, {k} shots with hard cuts. Bold, confident, premium real-estate commercial camerawork: smooth gimbal and drone moves with real speed and depth, never static, never shaky.
[0s-6s] Opening on @Image1: {framing}, {the move for this place, from the table below}.
[6s-11s] Cut to @Image2: {new size or angle}, {a different move}.
[11s-16s] Cut to @Image3: {new size or angle}, {a different move}.
Traffic and people: {each moving car or person, the way it faces: "the silver car drives forward, nose first, toward the left"}; parked cars stay parked.
Look: the light and colour of the images, {time of day}, motion blur only from real camera speed. Vertical lines stay vertical.
Each shot shows only what its image shows: no new rooms, floors, towers, openings or views. No people unless already in the image. No text, logos or watermarks.
Avoid: vehicles or people moving backwards.
Silent clip: no music, no speech, no sound effects.
```

**Camera moves.** One move per shot, chosen by place, and never the same move twice in a row. End each shot moving the way the next one starts, so the cut reads as one motion.

| Place | Move |
|---|---|
| Facade, street | A crane from street level, rising past a tree or a foreground object to reveal the building, ending on the image's composition |
| Aerial | A wide drone sweep in an arc, descending slightly, the buildings turning in parallax |
| Garden, deck | A low slide past a foreground plant: the plant wipes out of frame, then a push forward |
| Living room with a balcony | A fly-through across the room to the balcony doors |
| Kitchen, dining | A quick slide along a glass edge or a wall, revealing the room |
| Living room | Start low behind an armchair, rise and push over it |
| Lounge, seating | A fairly quick orbit with parallax |
| Gym, corridor | A low, fast glide along the line of the room |
| Courtyard at night | A crane from among the lights up toward the sky |

Never move through a door or around a corner into space no image shows. A crane up can lean verticals; check it.

**Moving cars and people.** A shot that ends on the composition of its image ("ending on the composition of @Image1") must bring every moving object to the spot the image shows, and the model will reverse a car into place to get there. So: name each moving car or person with the direction it faces ("enters from the right and drives forward, nose first, toward the left, passing the left side of the frame as the shot ends"); when the image is the shot's end, a car with nowhere natural to come from is parked; to show traffic freely, open the shot on the image instead (`image_url`).

**With `video/magi-2`:** one image-to-video shot per image (`image_url` the image, 4 to 30 s), the same camera-moves table and direction rule, and no sequence template. The time of day comes from the image, not the prompt: for an evening shot, first make an evening frame (`twilight-luxury`).

Show the project view with the sequence list, `estimate_generation` for the drafts and the balance. **Stop until approved.** Then render the sequences as above. Read `videoRenderMode` in the project result: in Review each render waits for its approval card; in **Auto** every `generate_video` is submitted and charged at once, so nothing is sent without the user's yes in the chat.

## 7. Check, finals, the closer

Check every draft with `extract_frames({ video_url, mode: "timeline" })` beside its images: the cuts fall where planned, each shot matches its image, nothing grew (a floor, a window, a room), verticals stay straight, no faces, text or flicker. **Check the movement direction:** a strip of about six frames across each shot with a car or people in it; every car and person moves the way it faces. The 1080p final keeps the draft's motion exactly, so anything wrong must be caught in the draft. A sequence that played as one shot instead of cutting gets fewer shots and plainer "Cut to" blocks. Report weak sequences and propose one focused fix; redo only on the user's word.

Accepted drafts: estimate, then the same takes at 1080p (`generate_video` with `extras: { draft_job_id }` per sequence, or `render_video_shots({ id, what: "finals" })`).

**The closer:** the approved hero frame as `image_url` (the first frame), and the same frame as `last_frame_url` when the model takes one, 8 to 10 s, 1080p, "a locked-off hover: the frame barely changes, never pushes in, never crops the project", life from clouds, water, leaves and window lights, no cuts, and any traffic named with its direction. Never "push" or "move closer": models read a slight push as a strong one and lose the whole project. Check the last frame before going on. It starts on the last line of narration and runs to the end; the closer graphics land in its last four to five seconds.

## 8. Sound, cut, deliver

- **Narration and music:** the narration recorded in step 4 sets the cut. Lay the finals on its word timings: each cut a beat before the phrase it belongs to, shots trimmed from their handles (`trim_video` on each final, then `update_video_project` `patch_shots` with the trimmed `clipUrl` and its `durationS`; the timeline sums the shot lengths). A clip of the client's own footage goes in the same way: `trim_video` to the part needed, then on its shot. Slow a shot by at most 5%; beyond that, shorten it or use a longer take. Then music (`music`) at the film's length, new music only (with a reference, its tempo, key and energy). `duck: true`, also when the narration is split into several tracks: the music stays down through pauses under 1.5 s and rises in longer breaks. When the narrator or the language changes, take the new word timings and recompute the cut points; the film is re-cut, not re-shot.
- **Music only:** music (`music`) at the film's length, with its hits on the cuts between sequences; titles from `motion-graphics` carry the facts.

**Order:** `assemble_video({ id })` and `check_job` for the cut first; then the graphics over that cut; then the label; then captions. Titles, fact cards and the **Closer** from `motion-graphics` (the Closer template: the project logo over the hero shot, the phone large, or the call to action when there is no phone, the company logo small in a corner when it differs from the project's, the legal line in the client's wording). Fact cards use the captions' typeface and break into two lines before they reach the label. For animated captions, give the agent the word times of the narration take (from `voiceover`, offset by where each track starts). Then the label: `overlay_images({ video_url, overlays: [{ image_url: "https://media.estateoftheart.app/labels/artists-impression.png", position: "top_left", width_percent: 12 }] })` when any render is in the film, otherwise `ai-enhanced.png`; Hebrew uses the `-he` versions, at `top_right`. Small, away from the captions. 9:16: `scale_video` with `mode: "crop"` and check nothing a shot was about is lost; such a sequence gets a native 9:16 render in `social-reel`. Captions last (`captions`, the luxury preset; animated word-by-word captions from `motion-graphics`); check a frame at every caption entrance against the label, the cards and the closer.

Deliver the film URLs, the approved script, the sources of the facts, which frames were generated, and any weaker sequence.

## When something goes wrong

| What happened | What to do |
|---|---|
| The sequence ignores the cuts and plays one long move | Fewer shots, at least 5 s each, each block starts with "Cut to" and names its image |
| Every shot feels the same | Give each shot a different move from the camera-moves table |
| Two images merge into one invented space | Those images do not share a place: split them into two sequences |
| A render's building changes floors or facade | Smaller move, shorter shot; end that shot on its own render |
| The closer pushes in and loses the project | Same frame as `last_frame_url`, "locked-off hover, never pushes in"; check the last frame |
| A car drives backwards or a person walks backwards | The shot ended on its image with that object frozen there. Redo the draft with the direction named, or the car parked, or the image as the first frame |
| An old photo and a new render in one sequence | Split by state; the change becomes a cut, a time-lapse or a before/after title |
| Captions collide with the label | Move the label to a top corner; break a long card into two lines |
| The end card looks cheap | Replace it with the closer: the whole-project hero frame, a very slow move, the Closer graphics |
| Seedance refuses a sequence | Report it; offer `video/wan-3.0` for that sequence on the user's yes |
| A fact cannot be confirmed | Leave it out of the script |
