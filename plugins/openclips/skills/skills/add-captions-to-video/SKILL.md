---
name: add-captions-to-video
description: 'Takes a finished video with speech and returns the same video with its words drawn on it as they are
  said, and an SRT file. Use when: Somebody talks in the video and it will be watched without sound, such as a Reel,
  a TikTok, a Short or an ad in a feed. An SRT file of a video is needed. Asked for as "Add captions to this video.",
  "Ponle subtítulos a este video.". Not for: captions or subtitles in another language than the one that is spoken;
  a title, a price or an offer on the picture; captions in a video that shows captions already; work in another
  program that the person names, such as one they have bought.'
---

# Add captions to a video

Takes a finished video with speech and returns the same video with its words drawn on it as they are said, and an SRT file.

Not for:
- Captions or subtitles in another language than the one that is spoken: use a tool that translates the video, and tell the person that this one writes only what is said, in the language in which it is said. Promise no translation from here.
- A title, a price or an offer on the picture: use a tool that sets text on a video, because this writes only what is said.
- Captions in a video that shows captions already: use the original without them, because these would be drawn over the old ones.
- Work in another program that the person names, such as one they have bought: use that program, and do not offer this as a second way.

## Which way
- **A shell:** use the command. It works on this computer, costs nothing, needs no key, no account and no yes, and sends no file away. The first use fetches an open speech model and the program that runs it, about 520 MB, once. Tell the person so before the first run, and make the same call again while it answers that it is at work. After that it works without a network.
- **The paid way, `--where service`:** only when the person wants it. The paid transcript hears names, prices and less common languages better. It needs a key in `OPENCLIPS_API_KEY`, shows its price first and waits for a yes.
- **No shell:** use the hosted server at `https://mcp.openclips.ai`. There it costs credits, so show the price that comes back and wait for the person's yes.

**Tell the person this with the file:** Read the captions once before you publish. A name, a number or a comma can be wrong. The command sets it right for nothing. In a shot with a face from the side or under a hat, look whether words stand on it.

## The command
```bash
openclips add-captions-to-video --input clip.mp4 --names "OpenClips"
```

## The paid way
```bash
openclips add-captions-to-video --input clip.mp4 --names "OpenClips" --where service
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips add-captions-to-video --input clip.mp4 --names "OpenClips" --where service --approve <estimate> --said "<the person's own words>"
```

When this computer cannot run the free way, the first command shows this price by itself and waits. It never pays without a yes. It needs macOS 11 or newer, Windows on an x64 processor, or Linux with glibc 2.28 or newer, with Python 3.12 to 3.14.

When `openclips` is not found, or does not know `add-captions-to-video` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov`, `webm` (needed) | The finished video, with speech in it. |
| `--names` | text | Names that must be spelled exactly, with commas between, such as "OpenClips, Kora Linen". Ask the person how the brand, the product and the people in the video are spelled, unless they said it already. For a word or number that stands there wrong, write what stands there and what it should be, such as "coral in=Kora Linen". Free to change. |
| `--words` | a path | The SRT file from an earlier run of the same video, after you changed words, commas or line breaks in it. The words are drawn as the file has them, for nothing. With it, names are not looked at. |
| `--language` | text (`auto` when left out) | The language that is spoken, as a code of two letters such as en, es, de or sr. Say it when you know it. Another language is another transcript, so on the paid way it has a new price. |
| `--where` | `auto`, `computer`, `service` (`auto` when left out) | Where the transcript is made. Auto makes it on this computer, for nothing. Service is the paid transcript, which shows its price first and waits for a yes. A video whose paid transcript is there already keeps it. On a computer that cannot make one, auto shows the price of the paid one and waits. |
| `--style` | `auto`, `clean`, `word`, `plate` (`auto` when left out) | Auto is clean, and plate when the picture under the words is very light or restless. The answer says when. Clean is white with a soft shadow, and on a darker picture the words not said yet are a little dimmer. Word turns the spoken word yellow. Plate sets white words on a dark ground. Free to change. |
| `--place` | `auto`, `low`, `middle`, `high` (`auto` when left out) | Auto keeps the words off faces, and clear of what TikTok, Reels and Shorts lay over the picture. Name a place only when the person wants another one. Free to change. |
| `--output` | a path | Where the video goes, as .mp4. The SRT file gets the same name. Without it, both lie beside the original. |

You get: The same video as MP4, with its size, its frames, its colors and its own sound, and the words with their times as SRT. It is called clip-captions.mp4 and clip-captions.srt, unless `--output` names it.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it is still at work, so make the same call again, or it shows the price of the paid way and waits for a yes.

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The video is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "video", "label": "The video to caption", "accept": "video"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id of the video.
2. `preview_cost`: Always, before the transcript is paid. Send `{"workspace_id": 1234, "family": "media_transcripts", "body": {"creativeId": 5678, "language": "en"}}`. Gives: tokenCost. Show it, say that drawing the words has its own price later and that a word can be misheard, and wait for a yes to it.
3. `transcribe_media`: Once, after the yes. Send `{"workspace_id": 1234, "creativeId": 5678, "language": "en", "expectedCredits": 7}`. Gives: job. expectedCredits is a number, not text. In the place of 7, send the tokenCost that the person said yes to. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "<job>", "waitS": 20}`. Gives: The words with their times. Put the names right in them yourself, and show the person the words and numbers before you draw.
4. `make_captions`: After the words are right. Send `{"workspace_id": 1234, "language": "en", "sources": [{"words": "<the corrected words>"}]}`. Gives: The SRT file and the caption cards.
5. `add_text_to_video`: To draw the cards. Without expected_credits it says its price and draws nothing. Send `{"workspace_id": 1234, "creative_id": 5678, "texts": [{"text": "<the words of one card>", "startS": 0.4, "durationS": 1.8, "position": "lower"}]}`. Gives: The price. Show it and wait for a second yes.
6. `add_text_to_video`: Once, after the second yes. Send `{"workspace_id": 1234, "creative_id": 5678, "texts": "<the same texts>", "expected_credits": 15}`. Gives: expected_credits is a number too, the price of the second yes in the place of 15. You get the link to the video, or a jobRef for wait_for_job while it is still being made.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

