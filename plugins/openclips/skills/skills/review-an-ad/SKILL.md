---
name: review-an-ad
description: 'Takes a finished video ad and returns a short report with each fault, its second where it has one
  and a repair for it, a picture that shows where, and the lines of the ad with those marked that a network may
  ask you to prove. Use when: A video ad is finished, and somebody wants to know what to repair before they put
  money behind it. A network refused an ad, or somebody fears that it will, because of what the ad says. Somebody
  asks to look at, check or analyze their own video. Asked for as "Is this ad good enough to run?", "¿Este anuncio
  está listo para publicarlo?". Not for: a forecast of views, clicks or sales, or a score to compare two ads; a
  review of a picture ad or a carousel; to rebuild somebody else''s ad; legal advice on a claim.'
---

# Review an ad before you pay for it

Takes a finished video ad and returns a short report with each fault, its second where it has one and a repair for it, a picture that shows where, and the lines of the ad with those marked that a network may ask you to prove.

Not for:
- A forecast of views, clicks or sales, or a score to compare two ads: use a test with a small budget on the network itself. Say that nobody can read that from the file, and offer the review for what it does.
- A review of a picture ad or a carousel: use your own eyes on the picture, because this one takes a video only.
- To rebuild somebody else's ad: use a tool that remakes an ad from an example, because this one only names faults.
- Legal advice on a claim: use a lawyer. This one shows the lines that networks look for, and cannot know whether a claim is true.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

One yes covers every step, up to the sum that was shown: the words of the voice, the reading of the pictures and the words.

**Say this in the same message as the price, before the yes, and leave none of it out:** A model reads at most twelve still pictures of the ad, and the words of the voice when there is one. Nobody listens to the ad. A stray frame can be missed now and then. Which lines promise too much is no measurement. The report marks some and misses others, so I read all of them, and only the network decides.

