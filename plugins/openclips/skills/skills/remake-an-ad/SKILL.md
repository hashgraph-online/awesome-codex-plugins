---
name: remake-an-ad
description: 'Takes an ad that you like and photos of your product, and returns a new ad with the same cuts and
  the same pace, with your product and your words, and nothing of the other brand. Use when: Someone shows an ad
  and wants one that is built like it, for a product of their own. An ad of the person''s own worked well, and another
  product should get one with the same rhythm. Asked for as "Make this ad, but with my product.", "Quiero este anuncio,
  pero con mi producto.". Not for: the same ad with only the logo, the face or the product swapped; other openings
  for a finished ad, or an ad from a product page without an example; an ad in which somebody talks to the camera.'
---

# Remake an ad with your own product

Takes an ad that you like and photos of your product, and returns a new ad with the same cuts and the same pace, with your product and your words, and nothing of the other brand.

Not for:
- The same ad with only the logo, the face or the product swapped: use nothing, when the ad belongs to somebody else. For the person's own ad take change-anything-in-a-video.
- Other openings for a finished ad, or an ad from a product page without an example: use ad-variants for the first, and video-ad-from-product-link for the second.
- An ad in which somebody talks to the camera: use a tool that makes a person in a photo speak, because nobody speaks in this one.

**Ask first:** When a face is seen on a photo of the product, ask "Is the person on this photo you, or do you have their permission to show them in an ad?" before you ask for a price, and pass their answer on with `--rights`. Nobody from the example is ever shown.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

One yes covers every step, up to the sum that was shown: frame 1, frame 2, frame 3, frame 4, frame 5, frame 6, clip 1, clip 2, clip 3, clip 4, clip 5, clip 6, clip 1, clip 2, clip 3, clip 4, clip 5, clip 6, the music.

**Say this in the same message as the price, before the yes, and leave none of it out:** Every shot is drawn by a model from the photos of the product. One of four films in our last test could not be published, because a part of the product was missing. With this command a film is paid as a whole, and another idea for one shot pays for the whole film again. Before you publish, compare the product in each shot with the real one.

## How to make it good
1. **Run it with the example alone.** It is free, nothing leaves the computer, and it gives you `example.jpg`, with a row for each shot. For each row say to yourself what its job is: it stops the thumb, it shows the trouble, it proves, it rests on the product.
2. Open the photos of the person's product. A side that no photo shows is made up, and dirt and wear come back large, so ask for a photo of a clean product and one from the side. Write in `--looks` what is there and what is not. Ask the person what they want to say, for one fact, and how their brand and address are written.
3. Write one new shot for each row that does the same job in another picture: another place, another action, other people or none. If somebody who knows the example would say "that is their shot", write another one. A lamp that is switched on in the first second can become a lid that is lifted.
4. Say how near the camera is, what moves in the first half second, and what the product does. Use `closer` where the example stays on one thing, and say where in the picture that thing stands. The last shot is the product alone, whole and still, with calm space above it.
5. Words belong to the person, and they are short. Let a line stay over a cut with `=` when the example does that. A number has to stand in `--facts`.
6. Run the command with all of it. It is still free, and it refuses what comes from the example, a number that nobody gave, and words that cannot be read in time. Show the person what `next.ask` says, with the price, and wait for their yes.
7. **Then look at the first frames,** when the answer shows them, beside the photos. The clips repeat every fault in them. Wrong is `--frame again --because "2: the lid has a knob"`, and right is `--frame good`.
8. Watch the film from start to end, once with the example beside it. The cuts are the same, and nothing else may be. See that the product does what `--promise` says in every shot, and that no words lie on it. Another `--place` and another way for a `closer` are free. If a shot is wrong, do not hand the film over as finished.

