---
name: voiceover
description: "Write and record property narration: a listing script timed to the shots, spoken by a stock narrator or the user's own Character, in English with ElevenLabs or Hebrew with Deepdub, with correct prices, addresses and names. Use for voiceover, narration, a script read aloud, or fixing a mispronounced word; someone speaking on camera is presenter-video."
---

# Voiceover

One script, one voice, one model per video. The voice is chosen first, the script is written for the ear and timed to the shots, the take is checked against the words, and it goes onto the video's timeline.

**The user provides:** the property facts or their own script, the language, the tone, optionally a Character or a voice they like.
**They get:** a narration MP3 with word timings, laid under the tour when there is one, and the final script text.

## House rules

- **Read the model first.** Call `get_model_params({ model })` before the first use of each model in the conversation: it gives the voices, settings and script rules, and it wins over this page.
- **The user's words stand.** A supplied script is spoken as written unless they ask for a rewrite; you only expand numbers and symbols into spoken words.
- **Honest copy.** Claims (size, views, distances, schools, completion dates) come from the user. Describe the property, never the buyer: no "perfect for young families", "exclusive", or references to religion, nationality or other protected traits (fair-housing rules).
- **Price before spending.** For long scripts or many takes, `estimate_generation` and the balance first. One take per request; another needs the user's word.
- **Lost is not failed.** After a timeout, `check_job`; never resend text whose job is running.
- **Keep the model and voice** for the whole video; never switch silently. Argument names not given here are in each tool's own schema.

## Models

| | Model | When |
|---|---|---|
| Recommended, English and most languages | `speech/elevenlabs-v4` | Stock and designed voices, expressive delivery, clones. `extras.voice_settings` with `stability` and `similarity_boost` only |
| Recommended, Hebrew | `speech/deepdub-etts-4` | Stock Hebrew voices with the most reliable pronunciation. Plain Hebrew, no niqqud, no tags, one speaker: `references/hebrew.md`. Honest limit: stock Hebrew voices sound read aloud, with a flat tone. For an ad, offer a cloned voice of a real narrator, with their consent (`characters`) |
| Hebrew in a designed or cloned voice | `speech/elevenlabs-v4` | Full niqqud on every spoken Hebrew word |
| Directed delivery, many languages | `speech/gemini-3.8-flash-tts` | A prebuilt Google voice that acts the direction in `extras.style` (energy, warmth, pace). Plain Hebrew, no niqqud, no tags, one speaker, no Characters |
| A saved Character | Its own engine | Leave `model` out and use `character_id` |

## 1. Brief and voice

1. Settle: language and accent, length (or the video project's length), tone (calm luxury, warm and friendly, upbeat social), who speaks.
2. **The voice.** A saved Character: `search_characters({ query })` for the user's own, then `character_id`. A stock narrator: `search_characters({ query: "narrator", language, gender, on_camera: false })`; the card plays each demo, the user picks. A new voice from a description, or the user's own: the `characters` skill.
3. Pick by the job (ad, story, podcast), not by "deep". Before a full take, an **audition**: one line of the script in two or three voices that fit the job, and the user picks by ear.
4. Never make up or imitate a real person's voice.

## 2. Write the script

Plan about 2.5 spoken words per second (2.7 for upbeat English, 2.2 for calm luxury and for Hebrew): 30 s is about 70 words, 60 s about 140. With a video project, read it (`get_video_project`) and write one sentence or two per shot, in shot order, so each room is named while it is on screen. Leave the first second and the last two seconds quiet for the title and end card.

Structure for a listing (templates in `references/script-templates.md`):

1. **Hook** (one line): the single best thing. "Sunlight on three sides, and the sea at the end of the street."
2. **Place**: neighbourhood and what is near, as the user gave it.
3. **Rooms**, in the tour's order, one concrete detail each.
4. **Outdoor or view.**
5. **Facts**: beds, baths, size, price if the user wants it said.
6. **Call to action**: agent name, "for a private viewing", phone or website.

**Write for the ear.** Short sentences. Spoken forms: "three bedrooms, two bathrooms" for 3BR/2BA; "eighteen hundred fifty square feet" for 1,850 sq ft; "one point two five million dollars" for $1.25M; "ninety-five square metres" for 95 m²; street numbers as said locally. Spell names the way they sound when the model might stumble (a respelling stays in this script only).

**Directions:** at most two acting tags per take, and one at the opening is often enough. A stack of tags (excited, enthusiastic, energetic) makes the read sound acted. Deepdub takes no tags: direct it with punctuation (`references/hebrew.md`).

**Translating a script:** keep every fact word for word. When the source is vague (a size without its unit, "about twenty metres"), ask; never guess "square metres". Report any rewording made for rhythm.

Show the script with its timing per shot. **Stop until the user approves it.**

## 3. Generate

| Setting | Value |
|---|---|
| Tool | `generate_speech` |
| `model` | from the table, explicitly (or left out with a Character) |
| `text` | the approved script, prepared for the model |
| Voice | `character_id` or `voice_id`, never both |
| `extras` | only what `get_model_params` lists. ElevenLabs v4: `voice_settings`; `language_code` only for short text in one language. Deepdub: none. Gemini: `style`, how to perform it, never spoken |

Over 5,000 characters, split at paragraph breaks with the same voice and join with `merge_media({ audio_urls })`.

## 4. Check

1. `transcribe` the take with its language code and compare it with the script, word by word: names, numbers, the street, the agent's name and phone.
2. Length: the last `endSeconds` in `wordTimings`. Too long for the video: trim words, never speed the audio.
3. The user judges accent and stress by ear: ask them to listen. Do not claim to have listened.
4. One word wrong: respell it in the script and regenerate that sentence or the take once.

## 5. Put it on the video

- **A video project:** add the take as a timeline track: `update_video_project({ id, add_tracks: [{ kind: "narration", label: "Voiceover", url, start: 1 }] })`, then `assemble_video` mixes it over the muted clips.
- **A single finished video:** `merge_media({ video_url, audio_url, audio_mode: "mix" })` keeps the clip's own sound under the voice; without `audio_mode` the voice replaces it. The video must be at least as long as the voice: check both lengths first.
- Captions next, if wanted: the `captions` skill with the approved script as `script`.

Deliver the audio URL, the final script, the voice and model used. When the user likes the voice, offer once to save it on a Character (`characters`).

## When something goes wrong

| What happened | What to do |
|---|---|
| The model does not list the language | Say so; offer a model that lists it. Never guess a language code |
| Hebrew sounds wrong on Deepdub | Check the script rules in `references/hebrew.md` (no niqqud, English words in Hebrew letters) |
| Text in brackets was read aloud | The model has no such tag: remove it |
| A price or phone number was read oddly | Rewrite it in the spoken form for that model and redo that part |
| The voice is too fast for the shots | Cut words; or ask to lengthen the shots |
