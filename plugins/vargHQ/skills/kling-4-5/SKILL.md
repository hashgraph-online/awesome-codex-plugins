---
name: kling-4-5
description: >-
  Guide to Kuaishou's Kling 4.5 Preview video model on varg (kling_v4_5): 3-45 second clips with
  sound in one generation, 480p drafts at a quarter of the 1080p price, text or a first and last
  frame, how to write the numbered shot script whose cuts land on the written second, how to carry
  many references on one sheet, anime and hand-drawn action prompts, dialogue timing, a table of
  failures with their fixes, when Seedance 2.6, Muse Video 2 or Kling 4 is the better pick, prices,
  and the exact varg MCP and REST calls. Use when someone asks for Kling 4.5, Kling 4.5 Preview, a
  45-second AI video, an AI anime fight, a storyboard turned into a video, a cheap 480p draft, or
  how to prompt, price or debug Kling 4.5. Not for Kling 4 (kling_v4), which takes reference
  images and elements: use kling-4-prompting.
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-kling-4-5
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). A second of video costs about 5 credits at 480p and 20 at 1080p
  (varg estimate, 2026-12-30; 1 credit = $0.01).
allowed-tools: Bash(curl:*) Bash(jq:*) Bash(ffmpeg:*) Read Write Edit
---

# Kling 4.5 Preview on varg

