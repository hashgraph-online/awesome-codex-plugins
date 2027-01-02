---
name: upscale-video
description: 'Takes a small or soft clip and returns the same one larger and clearer, at 1080p, 2K or 4K. Use when:
  A clip looks soft next to the others, or a platform asks for a larger one. Only a small copy is left, such as
  one that came through a chat. Asked for as "This clip is too soft for the ad. Make it 4K.", "Este video se ve
  borroso para el anuncio. Pásalo a 4K.". Not for: changing what is in the clip; another shape, such as a wide clip
  made tall; work in another program that the person names, such as one they have bought.'
---

# Upscale a video

Takes a small or soft clip and returns the same one larger and clearer, at 1080p, 2K or 4K.

Not for:
- Changing what is in the clip: use a video editor, because this keeps everything as it is.
- Another shape, such as a wide clip made tall: use a tool that reframes, because this keeps the shape.
- Work in another program that the person names, such as one they have bought: use that program, and do not offer this as a second way. A file that lies on their computer is fine here.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

**Say this in the same message as the price, before the yes, and leave none of it out:** Letters lower than about 12 pixels can change, and in other than Latin scripts nobody checks them, so look at labels afterwards. Letters that nobody could read in the clip stay unreadable. A caption that leaves can shine through for a frame or two after a cut. The surface of a thing can change once within a shot. Skin can gain small spots and fine lines.

## The command
```bash
openclips upscale-video --input clip.mp4 --size 4k
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips upscale-video --input clip.mp4 --size 4k --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `upscale-video` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov` (needed) | The clip. |
| `--size` | `1080p`, `2k`, `4k` (`1080p` when left out) | The size of the short side, 1080, 1440 or 2160 pixels. A file that is as large already is refused, and nothing is paid. |
| `--output` | a path | Where the file goes. Without it, beside the original. |

You get: The same clip as MP4. It keeps its length, its frames and its own sound. It is called clip-1080p.mp4 or clip-4k.mp4, unless `--output` names it.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes, or the work still runs, so make the same call again. Nothing is paid twice.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The file is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "original", "label": "The clip to enlarge", "accept": "video"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id and the size of the original.
2. `preview_cost`: Always, before anything is paid. Send `{"workspace_id": 1234, "family": "enhance_proxy", "body": {"model": "p-video-upscale", "parentId": 5678, "params": {"resolution": "4k"}}}`. Gives: tokenCost. Show it, say the sentences on letters, shadows, surfaces and skin that stand above, and that on this route nobody checks any letters, and wait for a yes to it. resolution is 1080p, 2k or 4k.
3. `enhance_asset_proxy`: Once, after the yes. Send `{"workspace_id": 1234, "model": "<the same model>", "parentId": 5678, "params": "<the same params>"}`. Gives: The id of the new creative. Then `wait_for_creative`: Until it is no longer processing. A clip can take some minutes. Send `{"workspace_id": 1234, "creative_id": 5679}`. Gives: The link to the file.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

The hosted server does not refuse a file that is large enough already, so look at its size first. In a clip from it, a caption that has gone can stay as a dark shadow for a few frames, a light strip can stand on the right or lower edge, and a full yellow can come out pale. Small letters come out crisp and often wrong there, and nobody is warned. The command checks the size, puts the original's small letters where it sees that the model spelled them differently, repairs the three faults, and puts the clip's own sound back untouched. Whether the hosted server leaves the sound untouched has not been checked, so do not promise it. A clip with captions or with a label belongs to the command.

## Look before you hand it over
- The command looks for lines of small letters with a reader on this computer, which is fetched on first use, 13 MB. Before the price it names the seconds, the place and the height of the lines that it found. Afterwards it names the places where it took the original's letters. It does this where the reader spells the two films differently, or cannot tell. It is a reader and no proof, so pass both on word for word.
- The reader knows Latin letters. It misses other scripts, letters on their head, a sign far away, a single 0 or 1, and most smudges. It cannot tell a 0 from the letter O. So look at a frame of the result yourself when a product, a price or a sign is in the clip.
- When the answer says that the letters were not looked after, compare every label with the original before anybody uses the file. Then make the same call again. It finishes the clip anew, with the reader, and pays nothing.
- The command keeps the clip, what it sent and what came back in the Workspace, in the folder `agent-tools`, and never deletes them. Without its folder the same call is paid again.
- Where the command sees that the model spelled a small line of Latin letters differently, it puts the original's own letters there, enlarged and a little soft. It does not find every line. In other scripts small letters can come out wrong.
- When the camera comes close to a label, its letters go over from the original's to the model's in about a third of a second. For that moment both can be seen.
- Nothing can be read that was not readable. A letter that is a smudge in the original stays one, or comes out wrong.
- A tiny drawing, such as a logo of a few pixels on a cup, can come out as something that looks like letters.
- Each size has a longest clip, and at 4K it is the shortest. A clip that is too long is refused before any price. It is never cut.
- Strong noise and blocks from a chat app become cleaner, and a very fine texture under them, such as the weave of linen or stubble, can be lost.
- A caption or a small line can leave a faint trace for a frame or two after it has gone, also over a cut into a dark shot, and the picture under it can be as soft as in the original for a moment.
- Clean skin can gain spots and fine lines that the person does not have, most of all while something moves fast. Look at faces in films about skin.
- A clip that was filmed at an uneven rate, as phones do, comes back at an even one, with its length and its sound.
- The model can draw a fine surface, such as the crust of a loaf, in another way from one frame to the next. That is a small jump inside a shot, and the command does not repair it.
- It does not fix a picture that is badly out of focus or shaken.

## When something stops
- **The file is as large already:** Nothing was paid. Say so. Offer a larger size only when the person needs one.
- **The clip is too long for the size:** Nothing was paid. Offer the next smaller size, or a shorter part of the clip.
- **The clip is too heavy for the service:** Nothing was paid. Offer a shorter part of the clip.
- **The service sent a file that does not fit the clip:** The answer says whether it was charged and where the paid file lies. Say both, and report the fault. Do not pay for another try without a new yes.
- **No key is set:** Ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat. Without a key, take the hosted route.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The exit code is 3 after a yes:** The work still runs. The service needs up to some minutes, and this computer half a minute to two for a clip of ten seconds, and some minutes for a longer one that is full of small print. Make the same call again. It is not paid twice.
- **The service made no file:** Ask for the price again, with the command without its yes or with preview_cost, and wait for a new yes. The last one is used up.
