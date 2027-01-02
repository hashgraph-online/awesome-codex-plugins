---
name: extend-video
description: 'Takes a finished clip and one sentence about what happens next, and returns one longer clip, with
  your part as it was and new seconds that go on in the same shot. Use when: A clip is too short for its placement,
  or stops in the middle of a movement. The same shot should go on, with the same people, light and camera. Asked
  for as "It ends too early, I need 15 seconds.", "Se corta demasiado pronto, necesito 15 segundos.". Not for: a
  person who goes on speaking to the camera; the same seconds once more, or slower; a wider or taller picture; a
  new shot, another place or an end card; seconds before the beginning.'
---

# Make a video longer

Takes a finished clip and one sentence about what happens next, and returns one longer clip, with your part as it was and new seconds that go on in the same shot.

Not for:
- A person who goes on speaking to the camera: use a tool for talking heads, because the new seconds have no words. Nobody is made to say something here.
- The same seconds once more, or slower: use any video editor. A loop costs nothing.
- A wider or taller picture: use resize-video-for-every-format, because this adds time and not picture.
- A new shot, another place or an end card: use a tool that makes a new clip, because this goes on in the last shot.
- Seconds before the beginning: use nothing here. It goes on from the end only.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

**Say this in the same message as the price, before the yes, and leave none of it out:** The new seconds are invented, so people in them do what they never did. Use it only with people who agreed to that. A plain shirt can get a small sports mark that was not there. Look at clothes, hands, faces and words before you publish. The new sound is made up as well, and it can bring music.

## The command
```bash
openclips extend-video --input pour.mp4 --what "She finishes pouring, sets the pot down and looks up at him" --seconds 5
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips extend-video --input pour.mp4 --what "She finishes pouring, sets the pot down and looks up at him" --seconds 5 --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `extend-video` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov`, `webm` (needed) | The finished clip. The new part goes on from its last picture. |
| `--what` | text (needed) | What happens next, in one or two plain sentences, such as "She sets the pot down and looks up at him". Look at the last picture of the clip first, and name what is in the middle of moving there. The camera goes on as it does. |
| `--seconds` | text (needed) | How many seconds are added, from 1 to 30. A clip with 30 or 60 pictures a second, as phones film, gets at most 24 at once, and one with 25 or 50 at most 28. This is not how long the whole clip becomes. For a clip of 10 seconds that shall have 15, that is 5. |
| `--sound` | `auto`, `none` (`auto` when left out) | Auto gives the new seconds the sound of the place, when the clip has sound. None leaves them silent, such as when music is laid under the whole clip afterwards. |
| `--size` | `own`, `720p`, `1080p` (`own` when left out) | The size at which the new part is drawn. The file always has the clip's own size. A smaller one costs less and looks softer than the clip. A larger one than the clip is not taken, because it would only cost more. For a clip larger than 1080p the new part is drawn at 1080p and enlarged. |
| `--output` | a path | Where the file goes, as .mp4. Without it, beside the original. |

You get: One MP4 with the clip and the new part, in the clip's own size and rate. It is called clip-longer.mp4 for a clip.mp4, unless `--output` names it.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes, or the work still runs, so make the same call again. Nothing is paid twice.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The clip is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "clip", "label": "The clip to make longer", "accept": "video"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id and the address of the clip.
2. `preview_cost`: Always, before anything is paid. Send `{"workspace_id": 1234, "family": "marketplace_proxy", "body": {"model": "seedance-2.6-extend", "prompt": "Extend this video. The same shot goes on from its last frame, with no cut. <what happens next>. The people, the place, the light, the colors and all words stay as they are, and the camera goes on as it moves now. Nobody speaks and there is no music.", "videoUrls": ["<address of the clip>"], "params": {"duration": 5, "resolution": "720p", "generateAudio": true}}}`. Gives: tokenCost. duration is the new seconds, 4 to 30. resolution is 720p or 1080p. Ask join_clips without expected_credits for its price only when the new part is there. Until then say that joining costs a little more, and wait for a yes to this price.
3. `generate_marketplace_video`: Once, after the yes. Send `{"workspace_id": 1234, "model": "seedance-2.6-extend", "prompt": "<the same prompt>", "videoUrls": ["<address of the clip>"], "params": "<the same params>"}`. Gives: The id of the new creative. It holds the new part only. Then `wait_for_creative`: Until it is no longer processing. It can take some minutes. Send `{"workspace_id": 1234, "creative_id": 5679}`. Gives: The new part.
4. `join_clips`: After that, once without expected_credits for the price, and once with it after a second yes. Send `{"workspace_id": 1234, "creative_ids": [5678, 5679], "resolution": "720p", "expected_credits": 12}`. Gives: The one longer clip, or a jobRef while it is still being made.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

