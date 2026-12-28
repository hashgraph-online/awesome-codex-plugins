# Failures, retries and what stops a run

What the publishing loop (Phase 7) does when a post does not go through, when its outcome cannot be proven, and when something happens that the plan did not promise. Read it before the first post goes out, and again whenever a step fails.

## Drafts

A draft is not a delivery, and the run does not end while one exists. Every post in the plan is published or explicitly `failed`; leaving a finished draft behind and reporting it as "one click away" hands the user the one job the run was invoked to do. A composer that reached a draft state is a post still in flight: re-read the page, find what the submit is actually refusing — a required field, a second modal, a control below the fold, a portal the click missed, a split button whose menu never opened — and climb the ladder in `references/browser-interaction.md` until it commits. Only a platform-side wall ends it: a verification gate, a rate limit stated in words, a publish control proven inert across the whole ladder. Then the entry is `failed`, carrying the draft URL, the evidence, and the exact remaining step — never a quiet success, and never a line in the report that reads as done. Where the publish path is irreversible in a way the post file does not settle (an email send, a paid audience), the answer was taken in Phase 3b; if the sweep missed it, take the reversible, non-sending option (web only, public to everyone, no paid audience) and say so in the report.

## Failures and retries

Failures: one retry after ≥ 10 minutes, and ONLY after a read-back proves the first attempt did not land (the duplicate check is the point of the ledger). Re-prove absence immediately before the retry, not just at the time of failure. Second failure → `failed`, move on, report. A captcha, challenge, or platform warning at any step → stop on that platform, record it `failed` with the message verbatim and the draft URL, and carry on with the next platform; the user resolves it in their own browser from the final table. The sole warning exception is a non-blocking X account notice whose risk was explicitly accepted in Phase 3b for this account and run. A new or worsened warning still stops X, including its remaining queued posts, without stopping other platforms. Never attempt to click through a blocking warning or challenge.

A platform refusing on its own terms is `failed`, not a retry — and it usually says so in words. Medium's pre-publish panel printed *"The author of this story has published or scheduled the maximum of two stories in the past 24 hours"* while the Publish button stayed enabled and the click landed; nothing but that sentence separated it from a broken control. Rate limits, review queues, quota walls and required-field refusals are all read from the screen, recorded with the message verbatim, and handed to the user with the draft URL. Retrying inside the window cannot succeed and each attempt is another submit on a live account.

Where a platform's own uploader is proven broken, the picture becomes best-effort — after evidence, not after impatience. `telegraph` has no file input at all and `teletype`'s Image entry parks a chooser that no upload request follows. There the image goes in by URL from a host already published in this run (`references/browser-interaction.md`), or the post publishes text-only, and either way the entry is `adapted`. One empty probe is never enough; the rule against retrying an upload on a false-empty signal still holds.

**`bastyon` is the exception to both retry rules, because its failures are intermittent.** The image upload stalls and the publish itself fails on one attempt and goes through on a later one, so a single failure says nothing about the next. Budget up to 5 attempts, and never run two back to back: after a failure, publish the next platforms in the queue and come back, so other work separates the attempts. Before each attempt, read the page's own record with `browser_network_requests` for the upload and the post request and what they returned, and re-read the profile's `Shares` counter: a counter that moved means the previous attempt landed, and the retries stop there. The fifth failure makes the entry `failed`, with the last request and its response as the evidence. The mechanics are in `references/posting-bastyon.md`.

**Where a published post cannot be edited, the retry budget is ZERO.** peerlist, x, bluesky, threads and most feeds offer no edit — the only correction is delete-and-repost, and a delete throws away the upvotes, comments and reach the post has already collected. On those platforms a submit whose outcome you cannot confirm is recorded `unverified` and handed to the user, full stop. Never re-submit "because the listing does not show it": a duplicate there is permanent and expensive, an unverified entry costs a message. This rule outranks the 10-minute retry, which is for platforms where a mistake can be edited away. `bastyon` keeps its budget only because its `Shares` counter proves absence before each attempt; an attempt whose outcome that counter cannot settle is `unverified` there too, and the retries stop. The republish after a fresh-window delete is not a retry under this rule: it follows a post proven to exist and proven deleted.

## Outcomes a listing cannot settle

A surface that has already contradicted itself is disqualified as evidence for the rest of the run. peerlist's profile listing returns a different subset of posts on nearly every load, with the newest sometimes absent, and two agreeing loads prove nothing. When a listing wobbles, stop reading it and escalate to a source that cannot lie:

- A second surface the platform renders for the same content, read visually like any other page: the platform's own search results for a phrase from the post, its drafts or dashboard listing, the post's permalink if a URL was captured, a scrolled-to-the-bottom profile rather than a first screenful.
- What the page's own network log already recorded. `browser_network_requests` shows the calls the page made while you watched it — a `200` on the create request with a returned id is the platform telling you the post exists. Read the log; never replay the call.
- The user, who can look at their own feed in a second.

