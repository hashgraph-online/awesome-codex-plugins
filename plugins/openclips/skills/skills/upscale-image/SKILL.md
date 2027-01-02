---
name: upscale-image
description: 'Takes a small or soft picture and returns the same one larger and clearer, with a short side of 1080,
  1440 or 2160 pixels. Use when: A photo looks soft next to the others, or a platform or a printer asks for a larger
  one. Only a small copy is left, such as one that came through a chat. Asked for as "This photo is too small for
  the ad. Make it larger.", "Esta foto es muy pequeña para el anuncio. Hazla más grande.". Not for: a video or an
  animation; changing what is in the picture; another shape, such as a wide picture made tall; work in another program
  that the person names, such as one they have bought.'
---

# Upscale an image

Takes a small or soft picture and returns the same one larger and clearer, with a short side of 1080, 1440 or 2160 pixels.

Not for:
- A video or an animation: use another tool, because this one takes still pictures only and refuses a clip before any price.
- Changing what is in the picture: use an image editor, because this only gives the same picture back larger.
- Another shape, such as a wide picture made tall: use a tool that reframes, because this keeps the shape.
- Work in another program that the person names, such as one they have bought: use that program, and do not offer this as a second way. A file that lies on their computer is fine here.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

**Say this in the same message as the price, before the yes, and leave none of it out:** Print that cannot be read in the original stays unreadable, or comes out as other letters. Very fine lines, such as the small seconds dial of a watch, and the grain of leather can come out changed. When there is a face, compare its hair and its eyes with the original before you use the picture.

## The command
```bash
openclips upscale-image --input photo.jpg --size 4k
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips upscale-image --input photo.jpg --size 4k --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `upscale-image` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `jpg`, `png`, `webp`, `heic` (needed) | The picture. |
| `--size` | `1080p`, `2k`, `4k` (`1080p` when left out) | The size of the short side, 1080, 1440 or 2160 pixels. A file that is as large already is refused, and nothing is paid. |
| `--detail` | `faithful`, `sharp` (`faithful` when left out) | Faithful stays closest to the letters and faces of the original. Sharp draws hair, fabric and leaves finer, and can change a small letter, so never use it when there are words or a person's face. It is right for animals. |
| `--output` | a path | Where the file goes. Without it, beside the original. |

You get: The same picture as JPEG, or as PNG when the original is one. Its shape stays as it was. It is called photo-1080p.jpg or photo-4k.png, unless `--output` names it.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes, or the work still runs, so make the same call again. Nothing is paid twice.

A real answer, shortened:

```json
{
  "ok": true,
  "did": "upscale-image: the price is ⚡... Nothing was paid and no file has left this computer. Tell the person the price and every warning below, in one message, before you ask for the yes",
  "state": "estimate",
  "warnings": [
    "Print that cannot be read in the original stays unreadable, or comes out as other letters. Very fine lines, such as ..."
  ],
  "next": {
    "who": "person",
    "ask": "Upscale an image, photo.jpg: ⚡... Before you say yes, know this: Print that cannot be read in the original stays unreadable, or comes out as other letters. Very fine lines, such as ... After a yes, photo.jpg leaves this computer. Go ahead?",
    "command": "openclips upscale-image --input photo.jpg --size 4k --approve 24aa350b8a4903e0 --said \"<the person's own words>\""
  }
}
```

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The file is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "original", "label": "The picture to enlarge", "accept": "image"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id. When the size of the original is not in the answer, ask for it or look at the file.
2. `preview_cost`: Always, before anything is paid. Send `{"workspace_id": 1234, "family": "enhance_proxy", "body": {"model": "topaz-image-enhance", "parentId": 5678, "params": {"model": "Text Refine", "faceEnhancement": false, "cropToFill": true, "outputFormat": "jpeg", "outputWidth": 1440}}}`. Gives: tokenCost. Show it and wait for a yes to it. The new short side is the number 1080, 1440 or 2160. Send one side and never both, and the shape stays by itself. For an upright picture that is `outputWidth`, for a wide one `outputHeight` in its place. Go by how the picture looks, because a phone stores a photo turned and the server reports the stored sides. With both sides such a photo comes back cut. For the sharp setting, `model` inside `params` is Low Resolution V2.
3. `enhance_asset_proxy`: Once, after the yes. Send `{"workspace_id": 1234, "model": "<the same model>", "parentId": 5678, "params": "<the same params>"}`. Gives: The id of the new creative. Then `wait_for_creative`: Until it is no longer processing. Send `{"workspace_id": 1234, "creative_id": 5679}`. Gives: The link to the file. The small preview in a chat can show a phone photo lying on its side while the file itself is upright. Open the file before you call it wrong, and never pay a second time for that.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

With the calls above the hosted route returns a JPEG for every picture. Do not ask it for a PNG of a phone photo, because Safari shows that one lying on its side. For a picture with transparent parts `png` is the only way, and nobody has tried whether they stay. The command gives a PNG for a PNG and turns a phone photo upright by itself. The hosted server does not refuse a picture that is large enough already, so look at its size first. It keeps the new picture in the library of the workspace, and the command saves it beside the original.

## Look before you hand it over
- Very fine lines about one pixel wide, such as the marks on a small seconds dial, are drawn anew and can come out bent or joined. Leather can get long scratches. Look at both at full size.
- Skin and fabric come out a little smoother than a large original would show them. Curls can turn into smooth strands.
- Strong noise and blocks from a chat app become cleaner, and a very fine texture under them can be lost.
- It does not fix a picture that is badly out of focus or shaken.

## When something stops
- **The file is as large already:** Nothing was paid. Say so. Offer a larger size only when the person needs one.
- **The file is a clip:** Nothing was paid. Say that this makes still pictures larger and no clips. Do not take single frames out of it.
- **No key is set:** Ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat. Without a key, take the hosted route.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The exit code is 3 after a yes:** The work still runs. Make the same call again. It is not paid twice.
- **The service made no file:** Ask for the price again, with the command without its yes or with preview_cost, and wait for a new yes. The last one is used up.