## The command
```bash
openclips remake-an-ad --input lamp-ad.mp4 --photos pot.jpg --looks "A low black pot with two side handles. Its lid is flat and has no knob." --promise "the lid closes tight and the stew stays hot" --brand "Hearth & Iron" --line "Cast iron for slow food" --theirs "Pike No. 2 / See the pothole." --shots "Extreme close-up: chopped onions fall into hot butter in the open pot. / closer middle / Seen from above, a wooden spoon turns dark pieces of beef in the pot. / Two hands lower the flat lid onto the pot. / The closed pot stands alone on a laid table." --words "Start at four. / = / Forget it. / = / -"
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips remake-an-ad --input lamp-ad.mp4 --photos pot.jpg --looks "..." --promise "..." --brand "Hearth & Iron" --theirs "..." --shots "..." --words "..." --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `remake-an-ad` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov` (needed) | The example, as a file. Only its cuts, its length, its shape and the speed of its music are measured, on this computer. It is never sent anywhere. |
| `--photos` | one or two paths, a comma between them | Needed beside --shots. One to three photos of the person's product, with a comma between two, the whole product on the first. |
| `--looks` | text | Needed beside --shots. What you see on the photos, in a sentence or two, with what the product does not have: "A black pot with two side handles. Its lid is flat and has no knob." |
| `--promise` | text | Needed beside --shots. What the product does, as a camera sees it, so that no shot shows the opposite: "the lid closes tight and the stew stays hot". |
| `--theirs` | text | Needed beside --shots. The names and the lines that stand or are said in the example, with a slash and a space on both sides between two, or a - when there are none. None of them may come back, and no part of a name either. |
| `--brand` | text | Needed beside --shots. The person's brand, as they write it. It is the largest word at the end. |
| `--shots` | text | What is seen in each shot of the new ad, in English, one for each shot of the example, with a slash and a space on both sides between two. `closer` and where to, such as `closer down right` or `closer middle`, goes on with the shot before, only nearer, and a second one in a row nearer still. At most three stand in a row, and the third shows another part. It has no picture of its own to pay for, may be changed after you saw the picture, and cannot be the last one. The first call works without it and shows you the example. |
| `--words` | text | The words on each shot, in the same order: a - for none, and a = to let the line before stay. The last shot has a -, because the end stands there. |
| `--place` | text (`auto` when left out) | Where the words stand: auto, high or low, in a wide film also left or right, once for all or once for each shot ("auto / auto / low / left"). The last one is the place of the end. With auto it is the calmest place that no app and no face takes. It costs nothing. |
| `--line` | text | The one line under the brand at the end, such as what the product is. |
| `--address` | text | Where to go, such as a web address or a street. |
| `--facts` | text | What the person said about the product, in their own words. A number may stand in the ad only when it stands here. |
| `--world` | text | The place and the light of all shots, and whoever is seen in them with their clothes, in English: "A small kitchen in the evening, one warm lamp, dark green tiles. A man of about fifty in a grey apron." Take another place than the example's. |
| `--music` | text | What the new music is like, in a few English words, such as "dry upright bass and brushes". No names of songs or musicians. It gets the speed of the example's music. |
| `--sound` | `music`, `none` (`music` when left out) | With none there is no music, only the sound of what is seen. |
| `--model` | `minimax-h3`, `seedance-2.6` (`minimax-h3` when left out) | Which model films the shots. The second one is more careful with water, cloth and anything that has to end as the promise says, and it costs about three times as much for each clip. |
| `--rights` | text | Only when an answer asks for it: a face is seen on a photo, or a photo or the brand is also in the example. The person's own words when you asked them the question of that answer. |
| `--frame` | `good`, `again` | Your word on the first frames of the shots, once an answer has shown them to you. |
| `--because` | text | With `again`, the number of the frame and what is wrong with it, in at most 300 characters: "2: the lid has a knob". |
| `--output` | a path | Where the film goes. Without it, beside the example. |

You get: One MP4 in the shape of the example, as long as it, cut at the same moments, with the person's product, words and end, and new music. It is called lamp-ad-remake.mp4 for a lamp-ad.mp4, unless `--output` names it.

While a yes stands, the same line goes on with the next step and pays it. It never goes above the sum of that yes.

