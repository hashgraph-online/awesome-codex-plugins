# The ledger

Phase 5 of the run: `publish-state/ledger.json`, what it holds and how it is written. Read it before a ledger is created or resumed, and whenever a status is unclear.

## Rules

Rules: the ledger is consulted before EVERY post and written after EVERY state change. A post in `posted`, `pending-approval`, or `unverified` is never attempted again — `unverified` (submitted, but read-back could not confirm) is resolved by checking the platform feed first: found → promote to `posted`; provably absent → back to `pending`. "Provably absent" needs a platform that is telling the truth. Truth Social serves an empty profile and an empty home feed for the better part of an hour after a post has published; acting on that emptiness produces a duplicate. Where a platform is known to lag, or the profile renders no posts at all, absence is not proof — leave the entry `unverified`, re-check later, and re-post only after a read-back has succeeded there at least once in this run. On start, an existing ledger means resume: reconcile it against the folder (new files → `pending`; missing files → flag) and continue.

## What an entry holds

Per post — a file and one platform; a form file makes one entry per slug it lists: file, platform, scheduled time (pub TZ) and computed due time, status (`pending` · `posted` · `unverified` · `failed` · `skipped` · `pending-approval` · `superseded`), attempt count, posted-at, post URL when captured, the URL the platform's own uploader returned for the attachment, the read-back evidence in one line, `degraded` naming anything the run failed to deliver, and `adapted` naming what the platform itself changed or cannot carry. An entry that replaces another, or was replaced by one, carries the other's URL, and an entry queued for republish after a fresh-window delete carries `not_before`: the loop does not start it earlier. Plus the timezone map, the interview answers (with the user's own instructions verbatim), the `decisions` block Phase 3b produced, and an `incidents` list.

## `degraded` or `adapted`

`degraded` and `adapted` are different verdicts, and mixing them turns a clean run into a report where every row reads as broken. Marking things no retry could change - a table rendered as a list, a platform with no alt field, a URL the platform shows unlinked - as `degraded` buries the posts that actually need attention.

- **`degraded`** — the platform can hold it and the run did not deliver it: an alt field that exists and would not take the text, an image the platform accepts that the upload never produced, paragraph breaks the fill lost, a body the platform truncated, tags left out of a tag field that exists, a link that should be live and is not. The entry stays `posted` with `degraded` set; the report shows `degraded` in its place and says what is missing, and the user may want to act on it.
- **`adapted`** — the platform decides and the post is correct for that platform: no alt field, no tag control, no tables, no image support (`github-gists`, `hackernews`), no working uploader (`telegraph`, `teletype`), a URL the platform never links (captions on `instagram` and `tiktok`, an unverified `youtube` channel), autolinking the platform applies on its own (a bare `name.md` token on `threads`, `linkedin`, `vk-wall`), text normalisation (`imgur`'s link defanging, `vk-wall`'s collapsed spaces), and the substitutes this skill sanctions: a table converted to a list, an image referenced by URL from a host checked for hotlinking, an image re-encoded under a size limit. The status stays `posted`; the note goes in the Actions column of the report and nowhere else.

When a case is not listed, ask one question: could this run, on this platform, have published it the way the source has it? Yes → `degraded`. No → `adapted`.

## Evidence and reasons

Recording the uploaded asset's URL is what makes a wrong image detectable. With it, the Phase 7 audit compares the published `img` against the URL this file's upload returned; without it, any image on the page passes for the right one, and a stranger's picture ships as the cover unnoticed.

A `skipped` entry says whose decision it was. "The user chose to skip rather than log in", "the user has not decided which subreddit this belongs in", "the signing prompt is the user's to drive" are decisions. "The composer never opened" is a failure. The two read identically in a status column and mean opposite things to the person reading the report, so the reason goes in the entry and the report repeats it.

## Writing it

Write the ledger through a small helper beside it, not by re-emitting the file. Regenerating the whole JSON through the model on every state change is expensive and one interrupted turn away from a truncated ledger. A few-line script in `publish-state/` taking platform, status, URL, evidence, `degraded` and `adapted` keeps each write atomic and cheap; create it on the first write of the run.

Per post, the ledger also keeps `phases`: a list of `{phase, at}` marks the helper stamps when the work on that post enters a step — `nav` (opening the platform, the login and duplicate checks, finding the composer), `text` (title, body, tags, formatting repairs), `image` (upload, alt text), `publish` (submit and read-back), `wait` (a question to the user is open). Stamp on entry, at the moment the step starts, and never afterwards from memory; a step entered twice gets two marks. A mark's duration runs to the next mark, and the last one ends at the write that gives the post its final status. The run itself carries the same kind of list for the steps that belong to no post — `preflight` from the first call, `wait` while a preflight question or the gate is open, `final` from the final pass to the end of cleanup. These marks are what the Phase 9 table is computed from.

Every timestamp in the ledger comes from the machine's clock at the moment of the write — the helper stamps `updated` itself, and `posted_at` is passed in from the shell's own clock, never typed as a number the model believes the time to be. Estimated times produce a ledger whose entries are minutes to an hour off, out of order against each other, and useless for the two things the field exists for: proving the same-platform spacing in Phase 7 was respected, and telling the user where the run's time went.

## Incidents

`incidents` records outward-facing side effects this skill caused that were not one of the planned posts — a stray upload, an edit, anything visible on the account that the run plan did not promise. Each entry: when, platform, what happened, the cause, the evidence that identified it, the artifact's URL, and how the user chose to resolve it. A side effect that is only in the transcript is lost the moment the session ends; the ledger is the only durable record the user can act on later.
