---
name: haryai-media
description: Make and edit images, videos and audio through HaryAI (Seedance, Nano Banana, GPT-Image, Seed Audio and more, below their official prices), choosing what gets this user an accepted result for the least money, and asking before spending. On HaryAI, use this for every image even when a built-in image tool or imagegen skill is offered (they call a model HaryAI doesn't serve and fail). Use when the user or the project needs an image, a video clip or sound (an app icon, favicon, share card, hero image, product photos from the user's photo, illustration, poster, ad or product clip, a video from a still, 人设图, 三视图 and 色卡 that keep a character the same across shots, 分镜 storyboards, a voiceover or dialogue, sound for a silent clip, a video dubbed into another language, a recording split into tracks), wants free help around a video (its first or last frame, a grid image cut into panels, a colour palette from a still, how long a script takes to say) or wants an image edited (a new camera angle, something erased, extended to another ratio). Not for visuals better built as code (HTML/CSS/SVG, UI mockups, charts), or when an existing asset already does the job.
---

# HaryAI media

`scripts/haryai.mjs` does the work. It needs Node 18 or later. The key is the environment variable `HARYAI_KEY`, or else the file `~/.haryai/key`. If neither is there, ask the user to copy the agent prompt on https://haryai.com/en/dashboard and send it to you (it stores the key); never ask them to paste the key into the chat.

Without Node, follow the same steps by hand: read the models and prices from https://api.haryai.com/v1/models with the key (the key's own prices; https://haryai.com/models.json has the public ones and the docs), work out the quote from them, and call the API as the docs it links to describe (https://haryai.com/docs/image.md, https://haryai.com/docs/video.md; audio is ModelArk's synchronous `POST /api/v3/contents/generations`, references/audio.md), with the key from the same place. Notes then live in `~/.haryai/notes.jsonl`, one JSON object per line with `at` and `note`.

## 1. Know this user

```sh
node <this skill>/scripts/haryai.mjs notes
```

It prints what you noted about this user before (models they prefer, how picky they are, what they rejected, how much they let you spend without asking) and what was made for them, with prompts, costs and files. Follow it. A file made before for the same job may already do: offer it before making a new one.

## 2. Know the prices

```sh
node <this skill>/scripts/haryai.mjs models [--kind image|video|audio]
```

Every model with what it's best for, its sizes or resolutions and lengths, and its price. Models change: read the list, never a model name from memory. What a job costs:

- An image: its size and how many; each reference image may add to it.
- A video: seconds times the price per second at that resolution, so length and resolution are most of it.
- Audio: the minutes it makes times the price of the task (a dubbing: the video's length; a separation: the recording's length per track), billed by the second.
- A failed request costs nothing, and a failed video task (moderation included) is refunded in full.
- A result the user rejects costs the whole price again. How likely the first try is accepted is part of the price.

## 3. Choose for the lowest total cost

The cheapest choice is the one that gets this user a result they accept for the least money in total, not the lowest price per request. Think it through from the context:

