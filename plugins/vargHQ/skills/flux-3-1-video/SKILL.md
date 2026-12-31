---
name: flux-3-1-video
description: >-
  Guide to Black Forest Labs' FLUX 3.1 Video on varg (flux_3_1_video and flux_3_1_video_fast):
  5-20 second clips with sound, one shot built from up to 8 references (photos of a person, product
  and place, a video for motion or camera, a voice or song), swapping a person or background in a
  clip you have, Quality or Fast, the role line each reference needs, why "no music" fails and what
  works, a table of failures with their fixes, when Kling 4.5, Seedance 2.6 or PixVerse V7 is the
  better pick, measured prices and times, and the exact varg MCP and REST calls. Use when someone
  asks for FLUX 3.1 Video, FLUX video from reference images, motion or camera transfer from a video,
  replacing the person or background in a clip, the fastest AI video model, or how to prompt, price or
  debug FLUX 3.1 Video. Not for stills (flux-3-1-image) or FLUX 3 (flux_3).
license: MIT
metadata:
  author: vargHQ
  version: "1.0.0"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-flux-3-1-video
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). A second of 720p video costs 12 credits, 13 with references; Fast costs
  10 and 11 (varg spec, 2026-12-30; 1 credit = $0.01).
allowed-tools: Bash(curl:*) Bash(jq:*) Bash(ffmpeg:*) Read Write Edit
---

# FLUX 3.1 Video on varg

