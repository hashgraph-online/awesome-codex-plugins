---
name: ad-formula-finder
description: >-
  Find a proven NeoUGC ad formula or director blueprint and adapt it to the
  user's product. Use when the user asks for ad ideas, a hook, a script
  structure, "what kind of ad should I make", a UGC selfie, product demo,
  comparison, 3D story or launch ad, or wants to start from something that
  already works instead of a blank prompt. Free, no API key. Does not generate
  video or spend credits; for a price, hand over to price-check.
---

# Ad formula finder

NeoUGC keeps a library of ad formulas (beat-by-beat structures with a prompt
template) and director blueprints (fuller scripts with camera and lighting
notes). This skill searches it and turns the best match into a brief for the
user's product.

## Before you search

You need three things. Ask only for what the user has not already said, and
check `brand.md` at the repo root first if it exists.

1. The product, in a few words ("vitamin C serum", "cold brew coffee bag").
2. The selling points the user can actually back up.
3. Where the ad runs (TikTok, Reels, Shorts, a Meta static) and its language.

## Search

The base URL is `$NEOUGC_BASE_URL` from `.env`, or `https://neougc.com` if unset.

```bash
BASE="${NEOUGC_BASE_URL:-https://neougc.com}"
curl -sG "$BASE/api/agent-skills/prompt-search" \
  --data-urlencode "q=selfie serum morning routine" \
  --data-urlencode "productName=Glow C Serum" \
  --data-urlencode "limit=5" | jq .
```

Query parameters:

| Param | Meaning |
| --- | --- |
| `q` | Words describing the hook, look or format. Two letters minimum per word. |
| `productName` | Optional. Fills `{product_name}` in the template and returns `adaptedPrompt`. |
| `category` | Optional filter, e.g. `ugc_video`, `product_demo`, `comparison`, `animation`, `static_image`, `launch`, `story3d`. |
| `lang` | `en` (default) or `zh`. |
| `limit` | 1 to 20, default 5. |

To browse everything instead, `GET $BASE/api/agent-skills/templates`
(optionally `?category=...`).

## Read the result

- If `weakMatch` is `true`, nothing matched the words. Say so, drop
  `category` or use broader words, and search once more before showing
  anything.
- Each hit has `title`, `category`, `hookMechanism`, `visualTechnique`,
  `promptTemplate`, `recommendedModel`, sometimes `beats` (beat, seconds,
  camera move) and `adaptedPrompt`.
- Follow every line in `rewriteRules`. They come from the server so they stay
  current; do not paraphrase them away.

## Show the user

Offer the top two or three hits, one short paragraph each: the hook in plain
words, why it suits this product, and the model it was built for. Let the user
pick. Then write the adapted brief:

- Keep the opening hook, camera movement and lighting from the blueprint.
- Swap in the user's product, selling points, dialogue and offer.
- Remove any rating, sales figure, award or health claim the user has not
  given you evidence for.
- Fit the beat count to the clip length: one action for 3 seconds or less, at
  most two for 4 to 6 seconds.
- If anyone speaks, write the exact spoken line and ask the user to approve
  that sentence on its own. The video model renders the words as written.

## Model names

Formula hits use short model names that the quote endpoint does not accept.
Use the catalog id when you hand over to price-check:

| `recommendedModel` in a hit | Catalog id for quotes |
| --- | --- |
| `omni-flash` | `gemini-omni-1.1-flash` |
| `seedance-2.0` | `seedance-2.0` |
| `kling-v3-pro` | `kling-3.0` |
| `gpt-image-2` | `openai/gpt-image-2` (image) |
| `nano-banana-pro` | `google/nano-banana-pro` (image) |

If a name is not in this table, pass it to price-check anyway; an unknown model
comes back as a 400 with the name in the message, and you can ask the user
which model they want.

## Hand-off

When the user is happy with the brief, offer a price with the price-check
skill. Do not state or guess a credit cost yourself.

Formulas come from [NeoUGC](https://neougc.com).
