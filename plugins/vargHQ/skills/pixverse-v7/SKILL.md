---
name: pixverse-v7
description: >-
  Guide to PixVerse V7 on varg (pixverse_v7): 3-60 second videos in one generation, 480p to 2K,
  sound as a free switch, up to 30 reference images and 5 audio clips, how to write the shot list
  with start times in brackets that it cuts to, what holds and what drifts after 28 seconds,
  readable labels on products, dialogue for two speakers, a table of failures with their fixes, when
  Kling 4.5, Seedance 2.6 or FLUX 3.1 Video is the better pick, measured prices, and the exact varg
  MCP and REST calls. Use when someone asks for PixVerse V7, a 60-second or one-minute AI video in
  one generation, a cheap long AI video, a timed product ad with readable text, a silent AI clip,
  or how to prompt, price or debug PixVerse V7. Not for PixVerse V6 (pixverse_v6_max).
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-pixverse-v7
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). A second of video costs about 3.6 credits at 480p, 7.1 at 720p, 14.2 at
  1080p and 26.6 at 2K, with or without sound (varg spec, 2026-12-30; 1 credit = $0.01).
allowed-tools: Bash(curl:*) Bash(jq:*) Bash(ffmpeg:*) Read Write Edit
---

# PixVerse V7 on varg

