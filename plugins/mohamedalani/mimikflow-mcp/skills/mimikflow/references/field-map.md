# Field map: where each wish goes

Each MimikFlow field is read by specific writers. A wish in the wrong field
is read by the wrong writer, fights another setting, or is read by nobody.

1. Read what is there: `get_campaign_profile` and `get_pipeline_settings`.
2. Find the wish in the left column. Several wishes in one sentence go in
   several fields.
3. An exact order is a yes for what it names: a menu ("use tu"), a field to
   empty ("stop offering the audit"), a text they dictated. Write it, then say
   what changed. Anything YOU worded or added (a rewritten text, a second
   field) is shown first, before and after, with where it lives in their app.
4. Write those fields only. A value replaces the stored one: to change a
   sentence of a text, write the whole new text. Look for the same wish in the
   other fields too: an audit removed from the offer is often still asked for
   in the instructions, "always use tu" still written next to the menu. Taking
   out such a leftover is part of the order: do it and say so. Rewording the
   rest of that text is not: show it first.

## Contents

1. The rule of placement
2. Who the user is and what they sell
3. Who to contact
4. The voice of every message
5. One step only
6. Around the meeting, and email
7. Classic misplacements
8. Fields nobody should fill without a reason

## 1. The rule of placement

- Valid for **every** message on every channel -> campaign profile (identity,
  offer, voice).
- Valid for **one step** (first message, reminders, the replies) -> that
  step's field.
- Valid for **one named prospect** -> `add_prospects_to_campaign` with
  `filter_mode: "all"` and the brief in `cold_dm_instructions`. Never a
  campaign-wide field.
- A **choice in a menu** (tu/vous, tone, approach, pace) is written as that
  choice, never as a sentence in a text field. The text field cannot win
  against the menu, and the two fight.
- Both write tools take the fields inside `updates`, several at once:
  `update_pipeline_settings {"updates": {"formality": "tu", "tone": "automatique"}}`,
  `update_campaign_profile {"updates": {"my_objections": "..."}}`. The target
  has its own tool: `update_targeting {"my_target": "..."}`. Emptying a field
  is writing `""`.

## 2. Who the user is and what they sell

Tool: `update_campaign_profile` unless stated otherwise. App: Campagnes >
Pilotage / Campaigns > Control, then « Profil de campagne » / "Campaign
profile" (sections Identité, Offre et cible, Voix, Objectif) or « Affinage » /
"Fine-tuning".

| Wish | Field | App label FR / EN | Read by |
| --- | --- | --- | --- |
| Their position, career, why they do this, their method, their story | `who_am_i` | Identité > « Ta position et ton parcours » / Identity > "Your position and background" | every message, the search, the posts |
| What they sell, for whom, the result, how it works, the price | `my_product` | Offre et cible > « Ton produit / offre » / Offer and target > "Your product / offer" | every message, the prospect screening |
| Their real results: clients, figures, before/after | `social_proof_stories` | Affinage > « Succès, preuves sociales » / Fine-tuning > "Wins, social proof" | reminders that bring value, the AI that answers, posts |
| How they answer the usual objections | `my_objections` | Affinage > « Objections courantes » / Fine-tuning > "Common objections" | the AI that answers |
| The name signed on messages | `sender_name` | Identité > « Nom de l'expéditeur » / Identity > "Sender name" | every message |
| What a won prospect does: a call, a link | `goal_type` (`call` or `link`), `goal_link`, `goal_label` | Objectif / Goal | the AI that answers |
| A piece of news to announce (launch, case, event) | `set_latest_update` tool | « Annonce du moment » / "Latest announcement" | one reminder per prospect, for 30 days |

**"Tell them I ran HR for twelve years"** is a fact about the user:
`who_am_i`, once. Every writer has it and brings it up where it helps. Copy it
into `custom_cold_dm_instructions` only when they want it in EVERY first
message.

Details and the interview that fills them: `identity.md`.

## 3. Who to contact