The hosted route has two prices, one for the transcript and one for drawing, where the command needs none. It takes at most 40 texts in one call. It shows a whole line and not word by word, does not look for faces, and does not promise the video's own size or its untouched sound. A correction after the words are drawn costs the drawing again there.

## Look before you hand it over
- Say the language with `--language` when you know it. Serbian and Croatian are often taken for each other or for a neighbor.
- When the video is in a language in which the free captions are weak, say so before you start, and offer the paid way. The list below names them. No other language was tried, so say that too.
- "The price is wrong" or "that name is wrong", said after the captions are there, means the words on the picture. Look for them in the SRT file first, and do not talk about the charge.
- To correct a word, a number or a whole phrase, change the SRT file and run the same command again with `--words <that file>`. It costs nothing on both ways, so ask for no price and no yes. That makes a new file beside the first one, such as clip-captions-2.mp4. Tell the person which one is right, by the path in `files`.
- Show the person the numbers and prices that the answer lists. One with two readings stands in words, such as "eleven ninety-nine" for 11.99 or 1,199, or "ten to seven" for a time or a range. A warning gives both. Ask which one is meant. A warning can also name a question mark or an accent that the voice may not have meant, with its second and its line in the SRT file. Tell the person, and change it there when they say so.
- A video of several minutes takes some minutes. After 100 seconds the call answers that it is still at work. Make the same call again.
- The free captions are good in English, Spanish, German, Portuguese, French, Italian and Russian. In Turkish, Dutch, Polish, Swedish and Ukrainian about one word in five came out wrong when we tried them, so read every line before you publish. In Serbian, Croatian, Greek, Romanian and Czech it was about one in three, too much to publish without correcting it, so the paid transcript is the better choice there.
- The words are heard on your computer by an open model. Names, and prices that are spoken in words, go wrong there more often than in the paid transcript, so read those first.
- A spoken number can be a time or a price. The command lists every number with its second, and a correction costs nothing there.
- Look for captions in the video first. The command finds most of those that are part of the picture and says so, but it can miss some, such as dark words on a light plate, words at one side, or Hindi.
- It draws Latin, Cyrillic and Greek letters. A language with other letters, such as Hindi, Arabic, Chinese, Japanese or Korean, is refused, and so is a video of more than ten minutes.
- When a face fills an upright picture, the words can go under the chin, where Instagram can lay its own text over them. The command names those moments.
- Two people who talk at once become one line of words, and nobody is named. It keeps clear of faces and not of products, so a caption can stand on a label for a moment.

## When something stops
- **The video has no sound, or nobody speaks in it:** Ask whether it is the right file. On the paid way, a transcript that found no speech was paid all the same, so say that.
- **The video has captions already, as a track or from this command:** Do what `fix` says. For another look, start from the original.
- **The language cannot be drawn:** Say that the letters are missing here, and do not try another code.
- **The answer says that the video seems to show captions already:** Look at the video at that second. When there are captions, ask the person for the version without them, and do not hand over a video with two sets of words. On the paid way the question comes before the price.
- **The model could not be fetched:** Connect the computer to the internet once and make the same call again. It goes on where it stopped. Without a line, the hosted route or the paid way do not work either.
- **The answer shows a price although nobody named `--where`:** This computer cannot run the model, and the answer says why. Nothing was paid. Tell the person, and go on only with their yes to the price.
- **A word, a number, a comma or a whole phrase is wrong in the captions:** Change it in the SRT file and make the same call with `--words <that file>`, or for one name add "what stands there=what it should be" to `--names`. Where a warning guesses a name, `also` has the whole command. Ask the person whether the guess is right, and run it. It costs nothing and needs no yes to a price.
- **The paid way finds no key:** Leave `--where service` out, because the free way needs none. Only when the person wants the paid one, ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The exit code is 3 and the state is running:** The work still runs. Make the same call again. Nothing is paid twice.
- **The service made no file:** This is about the paid way and the hosted route. Ask for the price again, and wait for a new yes. The last one is used up.
