# Launch day on voting launchpads

For platforms whose record says `type: launchpad` with `launch.voting: true` (Product Hunt and the many
daily or weekly launchpads like it). A launch there is an event: it rewards a week of preparation and a
present maker, and it punishes vote games.

## 1. Pick the day

- Read the record: `launch.cadence` (daily, weekly), `form.notes` and `agent_auto_howto` for when
  launches go live and in which time zone, how far ahead you can schedule, and whether the free queue
  is weeks long (submit those early).
- Choose a day the user can be online for most of the launch window, away from public holidays in
  their main markets.
- One big launch per day. Space launchpads a few days apart so each gets the user's attention; small
  directories can go any day.

## 2. The week before

- The kit is approved (`submission-kit.md`), the listing is drafted in the platform's own
  order, and scheduled where the platform allows it.
- The maker profile is complete (photo, short bio, links); co-makers are added if the platform supports
  it.
- The first comment is drafted: why the user built it, who it's for, what's included or free, what's new
  if it's a relaunch, and a question that invites feedback. 600–1,200 characters, plain words, no
  hype, no request for votes.
- Answers to the questions people will ask (pricing, data, how it differs, what's next) are prepared.
- A short announcement for the user's own channels (newsletter, X, LinkedIn, community they belong to)
  links to the listing — written for the user to post themselves.
- Any launch offer (discount code, extended trial) is real and works.

## 3. When it goes live

- Check the listing: name, tagline, links, images, pricing. Fix anything wrong at once.
- Post the first comment as soon as the listing is live (the user approves it before; posting it is part
  of the submission they approved).
- Remind the user to share their announcement.

## 4. During the day

- Reply to every comment within about an hour: specific, thankful, no copy-paste. Draft replies for the
  user and post them only as the user allowed; it's their name on every reply.
- Treat bug reports and feature requests as gifts: answer, and note them for the user.
- Rank is information, not a goal: never chase it with tactics below.

## 5. What gets launches removed

- asking for upvotes ("please upvote") — ask for feedback or a visit instead
- vote exchanges, vote rings, paid votes, new or fake accounts voting
- mass direct messages to strangers, spam in other launches' comments
- the same product launched twice in the platform's waiting period

Every platform states its own rules. In the record, `form.notes` holds what a submitter needs beyond
the fields (review notes, a payment step, badge instructions) and `agent_auto_tips` the traps met while
submitting. When in doubt, don't.

## 6. After the launch

- Add the platform's badge to the site only if the user wants it (some badges make the link dofollow;
  the record says so in `badge` and `link`).
- Thank the people who commented, and follow up with those who asked for something.
- Check the live listing's link, record it with `update_tracking`, and, when the user agrees, share the outcome with `give_feedback` (the entry's `entry_id`): live,
  free or paid, days to go live, the link you see and what it brought (visits and sign-ups from the
  platform's referrer in the user's analytics). Rate it with `rate`: the experience now,
  results and value about a week later.
- Update the tracking entry and plan the next launchpad a few days out.
