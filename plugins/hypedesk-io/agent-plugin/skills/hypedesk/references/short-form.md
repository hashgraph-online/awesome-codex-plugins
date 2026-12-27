# Short-form video: make your own version of what went viral

Version 2026-11-30. For HypeDesk's viral Shorts collection, with its own tools (`search_shorts`,
`get_short`) and its own daily counts. Each Short in it went viral for a software product (SaaS, AI
tools, mobile apps, dev tools, productivity, e-commerce) and comes with HypeDesk's breakdown: the opening,
the beats with their timing, the format, a reusable **pattern** and a **template** with `[slots]` you
fill in for the user's product. The Shorts are YouTube Shorts; the patterns work on TikTok and
Instagram Reels too.

You make a **new** video, with the user's own product and footage. You never copy, save or
re-upload someone else's video.

## Find the patterns that fit

1. `search_shorts` with the product's niche (`saas`, `ai_tools`, `mobile_apps`, `dev_tools`,
   `productivity`, `ecommerce`) and its `product_types` (`web_app`, `mobile_app`, `browser_extension`,
   `api_or_library`, `cli`, `desktop_app`, `online_store`). The first page also lists every pattern
   with how many Shorts use it.
2. Prefer patterns with several Shorts behind them, and Shorts tagged `10x_plus` or `100x_plus`: they
   beat their own channel's usual reach, so the format did the work, not a big audience. A `1m_plus`
   Short with a `typical` outlier tag came from a big channel and proves less.
3. Open 2–3 Shorts of the pattern you pick with `get_short` (each costs one of today's Shorts
   details; opening one again today is free). Read the template, the beats and `adapt_for`.
4. The tags are HypeDesk's own (set on `tagged_on`), not YouTube metrics. Never present them as view
   counts.

## Fill the template for this product

- Fill every `[slot]` from the product's own facts (the submission kit): the real problem, the real
  result, the real audience. A template filled with invented results or fake testimonials is out
  (FTC rules on fake reviews cover AI-written ones).
- Write 10 opening lines, then pick the 3 strongest with the user. The opening names the
  problem or shows the result in the **first 2 seconds**; the product is on screen in the first 5.
- Keep the beat order and roughly the timing from the breakdown; change the words, the visuals and
  the example. Look at `do_not_copy`: the creator's face, voice, script wording, footage, music and
  characters stay theirs.
- Write the title from `title_pattern` when there is one. On YouTube the title works as a search
  query: put the problem or the product category in it.

## Produce it

- **Footage:** a screen recording of the real product doing the thing (the core asset), plus the user
  on camera only if they want to be. 9:16, 1080×1920, under 60 seconds unless the beats need more
  (Shorts allow up to 3 minutes).
- **First 5 seconds:** two or more shots, the product shown, a person on screen if one appears at all.
- **Captions** burned in (most people watch muted), large, inside the safe area (not the bottom fifth).
- **Sound:** the user's own voice-over, or music the user is licensed to use (YouTube's audio library;
  on TikTok business accounts only the Commercial Music Library).
- **AI:** if AI made realistic people, voices or scenes, the platform's AI label goes on (YouTube's
  altered-content setting, TikTok's AI-generated label). Never an AI persona presented as a real
  customer.
- **Paid or sponsored:** turn on the platform's paid-promotion disclosure.

## Post and track

- The user posts it from their own account. Draft the title, description (one link, the product's
  site) and hashtags (2–3, the niche and the product category); the user uploads.
- Record it with `add_tracking` (`place_kind: "other"`, the platform's name, the post URL) and note
  the pattern id, so the weekly review compares patterns, not just posts.
- Answer comments in the first hours. Judge a Short at 7 and 30 days (Shorts keep getting views from
  search for weeks); one weak post doesn't sink a pattern, three do.
- Post the same video natively on TikTok and Reels (re-export without another platform's watermark).

## Limits

`search_shorts` costs one of today's Shorts searches per call (pages too); `get_short` one Shorts
detail per new Short. These counts are separate from platforms and newsletters. The tools return
HypeDesk's analysis and a hypedesk.io link that plays the Short; they never return YouTube's titles,
channel names or counts.
