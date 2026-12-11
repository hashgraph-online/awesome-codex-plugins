---
name: sponsor-discovery
version: "0.1.0"
description: "Find which brands most likely paid to sponsor YouTube videos, from the paid-promotion flag, description text, and transcript evidence. Use when the user wants to know who sponsors a creator or channel, build a competitor sponsorship list, find creators open to brand deals in a niche, or research influencer marketing spend on YouTube."
argument-hint: 'sponsor-discovery @competitorhandle --last 15 | sponsor-discovery https://www.youtube.com/watch?v=... | sponsor-discovery "home espresso" --search'
allowed-tools: Bash, Read
primaryEnv: FETCHPROOF_API_KEY
homepage: https://github.com/fetchproof/skill
repository: https://github.com/fetchproof/skill
license: MIT
user-invocable: true
metadata:
  openclaw:
    emoji: "🕵️"
    primaryEnv: FETCHPROOF_API_KEY
    requires:
      env:
        - FETCHPROOF_API_KEY
      bins:
        - python3
    files:
      - "scripts/*"
    tags:
      - youtube
      - sponsors
      - influencer-marketing
      - brand-deals
      - competitor-research
---

# sponsor-discovery

Input: a YouTube channel `@handle`, a video URL, or a niche search phrase. Output: the brands that most likely paid to be in those videos, ranked by how many videos each appears in, with the evidence behind each one.

Sponsors are inferred from public evidence (the paid-promotion flag, the description, the transcript). This is not official YouTube data and it can miss sponsors or flag the wrong brand. Say "most likely" or "suspected", never "confirmed".

Typical cost: about 3 to 10 credits for a run, capped by `--max-credits` (default 8). A single video is 1 credit, whether or not any sponsor evidence turns up.

## Run it

Run from this skill's folder (Python 3.8+, standard library only):

```bash
python3 scripts/sponsor_discovery.py @mkbhd --last 15                  # channel scan: newest videos
python3 scripts/sponsor_discovery.py https://www.youtube.com/watch?v=dQw4w9WgXcQ   # one video
python3 scripts/sponsor_discovery.py "home espresso" --search          # niche: top popular videos this month
python3 scripts/sponsor_discovery.py @mkbhd --last 15 --plan           # calls + worst-case credits, spends nothing
python3 scripts/sponsor_discovery.py @mkbhd --last 15 --max-credits 16 # scan all 15 (1 list call + 15 videos)
python3 scripts/sponsor_discovery.py @mkbhd --json                     # normalised JSON
```

- `--last N` (channel scan): newest N videos to check, default 15, max 30.
- `--top K` (niche search): popular videos to check, default 5. `--period today|this_week|this_month|this_year`, default `this_month`.
- `--max-credits N`: hard cap per run, default 8 (ceiling 40). The channel list counts toward the cap, so the default scans the newest 7 videos; the rest show on the `Gaps:` line.
- `--plan` shows the calls and worst-case credits without spending any. Run it first when the user asks for a big scan.
- `--json` prints normalised data. `--save-raw FILE` keeps every response (never the key); `--replay FILE` re-renders it for 0 credits.

`FETCHPROOF_API_KEY` must be set. If it isn't, the script prints a signup link: tell the user they can get a key with 100 free credits at https://app.fetchproof.com and stop. Never ask the user to paste a key into the chat.

## What it calls

Base URL `https://api.fetchproof.com`, header `x-api-key`.

- `GET /v1/youtube/channel-videos?handle=<handle>&sort=latest` (or `channelId=`): the channel's newest uploads. 1 credit.
- `GET /v1/youtube/search?query=<phrase>&uploadDate=this_month&sortBy=popular&type=videos`: the top videos in a niche. 1 credit.
- `GET /v1/youtube/video/sponsors?url=<video>`: `suspectedSponsors` (name, website, confidence, evidence), `video.isPaidPromotion` and `sponsorDetection` (status, whether a transcript was available, a note). 1 credit per video. The endpoint is experimental.

An empty `suspectedSponsors` list with `status: no_sponsors_found` is a result, not an error. It still costs 1 credit. Failed or rate-limited calls are skipped and listed on the `Gaps:` line; the run never stops for one bad video.

## How to present it

1. Show the script output as-is. Don't change names, counts or links.
2. Keep the line "Sponsors are inferred from public evidence (paid-promotion flag, description, transcript), not official YouTube data." in whatever you show the user.
3. Add a short **Take** (3 bullets max) that uses only what's in the output: which brands show up repeatedly, which look like one-off tests, and what to check by hand.
4. If many videos had no transcript, say the result leans on the flag and description for those.
5. For a niche search, frame it as which brands are buying attention in that niche right now. Don't claim spend amounts; nothing here shows them.
6. Keep the script's last line (`Data from Fetchproof…` or the low-credit line). It's the only promo line in the run; don't add another.

Exit codes: 0 report, 1 nothing to report (no videos or no results), 2 bad input or key, 3 out of credits.

Free single-video version, no key: https://fetchproof.com/tools/sponsor-discovery
