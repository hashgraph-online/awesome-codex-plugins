# Live platform research

Phase 3 of the run: what is verified per platform, what may come from the cache, and the two opt-in studies. Read it before the first lookup.

## What to record

Per platform, record with a checked-on date: post length cap (and whether it differs by account tier — X notably does), media formats and whether media is mandatory — including which raster formats upload cleanly (JPEG and PNG near-universally; WebP varies by platform and by year — verify, never assume), link handling (clickable? previewed? deprioritized?), hashtag norms, editor type (plain / markdown / rich), promo and disclosure rules, and anything that gates publication (group admin approval, editorial review on hackernoon, subreddit rules). `references/platforms.md` lists what to look for per platform; it deliberately does not carry the numbers.

## The cache

The research is cached, the cache is dated, and the dates are checked. Findings go to `platform-cache.md` beside the campaign folders (one file per machine, shared across campaigns), each entry carrying its platform, its values, its source URL and its checked-on date; the manifest still records the values this campaign used, so a campaign stays readable on its own. On every run, entries younger than 30 days are reused as-is and reported as reused with their date; older entries are re-verified. A cache entry records the page that was actually opened: a value recalled from memory, inferred from a search-result snippet, or written from a URL that did not load is not a source and does not enter the cache — record the failure to reach it and treat the value as unresearched. A plausible-looking URL is not evidence that it resolves, and a limit written down from memory ages invisibly, which is the failure the checked-on date exists to prevent. Three things are re-checked every run regardless of age, because they change without notice and cost the most when stale: the rules of the specific subreddit, group, community or server being targeted; anything the user's account tier affects; and any platform whose previous entry was itself a guess.

## Reddit

Reddit gets extra diligence: fetch the chosen subreddit's rules and check them for self-promotion restrictions. A subreddit that bans promotion gets flagged to the user with the option to pick another target — writing a post that moderators will remove is worse than writing none.

## Posting times

Best time to post — not researched on an ordinary run. `references/best-time-to-post.md` ships with the windows already measured, so the run asks one question at the start of this phase and does what the answer says: **use the shipped table (recommended)**, naming its checked date · **rescan the sources now**, which re-researches the selected platforms from current engagement studies and platform creator resources and rewrites the table. `--refresh-times` answers the second without asking.

A rescan follows the file's own refresh rule: a row changes only where a current published study says something different, it keeps its basis and sample size, its checked date moves, and the run reports what changed. A row nobody found new data for keeps its old date. These are aggregate heuristics either way, so prefer windows to minute-precision claims, convert them into the publication timezone (studies state audience-local times), and say when sources disagree instead of averaging them into false confidence. The user's own knowledge of their audience overrides both the table and a rescan, and the publisher's `publish-state/performance.md` overrides all three where it holds three or more posts for that platform.

## Proven posts

Proven posts — opt-in, asked in the same round as the best-time question: **no (default)** · **study what already works on these platforms**, which reads outliers in the product's niche per `references/outlier-patterns.md` and writes `outlier-patterns.md` into the campaign folder. The cards describe shapes only; nothing from those posts becomes a claim, and nothing is copied.

## Conflicts with the interview

Surface conflicts between the interview and reality now: article platforms (`hackernoon`, `devto`) at 3/day for a month is spam by any editorial standard — propose a per-platform frequency override (e.g., 1–2 articles per campaign) and let the user decide. Record all overrides in the manifest.
