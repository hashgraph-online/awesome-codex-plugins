---
name: characters
description: "Browse the stock presenters and narrators (luxury agent, neighbourhood agent, architect, interior designer, English and Hebrew voices) or create the user's own Character: an approved character sheet plus a stock, designed or consented cloned voice. Also update or delete a saved Character. Use for choosing who presents or narrates, a digital twin of the agent, or 'clone my voice'."
---

# Characters

A Character is one saved identity: a character sheet (the look), a voice (stock, designed or cloned), its languages and a demo clip. Stock Characters are ready to use; the user's own are made once and reused by `presenter-video` and `voiceover` through their `character_id`.

**The user provides:** a role and language to browse by, or for their own: clear photos of themselves (or a brief for a fictional presenter), a name, and how the voice should sound or their consent to clone it.
**They get:** a chosen or new Character with its `character_id`, sheet, voice and demo, ready for every later video.

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each image or speech model in the conversation. It wins over this page.
- **Reuse before creating.** `search_characters` first; an improved sheet or new voice updates the same record.
- **Real people from their own photos.** A likeness only of the user, or of someone who gave explicit permission; never a public figure. Never beautify or redesign the person.
- **A voice has its own consent.** Cloning only the user's own voice, or a speaker who explicitly authorized it. Photos, uploads or a video of someone are not permission. A designed voice never imitates a real person.
- **Stills before saving.** Show the sheet and stop for the user's approval of the likeness.
- **Price before spending; no extra takes; lost is not failed.** Estimate paid sheets, one attempt per request, `check_job` after a timeout.
- **Keep the model** the user names. Argument names not given here are in each tool's own schema.

## Browse stock Characters

`search_characters({ query, language, gender, on_camera, include: "stock" })`. Every field is optional. `query` takes a few words on the role or sound ("luxury agent", "architect", "warm narrator", "reels host"); `language` is `en` or `he`; `on_camera: false` keeps voiceover-only narrators. The card shows each portrait with a play button for its demo.

The stock cast: English presenters (luxury agents Olivia and Marcus, neighbourhood agent Sofia, first-home guide Jake, interior designer Amara, architect Henry, reels host Zoe, investment analyst Daniel), English narrators (Brian, Matilda), Hebrew presenters (Tomer, Adi, Elad, Keren) and Hebrew narrators (Michal, Nadav).

Shortlist two or three that fit the property and language, say why each fits in a few words, and let the user pick. The result's id is the `character_id` to use everywhere; stock Characters already sit in the user's Characters, so there is nothing to copy or save. `generate_speech({ character_id, text })` picks the voice and model by itself: Hebrew stock voices speak through `speech/deepdub-etts-4` (Hebrew text only), English ones through `speech/elevenlabs-v4`.

## Create the user's own

### 1. Inputs

- **Their likeness:** a front face photo, a three-quarter or side view, and a full-body or outfit photo if the clothes matter. Use what they gave when it is enough.
- **A fictional presenter:** agree age, build, hair, wardrobe and style (photoreal by default) and use that brief instead of photos.
- Upload with `import_media`, or `get_upload_url` then `confirm_upload`; links with `upload_asset`.
- Wardrobe for property work: smart casual or business, plain colours, no logos or printed words, no sunglasses.

### 2. Make the sheet and stop

Make the sheet with `generate_image` (prompt and references in `references/sheet.md`; the clearest front photo as `image_url`, the others in `extras.image_urls`). Show it and stop. Once the user approves it, save with `create_character({ title, description, image_url: <sheet>, voice_language })`. `description` holds the stable look and role ("Dana, 40s, warm and polished listing agent, navy blazer, white shirt"), never a scene.

Check the sheet: exactly one face, in the face panel; the same person as the photos (face shape, hairline, skin, marks); clothes the same in every view; nothing from a photo's background. Show it and ask the user to approve the likeness and to name the Character if no name was given. **Stop until approved.** Corrections go against the original photos, not the last result.

### 3. The voice

Ask one question when it is unknown: a stock voice, a designed voice, or their own.

| Voice | Call | What happens |
|---|---|---|
| Stock (English) | `update_character({ id, voice_model: "speech/elevenlabs-v4", voice_id })` | Reuse an English stock Character's voice: its `voice_id` is in the `search_characters` result; nothing is generated |
| Designed | `design_voice({ prompt: "<description>", character_id: id })`, then `update_character({ id, voice_preview_id })` | Three auditions in the card; the user picks one and it is saved on this Character |
| Cloned | `clone_voice({ character_id: id, consent: true })` | Opens the voice-capture card: it records consent, gives a reading script in the user's language, clones, plays a test line |

`create_character` takes `voice_model` + `voice_id` or `voice_preview_id` too, when the voice is known up front. A Hebrew voice of their own is a designed or cloned ElevenLabs voice; Deepdub speaks only its stock Hebrew voices.

**Design description:** age, gender, accent, timbre, pace and attitude, plus what it is for. "A woman in her forties with a warm, low, unhurried voice, a soft Tel Aviv accent in Hebrew, confident and reassuring, for luxury property tours." Never a real person's name. Hebrew auditions on ElevenLabs get full niqqud on every word.

**Clone consent:** never set up a clone until the user has said the voice is theirs or that the speaker authorized cloning and its use. Do not ask for the recording in chat first; the card collects it. If no card appears, relay the result's instructions.

### 4. Audition and save

`generate_speech({ character_id, text })` with one short line in the target language that uses the user's own names and numbers ("Welcome to 12 Harbor Lane. I'm Dana, and I can't wait to show you around."). Ask the user to listen; do not claim to have listened. A bad clone is fixed with a cleaner recording, not more takes.

Deliver: the name and `character_id`, what was saved (sheet, description, voice and its engine), and that later requests can simply name the Character.

## Update or delete

- Rename, change the description, replace the sheet or the voice: `update_character({ id, ...only the changed fields })`. Replacing a cloned voice discards the old clone: explain that and get a clear yes first.
- Delete: name the Character and say it cannot be undone and that videos already made stay; then `delete_character({ id, confirm: true })` only after the user's explicit yes. Deleting a stock Character only hides it from this workspace.

## When something goes wrong

| What happened | What to do |
|---|---|
| Two faces on the sheet | Make it once more with "exactly one face, only in the face panel" first |
| The likeness drifts | Use the clearest front photo as the face anchor; keep the original as an extra reference |
| The user asks to clone someone else's voice | Refuse without their permission; offer a designed or stock voice |
| A save hits the voice limit | Relay the message; ask which saved voice to replace |
