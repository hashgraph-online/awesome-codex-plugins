---
name: talking-head-from-photo
description: 'Takes a photo of one person and a script, and returns a finished film in which that person says every
  word of it, with the voice, the lips and a picture for the cover. Use when: A founder, a seller or a presenter
  should speak to the camera, and nobody can film it. A text is needed as a spoken video in another language than
  the person speaks. A finished voice recording needs a face. Asked for as "Make our founder say this text in German.",
  "Haz que la persona de esta foto diga este texto.". Not for: a finished video in another language; an ad for a
  product from the link of its page; somebody who walks, points at things or uses a product, or two people who talk;
  work in another program that the person names, such as one they have bought.'
---

# Make a person in a photo speak

Takes a photo of one person and a script, and returns a finished film in which that person says every word of it, with the voice, the lips and a picture for the cover.

Not for:
- A finished video in another language: use a tool that translates a video, because this one starts from a still photo and makes a new film.
- An ad for a product from the link of its page: use video-ad-from-product-link, because nobody holds or shows a product here.
- Somebody who walks, points at things or uses a product, or two people who talk: use the openclips skill, because this one keeps one person in the frame of the photo.
- Work in another program that the person names, such as one they have bought: use that program, and do not offer this as a second way.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

One yes covers every step, up to the sum that was shown: the photo in its new light, the voice, the transcript that checks its words, the film, the draft of the film.

**Say this in the same message as the price, before the yes, and leave none of it out:** No machine can judge a voice, so listen to it yourself. Watch the film to the end before you publish it, above all the teeth and the hands.