| Wish | Field | Tool | App label |
| --- | --- | --- | --- |
| The buyers: role, kind of company, sector, size | `my_target` | `update_targeting` | Offre et cible > « Ma cible » / Offer and target > "My target" |
| A kind of person or company never to contact (user asked) | `my_anti_target` | `update_targeting` | Affinage > Exclusions > « Profils à ne jamais contacter » / "People never to contact" |
| Named companies, names or profiles never to contact (user asked) | `campaign_blocklist_companies`, `campaign_blocklist_names`, `campaign_blocklist_urls` | `update_pipeline_settings` | Affinage > Exclusions > « Ne jamais contacter (cette campagne) » / "Never contact (this campaign)" |
| Countries | `target_countries`, `target_country_mode` | `update_pipeline_settings` | Affinage > Audience > « Pays prospectés » / "Prospected countries" |
| Cities or regions, for a truly local business | `target_regions` | `update_pipeline_settings` | Affinage > Audience > « Régions, provinces ou villes » / "Regions, states or cities" |
| The language of the messages, when it is not the market's | `outreach_language` | `update_pipeline_settings` | Affinage > Audience > « Langue des messages » / "Message language" |
| A word in a profile that disqualifies at once (user asked) | `lead_filter_excluded_keywords` | `update_pipeline_settings` | Recherche de prospects > « Mots-clés à exclure » / "Keywords to exclude" |

The target says who the buyer **is**. Never the offer, never a need, never a
budget: `targeting.md`.

## 4. The voice of every message

Tool: `update_pipeline_settings` for menus, `update_campaign_profile` for
texts. App: Profil de campagne > Voix / Campaign profile > Voice, unless said
otherwise.

| Wish | Field | Values | App label |
| --- | --- | --- | --- |
| Tu or vous | `formality` | `tu`, `vous` | « Tutoiement ou vouvoiement » / "Formality" |
| Overall tone | `tone` | `automatique` (advised), `corporate`, `professionnel`, `chaleureux`, `décontracté`, `direct`, `pair_a_pair`, `expert`, `haut_de_gamme` | « Ton global » / "Global tone" |
| How the AI brings people to the meeting | `setter_meeting_path` | `direct`, `relation`, `show` | Setter step > « Approche commerciale » / "Sales approach" |
| How to speak to this target: level of language, jargon to use, what they care about | `communication_style` | free text, short | « Comment parler à ma cible » / "How to talk to my target" |
| Words always used or never written (legal terms, brand names, banned words) | `vocabulary_rules` | one rule per line | « Mots à employer ou à éviter » / "Words to use or avoid" |
| Their own way of writing | `style_examples` | a few real messages they typed | Affinage > « Exemples de ton style d'écriture » / "Samples of your writing style" |
| Length of the AI's answers, abbreviations | `setter_max_phrases`, `setter_abbreviations` | 1-6, `oui` / `non` | Setter step |

`communication_style` never decides tu or vous: `formality` does. A style
example written in tu does not change a campaign set to vous either. A
conversation already open keeps the register it started in, so a new
`formality` reaches the people not written to yet: say so. The other changes
reach every message written from now on, never the ones already sent.

**"Write like me", "écris comme moi"**: offer `start_voice_import` instead of
guessing the voice. Once the user agrees (it reads their recent LinkedIn
conversations, nothing is written), MimikFlow proposes `communication_style`,
`style_examples`, `vocabulary_rules`, `tone`, `formality`, their own first
message as `cold_dm_custom_template` and `follow_up_instructions`, each with
the messages it comes from. Show each section with `get_voice_import`, then
`apply_voice_import` only the ones the user keeps. For the first message,
MimikFlow's optimized first messages stay the advised choice (an empty
`first_message` keeps them); their own opening only when they pick it. App:
Voix > « Reprendre ma façon d'écrire » / "Learn how I write".

## 5. One step only

App: Campagnes > LinkedIn / Campaigns > LinkedIn, one box per step: « Inviter à
se connecter » / "Invite to connect", « Cold DM » (the first message),
« Relances » / "Follow-ups", « Setter » (the AI that answers).