## The command
```bash
openclips review-an-ad --input spring-ad.mp4 --network instagram
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips review-an-ad --input spring-ad.mp4 --network instagram --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `review-an-ad` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `mp4`, `mov` (needed) | The finished ad, as it will be uploaded. |
| `--network` | `all`, `instagram`, `facebook`, `tiktok`, `youtube` (`all` when left out) | Where the ad will run. Each network lays its text and buttons over other parts of the picture. Ask the person when they have not said it. With all, the words have to be clear of every one of them. Free to change. |
| `--language` | text (`auto` when left out) | The language that is spoken, as a code of two letters such as en, es or de. Say it when you know it. |
| `--output` | a path | Where the report goes, as .md. The picture gets the same name. Without it, both lie beside the ad. |

You get: The report as text, with the findings by area, a repair for each and the command that makes it where a command can, and one picture with the frames of up to eight findings that can be seen. At its end stand the lines that are spoken, and the printed ones that were found, with their seconds. It is called spring-ad-review.md and spring-ad-review.jpg for a spring-ad.mp4, unless `--output` names it.

While a yes stands, the same line goes on with the next step and pays it. It never goes above the sum of that yes.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes, or the work still runs, so make the same call again. Nothing is paid twice.

A real answer, shortened:

```json
{
  "ok": true,
  "state": "done",
  "did": "review-an-ad: done, ... 6 things to repair: opening at 0:00.0; opening at 0:01.8; sound; sound at 0:01.8; safe zones at 0:05.4; captions at 0:01.8. 5 lines that a network may ask you to prove: 0:05.0; 0:05.5; 0:05.5; 0:10.5; 0:12.6. This is a mark and no judgment. Read every one of the `lines` yourself, the marked and the unmarked ones. ...",
  "files": [
    "ads/serum-review.md",
    "ads/serum-review.jpg"
  ],
  "measured": {
    "findings": [
      {
        "at": 0.0,
        "says": "The ad begins with 1.4 seconds of black.",
        "fix": "Cut the black off, so that the first shot is the first frame.",
        "command": "ffmpeg -n -i ads/serum.mp4 -ss 1.396 ... ads/serum-repaired.mp4"
      }
    ]
  }
}
```

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The ad is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "ad", "label": "The ad to review", "accept": "video"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id of the ad.
2. `preview_cost`: Always, before anything is paid, once for each of the three calls below. Send `{"workspace_id": 1234, "family": "media_review", "body": {"creativeId": 5678, "count": 12}}`. Gives: tokenCost. The families of the other two are media_transcripts and media_verify, with the body {creativeId}. Show the sum, and wait for a yes to it.
3. `transcribe_media`: After the yes, when the ad has sound. Send `{"workspace_id": 1234, "creativeId": 5678, "language": "en", "expectedCredits": 2}`. Gives: job. expectedCredits is a number, not text. In its place send the price that preview_cost gave for this call. Then `wait_for_job`: Until the status is done. Send `{"workspace_id": 1234, "job": "<job>", "waitS": 20}`. Gives: The words with their times. Take the second of a claim from here.
4. `verify_video`: After the yes. The yes covers it. Send `{"workspace_id": 1234, "creativeId": 5678, "expectedCredits": 3}`. Gives: The loudness and the black parts, measured. Its `ok` is strict, so name the loudness as a fault only below -18 or above -9.5 LUFS.
5. `call_api`: When the words are there. The yes covers it. Send `{"method": "POST", "path": "/api/workspaces/1234/media/review/", "body": {"creativeId": 5678, "count": 12, "language": "en", "transcript": "<the words as one text>", "expectedCredits": 12}}`. Gives: Findings for the pictures and for the words. Take only the lines that it quotes, and those as marks. It named a missing ask that stood there. Then read every line of the transcript and the words on the stills by the rules below. Leave out what it says of viewers, sales, lengths, sizes and places, because it guesses those.

The hosted route looks at twelve stills at even distances and not at chosen ones, and it measures only the loudness and black parts. It cannot tell a voice that drowns in music, one side without sound, a gap in the sound, a frozen picture, a stray frame or missing captions. There is no report file and no picture, so you write the findings yourself. The whole ad is uploaded, where the command sends only stills and the sound.

## Look before you hand it over
- **Read every one of the `lines` under `measured` yourself, spoken and printed, marked and unmarked, before you speak of the words.** Each has its second in `at`, and `where` is the voice or the picture. `times_right_to` says how exact the seconds are, mostly half a second. `on_picture` says that a spoken line stands on the picture too: all, most or a part of it. `noticed_by` says only that a list or a model stopped there. A name, a price or a joke can be marked, and a promise in unusual words can stand there without a mark.
- **What networks refuse or want proof for:** healing or easing an illness, or leaving a treatment. A change of the body by a day, without effort, or for everybody. Income, winnings, or money without risk. A result that is sure, guaranteed or a miracle. Proof by a study, a doctor or a number that nobody names. The best, cheapest or only one of a country or a market. Words that tell viewers that something is wrong with their body, health or money. A before and after that shows more than people get.
- **What they do not mind, so never call it a risk:** a name, even a bold one such as Miracle Mop. A price, a discount, a delivery time, an ordinary warranty. A denial, a joke, a taste, a question that does not point at the viewer's body, health or money, somebody's own story without a result that others are to expect. How the thing is made and used, though some things may be sold only under conditions, such as medicine or alcohol.
- For each line that promises, tell the person its second, which of these rules it touches and one way out: prove it, with proof that they have; soften it to what is true; or drop it. Name the same words on the picture too. Never invent a proof or a new claim. Whether it is true only the person knows. When you find none, say that none was found in what was heard and read, and no more. See in the last lines too whether the ad says what to do next, and tell the person when it does not.
- Open the picture and the report too. The findings stand there by area and not by weight. Tell the person first what a network can refuse, then what spoils the whole ad, then the rest, in their own language, each with its repair and its second where it has one. Offer to start with the first one. The first measured findings, up to six, come with the price already and cost nothing. When the person wants no more than that, stop there.
- An `ffmpeg` command can be run at once after a yes to it. It is free, writes a new file and leaves the ad as it is. Take the line from `command`, because the one in the report has no folders. One line makes every repair that it is named under. The command for captions works on this computer for nothing where it can, and else shows a price first. It takes the repaired film when there is one, so it comes second. When words have to change, make that film first and review it anew, because both commands name the old film and its seconds. The new file is another ad, so a review of it has its own price.
- `look_at` holds what was measured and can be meant, such as a very short shot or words close to a mouth. Look there before you say anything about it. You can add what you see there, such as a sign or a product that does not fit the words, and say that it is your own remark.
- It names faults, and never says how many people will watch or buy. An ad without a fault can still do badly. It is written in English, whatever language the ad is in, and an agent can tell you its findings in yours. Whether a network refuses it is that network's decision, and the report does not know whether a claim is true.
- Black or frozen pictures, stray frames, silence, loudness, the shape, and the place and size of words that were set on the picture are measured in the file. A greeting at the start, the speed of the voice and missing captions are worked out from the transcript. The report says which is which. Whether the ad says what to do next, and whether its opening is strong, nobody measures.
- It does not mark every risky sentence. In the last live test the one that mattered had no mark, and half of an honest price had one. So every line has to be read, by your agent or by you. The marks come from a list of words, in English and Spanish and in part in German and French, and from a model.
- Times are right to about half a second, and in an ad of more than a minute to a second or a little more. The report says how exact. Words on the picture have the second at which they were first read. They are read on this computer, in Latin letters only, and the first use fetches the reader, 13 MB.
- The model looks at twelve moments at most. The first and the last picture, the lines of words that were found on the ad and the middle of each shot come first. In a long ad with many lines some are left out, and the report lists the seconds that were looked at.
- Words that came with a cut and stand on a picture that does not move are taken for a label, so their place is not checked. Words in fancy, thin or faint letters can be missed too. A song with words counts as a voice, so an ad with one can be told that it has no captions.
- It does not know who owns the music, the pictures or the faces, and it does not open the page behind the ad.

## When something stops
- **The film is shorter than two seconds or longer than three minutes:** Nothing was paid. Ask for the finished ad alone.
- **No key is set:** Ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat. Without a key, take the hosted route.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The answer says running before there is a price:** The ad is still being measured on this computer. Nothing was paid. Make the same call again.
- **The exit code is 3 after a yes:** The work still runs. Make the same call again. It is not paid twice.
- **A step made no file:** Make the same call without the yes. It shows a price for what is left, and what is made already is not paid again.
