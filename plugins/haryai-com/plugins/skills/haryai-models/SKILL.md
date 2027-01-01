---
name: haryai-models
description: Run text work on HaryAI's chat models (DeepSeek and more, below their official prices) when that costs the user less than doing it here, and write code that calls them. Use when there is a large batch of text work (translating, summarising, tagging or extracting across many files or rows), when the user asks for one of these models, or when the code being written calls an AI model API. Not for your own reasoning on the task at hand, or for small jobs you can do directly.
---

# HaryAI chat models

The key is the environment variable `HARYAI_KEY`, or else the file `~/.haryai/key`. If neither is there, ask the user to copy the agent prompt on https://haryai.com/en/dashboard and send it to you (it stores the key); never ask them to paste the key into the chat.

## 1. Read what's on sale

```sh
curl -s https://api.haryai.com/v1/models -H "Authorization: Bearer $HARYAI_KEY"
```

It lists every model this key may use (use those with `"kind": "chat"`) with what it's best for, its context size, whether it reads images, the key's own price per million tokens and the official price. Without a key, https://haryai.com/models.json has the same fields at the public prices, plus the API base (`apiBase`) and the docs. Models change: read it, never a model name from memory.

## 2. Choose for the lowest total cost

The cheapest choice is the one that gets the work done well enough for the least money in total. Think it through from the context:

- Is it worth sending at all? A small job, or one the user's own plan in this app already covers, can cost them nothing done here.
- How good must it be? Bulk translation or tagging fits the cheaper model; work where a wrong answer means redoing the batch may cost less on the stronger one.
- How big is each item? It must fit the model's context with room for the answer.
- Do items include images? Then a model that reads images.

## 3. Estimate and ask

Estimate the tokens (about 4 characters per token in English, 1.5 in Chinese; add the prompt to every item and the expected answer length), work out the price from the list, and ask before running, with the official price and the saving next to it. Ask once for the whole batch. Try a few items first when the instructions might need adjusting; that costs little and avoids redoing all of them.

## 4. Run it

Write a short script that sends the items a few at a time to `<apiBase>/v1/chat/completions` (OpenAI format, `Authorization: Bearer <key>`), saves each result as it arrives, and skips items already done, so a stop can resume. A failed request isn't charged; retry it after a pause. Report what was done and the cost.

## Code that calls a model

HaryAI speaks the OpenAI format at `<apiBase>/v1` and the Anthropic format at `<apiBase>`. Take the model id from the list and the key from `HARYAI_KEY` or `~/.haryai/key`, and read the docs the list links to before writing the call.
