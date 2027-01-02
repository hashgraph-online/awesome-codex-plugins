# Reading results and handling errors

## Reading results

- **Videos in another language.** Pass the language spoken in the video (its title usually shows it), e.g. `ja`. The default `en` can return YouTube's automatic English captions, which are a translation of what was said. If you only have that English text, say it is a translation before you quote it as the speaker's words.
- **The transcript header.** `## Language` shows the caption language actually returned, with `(requested xx)` when YouTube didn't have the one asked for: say so instead of presenting it as a translation. `## Captions: auto-generated` means speech recognition, so names and technical terms may be misheard; flag that before quoting them. `## Translated to: xx (machine translation)` means the text was translated by machine; quote the original language when exact wording matters. `## Source: AI speech-to-text transcript` means there were no captions and the text was made from the audio: tell the user it is an AI transcript, and that names and technical terms may be misheard. `## Credits charged by this call` says what it cost.
- **Exact vs rounded.** `get_video_details` gives exact `views`, the exact `upload_date` and `duration` in seconds; `likes` and channel `subscribers` are the rounded labels YouTube shows ("9K"). Tags are in its `keywords` field. Search hits, related videos and channel lists give rounded views ("873K") and relative dates ("3d ago"). Call `get_video_details` before quoting an exact number or date.
- **Dislikes are estimates** from returnyoutubedislike.com (`estimated: true`), and their `view_count` can lag `get_video_details`. Use details for views.
- **Comments** come 20 per page, top comments first.
- **Size.** One search page is about 20K characters. A transcript runs about 1K characters per minute of video: a 3-hour podcast returned 175K characters, 199K with timestamps. Extract what the task needs and never echo a whole transcript back. For a multi-hour video, work section by section rather than loading it all into one answer.

## Errors

Errors read `Error (CODE): message`. Failed calls cost nothing.

| Code | Meaning | What to do |
|---|---|---|
| `INVALID_URL` | Not a YouTube video URL or ID | Ask the user for the link |
| `VIDEO_UNAVAILABLE` | Private, removed or not found | Tell the user. Do not retry |
| `TRANSCRIPT_NOT_FOUND`, `TRANSCRIPT_DISABLED` | The video has no captions. On a channel or playlist tool, the message says the channel or playlist was not found | Tell the user instead of guessing what the video says, and offer an AI transcript (`create_ai_transcript`) with its cost. For a channel, check the handle or find it with `search_youtube` and `search_type: "channel"` |
| `LANGUAGE_NOT_AVAILABLE` | No captions in the requested language | Pick a code from `get_transcript_languages`, or fetch the default and use `translate` |
| `COMMENTS_DISABLED` | Comments are turned off | Report "no comments", not a failure |
| `CURSOR_EXPIRED` | The page token is older than 24 hours | Start again from the first page |
| `RATE_LIMITED` | Too many calls for the plan | Wait a moment and retry once. Pace calls rather than firing them all at once |
| `UPSTREAM_RATE_LIMITED` | A temporary capacity limit on our side, not the plan's limit. Not charged | Retry once after a short wait, then report it |
| `PAYMENT_REQUIRED` | No credits left, or not enough for the AI transcript (the message says how many it needs) | Tell the user. Plans are in the [dashboard](https://getyoutubetranscript.com/dashboard); subscribers can also buy top-ups there |
| `LIVE_STREAM`, `TOO_LONG`, `AUDIO_UNAVAILABLE` | AI transcript refused: a live or upcoming stream, over 4 hours, or the audio can't be read. Not charged | Tell the user. Do not retry |
| `AI_FAILED` | The AI transcript could not be made; credits were refunded | Retry once later, then report it |
| `TOO_MANY_JOBS` | 5 AI transcripts already in progress for the account | Finish polling the running ones first |
| `JOB_NOT_FOUND` | No AI transcript job with this id for this account (jobs are kept 7 days) | Start a new transcript request |
| `UPSTREAM_UNAVAILABLE`, `UPSTREAM_TIMEOUT` | A temporary problem reaching YouTube, or YouTube took longer than 25 seconds to answer | Retry once after a short wait, then report it |