## The command
```bash
openclips talking-head-from-photo --input anna.jpg --script "Hi, I am Anna. We bake every morning at five." --voice woman --language en --shape 9:16
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips talking-head-from-photo --input anna.jpg --script "Hi, I am Anna. We bake every morning at five." --voice woman --language en --shape 9:16 --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `talking-head-from-photo` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `jpg`, `png`, `webp`, `heic` (needed) | The photo of one person who looks towards the camera, with closed lips. Look at it first. When a hand, a cup, a microphone or a mask covers the mouth, ask for another photo, because the command cannot see that. The best one is taken beside a window, so that one half of the face is brighter. |
| `--script` | text | The words that are said, exactly as the person gave them, or the path of a .txt file with them. Needed, unless there is a recording. Only what is said aloud, so no "[smiles]" and no "HOOK:". Never shorten it, translate it or correct it without asking. |
| `--voice` | text | Needed with a script. Look at the photo and take the one that fits, woman, man, older-woman, older-man, young-woman or young-man. For another one, give a voice of the model by its name, such as George. A wrong name lists them all. |
| `--language` | text | Needed with a script. The language it is written in, en, es, fr, de, it, pt, ja, ko or hi. Nothing is translated here. For any other language, take a recording. |
| `--say` | text | How a name, a price or an address is said, when the voice could get it wrong, such as "Quiroga=Kee-ROH-gah; 9:30=half past nine". Left what the script has, right how it sounds, a semicolon between two. |
| `--delivery` | `natural`, `calm`, `explaining`, `selling`, `lively` (`natural` when left out) | How it is spoken. Only natural was tried. |
| `--recording` | a path | A finished recording of a voice, in the place of the script. The lips follow it, in any language, and it has to be the only voice in the file. Then leave voice, language, say and delivery out. |
| `--shape` | `own`, `9:16`, `4:5`, `1:1`, `16:9` (`own` when left out) | Own keeps the whole photo. The others cut it around the head and never squeeze it. Ask where the film goes. Reels, TikTok, Shorts and Stories want 9:16. |
| `--quality` | `draft`, `1080p`, `2k` (`1080p` when left out) | 1080p is for the film that people see. 2k costs almost half more, and on a phone nobody sees the difference. A draft costs less than half and comes from a simpler model. Its face looks less real, so take it only to try a text. |
| `--light` | `own`, `side` (`own` when left out) | Side puts daylight from one side on the photo before the film, for one picture more. The person stays the same, and sees the picture first. Offer it when the command says that the light is flat. |
| `--proof` | `good`, `again` | The person's word on the voice, or on the photo in its new light, when the command has stopped for it. `good` goes on, and `again` has it made once more under the same yes. |
| `--because` | text | What is wrong, beside `--proof again`. Beside `good` it is needed only when the command had a doubt. |
| `--output` | a path | Where the film goes, as .mp4. The picture for the cover gets the same name. Without it, both lie beside the photo. |

You get: One MP4 that plays everywhere, in the photo's shape and colors, at the loudness of a phone video, and a JPG for its cover. It is called anna-speaks.mp4 and anna-speaks.jpg, unless `--output` names it.

While a yes stands, the same line goes on with the next step and pays it. It never goes above the sum of that yes.

After the photo in its new light and after the voice it stops, with `state: look`. Give the person the file that `next.why` names and wait for their word. When they told you to go straight on, look at it yourself. Then run `next.command` (`--proof good`) or `next.again` with what is wrong. The same line without that word never goes on. One yes covers at most 2 tries.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes or for your look, or the work still runs, so make the same call again. Nothing is paid twice.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The photo is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "photo", "label": "The photo of the person who speaks", "accept": "image"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id of the photo. The film gets the photo's shape, so ask for an upright photo when it goes to Reels or TikTok.
2. `preview_cost`: Before the voice, with the final words. Show its price, say that the film comes after it with a price of its own for each second of the voice, and wait for the yes to the voice. Send `{"workspace_id": 1234, "family": "marketplace_proxy", "body": {"model": "eleven-v4", "prompt": "<the script word for word>", "params": {"voiceName": "Sarah", "languageCode": "en", "tone": "testimonial", "outputFormat": "mp3_44100_192"}}}`. Gives: tokenCost of the voice. A man is Chris, an older woman Alice, an older man Bill, a young woman Jessica, a young man Will.
3. `generate_marketplace_audio`: Once, after the yes to the voice. Send `{"workspace_id": 1234, "model": "eleven-v4", "prompt": "<the same script>", "params": {"voiceName": "Sarah", "languageCode": "en", "tone": "testimonial", "outputFormat": "mp3_44100_192"}}`. Gives: The id of the voice. Wait for it with wait_for_creative, and give the person its link, so that they hear it before the film has a price.
4. `preview_cost`: Before the film, when the person likes the voice. Show the price, and wait for a second yes. Send `{"workspace_id": 1234, "family": "marketplace_proxy", "body": {"model": "heygen-avatar-6", "prompt": "", "images": [5678], "audioUrls": ["<the link of the voice>"], "params": {"resolution": "1080p", "motionExpressiveness": "less"}}}`. Gives: tokenCost of the film. Leave the prompt empty. In our test, words for the movement made the person turn away and keep the mouth shut.
5. `generate_marketplace_video`: Once, after the yes to the film. Send `{"workspace_id": 1234, "model": "heygen-avatar-6", "prompt": "", "images": [5678], "audioUrls": ["<the link of the voice>"], "params": {"resolution": "1080p", "motionExpressiveness": "less"}}`. Gives: The id of the new creative. Then `wait_for_creative`: Until it is no longer processing. It takes a minute or two. Send `{"workspace_id": 1234, "creative_id": 5679}`. Gives: The link to the film.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

The command cuts the photo to a shape, refuses a photo or a script that cannot work, measures the light on the face, checks every word of the voice with a transcript, gives the voice a short silence at both ends, brings the sound to the usual loudness, and adds a picture for the cover. The hosted film comes as the model makes it, and nobody has compared its words.

## Look before you hand it over
- Settle each warning before you ask for the yes. When the person says how something sounds, put it into --say, such as --say "9:30=half past nine", and ask for the price again.
- When the light is flat, tell the person what that means and offer both ways, a photo beside a window for nothing, or --light side for one picture more.
- After the yes it stops at the voice, and with --light side at the photo before that. Give the person the file. When they said that you should go straight on, listen or look yourself as far as you can, and go on.
- The words are checked in the voice, before the film is paid. When some are missing or wrong, do not go on without the person.
- When teeth look false, do not offer to film the same words again. We did that once, and they came back at the same words.
- Give the JPG as the cover when you post the film. The parts of the price stand in `estimate`, and it is the most that it can cost. A shorter voice costs less.
- Each change to the words, the voice or the photo after the film is made is a new film with its own price.
- Before you pay you see the length as a range, because the voice decides how long it takes. The film costs by its whole seconds. With the command you never pay more than you said yes to. In the chat, the voice and the film have a price and a yes each.
- The photo decides how real the film looks. Take it beside a window, with closed lips and without a filter.
- We have tried films of up to ten seconds, in English, Spanish and German, at 1080p and from a script. Nobody has run the command yet with a recording of your own, in 2k, as a draft or for longer films, and it says so before the price. The service allows two minutes.
- The person moves the hands while talking, as people do, also when the photo shows none. The edge of the picture can cut a hand off for a moment.
- Closed teeth show for moments while somebody talks, in our seven films in about one frame of ten. With one woman it was one of five, and her teeth looked false. Look at the mouth before you publish.
- Writing in the photo can change while the film plays. Use a photo without writing, or look there before you publish.
- We have not tried drawings, paintings or animals.

## When something stops
- **The photo shows no face, two faces, a face from the side, a small one, or one that is cut off:** Nothing was paid. Do what `fix` says, or ask for another photo. With two faces, ask who should speak, and cut the photo to that person yourself.
- **The script holds something that is not said, such as "[smiles]" or "HOOK:":** Nothing was paid. Take out what is plainly a direction and tell the person. When it could be meant to be said, ask.
- **The command cannot check the language, such as Serbian, Croatian, Montenegrin, Dutch or Polish:** Nothing was paid. Say so, and do not try a language that is near to it. With a recording in that language, use --recording.
- **The script is too long:** Nothing was paid, and nothing was cut. Tell the person how many words fit. Offer two films, or ask what may go.
- **The answer names words that the transcript lacks or heard differently:** The film is not paid yet. Tell the person the words and the seconds, and let them listen there. A name or a number in "another spelling" is often right. For a real mistake, take `--proof again`, or --say with a new price.
- **No key is set:** Ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat. Without a key, take the hosted route.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The exit code is 3 after a yes, and `state` is running:** The film is still being made, or finished on this computer, which takes about as long as a long film plays. Make the same call again. It is not paid twice.
- **The service made no film:** Ask for the price again, with the command without its yes or with preview_cost, and wait for a new yes. The last one is used up.
