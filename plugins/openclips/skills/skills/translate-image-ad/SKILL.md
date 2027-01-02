---
name: translate-image-ad
description: 'Takes one finished picture with words on it and a list of languages, and returns the same picture
  once for each language, with only the words changed. Use when: A static ad, a banner, a poster or a social post
  works in one country and is needed in others. The layered design file is gone, and only the finished picture is
  left. Asked for as "Same ad in German, French and Spanish.", "El mismo anuncio en inglés, francés y alemán.".
  Not for: knowing what a sign, a menu or a screenshot says; a video in another language; another picture, another
  layout or a new idea for the ad; work in another program that the person names, such as one in which they have
  the layered file.'
---

# Translate an image ad

Takes one finished picture with words on it and a list of languages, and returns the same picture once for each language, with only the words changed.

Not for:
- Knowing what a sign, a menu or a screenshot says: use your own reading of the picture, because nobody needs a new picture for that.
- A video in another language: use a tool that translates the voice of a video, because this one takes one still picture.
- Another picture, another layout or a new idea for the ad: use the openclips skill, because this one changes the words and nothing else.
- Work in another program that the person names, such as one in which they have the layered file: use that program, and do not offer this as a second way.

## Which way
- **A shell, and a key in `OPENCLIPS_API_KEY`:** use the command. A key spends top-up credits only.
- **No shell, or no key:** use the hosted server at `https://mcp.openclips.ai`. It also spends plan and sign-up credits.

Either way, show the price that comes back and wait for the person's yes. A wish for the result is not that yes.

One yes covers every step, up to the sum that was shown: one picture for each language.

**Say this in the same message as the price, before the yes, and leave none of it out:** Your agent wrote the translations and no native speaker has read them, so let somebody who speaks the language read them, above all the slogan and each promise. Changing a line later costs a new picture.

## The command
```bash
openclips translate-image-ad --input ad.png --languages de,fr,es --words ad-words.json
```

This shows the price and pays nothing. No file leaves the computer. After the person's yes, run the line in `next.command`, with the person's own words in the open place at its end, and their meaning in brackets when they say more than yes, as in `da, ali bez muzike (yes, do it)`:

```bash
openclips translate-image-ad --input ad.png --languages de,fr,es --words ad-words.json --approve <estimate> --said "<the person's own words>"
```

When `openclips` is not found, or does not know `translate-image-ad` because it is older, put `uvx --from 'openclips-core>=0.25.2'` before the line.

| Option | Values | What it does |
|---|---|---|
| `--input` | `jpg`, `png`, `webp`, `heic` (needed) | The finished ad, as large as it exists. |
| `--languages` | text (needed) | The languages, as codes with commas between, such as "de,fr,es". Each is one picture with its own price, and one yes covers them all. Most languages in Latin letters, such as en, es-MX, es-ES, fr, de, it, pt-BR, pt-PT, nl, pl, cs, ro, hu, tr, sv, hr, bs, sr and cnr. Another one is refused before the price, and the answer lists all of them. Leave out the one that the ad is in. |
| `--words` | a path | A JSON file with every text of the ad and its translations, which you write. Leave it out at first. The command then reads the ad for nothing and gives you the file to fill in. |
| `--again` | text | A language whose picture came out wrong, such as "de". That one is made a second time, with its own price, and the others stay. "de=3" is the third time. |
| `--output` | a path | Where the overview goes, as .jpg. The pictures and the list of words get the same name. Without it, all lie beside the ad. |

You get: One PNG for each language in the size of the ad, an overview that shows them beside the original, and a list of the words that were agreed and the words that were read back. It is called ad-translated.jpg, ad-translated.de.png, ad-translated.fr.png and ad-translated.words.json for an ad.png, unless `--output` names it.

While a yes stands, the same line goes on with the next step and pays it. It never goes above the sum of that yes.

Exit code 0: the finished file is there. 1: it stopped, and `errors` says what to change. 3: it waits for the yes, or the work still runs, so make the same call again. Nothing is paid twice.

A real answer, shortened:

```json
{
  "ok": true,
  "did": "translate-image-ad: done, ... was charged for 2 steps. 2 pictures in 1080 x 1350 pixels, the size of the ad, and an overview. Every agreed word was read back in Spanish, French. Outside the texts each picture is the ad's own, pixel for pixel.",
  "state": "done",
  "files": [
    "ads/soap-translated.jpg",
    "ads/soap-translated.es.png",
    "ads/soap-translated.fr.png",
    "ads/soap-translated.words.json"
  ]
}
```

