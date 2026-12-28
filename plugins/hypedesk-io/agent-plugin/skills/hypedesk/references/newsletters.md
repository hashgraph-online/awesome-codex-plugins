# Newsletters: a pitch to an editor, not a form

Version 2026-11-27. For HypeDesk's newsletters collection — separate from the launch platforms, with
its own tools (`search_newsletters`, `get_newsletter`) and its own daily counts: newsletters whose
editors feature new products for free, through a submission form, a shared address such as `tips@`,
or a reply to an issue. Some also sell placements (`pricing: freemium`); the free route is the one we record. A
feature puts the product in front of readers who opted in to hear about new tools, so fit matters
more than size: a 4,000-reader niche newsletter can beat a 100,000-reader general one.

## Choose the newsletters that fit

- **Search with the product's niches:** `search_newsletters` with the niches from the kit. `min_audience`
  keeps only newsletters that state at least that many subscribers; leave it out to see small niche
  ones too. `routes` narrows to `form`, `email` or `reply`; `pricing: ["free"]` leaves out the ones
  that also sell placements.
- **Read the readers, not just the number.** Open the record (`get_newsletter`): `short_description`
  says what it covers and features; `audience.size` is what the newsletter itself claims (with
  `audience.source`, the page that says it), never our estimate; `sending` gives the cadence, the
  issue day and the last issue we saw. Prefer newsletters whose recent issues feature products like
  this one, for readers who could use it: read one or two issues on the newsletter's archive.
- **Active only.** Every record sent an issue in the last 60 days when we checked (`status: active`);
  if the archive shows nothing recent, mark the entry `skipped` and, when the user agrees, say so with
  `give_feedback` on the entry: that's how a newsletter's wrong facts reach HypeDesk
  (`report_launch_platform` takes platforms only).

## Read the route

| `feature_route` | What to do |
| --- | --- |
| `form` | Open `how_to_get_featured.submit_url`; when `form` is captured it says every field and limit. Fill it in the user's browser like any platform's form (`submitting.md`). |
| `email` | Draft an email to `how_to_get_featured.submit_email` (always a shared role address) for the user to send from their own mail. |
| `reply` | The user subscribes, then replies to an issue with the pitch. Draft the reply; the user sends it. |

`account_required: true` means the way in needs a sign-in, which the user does.

Never send an email or a reply yourself unless the user's own email tools are connected and they
approve that exact message.

## What editors pick

Editors choose for their readers, not for the maker. A pitch gets picked when the product is:

- **New or newly better:** launched in the last weeks, or a real update.
- **Useful to these readers:** one clear job, for the people who read this newsletter.
- **Specific:** what it does in one sentence, with a concrete example or number.
- **Easy to try:** a free tier, a trial or a reader discount, and one clear link.
- **Easy to feature:** a ready one-line description and a good image (the kit's square logo or a
  screenshot) the editor can paste.

## The pitch

- **Subject:** short and plain: "New tool for {readers}: {product} — {what it does}".
- **Three sentences:** what it is and who it's for; why it's useful or different, with one concrete
  detail; what readers get (free tier, discount). Then the link and one image.
- **From the maker, in the first person,** saying they made it. Facts only from the kit, the
  product's site or the user; anything else is a `[CHECK: …]` for the user.
- **Show the user every pitch before it goes,** as it will be sent: it goes out under their name.

## Timing and follow-up

- **Before the issue day** in `sending.issue_day` (most editors close an issue a few days early).
  With no stated day, pitch early in the week.
  Spread pitches over the launch week; don't send them all on the same morning.
- **At most one polite follow-up,** after one or two issues have gone out without the product: a
  short reply to the first email, with anything new. Then stop.
- **Never pay** for a placement unless the user decides to; a newsletter's paid options are outside
  what we track.

## Track it

Record each pitch as a tracking entry (`tracking.md`): `place_kind: "newsletter"`, `place_ref`
the newsletter's domain (the record's `track_as` has both), status `submitted` when the pitch goes
out, `live` with the issue's URL when the product is featured, `no_response` after the follow-up
stays unanswered. `details` takes `route_used`, `issue_date`, `issue_url`, `placement`, `clicks`
and `follow_up_sent_on`. Use a tracking
link (`utm_source={newsletter domain}&utm_medium=newsletter`) where the form or the email allows it,
and add the visits and sign-ups the issue brought to the entry's results. When the user agrees, send
the outcome back with `give_feedback` and `rate`: other makers see the averages in `get_newsletter`.
A newsletter outside HypeDesk's collection is tracked as `other` with its URL.
