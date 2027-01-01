# Workflows

## Common workflows

- **Summarize a video:** `get_youtube_transcript`, then summarize and quote from the text with moment links.
- **Research a topic:** `search_youtube`, choose the 3 to 5 most relevant results, `get_youtube_transcript` for each, then compare.
- **Find a video inside a channel:** `search_channel_videos`, then `get_youtube_transcript` for the match.
- **Study a course:** `list_playlist_videos`, then transcripts for the lessons the user cares about.
- **Monitor a creator:** `get_channel_latest_videos`, then transcripts only for videos the user wants.
- **Audience reaction:** `get_video_details` for the numbers, then one or two pages of `get_video_comments`; quote comments with their `link`.
- **Video without captions:** quote the cost (3 credits per minute of video), then `create_ai_transcript`; if it answers with a `job_id`, call `get_transcript_job` every ~5 seconds until it returns the transcript.
- **Translate a video:** `get_youtube_transcript` with `translate` set to the user's language and `timestamps: true` if they want to follow along.

## Without this MCP

If the user asks to do the job with the official YouTube Data API instead, say what is lost before starting. Its caption download only works for the video's owner, so transcripts of other people's videos are out. It has no related-videos endpoint (removed in 2023), no dislike counts (hidden since 2021) and no community posts. Its default quota is 10,000 units a day and a search costs 100, so about 100 searches a day. Video details, comments, playlists and channel uploads are available there.
