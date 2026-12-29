# New places: come back every week

HypeDesk's database grows every day: new launchpads, directories, communities and newsletters are
researched and added, and existing records change (a platform turns its links nofollow, starts charging, closes). A
product that was launched once keeps finding new places to be seen. This guide is the routine that
turns that into a short list for the user, without spending the quota on noise.

## When

- **Once a week per product**, after the first round of submissions is done.
- **At the start of a new session** when the user works on a product you have launched before.
- **When the user asks** "anything new for <product>?".

The date of the last check is the project's `new_places_checked_on` (`get_tracking_overview` or
`get_project` shows it). None yet: use the date the project's first entries were added.

## 1. Search for what's new (one search per product)

Call `search_launch_platforms` with:

- `added_since`: the last check's date;
- the same filters the product's first shortlist used: its `niches`, the `types` that made sense,
  `free_only` and the badge rule from the user's two answers in `launch/kit.md`, a `min_quality` of 5
  unless the user wants everything;
- `sort: "newest"`.

One search per product per check; page with `next_cursor` only if the first page was full and useful.
Newsletters are a separate collection: one `search_newsletters` with the same `added_since`, the
product's `niches` and `sort: "newest"` (it uses the newsletter count, not the platform one). Awesome
lists likewise: one `search_awesome_lists` with `added_since`, the product's `accepts` and `sort: "newest"`.
Skip places the project already tracks (`list_tracking` with the `project_id`; any status,
`skipped` included: the user said no).

## 2. Open only what fits

From the summaries alone, pick the places that fit the product (audience, language, link type,
pricing). Open details (`get_launch_platform`, or `get_newsletter` for a newsletter) only for those
you will draft now; save each record in `launch/platforms/<domain>.json` (or
`launch/newsletters/<domain>.json`) as usual. Add them with `add_tracking` as `planned`.

## 3. Look again at the places the product already uses

A short look, no extra searches:

- **Repeat chances.** Entries whose `details.repost_allowed_on` has arrived (a subreddit allows the product
  again), launchpads that allow a relaunch after a set time (the record's `notes`), and recurring
  threads or monthly showcases the product posted in before.
- **Changed records.** For the few live places that matter most, `get_launch_platform` shows
  `recent_changes`: a link that turned nofollow, a platform that started charging or stopped
  accepting products. Note it in the entry, and tell the user if it changes what the listing is worth.
  Don't reopen every record every week; once a month for the important ones is enough.

## 4. Tell the user in two lines and a table

"N new places fit <product> since <date>", then a table: place, type, why it fits, pricing, link,
badge. Then the repeat chances and any changed record. Wait for the user's yes before drafting, as in
the first round; an approved shortlist follows the usual steps (draft, approve, submit, track).

Set the project's `new_places_checked_on` to today with `update_project`, even when nothing new fits.
A repost or relaunch is a new entry with `add_tracking` and `repeat: true`.

## Keep the quota

A weekly check costs one search per product (and one newsletter search) and a detail per place you
will actually use. If the day's
quota is low (`get_launch_platforms_access` shows it), check the most important product today and the
rest tomorrow.