After the first pictures it stops, with `state: look`. That question is for you and not for the person: open the files, compare what `next.why` names, then run `next.command` (`--frame good`) or `next.again` with what is wrong. The same line without that word never goes on. One yes covers at most 2 tries.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes or for your look, or the work still runs, so make the same call again. Nothing is paid twice.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: First, for the photos of the product. The example is not uploaded. Ask the person to describe it, or to paste a picture of its shots into the chat, and to say at which seconds it cuts. Send `{"workspace_id": 1234, "slots": [{"key": "product", "label": "Your product", "accept": "image"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The id and the address of the photo.
2. `preview_cost`: Before the first yes, once with the body of the picture and once with the body of the clip. While there is no picture yet, put the photo in its place in `images`: the price is the same. Send `{"workspace_id": 1234, "family": "marketplace_proxy", "body": {"model": "minimax-h3", "prompt": "<what happens and its sound>", "images": [5679], "params": {"resolution": "768P", "duration": 4, "imageRole": "first-frame"}}}`. Gives: tokenCost. Add the steps below, show the sum for all shots, the music and the cut, and wait for a yes to it. The other steps have a family of their own: media_frames, media_edits, media_mixes, media_tools_reframe and media_tools_replace_audio.
3. `generate_marketplace_image`: Once for each new shot, after the yes. From the second on, add the first picture to `images`, so that the place stays the same. Send `{"workspace_id": 1234, "model": "gpt-image-2.6-sunburst", "prompt": "<the first frame of the shot>", "images": ["<address of the photo>"], "params": {"size": "1152x2048", "quality": "high"}}`. Gives: The id of the picture. Then `wait_for_creative`: Until the picture is no longer processing. What is not ready is refused in the next call. Send `{"workspace_id": 1234, "creative_id": 5679}`. Gives: The picture. Look at it and compare the product with its photo before you pay for its clip.
4. `generate_marketplace_video`: Once for each picture that is right. Send `{"workspace_id": 1234, "model": "minimax-h3", "prompt": "<what happens and its sound>", "images": [5679], "params": {"resolution": "768P", "duration": 4, "imageRole": "first-frame"}}`. Gives: The id of the clip. Then `wait_for_creative`: Until the clip is no longer processing. What is not ready is refused in the next call. Send `{"workspace_id": 1234, "creative_id": 5680}`. Gives: The clip.
5. `reframe_media`: For a nearer shot: a clip that is there already, cut closer. Send `{"workspace_id": 1234, "creativeId": 5680, "aspectRatio": "4:5", "fit": "fill", "expectedCredits": 5}`. Gives: The id of the nearer clip, and a job. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "<job>"}`. Gives: The nearer clip.
6. `edit_video`: Once, when all clips are there. One segment for each shot, as long as the shot of the example. `center` fills the frame, also with the nearer clip. Send `{"workspace_id": 1234, "segments": [{"creativeId": 5680, "inS": 0, "outS": 1.8}, {"creativeId": 5681, "inS": 1.8, "outS": 3.6}], "format": "9:16", "reframe": "center", "cleanVoice": false, "snapToSpeech": false, "expectedCredits": 10}`. Gives: An edit id. In this call the first two shots have 1.8 seconds each, and the price is the one of a film of 10 seconds. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "edit:<id>"}`. Gives: The id of the film without words and music.
7. `generate_marketplace_audio`: For the music. It has at least 10 seconds, and the mix cuts it to a shorter film. Send `{"workspace_id": 1234, "model": "eleven-music-v2.5", "prompt": "<the music and its speed>", "params": {"duration": 10, "instrumental": true}}`. Gives: The id of the music. Then `wait_for_creative`: Until the music is no longer processing. What is not ready is refused in the next call. Send `{"workspace_id": 1234, "creative_id": 5683}`. Gives: The music.
8. `mix_audio`: It cuts and fades the music and lays the clips' own sound under it, one stem for each clip that is worth hearing. Send `{"workspace_id": 1234, "stems": [{"id": "music", "creativeId": 5683, "startS": 0, "durationS": 10, "lufs": -16, "fadeOutS": 0.5}, {"id": "shot-1", "creativeId": 5680, "startS": 0, "durationS": 1.8, "gainDb": 18, "fadeOutS": 0.3}], "durationS": 10, "master": {"lufs": -14, "truePeakDb": -1}, "expectedCredits": 3}`. Gives: A job. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "<job>"}`. Gives: The id of the mix.
9. `add_text_to_video`: For the words and the end. A long line breaks badly, so keep it short or give each part its own text and position. Without expected_credits the call says its price and draws nothing. Send `{"workspace_id": 1234, "creative_id": 5682, "texts": [{"text": "<a short line>", "startS": 0, "durationS": 2.9, "position": "upper", "size": "headline"}, {"text": "<the brand>", "startS": 8, "durationS": 2, "position": "top", "size": "headline"}, {"text": "<the last line>", "startS": 8, "durationS": 2, "position": "upper", "size": "medium"}], "expected_credits": 10}`. Gives: The film with its words, or a jobRef for wait_for_job while it is still being made.
10. `replace_audio`: Last, to lay the mix on the film. Send `{"workspace_id": 1234, "creativeId": 5685, "mode": "replace", "audioCreativeId": 5684, "expectedCredits": 10}`. Gives: The id of the finished film, and a job. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "<job>"}`. Gives: The finished film. Compare it with the example yourself.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

In the chat nobody measures the example, so its cuts are only as exact as the person's words, and nothing compares the finished film with it. The film comes back with 30 frames a second, also when the example has 24. Nearer shots, the cut, the mix, words and laying the sound are paid there. The command includes them, measures both films, cuts to the frame, refuses names, lines and numbers that come from the example, and sets the words and the end itself.

## Look before you hand it over
- Each shot that is not `closer` is one picture and one clip, and that is nearly the whole price. A quick example with many cuts gets cheaper and better when every second or third shot is a `closer`. Other words, another line or address cost nothing, as long as the folder `agent-tools` in the Workspace is there.
- The command cannot read or hear the example. What you put into --theirs is all that it can hold the new words against, so look at every row of the sheet and ask the person what is said.
- The structure of the example is taken, which means its cuts, its length and its pace. Its pictures, people, words, music and names are not. The command compares four pictures of each second of the finished film with it.
- A model can show the opposite of what a product does, such as wet cloth on a rain jacket, and tearing, weaving and vanishing come out wrong too often. The command asks for the promise and tells you to look, but it cannot see that itself. A hand that takes, cuts, pours or strokes, people who walk, and fire, steam and rain come out well. On a bicycle or in a run a foot can be wrong for a moment, and a small part, such as a pedal behind a wheel, can be missing in a whole shot.
- An example has 4 to 30 seconds and at most 14 shots, of which at most six are drawn new. The others go nearer on the shot before. When its last shot is shorter than two seconds, the new film is that much longer, so that its end can be read.
- With this command every shot stands on the ones before it, so another idea for one shot, another photo or other music is a new film with its whole price. Change words, places and nearer shots as often as you like.
- Nobody speaks in the new ad. The voice of an example is not replaced. Only you know whether an idea belongs to somebody. Take the rhythm of an ad that you like, and tell your own story on it.

## When something stops
- **The answer says that something comes from the example:** Nothing was paid. Write that line, name or shot anew. Do not look for a way around it.
- **Nobody said where a number comes from:** Nothing was paid. Ask the person, and give their words in --facts. Never take a number from the example.
- **The example has too many shots or is too long:** Nothing was paid. Ask which part of it they like, and give that part as a file.
- **The finished film holds something of the example:** Do not publish it. Look at the two seconds that the answer names. That shot needs another idea, and that is a new film with a new price, so say it.
- **A step made no file:** The answer says what was paid. Make the call without its yes to see a price for the rest, and wait for a new yes. What is made is not paid again.
- **No key is set, or the credits are not enough:** The person makes a key at https://openclips.ai/settings/api and sets OPENCLIPS_API_KEY themselves. Never ask for it in the chat. A key spends top-up credits only. The hosted route needs no key, and also spends plan and sign-up credits.
- **The exit code is 3 after a yes:** Read `state`. With `look` it waits for your word on the first frames. With `running` the clips are made one after another, about two minutes each, so a film of five shots takes a quarter of an hour. Make the same call again. Nothing is paid twice.