"Not in the listing" is never proof of absence. Absence has to be proven positively, from a surface that has not already contradicted itself, before any republish anywhere — and where no such surface can be found, the answer is `unverified` and a message to the user, not a second submit. Never reach for the platform's API to settle it.

## Side effects

**Unintended outward-facing side effect → contain it, disclose it, and keep going unless it can repeat.** If an action put something on the user's account that the plan did not promise — a stray upload, a wrong surface, an accidental edit — stop working on that platform. Establish what actually happened with evidence rather than assumption (a count delta, the artifact's own page, its timestamp), write it to `incidents` with the URL and the cause, and say it in the next progress line so the user sees it the moment they look. Do not delete or undo it on your own initiative: removal is itself an irreversible act on their account and needs the same explicit per-item request as any other deletion. Then decide whether the cause is local or shared. A cause specific to one platform's page (a wrong file input on that page, a field that turned out to be site search) ends that platform's attempt and the run continues. A cause in something every platform uses (a generic helper, a wrong source file, a body generator producing the wrong text) would repeat on the next platform, and that is a global stop — see *After the gate*. The incident also heads the final report, above the table.

## After the gate: the defaults

| Arises mid-run | What the run does |
| --- | --- |
| Title or body over a cap the sweep missed | Smallest whole-unit cut at a word or paragraph boundary; `degraded`, naming what was dropped |
| A tag the platform refuses, an alt field that will not take text | Leave it out; `adapted` or `degraded` per the Phase 5 rule |
| A target, visibility or send option the sweep missed | The reversible default: personal profile or timeline, public, no email send, no paid audience; noted in the report |
| A link the instructions insert whose source failed to publish | The other source the instructions name; where there is none, no link, noted |
| Login wall, captcha, verification or rate limit on one platform | That platform `failed` with the message verbatim and the draft URL; next platform |
| A defect on a post still inside its first 1-3 minutes | Delete it, prove the delete, queue the corrected republish for the end of the pass at least 5 minutes later (the remediation ladder) |
| A submit whose outcome cannot be proven | `unverified`, re-checked in the final pass; never a second submit on a no-edit platform |
| A composer that never works across the ladder | `failed` with the evidence; next platform |

## After the gate: what stops the whole run

Stop the whole run early only for a failure that blocks every remaining platform at once, and say which one it was:

- the browser bridge disconnected, or the browser or working tab closed and cannot be reopened;
- every platform checked in a row showing logged out (the browser profile's sessions were wiped);
- no network (several unrelated platforms failing to load in a row);
- the source folder or the ledger unreadable or unwritable;
- a side effect whose cause is shared by every platform, as above.

On a global stop the ledger is already current, so the report is written as usual with the untouched platforms `pending`, and re-invoking resumes from there. On anything else the run finishes the plan and the Phase 9 table carries every platform with its result and reason.

## Anti-patterns

- Repeating a submit click without reading the validation message the composer is showing, or without a screenshot when the DOM text explains nothing.
- Letting a submit script poll in a loop after the click. A click that navigates leaves the next `page.evaluate` hanging, the whole call is parked as a background task, and the run then cannot tell a published post from a lost one. Click, return, verify in the next call.
- Treating a long-running tool call as a slow one. A submit loop budgeted at forty seconds that is still going at five minutes has hung; stop it, then establish from a fresh page whether the post exists before touching the button again.
- Reading a page whose JS thread is wedged. When `browser_tabs list` answers but every `evaluate` on that tab hangs, the tab is gone — open a new one and read the public surface there instead of reloading the dead one.
- Re-submitting on a platform whose posts cannot be edited. The budget there is one attempt; an unconfirmed outcome is `unverified` and a message to the user, never another click on Post. A duplicate on such a platform is permanent, it splits the upvotes and comments the first copy is already collecting, and the only way out — deleting one — throws that engagement away.
- Ending the turn on a progress report while posts are still due. The report is a line in the middle of the work, not a handoff.
- Reading a composer that keeps its text as "the submit did nothing", when the click may have opened a confirmation. Screenshot before climbing the ladder — Mastodon's "Add alt text?" modal swallows every later click and times out an element-handle click, which reads exactly like a dead button.
- Leaving a timed-out tool call unexamined. A helper stuck in a loop kept running after the call "timed out" and grew to tens of gigabytes; check for the process and stop it, and stop the harness task too.
- Reading a disabled submit as a broken control when a confirm dialog is waiting behind a mask. Flickr's Upload raised `Upload 1 item with the following changes?` under a `flickr-dialog-mask` at z-index 20000, so `elementFromPoint` returned the mask and an element-handle click timed out — the first click had worked all along. Enumerate visible dialogs before climbing the ladder.
