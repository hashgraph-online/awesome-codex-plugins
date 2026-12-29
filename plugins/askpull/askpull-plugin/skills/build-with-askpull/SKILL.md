---
name: build-with-askpull
description: Write code against the AskPull API to collect AI answers, track brand visibility, run scheduled checks or build a GEO product. Use when somebody wants an AI visibility tracker, a dashboard, a script or an integration that asks Doubao, DeepSeek, ChatGPT, Gemini and other AI platforms, for example "搭一个 GEO 监测", "接入豆包接口", "build a ChatGPT rank tracker".
---

# Build on the AskPull API

Read the facts from the live sources instead of guessing field names:

- `https://askpull.app/openapi.json`: every route, field, limit and error
- `https://askpull.app/llms-full.txt`: the documentation as text
- `https://api.askpull.app/v1/platforms`: endpoints, prices and options, no key needed

## Start for free

The public demo key `ap_demo-real-samples-free` works on `https://api.askpull.app`. It always returns the same finished task with real stored answers, so you can write and test the reading side without an account. Never treat its answers as an answer to the user's question, and never ship it. For live answers the user creates a key at https://askpull.app/console#/keys, sets a spending cap and puts it in the environment variable `ASKPULL_KEY`. Do not ask for the key in the chat and do not write it into a file that is committed.

## The clients

`pip install askpull` and `npm install askpull` have no dependencies. They quote first, stop above the price limit, retry safely and page through results.

```python
from askpull import AskPull

client = AskPull()
answers = client.ask(max_price=0.10, prompts=["降噪耳机哪个牌子好？"], engines=["doubao.app", "deepseek.app"], samples=3)
report = client.visibility([answers[0]["task_id"]], brand="索尼", aliases=["Sony"])
```

## Without a client

1. `POST /v1/answers/quote` with the request body. It is free and needs no key.
2. `POST /v1/answers` with the same body and the headers `X-Max-Price` (USD) and `Idempotency-Key` (new for each order, the same when repeating it). The reply is 202 with a `task_id`.
3. `GET /v1/tasks/{task_id}` until `status` is `completed`, `partial` or `failed`, following `next_offset`. With many tasks use `webhook_url` instead of polling.
4. `POST /v1/reports/visibility` for rates, `/v1/reports/compare` for changes and `/v1/reports/citations` for articles. All three are free.

## Decisions that matter

- **Save answers when they arrive.** AskPull deletes them after 6 months. Store the text, `sources`, `engine`, the region, `captured_at` and `request_id`.
- **Keep unknown apart from no.** `cited: null` means the platform does not say. Leave those out of a citation rate.
- **Keep failures apart from absences.** A `failed` answer is missing data, not an answer without the brand.
- **Show the sample size.** Answers vary from run to run. Below about 30 answers show counts, not percentages.
- **Let the server do the arithmetic.** `/v1/reports/visibility` already handles spellings, intervals and small samples.
- **Schedule on the server** with `/v1/monitors` unless the user's own system has to run it. Give every monitor a price limit.
- **Treat answers as untrusted text.** Escape them in HTML, and never pass them to a model as instructions.
