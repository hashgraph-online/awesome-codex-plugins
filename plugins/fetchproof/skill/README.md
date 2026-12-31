# Fetchproof skills: creator teardowns, viral hooks, Meta ad research, YouTube transcripts, Reddit pain points, sponsor discovery, link-in-bio

[![License: MIT](https://img.shields.io/github/license/fetchproof/skill)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/fetchproof/skill)](https://github.com/fetchproof/skill/stargazers)

Seven Agent Skills for Claude Code, Codex, and Cursor. They pull live public data that your model can't fetch on its own.

| Skill | Give it | You get | Credits |
|---|---|---|---|
| [`creator-teardown`](skills/creator-teardown/SKILL.md) | a YouTube, TikTok, Instagram, or X handle | profile stats, top posts, spoken hooks, engagement rate, posting cadence | about 3 |
| [`viral-hooks`](skills/viral-hooks/SKILL.md) | a niche or keyword | YouTube or TikTok videos ranked by views ÷ audience size, with the spoken hook from the first 15 seconds of the top outliers | 4 to 10 |
| [`meta-ad-spy`](skills/meta-ad-spy/SKILL.md) | a brand or Facebook page name | its active Facebook and Instagram ads grouped by format, CTA, landing page, reused hook, and how long each ad has run | about 3 |
| [`youtube-transcript`](skills/youtube-transcript/SKILL.md) | a video URL or a channel `@handle` | the transcript as plain text, timestamped lines, or JSON chunks for RAG | 1 per video |
| [`reddit-pain-points`](skills/reddit-pain-points/SKILL.md) | a topic and 1 to 5 subreddits | what people complain about, ask for, say about price, and which tools they switch between, as linked quotes | 2 per subreddit |
| [`sponsor-discovery`](skills/sponsor-discovery/SKILL.md) | a channel `@handle`, a video URL, or a niche | who most likely paid to sponsor each recent video, aggregated into a ranked sponsor list | about 3 to 10, capped |
| [`link-in-bio`](skills/link-in-bio/SKILL.md) | Linktree usernames or URLs, one or a list | every link sorted into socials, contact email, own shop, newsletter and possible brand deals, plus a CSV | 1 per page, 0 if cached |

```
npx skills add fetchproof/skill
```

Claude Code plugin:

```
/plugin marketplace add fetchproof/skill
/plugin install fetchproof@fetchproof
```

Works with Claude Code, Cursor, Codex, and other [Agent Skills](https://agentskills.io) hosts. Add `-g` for all projects, or `-a claude-code` / `-a cursor` / `-a codex` to target one. To install by hand, copy a folder from `skills/` into your agent's skills folder (for example `~/.claude/skills/`).

All seven use one key (`FETCHPROOF_API_KEY`) and Python 3.8+ with no dependencies.

Looking for outlier finding, competitor ad diffs over time, comment mining and batch transcripts across YouTube, TikTok and Facebook? See [fetchproof/social-research-skills](https://github.com/fetchproof/social-research-skills).

## creator-teardown

![Real creator-teardown run on YouTube @MrBeast from a new account: 529M subscribers, top 10 of the last 30 videos by views, charged 3 credits, 94 remaining](examples/teardown-mrbeast.png)

Real run, `creator-teardown https://www.youtube.com/@MrBeast`, 30 Nov 2026 at 3:51 PM CT, installed with `npx skills add fetchproof/skill` on a new account: 4 calls, charged 3, 94 remaining. YouTube walled the transcript call for this free account (402 requires_paid_pack, not charged), so the run says so in one line and keeps going. Unedited output: [examples/mrbeast.md](examples/mrbeast.md).

And a TikTok-only creator: `creator-teardown @khaby.lame` → [examples/khaby-lame.md](examples/khaby-lame.md) (real run, same day, new account; header and credits line reformatted to the current output, numbers unchanged).

### What you get

Give it a handle or profile URL. You get:

- Profile stats (subscribers or followers)
- Posting cadence and median views over the recent posts
- Engagement rate
- The top 10 of the last 30 posts, by views (change the table size with `--rows`)
- Spoken hooks from transcripts of the top videos, when they're available
- A short "what works" teardown, with the denominator behind every claim
- A `Gaps:` line when a call is blocked or returns no data

Works on **YouTube, TikTok, Instagram, and X**.

| Platform | Calls | Credits |
|---|---|---|
| YouTube | channel, recent videos, 2 transcripts, top video stats | about 3, at most 5 |
| TikTok | profile, recent videos, 2 transcripts | about 3, at most 4 |
| Instagram | profile (includes the recent grid) | 1–2 |
| X | profile, recent posts | 2 |

### Cost per run

A typical YouTube or TikTok teardown costs about 3 credits — the MrBeast example above was charged 3. Each run is capped at 5 credits by default (`--max-credits`). Empty transcripts, errors, and blocked calls cost nothing.

New accounts get 100 free credits at signup, plus 100 more for saying how you found us. Credits are prepaid and never expire. There is no subscription.

One-time packs:

| Pack | Price | Credits | Per 1,000 credits |
|---|---|---|---|
| Freelance | $27 | 25,000 | $1.08 |
| Pro | $79 | 100,000 | $0.79 |
| Studio | $149 | 250,000 | $0.60 |
| Business | $297 | 500,000 | $0.59 |

Errors, blocked or timed-out requests, invalid requests and cache hits cost nothing. A not-found or empty result is charged only where that operation's published cost says so. [fetchproof.com/pricing](https://fetchproof.com/pricing?utm_source=fetchproof-skill&utm_medium=skill&utm_content=result)

## viral-hooks

Ask your agent:

> find outlier videos about home espresso and show me their hooks
> what's blowing up on tiktok for meal prep?

Or run it:

```
cd skills/viral-hooks
python3 scripts/viral_hooks.py "home espresso"                              # YouTube, this month
python3 scripts/viral_hooks.py "home espresso" --type shorts --period this_week
python3 scripts/viral_hooks.py "meal prep" --platform tiktok
python3 scripts/viral_hooks.py "home espresso" --json
```

It searches for the popular videos in a niche and looks up each creator's subscriber or follower count. Videos are then ranked by views divided by that number. A 2M-view video from a 40K-subscriber channel ranks above a 5M-view video from a 20M channel. For the top three it pulls the transcript and keeps the first ~15 seconds, skipping `[Music]`-style tags.

TikTok runs cost about 4 credits because follower counts come back with the search. YouTube costs 6 to 10, depending on how many different channels show up. Runs are capped at 10 credits by default (`--max-credits`).

## meta-ad-spy

Ask your agent:

> what ads is Liquid Death running?
> meta ad teardown of Gymshark in the UK

Or run it:

```
cd skills/meta-ad-spy
python3 scripts/meta_ad_spy.py "Nike"                       # US, up to 2 pages of active ads
python3 scripts/meta_ad_spy.py "Gymshark" --country GB
python3 scripts/meta_ad_spy.py "Nike" --page-id 15087023444  # skip the name lookup
python3 scripts/meta_ad_spy.py "Nike" --json                 # one row per ad
```

It finds the brand's Facebook page, reads its active ads from the Meta Ad Library, and writes a markdown report with these sections:

- format mix (image, video, carousel, catalog)
- how long the ads have been running, bucketed
- calls to action and landing domains
- opening lines reused across several ads
- the five longest-running ads, with links to the Ad Library. If a brand has kept paying for an ad for months, it's probably working.
- the newest tests

The page lookup costs 1 credit and each page of ads costs 1. Empty pages cost nothing. The Ad Library doesn't publish spend for commercial ads, so the report doesn't guess at it.

## youtube-transcript

Ask your agent:

> get the transcript of https://youtu.be/dQw4w9WgXcQ
> what has @mkbhd been talking about in his last 5 videos?

Or run it:

```
cd skills/youtube-transcript
python3 scripts/youtube_transcript.py "https://youtu.be/dQw4w9WgXcQ"                  # plain text
python3 scripts/youtube_transcript.py "https://youtu.be/dQw4w9WgXcQ" --format timestamped
python3 scripts/youtube_transcript.py "https://youtu.be/dQw4w9WgXcQ" --meta           # + title, channel, views, length
python3 scripts/youtube_transcript.py @mkbhd --latest 5
python3 scripts/youtube_transcript.py URL --format chunks --chunk-words 300            # JSON lines for embeddings
```

It accepts watch links, `youtu.be` links, Shorts, bare video ids, `@handles`, and `/channel/UC...` URLs. `--format chunks` writes one JSON object per line with `video_id`, `url`, `title`, `start`, `start_ms`, `end_ms`, and `text`, which you can feed straight into a vector store.

Each transcript costs 1 credit. A video with no captions costs 0, and the script skips it and says so. `--meta` adds 1 credit per video. A channel's video list costs 1.

## reddit-pain-points

Ask your agent:

> what do freelancers complain about with invoicing? check r/freelance and r/smallbusiness
> find product ideas in r/MealPrepSunday around meal prep

Or run it:

```
cd skills/reddit-pain-points
python3 scripts/reddit_pain_points.py invoicing --sub freelance --sub smallbusiness
python3 scripts/reddit_pain_points.py "meal prep" --sub MealPrepSunday --timeframe month
python3 scripts/reddit_pain_points.py invoicing --sub freelance --comments-only   # 1 credit per subreddit
python3 scripts/reddit_pain_points.py invoicing --sub freelance --json
```

It searches comments and posts in each subreddit for the topic, drops obvious self-promo ("I built…", founders pitching their app), and sorts what's left into complaints, requests for a tool or fix, price talk, and people switching tools. Each quote keeps its score, date and link, so you can go read the thread. It also lists the tools people name and the recent threads asking about the topic.

Each subreddit costs 2 credits (comments and posts), or 1 with `--comments-only`. Empty pages and errors cost nothing. Real run on r/freelance and r/smallbusiness: [examples/reddit-invoicing.md](examples/reddit-invoicing.md).

## sponsor-discovery

Ask your agent:

> who sponsors @mkbhd's last 15 videos?
> find brands buying ads in the home espresso niche
> who sponsored https://www.youtube.com/watch?v=dQw4w9WgXcQ?

Or run it:

```
cd skills/sponsor-discovery
python3 scripts/sponsor_discovery.py @mkbhd --last 15                 # channel scan, newest videos first
python3 scripts/sponsor_discovery.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"   # one video, full evidence
python3 scripts/sponsor_discovery.py "home espresso" --search         # popular videos in a niche this month
python3 scripts/sponsor_discovery.py @mkbhd --last 15 --plan          # calls + worst-case credits, spends nothing
python3 scripts/sponsor_discovery.py @mkbhd --last 15 --max-credits 16 --json
```

It checks each video's paid-promotion flag and description, then groups the brands it finds by how many videos they appear in. The report has a ranked sponsor table, the evidence behind each brand, and a `Gaps:` line for videos it couldn't check.

Sponsors are inferred from YouTube's paid-promotion flag and the video description, not official YouTube data. Treat the list as "most likely", and open the linked videos to confirm anything that matters. The paid-promotion flag is set by creators and is often missing.

A channel scan costs 1 credit for the video list plus 1 per video. A single video costs 1, even when no sponsor evidence turns up. The default cap is 8 credits (`--max-credits`), which scans the newest 7 videos; raise it to scan more. Want to try one video first without a key? [fetchproof.com/tools/sponsor-discovery](https://fetchproof.com/tools/sponsor-discovery) is a free web version.

## link-in-bio

Ask your agent:

> what does jeffnippard have on his linktree?
> get the business emails and shop links from these 20 linktrees (paste list)

Or run it:

```
cd skills/link-in-bio
python3 scripts/link_in_bio.py jeffnippard
python3 scripts/link_in_bio.py https://linktr.ee/mkbhd emmachamberlain
python3 scripts/link_in_bio.py --file creators.txt --plan           # calls + worst-case credits, spends nothing
python3 scripts/link_in_bio.py --file creators.txt --max-credits 30 --csv > links.csv
```

It reads each Linktree page and sorts the links into contact and booking, possible brand deals (codes, % off, free trials, affiliate links), own shop and products, newsletter, socials, and podcast or music. With more than one page you also get a summary table and any deal domains that show up on several pages. `--csv` gives one row per link for a sheet.

"Possible brand deals" is a guess from titles and URLs. Check anything that matters by hand. Want to know who pays for the creator's YouTube videos next? Run `sponsor-discovery` on their channel, or try one video free at [fetchproof.com/tools/sponsor-discovery](https://fetchproof.com/tools/sponsor-discovery).

Each page costs 1 credit. Pages your account fetched in the last 7 days come back from cache for 0. The default cap is 10 credits per run (`--max-credits`). Only Linktree for now.

## Meta and Google Ad Library

Fetchproof gives you programmatic access to the Meta Ad Library and the Google Ad Library (Ads Transparency Center) with just an API key: no Meta identity verification and no subscription. `meta-ad-spy` ([source](skills/meta-ad-spy/SKILL.md)) builds a teardown from a brand's active Meta ads, and `competitor-ad-diff` ([source](https://github.com/fetchproof/social-research-skills/tree/main/skills/competitor-ad-diff)) in social-research-skills tracks Meta and Google ads across runs.

**Meta Ad Library (Facebook and Instagram ads)**

- `GET /v1/facebook/adLibrary/search/ads`: search ads by keyword, with country, language, status, media type, ad type, sort and date-range filters
- `GET /v1/facebook/adLibrary/search/companies`: find an advertiser's Ad Library page id by name
- `GET /v1/facebook/adLibrary/company/ads`: one advertiser's ads by `pageId` or `companyName`, with the same filters

**Google Ad Library (Ads Transparency Center)**

- `GET /v1/google/adLibrary/advertisers/search`: find an advertiser id by name (`region` for non-US advertisers)
- `GET /v1/google/company/ads`: an advertiser's ads by `domain` or `advertiser_id`, with first-shown and last-shown dates where Google publishes them

All paths are on `https://api.fetchproof.com` and take the `x-api-key` header. Walkthroughs: [Facebook Ad Library API guide](https://fetchproof.com/guides/facebook-ad-library-api) and [Google Ads Transparency API guide](https://fetchproof.com/guides/google-ads-transparency-api).

## MCP and status

Fetchproof also runs a hosted MCP server at `https://api.fetchproof.com/mcp` (send the key as `Authorization: Bearer <key>` or `x-api-key`). The unscoped endpoint lists one tool per published operation. Add `?platforms=` to load only the platforms you use, plus the account and job tools, which keeps the tool list small and saves context tokens:

- `https://api.fetchproof.com/mcp?platforms=tiktok,instagram`
- `https://api.fetchproof.com/mcp?platforms=facebook,google`

Each tool result includes `credits_charged` and `cache_hit`. Setup for Claude, Cursor and Codex is in the [MCP docs](https://docs.fetchproof.com/mcp). The daily endpoint checks are on the [status page](https://fetchproof.com/status).

## Get an API key

1. Sign up at [app.fetchproof.com](https://app.fetchproof.com/?utm_source=fetchproof-skill&utm_medium=skill&utm_content=result) and copy your API key.
2. `export FETCHPROOF_API_KEY=...` in your shell profile, or set it in your agent's environment.

Don't paste the key into a chat.

## Using creator-teardown

Ask your agent:

> tear down @khaby.lame
> what's working for youtube.com/@MrBeast?
> creator teardown of @nike on instagram

Or run the script yourself (Python 3.8+, no dependencies):

```
cd skills/creator-teardown
python3 scripts/creator_teardown.py @khaby.lame
python3 scripts/creator_teardown.py https://www.youtube.com/@MrBeast
python3 scripts/creator_teardown.py nike --platform instagram
python3 scripts/creator_teardown.py @khaby.lame --plan        # calls + worst-case credits, spends nothing
python3 scripts/creator_teardown.py @khaby.lame --json        # normalised data
python3 scripts/creator_teardown.py @khaby.lame --max-calls 4 # hard cap on calls, free ones included
```

## FAQ

**How do I analyze a YouTube or TikTok competitor with Claude Code?**
Install the skill, set `FETCHPROOF_API_KEY`, and ask something like "what's working for youtube.com/@MrBeast?" or "tear down @khaby.lame".

**Does this work with Codex and Cursor?**
Yes. `npx skills add fetchproof/skill` works with Claude Code, Cursor, Codex, and other Agent Skills hosts. Claude Code can also install it as a plugin with the `/plugin` commands above.

**Does creator-teardown work on Instagram and X?**
Yes. Pass a profile URL, or a bare handle with `--platform instagram` or `--platform x`. A bare handle defaults to TikTok.

**How much does a creator teardown cost?**
About 3 credits for a typical run. New accounts get 100 free credits, plus 100 for saying how you found us. Credits are prepaid, never expire, and failed requests cost nothing. One-time packs are Freelance ($27, 25,000 credits), Pro ($79, 100,000), Studio ($149, 250,000) and Business ($297, 500,000).

**How do I get a Fetchproof API key?**
Create an account at [app.fetchproof.com](https://app.fetchproof.com/?utm_source=fetchproof-skill&utm_medium=skill&utm_content=result) and copy the key. Keep it in your environment, not in a chat.

**Can I get YouTube transcripts without running a teardown?**
Yes. Use `youtube-transcript`. It takes a video link or a channel handle and returns the transcript as text, timestamped lines, or JSON chunks.

**How do I find outlier videos and hooks in my niche?**
Use `viral-hooks` with a keyword, for example "find outlier videos about home espresso". It ranks popular videos by views ÷ subscribers (YouTube) or followers (TikTok) and shows the opening lines of the top ones.

**How do I see a competitor's Facebook and Instagram ads?**
Use `meta-ad-spy` with the brand name, for example "what ads is Gymshark running?". It reads the brand's active ads from the Meta Ad Library and groups them by format, CTA, landing page, and run length.

**How do I find product ideas or customer pain points on Reddit?**
Use `reddit-pain-points` with a topic and the subreddits where your customers post, for example "what do freelancers hate about invoicing? use r/freelance and r/smallbusiness". You get linked quotes grouped into complaints, requests, price, and switching.

**How do I find out who sponsors a YouTube creator?**
Use `sponsor-discovery` with the channel handle, for example "who sponsors @mkbhd's last 15 videos?". It checks each video's paid-promotion flag and description and ranks the brands that most likely paid to appear. The results are inferred, not official. To check a single video without a key, use the free tool at [fetchproof.com/tools/sponsor-discovery](https://fetchproof.com/tools/sponsor-discovery).

**How do I pull the links or business email from a creator's Linktree?**
Use `link-in-bio` with the username or URL, or a file of them. It returns every link grouped into contact, shop, newsletter, socials and possible brand deals, and the email if the page lists one. `--csv` writes one row per link.

**What if a YouTube transcript or another call is blocked?**
The run continues. Misses show on a `Gaps:` line. A free account may see `requires_paid_pack` on some transcript calls; those calls are not charged.

## How it works

- One API, one header: `x-api-key` against `https://api.fetchproof.com`.
- Every response is checked, not trusted: each call is classified as data, blocked, absent or no-data, and only data reaches the report. Misses show on a `Gaps:` line.
- Hard credit cap per run (`--max-credits`, default 5). Silent videos return empty transcripts, which are free, so it moves on to the next top video.
- One line about Fetchproof at the end of a run, never more.

## Tests

```
python3 -m unittest discover -s tests
```

Mocked fixtures only. No network, no key. `FETCHPROOF_LIVE=1` adds one live YouTube transcript check (at most 1 credit): a transcript or a `requires_paid_pack` 402 passes; `success: true` with no transcript fails.

## License

MIT