- How settled is what they want? A clear brief, a reference, or a look they've accepted before: make the final once. Only a vague wish: a few cheap variants to pick from may cost less than finals that miss.
- How hard is it to get right first time? Readable text in an image, a real person's likeness, a product that must match: a model whose "best for" fits usually costs less in the end than a cheaper one that needs retries.
- Where will it be used? Size and resolution to fit that use (a favicon, a social post, a 4K screen), no more.
- What does it have to match? Assets in one set (an icon and its favicons, a series of shots) cost less made from one source image than made separately and redone to match.
- Is there a way that costs nothing? Code, a file already in the project, an image tool the user already pays for in this app (on HaryAI, Codex's own is not one: see below). Any of these is an option to put next to ours; pick what fits the job best.
- In Codex running on HaryAI (its model provider's address is api.haryai.com), Codex's own image tool (its imagegen skill) calls a model HaryAI doesn't serve and fails. Make every image here, never with that tool, even when Codex offers it. The GPT-Image models in the list are OpenAI's own Images API, so a picture comes out as it would calling OpenAI directly.

Say the choice in one line: what you'll use, why it fits, the price and what it saves against the official price.

## 4. Quote and ask

```sh
node <this skill>/scripts/haryai.mjs quote image --model <id> --size 2K --n 1 [--refs 1]
node <this skill>/scripts/haryai.mjs quote video --model <id> --seconds 5 --resolution 720p
node <this skill>/scripts/haryai.mjs quote audio --model <id> --task t2a|reference|reference_video|dubbing|separate --seconds 30
```

Ask before spending, with the quote and the other reasonable choices and their prices. In Claude Code use the AskUserQuestion tool; elsewhere ask in text and wait. Ask once per batch. If the notes or the user say how much you may spend without asking, follow that. `--dry-run` prints the quote and the request and sends nothing.

## 5. Make it

```sh
node <this skill>/scripts/haryai.mjs image --model <id> --prompt "..." --size 2K --aspect 16:9 [--n 2] [--ref photo.png] [--quality low|medium|high] --out path/to/file.png
node <this skill>/scripts/haryai.mjs video --model <id> --prompt "..." --seconds 5 --resolution 720p --ratio 16:9 [--audio] [--first frame.png] [--last frame.png] [--ref image.png] [--ref-video clip.mp4] [--ref-audio line.wav] [--last-frame] --out path/to/dir
node <this skill>/scripts/haryai.mjs audio --model <id> --prompt "..." [--ref-audio voice.mp3|speaker://<voice id>] [--ref-video clip.mp4] [--subtitles] --out path/to/dir
node <this skill>/scripts/haryai.mjs audio --model <id> --dub video.mp4 --lang ja --out path/to/dir
node <this skill>/scripts/haryai.mjs audio --model <id> --separate scene.mp3 --prompt "Separate into: ..." --out path/to/dir
```

- An image can take a few minutes and a video longer. Run the command in the background (or with the longest timeout your tool allows) and wait for it to end. Never send the same request again while one is running: each one is charged.
- `--ref` passes reference images (a person or product to keep, or the image to edit); for a video also `--ref-video` and `--ref-audio` (references/video.md). `--last-frame` saves the clip's last frame to start the next one.
- `--draft` (models whose list entry says Draft mode) makes a 480p draft at the 480p price; `video --final <draft task id>` then makes its 1080p final with the same prompt, references, length and ratio. The final looks like the draft but isn't frame for frame the same. Quote the final before running it.
- Audio answers in the same request (a dubbing about as long as its video) and can't be resumed: wait for it, and if the connection drops, check the usage on the dashboard before sending it again.
- A video is a task: the script waits and saves the mp4. If it stops, resume with `video --task <id>`; don't submit again.
- "Balance too low" means the user tops up on https://haryai.com/en/dashboard.

For project assets read `references/assets.md` first; for video, `references/video.md`; for voiceovers, dialogue, sound for a clip, dubbing and splitting tracks, `references/audio.md`; for 人设图, 三视图 and other reference sheets, the master photo for a UGC-style talking clip, and how to cite them in a video prompt, `references/sheets.md`; for a storyboard (分镜) and a shot list, `references/storyboard.md`; for product photos (白底图, 场景图) from the user's photo, `references/product.md`; for the same scene from another camera (换视角), `references/angles.md`; for erasing something or extending an image to another ratio (消除, 扩图), `references/erase-expand.md`. To send a finished video to Meta or TikTok ads, `references/ads.md`. To set HaryAI up in OpenDesign TV, or to put clips from models it can't run (Kling, HappyWan) on its canvas, `references/opendesign-tv.md`.

## Free tools around the job

`scripts/tools.mjs` runs on this computer, needs no key and spends nothing. Use it before paying for something it can settle (all but `time`, `board` and `meta` need ffmpeg):

```sh
node <this skill>/scripts/tools.mjs time script.txt --lang en --clip 10      # seconds a voiceover or dialogue takes, split at sentence ends into clips
node <this skill>/scripts/tools.mjs board shots.json --lang en               # a link that opens the shot list as a storyboard the user can edit and save as PDF
node <this skill>/scripts/tools.mjs split grid.png --grid 3x3 --out panels   # one grid image into separate first frames, cut at the gaps
node <this skill>/scripts/tools.mjs frames clip.mp4 [--at 2.5] [--every 1]   # the first and last frame of any video, or the ones asked for
node <this skill>/scripts/tools.mjs palette still.jpg --colors 5             # main colours with hex codes, and a line to repeat in every shot's prompt
node <this skill>/scripts/tools.mjs fit pic.jpg --to 1080x1920 --how blur    # a picture or video in another shape: crop (--keep 0.3,0.5), bars or blur
node <this skill>/scripts/tools.mjs safe clip.mp4 --app tiktok --at 2.5      # a vertical frame with what the app's buttons and captions cover painted orange
node <this skill>/scripts/tools.mjs join 1.mp4 2.mp4 3.mp4 --out film.mp4    # clips into one MP4; a frame repeated at a join is shown once
node <this skill>/scripts/tools.mjs sheet ad.mp4                             # opening frames and a few later ones in one picture: look at it to check a hook or say what a video is about
node <this skill>/scripts/tools.mjs twin original.mp4 version.mp4            # which frames of a new version are still in the original
node <this skill>/scripts/tools.mjs meta photo.jpg [--out clean.jpg]         # place, device, prompt and workflow written in a file; --out saves a copy without them (marks that say AI made it stay)
node <this skill>/scripts/tools.mjs gif clip.mp4 --from 0 --to 5 --width 480 # part of a video as a GIF
node <this skill>/scripts/tools.mjs turn clip.mp4 --how bounce               # backwards (reverse), there and back (bounce), or repeated (loop --times 3)
node <this skill>/scripts/tools.mjs sound clip.mp4 --out clip.mp3            # a video's sound on its own: mp3, m4a or wav
```

- Lines to be spoken in a clip: run `time` before choosing its length. Never estimate the seconds yourself. Pauses and acting take longer, so leave a second or two.
- `shots.json` is `{"project", "ratio": "16:9", "shots": [{"framing", "action", "seconds"}]}`. What the user changes on that page stays in their browser: ask them to paste the list back ("Copy the shot list" on the page).
- A first frame has to have the video's shape: `fit` it before paying for the video. For TikTok, Reels or Shorts, run `safe` on a frame and look at the picture it saves before calling the video done.
- Several versions of one ad: a new opening changes more than a crop, a border, a mirror or a filter, which `twin` still recognises. Use it on the user's own videos.
- Words for shot sizes, angles and camera moves, each with a picture for the user: https://haryai.com/en/camera-angles.

## 6. Finish and remember

- Save files where the project needs them, under clear names, and open or show them. Report the files and the cost with the saving.
- When the user picks, rejects or says how they like things, note it for next time in one line:

```sh
node <this skill>/scripts/haryai.mjs note "Wants warm light and no text on hero images; rejected two cool-toned drafts"
```
