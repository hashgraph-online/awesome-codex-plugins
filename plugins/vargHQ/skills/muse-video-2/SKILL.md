---
name: muse-video-2
description: >-
  Guide to Meta's Muse Video 2 on varg (muse_video_2) and its image partner Muse Image 2
  (muse_image_2): 4-30 second 720p clips with speech and sound at $0.08 a second, the talking
  selfies, interviews and acting shots it is best at, how to write a line so the right person says
  it once, shot lists with time ranges, a first frame or up to 20 reference images and 5 voices,
  $0.01 stills for the first frame, a table of failures with their fixes, when Seedance 2.6 or
  Kling 4.5 is the better pick, and the exact varg MCP and REST calls. Use when someone asks for
  Muse Video 2, Muse Image 2, Meta's AI video model, a cheap AI video with dialogue, an AI selfie or
  UGC video, a street interview, a talking character, or how to prompt, price or debug Muse.
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-muse-video-2
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). Video costs 8 credits a second, an image 1 credit (varg, 2026-12-30;
  1 credit = $0.01).
allowed-tools: Bash(curl:*) Bash(jq:*) Bash(ffmpeg:*) Read Write Edit
---

# Muse Video 2 on varg

Meta released Muse Video 2 on 2026-12-16 ([Meta](https://about.fb.com/news/2026/12/introducing-muse-image-2-muse-video-2-new-ai-features/)). People who talk are its strength: speech, lips and small faces,
from text alone, at $0.08 a second. It is second on Artificial Analysis for text to video with sound and fourth for image to video (read 2026-12-30). On varg it is `muse_video_2`; the still model is `muse_image_2`.

Our runs and public prompts to learn from: [references/recipes.md](references/recipes.md).

## 1. Is it the right model?

| The job | Use | Why |
|---|---|---|
| A selfie, interview, family clip or testimonial-style scene | `muse_video_2` | most of the widely saved Muse posts are this |
| Close-up acting with little movement | `muse_video_2` | one still, up to 25-30 s, one take |
| Drafts and volume | `muse_video_2` | 10 s is $0.80, against $1.97 on Kling 4.5 and $2.57 on Seedance 2.6 |
| 1080p or 4K | `kling_v4_5`, `seedance_2_6` | Muse stops at 720p |
| Sport, fights, fast action | `seedance_2_6`, `kling_v4_5` | props vanish and fast moves lose detail, Meta says so too |
| A product still where the frame must hold | `kling_v4_5` | 61 points higher for image to video |
| Prices, charts, screens, exact brand type | make the clip without text, add the words in the edit | open signs fill with invented words |
| Editing or extending a clip | `seedance_2_6`, `flux_3_1_video` | not routed for Muse on varg |

An AI person must not pose as a real customer. Label AI people in ads, and do not write fake reviews.

## 2. What you attach

| `files` | Mode | Remember |
|---|---|---|
| none | text to video | set `aspect_ratio` |
| 1 image | first frame | to use one image as a reference, set `model` to `fal:meta/muse-video-2/reference-to-video` |
| 2-20 images, or any audio | references | name each: `@Image1`, `@Audio1`, case-sensitive |

- Give each file one job at first mention: "Maya from @Image1", "the whole scene takes place in @Image2". A place with no job can show up as a poster on the wall.
- **Text does not fix a face.** The same words give another person in the next clip. Attach the same character sheet (front, side, back, face close-up) to every clip.
- A voice: a clean 10-12 s sample, then "Maya from @Image1 speaks with the voice of @Audio1 and says, "…"". Use only a voice you have permission for.

## 3. Write the prompt

```text
{length}-second {vertical or widescreen} {kind of footage: phone selfie, local news clip, feature film scene}, {one continuous take | N shots with hard cuts}. {Name}, {age}, {two visible details}, is {doing a task} in {place} at {time}. {Light source and what it does to the skin}. The camera {one move}, and reacts a little late.
Sound: {sound tied to an action}, {room sound}. No music. Each quoted line is said once, in order.
0-{a}s: {action}. {Name} says, {how}: "{line}"
{a}-{b}s: {reaction with no words}.
{b}-{c}s: {action}. {Other name} says: "{line}"
Ends {while the action goes on | with two silent seconds on the face}. No captions, no logos.
```

1. **Put each line in quotes next to the speaker's name, once,** and add "each quoted line is said once, in order". Otherwise lines can repeat near the end.
2. **Keep one beat silent.** The clips people save hold a pause before or after the key line. Without it every second fills with speech.
3. **Start at about 10 s a clip.** For 20-30 s write ranges of 4-8 s, one action each.
4. **Direct what the face does, not the feeling:** a late glance, a breath, the lips pressing together.
5. **Name the kind of footage first,** and give the camera one small mistake that comes a little late. A camera that knows what will happen looks generated.
6. **Say what you want, not what you fear.** Naming a thing can make it appear.
7. **Quote the words on every sign,** or leave the surface blank.
8. **Three or more people:** say where each stands and what their hands do, or they line up facing the camera.
9. **For a dark look, start from a dark still.** From text the model adds fill light.
10. **Keep the user's own wording.** Add what is missing (sound, camera, who speaks) instead of rewriting the request. Meta tested this for agents.

## 4. Sound

Every clip has sound; `audio: false` is ignored. Always write a sound line: two or three real sounds, then "No music", and "No speech" if nobody talks.
"No music" held in 13 of 14 clips in [OpenArt's test](https://openart.ai/blog/muse-video-2-prompt-guide/), so listen before you publish. For silence: `ffmpeg -i in.mp4 -c copy -an out.mp4`.

An off-camera voice: "Off camera, the interviewer says: "…"", and give the person on screen something to do with a closed mouth. Otherwise the line can come out of the wrong person.

## 5. Calls

MCP (varg, OAuth), `call_tool`:

```json
{ "tool": "video", "input": {
  "model": "muse_video_2",
  "prompt": "Shot 1: a baker, 50s, flour on her apron, slides a tray of loaves onto a steel counter. She says, tired but pleased: \"First batch.\" Shot 2: close-up of steam rising from the bread. Sound: tray on steel, low oven hum. No music.",
  "duration": 8, "aspect_ratio": "9:16" } }
```

REST, with references:

```bash
curl -s https://api.varg.ai/v2/tools/video/call -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"muse_video_2","duration":8,"aspect_ratio":"16:9",
       "prompt":"Maya from @Image1 walks the dog from @Image2. The whole scene takes place in @Image3. … Sound: rain, market chatter. No music.",
       "files":[{"url":"https://…/maya.webp"},{"url":"https://…/dog.webp"},{"url":"https://…/market.webp"}]}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id>?wait=30 until status is completed
```

Fields: `duration` a whole number 4-30 (**default 5**; seconds written in the prompt do not set it), `aspect_ratio` 16:9, 9:16, 1:1, 4:3, 3:4, 21:9, `prompt` up to 20,000 characters.
The size is always 720p at 24 fps; "4K, 60 fps" in the prompt changes nothing.

## 6. Muse Image 2: the $0.01 still

`muse_image_2` makes an image for 1 credit in about 12 s, and edits with up to 10 input images. Use it for drafts, moodboards and the first frame of a Muse video.

- **Make the still at the video's shape, with every prop already in hand.** Then the video prompt only says what moves.
- Describe the light first: where highlights burn out, where shadows stay flat. Leave out "make it realistic", grain and long skin descriptions.
- `prompt` holds 2,000 characters, so turn a long shared JSON prompt into one paragraph. The default output is `webp`; set `provider_options.fal.output_format` for `png`.
- On an edit set `provider_options.fal.image_size` to the input's `{width, height}`, or the size can change.
- It cannot look anything up. Put verified facts, dates and names in the prompt.
- For a character sheet that must keep one face, or an exact edit of a client photo, use `gpt_image_2_6` or `nano_banana_3`.

## 7. Price and time

| Clip | Charged |
|---|---|
| 4 s with three references | $0.32 |
| 5 s | $0.40 |
| 8 s | $0.64, 39 s from request to file |
| 30 s | $2.40 (estimate) |

## 8. When it goes wrong

| You see | Do this |
|---|---|
| Music in spite of "No music" | replace the sound in the edit |
| The wrong person speaks | name the speaker at each line; "Off camera, …" for an interviewer |
| Lines repeat or it never stops talking | "said once, in order", the last 2-3 s wordless |
| Invented words and prices on a sign | quote the exact words, or a blank surface |
| A take gets a cut or loses a beat | "one continuous shot, no cuts", fewer beats, about 10 s |
| Glasses, a watch or a beard nobody asked for | say what each person wears and holds |
| Props vanish after a cut | name every held prop again at the start of each shot |
| `content_policy_violation` | take out famous names, film characters and brands. The check runs after the render; retry once at most |

## 9. What nobody has shown yet

No published test gives a pass rate for matching a reference face; Meta itself says "not always exactly". Meta's images and videos carry an invisible watermark, Content Seal.

## Sources

Meta: [Muse Video docs](https://dev.meta.ai/docs/muse-video), [prompting guide](https://dev.meta.ai/docs/skills/muse-video-2-guide.md), [image guide](https://dev.meta.ai/docs/skills/image-generation.md).
Tests by others: [OpenArt](https://openart.ai/blog/muse-video-2-prompt-guide/) (15 clips), [fal](https://fal.ai/learn/tools/meta-muse-video-2-ugc-realism-prompting-guide), [Atlas Cloud](https://www.atlascloud.ai/blog/tips/muse-video-2-prompt-guide).
Boards: [text to video](https://artificialanalysis.ai/video/leaderboard/text-to-video), [image to video](https://artificialanalysis.ai/video/leaderboard/image-to-video). "Ours" is varg production, 2026-12-21 and 2026-12-30.
Live specs: <https://varg.ai/models/muse_video_2.md>, <https://varg.ai/models/muse_image_2.md>.
