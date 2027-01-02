# Every day: who matters now, and what to do about it

The machine prospects alone. The user's own time belongs to a handful of
people: the one who waits for an answer, the one who just came towards them,
the one they called yesterday. This topic turns the account into that short
list, then carries out what the user approves.

## Contents

1. The brief of the day
2. Hot prospects
3. Conversations waiting for an answer
4. Drafts to approve
5. Before and after a call
6. The review of the week

## 1. The brief of the day

For "what's new?", "what do I have today?", "fais-moi le point".

**Read, all in one go:**

- `get_account_overview`: what blocks, the channels, the credits, the plan;
- `list_hot_prospects`: who came towards the user;
- `list_escalations`: the conversations in the user's hands;
- `list_meetings`: the calls to come, with the second calls the user planned
  (`second_call_at`);
- `list_calls_to_review`: the past calls nobody recorded;
- `get_pipeline_stats` with `window: "7d"`: the week.

`list_pending_messages` only when `inbox` in the overview counts drafts: some
assistants open a panel for it.

**Then choose.** A brief is a selection, never a report:

1. What stops the machine, if something does (LinkedIn disconnected, a step
   switched off, no access): one line, with the fix.
2. Three to five gestures, each on ONE named person, in this order: a call
   today or tomorrow, with its hour (the hours are already on the user's
   clock; offer to prepare it, section 5), someone who waits for an answer, a
   hot prospect to call or write to, a past call to record, a draft to approve.
3. One line of figures for the week.
4. One suggestion at most, only when their data calls for it.
5. One question that a "yes" answers: about the first gesture.

**The shape:**

> **Trois personnes à voir aujourd'hui**
> 1. **Sarah Martin**, DRH chez Nexeo, attend ta réponse depuis hier : « Vous
>    intervenez aussi à Lyon ? »
> 2. **Karim Benali**, fondateur d'Orka, a commenté ton post ce matin. Son
>    numéro est là : à appeler.
> 3. **Julie Roche** : ton appel d'hier n'est pas noté. Il a eu lieu ?
>
> Cette semaine : 41 invitations envoyées, 17 acceptées, 6 réponses, 2 RDV.
>
> Je te prépare la réponse à Sarah ?

> **Three people to see today**
> 1. **Sarah Martin**, HR director at Nexeo, has been waiting for your answer
>    since yesterday: "Do you also work in Lyon?"
> 2. **Karim Benali**, founder of Orka, commented on your post this morning.
>    The number is there: worth a call.
> 3. **Julie Roche**: yesterday's call is not recorded. Did it take place?
>
> This week: 41 invites sent, 17 accepted, 6 replies, 2 meetings.
>
> Shall I draft the answer to Sarah?

Nothing waits for them? Say it in one line, with what the machine is doing.
That is a good day, never a reason to fill the brief with counts.

A brief asked "every morning, automatically" is not what this connector is
for: it works in conversation. The same list waits on the app's Pilotage
(Control) page, and the review of the week arrives by email every Friday.

## 2. Hot prospects

`list_hot_prospects` returns people in order: hot (they came towards the
user), then warm. Each carries `signals` (what they did, and when) and
`next_steps`, the gestures that fit them, decided from facts, with their
price. Say what the person did and when, then offer the gesture. Never a
score.

| Situation | Gesture | How | Price |
| --- | --- | --- | --- |
| They wrote and wait | answer | section 3 | free |
| Their number is known | call | hand over the number and what to open on | free |
| Already written to, no number | find the number | `find_prospect_phone` | 3 credits if found, nothing otherwise |
| Silent on LinkedIn | add them to the email sequence | `contact_by_email` | 1 credit each, when their first email leaves |
| Not written to yet | nothing: the machine writes to hot prospects first | say so | free |
| Balance too short | say what it blocks | `offers.md` | |

- Both paid gestures start with `confirm: false`: it says who can be taken,
  why the others cannot, and the most it can cost. Show that, then
  `confirm: true` on the names the user approved.
- A number takes one to two minutes: start it, carry on, then read it with
  `confirm: false`. Prospects in France and the United States only, ten per
  call.
- Say the credits a gesture uses exactly as the reads give them.

A hot prospect to ring is prepared like a meeting (section 5), and the call
opens on what they just did.

## 3. Conversations waiting for an answer

