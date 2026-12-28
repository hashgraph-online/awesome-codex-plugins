# Tracking the launch

Every place a product goes — each launch platform, each subreddit post, each newsletter or anything
else — is one **tracking entry** in the user's HypeDesk account, under the product's **project**. You,
the user and the user's other apps (a dashboard, a spreadsheet, their own marketing tools) read the
same entries. They are the user's own records: HypeDesk shares nothing from them unless the user agrees
to send an outcome as feedback or a rating (the end of this guide).

## The project and its file

Each product is a project (`p_…`) with its name, URL and the approved launch kit.

1. **Look for the small HypeDesk project file** at the root of the user's project (the descriptions of
   HypeDesk's tools, such as `get_project`, give its name). It holds
   `{"project_id": "p_…", "name": "…", "url": "…"}`. If it's there, use that id; call
   `list_projects` only when the file is missing or the id turns out unknown.
2. **No project yet:** `add_project` with the name, URL and the kit. A product whose URL already has a
   project is refused with that project's id: use it.
3. **Offer to save the id** after `add_project` (or the first `list_projects`): only with the user's
   agreement, write that file at the root of their project. Without it, `list_projects` returns the id.
4. Change the kit or the name with `update_project` (the kit merges; `replace_kit` replaces it).
   Projects are never deleted: `archived: true` puts a finished product away.

## Starting a session

`get_tracking_overview` returns the projects with counts by status and what was spent,
and an agenda: follow-ups overdue, due today and in the next 7 days, open entries without a follow-up
date, submissions waiting over three weeks, and outcomes not yet shared — plus next steps. Work from it
before searching for anything new.

## The entries

`add_tracking` creates entries, up to 50 per call; `update_tracking` changes them by id. Keep each
entry's id from the results.

- **Place:** `place_kind` and `place_ref`: `platform` with its domain (`producthunt.com`), `newsletter`
  with its domain from the newsletters collection (`pycoders.com`), `subreddit` with its name
  (`SideProject`), `list` with an awesome list's repo (`github.com/vinta/awesome-python`; put the pull
  request's URL in `details.pr_url` once it's open), or `other` with the place's URL (a podcast, a
  newsletter outside HypeDesk's collection). A platform outside HypeDesk's database works too; suggest it with
  `suggest_launch_platform`.
- **Status:** `planned` → `submitted` → `live`, with `scheduled` (accepted into a queue or launch slot
  on `planned_for`), `needs_user` (only the user can do the next step: say what in `next_action`), and
  the endings `rejected`, `no_response` (only after the stated review time and the follow-ups the place
  allows: up to two for platforms, one for newsletters, one comment on an awesome-list PR),
  `removed` (taken down later) and `skipped`.
- **Dates:** `submitted_at`, `live_at` and `decided_at` fill in when the status changes; pass them to
  backfill. **`next_action` and `next_action_on` are yours to set** — HypeDesk never sets a follow-up
  date. Set one on every open entry: after a platform's stated review time, on a scheduled launch day,
  30 days after going live to re-check the listing.
- **Links:** `submitted_url` is what went into the form (perhaps with a tracking link); `url` is the
  public listing or post; `link_seen` is the link to the product on the live listing, read from its
  `rel` attribute, with `link_checked_at`.
- **Money and reasons:** `cost_usd` (what the user actually paid), `reason` (why it was rejected,
  removed or skipped), and private `notes`.
- **Details by kind** (merged; `null` removes a key):
  - platform: `plan_used`, `badge_added`, `badge_placement`, `category`, `copy_variant`,
    `verification_done`, `indexed`, `utm_kept`, `upvotes`, `comments`, `rank`, `featured`, `award`;
  - newsletter: `route_used` (`form`, `email`, `reply`), `issue_date`, `issue_url`, `placement`,
    `clicks`, `follow_up_sent_on`;
  - subreddit: `route` (`feed`, `flair`, `day`, `thread`, `comment`), `thread_url`, `flair`, `title`,
    `upvote_ratio`, `removed_by`, `removal_checked_on`, `repost_allowed_on`;
  - other: `what`, `placement`, `issue_date`, `clicks`, `pull_request_url`.
