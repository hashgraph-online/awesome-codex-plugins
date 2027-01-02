# Tools of the YouTube MCP server

| Tool | Cost | Key parameters |
|---|---|---|
| `get_youtube_transcript` | 1 credit | `video_url` (required), `language` (default `en`), `send_metadata` (default `true`), `timestamps` (default `false`), `translate` (target language code, e.g. `es`, `zh-CN`) |
| `create_ai_transcript` | 3 credits per minute of video; 1 credit if the video has captions | `video_url` (required), `language` (the language spoken), `mode` (`auto` default, `generate`), `send_metadata`, `timestamps` |
| `get_transcript_job` | Free | `job_id` (required), `send_metadata`, `timestamps` |
| `get_transcript_languages` | 1 credit | `video_url` (required) |
| `search_youtube` | 1 credit per page | `query`, `search_type` (`video` or `channel`), `continuation` |
| `get_channel_latest_videos` | 1 credit | `channel` (required): `@handle`, URL or `UC...` ID |
| `search_channel_videos` | 1 credit per page | `channel`, `query`, `continuation` |
| `list_channel_videos` | 1 credit per page | `channel`, `tab` (`videos`, `shorts`, `streams`), `sort` (`latest`, `popular`, `oldest`), `continuation` |
| `list_channel_playlists` | 1 credit per page | `channel`, `continuation` |
| `list_channel_posts` | 1 credit per page | `channel`, `continuation` |
| `get_channel_banner` | 1 credit | `channel` (required) |
| `get_channel_about` | 1 credit | `channel` (required) |
| `get_channel_history` | 1 credit | `channel` (required), `days` (1-3650, default 365) |
| `get_related_videos` | 1 credit | `video_url` (required) |
| `get_video_dislikes` | 1 credit | `video_url` (required) |
| `get_video_details` | 1 credit | `video_url` (required) |
| `get_video_comments` | 1 credit per page | `video_url` (required), `continuation` (with the same `video_url`) |
| `list_playlist_videos` | 1 credit per page | `playlist` (URL or ID), `continuation` |
| `get_credits` | Free | none |

1 credit is charged per successful request, with or without `timestamps` or `translate`. Failed or rate-limited calls are not charged.

**AI transcripts.** `create_ai_transcript` starts a paid job, so it is a separate tool. `mode: "auto"` (default) returns captions when the video has any (1 credit), otherwise an AI speech-to-text transcript of the audio; `mode: "generate"` always makes one. An AI transcript costs 3 credits per minute of video, rounded up, minimum 3 (a 30-minute video is 90 credits), for videos up to 4 hours; live and upcoming streams are refused. Quote the cost before asking for one (`get_video_details` gives the length). Re-reading your own AI transcript within 24 hours costs 0, and credits are refunded automatically if generation fails. `language` is the language spoken (leave it out to use the video's own audio language); there is no `translate`. A long video answers with a `job_id` instead of text: call `get_transcript_job` with it about every 5 seconds until the transcript comes back (polling is free; jobs are kept 7 days).