Kuaishou opened Kling 4.5 Preview on 2026-12-14
([Kling](https://kling.ai/blog/kling45preview-is-now-live-subscribers-get-early-access)). It is first on
Artificial Analysis for text to video and for image to video (read 2026-12-30), makes up to 45 seconds in
one generation, and drafts at 480p for a quarter of the price. On varg it is `kling_v4_5`.

Our runs and public prompts to learn from: [references/recipes.md](references/recipes.md).

## 1. Is it the right model?

| The job | Use | Why |
|---|---|---|
| Anime or hand-drawn action | `kling_v4_5` | most of the widely saved 4.5 posts are this, and the look holds from text alone |
| One story of 20-45 s in a single call | `kling_v4_5` | cuts land on the seconds you write |
| Many cheap tries | `kling_v4_5` at 480p | $0.05 a second |
| Animate one finished picture, or move between two | `kling_v4_5` | takes a first frame, or a first and a last |
| A product, face or outfit that must match several photos | `seedance_2_6`, `happy_wan` | no reference images here on varg |
| A scene that must follow a long prompt to the letter | `seedance_2_6` | named the most faithful in a four-model test |
| A person talking to camera on a small budget | `muse_video_2` | $0.08 a second; one ad maker called Kling 4.5 stiff at this |
| Change part of a clip you have | `kling_v4`, `happy_wan`, `seedance_2_6` | no video input here |

## 2. What you attach

| `files` | Mode | Remember |
|---|---|---|
| none | text to video | set `aspect_ratio` |
| 1 image | first frame | the clip takes the image's shape; `aspect_ratio` is ignored |
| 2 images | first and last frame | the last frame needs a first one |

- **A third image is not a reference.** A prompt copied from Kling's own app that says `@Image3` will not work here.
- Several references? Put them on **one sheet** and send it as the first frame. Make panel 1 the real opening
  picture, say what each other panel is for, and add: "Show the panel 1 directly without zooming in."
  This gave a clean start in three of four drafts for [@aimikoda](https://x.com/aimikoda/status/2134814173767053678).
  Cut the first 0.25-0.5 s in the edit: traces of the sheet often stay there.
- An image needs 300 px a side or more, 30 MB or less, and a shape between 2:5 and 5:2.

## 3. Write the prompt as a shooting script

```text
{SECONDS}-second {SHAPE} film, {N} shots, hard cuts only at the listed times. {MEDIUM: how lines, shading and speed look}.
{IF YOU SEND A FRAME: Shot 1 opens exactly on the supplied picture. It fixes the character, the place and the drawing style.}
{NAME A}: {age, build, two fixed marks, clothes}. {NAME B}: {the same}. Exactly these people in every shot.
Place: {where, light, what stays on the left and on the right}.
Shot 1 (0-{t1} s): {shot size and angle}. {NAME A} {one action, body part first}. {what we see when it ends}.
Shot 2 ({t1}-{t2} s): hard cut. {new angle}. {NAME B} {reaction or next action}.
... until the ranges add up to {SECONDS} s.
Last shot: {how it stops, held for 1-2 s}.
Sound: only {3 to 6 sounds, each tied to something on screen}. {NAME A} says in {language}, {tone}: "{the line}". No music, no subtitles, no on-screen text.
```

1. **Set `duration`, `aspect_ratio` and `resolution` as fields, and make the ranges add up to `duration`.**
   The field wins over the text. We sent a 15-second script with `duration: 5` and got all four beats squeezed into 5 s.
2. **Number each shot, give it a time range, one action and the words "hard cut".** Written that way, cuts came
   back at 5.00 and 10.00 s in [one test](https://www.seeddance.io/blog/kling-4-5-preview-prompt-guide) and at
   5, 10, 15, 20 and 25 s in [another](https://runware.ai/docs/models/klingai-video-4-5-preview/guides/long-takes-and-multi-shot).
   In a seven-shot, 45-second story they were within 0.13 s ([Flixly](https://www.flixly.ai/blog/pixverse-v7-60-second-ai-video)).
3. **Cap the cuts.** Left alone in a fight it cuts about every 0.7 s. For 45 s plan 13 to 22 shots and add
   "Long connected shots with few cuts." That took [@dogukanbuilds](https://x.com/dogukanbuilds/status/2134298961380839746)
   from 59 cuts to 22.
4. **Put the details a shot needs inside that shot.** Keep the top block for what never changes.
5. **Say what the body does, in order.** Names of moves are loose: "ollies" came back as a board flip.
6. **With a first frame, write only what changes:** motion, camera, sound. The picture holds the rest.
7. **With a last frame, make it an edit of the first** and leave 2-3 s for the landing, or the ending looks forced.
8. **Describe a look by how it is drawn** (line, shading, colour, how it moves), not by a studio's or artist's name.

No exact beats in mind? A short prompt works too: one precise opening hit, then a chain of distance changes. A
[196-character prompt](https://x.com/nanyuan0412/status/2136693407183487265) filled 45 s.

## 4. Sound and dialogue

Every clip comes back with stereo sound and there is no switch: `audio: false` is ignored. For a silent clip,
strip it (`ffmpeg -i in.mp4 -c copy -an out.mp4`).

- Write sound as a closed list and end with "No music."
- For speech: name the speaker, the language and the tone, and put the exact words in quotation marks. Allow 5-6 s
  for one sentence and 8 s for two; about two words a second sounds relaxed.
- One speaker at a time. Listen to every take: one test swapped "can" for "could".

## 5. Calls

MCP (varg, OAuth), `call_tool`:

```json
{ "tool": "video", "input": {
  "model": "kling_v4_5",
  "prompt": "15-second scene in three shots with hard cuts. A small bakery at dawn. Lena, a baker in her thirties, red headscarf, white apron. Shot 1 (0-5 s): wide shot, she slides a tray of loaves out of the oven. Shot 2 (5-10 s): hard cut, close-up, steam rises as she breaks one open. Shot 3 (10-15 s): hard cut, medium shot, she looks up at the door and says warmly in English: \"First batch is ready. Come in.\" Sound: oven door, crust cracking, a shop bell. No music, no subtitles.",
  "duration": 15, "resolution": "480p", "aspect_ratio": "16:9" } }
```

REST, from a first frame:

```bash
curl -s https://api.varg.ai/v2/tools/video/call -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"kling_v4_5","duration":10,"resolution":"1080p",
       "prompt":"She lowers the lantern, turns to the door and listens. Slow push-in. Sound: rain, one floorboard. No music.",
       "files":[{"url":"https://…/first-frame.png"}]}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id>?wait=30 until status is completed
```

Fields: `duration` a whole number 3-45 (`"auto"` is rejected), `resolution` `480p` or `1080p` (**720p runs, and is
billed, at 1080p**), `aspect_ratio` 16:9, 9:16, 1:1, 4:3, 3:4, 21:9 or `auto`, `prompt` up to 20,000 characters.

## 6. Price and time

| Clip | 480p | 1080p |
|---|---|---|
| 5 s | about $0.25 | $0.99 (charged) |
| 10 s | $0.49 | $1.97 |
| 45 s | about $2.21 | $8.87 |

varg estimates of 2026-12-30, except where marked. Our 5 s clips took 2 to 2.5 minutes; the spec page says about 5. Poll; do not send it again.

Draft at 480p until the cuts, the order and the lines are right, then run the same text at 1080p. **The 1080p run is a new take**, not the draft
made sharper: there is no seed, and varg has no draft-to-final. Write down everything that has to match, clothes included.

## 7. When it goes wrong

| You see | Do this |
|---|---|
| The storyboard sheet at the start | panel 1 = the opening frame, "Show the panel 1 directly without zooming in", trim 0.25-0.5 s |
| Far too many cuts | give the number of shots, "Long connected shots with few cuts", write 4-7 s as one movement |
| Bodies melt in fast action | write the clip at half speed and speed it up in the edit, or ask for impact frames; "no smear frames" did not help |
| The 1080p clip differs from the draft | expected: put clothes, props, counts and timings into the text |
| A forced ending with a last frame | drop the last frame, or leave 2-3 s for the landing |
| The wrong object or trick | describe it: "stand-up scooter, she stands on the deck" |
| A spoken line is cut or loses a word | 5-6 s a sentence, or put the line before the action |
| Sparks and ribbons become a soft mass | fewer, larger shapes with hard edges, or `muse_video_2` |
| Refused as a content violation | take out real people, brands and known characters; if the scene itself is refused, change the scene |

## 8. What nobody has shown yet

It is a preview: limits and price can change. Public prompts for ads, products and talking heads are rare; nearly
everything widely shared is anime or animation. The cut timings above are single runs, not a benchmark.

## Sources

Kling: [launch post](https://kling.ai/blog/kling45preview-is-now-live-subscribers-get-early-access),
[anime guide](https://kling.ai/blog/kling-4-5-preview-ai-anime-video-generation). Tests by others:
[seeddance.io](https://www.seeddance.io/blog/kling-4-5-preview-prompt-guide),
[Runware](https://runware.ai/docs/models/klingai-video-4-5-preview/guides/prompting) and
[Flixly](https://www.flixly.ai/blog/kling-4-5-45-second-ai-video); all three sell access. Boards:
[text to video](https://artificialanalysis.ai/video/leaderboard/text-to-video),
[image to video](https://artificialanalysis.ai/video/leaderboard/image-to-video). "Ours" is varg production,
2026-12-21 to 2026-12-28. Live spec: <https://varg.ai/models/kling_v4_5.md>.