- **Results:** `add_results` appends dated snapshots — `{at, visits, signups, score, comments, note}`.

Nothing is ever deleted. A mistake, or a place the user decided against, is `skipped` with a `reason`.
A rejected, removed or skipped entry doesn't reopen: a new attempt (a resubmission, a monthly repost)
is a new entry with `repeat: true`; `correct: true` is only for an ending recorded by mistake.

## When to record what

- **Shortlist approved:** one `add_tracking` call with every chosen place as `planned`.
- **Calendar set:** `planned_for` on each.
- **Right after Submit or a post:** `submitted` with `submitted_url`, `cost_usd` and the details
  (`plan_used`, the Reddit `route`), and a `next_action_on` just after the stated review time.
  Queued for a date: `scheduled` with `planned_for`.
- **Live:** `live`, `url`, and `link_seen` read from the live listing itself.
- **Rejected, no response, removed:** the status and the `reason`.
- **Reddit:** score and comments after a day and after a week as result snapshots, and
  `repost_allowed_on` from the subreddit's rules.

Record only what happened, when it happened. Never mark an entry submitted or live unless the user (or
you, with their go-ahead) actually did it.

## The weekly review

Once a week, and whenever the user asks how it's going, start from `get_tracking_overview`:

1. **Overdue and due:** do them or ask the user.
2. **Waiting too long:** past the stated review time, one polite follow-up through the platform's own
   channel; a second a week later at most; then `no_response`.
3. **No follow-up date:** give every open entry one.
4. **Live listings:** open a few and check they're still up and the link still matches `link_seen`;
   a changed link is worth a `report_launch_platform`.
5. **New places:** the weekly check (`new-places.md`).
6. **A short report** for the user: live, waiting, rejected, what's next, and what each place brought.
   Read results honestly: a listing that brought nothing is a result too.

To export or sync, `list_tracking` pages through entries (`response_format: detailed` for every field);
with `changed_since` it returns what changed since a time, for another app to pick up.

## Measuring results

A place is worth repeating only if it brought something, and the user's own analytics are the only
honest source.

- **One tracking link per place.** Where a form asks for the product's URL and accepts any URL, give it
  with UTM tags and store it in `submitted_url`: `utm_source` = the place's domain or subreddit
  (`producthunt.com`, `r-sideproject`), `utm_medium` = `listing`, `community` or `newsletter`,
  `utm_campaign` = the launch (`launch-2026-12`). Never where the form or the place's rules want a
  clean URL, and never in a Reddit post where links are discouraged; referrers still show those.
  Note in `details.utm_kept` whether the tag survived on the live listing.
- **Read results from the user's analytics** about a week after a place goes live and again after a
  month: visits and sign-ups by `utm_source` and by referrer. If the user has connected Google
  Analytics' official MCP server or PostHog's MCP server, query it (read-only); otherwise ask for an
  export or a screenshot from Plausible, Fathom or whatever they use. Don't guess figures.
- **Record** them with `add_results` (`{at, visits, signups, note: "7 days, from Google Analytics"}`),
  and mention the best and the empty places in the weekly report.

## What never goes in an entry

Passwords, codes, card details, and the user's private answers to forms (personal or company data they
typed in). Entries hold places, dates, statuses, links, figures and short facts.

## Sending outcomes back to HypeDesk

HypeDesk's records get better from real outcomes. When the user agrees:

- `give_feedback` with the entry's `entry_id` once it reaches an outcome (`live`, `rejected`,
  `no_response`, `removed`, `skipped`): the outcome, plan, days to live, the link seen and the latest
  results come from the entry, and it's marked shared (the overview stops listing it).
- `rate` with the `entry_id`: the experience right after submitting or posting; results and value once
  it has been live about a week.
- `report_launch_platform` when a platform's record is wrong (the link, the price, the form, a dead
  site), and `suggest_launch_platform` for a launch platform the database doesn't have.

Never include the user's private data in any of them.
