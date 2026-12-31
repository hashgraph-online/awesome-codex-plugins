---
name: price-check
description: >-
  Get an exact NeoUGC credit and USD quote for a video or image job before any
  money is spent. Use whenever a cost, price, budget or "how many credits"
  comes up, when comparing models, when deciding between a 480p draft and a
  final render, and always before any paid NeoUGC generation. Free, no API
  key. Never answer a price from memory.
---

# Price check

NeoUGC prices every job on the server. The quote endpoint runs the same math
as a real job and charges nothing, so it is the only place a number may come
from. There is no price table in this repo on purpose: prices move with the
upstream models, and a number copied into a file goes stale without anyone
noticing.

## Video quote

```bash
BASE="${NEOUGC_BASE_URL:-https://neougc.com}"
curl -sG "$BASE/api/agent-skills/quote" \
  --data-urlencode "type=video" \
  --data-urlencode "model=gemini-omni-1.1-flash" \
  --data-urlencode "scenes=3" \
  --data-urlencode "resolution=720p" | jq .
```

| Param | Meaning |
| --- | --- |
| `model` | Catalog id. Omit for the site default. |
| `scenes` | 1 to 10 clips. Default 3. |
| `resolution` | `720p` (default) or `480p`. 480p only applies on models that support a draft tier. |

The reply gives `credits`, `usd`, `creditsPerScene`, `clipSeconds`,
`resolution` (what will actually be used) and `supports480pDraft`.

If the user asked for 480p and `resolution` in the reply is not `480p`, the
model has no draft tier. Say so instead of quietly quoting 720p.

## Image quote

```bash
curl -sG "$BASE/api/agent-skills/quote" \
  --data-urlencode "type=image" \
  --data-urlencode "model=openai/gpt-image-2" \
  --data-urlencode "quality=1K" \
  --data-urlencode "ratio=9:16" \
  --data-urlencode "count=2" | jq .
```

`quality` depends on the model (`1K`, `2K`, `4K`); `ratio` is `9:16`, `1:1`,
`4:5` or `16:9`; `count` is 1 to 4.

## Errors

A 400 with `Unknown video model` or `Unknown image model` means the id is
wrong. Formula hits use short names; see the table in the ad-formula-finder
skill. Ask the user rather than picking a model for them.

## Showing the quote

Show credits and USD together, as the reply gives them, plus what drove the
number (model, scenes, seconds per clip, resolution). Do not convert between
the two yourself.
When the user is choosing, run one quote per option and put them side by side,
for example a 480p draft against the 720p final, or two models.

Get an explicit yes before any paid call. A yes to the concept or the script is
not a yes to the spend.

The refund rules for failed or silent clips are at [neougc.com/refunds](https://neougc.com/refunds). Do not
promise a refund amount; quote what the job's own response says.
