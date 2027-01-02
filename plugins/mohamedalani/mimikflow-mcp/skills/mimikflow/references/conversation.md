# Reminders and the AI that answers

Two different writers, two different fields:

- **Reminders before a reply** (« Relances » / "Follow-ups" step): written to
  people who have not answered yet.
- **The AI that answers** (« Setter » step): writes once the prospect replied,
  up to the goal, books the meeting in a connected calendar, and hands over to
  the user when a case is outside what it can do alone.

Read two or three real conversations before changing anything: half of the
wishes are already done, and the other half reads differently on a real thread.

## Contents

1. Voice: tone, tu/vous, approach
2. Reminders
3. The AI that answers
4. Objections
5. Qualification questions
6. When the user takes over
7. Calendar and goal
8. A good instruction

## 1. Voice: tone, tu/vous, approach

All three are menus, written with `update_pipeline_settings`, read by every
message:

- `tone`: `automatique` picks a tone for each prospect from their profile and
  is the advised default. A fixed tone (`professionnel`, `chaleureux`,
  `direct`, `pair_a_pair`, `expert`, `haut_de_gamme`, `corporate`,
  `décontracté`) when the user's brand needs one voice everywhere.
- `formality`: `tu` or `vous`, see `first-message.md`.
- `setter_meeting_path` (« Approche commerciale » / "Sales approach"):

| Value | In the app | What it does | Fits |
| --- | --- | --- | --- |
| `direct` | « Direct » / "Direct" | proposes the call as soon as the prospect shows a problem, an interest or asks about the offer | most offers |
| `show` | « Montrer sur son cas » / "Show it on their case" | proposes to show what the offer gives on their own case | software, visual results |
| `relation` | « Faire connaissance d'abord » / "Get acquainted first" | builds the exchange first, proposes later | high-trust services, buyers who dislike being pushed |

"Make it sound like me" is none of these: it is `start_voice_import`, which
reads their own LinkedIn messages (`field-map.md` section 4).

The AI already follows the prospect's own energy lightly (a short prospect
gets short answers). Do not write rules like "if they use a smiley, use one".

## 2. Reminders

- Rhythm: `timing_max_follow_ups` (how many) and `follow_up_pace`
  (`dynamic`, `standard`, `relaxed`). Six is the default and the right number:
  beyond, they book almost nothing; under four leaves meetings on the table.
  The app names the pairs, « Rythme des relances » / "Follow-up pace": six and
  `dynamic` is « Dynamique » / "Dynamic", the advised one; six and `standard`
  « Standard » / "Standard"; four and `relaxed` « Espacé » / "Spaced out".
- Someone who answered, then went quiet: `timing_max_follow_ups_after_reply`,
  six by default. Reminders work best there: one person in three still answers
  the first, one in five the second, one in six the third. The number is the
  user's choice, zero included: say what a low one costs, raise it when they
  ask.
- By default the AI alternates short questions and reminders that bring
  value, drawn from `social_proof_stories`. So the first lever on dry
  reminders is real proofs with figures, not instructions.
- `follow_up_instructions`: a few sentences of intent, e.g. "bring up the case
  of the logistics client in one reminder", "mention the webinar of the 14th".
- News to announce once to silent prospects: `set_latest_update`.
- Written word for word by the user: `follow_up_mode` `templates`,
  `follow_up_templates` `{"1": "...", "2": "..."}` with `{first_name}`,
  `follow_up_template_waits` = the day of each counted from the first
  message, increasing (`{"1": 3, "2": 7, "3": 14}`, never the gaps), and
  `follow_up_templates_exact` `on` to send them exactly as written.
- Never "did you see my message?", never five questions in a row: the
  default sequence already avoids both.

## 3. The AI that answers

`custom_setter_instructions` (« Instructions personnalisées » / "Custom
instructions"): two to five sentences of intent about this offer. Not a
script, not a list of bans, not the tone.

The AI already: answers a direct question before anything else, treats an
objection in its own message before proposing again, proposes two precise
slots when a calendar is connected, never invents a contact detail, a price
or a result, stops on a no, and hands over when the request is outside its
scope (a partnership, a physical meeting, a custom quote, a phone call asked
by the prospect).

Length: `setter_max_phrases` (1-6, default fits), `setter_abbreviations`.

## 4. Objections

`my_objections` (« Objections courantes » / "Common objections"): one objection
per line with the user's real answer. The AI uses it to keep the conversation
when a prospect objects instead of handing it over. Empty = MimikFlow's default
answers apply. The best answers carry a fact ("we already work with two firms
that had an in-house team: they kept it and we fed it") rather than a
rebuttal.

## 5. Qualification questions

`setter_qualification_questions` (« Questions de qualification » /
"Qualification questions"): up to eight facts the AI must get before proposing
the goal, e.g. team size, timing, decision maker. Each can be `required`, and
can block the goal when the answer disqualifies. Use them when a meeting with
the wrong person costs the user real time. Few questions: each one is a message
before the meeting.

## 6. When the user takes over

`setter_custom_stop_condition` (« Tu reprends la main si » / "You take over
when"): extra situations where the AI hands the conversation to the user, e.g.
"the prospect asks for a quote above 20k".

- The AI asks the user by email when a fact is missing; without an answer
  within 24 hours it answers the prospect without that point.
- When the user writes to a prospect by hand and leaves the prospect's reply
  unanswered for 3 hours, the AI takes the conversation back, unless the
  campaign keeps the hand until the end (a choice made in the app).
- What waits for them is in `list_escalations`: `daily.md` section 3.

## 7. Calendar and goal

With a connected calendar the AI reads the user's real availability and books
the slot itself; `goal_link` can stay empty. Without one, `goal_type` `call`
needs a booking link. `get_campaign_profile` shows the `calendar` block: never
call booking broken when a calendar is connected.

## 8. A good instruction

One intent, about this offer, that a colleague would understand at once.

| Instead of | Write |
| --- | --- |
| "Be warm, use tu, no emoji, short sentences, never pushy, never say AI, always ask a question..." | nothing here: `tone`, `formality` and the built-in method already do it |
| "Ask their turnover, their team size, their tools and their goals before proposing a call" | "Before proposing the call, know whether they already have someone in charge of recruiting." |
| "Never talk about price" | "If they ask for the price, say it depends on the number of sites and that the call gives it in ten minutes." |
| the user's whole sales script | "The call is 20 minutes, by video, and they leave with a list of three things to fix, even if they do not buy." |

Say what to do rather than what to avoid: a ban leaves the AI to guess the
rest. When a new sentence replaces an old one, remove the old one.