## The hosted calls
The numbers in these calls are examples. 1234 stands for the workspace, 5678 for the person's file, and 5679 and the numbers after it for ids that an earlier step gave. `list_my_workspaces` gives the id of the workspace. For expected credits send the price that the person said yes to. Send your own numbers in their place, without quotation marks.
1. `upload_media`: The ad is on the person's device. Send `{"workspace_id": 1234, "slots": [{"key": "ad", "label": "The ad to translate", "accept": "image"}]}`. Gives: uploadSlot. The person picks the file in the panel. Then `await_media_upload`: After upload_media. Send `{"workspace_id": 1234, "upload_slot": "<uploadSlot>"}`. Gives: The creative id of the ad.
2. `view_creatives`: Before you translate. Send `{"workspace_id": 1234, "creative_ids": [5678], "width_px": 1280}`. Gives: The picture. Write down every text on it with its translation in each language, and what has to stay, such as the words on the product. Show the person this list.
3. `preview_cost`: Always, once for each language, before anything is paid. Send `{"workspace_id": 1234, "family": "marketplace_proxy", "body": {"model": "gpt-image-2.6-sunburst", "prompt": "Edit this finished ad. Replace its words with their German version and change nothing else. 1. \"<old text>\" becomes \"<new text>\". 2. ... Write each new text letter for letter, once, in the place of the old one, in its typeface, weight, color, slant and alignment. Where it is longer, break the line at a space or set it a little smaller. These words stay exactly as they are - <what stays>. The photo, the product, its label, the shapes, the colors and the crop stay exactly as they are. Add no other text.", "images": [5678], "params": {"size": "1632x2048", "quality": "high"}}}`. Gives: tokenCost. size has the shape of the ad, with both sides divisible by 16. Show the translations and the sum of all languages in one message, and wait for a yes to it.
4. `generate_marketplace_image`: Once for each language, after the yes. Send `{"workspace_id": 1234, "model": "gpt-image-2.6-sunburst", "prompt": "<the same prompt>", "images": [5678], "params": "<the same params>"}`. Gives: The id of the new creative. Then `wait_for_creative`: Until it is no longer processing. It takes about a minute. Send `{"workspace_id": 1234, "creative_id": 5679}`. Gives: The link to the picture. Look at it with view_creatives at 1280 pixels, and at the picture behind the link for the small print. Read every word back, and tell the person each one that differs from the list, above all prices and dates.

**On the hosted route only, before the yes:** If the account has never bought anything, the file carries an OpenClips watermark over the whole picture. The first purchase of any kind ends that. You cannot see whether it applies, so say it with that "if" before you ask for the yes. Files from the command never carry one, so do not mention it there.

On the hosted route the whole picture is drawn anew, so the photo and the label can move or change a little, and nobody but you reads the words back. The command puts the original's own pixels back everywhere but behind the texts, and compares every word by itself.

## Look before you hand it over
- Translate for an ad and not word for word. Keep each text about as long as the first one, write prices, dates and percentages as that country does, and never turn a currency, a date, a size or a claim into another one.
- Before you ask for the price, look in each line for a promise that has become bigger or different, because no check of numbers finds it. "36 hours in the making" is no 36 hours of handwork. Mend such a line, and show the person one that you are not sure of beside the first one.
- Portuguese is not the same in Brazil and in Portugal, and Spanish not in Mexico and in Spain. When the country is not clear, ask which one, and take pt-BR, pt-PT, es-MX or es-ES.
- What is printed on the product, a brand name and a web address go to `keep`. They stay the original's own pixels.
- Outside the texts the command's pictures are the original's own, pixel for pixel. Those of the hosted route are not.
- Show the person every translated line together with the price. The question holds them all.
- The command reads each finished picture with a reader of its own and compares it with the file. When it names a word, open the picture and look there, tell the person what you see, and offer `--again` only when it is really wrong.
- With `--output`, a second try of a language needs a new name there, because no file is replaced.
- A language that is added later is the only one that is paid. A changed line is paid for its language alone, and a changed `keep` for every language.
- Keep the words file until the pictures are there. The `.words.json` that comes with them can be given as `--words` again.
- The first use fetches the reader once, 13 MB of open models from Hugging Face. Nothing of the ad goes there.
- Behind a text the picture is drawn anew, so look there when a text lies over a face or a product.
- The typeface is drawn after the old one. It comes very close, and it is not the font file. Enlarge each picture once, because a single letter can come out heavier than its neighbors.
- A longer text is set smaller or breaks its line at another word.
- The command offers no texts in Cyrillic, Greek, Arabic, Hindi, Chinese, Japanese or Korean letters, because its reader cannot check them.
- Handwriting, very ornate letters and words smaller than about 12 pixels are read badly. Compare those by eye.
- An ad larger than 2048 pixels keeps its size, and its new letters are drawn at 2048 and enlarged. Above 16 megapixels the command asks for a smaller copy.
- When the same line stands in the ad and on the product, the command cannot tell the two places apart and says so before the price.

## When something stops
- **The answer gives a file to fill in:** Nothing was paid. Look at the ad yourself, save the file, mend what was read wrong, move what stays to `keep`, write the translations, and make the call again with --words.
- **Words of the ad stand neither in `lines` nor in `keep`:** Nothing was paid. Look at the ad. Add each of them to one of the two lists.
- **The question says that a line has other numbers than the ad:** Nothing was paid. Mend the file, or tell the person why it differs, such as 6 p.m. that is 18 Uhr in German.
- **The answer names words that were read differently:** The picture is there and was paid. Open it and look at those words. When one is really wrong, tell the person and offer that language again with --again, for a new price.
- **No key is set:** Ask the person to make a key at https://openclips.ai/settings/api and to set OPENCLIPS_API_KEY themselves. Never ask for it in the chat. Without a key, take the hosted route.
- **The credits are not enough:** An API key spends top-up credits only. Say that, and offer the hosted route, which also spends plan and sign-up credits.
- **The exit code is 3 after a yes:** The work still runs, about a minute for each language. Make the same call again. It is not paid twice.
- **The service made no picture for one language:** The finished ones are kept. Name only those in --languages to get them for nothing, or ask for the price of the rest and wait for a new yes.
