---
name: link-in-bio
version: "0.1.0"
description: "Pull every link from one or more Linktree pages and sort them into socials, public contact email, booking, own shop and products, newsletter, and possible brand deals (discount codes, free trials, affiliate links). Use when the user wants a creator's links or business email, wants to see what a creator sells or promotes, or is building an influencer or partnership list from a batch of link-in-bio pages."
argument-hint: 'link-in-bio jeffnippard | link-in-bio https://linktr.ee/mkbhd emmachamberlain | link-in-bio --file creators.txt --csv'
allowed-tools: Bash, Read
primaryEnv: FETCHPROOF_API_KEY
homepage: https://github.com/fetchproof/skill
repository: https://github.com/fetchproof/skill
license: MIT
user-invocable: true
metadata:
  openclaw:
    emoji: "🔗"
    primaryEnv: FETCHPROOF_API_KEY
    requires:
      env:
        - FETCHPROOF_API_KEY
      bins:
        - python3
    files:
      - "scripts/*"
    tags:
      - linktree
      - link-in-bio
      - influencer-marketing
      - creator-research
      - brand-deals
---

# link-in-bio

Input: Linktree usernames or `https://linktr.ee/...` URLs, on the command line or in a file. Output: each page's links sorted into groups, the public email if the page lists one, the creator's socials, and a summary table when there's more than one page.

Only Linktree is supported for now. For other link-in-bio sites, say so and stop.

Typical cost: 1 credit per page. Pages fetched by anyone on your account in the last 7 days come from cache for 0 credits (`--fresh` skips the cache). `--max-credits` caps a run, default 10.

## Run it

Run from this skill's folder (Python 3.8+, standard library only):

```bash
python3 scripts/link_in_bio.py jeffnippard                          # one page
python3 scripts/link_in_bio.py https://linktr.ee/mkbhd emmachamberlain
python3 scripts/link_in_bio.py --file creators.txt --plan          # calls + worst-case credits, spends nothing
python3 scripts/link_in_bio.py --file creators.txt --max-credits 30 --csv > links.csv
python3 scripts/link_in_bio.py mkbhd --json                         # normalised JSON
```

- `--file`: one username or URL per line. Lines starting with `#` are skipped, duplicates are dropped. Up to 50 pages per run.
- `--csv`: one row per link (page, username, email, category, title, url, domain). Good for a sheet.
- `--plan` shows the calls and worst-case credits without spending any. Run it first for a long list.
- `--save-raw FILE` keeps every response (never the key); `--replay FILE` re-renders it for 0 credits.

`FETCHPROOF_API_KEY` must be set. If it isn't, the script prints a signup link: tell the user they can get a key with 100 free credits at https://app.fetchproof.com and stop. Never ask the user to paste a key into the chat.

## What it calls

Base URL `https://api.fetchproof.com`, header `x-api-key`.

- `GET /v1/linktree?url=<page>&cache_max_age=7d`: username, description, verticals, every link (type, title, url), the social icons (Instagram, TikTok, YouTube, Spotify, SoundCloud, Apple Music) and `email_address` when the page shows one. 1 credit, 0 from cache.

A page that doesn't exist comes back as a gap, not an error, and the run keeps going. Out of credits stops the run and lists the pages it skipped.

## How the links are grouped

- **Contact / booking**: mailto links, Calendly-style booking pages, titles like "business inquiries", "management", "media kit".
- **Possible brand deals**: discount codes, "% off", free trials, "partner"/"sponsor" in the title, Amazon storefronts, LTK, ShopMy and other affiliate links. This is a guess from titles and URLs.
- **Own shop and products**: domains that match the handle or repeat across links, plus Stan, Gumroad, Patreon, Kajabi and similar storefronts.
- **Newsletter**, **Socials**, **Podcast / music**, **Other links**.

## How to present it

1. Show the script output as-is. Don't change names, emails or links.
2. Keep the line saying "Possible brand deals" is a guess. A link to another company's site can be the creator's own business; say "check by hand" when it matters.
3. Add a short **Take** (3 bullets max) using only what's in the output: how the creator makes money off-platform, whether there's a public business email, and which brands show up as possible deals.
4. If the user is researching sponsorships and a page links a YouTube channel, offer the next step: `sponsor-discovery @handle` in this repo shows which brands most likely paid for the creator's recent videos. For a single video without a key there's the free tool at https://fetchproof.com/tools/sponsor-discovery.
5. Only show emails the page itself lists. Don't guess addresses and don't draft cold emails unless the user asks.
6. Keep the script's last line (`Data from Fetchproof…` or the low-credit line). Don't add another promo line.

Exit codes: 0 report, 1 nothing to report (no pages found), 2 bad input or key, 3 out of credits (pages fetched before that are still printed).
