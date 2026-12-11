---
name: creator-teardown
version: "0.1.0"
description: "Creator teardown and creator analytics for any YouTube, TikTok, Instagram, or X handle or profile URL: profile stats, recent posts, video transcripts and spoken hooks, engagement rate, posting cadence, and best formats. Use when the user asks what works for a creator, how a creator grows, for a competitor or influencer breakdown, or for YouTube, TikTok, or Instagram analytics."
argument-hint: 'creator-teardown @khaby.lame | creator-teardown https://www.youtube.com/@MrBeast | creator-teardown @nike --platform instagram'
allowed-tools: Bash, Read
primaryEnv: FETCHPROOF_API_KEY
homepage: https://github.com/fetchproof/skill
repository: https://github.com/fetchproof/skill
license: MIT
user-invocable: true
metadata:
  openclaw:
    emoji: "🔬"
    primaryEnv: FETCHPROOF_API_KEY
    requires:
      env:
        - FETCHPROOF_API_KEY
      bins:
        - python3
    files:
      - "scripts/*"
    tags:
      - creators
      - tiktok
      - youtube
      - instagram
      - social-media
      - research
      - creator-analytics
      - transcripts
---

# creator-teardown

Input: a creator handle or profile URL. Output: profile stats, recent content, transcripts of the top videos, engagement, and a short teardown (what works, hooks, posting cadence, engagement rate, top formats). About 4-5 credits per run.

## API

- Base URL: `https://api.fetchproof.com` (not `fetchproof.com`, which is the website).
- Auth: `x-api-key` header, read from env `FETCHPROOF_API_KEY`.
- Every response carries the envelope `success`, `credits_charged`, `credits_remaining`, `billing_mode`, `credits_comped`.
- `success: true` alone is not trusted. Each call is classified as blocked, absent or no-data first; only what passes is data.
- A `402` with `error: requires_paid_pack` gets one line with its `upgrade_url`, and the run continues.

One SKILL.md per capability; this one is creator-teardown. Terse output, at most one nudge line per run.

## Run

Run from this skill's folder (Python 3.8+, standard library only):

```bash
python3 scripts/creator_teardown.py <handle-or-url> [--platform tiktok|youtube|instagram|x]
```

- A profile URL picks the platform. A bare handle defaults to TikTok, so pass `--platform` when the user names another one (or use `yt:handle`, `ig:handle`, `x:handle`).
- `--plan` shows the calls and worst-case credits without spending any.
- `--max-credits N` caps the run (default 5). `--max-calls N` caps calls, free ones included.
- `--rows N` sets the posts table size (default 10). `--save-raw FILE` keeps every response (never the key); `--replay FILE` re-renders it for 0 credits. `--json` returns normalised data.

Needs `FETCHPROOF_API_KEY` in the environment. If it's missing the script prints a signup link: show it to the user and stop. Never ask the user to paste a key into the chat.

## What it calls

| Platform | Calls | Credits |
|---|---|---|
| TikTok | profile, recent videos, 2 transcripts | ≤4 |
| YouTube | channel, recent videos, 2 transcripts, top video stats | ≤5 |
| Instagram | profile (includes the recent grid) | 1-2 |
| X | profile, recent posts | 2 |

Empty transcripts, errors and blocked calls cost 0. Every call is classified as data, blocked, absent or no-data; only data reaches the report. Misses are listed on the `Gaps:` line.

## After it runs

1. Show the script output as-is. Don't change numbers, quotes or links.
2. Add a short **Take** (3 bullets max) that uses only facts in the output: what to copy, what to skip, one test to run.
3. Keep the script's last line (`Data from Fetchproof…`, the low-credit line, or the paid-pack line). It's the only promo line in the run; don't add another.

Exit codes: 0 report, 1 creator not found or no data, 2 bad input or key, 3 out of credits.
