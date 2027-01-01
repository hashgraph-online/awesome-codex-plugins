# Diagnosis: "it doesn't work", "what do my conversations say?"

Almost every complaint about results is a setting, rarely the machine. A
precise settings fix beats any reassurance.

## Contents

1. Always start here
2. Which stage is broken
3. Nothing found
4. Found, no invitations
5. Accepted, no first message
6. Sent, few replies
7. Replies, no meetings
8. Meetings, nobody shows up
9. Reading the conversations
10. How to say it
11. When the fix is an offer

## 1. Always start here

`check_campaign_setup`, with the `campaign_id` when there are several.

- `findings` are facts already decided, each with its meaning. A `blocked`
  one means nothing can leave now: say it first, with what to do.
- `targeting` is the user's raw text: judge it with `targeting.md`.
- `weekly_target_proposal`, when present, is built from who really accepted,
  answered and booked: prefer it to your own taste.

Then, together, `get_pipeline_stats` with `window: "30d"`,
`get_campaign_profile`, `get_pipeline_settings` and `get_win_loss_data`.

A campaign launched less than two weeks ago is usually on time, not broken:
the first meeting comes between day 2 and day 11 when there is one
(`setup.md` section 3). Say where it stands before changing anything.

## 2. Which stage is broken

Follow the prospect, and stop at the FIRST stage that does not hold. Fixing a
later one changes nothing.

| The figures say | Section |
| --- | --- |
| few or no new prospects | 3 |
| prospects waiting, few invitations sent | 4 |
| invitations sent, under a quarter accepted | 6, points 1 and 5 |
| accepted, few first messages | 5 |
| first messages sent, few replies | 6 |
| replies, few meetings | 7 |
| meetings booked, people missing | 8 |

About a third of invitations are accepted on average, often within 2 to 5
days. For everything else, compare with the campaign's own past (`7d`, `30d`,
`lifetime`), never with a figure from memory.

## 3. Nothing found

- LinkedIn disconnected -> `get_linkedin_connection_link`.
- Prospect search off -> `toggle_pipeline`, `lead_scraper` on.
- Target too narrow, stacked or invisible -> rewrite it (`targeting.md`).
- A never-contact list nobody remembers -> read it to the user; a line naming
  the buyers drops them silently.
- Regions outside the chosen countries, or a region that filters every
  country.
- Quality gates on a young or non-Western audience:
  `lead_filter_min_connections` 0-20, `lead_filter_require_photo` `false` if
  the user accepts more noise.
- Buyers not on LinkedIn (`targeting.md` section 7).

## 4. Found, no invitations

- Connection requests off.
- The account's weekly ceiling reached: it comes from the LinkedIn plan, is
  readable in `limits` of `get_account_overview`, and is changed in the app
  only.
- LinkedIn slowing the account down: the pace backs off on purpose.

## 5. Accepted, no first message

- First message off.
- Validation mode on (`cold_dm_mode` = `semi_manual`): drafts wait in
  `list_pending_messages`. The most common invisible blocker. Help the user
  clear them (`daily.md` section 4) or go back to automatic.
- A two-hour sending window or no sending day.
- `send_first_message` sends one now, inside the daily budget.

## 6. Sent, few replies

First read a few real threads and who those people are (`list_leads`). Then,
in order:

1. **Wrong people**: they do not match the buyers -> sharpen `my_target`.
2. **Wrong register**: tu/vous or tone off for this audience -> `formality`,
   `tone`.
3. **A first message that fights itself**: a template, instructions and a
   free offer that say different things -> keep one, empty the rest
   (`field-map.md` section 7).
4. **Thin identity or offer**: messages stay generic -> run the interview of
   `identity.md`.
5. **A worn audience**: replies fell after weeks on the same people
   (`target_freshness`, `30d` against `lifetime`) -> refresh the target
   (`targeting.md` sections 5 and 8).

One change at a time, then judge after one or two weeks of sends. Reply
rates also move with the season.

## 7. Replies, no meetings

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
  towards the user; propose the gesture for each (`daily.md` section 2).

## 8. Meetings, nobody shows up

Nothing around the meeting -> `channels.md` section 4: a message before the
call, the reminder on the day, another slot for those who missed it.
`list_media` shows what can be sent with them (a demo, a case). After the
call, record what happened: `daily.md` section 5.

## 9. Reading the conversations

For "analyse my conversations", "why do they say no?", "what works?".

1. `get_win_loss_data` first: the last prospects won and lost, with their
   threads, five on each side. One call says more than twenty threads opened
   one by one. Nearly empty on a young campaign: `list_leads` with
   `status: "discussion,talk_to_human"` names the people who answered.
2. `search_conversations` on a word they use ("price", "déjà quelqu'un", a
   competitor's name). `truncated: true` means examples, not a count.
3. `get_conversation` to check a point, ten threads at most.

What to look for, in this order:

| What you see | The setting |
| --- | --- |
| the lost ones do not look like the buyers the user described | the target |
| people answer the first message, then stop at the offer | `my_product` is vague or long; the approach (`setter_meeting_path`) |
| the same objection in three threads | `my_objections`, with the user's real answer |
| the AI hands over something it could answer | the missing fact, in `my_product` |
| what the user typed by hand works better | their voice: `start_voice_import` |
| the AI asks question after question | `custom_setter_instructions` or qualification questions to shorten |
| won prospects share a role, a size, a sector | a sharper target, or a second campaign on them |

Conclude only on what at least three conversations show; one thread is an
anecdote. Quote the prospect's own words, name the setting, give the exact new
text:

> **Ce que disent tes 10 dernières conversations**
> - 3 prospects perdus sur 5 demandent le prix au deuxième message, puis se
>   taisent. J'ajoute à tes objections courantes : « Le prix dépend du nombre
>   de sites, de 900 à 2 400 €. On le fixe ensemble en dix minutes. »
> - Tes 5 gagnés dirigent tous une équipe de plus de 10 personnes. Ta cible
>   commence à 1 : je te propose de la remonter à 10.
>
> Je commence par le prix ?

The price in that example came from the user. Ask for it when it is missing.

## 10. How to say it

A disappointed user wants to know what happens now, not a report. Under 200
words, in this order:

1. one line on where it stops, with two figures;
2. the cause, shown by one or two sentences their prospects really wrote;
3. the ONE change to make first, with its exact text, ready to apply;
4. one question.

A second cause waits for the next message: name it in half a line. Someone who
waits for an answer today is worth that half line. No excuse, no promise on a
number of meetings; a date to look again (one or two weeks of sends) instead.

- Name the setting, propose the exact text, offer to apply it. Never a
  defect of MimikFlow or of "the AI", never internal mechanics.
- The stored history is a synced copy of LinkedIn. A doubled message or a
  missing date is a probable copy artifact: present it neutrally and suggest
  checking the real thread, never as messages the machine sent.
- An empty optional field is never the cause by itself.
- `connection_not_accepted` means the invitation went unanswered for about 30
  days, never that the prospect refused.
- "Nothing is wrong, keep going" is a real answer when the figures say so.

## 11. When the fix is an offer

Fix the settings first. Then, if the diagnosis shows a limit the plan sets
(every campaign slot taken while the target runs dry, conversations nobody
has time to answer, several accounts to run, hot prospects without a number),
propose the one offer that unblocks it, with its price: `offers.md` moment D.