Black Forest Labs released FLUX 3.1 Video on 2026-12-09 ([@bfl_ai](https://x.com/bfl_ai/status/2130707248989307321)). Its strength is one short
shot built from several references, and speed: our 8 s clip on Fast came back in 26 s. On varg it is `flux_3_1_video` (Quality) and `flux_3_1_video_fast`.

Our runs, word for word: [references/recipes.md](references/recipes.md).

## 1. Is it the right model?

| The job | Use | Why |
|---|---|---|
| A known person, product and place in one new shot | `flux_3_1_video` | first on Design Arena's multi-image board at launch |
| Motion or a camera move taken from a video | `flux_3_1_video` | the source seconds are not billed |
| Swap a person, product or background in a clip up to 20 s | `flux_3_1_video` | in a tested swap the pose matched at every quarter second |
| Many quick tries | `flux_3_1_video_fast` | $0.10 a second, 13-50 s a clip in most tests |
| Play a given song or voice inside the clip | `flux_3_1_video` | an audio reference replaces the invented sound |
| Text to video for looks alone | `kling_v4_5`, `seedance_2_6` | FLUX 3.1 (Quality) is 25th for text to video and 27th for image to video on Artificial Analysis |
| Longer than 20 s | `pixverse_v7` (60 s), `kling_v4_5` (45 s) | FLUX stops at 20 s |
| An exact last frame | `kling_v4_5`, `omni_flash_1_2` | FLUX has no end frame |
| A clip that must have no music | `pixverse_v7` | FLUX always makes sound and often adds music |

**Quality or Fast?** Same prompt, same inputs. Fast blurs lettering, clasps, skin and hair when references are involved, and costs 2 cents a second less.
Test the wording on Fast, then run Quality for anything with a label or a face you will keep. That is a new take, not a sharper copy: there is no seed.

## 2. What you attach

| `files` | Mode | Remember |
|---|---|---|
| none | text to video | set `aspect_ratio` |
| 1 image | first frame | to use one image as a reference, set `model` to `fal:blackforestlabs/flux-3.1/reference-to-video` |
| 2+ images, or any video or audio | references | 8 in total, all types together |

- Write "image 1", "video 1", "audio 1" in plain words. Each type is counted on its own, in the order of `files`.
- A start frame and references cannot go together.
- Only the first 20 s of a video or audio reference are used.

## 3. Write the prompt: a role line for each reference, then one scene

```text
Image 1 is {the person}: keep {face, hair, outfit}. Image 2 is {the product}: keep {shape, color, label}. Image 3 is {the place}: keep {fixed landmarks}.
A {N}-second scene in {place}. {Person} {action 1}, {action 2}, then {action 3}.
Camera: {shot size}, {one move}. One shot, no cuts. Light: {light}.
Sound: {sound 1}, {sound 2}. {Person} says: "{line, about 2 words a second}" No subtitles, no on-screen text.
```

60-130 words are enough for 5-8 s.

1. **Say what each reference is, what to keep, and what to ignore.** "Video 1 is the movement only, not its person, clothing or room." Without that the
   dancer's trousers end up on your character.
2. **Start with three references: who, what, where.** The same scene with five and eight images brought an unasked camera swing and a changed bottle lid
   ([OpenArt](https://openart.ai/blog/flux-3-1-video-multiple-references/)).
3. **One short shot of 5-8 s per generation.** A 20 s "single shot" cut by itself at 5.7 s. Join shots in the edit, or use the last frame of one as the first frame of the next.
4. **For an edit, the lock comes first and the single change second:** "Keep video 1's camera, framing, lighting, and timing unchanged. Replace the man
   with a grey alien." Match `duration` and `aspect_ratio` to the clip.
5. **Trim a motion clip to the clean part.** Its wobbles are copied too, and the shortest output is 5 s: a 4 s source gets an invented last second.
6. **Leave clothes out of the text if the outfit should come from the picture.** Words win over pictures.
7. **Ask for a push-in, a slide or a locked camera.** A requested orbit came back as a push-in; for an orbit, supply a video with the orbit in it.
8. **Keep a product closed and still.** Lids and caps change under a hand.
9. **If you need cuts, give ranges that add up, with a second of slack:** cuts asked at 3, 6 and 9 s came at 2.5, 5.0 and 8.5 s.

## 4. Sound

Sound is always on; `audio: false` is ignored.

- "No music" alone fails often: in one test five of seven clips had music anyway. **Name the sounds you want**, listen to every clip, and replace the track in the edit when music is not allowed.
- "Use audio 1 as the soundtrack" or "lip-sync to audio 1" plays the recording. "Same voice as audio 1", plus a new quoted line, clones the voice. Use only a voice you have permission for.
- Two spoken words a second. Longer lines are rushed, much shorter ones get extra words.

## 5. Calls

MCP (varg, OAuth), `call_tool`:

```json
{ "tool": "video", "input": {
  "model": "flux_3_1_video",
  "prompt": "Image 1 is the potter: keep her face, hair and apron. Image 2 is the blue vase. Image 3 is the workshop. She lifts the vase from the bench, turns it once toward the window light and sets it down. Medium shot, slow push-in. One shot, no cuts. Sound: clay on wood, a distant radio hum, birds outside. No on-screen text.",
  "files": [{"url": "https://…/potter.jpg"}, {"url": "https://…/vase.jpg"}, {"url": "https://…/workshop.jpg"}],
  "duration": 6, "resolution": "720p", "aspect_ratio": "16:9" } }
```

REST, a swap in an existing clip:

```bash
curl -s https://api.varg.ai/v2/tools/video/call -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"flux_3_1_video","duration":8,"resolution":"720p","aspect_ratio":"16:9",
       "prompt":"Keep video 1'"'"'s camera, framing, lighting, and timing unchanged. Replace the man with the robot from image 1. Sound: footsteps, wind.",
       "files":[{"url":"https://…/clip.mp4","media_type":"video/mp4"},{"url":"https://…/robot.png","media_type":"image/png"}]}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id>?wait=30 until status is completed
```

Fields: `duration` 5-20 (default 5), `resolution` `720p` / `1080p` / `4k`, `aspect_ratio` 21:9, 2:1, 16:9, 4:3, 1:1, 3:4, 9:16, 9:21 or `auto`, `prompt` up to 20,000 characters.

## 6. Price and time

| Per second | 720p | 1080p | 1440p | 4K |
|---|---|---|---|---|
| Quality | $0.12 | $0.22 | $0.28 | $0.41 |
| Quality with references | $0.13 | $0.23 | $0.30 | $0.44 |
| Fast | $0.10 | about $0.20 | see the estimate | see the estimate |

From varg's price list, 2026-12-30. Charged: 5 s on Quality $0.60, 5 s on Fast $0.50, 8 s on Fast $0.80 (26 s from request to file).

**Stay at 720p until the take is right.** 1080p, 1440p and 4K are the 720p video plus an upscaler: sharper, no new detail, and slower. 720p is 1280×704, not
1280×720, so scale or crop if the delivery size is exact.

## 7. When it goes wrong

| You see | Do this |
|---|---|
| Music you did not ask for | name the sounds you want, send your own audio as the only sound, or replace the track |
| A second clock, a second house | one picture per object; "the only clock in the scene is the one in image 2" |
| The camera swings and the place changes | drop side and back views, "static camera", back to three references |
| A long take cuts by itself | "Single continuous shot, no cuts", 5-8 s |
| The performer or room of the motion clip leaks in | "Video 1 is the motion only, not its person, clothing, or stage." |
| Lid, cap or bottle shape changes | product closed and still, one clear product image |
| Lettering smears | Quality instead of Fast, and a close-up of the label |
| An action you did not write, or a still end | more beats, or a shorter `duration`; see the recipes |
| HTTP 422 | a start frame or references, never both |

## 8. What nobody has shown yet

No published test has three or more speakers in one clip. Most comparisons come from sites that sell access, one try per setting. The vendor itself
names very long videos, prompts with many references and some action-heavy scenes as weak spots ([BFL](https://bfl.ai/blog/flux-3-1-video)).

## Sources

Black Forest Labs: [overview](https://docs.bfl.ml/flux_3_1/flux31_video_overview.md), [references](https://docs.bfl.ml/flux_3_1/flux31_video_references.md),
[prompt guide](https://docs.bfl.ml/guides/prompting_video_omni_reference.md). Tests by others: [OpenArt](https://openart.ai/blog/flux-3-1-video-multiple-references/),
[Veevid](https://veevid.ai/blog/flux-3-1-video-vs-happywan), [Runware](https://runware.ai/docs/models/bfl-flux-3-1-video/guides/fast-and-quality-modes). Boards:
Artificial Analysis, [text to video](https://artificialanalysis.ai/video/leaderboard/text-to-video) and [image to video](https://artificialanalysis.ai/video/leaderboard/image-to-video), with audio, read 2026-12-30.
"Ours" is varg production, 2026-12-21 and 2026-12-30. Live specs: <https://varg.ai/models/flux_3_1_video.md>, <https://varg.ai/models/flux_3_1_video_fast.md>.
