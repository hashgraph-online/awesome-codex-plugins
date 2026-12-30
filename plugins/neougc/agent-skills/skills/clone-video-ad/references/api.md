# NeoUGC API for clone-video-ad

Base URL `https://neougc.com`. Every call sends `Authorization: Bearer $NEOUGC_API_KEY`.
The key lives in `.env` at the project root. Never print it, paste it into chat, or write it
into any other file. `scripts/check-neougc-env.sh` in this skill's folder checks, offline, that a key is set.

```bash
set -a; . ./.env; set +a
H="Authorization: Bearer $NEOUGC_API_KEY"
```

A key only works on the clone routes below. Any other `/api/*` path answers `403`. A bad,
expired or revoked key answers `401 Invalid API key.`, and then the user must create a new key
(Settings, Security & Data, API keys). `429` carries `Retry-After`: wait that long.

## Check the key

Free. Answers `200` with the balance when the key works, `401` when it does not.

```bash
curl -s -H "$H" "https://neougc.com/api/rea/projects?lite=1"
```

`credits` in the reply is the account balance.

## Free, no key

```bash
curl -s "https://neougc.com/api/agent-skills/prompt-search?q=ugc+selfie+serum&limit=5"
curl -s "https://neougc.com/api/agent-skills/quote?type=video&model=<model>&scenes=<n>&resolution=480p"
```

The second one prices a model and scene count in general. The project quote below prices the
actual project and is the one to show before launch.

## 1. Create the project

```bash
curl -s -H "$H" -H "Content-Type: application/json" \
  -d '{"videoUrl":"https://example.com/ref.mp4","uiLocale":"en"}' \
  https://neougc.com/api/rea/projects
```

- `videoUrl` must be a direct HTTPS link to the video file. The source must be 90 seconds or
  shorter and 50 MB or smaller.
- Analysis is charged. The charge cannot be quoted before a project exists, so get the user's
  approval for it once, and add `"maxCredits": <n>` with the cap the user set.
- **Create each project once.** Write `project.id` into `clone-brief.md` and keep working with it.
  Sending the same `videoUrl` again stores a new copy of the video and charges the analysis again.
  To start a second project from the same source for nothing, send the stored upload instead:
  `{"uploadId":"<id>"}`, taken from `uploads` in `GET /api/rea/projects`. The answer then says
  `"reused": true`.
- Response: `project.id`, `project.status`, `cost` (what was charged), `credits` (the balance).
- `409` with `priceChanged: true` returns `price` (new price) and `balance`. Nothing was charged.
  Show both and ask again.
- A local file can be sent to the same route as multipart (`-F file=@ref.mp4`). It was not part
  of the platform's acceptance run, so if it fails, ask the user for a direct link instead.
- Refusals: `413` over 50 MB, `415` not MP4, MOV or WebM, `409` without `priceChanged` when the
  account's upload list is full, `429` when 3 analyses are already running or after 15 in an hour.

## 2. Poll until ready

```bash
curl -s -H "$H" https://neougc.com/api/rea/projects/<id>
curl -s -H "$H" "https://neougc.com/api/rea/projects?lite=1"   # balance and project list only
```

Every 3 to 5 seconds. `status` goes `analyzing`, `ready`, `remaking`, `done`, or `failed`.
Give up and tell the user after 10 minutes without a change. On `failed`, show `project.error`;
it says how much was refunded. The response carries `shots` (the shot list) and `intent` (the
settings). Each shot has `idx`, `duration_s`, `narrative_role`, `remake_mode`, `orig_spoken`,
`swap_prompt`, `swap_spoken`, `swap_overlay` and `status`.

## 3. Edit shots and settings

```bash
curl -s -X PATCH -H "$H" -H "Content-Type: application/json" \
  -d '{"shots":[{"idx":0,"swap_prompt":"...","swap_spoken":"..."}],"intent":{"productName":"..."}}' \
  https://neougc.com/api/rea/projects/<id>
```

