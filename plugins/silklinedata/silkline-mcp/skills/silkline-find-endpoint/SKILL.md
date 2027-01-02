---
name: silkline-find-endpoint
description: "Pick the Silkline Data endpoint that answers a data question (Xiaohongshu, Douyin, Weibo, Taobao, JD, Bilibili, Zhihu, TikTok, X and 25 more platforms), say what it costs, and run it once small before fetching more. Use when the user asks for posts, comments, profiles, products, prices, hot lists or trends from a platform, or asks which Silkline Data endpoint to use."
---

# Pick the right Silkline Data endpoint

Tools: `search_endpoints` (free, no key), `call_endpoint`.

## 1. Pin down the ask

If any of these is unclear, ask in one short message before calling anything:

- **Platform**: which one, or "wherever people talk about it".
- **Input**: a keyword, a link, an account, a product or note id.
- **Size**: how many records (10, 100, "all of this month").
- **Output**: rows to read, a table file, or a summary.

A clear ask ("20 Xiaohongshu notes about coffee") needs no questions.

## 2. Find it

Call `search_endpoints` with a few words for the data, and the platform when you know it, for example
`{"query": "notes search", "platform": "xiaohongshu"}`. Each result gives:

- `endpoint`: the id for `call_endpoint`.
- `params`: names, types and which are required.
- `returns`: the fields of one record. Check that the field the user cares about (likes, price, follower count) is there before you pay.
- `price_usd` per record, `min_per_page_usd` per page and `nothing_found_usd` when nothing is there.

Name one to three candidates with their price in one line each, pick one, and say why.

## 3. Try one small call

Call `call_endpoint` with `limit` 5 to 10 and the example parameters adjusted to the ask. Show the user
two or three records and `meta.charged_usd`. Only then fetch more: page with the `cursor` the answer
returns (same `params`, new call), or use the `silkline-export-table` skill for anything over 100 records.

## Things that trip people up

- Chinese keywords return far more on Chinese platforms: search "防晒霜", not "sunscreen", on Xiaohongshu.
- A search on one keyword runs out (on Xiaohongshu often after a few dozen to a few hundred notes). For more, split into
  long-tail keywords and remove duplicates by the record id.
- "Not found" is an answer, and it is charged `nothing_found_usd`: check spelling and ids first.
- Errors say whether anything was charged. `insufficient_balance` carries the page where the account's
  owner adds funds: give them that link; never pay for them.