The hosted route joins the two parts as they come. The last picture stands twice, the light can change for a moment at the join, and a moving camera can stutter in the new part. It has two prices, and the whole clip is counted. The command sends only the end of the clip, takes the double picture out, evens the movement and the light, and lets the two sounds run into each other.

## Look before you hand it over
- The answer names the second and the frame where the new part begins. Look at the frames around it and at the last one.
- Only the end of the clip leaves the computer. The question before the yes says how many seconds of it.
- Write what goes on, and not a new scene. One or two things in four seconds are enough. What cannot be seen from where the camera stands, such as pouring into a bowl that is not in the picture, makes the model cut to another view.
- The command keeps the clip, what it sent and what came back in the Workspace, in the folder `agent-tools`, and never deletes them. Without its folder the same call is paid again.
- The mark of a known brand can appear on plain clothes or things in the new seconds, although the request forbids it. In a test a small sports mark came on a plain shirt. Look at the clothes in full size before you run the clip as an ad.
- The model can cut to another view in the new seconds, although it is asked to stay in the shot. The command looks for that and names the second. The try is paid all the same, and another one needs other words and a new yes.
- The part that you gave stays as it was, frame for frame, with its sound. It is saved once more in high quality together with the new part.
- Music in the clip does not go on. The new seconds are asked to have only the sound of the place, so a song ends at the join, and a hint of other music can come. Take the sound away and lay the music under the whole clip afterwards.
- Nobody speaks in the new seconds. When somebody is in the middle of a sentence at the end, the sentence stays unfinished, and a voice can go on for a moment without clear words. Listen to the join.
- The model makes whole seconds and at least four. When you ask for fewer, you get what you asked for, and four are paid. Up to those four you can have the clip in another length for nothing.
- A clip has at most five minutes in 1080p, and less in 4K.
- It was tried with wide and upright videos (16:9 and 9:16) at 720p, with 24 and 30 pictures a second. 1080p and other shapes were never run, and the command says so before the price. In another shape the framing can change a little at the join. 4K is not offered.
- The sound comes back in stereo, and only the first track of several.
- The clip needs at least about two seconds. One that ends in black or on an empty picture is refused before any price.
- What was not in the picture before is made up, such as the other side of a room when the camera moves on. Small words, fine jewelry and patterns can change there.
- A clip with 50 or 60 pictures a second keeps them. The new part has half as many, each shown twice.

## When something stops
- **The clip ends in black, on an empty picture or in a fade:** Nothing was paid. Give the part before that, and add the ending again afterwards.
- **The sentence asks for speech:** Nothing was paid. Say what happens without words, or take a tool for talking heads.
- **The clip is in HDR colors:** Nothing was paid. Ask for a copy in standard colors. An iPhone makes one when the clip is sent as Most Compatible.
- **The size needs another plan:** Nothing was paid. Offer --size 720p, and say that the new part is softer.
- **No key is set:** Ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat. Without a key, take the hosted route.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The exit code is 3 after a yes:** The work still runs, and it can take some minutes. Make the same call again. It is not paid twice.
- **The service made no file:** Ask for the price again, and wait for a new yes. The last one is used up.
