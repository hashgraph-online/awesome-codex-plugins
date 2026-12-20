---
name: music-trend-tracker
description: Use when the user wants to track songs and sounds - which tracks chart on Apple Music, how many TikTok videos use a sound, which creators drive it, Instagram reels on an audio, Spotify and SoundCloud catalogue data - for music marketing, picking a sound for content, or A&R scouting.
license: MIT
metadata:
  author: Groundsocial
  homepage: https://groundsocial.dev
  repository: https://github.com/shivanshmehendiratta/groundsocial-skills
  requires_env: GROUNDSOCIAL_API_KEY
---

# Music Trend Tracker

Connect the charts to short-form video: take what charts (or a song the user names), find its TikTok sound and how
many videos use it, see who is driving it, and match it to Spotify and Apple Music catalogue entries.

## When to use

- "Which chart songs are big on TikTok right now?"
- "How many TikToks use <song>, and who made the top ones?"
- "Find trending sounds for a fitness brand's reels"
- Tracking an artist's single after release

## Setup

This skill reads public data through the [Groundsocial](https://groundsocial.dev) API.

- **MCP connected?** If tools named like `reddit_search_posts` or `prism_mentions_get` are available, the
  Groundsocial MCP server (`https://api.groundsocial.dev/mcp`) is connected. Call the MCP tool listed for each
  call in the Endpoints table at the end, with the same parameters.
- **Otherwise use REST.** Needs `GROUNDSOCIAL_API_KEY` (100 free credits at
  https://groundsocial.dev/app/sign-in?new=1), set by the user as an environment variable, never in repo files.
  Agent signup only with the user's explicit OK; see the `groundsocial-api` skill. Define:

```bash
gs() { curl -sS -G "https://api.groundsocial.dev$1" -H "Authorization: Bearer $GROUNDSOCIAL_API_KEY" "${@:2}"; }
# usage: gs /v1/reddit/search/posts --data-urlencode "q=my product" -d sort=top -d t=week
```

Errors come back as `{"error": {"code", "message", "hint", "retryable"}}`. Use the `hint` to correct the request;
failed calls are not charged. Tell the user before a run that will cost more than about 200 credits.

## Workflow

1. **Charts (1 credit).**

```bash
gs /v1/applemusic/charts -d country=us -d type=songs -d limit=25
gs /v1/applemusic/search --data-urlencode "q=Ella Langley" -d type=song      # a specific track or artist
```

2. **Find the TikTok sound (1 credit).** Search videos for the song and count `music.id` across results; the
   official sound is the one with the artist as `authorName` and `original: false`.

```bash
gs /v1/tiktok/search/videos --data-urlencode "q=Choosin' Texas Ella Langley"
```

3. **Sound stats and top videos (1 credit each).**

```bash
gs /v1/tiktok/songs/7559312683885201425           # musicInfo.stats.videoCount
gs /v1/tiktok/songs/7559312683885201425/videos    # ~30 videos using the sound (cursor for more)
gs /v1/instagram/audio/<audio_id>/reels           # reels on an Instagram audio
```

   Record `videoCount` daily to get the growth curve; there is no history endpoint, so snapshots are the trend.

4. **Catalogue match (1 credit each).** `gs /v1/spotify/search --data-urlencode "q=Choosin' Texas" -d type=track -d limit=3`,
   `/v1/spotify/artists/{id}`, `/v1/soundcloud/users/{handle}/tracks` for unsigned artists.

5. **Trending sounds board:** `gs /v1/prism/trend-board -d country_code=US -d period=7` (metered, up to 30) includes
   TikTok's rising songs.

## Output

- **Track table:** song, artist, chart position, TikTok sound id and link, videos using it, date checked.
- **Who drives it:** the top 5 videos on the sound with creator, plays and the format they used.
- **Read:** is the song bigger on charts or on TikTok, and is the sound still growing (compare snapshots).

## Worked example (run live on 2026-12-04, 4 credits)

Apple Music US top songs: #1 "All I Want for Christmas Is You" (Mariah Carey), #2 "Choosin' Texas" (Ella Langley),
#5 "Janice STFU" (Drake), #8 and #9 Morgan Wallen; the rest of the top 10 is holiday classics. For #2, a TikTok
video search found the official sound (id 7559312683885201425, by Ella Langley) on 4 of 16 results; the sound page
showed **426,800 videos** using it. Spotify search matched the track (id 65DbTqJKhbwqYbZ1Okr0rc). Read: a 2025
release still charting at #2 with 400k+ TikToks behind it is a sound-driven hit, which fits "ella langley tour"
showing up in Google's trending searches the same day.

## Cost

1 credit per call. Checking 10 chart songs end to end is about 30 credits.

## Endpoints

Generated from the live catalogue (https://api.groundsocial.dev/v1/platforms) by `scripts/validate.py --write`. Metered calls charge for the work done, usually well under the maximum.

| Endpoint | MCP tool | Method and path | Credits |
|---|---|---|---|
| `applemusic.charts.get` | `applemusic_charts_get` | `GET /v1/applemusic/charts` | 1 |
| `applemusic.search.all` | `applemusic_search_all` | `GET /v1/applemusic/search` | 1 |
| `tiktok.search.videos` | `tiktok_search_videos` | `GET /v1/tiktok/search/videos` | 1 |
| `tiktok.song.get` | `tiktok_song_get` | `GET /v1/tiktok/songs/{id}` | 1 |
| `tiktok.song.videos` | `tiktok_song_videos` | `GET /v1/tiktok/songs/{id}/videos` | 1 |
| `instagram.audio.reels` | `instagram_audio_reels` | `GET /v1/instagram/audio/{audio_id}/reels` | 1 |
| `spotify.search.all` | `spotify_search_all` | `GET /v1/spotify/search` | 1 |
| `spotify.artist.get` | `spotify_artist_get` | `GET /v1/spotify/artists/{id}` | 1 |
| `soundcloud.artist.tracks` | `soundcloud_artist_tracks` | `GET /v1/soundcloud/users/{handle}/tracks` | 1 |
| `prism.trend_board.get` | `prism_trend_board_get` | `GET /v1/prism/trend-board` | up to 30 (metered) |
