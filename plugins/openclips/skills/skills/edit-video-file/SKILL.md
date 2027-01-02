---
name: edit-video-file
description: 'Takes a video file and returns it cut, joined with others, made smaller, without its sound, as a GIF,
  or only its sound as MP3, WAV or M4A. Use when: The sound of a video is needed as an MP3, WAV or M4A file. A video
  is too large for an email, a chat or a form, and has to fit in a size such as 10 MB. Only a part of a video should
  stay, or several parts one behind the other, cut on the exact frame. Several clips have to become one video, also
  when their sizes, their rates and their sound are different. A video should lose its sound, or become a GIF. Asked
  for as "Make this video smaller than 10 MB.", "Haz que este video pese menos de 10 MB.". Not for: another shape,
  such as 9:16 from a wide video; words on the picture as they are said; something in the picture changed, or more
  seconds than were filmed; a whole film made from filmed takes, with titles, music and pictures laid over the speech.'
---

# Edit a video file

Takes a video file and returns it cut, joined with others, made smaller, without its sound, as a GIF, or only its sound as MP3, WAV or M4A.

Not for:
- Another shape, such as 9:16 from a wide video: use resize-video-for-every-format, because it keeps the person, the product and the words in the frame. It costs nothing either.
- Words on the picture as they are said: use add-captions-to-video.
- Something in the picture changed, or more seconds than were filmed: use change-anything-in-a-video or extend-video, because this only works with what the file holds.
- A whole film made from filmed takes, with titles, music and pictures laid over the speech: use the openclips-video skill, because this does one plain job on a file.

## Which way
- **A shell:** use the command. It works on this computer, costs nothing, needs no key, no account and no yes, and sends no file away.
- **No shell:** use the hosted server at `https://mcp.openclips.ai`. There it costs credits, so show the price that comes back and wait for the person's yes.

## The command
```bash
openclips edit-video-file --input clip.mp4 --do compress --size "10 MB"
```

When `openclips` is not found, or does not know `edit-video-file` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov`, `webm`, `mkv` (needed) | The video file. It is only read, and never changed. |
| `--do` | `extract-audio`, `compress`, `trim`, `join`, `remove-audio`, `gif` (needed) | The one job. For another shape take `resize-video-for-every-format`. Two jobs are two calls, the second on the file of the first. |
| `--parts` | text | For trim and gif. The parts that stay, by their times, such as "0:05-0:12", or several in the order in which they should play, such as "0-0:12.5, 0:30-end". They come out as one file. For separate files, make one call for each. |
| `--size` | text | For compress and gif. The most that the file may have, such as "10 MB" or "500 KB". The picture gets as good as it can be in that. |
| `--quality` | `high`, `balanced`, `small` | For compress, when no size is asked for. High keeps the size of the picture, balanced has at most 1080 pixels on the short side, and small at most 720. Balanced when left out. |
| `--with` | one or two paths, a comma between them | For join. The clips that come after the input, in their order, with commas between, such as "second.mp4, third.mov". |
| `--format` | `mp3`, `wav`, `m4a` | For extract-audio. MP3 when left out. M4A is the sound as it stands in most phone videos, without any loss. |
| `--width` | text | For gif. How wide it is, in pixels. 480 when left out. |
| `--output` | a path | Where the file goes. Without it, beside the original. A file that is there already is never replaced. |

You get: One finished file, measured before it is handed over. Its length, its frames, its size and the place of its sound are right, or there is no file. It is called clip-cut.mp4, clip-joined.mp4, clip-small.mp4, clip-no-sound.mp4, clip-sound.mp3 or clip-loop.gif for a clip.mp4, unless `--output` names it.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it is still at work, so make the same call again.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The video is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "video", "label": "The video to edit", "accept": "video"}]}`. Gives: uploadSlot. The person picks the file in the panel. To join clips, do this once for each. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id of the video.
2. `preview_cost`: Always, before anything is paid. Send `{"workspace_id": 1234, "family": "media_tools_trim", "body": {"creativeId": 5678, "inS": 5, "outS": 12.5}}`. Gives: tokenCost. Show it and wait for a yes. For the sound as a file the family is media_tools_extract_audio, to take the sound away media_tools_replace_audio, and to join media_joins, each with the body of its call.
3. `trim_video`: After the yes, to keep one part. Send `{"workspace_id": 1234, "creativeId": 5678, "inS": 5, "outS": 12.5, "expectedCredits": 8}`. Gives: The id of the new video and a job for wait_for_job.
4. `extract_audio`: After the yes, to get the sound as MP3. Send `{"workspace_id": 1234, "creativeId": 5678, "expectedCredits": 15}`. Gives: The id of the sound and a job for wait_for_job.
5. `replace_audio`: After the yes, to take the sound away. Send `{"workspace_id": 1234, "creativeId": 5678, "mode": "remove", "expectedCredits": 15}`. Gives: The id of the new video and a job for wait_for_job.
6. `join_clips`: After the yes, to join clips in their order. Send `{"workspace_id": 1234, "creative_ids": [5678, 5679], "expected_credits": 30}`. Gives: The link to the video, or a jobRef while it is still being made. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "<job>", "waitS": 20}`. Gives: The link to the finished file.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

The hosted route costs credits for each second, and it has no call that makes a file smaller or a GIF. There a cut keeps one part in a call, and the sound comes only as MP3. The command does all of it for nothing, on the person's computer.

## Look before you hand it over
- Do not ask for a price, a key or an account, because there is none. Run the command.
- For a size, take the number that the person said. A place that takes "10 MB" is met with `--size "10 MB"`.
- Say what the answer says in `did`, such as a smaller picture or a rate that was halved, because the person sees the difference.
- A long video takes minutes. After 100 seconds the call answers that it is still at work. Make the same call again.
- Cut before you make a video smaller. Then all of the size goes to what stays.
- A cut stands on the exact frame. When the part begins where the file can be begun at, the picture is copied as it is. Otherwise it is written anew, so well that the eye sees no difference.
- Clips that are joined get the shape of the first one. A clip in another shape stands whole over a soft copy of itself, and nothing is cut off. A clip without sound is silent there.
- High dynamic range, as phones film it, stays in a cut. In a smaller or joined video and in a GIF it becomes ordinary color, so that it looks right on every screen.
- A size that is too small for the length is refused, with the least that makes sense. A minute in 10 MB looks good, and ten minutes in 25 MB look soft.
- A GIF has 256 colors and gets heavy fast. It has at most a minute, and three to six seconds are a good length.
- The place, the hour and the phone that stand in a file are not carried over into the new one.
- A sound track is taken as it is. Speech is not cleaned, and music and voice are not taken apart.

## When something stops
- **The answer says running:** The computer is still at work. Make the same call again. It costs nothing.
- **The size is too small for the length of the video:** Tell the person the least that makes sense, which `fix` names, and ask whether a shorter part would do.
- **The video is under the size already:** Say so. There is nothing to make.
- **A part ends after the video:** Read the length in the answer, and name the times again.
- **The file named in --output is there already:** Name another file. The command never replaces a file that it did not make.
- **ffmpeg is missing and could not be fetched:** Connect the computer to the internet once and make the same call again, or install ffmpeg.
