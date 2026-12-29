# Diagnosis: "it doesn't work"

Almost every complaint about results is a setting, rarely the machine. A
precise settings fix beats any reassurance.

## Contents

1. Always start here
2. Nothing found
3. Found, no invitations
4. Accepted, no first message
5. Sent, few replies
6. Replies, no meetings
7. Meetings, nobody shows up
8. How to say it
9. When the fix is an offer

## 1. Always start here

```
check_campaign_setup        (campaign_id when there are several)
```

- `findings` are facts already decided, each with its meaning. A `blocked`
  one means nothing can leave now: say it first, with what to do.
- `targeting` is the user's raw text: judge it with `targeting.md`.
- `weekly_target_proposal`, when present, is built from who really accepted,
  answered and booked: prefer it to your own taste.

Then `get_pipeline_stats` for the numbers and `get_campaign_profile` /
`get_pipeline_settings` for the settings. Fix the first broken stage of the
funnel, not the last one.

## 2. Nothing found

- LinkedIn disconnected -> `get_linkedin_connection_link`.
- Prospect search off -> `toggle_pipeline lead_scraper on`.
- Target too narrow, stacked or invisible -> rewrite it (`targeting.md`).
- A never-contact list nobody remembers -> read it to the user; a line naming
  the buyers drops them silently.
- Regions outside the chosen countries, or a region that filters every
  country.
- Quality gates on a young or non-Western audience:
  `lead_filter_min_connections` 0-20, `lead_filter_require_photo` `false` if
  the user accepts more noise.
- Buyers not on LinkedIn (`targeting.md` section 7).

## 3. Found, no invitations

- Connection requests off.
- The account's weekly ceiling reached: it comes from the LinkedIn plan, is
  readable in `get_pipeline_settings`, and is changed in the app only.
- LinkedIn slowing the account down: the pace backs off on purpose.

## 4. Accepted, no first message

- First message off.
- Validation mode on (`cold_dm_mode` = `semi_manual`): drafts wait in
  `list_pending_messages`. The most common invisible blocker. Help the user
  approve or switch back to automatic. Rejecting a first-message draft drops
  the prospect; `restore_leads` brings them back.
- A two-hour sending window or no sending day.
- `send_first_message` sends one now, inside the daily budget.

## 5. Sent, few replies

First read real threads (`get_conversation` on prospects in `first_contact`)
and who those people are (`list_leads`). Then, in order:
1. **Wrong people**: they do not match the buyers -> sharpen `my_target`.
2. **Wrong register**: tu/vous or tone off for this audience -> `formality`,
   `tone`.
3. **A first message that fights itself**: a template, instructions and a
   free offer that say different things -> keep one, empty the rest
   (`field-map.md` section 7).
4. **Thin identity or offer**: messages stay generic -> run the interview of
   `identity.md`.
5. **A worn audience**: replies fell after weeks on the same people
   (`target_freshness`, 30d against lifetime) -> refresh the target
   (`targeting.md` sections 5 and 8).

One change at a time, then judge after one or two weeks of sends. Reply
rates also move with the season; compare with the campaign's own past.

## 6. Replies, no meetings

- The AI that answers is off, or the plan does not include it.
- Conversations waiting for the user: `list_escalations`. A prospect who
  waits for a human for days is lost; this is often THE cause.
- No calendar and no booking link (`get_campaign_profile` > `calendar`).
- The approach never proposes: `setter_meeting_path` `direct`, and check
  that `custom_setter_instructions` does not ask for a long discovery first.
- Instructions that make the AI interrogate ("ask 3 questions before
  anything") -> shorten them, or use qualification questions instead.
- Objections handed over instead of answered -> fill `my_objections` with
  the user's real answers.
- Hot prospects untouched: `list_hot_prospects` names people who came
  towards the user; propose the gesture for each.

## 7. Meetings, nobody shows up

Nothing set around the meeting -> `update_meeting_moments` or the meeting
keys of `update_pipeline_settings`: a confirmation right after booking, a
reminder the day before, a message adapted to whether the prospect came.
`list_media` shows what can be shown (a demo, a case) in those messages.
After the call: `list_calls_to_review` and `record_call_outcome`.

## 8. How to say it

- Name the setting, propose the exact text, offer to apply it. Never a
  defect of MimikFlow or of "the AI", never internal mechanics.
- The stored history is a synced copy of LinkedIn. A doubled message or a
  missing date is a probable copy artifact: present it neutrally and suggest
  checking the real thread, never as messages the machine sent.
- An empty optional field is never the cause by itself.
- `connection_not_accepted` means the invitation went unanswered for about 30
  days, never that the prospect refused.

## 9. When the fix is an offer

Fix the settings first. Then, if the diagnosis shows a limit the plan sets
(every campaign slot taken while the target runs dry, conversations nobody
has time to answer, several accounts to run, hot prospects without a number),
propose the one offer that unblocks it, with its price: `offers.md` moment D.
