# Field map: where each wish goes

Each MimikFlow field is read by specific writers. A wish in the wrong field
is read by the wrong writer, fights another setting, or is read by nobody.
Find the wish in the left column, write it in that field only, and say to the
user where it lives in their app.

## Contents

1. The rule of placement
2. Who the user is and what they sell
3. Who to contact
4. The voice of every message
5. One step only
6. Around the meeting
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

Tool: `update_campaign_profile` unless stated otherwise. App: Campagne >
profil de campagne (Campaign > campaign profile).

| Wish | Field | App label FR / EN | Read by |
| --- | --- | --- | --- |
| Their position, career, why they do this, their method, their story | `who_am_i` | Identité > « Ta position et ton parcours » / Identity > "Your position and background" | every message, the search, the posts |
| What they sell, for whom, the result, how it works, the price | `my_product` | Offre et cible > « Ton produit / offre » / Offer and target > "Your product / offer" | every message, the prospect screening |
| Their real results: clients, figures, before/after | `social_proof_stories` | Paramètres avancés > « Succès, preuves sociales » / "Wins, social proof" | reminders that bring value, the AI that answers, posts |
| How they answer the usual objections | `my_objections` | Voix > « Objections courantes » / Voice > "Common objections" | the AI that answers |
| The name signed on messages | `sender_name` | Identité > « Nom de l'expéditeur » / "Sender name" | every message |
| What a won prospect does: a call, a link | `goal_type` (`call` or `link`), `goal_link`, `goal_label` | Objectif / Goal | the AI that answers |
| A piece of news to announce (launch, case, event) | `set_latest_update` tool | « Dernière actualité » | reminders |

Details and the interview that fills them: `identity.md`.

## 3. Who to contact

| Wish | Field | Tool | App label |
| --- | --- | --- | --- |
| The buyers: role, kind of company, sector, size | `my_target` | `update_targeting` | Offre et cible > « Ma cible » / "My target" |
| A kind of person or company never to contact (user asked) | `my_anti_target` | `update_targeting` | « Profils à ne jamais contacter » / "People never to contact" |
| Named companies, names or profiles never to contact (user asked) | `campaign_blocklist_companies`, `campaign_blocklist_names`, `campaign_blocklist_urls` | `update_pipeline_settings` | « Ne jamais contacter (cette campagne) » |
| Countries | `target_countries`, `target_country_mode` | `update_pipeline_settings` | paramètres avancés, pays |
| Cities or regions, for a truly local business | `target_regions` | `update_pipeline_settings` | paramètres avancés, régions |
| A word in a profile that disqualifies at once (user asked) | `lead_filter_excluded_keywords` | `update_pipeline_settings` | Recherche de prospects > « Mots-clés à exclure » |

The target says who the buyer **is**. Never the offer, never a need, never a
budget: `targeting.md`.

## 4. The voice of every message

Tool: `update_pipeline_settings` for menus, `update_campaign_profile` for
texts. App: profil de campagne > Voix (Voice).

| Wish | Field | Values | App label |
| --- | --- | --- | --- |
| Tu or vous | `formality` | `tu`, `vous` | « Tutoiement ou vouvoiement » / "Formality" |
| Overall tone | `tone` | `automatique` (advised), `corporate`, `professionnel`, `chaleureux`, `décontracté`, `direct`, `pair_a_pair`, `expert`, `haut_de_gamme` | « Ton global » / "Global tone" |
| How the AI brings people to the meeting | `setter_meeting_path` | `direct`, `relation`, `show` | « Approche commerciale » / "Sales approach" |
| How to speak to this target: level of language, jargon to use, what they care about | `communication_style` | free text, short | « Comment parler à ma cible » / "How to talk to my target" |
| Words always used or never written (legal terms, brand names, banned words) | `vocabulary_rules` | one rule per line | « Mots à employer ou à éviter » / "Words to use or avoid" |
| Their own way of writing | `style_examples` | a few real messages they typed | « Exemples de ton style d'écriture » / "Samples of your writing style" |
| Length of the AI's answers, abbreviations | `setter_max_phrases`, `setter_abbreviations` | 1-6, yes/no | réglages de l'étape Conversation |

`communication_style` never decides tu or vous: `formality` does. A style
example written in tu does not change a campaign set to vous either.

## 5. One step only

| Wish | Field | Tool | App label |
| --- | --- | --- | --- |
| What the **first message** should do or avoid | `custom_cold_dm_instructions` | `update_campaign_profile` | étape Premier message > « Consignes pour l'IA » / First message > "Instructions for the AI" |
| The user's own first message, imitated | `cold_dm_custom_template` | `update_pipeline_settings` | Premier message > « Ton message-exemple » / "Your example message" |
| Length, emoji, call to action of the first message | `cold_dm_length`, `cold_dm_emoji`, `cold_dm_cta_mode` | `update_pipeline_settings` | Premier message |
| Something free offered in every first message (guide, audit) | `cold_dm_free_offer`, `cold_dm_free_offer_url` or `cold_dm_free_offer_mode` `ai_document` | `update_pipeline_settings` | Premier message > « Ce que tu offres gratuitement » |
| What the **reminders before a reply** should say | `follow_up_instructions` | `update_pipeline_settings` | étape Relances > « Consignes pour l'IA » / Follow-ups > "Instructions for the AI" |
| Reminders written word for word | `follow_up_mode` `templates`, `follow_up_templates`, `follow_up_template_waits`, `follow_up_templates_exact` | `update_pipeline_settings` | étape Relances, relances écrites par l'utilisateur |
| How many reminders, at what rhythm | `timing_max_follow_ups`, `follow_up_pace` | `update_pipeline_settings` | Voix > « Rythme des relances » / "Follow-up pace" |
| How the **AI that answers** should behave | `custom_setter_instructions` | `update_campaign_profile` | étape Conversation > « Instructions personnalisées » / "Custom instructions" |
| Facts to get before proposing the meeting (size, budget, timing) | `setter_qualification_questions` | `update_pipeline_settings` | Conversation > « Questions de qualification » / "Qualification questions" |
| When the user takes the conversation back | `setter_custom_stop_condition` | `update_campaign_profile` | Conversation > « Tu reprends la main si » / "You take over when" |
| Sending days and hours per step | `days_*`, `hours_start_*`, `hours_end_*` | `update_pipeline_settings` | horaires de chaque étape |

The AI also keeps what the user answered to its questions in « Ce que tu as
appris à ton IA » ("What you taught your AI"): facts learned in real
conversations. It is filled by the app, not by you.

## 6. Around the meeting

| Wish | Field | Tool |
| --- | --- | --- |
| Messages before or after a booked meeting, with a media | `meeting_touches` (or `nurture_pre_meeting` / `nurture_post_meeting` with their instructions) | `update_pipeline_settings` |
| Reminder, no-show and cancellation recovery | `meeting_reminder`, `meeting_noshow_recovery`, `meeting_cancel_recovery`, `meeting_recovery_instructions` | `update_pipeline_settings` |
| WhatsApp messages around the meeting | the meeting plan | `update_meeting_moments` |
| A media to show (demo, case study) | `media_id` from `list_media` | in a touch or a moment |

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