Editing is free (up to 120 calls in 10 minutes). A new project starts with every new line and
prompt empty, so fill them all before the quote.

| Shot field | Write |
|---|---|
| `swap_spoken` | The approved line, up to 300 characters. Empty means the shot is silent. Never copy `orig_spoken`: the launch refuses it. |
| `swap_prompt` | What to show, with the user's product, up to 600 characters. Left empty, the render follows the description of the source, including its product. |
| `swap_overlay` | New on-screen text, up to 80 characters, or empty. |
| `remake_mode` | `ai_swap` (new clip), `still_kenburns` (moving still, cheaper, for short silent inserts), `keep_original` (the source footage itself), `skip` (leave the shot out). |

Check every `keep_original` shot: it must not show the source brand or its people.

| `intent` field | Values |
|---|---|
| `productName`, `productSellingPoints` | Text. Only claims the user can prove. |
| `language` | A language name, e.g. `English` or `Chinese (Mandarin)`. |
| `model` | `minimax-h3` (default), `seedance-2.0-fast`, `seedance-2.5`, `gemini-omni-1.1-flash`, `happywan`, `happywan-prime`, `magi-2`, `kling-3.0`. Any other id is priced and rendered as `minimax-h3` without an error. |
| `resolution` | `720p` or `480p`. |
| `aspectRatio` | `auto`, `9:16`, `16:9` or `1:1`. |
| `characterNote` | Who presents, in words. |
| `captions` | `outlined`, `karaoke`, `match` or `off`. |

Send these names as written: another field name is ignored without an error. Read the project
again and check `intent` and `shots`. A product photo or character image cannot be attached
through the API in this version; say so and carry on without one.

Optional, charged: `POST .../rewrite` lets the platform rewrite the script
(`{"productName":"...","newScript":"...","maxCredits":<n>}`). The agent writes its own adapted
script in step 4, so skip this unless the user asks for it.

## 4. Quote (free)

```bash
curl -s -H "$H" https://neougc.com/api/rea/projects/<id>/quote
```

Show `credits`, `usd`, `charge` (what this launch will actually charge), `balance`, `enough`,
`model`, `resolution` and the shot counts (`aiShots`, `localShots`, `keptShots`, `skippedShots`).
`enough: false` means the balance is short; stop and say by how much.

## 5. Launch

```bash
curl -s -H "$H" -H "Content-Type: application/json" -d '{"quotedCredits":<credits from the quote>}' \
  https://neougc.com/api/rea/projects/<id>/remake
```

`quotedCredits` is required for a key. Send the `credits` value of the quote the user approved.

| Status | Meaning | What to do |
|---|---|---|
| 200 | Launched, `cost` charged | Poll until `done` |
| 400 | `quotedCredits` missing | Fix the call |
| 402 | Not enough credits | Report it, do not retry |
| 404 | No such project, or not the user's | Check the id |
| 409 | With `priceChanged`: `price` and `balance` returned, nothing charged. Without it: the project is already running | Show the new price and ask again, or keep polling |
| 429 | Daily cap, concurrency limit (two remakes at once) or 12 launches in an hour | Report which, wait |
| 503 | The platform cannot take the job right now, nothing charged | Tell the user, try later |

Other refusals (for example by content moderation) carry an `error` message. Show it.

**Launching a finished project again renders every shot again and charges the whole quote.** There
is no way to redo a single shot through the API.

On a 409, read `price`, not `credits`: both hold the new price there, but `credits` exists only
for the website. A balance is always `balance` (or `credits` on the list and project reads).

## 6. Download

```bash
curl -s -H "$H" -o out.mp4 "https://neougc.com/api/rea/projects/<id>/file?kind=remake"
```

`kind` is `remake`, `compare` or `storyboard`. Range requests work.

## Money rules

- A failed project is refunded for what had not been spent yet, which can be less than the full
  charge. `project.error` states the amount. A finished remake with a silent or wrong line is not
  refunded automatically.
- Every figure in a response is the only price to show. Nothing in this repo is a price.