PixVerse released V7 on 2026-12-14 ([@PixVerse](https://x.com/PixVerse/status/2132648926906097676)). It makes up to
60 seconds in one generation, the longest on varg, at a low price per second, and it cuts to the times you write. It is fourth
on Artificial Analysis for text to video and third for image to video (read 2026-12-29 and 30). On varg it is `pixverse_v7`.

Our runs, word for word: [references/recipes.md](references/recipes.md).

## 1. Is it the right model?

| The job | Use | Why |
|---|---|---|
| A 15-30 s ad or how-to with a timed shot list | `pixverse_v7` | testers got cuts and lines on the second they asked for |
| A product close-up with lettering | `pixverse_v7` | labels stayed sharp in two separate tests |
| A cheap long draft | `pixverse_v7` at 480p | a full minute is about $2.13 |
| A silent clip | `pixverse_v7` | sound is off unless you ask for it |
| A fight or a stunt | `kling_v4_5`, `happy_wan` | V7's hits have little weight |
| Several people who must hit marks | `seedance_2_6` | here extras freeze or miss entrances |
| An ending on an exact picture | `kling_v4_5` | V7 has no last frame |
| Motion or camera copied from a video | `flux_3_1_video`, `seedance_2_6` | V7 takes no video on varg |

## 2. What you attach

| `files` | Mode | Remember |
|---|---|---|
| none | text to video | set `aspect_ratio` |
| 1 image | first frame | the clip takes the image's shape; ask only for things that are in the picture |
| 2-30 images, with up to 5 audio clips | references | write "image 1", "image 2" in the order of `files` |

- Give each image one job: person, product, place or look. For a look say "take only the style from image 3".
- Audio needs at least one image next to it.
- PixVerse's own `@name` tags do nothing here, because files arrive without names. Use "image 1".

## 3. Write a timed shot list

```text
{N} seconds, {K} shots, hard cuts only at the times given. Same {role} in every shot: {age, hair, clothes}. {Place}, {light}, {film look}.
[0.0s] Shot 1: {size}, {one action}.
[{t2}s] Shot 2: {size}, {one action}.
[{t3}s] Shot 3: {size}, {speaker} {look} and says: "{line}"
Sound: {effect} at {t}s, {effect} in shot {k}. No music. No subtitles, no on-screen text.
```

1. **Start every shot with its start time in brackets, to a tenth of a second.** An untimed reveal came at about 3.5 s; with
   `[6.0s]` it came at 6.0 s ([Runware](https://runware.ai/docs/models/pixverse-v7/guides/long-takes-and-multi-shot)).
2. **Put anything exact in the first 28 seconds.** In a one-minute test the first five cuts were within 0.05 s and the last four were
   off by 0.6 to 2 s ([Flixly](https://www.flixly.ai/blog/pixverse-v7-60-second-ai-video)). Make a late exact beat its own clip.
3. **One generation is not one take.** It cuts by default. For a single take write "one continuous shot, no cuts" and describe the
   phases of one camera move.
4. **For a full minute:** 8 to 10 shots of 4 to 7 s, a cast of one or two, one place, and a cause that leads from shot to shot.
5. **Fill the time.** A short action in a long clip leaves people standing. Our 8 s fight was over at 3.8 s.
6. **Fix each person once at the top** with things that do not change (glasses, apron), "the same in every shot", and change the framing at every cut.
7. **Give a label or sign its own close-up at a time,** and quote the exact words.
8. **If a clip loses the thread,** cut characters first, then camera moves, then merge beats. Do not add description.

## 4. Sound and dialogue

**Sound is off until you send `"audio": true`.** The price is the same.

- Speech is position, look and quoted line, in the order spoken: `[34.6s] Medium shot of the baker, she smiles and says: "You're early today."`
- Two speakers: add "They speak one at a time, and whoever is not speaking listens without moving their lips."
- Name effects with a time ("a light switch click at 0.8s"). "No music" was obeyed in two tests.
- Listen to a long clip to the end: one tester had the sound drop out in the middle.

## 5. Calls

MCP (varg, OAuth), `call_tool`:

```json
{ "tool": "video", "input": {
  "model": "pixverse_v7",
  "prompt": "20 seconds, 4 shots, hard cuts only at the times given. Same florist in every shot: a man in his fifties, grey beard, round glasses, dark blue apron. A small flower shop at opening time, soft morning light, realistic film look. [0.0s] Wide shot, he turns the door sign. [5.0s] Close-up, his hands cut a stem. [10.0s] Medium shot, he looks up and says: \"First bouquet of the day.\" [15.0s] Close-up of the finished bouquet on the counter. Sound: sign tapping glass at 0.8s, scissors in shot 2, a doorbell at 18.0s. No music, no on-screen text.",
  "duration": 20, "resolution": "480p", "aspect_ratio": "16:9", "audio": true } }
```

REST, with references:

```bash
curl -s https://api.varg.ai/v2/tools/video/call -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"pixverse_v7","duration":15,"resolution":"720p","aspect_ratio":"9:16","audio":true,
       "prompt":"15 seconds, 3 shots … The bottle from image 1 stands on the shelf from image 2 …",
       "files":[{"url":"https://…/bottle.png"},{"url":"https://…/shelf.jpg"}]}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id>?wait=30 until status is completed
```

Fields: `duration` 3-60 (default 5), `resolution` `480p` / `720p` / `1080p`, `aspect_ratio` 16:9, 4:3, 3:2, 21:9, 1:1, 9:16, 3:4, 2:3 or `auto`,
`audio` (default off), `prompt` up to 20,000 characters. 2K and a seed go through `"provider_options": {"fal": {"resolution": "2k", "seed": 7}}`.

## 6. Price and time

| Clip | 480p | 720p | 1080p | 2K |
|---|---|---|---|---|
| 5 s | $0.18 | $0.36 (charged) | about $0.71 | about $1.33 |
| 15 s | about $0.53 | about $1.07 | about $2.13 | about $4.00 |
| 60 s | about $2.13 | $4.27 | about $8.52 | about $15.98 |

From varg's price per second on 2026-12-30. Our 8 s clip at 720p was charged $0.57 and took 116 s from request to file.

Draft at 480p, approve the story and the late cuts, then run the final size and **check it again**: a higher resolution is a new video.

## 7. When it goes wrong

| You see | Do this |
|---|---|
| Late cuts come early or late | exact beats before 28 s, or a separate clip |
| The story breaks near the end | 45 s or less, or two clips with the same character line and a start image |
| No sound at all | send `"audio": true` |
| Extra jump cuts | "hard cuts only at the times given", or "one continuous shot, no cuts" |
| Someone freezes or appears from nowhere | one or two people per shot, or `seedance_2_6` |
| The clip stands still at the end | shorter `duration`, or more beats |
| Skin looks like a mask | soft light, medium shots, one reference photo |
| `@runner` is ignored | write "image 1" |

## 8. What nobody has shown yet

No public test shows 60 s at 2K with sound. How firmly "image 1" binds next to a named tag is untested. Most hands-on tests are by sites
that sell access, one run each, and much of the launch-week praise on X is campaign copy.

## Sources

PixVerse: [review page](https://pixverse.ai/en/blog/pixverse-v7-review), [60-second guide](https://pixverse.ai/en/blog/how-to-make-a-60-second-ai-video-with-pixverse-v7).
Tests by others: [Flixly](https://www.flixly.ai/blog/pixverse-v7-60-second-ai-video), [Unite.AI](https://www.unite.ai/pixverse-review),
[Runware](https://runware.ai/docs/models/pixverse-v7/guides/dialogue-and-audio), [Papiboom](https://papiboom.ai/guides/pixverse-v7-vs-happywan-vs-seedance-2-5).
Boards: [Artificial Analysis](https://artificialanalysis.ai/video/leaderboard/text-to-video). "Ours" is varg production, 2026-12-21 and 2026-12-30.
Live spec: <https://varg.ai/models/pixverse_v7.md>.
