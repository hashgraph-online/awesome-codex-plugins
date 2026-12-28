# Local analysis

Everything here runs on the user's machine against the user's own file. Nothing is uploaded.

## Tools

`ffmpeg` and `ffprobe` are required. A speech recognizer is needed for the transcript;
`faster-whisper` or `openai-whisper` both work. If none is installed, say so and ask the user
for the script instead of guessing it.

## 1. Probe

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_type,width,height,r_frame_rate \
  -of default=nw=1 source.mp4
```

Check the limits: 90 seconds or shorter, 50 MB or smaller. Trim or compress first when over:

```bash
ffmpeg -i source.mp4 -t 90 -vf scale=-2:720 -c:v libx264 -crf 26 -c:a aac trimmed.mp4
```

## 2. Find the cuts

```bash
mkdir -p frames
ffmpeg -i source.mp4 -vf "select='gt(scene,0.3)',showinfo" -fps_mode vfr frames/cut_%03d.jpg 2>&1 \
  | grep -o 'pts_time:[0-9.]*'
```

`-fps_mode` needs ffmpeg 5.1 or later; on an older one write `-vsync vfr`.

Each `pts_time` is a cut. Add `0` as the first start and the duration as the last end. If the
count is above 14, raise the threshold (`0.4`, `0.5`). If it is far lower than what you see,
lower it (`0.2`). Soft dissolves are the usual miss: look at the frames, not only the count.

One frame per shot is enough to describe it:

```bash
ffmpeg -ss <mid-time> -i source.mp4 -frames:v 1 frames/shot_<n>.jpg
```

## 3. Transcribe

```bash
whisper source.mp4 --model small --output_format json --word_timestamps True
```

That is the `openai-whisper` command. `faster-whisper` has no command of its own: call it from
Python with `word_timestamps=True`.

Assign each word to the shot whose time range holds it. Mark each shot's speech as
`on-camera` (a face is talking), `voice-over`, `music` or `silent`.

## 4. Write the beat table

One row per shot:

| # | start | end | role | shot and camera | on-screen text | spoken line | speech |
|---|---|---|---|---|---|---|---|

Roles: hook, problem, demo, proof, call to action, transition. Note the speaking pace
(words per second) of the source; the adapted line must fit the same shot length at a
natural pace.

## 5. Compare a result with the approved script

Transcribe the remake exactly as in step 3, then for each shot compare the approved line with
what was said. Count a shot as matching when every content word is present and in order.
Flag a shot when words were dropped, replaced or invented, when it is silent, or when the line
runs past the shot's end.
