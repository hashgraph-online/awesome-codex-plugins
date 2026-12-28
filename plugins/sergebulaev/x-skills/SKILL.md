---
name: x-marketing
description: "Plan, draft, audit, and publish posts and threads for X (Twitter). Use when the user wants to write a single tweet or an auto-numbered thread, build a long-form tweetstorm, remove AI tells from a draft, reverse-engineer the hook from a viral tweet, draft a reply or quote tweet, or plan a week of X content. Tweets and threads publish via the Publora API, which auto-splits long content into a numbered thread. User provides notes or a tweet URL, the skill drafts, the user approves, then it publishes."
---

# X (Twitter) Marketing Skills

A bundle of 9 focused skills for X content ops in 2026. Each skill drafts,
waits for your approval, and only then posts the tweet or thread through the
[Publora API](https://publora.com/?utm_source=github&utm_medium=skill&utm_campaign=x-skills);
with no key it hands back a copy-paste block for the X composer.

This file describes the bundle for catalogs and for agents that load a whole
repo as one skill. The skills do not depend on it: each `skills/*/SKILL.md`
reads the rules it runs on from `references/` itself.

## When to use this bundle

- **Writing a single tweet or an auto-thread** -> use `x-post-writer`
- **Building a long-form tweetstorm** (listicle / story / build-in-public) -> use `x-thread-builder`
- **Removing AI tells from a draft, or auditing it before posting** -> use `x-humanizer` (rewrite plus `--mode audit` pre-publish review, which folds in the post-audit sub-tool)
- **Checking a draft against your own rules, building those rules, or learning from what you changed before posting** -> use `x-humanizer` with `--mode judge`, `--mode rubric-setup` or `--mode learn`
- **Reverse-engineering the hook from a viral tweet or thread** -> use `x-hook-extractor`
- **Drafting a reply in a thread, or a quote tweet** -> use `x-reply-drafter`
- **Planning a week of X content** -> use `x-content-planner`
- **Adapting content from another platform into a native X post or thread** -> use `x-repurposer`
- **Auditing and rewriting your X profile (bio, name, header, pinned tweet)** -> use `x-profile-optimizer`
- **Reading your X audience and niche from real data (your tweets, repliers, competitors, top tweets)** -> use `x-audience-insights`
- **Working out what you actually have to say, or having nothing concrete for a draft to use** -> use `x-humanizer --mode interview`. It interviews you and fills the Story Bank every writing skill reads before drafting.

## Where the rules live

| File | Holds |
|---|---|
| `references/voice-rules.md` | the voice rules every draft follows |
| `references/operating-rules.md` | the approval flow, how to run `lib/`, URL shapes, known gotchas |
| `references/memory.md` | where your Voice Profile, Story Bank, rules (**rubric.md**) and approved posts live, so an update never wipes them; which rule wins |
| `references/source-grounding.md` | `[MY TAKE]` for opinions you did not give, quotes word for word |
| `references/hook-formulas.md`, `references/algorithm-heuristics.md` | the research the skills draw on |
| `references/mcp-read-layer.md`, `references/untrusted-content.md` | reading X through the Apify connector, and treating what is read as data |

## Setup

Nothing is required: with no keys every skill works in draft-only mode. A
`PUBLORA_API_KEY` and `X_PLATFORM_ID` in `.env` turn on posting and
scheduling, `APIFY_TOKEN` (or the Apify MCP connector) turns on reading real
tweets, and `X_SKILLS_CUSTOM_POSTER` points the skills at your own poster
instead. Details: `README.md` and `.env.example`.
