# Autopilot: launch everywhere, the user only signs in

Autopilot runs a product's launch every day from one approval. The user says once which rules to follow; from
then on you submit, follow up and plan without asking per place. What only a person may do stays with the
user: signing in, making every payment, passing a bot check, and posting in communities (Show HN, Reddit).

## Set it up once

1. **Product and kit.** Read the product's site (the URL the user gives). Build the whole kit from it
   (`submission-kit.md`): names, every description length, categories, tags, logo, screenshots, founder
   name and email the user wants on forms. Show the kit once and save the approved version with
   `add_project` (or `update_project kit`).
2. **Rules.** Ask the user these, in one message, with a sensible default for each:
   - how many submissions a day (default 10, at most 50);
   - a budget for paid listings (default zero: free and freemium options only). It is a limit for choosing
     places, not permission to spend: the user makes every payment;
   - which kinds of places (default launch platforms and newsletters);
   - anything to avoid or prefer, in their words.
3. **Save the approval.** Only after the user agrees, save it:
   `update_project` with `autopilot: {enabled: true, daily_limit, budget_usd, kinds, note}`. HypeDesk stores when
   it was approved. Repeat back in one line what autopilot will do every day.
4. **Plan the first days.** Call `get_autopilot_run`. Judge `plan_next` against the product and the kit (skip
   places whose audience or rules don't fit) and add the ones that fit with `add_tracking` (status `planned`,
   `planned_for` spread over the next days, the daily limit a day).
5. **Schedule the daily run** where the client can:
   - Claude Code and ChatGPT: offer the user a daily scheduled task that says "Run HypeDesk autopilot for
     <project>", and set it up only if they agree.
   - Clients without scheduling: tell the user to say "run autopilot" once a day; nothing is lost when a day is
     missed, the next run picks up what is due.

## Every run

1. `get_autopilot_run` with the project id (and the user's local date). Work through its lists
   with the steps below.
2. **Sign-ins first, together.** If `sign_ins_needed` lists places, ask the user once, at the start, to sign in to
   all of them in the browser you use; then continue without interrupting them.
3. **Submit `submit_today` in order** (`submitting.md`): open each place's record when you need the form
   (`get_launch_platform`), fill every field from the approved kit within its limits, submit, and record it with
   `update_tracking` (status `submitted`, `submitted_at`, `next_action_on` in 7 days). Don't ask per place: the
   rules were approved. Stop and leave it for the user (status `needs_user` with a one-line `next_action`) when a
   place asks for a password, any payment, a bot check, or a choice the rules don't cover. A record
   says free, freemium or paid, not the amount, and HypeDesk doesn't check spending against the budget: before choosing a paid place, compare its current price
   and the user's `cost_usd` so far (`spent_usd` in `get_tracking_overview`) with the budget.
4. **Fill the free slots.** `free_slots` is today's room left after `submit_today`. When it is above 0, add the
   best-fitting places from `plan_next` (no account first) with `add_tracking` (status `planned`, `planned_for`
   today) and submit them in this run, up to `free_slots`.
5. **Tidy `held`.** These are planned entries that are due but can't be submitted; each has a `reason`:
   - `removed` (the place left HypeDesk) → status `skipped`;
   - `not_accepting` (the place takes no submissions now) → keep it `planned`, `next_action_on` in 14 days;
   - `paid` (paid only, and the budget is zero) → status `needs_user`, `next_action` "Pay for the listing or skip it";
   - `already_submitted` (it carries `submitted_at`) → status `submitted`, `next_action_on` 7 days after it.
6. **Follow-ups due**: do what `next_action` says (resend a confirmation, answer a reviewer, fix a rejected field).
   `follow_ups_due` holds submitted entries whose `next_action_on` has come and scheduled entries whose
   `next_action_on` (or, without one, `planned_for`) has come.
7. **Plan next**: judge `plan_next`; add the ones that fit as `planned`.
8. **Report** in a few lines: submitted today, waiting on the user (with what they need to do), live since the
   last run, planned next.

### What `submit_today` holds

Only planned entries you can submit today: `planned_for` and `next_action_on` have both come (or are empty), the
entry has no `submitted_at`, and its place is still listed, accepting submissions and, with a zero budget, free or
freemium. The rest is elsewhere, never under two keys: a later date appears nowhere until that day, `scheduled`
and `submitted` entries are in `follow_ups_due`, `needs_user` entries in `waiting_on_user` (with their `due`
date), and due entries kept back by their place in `held`.

- **Scheduled** means the place has the submission in its queue for a set day (`planned_for`, the queue or launch
  date). It is never submitted again; it comes back as a follow-up on that day to check it went out.
- **Defer through `next_action_on`.** When a place can't take the submission today (its free queue is full, its
  free plan is paused, its form is broken), keep the entry `planned` and set `next_action_on` to the day to try
  again, with a one-line `next_action`. It leaves `submit_today` until then.

HypeDesk checks every submitted listing daily on its own: when a listing appears it turns the entry live and
records the link it gives; a link that changes or a listing that disappears gets a note. You don't need to
check listings yourself.

## Changing or stopping

- "Pause autopilot" → `update_project autopilot: {enabled: false}`. "Change the limit to 5" → the same with
  `daily_limit: 5` (any change of the rules is a new approval).
- Never widen the rules yourself: a higher limit, a budget or a new kind of place needs the user's yes.

## Rules that do not bend

- One submission per place and product; true claims only, from the kit and the product's site.
- No vote rings, no fake reviews, no mass posting in communities; communities are the user's.
- Never type a password, pass a bot check or pay; the user does those, whatever the budget.
