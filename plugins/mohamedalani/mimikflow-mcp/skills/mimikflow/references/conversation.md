# Reminders and the AI that answers

Two different writers, two different fields:
- **Reminders before a reply** (étape Relances / Follow-ups): written to
  people who have not answered yet.
- **The AI that answers** (étape Conversation, the "setter"): writes once the
  prospect replied, up to the goal, books the meeting in a connected
  calendar, and hands over to the user when a case is outside what it can
  do alone.

## Contents

1. Voice: tone, tu/vous, approach
2. Reminders
3. The AI that answers
4. Objections
5. Qualification questions
6. When the user takes over
7. Calendar and goal

## 1. Voice: tone, tu/vous, approach

All three are menus, written with `update_pipeline_settings`, read by every
message:

- `tone`: `automatique` picks a tone for each prospect from their profile and
  is the advised default. A fixed tone (`professionnel`, `chaleureux`,
  `direct`, `pair_a_pair`, `expert`, `haut_de_gamme`, `corporate`,
  `décontracté`) when the user's brand needs one voice everywhere.
- `formality`: `tu` or `vous`, see `first-message.md`.
- `setter_meeting_path` (« Approche commerciale »): `direct` proposes the
  call as soon as the prospect shows a problem, an interest or asks about the
  offer; `relation` builds the exchange first and proposes later; `show`
  proposes to show something (a demo, a case) before the call. `direct` fits
  most offers; `show` fits software and visual results; `relation` fits
  high-trust services sold to people who dislike being pushed.

The AI already follows the prospect's own energy lightly (a short prospect
gets short answers). Do not write rules like "if they use a smiley, use one".

## 2. Reminders

- Rhythm: `timing_max_follow_ups` (how many) and `follow_up_pace`
  (`dynamic`, `standard`, `relaxed`). Six reminders is the default and the
  right range; beyond six they book almost nothing, and fewer than four
  leaves meetings on the table.
- By default the AI alternates short questions and reminders that bring
  value, drawn from `social_proof_stories`. So the first lever on dry
  reminders is real proofs with figures, not instructions.
- `follow_up_instructions` (« Consignes pour l'IA » of the Relances step): a
  few sentences of intent, e.g. "bring up the case of the logistics client
  in one reminder", "mention the webinar of the 14th".
- News to announce once to silent prospects: `set_latest_update`.
- Written word for word by the user: `follow_up_mode` `templates`,
  `follow_up_templates` `{"1": "...", "2": "..."}` with `{first_name}`,
  `follow_up_template_waits` = the day of each counted from the first
  message, increasing (`{"1": 3, "2": 7, "3": 14}`, never the gaps), and
  `follow_up_templates_exact` `on` to send them exactly as written.
- Never "did you see my message?", never five questions in a row: the
  default sequence already avoids both.

## 3. The AI that answers

`custom_setter_instructions` (Conversation > « Instructions personnalisées »):
two to five sentences of intent about this offer, e.g. "if they mention a
tender, propose to send the reference file before the call", "the call is 20
minutes, by video". Not a script, not a list of bans, not the tone.

The AI already: answers a direct question before anything else, treats an
objection in its own message before proposing again, proposes two precise
slots when a calendar is connected, never invents a contact detail, a price
or a result, stops on a no, and hands over when the request is outside its
scope (a partnership, a physical meeting, a custom quote, a phone call asked
by the prospect).

Length: `setter_max_phrases` (1-6, default fits), `setter_abbreviations`.

## 4. Objections

`my_objections` (Voix > « Objections courantes »): one objection per line with
the user's real answer. The AI uses it to keep the conversation when a
prospect objects instead of handing it over. Empty = MimikFlow's default
answers apply. The best answers carry a fact ("we already work with two firms
that had an in-house team: they kept it and we fed it") rather than a
rebuttal.

## 5. Qualification questions

`setter_qualification_questions`: up to eight facts the AI must get before
proposing the goal, e.g. team size, timing, decision maker. Each can be
`required` and can `block` the goal when the answer disqualifies. Use them
when a meeting with the wrong person costs the user real time. Few questions:
each one is a message before the meeting.

## 6. When the user takes over

`setter_custom_stop_condition` (« Tu reprends la main si »): extra
situations where the AI hands the conversation to the user, e.g. "the
prospect asks for a quote above 20k". The AI asks the user by email when a
fact is missing and takes the conversation back after a few hours if the user
does not answer the prospect. Escalations wait in `list_escalations`.

## 7. Calendar and goal

With a connected calendar the AI reads the user's real availability and books
the slot itself; `goal_link` can stay empty. Without one, `goal_type` `call`
needs a booking link. `get_campaign_profile` shows the `calendar` block: never
call booking broken when a calendar is connected.
