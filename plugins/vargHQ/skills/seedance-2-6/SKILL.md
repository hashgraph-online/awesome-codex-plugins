---
name: seedance-2-6
description: >-
  Guide to ByteDance's Seedance 2.6 video model on varg (seedance_2_6): 4-30 second clips with
  sound at 720p, 1080p or native 4K, what each attachment does (first frame, first and last frame,
  up to 30 reference images, 10 videos and 10 audio clips, a video to edit or extend), how to write
  the timed shot list it follows, sound and dialogue markers, a table of failures with their fixes,
  when Seedance 2.5, Kling 4.5 or Muse Video 2 is the better pick, measured prices, and the exact
  varg MCP and REST calls. Use when someone asks for Seedance 2.6, a Seedance prompt with
  timestamps, a multi-shot AI video, a 4K AI video, motion transfer from a video, one cast from
  many reference images, or how to prompt, price or debug Seedance 2.6. For Seedance 2.5 the
  prompt rules are the same; only the limits and the price differ.
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-seedance-2-6
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). A second of video costs about 26 credits at 720p, 63 at 1080p and
  102 at 4K (varg estimate, 2026-12-30; 1 credit = $0.01).
allowed-tools: Bash(curl:*) Bash(jq:*) Bash(ffmpeg:*) Read Write Edit
---

# Seedance 2.6 on varg

