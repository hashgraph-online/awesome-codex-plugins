---
name: clone-video-ad
description: >-
  Clones the structure of an existing video ad for a different product, shot by shot, on
  NeoUGC (neougc.com). Reads the source's beats, pacing, camera work and spoken lines,
  searches proven ad blueprints, writes an adapted script for the user's product, gets the
  spoken line approved, quotes the exact credit cost before anything is spent, renders the
  remake through the NeoUGC API, downloads it and checks it against the approved script. Use
  for "clone this video ad", "remake this ad for my product", "make this TikTok ad but for my
  brand", or a video ad handed over together with a product photo. Not for editing a video
  file as it is and not for publishing to an ad platform.
---

# Clone a video ad with NeoUGC

The deliverable is a finished remake of the source ad for the user's product, downloaded to
the user's machine and checked against the script they approved.

Paths that start with `scripts/` or `references/` are relative to this skill's folder, where
this file is. Run the scripts from the user's project folder, so they read its `.env`.

## Setup

The render runs on the user's own NeoUGC account through an API key.

1. The user creates a key at [neougc.com](https://neougc.com): Settings, Security & Data, API keys. Creating one needs
   their authenticator code, or an emailed code if they have no two-step verification.
2. They add `NEOUGC_API_KEY=neo_...` to `.env` in the project folder.
3. Run `scripts/check-neougc-env.sh`. It only checks, offline, that a key in the right format is set, and never prints it.
4. Check the key with the server and read the balance: the "Check the key" call in `references/api.md`.
   A `401` means the key is wrong or revoked.

Ask the user to put the key into `.env` themselves, never into the chat. If a key is pasted into
a chat anyway, tell them to revoke it and create a new one. Never write the key anywhere but
`.env`, and never echo it.

Without a key the skill still does steps 1 to 6 and writes the brief; the user then renders in
[neougc.com/remake](https://neougc.com/remake) with that brief.

## Read order

1. This file.
2. `references/local-analysis.md` before step 2.
3. `references/brief-template.md` before step 4.
4. `references/api.md` before step 3 and again before step 7. It holds every
   request, response and error.

## Workflow

### 1. Intake

Confirm four things before any work: the source video (a direct HTTPS link, or a file), the
product (name, what it is, two or three selling points that are true), the language of the
spoken line, and that the key check in Setup passes.

Ask whether the user owns the source or has permission to adapt it. If not, stop and say why.
Only the structure is reused. Never carry over the source brand's name, logo, face, music or
claims.

Check the limits now, not after a failure: the source must be 90 seconds or shorter and 50 MB or
smaller, and it is cut into at most 14 shots. Longer sources need trimming first.

This version cannot attach a product photo or a character image through the API. Say so at the
start. The shot prompts describe the product in words instead.

### 2. Analyze the source on the user's machine

Follow `local-analysis.md`: probe the file, find the cuts, pull one frame per shot, transcribe
the speech. The result is a beat table with one row per shot: start, end, role (hook, problem,
demo, proof, call to action), shot type, camera movement, on-screen text, spoken line.

If `ffmpeg` is missing, say so and offer to install it. Do not guess a beat table from the
filename or from the first frame.

### 3. Search proven blueprints (free)

```bash
curl -s "https://neougc.com/api/agent-skills/prompt-search?q=ugc+selfie+serum&limit=5"
```

- `weakMatch: true` means nothing matched well. Broaden the query or drop `category`.
- Follow `rewriteRules` in the response: keep the one-to-two second hook, the camera language
  and the lighting; swap the product, the selling points and the dialogue; drop any rating,
  sales figure, award or efficacy claim that the user cannot prove.
- Use a blueprint to fill gaps in the source's structure. It never replaces the source.

### 4. Adapt and write the brief

Fill in `brief-template.md`: the beat table, the adapted script per shot, the product facts,
the model and resolution plan. Keep every beat's duration, because pacing is most of what
makes the source work. Shorten the spoken line before lengthening the clip.

Write assets as `@image1`, `@video1`, `@audio1`. NeoUGC rewrites them into each model's own
syntax when it dispatches.

### 5. Approve the spoken line

Show the complete adapted script, shot by shot, and wait for an explicit yes. Approving a
concept is not approving a sentence: the sentence in the brief is the sentence the finished
ad speaks. Any later change to a spoken line goes back through this step.

### 6. Approve the analysis charge, then create the project

Analyzing the source is charged and cannot be priced before the project exists. Tell the user
that, ask for a yes, and ask whether they want a cap; pass it as `maxCredits`. Then create the
project **once**, note its id in the brief, and poll until `ready` (`api.md`, sections 1 and 2).
Sending the same link again charges the analysis again. Show the user what was charged, from the
response's `cost`.

### 7. Render through the API

Before the first approval, offer the live view and start it in the background. It shows the
gates, every shot's status, what was charged against what was approved, and the finished
video once you restart it with `--video <file>` after the download. It runs only on `127.0.0.1`
and the key never reaches the browser:

```bash
python3 scripts/studio.py <projectId> --frames frames --open
```

The approvals are kept in `clone-state.json` in the user's folder, so clear an earlier run's with
`studio.py state --reset` before recording new ones. Record each approval as it happens so the page
and the log show it:
`python3 scripts/studio.py state --script-approved`, then `--analysis-approved`, then
`--quoted <credits from the quote> --approved <same figure>`. Without a browser, use
`studio.py <projectId> --tui` for a colored event stream in the terminal.

1. **Edit.** For every shot that is not skipped, write the approved line into `swap_spoken` and
   the adapted visual prompt into `swap_prompt`; a new project has both empty. Set
   `productName`, `productSellingPoints`, `language`, `model` and `resolution` in `intent`, and
   check each shot's `remake_mode`. These calls are free (`api.md`, section 3).
2. **Quote.** `GET .../quote` is free and changes nothing. Show `credits`, `usd`, `charge`,
   `balance` and the model, resolution and shot counts, from that response only. Never quote
   from memory, from an earlier session or from this file. If `enough` is false, stop and say
   by how much the balance falls short.
3. **Offer the draft.** If the model has a cheaper low-resolution tier, offer a draft at `480p`
   to test the hook, then re-quote and render the final once. Ask which the user wants.
4. **Approve the spend.** Wait for an explicit yes to that exact figure.
5. **Launch.** `POST .../remake` with `quotedCredits` set to the quote the user approved. On a
   `409` the price moved and nothing was charged: show `price` and `balance` and ask again.
   Handle `402`, `429` and the rest as `api.md`, section 5 lists.
6. **Poll** until `done`, every 3 to 5 seconds. On `failed`, report the error; it says what was
   refunded. Credits already spent on finished steps stay charged.
7. **Download** with `kind=remake` to the user's folder.

Two remakes can run at once per account, and a key can carry a daily credit limit. A `429`
saying so is the user's setting, not a fault: report it and stop.

### 8. Verify the result

Transcribe the downloaded file the same way as in step 2 and compare it, shot by shot, with the
approved script (`local-analysis.md`, last section). Report:

- which lines match,
- which drifted, and by how much,
- which clips are silent or cut off.

To fix drift, edit that shot's line or prompt and get a fresh quote. Before asking for approval,
tell the user that launching again renders **every** shot again and charges the whole quote, and
offer [neougc.com/remake](https://neougc.com/remake) as the other place to work on it.

### 9. Deliver

List the files, the model and resolution used, and what was charged, from the responses. Keep
the source and the remake side by side in one folder so the user can compare them.

## Rules

- No prices, rates or credit amounts are written in this skill. Every figure comes from a live
  response in the current session.
- Ask for the spoken line's approval before any charge, and for each charge's approval before
  it happens: the analysis, then the launch.
- `quotedCredits` always comes from the quote the user approved. Never set it to a number the
  user has not seen.
- Never print, store or paste the API key anywhere but `.env`.
- If a render is refused by moderation, report it and change the prompt. Do not retry
  unchanged.
- Do not reuse a source's brand marks, real people's likeness or unverified claims.