| Wish | Field | Tool | App label |
| --- | --- | --- | --- |
| A short note written by the AI in each invitation (recruiters do it; paid LinkedIn accounts only, off by default) | `invitation_note_enabled` `on` / `off` | `update_pipeline_settings` | Inviter à se connecter > « Un mot dans l'invitation » / Invite to connect > "A note in the invitation" |
| What the **first message** should do or avoid | `custom_cold_dm_instructions` | `update_campaign_profile` | Cold DM > « Consignes pour l'IA » / "Instructions for the AI" |
| The user's own first message, imitated | `cold_dm_custom_template` | `update_pipeline_settings` | Cold DM > « Ton message-exemple » / "Your example message" |
| Length, emoji, call to action of the first message | `cold_dm_length`, `cold_dm_emoji`, `cold_dm_cta_mode` | `update_pipeline_settings` | Cold DM step |
| Something free offered in every first message (guide, audit) | `cold_dm_free_offer`, `cold_dm_free_offer_url` or `cold_dm_free_offer_mode` `ai_document` | `update_pipeline_settings` | Cold DM > « Ce que tu offres gratuitement » / "What you give away for free" |
| What the **reminders before a reply** should say | `follow_up_instructions` | `update_pipeline_settings` | Relances > « Consignes pour l'IA » / Follow-ups > "Instructions for the AI" |
| Reminders written word for word | `follow_up_mode` `templates`, `follow_up_templates`, `follow_up_template_waits`, `follow_up_templates_exact` | `update_pipeline_settings` | Relances > « Envoyer mes textes tels quels » / Follow-ups > "Send my texts as written" |
| How many reminders, at what rhythm | `timing_max_follow_ups`, `follow_up_pace` | `update_pipeline_settings` | Voix > « Rythme des relances » / Voice > "Follow-up pace" |
| How many reminders once someone answered, then went quiet | `timing_max_follow_ups_after_reply` | `update_pipeline_settings` | Relances > « Relances après une réponse » / Follow-ups > "Follow-ups after a reply" |
| How the **AI that answers** should behave | `custom_setter_instructions` | `update_campaign_profile` | Setter > « Instructions personnalisées » / "Custom instructions" |
| Facts to get before proposing the meeting (size, budget, timing) | `setter_qualification_questions` | `update_pipeline_settings` | Setter > « Questions de qualification » / "Qualification questions" |
| When the user takes the conversation back | `setter_custom_stop_condition` | `update_campaign_profile` | Setter > « Tu reprends la main si » / "You take over when" |
| Sending days and hours | `days_*`, `hours_start_*`, `hours_end_*` of `cold_dm_sender` and `follow_up`, the same values for both: the app shows one window | `update_pipeline_settings` | Affinage > Envoi > « Horaires des messages » / Fine-tuning > Sending > "Message hours" |
| Other hours for the AI that answers | `setter_schedule_custom` `on`, then `days_setter`, `hours_start_setter`, `hours_end_setter` | `update_pipeline_settings` | Setter > « Horaires dédiés aux réponses » / "Dedicated reply hours" |

Invitations leave every day from 8 am to 11 pm: their hours are not a setting.

The AI also keeps what the user answered to its questions in « Ce que tu as
appris à ton IA » / "What you taught your AI": facts learned in real
conversations. It is filled by the app, not by you.

## 6. Around the meeting, and email

The messages around the meeting are written with `update_pipeline_settings`,
email with its own tool, `update_email_settings`. The tables are in
`channels.md`:

| Wish | Where |
| --- | --- |
| Reminders, no-shows, cancellations, a message around the call with a video or a case | `meeting_*` and `setter_post_booking`, `channels.md` section 4 |
| The first email, its follow-ups, the AI that answers by email, the signature, the sending hours | `update_email_settings`, `channels.md` section 3 |

A wish that holds on every channel (the offer, the tone, tu or vous) is never
repeated per channel: sections 2 and 4 already reach all of them.

## 7. Classic misplacements

| Seen | Why it fails | Fix |
| --- | --- | --- |
| "Tutoie toujours" in any instructions field | fights `formality`, mixes tu and vous in one thread | `formality` = `tu`, delete the sentence |
| Tone rules in `custom_cold_dm_instructions` | only the first message reads them | `tone` + `communication_style` |
| The offer pitch in `my_target` | the search looks for people matching the offer | offer in `my_product`, buyers in `my_target` |
| A long sales script pasted in `custom_setter_instructions` | the AI recites it and stops listening | `setter_meeting_path` + two or three precise sentences |
| A list of 15 forbidden things | each ban pushes the AI to the next-door phrasing; unforeseen cases slip through | say what to do instead, once |
| "Never offer a free audit" while `cold_dm_free_offer` says "audit" | the offer field closes every first message and wins | empty `cold_dm_free_offer` |
| Results invented by the assistant in `social_proof_stories` | the AI quotes them to prospects | only results the user gave |
| Reminder wishes in `custom_setter_instructions` | reminders before a reply do not read it | `follow_up_instructions` |
| An exclusion added "to be safe" | every prospect is compared to it; one wrong line drops real buyers silently | sharpen `my_target` instead |

## 8. Fields nobody should fill without a reason

`custom_cold_dm_instructions`, `follow_up_instructions`,
`custom_setter_instructions`, `setter_custom_stop_condition`, `style_examples`,
the never-contact list and book. Empty means MimikFlow's own method applies,
chosen on the meetings it books. Fill one only for a precise wish of the user
or a pattern seen in their real conversations, and keep it to a few
sentences.
