---
name: resize-video-for-every-format
description: 'Takes one finished video and returns it in 9:16, 4:5, 1:1 and 16:9, one file for each, with the person
  or product kept in the frame and no words cut off. Use when: One finished video has to run in places with another
  shape, such as a wide film as a Reel, a TikTok or a feed post. A plain cut out of the middle loses the person,
  the product or a caption. Asked for as "I need this in 9:16, 1:1 and 4:5.", "Necesito este video en 9:16, 1:1
  y 4:5.". Not for: a picture in other shapes; a smaller file for email or WhatsApp; a shorter or longer video;
  a cut to an exact box that the person names in pixels.'
---

# Resize a video for every format

Takes one finished video and returns it in 9:16, 4:5, 1:1 and 16:9, one file for each, with the person or product kept in the frame and no words cut off.

Not for:
- A picture in other shapes: use the free resizer at https://openclips.ai/tools/ad-aspect-ratio-resizer, because this takes films only.
- A smaller file for email or WhatsApp: use edit-video-file with `--do compress`, because this changes the shape and not the weight.
- A shorter or longer video: use edit-video-file with `--do trim` to shorten it, or extend-video to add seconds, because this keeps the length.
- A cut to an exact box that the person names in pixels: use ffmpeg with its crop filter, because this chooses the place itself.

## Which way
- **A shell:** use the command. It works on this computer, costs nothing, needs no key, no account and no yes, and sends no file away.
- **No shell:** use the hosted server at `https://mcp.openclips.ai`. There it costs credits, so show the price that comes back and wait for the person's yes.

**Tell the person this with the file:** The command chose the frame by itself. Look at each file once, and where it stands wrong, name the place with `--focus`. It costs nothing.

## The command
```bash
openclips resize-video-for-every-format --input clip.mp4 --formats "9:16, 1:1, 4:5"
```

When `openclips` is not found, or does not know `resize-video-for-every-format` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov`, `webm` (needed) | The finished video, in any shape. |
| `--formats` | text (`all` when left out) | The shapes that are needed, with commas between, such as "9:16, 1:1, 4:5". Known are 9:16, 4:5, 1:1 and 16:9. All means every one but the video's own. |
| `--fit` | `auto`, `crop`, `whole` (`auto` when left out) | Auto fills the frame, and shows more of the picture over a soft ground in the shots where words, a product or two people would be cut. Crop always fills the frame. Whole shows the whole picture everywhere. |
| `--focus` | text (`auto` when left out) | Where the frame stands when it chose wrong. One place for the whole video, such as right or 30%, or one for each shot by a second in it, such as "0=left, 4.5=70%". Left and right count where the picture is cut at the sides, top and bottom where it is cut above and below, and center or a share for both. The frame is then filled in those shots. |
| `--output` | a path | The folder for the files. It has to exist. Without it, they lie beside the original. |

You get: One MP4 for each format, 1080 x 1920, 1080 x 1350, 1080 x 1080 or 1920 x 1080 pixels, with the video's own length, frames and sound. It is called clip-9x16.mp4, clip-4x5.mp4, clip-1x1.mp4 and clip-16x9.mp4 for a clip.mp4, unless `--output` names it.

Exit code 0: the finished files are there. 1: it stopped, and `errors` says what to change. 3: it is still at work, so make the same call again.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The video is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "video", "label": "The video to resize", "accept": "video"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id of the video.
2. `preview_cost`: Once for each format, before anything is paid. Send `{"workspace_id": 1234, "family": "media_tools_reframe", "body": {"creativeId": 5678, "aspectRatio": "9:16", "fit": "fill", "follow": true}}`. Gives: tokenCost for one format. Show the sum for all of them and wait for one yes to it.
3. `reframe_media`: After the yes, once for each format. Send `{"workspace_id": 1234, "creativeId": 5678, "aspectRatio": "9:16", "fit": "fill", "follow": true, "expectedCredits": 10}`. Gives: The id of the new video and a job for wait_for_job. Where words or a product would be cut, send fit blur and leave follow out. That has another price, so ask preview_cost for it first. Then `wait_for_job`: Until each one is done. Send `{"workspace_id": 1234, "job": "<job>", "waitS": 20}`. Gives: The link to the finished video.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

The hosted route costs credits for each format and makes one format in a call. With follow it keeps a person in the frame, also one who walks or rides by, much as the command does. But it uses one way for the whole video: it fills the frame, or it shows everything over a blurred copy. It does not look for words that would be cut, and does not decide shot by shot. The command does both, for nothing, on the person's computer.

## Look before you hand it over
- Look at a few frames of each file before you hand it over. The answer says for each format and shot what was done and why, and `measured` has the seconds of every shot.
- When something important stands outside the frame, make the same call with `--formats` for that one format and `--focus` for that one shot. It costs nothing, so ask for no price and no yes.
- Ask which formats are needed only when the person named none and four files would be too many. Otherwise make them.
- It takes about five times as long as a video in 1080p, and three times that for one in 4K. After 100 seconds the call answers that it is still at work. Make the same call again.
- When a wide video becomes upright, two thirds of its width have to go. The frame follows whoever is in front, so what happens at the other side is not seen.
- Where words, a wide product or two people need more room, the picture stands smaller and the space beside it goes on in the colors of its own edge. The command says in which shots.
- It finds words that lie still on the picture or belong to the thing in front, faces, and what stands in front. It cannot know that a small thing at the edge matters to you. Name the place then.
- A sign in the background counts as words when nothing in the shot moves.
- When words and a wide product fill a wide film, the upright version shows it small. That is honest, and seldom pretty. A film that was made for upright is better then.
- A video has at most ten minutes in 1080p, and two and a half in 4K.
- The picture is enlarged when the video is small. From 1280 x 720 pixels an upright film comes out soft, and the command says how much it was enlarged.
- Black bars and lines at the edges of the video are taken off. HDR videos come back in standard colors. A video with an uneven rate, as phones film it, comes back even, with its length and sound. Slow motion above 60 pictures a second loses some of them there, and the command says how many.

## When something stops
- **The answer says running:** The computer is still at work. Make the same call again. It costs nothing.
- **The person or the product is not in the frame:** Name the place for that shot with `--focus`, by a second in it, and make only that format again.
- **The picture stands smaller and the person wants it to fill the frame:** Run the command from `also`, with `--fit crop`. Say what is cut off then.
- **The file is longer than the command takes:** Give a shorter part of it.
- **The folder of `--output` does not exist:** Make it, then make the same call again.
