# Hebrew narration

Three routes, with opposite script rules. Pick the route by the voice, then write the script for that route only. `get_model_params` for the chosen model has the final word.

| Voice | Model | Script |
|---|---|---|
| A stock Hebrew narrator or presenter | `speech/deepdub-etts-4` | Plain Hebrew, **no niqqud** |
| A designed or cloned Character voice speaking Hebrew | `speech/elevenlabs-v4` | **Full niqqud** on every spoken Hebrew word |
| A prebuilt Google voice directed in words (energetic presenter, calm luxury) | `speech/gemini-3.8-flash-tts` | Plain Hebrew, **no niqqud**; the direction goes in `extras.style` |

## Deepdub script rules

These were checked on Deepdub's model with transcripts.

- **No niqqud.** The model chooses vowels from context; niqqud made it misread words in testing.
- **English words in Hebrew letters.** Brand names and terms written in Latin letters inside Hebrew were sometimes spelled out letter by letter. Write them as they sound: אייפון, לינקדאין, וי איי פי, פנטהאוז, לופט, סמארט הום.
- **Brand and project names** spelled the way they should sound: בול אסטייט.
- **Money with its units.** 2,450,000 שקלים, or for agorot "149 שקלים ו-90 אגורות". "2.45 מ׳ ש״ח" is read badly: write "שני מיליון ארבע מאות וחמישים אלף שקלים" or "2,450,000 שקלים".
- **Phone numbers as one hyphenated number:** 054-1234567 is read digit by digit. Groups separated by commas are read as whole numbers and the leading zero is dropped.
- **Dates and plain numbers** read correctly: "כניסה ב-1 במרץ 2027".
- **Sizes:** "120 מטר רבוע" or "120 מ״ר" both read; "4 חדרים", "3.5 חדרים" as "שלושה וחצי חדרים".
- **Pauses:** commas and full stops set the rhythm; an ellipsis (...) adds about a second. Question and exclamation marks shape the intonation a little.
- **No tags.** Anything in square brackets is spoken aloud. No speed, emotion or language settings: the voice keeps one delivery style, so pick the voice for the job.
- **Gender agreement:** first-person lines follow the voice's gender ("אני מזמינה אתכם" for a woman's voice, "אני מזמין אתכם" for a man's).
- **Length:** up to 5,000 characters, about six minutes, per request. Split longer scripts at paragraph breaks with the same voice.
- Saved workspace pronunciations do not apply. To fix a word, respell it and listen again.

## Directing Deepdub with punctuation

Deepdub has no directions, so the punctuation is the direction:

- An ellipsis (...) for a breath before the important part.
- Full stops between short fragments, for a measured, confident pace.
- An exclamation mark on the name and on the call to action.
- A question to raise interest.

> בלב רמת השרון... ברחוב שקט ומוריק. ארבעה בניינים. גינה פרטית. ומרפסת שמש מול הנוף. רוצים לראות בעצמכם? קבעו פגישה היום!

## How real it sounds

Stock Hebrew voices pronounce well but sound read aloud, and the tone stays flat even with good punctuation. ElevenLabs with niqqud and a stack of emotion tags sounded acted and artificial in testing. For an ad where the voice must sound real, offer a cloned voice of a real narrator, with their consent (`characters`), and say so before the first take.

## Choosing a Deepdub voice for property work

`search_characters({ language: "he" })` returns the stock Hebrew Characters with their demos. By job:

| Job | Voice style to pick |
|---|---|
| Luxury listing, launch film | Deep, warm, mature storyteller (male) or a warm, calm narrator (female) |
| Everyday listing, friendly agent | Natural, conversational everyday voice; a young, friendly product voice |
| Social reel | Bright, upbeat commercial or social-media voice |
| Corporate developer, investor deck | Confident, polished presenter |
| Advice, testimonials | Warm, reassuring advisor |

Avoid the dramatic, tearful, urgent and confrontational voices for property work.

## ElevenLabs Hebrew (designed or cloned voices)

- Full niqqud on every spoken Hebrew word, in every take, the user's own script included.
- No `language_code` in a script that mixes Hebrew and English; write each part in its own script.
- `transcribe` with `language_code: "he"` after the take; auto-detection has dropped Hebrew turns.

## Gemini Hebrew (directed Google voices)

- Plain Hebrew, as for Deepdub. Niqqud on Gemini is untested.
- How to perform it goes in `extras.style`, in English, never in the script: "An enthusiastic, upbeat Israeli real-estate presenter, warm and smiling, quick pace." Brackets may be read aloud.
- One speaker in one of its listed voices; it does not speak Characters. For the most reliable names and numbers use Deepdub, and audition them on Gemini.

## Example lines

Deepdub, plain:

> דירת ארבעה חדרים בקומה השמינית, עם מרפסת שמש פתוחה לים... מטבח מעוצב, חדר הורים עם מקלחת צמודה, וחניה כפולה. 3,950,000 שקלים. לתיאום ביקור: 054-1234567.

ElevenLabs v4, pointed (the same opening):

> דִּירַת אַרְבָּעָה חֲדָרִים בַּקּוֹמָה הַשְּׁמִינִית, עִם מִרְפֶּסֶת שֶׁמֶשׁ פְּתוּחָה לַיָּם.

## Captions for Hebrew narration

Captions are written without niqqud even when the take used it: give `add_subtitles` the plain Hebrew script as `script` and `language: "he"`.
