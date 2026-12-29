# Maker communities: a post, not a listing

For records with `type: community`: Show HN on Hacker News, Indie Hackers, MakerMap, WIP and other
communities where the product gets its own post or page that people discuss, follow or vote on. A
community is a room full of people, not a directory: what works is a maker talking about what they
built, and what fails is anything that reads like an ad.

## Before you draft

- **Read the record first.** Its `notes` and form say what the community allows, how a post is made,
  and what gets removed. Then read the community's own rules page; rules change, and the community's
  page wins over our record (report the difference with `report_launch_platform`).
- **Check the product is ready for this audience.** Can people try it today? Is there something
  worth discussing (how it was built, a hard problem, an unusual choice)?
- **One community per day, away from launchpad days**, so the user can be present to answer.

## The post

- **As the maker, in the first person,** saying plainly that they built it.
- **Value first:** what it does, for whom, why it exists, what's interesting about how it works, and
  what feedback the maker wants. Links where the community allows them, usually one.
- **One post per community.** No identical text posted in several communities: each gets its own
  version for its readers.
- **No vote requests,** to anyone, anywhere: not in the post, not in a DM, not in the user's channels.
  Communities detect it and remove the post or ban the account.
- **The user's go-ahead on every community post,** shown as it will appear: it goes out under their
  name. Facts follow the same rule as all copy: only from the kit, the product's site or the user;
  everything else is a `[CHECK: …]`.

## After posting

- **Stay for the comments.** The first hours decide how a post does. Help the user answer every
  question: honest, specific, thankful for criticism. Never argue, never defend with hype.
- **Track it** with `add_tracking` and `update_tracking` (`tracking.md`): the post URL, the date, and what it
  brought.
- **Don't repost** a removed or ignored post. Ask the moderators politely why it was removed, at most
  once, and only when the community's rules say how.

## Show HN (Hacker News)

- **Only something people can try now:** a working product, an open-source project, a demo. No
  sign-up wall before people can see it, no landing page or waitlist, no fundraising or hiring posts.
- **Hacker News doesn't allow AI-generated or AI-edited text.** Here you coach, the maker writes:
  suggest what to cover (what it is, why they made it, what's technically interesting, what they want
  to hear), review it for clarity, and let the maker post it in their own words. Don't write the
  title, the text or the comments for them.
- The title starts with `Show HN:` and says plainly what it is; no superlatives or marketing words.
- The maker answers comments themselves, in their own words, the same day.

## Subreddits

`search_subreddits` finds subreddits where a maker may present a product (by project kind, the
platform it's made for, the route and weekly visitors); `get_subreddit` gives one subreddit's rules,
where a product post may go (the feed, a flair, set days or a recurring thread, with how to find it),
links allowed, karma and account-age limits, how often you may post, its AI-content and commercial
policies, what gets attention there and posting instructions. Each has its own daily count.

- **The user posts by hand,** from their own account: Reddit forbids automated posting and voting. You
  draft the title and body from the record's instructions and the approved kit; they post it.
- **Follow the route.** A thread-only subreddit means a comment in that thread, not a post; a
  flair route means that flair; set days mean those days.
- **Check the limits first:** karma and account age the user's account must have, and how often a
  product may appear. A post that breaks them is removed, sometimes with a ban.
- **Say they built it** when the record's `disclosure_required` is true (and it rarely hurts anyway).
- **One subreddit a day, never the same text in several,** and the user stays to answer comments.
- **The subreddit's own rules page wins** over our record. If they changed, tell the user and, when
  they agree, say so with `give_feedback` on the entry (there's no report tool for subreddits).
- **Track each post** with `place_kind: "subreddit"` and the record's `track_as.place_ref`.