`list_escalations` gives two lists: the cards (why the AI handed over, with
the prospect's message; `total` counts them alone) and the prospects in the
user's hands. In the second, `waits_on_you: true` means the prospect wrote
last and nobody answered: start there. `false`: the user spoke last, or a
plain « merci » closed the exchange. One look is worth it when that last
answer promised something ("je te l'envoie demain") and the thread shows
nothing since: ask whether it is done. An email conversation carries no
`waits_on_you`: `get_conversation` says who wrote last.

For each one:

1. `get_conversation`. `awaiting_reply_from: "us"` confirms they wait;
   `"prospect"` means the user already answered, so there is nothing to write.
2. Write the answer in the language and the register of the thread, in the
   user's voice: answer their question first, one idea, then one question or
   the next step. Short, like a message typed by hand. A fact you do not have
   (a price, a date, an address) is a question to the user.
3. Show the name and the text. On their yes, `reply_to_lead`: it leaves on the
   channel where the conversation lives. Then close their card, if there is
   one, with `reject_pending_message` on its `pending_id`: it only marks it as
   handled. Giving the conversation back to the AI clears it too.
4. Close the loop, once: "Je rends la conversation à l'IA pour la suite ?" /
   "Shall the AI take it from here?"

| The user says | Do |
| --- | --- |
| "the AI can take over" | `resume_ai_on_lead`: it answers on its next run if the prospect wrote last, otherwise the reminders resume; the cards clear |
| "it is handled", "I answered on LinkedIn" | `reject_pending_message` on the card: it only marks it as handled |
| "write to them again in September" | `snooze_lead` with the date and a `note`: one message on that date, then the normal rhythm. The conversation goes back to the AI with it: say so |
| "forget this one" | `drop_leads`; `restore_leads` brings them back |

A refusal saying we already spoke last: show the last messages of the thread.
Only the user decides on a second one (`allow_consecutive: true`).

## 4. Drafts to approve

A draft waits because the campaign holds its messages for approval, or because
a check doubted one (`attention_reason`). Take them one at a time: the person,
the text, why it waits, your opinion in one line. `get_conversation` before
approving, always.

To change the wording, `edit_and_approve_pending_message`, never a rejection:

| Draft rejected | What happens to the person |
| --- | --- |
| an answer of the AI | the conversation comes back to the user |
| a first message or a reminder | **they leave the prospecting** (`restore_leads` brings them back) |

- `actionable: false`: still being handled, leave it.
- `calendar_outcome_unknown`: ask the user to look in their calendar, then
  `resolve_pending_calendar_outcome` with what they saw.
- A pile (ten or more, several days old) costs meetings: say how many people
  wait behind it, and offer automatic sending again (`cold_dm_mode` and
  `setter_mode` to `auto`, with `update_pipeline_settings`). The follow-ups
  have their own switch, in the app only: Affinage > Envoi / Fine-tuning >
  Sending, « Valider chaque relance avant envoi » / "Review each follow-up
  before sending". The drafts already written still wait: approve them here,
  or « Tout envoyer » / "Send all" in the Messagerie / Inbox.

## 5. Before and after a call

**Before.** Read `get_conversation`, then the offer and the proofs in
`get_campaign_profile`. Give one screen to keep open during the call:

1. who they are and what they already said, in their own words;
2. the sentence to open on: their words or their signal, never the pitch;
3. three questions to dig, the cost of the problem first;
4. the one proof that looks like them, word for word from the profile;
5. the question that decides, and the next step to leave with.

What nobody said is a question to ask, never a fact to bring.

**After.** `list_calls_to_review` lists the calls the user said nothing about.
Nobody but the user knows whether the person came: ask, then record with
`record_call_outcome`. When they have just told you how it went, record it at
once. Every outcome below goes with `attended: true`.

| What the user tells you | What to send |
| --- | --- |
| They came, nothing decided | `attended: true` |
| Signed | `outcome: "won"`, with `amount` (sold once) and/or `recurring_monthly` (each month), in euros |
| A second call | `outcome: "r2"`, with `next_call_at`: the date is only noted, so tell the user to put it in their calendar |
| Interested, later | `outcome: "follow_up"`, with `next_call_at` and a `note`: what they said, in the user's words. ONE message leaves to the prospect on that date |
| Not interested | `outcome: "lost"`: the planned reminders stop |
| Did not come | `attended: false`; `rebook: true` proposes another slot to the prospect, only when `rebook_offered` is true |

The two that write to the prospect (`follow_up`, `rebook`) need a yes of their
own. An after-call message of the user's own (`channels.md` section 4) may
leave as well: never promise that nothing will.
An interested prospect with no date yet: ask for one, a follow-up without a
date is forgotten.

`last_30_days` gives what the calls brought, in cents: say euros. The meetings
to come are in `list_meetings`, which only sees those the AI put in a
connected calendar: never say "no meeting" from it alone. The true count of
goals reached is `goals_by_channel` in `get_pipeline_stats`: take off
`goal_links` (and `email.goal_links`), the booking links only sent, before
calling them meetings.

## 6. The review of the week

Read `get_pipeline_stats` for `7d`, then `30d`; `check_campaign_setup`; and
`get_campaign_profile` for `target_freshness`. Then, in this order:

1. **The result**: meetings and replies of the week, against the usual week.
2. **What explains it**: the first stage that fell (invitations, acceptances,
   replies, meetings). One cause, not five. `diagnosis.md` has the levers of
   each stage.
3. **One thing to change**, with the exact new text, ready to apply. A target
   on the same audience for six weeks or more comes first (`targeting.md`
   section 8); a `weekly_target_proposal` is better than your own taste.
4. The calls to record and the hot prospects left, as in the brief.
5. The one offer the data calls for, if any (`offers.md`).

Reading the figures: about a third of invitations get accepted, often within
2 to 5 days, so a week's invitations are judged the week after. Judge a change
on one or two weeks of sends, never on ten people. An invitation without an
answer for 30 days is silence, never a refusal.