ByteDance released Seedance 2.6 on 2026-12-18
([@dreamina_ai](https://x.com/dreamina_ai/status/2133910285727756380)). It follows a clock better
than 2.5 and makes native 4K. It is second on Artificial Analysis for image to video with sound and
third for text to video (read 2026-12-30). On varg it is `seedance_2_6`.

Prompts with our runs, word for word: [references/recipes.md](references/recipes.md).

## 1. Is it the right model?

| The job | Use | Why |
|---|---|---|
| Several timed actions or cuts, 7-15 s | `seedance_2_6` | cuts and actions land close to the second you write |
| One cast, look and voice from many files | `seedance_2_6` | up to 30 images, 10 videos, 10 audio clips |
| Copy a camera move or a performance onto a new character | `seedance_2_6` | takes the clip as Video 1 (ours: 6 s, $1.83) |
| A cheap test of whether the beats fit the time | `kling_v4_5` at 480p or `muse_video_2` | $0.25 and $0.40 for 5 s; 2.6 starts at 720p ($1.29) and has no draft mode |
| The top-ranked look for less, from text or one or two frames | `kling_v4_5` | first on both boards; $0.20 a second at 1080p, no references on varg |
| Dialogue or multi-shot on a small budget | `muse_video_2` | $0.08 a second, 720p, sound always on |
| One take longer than 30 s | `kling_v4_5` (45 s), `happy_wan` (45 s), `pixverse_v7` (60 s) | 2.6 stops at 30 s |

## 2. What you attach decides the mode

| `files` | Mode | Remember |
|---|---|---|
| none | text to video | set `aspect_ratio` |
| 1 image | first frame | the clip takes the image's ratio |
| 2 images | first and last frame | **not** two references; use the same ratio for both |
| 3+ images, or any image with audio | references | name each one in the prompt: `@Image1`, `@Audio1` |
| a video, alone or with images | video reference, edit or extend | name it `@Video1`; the source seconds are billed too, and only the first provider takes videos |

- Numbers follow the order of `files`, per type. Upload in the order they appear in the prompt.
- Two characters as references: add a third image (the place), or the model takes your two
  pictures as the first and last frame.
- Audio needs at least one image or video next to it.
- A photo of a real person is refused as a frame or a reference. Describe the person in words, or
  use a generated character.
- To force a video task, set
  `"provider_options": {"byteplus": {"omni_reference_task_type": "edit"}}` (`reference`, `edit`,
  `extend` or `auto`).

## 3. Write the prompt as a timed shot list

Order: what each file is for, the subject, the place and light, one camera rule, timed ranges, sound,
what must stay the same. 170-280 words worked in the one public test with counted results.

```text
@Image1 is {subject}: keep {face, outfit, product details}; ignore its {background, pose, light}.
{Subject with two or three fixed details} in {place with one detail that belongs only there}. {Light}. {Style in one line}.
Camera: {one framing rule}, {one movement}. Keep {the thing that matters} in frame from start to end.
0-3s: {one action with a visible result}.
3-6s: {next action}.
6-9s: {next action, or a cut to a named shot size}.
9-12s: {the ending: one instruction, held}.
Sound: <{effect tied to an action}>, {room tone}. {Speaker} says in {language}, {emotion}: {the line}. {Other person} stays silent. No subtitles. No BGM.
Keep the same {face, outfit, prop count, light} throughout.
```

Eight rules, each with where it comes from:

1. **Whole seconds, no gaps, one action per range.** 115 of 127 timed actions landed within half a
   second in [seeddance.io's test](https://www.seeddance.io/blog/seedance-2-6-prompt-guide) (run on
   2.6 Flash).
2. **No shot under 2 seconds.** We asked for cuts at 2.2, 3.6, 5.6, 8.2, 10.2 and 12.6 s; they came
   at 2.3, 4.6, 6.5, 8.4, 11.2 and 11.9 s. The 1.4 s shot was stretched to 2.3 s and pushed the next ones late.
3. **Set `duration` to the second the last action ends.** `"auto"` picks 4 to 30 s by itself, so it
   can cut the script and it changes the price.
4. **One action every 2 to 2.5 seconds.** In the same test 97% landed in 7-10 s clips and 81% in
   24-30 s clips. Split a long script into two clips.
5. **Give the ending its own 2 seconds** with one instruction. The last beat is the one that gets squeezed.
6. **Say what must stay visible, and until when.** "Keep the entire bicycle visible from takeoff until
   both tires are back on the ground." The model likes to move the camera and hides the key moment.
7. **Write counts, not speeds.** "Two jabs", never "three times per second".
8. **Describe what is there.** The [vendor guide](https://docs.byteplus.com/en/docs/modelark/seedance-2-5-prompt-guide)
   supports negatives for subtitles and sound only. "No logos" still gave logo-like marks: in 3 of
   22 clips in that test, and on the skier's face mask in ours. Write "plain, unmarked".

With a first frame, describe the motion only: the picture already sets the subject, the light and the ratio.

## 4. Sound and dialogue

Sound is on by default and does not change the price. Vendor markers: `{}` dialogue, `<>` effects,
`()` music, `【】` subtitles.

- One voice per range, with the speaker, the language and the emotion before the line:
  `4-7s: The woman says in English, relieved: {You kept it.} The man stays silent.`
- For quiet, name the sounds you want and write "No BGM". If music still plays, list what to ban
  (music, score, melody, synth, ambient pad) at the start and again at the end.
- Dialogue languages: English, Chinese, Spanish, Portuguese, Indonesian, Malay, Thai, Arabic,
  Vietnamese, Japanese, Korean.
- A voice reference: "Audio 1 is a voice reference only. Do not speak its words."

## 5. Calls

MCP (varg, OAuth), `call_tool`:

```json
{ "tool": "video", "input": {
  "model": "seedance_2_6",
  "prompt": "A baker in a plain white apron stands in a small stone bakery at dawn, warm oven light from the left. Camera: waist-up, still. 0-2s: she lifts one round loaf from the wooden peel. 2-4s: she taps its base twice. 4-6s: she smiles and holds the loaf still. Sound: <two dull taps on crust>, quiet oven hum. No BGM. No subtitles.",
  "duration": 6, "resolution": "720p", "aspect_ratio": "16:9" } }
```

REST, with references:

```bash
curl -s https://api.varg.ai/v2/tools/video/call -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"seedance_2_6","duration":8,"resolution":"720p","aspect_ratio":"16:9",
       "prompt":"The grey terrier from @Image1 runs through the night market from @Image2 and grabs the red umbrella from @Image3 …",
       "files":[{"url":"https://…/dog.webp"},{"url":"https://…/market.webp"},{"url":"https://…/umbrella.webp"}]}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id>?wait=30 until status is completed
```

Fields: `duration` 4-30 or `"auto"`, `resolution` `720p` / `1080p` / `4k`, `aspect_ratio` 16:9, 9:16,
1:1, 4:3, 3:4, 21:9 or `auto`, `audio` (default on), `prompt` up to 20,000 characters. `480p` runs,
and is billed, at 720p.

## 6. Price and time

| Clip | 720p | 1080p | 4K |
|---|---|---|---|
| 5 s | $1.29 | $3.17 | $5.11 |
| 10 s | $2.57 | $6.33 | $10.22 |
| 30 s | $7.71 | $18.98 | $30.65 |

These are varg's estimates of 2026-12-30. Our 15 s clip is estimated at $3.86 and was charged $3.81. When the
first provider cannot take a job, varg runs it on a second one that costs about twice as much (our 4 s
reference clip there was $1.97), so ask for the estimate before a batch and read the charge after the first clip.

Spend in this order:

1. Check that the beats fit the time on `kling_v4_5` at 480p ($0.05 a second) or `muse_video_2` ($0.08).
   Another model will not repeat the take, but it shows an overfull shot list. Seedance 2.5 at 480p is the
   closest look, and saves little: $0.91 for 5 s by estimate.
2. Run 720p on 2.6 and check it frame by frame.
3. Only then pay for 1080p or 4K. 4K costs about 1.6 times 1080p.

A clip takes 3 to 6 minutes. Poll; do not send it again. 1080p and 4K files are 10-bit H.265: convert them
(`ffmpeg -i in.mp4 -c:v libx264 -pix_fmt yuv420p -crf 16 -c:a copy out.mp4`) if an editor or browser refuses them.

## 7. When it goes wrong

| You see | Do this |
|---|---|
| Cuts come late | no shot under 2 s, whole seconds, fewer shots |
| The key moment is off screen or behind something | name the thing and how long it stays visible |
| The last line or action is cut off | shorten the script, give the ending 2 s or more |
| The characters of two references swap or a pose is copied | one job per file, and what to ignore in it |
| Music although you wrote "no music" | list what to ban at the start and the end; ask for named effects only |
| Subtitles appear | write lines as `Name (emotion): line`; use reference clips without captions |
| A sign or label is misspelled | make the text in an image model and pass it as a reference, or add it in the edit |
| Logo-like marks on clothes | "plain, unmarked jacket"; avoid sports kit; check every frame |
| Glowing eyes in an emotional shot | milder emotion words, plus "normal human eyes" |
| `TaskTypeMismatch` | keep "edit", "extend", "continue", "replace" out of a normal reference prompt |
| A person's photo is refused | describe the person, or use a generated character |

## 8. What nobody has shown yet

No independent test of 4K quality, and none against Veo 3.1 or Wan 3 on the same prompt. Testers disagree
on 2.6 against 2.5: closer cuts and cleaner sound on 2.6, better speech with action on 2.5
([Renoise](https://renoise.ai/blog/seedance-2-6-vs-2-5), one run each, by a site that sells access).
If the clip is one talking person, run one take on each.

## Sources

Vendor: [Seedance 2.6 on BytePlus ModelArk](https://docs.byteplus.com/en/docs/modelark/seedance-2-6), the
[2.5 prompt guide](https://docs.byteplus.com/en/docs/modelark/seedance-2-5-prompt-guide) it points to, and
[pricing](https://docs.byteplus.com/en/docs/modelark/model-pricing). Tests by others:
[seeddance.io](https://www.seeddance.io/blog/seedance-2-6-prompt-guide),
[Renoise](https://renoise.ai/blog/seedance-2-6-vs-2-5),
[Atlas Cloud](https://www.atlascloud.ai/blog/tips/seedance-2.6-prompt-guide); all three sell access.
Boards: [Artificial Analysis](https://artificialanalysis.ai/video/leaderboard/image-to-video). "Ours" is
varg production, 2026-12-21 to 2026-12-30. Live spec: <https://varg.ai/models/seedance_2_6.md>.
