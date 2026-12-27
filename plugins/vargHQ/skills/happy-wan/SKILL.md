---
name: happy-wan
description: >-
  Guide to Alibaba's HappyWan video model on varg (happy_wan and happy_wan_prime): 45-second
  videos with sound in one generation, standard or Prime, which mode runs for which attachments
  (text, a first and last frame, up to 50 reference images and 10 audio clips, a video to edit),
  how to write the long timecoded prompts and reference bindings that worked on X in launch week,
  measured prices and times next to Seedance 2.5 and Kling 4, the exact varg MCP and REST calls,
  and the limits (no extend or reference videos on varg yet). Use when someone asks for HappyWan,
  Happy Wan, Black Falcon, Wan 4, Alibaba's new video model, a 45-second AI video in one take, a
  cheaper Seedance alternative, a video from many reference images, or how to prompt, price or
  edit with HappyWan. Not for Wan 3.0 (wan_3) or Happy Horse (happy_horse).
license: MIT
metadata:
  author: vargHQ
  version: "1.0.1"
  openclaw:
    requires:
      anyBins:
        - curl
    homepage: https://varg.ai/how-to/use-happywan
compatibility: >-
  Needs a VARG_API_KEY with curl (see the varg-ai skill) or the varg MCP connection
  (https://mcp.varg.ai/mcp). A second of video costs 5 / 10 / 20 credits at 480p / 720p / 1080p
  on happy_wan and 6.8 / 14 / 28 on happy_wan_prime (fal list price, measured 2026-12-07).
allowed-tools: Bash(curl:*) Bash(jq:*) Read Write Edit
---

# HappyWan on varg

Alibaba released HappyWan on 2026-12-07: "45-second complete stories in a single pass", "up to
70 omni-modal references", "precision editing with flexible control" and dialogue, music and
on-screen text "across dozens of languages and dialects"
([@HappyWanAI](https://x.com/HappyWanAI/status/2129968179116113926), 2.3M views on launch day).
Before launch it topped Higgsfield's video arena under the codename "Black Falcon"
([@higgsfield](https://x.com/higgsfield/status/2129964158141775933)); Alibaba published no
benchmark of its own. On varg it is `happy_wan` and `happy_wan_prime`, live since 2026-12-07.

The prompts people used in launch week, with our runs of them: [references/recipes.md](references/recipes.md). As a list with JSON: [vargHQ/awesome-happywan-prompts](https://github.com/vargHQ/awesome-happywan-prompts).

## 1. Standard or Prime

| | `happy_wan` | `happy_wan_prime` |
|---|---|---|
| Price per second at 480p / 720p / 1080p | 5 / 10 / 20 credits | 6.8 / 14 / 28 credits |
| A 10 s clip at 720p | $1.00 | $1.40 |
| A 45 s clip at 720p / 1080p | $4.50 / $9.00 | $6.30 / $12.60 |
| 10 s at 720p, request to file on varg | 390 s | 119 s |
| What testers said | cheaper; "didn't follow along" on one hard prompt | faster, better prompt adherence |

Prices are fal's list price with no markup. fal runs 50% off until 2026-12-14; varg charges the list
price. Times were measured on varg's production API on 2026-12-07/08 (launch week, queues were
long): Prime came back three times faster than standard on the same prompt. Use Prime when you are
iterating, standard for the final batch if you can wait.

Same prompt, 10 s at 720p (alley fight, below): Seedance 2.5 was $2.33 and 408 s, Kling 4 $1.57.
Testers on X split on quality: smoother motion and better physics than Seedance 2.5 in some tests,
weaker character consistency in others ([comparisons](references/recipes.md#comparisons)).

## 2. The mode follows what you attach

One model name, four routes. varg picks the route from the files in `files`:

| You send | Route | Notes |
|---|---|---|
| text only | text-to-video | 2-45 s, 21:9 to 9:16 |
| 1 image | image-to-video | the image is the first frame |
| 2 images | image-to-video | image 1 first frame, image 2 last frame |
| 3+ images, or images + audio | reference-to-video | up to 50 images and 10 audio clips; call them Image 1, Audio 1 in the prompt, in the order of `files` |
| a video (+ images/audio) | edit-video | the video is Video 1; the output is as long as the video |

Pin a route by its key when the automatic pick is wrong, for example one image as a reference
instead of a first frame: `"model": "fal:alibaba/happy-wan/prime/reference-to-video"`.

Fields: `prompt` (up to 25,000 characters), `duration` (2-45; `null` lets the model choose and
reserves 45 s, then charges what it made), `resolution` (480p / 720p / 1080p, default 720p),
`aspect_ratio` (21:9, 16:9, 4:3, 1:1, 3:4, 9:16, default: follow the input), `audio` (default on).

## 3. Write a 45-second prompt

Three shapes worked in launch week, from short to long:

1. **Logline + shot count + format.** "45-second disaster blockbuster… in fourteen hard cuts…, then
   drops to dead silence on a woman… whispering 'I love you'." One sentence can carry a whole
   piece ([@adilinthewild](https://x.com/adilinthewild/status/2129371182948569104)).
2. **One continuous take, described as a camera path.** "One continuous take with no cuts and no
   dialogue… the camera rises up the water, flies over its top and dives back down to…"
   ([@axultan](https://x.com/axultan/status/2129703982604185998)).
3. **A timecoded beat sheet.** One line per beat: `0-4 s:` camera, action, sound. The creators with
   the longest takes wrote dialogue and actions "to the second"
   ([@sarpstar](https://x.com/sarpstar/status/2130039577456857355)). These run 3,000-10,000
   characters; varg takes 25,000.

Always add a **sound line** (ambience, Foley, "no music" or the music you want) and, for speech, the
exact line in quotes and the shot it is spoken in. Close with what to exclude ("no subtitles, no
on-screen text, no extra characters").

## 4. Reference images: say what to take and what to ignore

The method from [@PJaccetturo](https://x.com/PJaccetturo/status/2129977577762894143) (583
bookmarks, the most-saved how-to of launch week):

1. Make the references first: one character sheet per person (front and side on a plain
   background), a location plate, the props, a lighting reference.
2. Bind every image in the prompt and limit it: `@Image1 - Death. Character appearance only.
   Ignore the grey background, split panels and the wooden staff.`
3. Direct actors with GOAL / OBSTACLE / TACTIC, not emotions.
4. Lock the geography (who is frame left, the 180-degree line) and give each shot one lens.
5. Run 2-4 takes of each shot and keep the best. At 720p a 10 s take is $1.00 (standard).

Our run of three references (a woman, a thermos with the word EMBER, a ramen stall) kept the face,
the label and the stall in all 8 seconds, and she spoke the quoted line: $1.12 on Prime, 143 s.

Heavy sets fail more: 27 images and 3 videos took four tries for one good take
([@adilinthewild](https://x.com/adilinthewild/status/2129704339107447293)). Start with 3-8.

## 5. Edit a video

Attach the video and say what changes: "Turn Video 1 into stop-motion claymation… Keep her pose,
her words and the timing." The source is billed too, so an edit costs twice the output seconds:
a 5 s edit at 720p was $1.02 on standard (363 s). Reference images and audio in the same call are
free.

## 6. Calls

MCP (varg, OAuth): `generate_video` with `model: "happy_wan_prime"` for text or one image;
`call_tool` for everything else:

```json
{ "tool": "video", "input": {
  "model": "happy_wan_prime",
  "prompt": "The woman in Image 1 pours tea from the thermos in Image 2 at the ramen stall in Image 3 and says: \"Warm enough?\" Rain on the awning. Slow push-in.",
  "files": [{"url": "https://…/woman.jpg"}, {"url": "https://…/thermos.jpg"}, {"url": "https://…/stall.jpg"}],
  "duration": 8, "resolution": "720p", "aspect_ratio": "16:9" } }
```

REST:

```bash
curl -s https://api.varg.ai/v2/video -H "Authorization: Bearer $VARG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"happy_wan","prompt":"…","duration":45,"resolution":"720p","aspect_ratio":"21:9"}'
# → {"job_id":"job_…"}; poll GET /v2/jobs/<job_id> until status is completed
```

Price the plan first: `estimate_cost` with every clip in `items` (a 45 s 1080p clip is $9.00 on
standard). A long clip takes 5-15 minutes in launch week, and one standard 45 s clip ran past 30
minutes (varg now waits up to 60); poll, do not resubmit. Prime is the safer pick for 45 s.

## 7. Not on varg yet, and known issues

- **Extend** and **reference videos** are not routed: fal bills the input video's seconds and varg
  cannot price them yet. Edit takes one video.
- **Frame rate.** The most repeated complaint on X was choppy, duplicated frames
  ([@PJaccetturo](https://x.com/PJaccetturo/status/2129989308711129321)). Measured with ffmpeg
  `mpdecimate` on our clips: text-to-video, image-to-video and edits had none (0 of 241 frames on
  standard and Prime), but two of our three reference-to-video clips (the 45 s lake, the 10 s
  wedding) repeated about a quarter of their frames, six every second (24.6% and 24.9%). Check
  reference clips before you use them; re-run or interpolate to 24 fps.
- **Violence is softened** (an elf torn in half became a rock,
  [@mann_hodge](https://x.com/mann_hodge/status/2130087817317343261)); stylised fights pass.
- **Voices** can sound like studio dubbing; model-written dialogue can sound stiff. Write the lines
  yourself.
- **varg's moderation** refused reference stills of a young girl as "nudity" (a false positive we
  logged); adult characters and an 11-year-old boy passed.

## Sources

Launch posts: [@HappyWanAI](https://x.com/HappyWanAI/status/2129968179116113926),
[@alibaba_cloud](https://x.com/alibaba_cloud/status/2129975796445970693),
[@fal](https://x.com/fal/status/2129968026179019229) (endpoints),
[@fal](https://x.com/fal/status/2129991908047065483) (Prime). Prices: fal model pages
`alibaba/happy-wan/*`, read 2026-12-07. Everything marked measured: varg production, 2026-12-07/08.
