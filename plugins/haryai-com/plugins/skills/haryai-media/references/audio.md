# Audio

Read the model list first (`haryai.mjs models --kind audio`): it gives each audio model's tasks and price per minute of audio made. One request does one task, picked by what you give it:

| Job | Command | Billed |
|---|---|---|
| Voiceover, dialogue, a scene's sound, from words | `audio --prompt "..."` | the length made |
| The same, in a given voice or matching an image | `audio --prompt "..." --ref-audio voice.mp3` (up to 6, or `speaker://<voice id>`), or `--ref face.png` (one image) | the length made |
| Sound for a silent clip (effects, music, a line) | `audio --prompt "..." --ref-video clip.mp4` (one video, plus up to 6 audio clips) | the length made; you also get the video with the new sound |
| Dub a finished video into another language | `audio --dub talk.mp4 --lang ja` | the video's length; you get the dubbed video, the dub's subtitles and the original's |
| Split a recording into tracks | `audio --separate scene.mp3 --prompt "Separate into: all voices, and music with effects."` | the recording's length times the tracks |

Up to 6 minutes per request (a separation, 6 per track). Output is mp3 unless `--format wav`.

## Writing the prompt

- Write out every line that's spoken, in quotes. The model says only the lines you give it and never makes up dialogue.
- Say the language, who speaks (gender, age, voice) and how (emotion, pace), and any music or effects with their style.
- Time it with marks: `[0.5s:3.0s] "Welcome back."`. The marks and the lines set the length; the quote reads the last mark (or give `--seconds`).
- With reference audio, keep the clips in order and call them "@Audio 1", "@Audio 2" in the prompt ("@Audio 1 asks: …").
- With a video, describe only the sound you want; the model watches the frames.
- 29 languages, among them Chinese, English, Japanese, Korean, Spanish, French, German, Portuguese, Arabic, Thai and Hindi.
- `--speed`, `--volume` (-50 to 100) and `--pitch` (-12 to 12) adjust the delivery; a faster speed doesn't make it cheaper.
- A prompt with no spoken line at all may be refused; if it is, add a short one.

## Voices

- The user's own voice, or a character's: a clean 2 to 30 second wav or mp3 of that voice with `--ref-audio`, and "@Audio 1 says…" in the prompt. Only a voice the user has the right to use.
- A preset voice keeps one narrator the same across requests: `--ref-audio speaker://zh_female_vv_uranus_bigtts`. Every preset voice, with its name, language, gender and the vendor's sample: https://haryai.com/voices.json (pick by language and description; `speaker` is the value to pass).
- Voices saved in other services (`file://` ids) don't work here; pass the recording itself.

## Dubbing

- The video's speech must be Chinese or English. `--lang` is one of: zh, en, ja, ko, de, fr, pt-BR, pt-PT, es-ES, es-MX, it, ru, nl, pl, tr, sv, ar, th, id, vi, ms, fil, fi, da, no, cs, hu, el, ro, hi.
- `--glossary "HaryAI=HaryAI"` keeps a name or term as given (up to 20; a word alone helps it hear the word). `--enhance low|medium|high` lowers the background under speech.
- Already have the translated subtitles? `--subtitle-file https://…/subs.srt` dubs to that text and timing (lines of 15 s at most) instead of translating.
- The voice is kept, the lips aren't moved: a close-up of a face talking will show it.

## Which model

Both are the same model. The Unlock one has fewer content limits; the other reads files from and keeps its output in mainland China, so it suits files hosted there and users there.

## Files

- Local files are sent with the request, 60 MB at most in all; pass anything larger as a public https link.
- It answers in the same request: from ten seconds to a few minutes, a dubbing about as long as its video. Don't send it again while it runs.
- The script saves every file into `--out` (default `haryai-out`) at once; the upstream's links last 24 hours. Tell the user the paths and open them.
