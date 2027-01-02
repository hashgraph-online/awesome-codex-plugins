# Email, around the meeting, the CRM

LinkedIn is the first channel. Email works with the campaign's own target,
offer, voice and goal: nothing to copy over. This topic says what each one is
for, what must be there before it works, and which field holds each wish.

## Contents

1. Which channel for what
2. Email: before anything leaves
3. Email: each wish and its field
4. Messages around a booked meeting
5. The CRM

## 1. Which channel for what

| The need | Channel |
| --- | --- |
| Prospects who stay silent on LinkedIn, buyers who live in their inbox | email, on the same prospects |
| People who are not on LinkedIn at all (a trade, local businesses) | email, which finds its own prospects |
| Fewer people missing their call | messages around the meeting |
| Customers already in a CRM who must not be contacted | the CRM, in the app |

Email and LinkedIn run together: the first reply on one stops the other, and
an email never leaves within a day of a LinkedIn message to the same person.

## 2. Email: before anything leaves

`email.open` in `get_account_overview` decides. False: the channel is not
available on this account, so never mention it. True: read the `email` block.
`steps` says which steps are on, `sending` why nothing leaves once the first
email is on. It is almost always one of these:

- no address connected, or an address paused: in the app, Campagnes > Email /
  Campaigns > Email;
- the company's name missing: `email_sender_company`, required, since every
  email says who writes;
- no credits left (`credits_left`): 1 credit per prospect, when their first
  email leaves. What to propose is in `offers.md` moment C;
- a step off: `toggle_pipeline` with `email_prospector` (la recherche de
  prospects par mail), `email_sender` (le premier mail), `email_follow_up`
  (les relances par mail) or `email_setter` (l'IA qui répond par mail).

Emails go to France and the United States only. For the United States,
`email_sender_address` (the company's postal address) is required by law.

In French the channel is « le mail », a sending address is « une adresse ».

## 3. Email: each wish and its field

Tool: `update_email_settings`, after `get_email_settings`. App: Campagnes >
Email. A change applies to the prospects whose first email has not left yet:
say so.

Emailing the ones silent on LinkedIn needs `email_sender` on, with
`email_follow_up` and `email_setter` for what comes next. `email_prospector`
also looks for new people, 1 credit each: switch it on only if the user wants
them.

| Wish | Field | App label FR / EN |
| --- | --- | --- |
| What the first email says or avoids | `custom_email_instructions` | « Consignes pour le premier mail » / "Instructions for the first email" |
| What the follow-ups say or avoid | `custom_email_follow_up_instructions` | « Consignes pour les relances IA » / "Instructions for AI follow-ups" |
| How the AI answers by email | `custom_email_setter_instructions` (empty: the LinkedIn instructions apply) | « Consignes pour l'IA » / "Instructions for the AI" |
| Something free proposed in the first email | `email_free_offer`, with `email_free_offer_url` or `email_free_offer_mode` `ai_document` and `email_offer_document_prompt` | « Ce que tu offres gratuitement » / "What you give away for free" |
| How many follow-ups | `email_followups_count`, 0 to 3 | « Nombre de relances » / "Number of follow-ups" |
| Days between them | `email_step2_wait_days`, `email_step3_wait_days`, `email_step4_wait_days` | « Relances » / "Follow-ups" |
| Links the follow-ups may carry | `email_links`, one per line: `https://... \| what it shows` | « Liens des relances » / "Follow-up links" |
| Sending days and hours | `days_email_sender`, `hours_start_email_sender`, `hours_end_email_sender` | « Envois » / "Sending" |
| New emails per day | `email_daily_first_emails` (empty: what the addresses can send) | « Nouveaux mails » / "New emails" |
| The company that writes | `email_sender_company` | « Société qui écrit » / "Company that writes" |
| Its postal address | `email_sender_address` | « Adresse postale de ta société » / "Your company's postal address" |
| Their own signature, no link | `email_signature` | « Signature » / "Signature" |
| A copy of every reply | `email_reply_copy_to`, only an address the user gave | « Copie des réponses » / "Copy of replies" |
| Where to look for people | `email_sourcing_mode`: `auto`, `people`, `places` (local businesses), `web`, `sources` | « Où chercher les contacts » / "Where to find contacts" |
| The directories, associations or events where their buyers are | `email_sourcing_ideas` | « Tes idées pour trouver ta cible » / "Your ideas to find your target" |
| People who just posted on the subject | `email_signal_sourcing`, on by default | « Écrire aux personnes qui viennent de publier sur ton sujet » / "Write to the people who just posted on your subject" |
| Email the ones silent on LinkedIn | `email_relay_from_linkedin`, on by default, after `email_relay_rest_days` | « Écrire aussi par mail aux prospects LinkedIn qui n'ont pas répondu » / "Also email the LinkedIn prospects who have not answered" |
| Invite on LinkedIn the ones silent by email | `email_relay_to_linkedin` | « Continuer sur LinkedIn les prospects contactés par mail restés sans réponse » / "Continue on LinkedIn the email prospects who never answered" |
| Email every hot or warm prospect by itself | `email_from_hot_signals`, off by default, 1 credit each | « Contacter par mail automatiquement » / "Email them automatically" |

`email_from_hot_signals_audience` narrows that last one to some signals or
tags, only when the user names them.

Instructions follow the same craft as LinkedIn: a few sentences of intent,
never a script, never the tone nor tu/vous (`field-map.md` section 4).

## 4. Messages around a booked meeting

A message before the call and another way in after a missed one bring back
meetings that were lost for nothing. Tool: `update_pipeline_settings`. App:
Campagnes > LinkedIn, « Autour du rendez-vous » / "Around the meeting".

They leave only for a meeting MimikFlow sees in a connected calendar
(`get_campaign_profile` > `calendar`), in the LinkedIn conversation. With a
booking link alone none leaves: offer to connect the calendar first.

| Wish | Field | App label FR / EN |
| --- | --- | --- |
| A reminder on the day | `meeting_reminder`, on by default | « Rappel avec le lien de l'appel » / "Reminder with the call link" |
| Someone who did not come | `meeting_noshow_recovery`, on by default | « Proposer un autre créneau » / "Offer another slot" |
| Someone who cancelled | `meeting_cancel_recovery`, on by default | « Reprendre contact sans reproche » / "Reach out again, no blame" |
| Questions after the booking | `setter_post_booking`, on by default | « L'IA répond aux questions après la réservation » / "The AI answers questions after the booking" |
| A message of their own, with a video or a case | `meeting_touches` | « Ajouter un message » / "Add a message" |

Each of their own messages has an `offset_hours` (below zero before the call,
above zero after it) and `instructions`, the user's own sentence on what it
must achieve ("make them want to come: remind them we will look at their own
numbers"); the AI writes it at that time from the real conversation.

- `meeting_touches` REPLACES the whole list: read `get_pipeline_settings`
  first, change what is asked, send everything back. A `nurture_pre_meeting`
  or `nurture_post_meeting` that reads `on` goes into the list too, or it
  stops. Eight messages at most, within 14 days of the meeting.
- `list_media` gives the videos and documents to attach, by `media_id`. Files
  are added in the app.

These messages leave to real people with a meeting booked: show the plan, get
the yes.

## 5. The CRM

HubSpot, Pipedrive or Folk, connected and set in the app: Paramètres > CRM /
Settings > CRM. `get_crm_activity` only reads what happened, in words: a
prospect sent, one that failed, customers excluded, a deal won or lost that
stopped the prospecting, an access to reconnect (`auth_lost`).

- "Never contact my customers" when the CRM holds them: the Exclure / Exclude
  switch there, which stays up to date by itself. Never a list typed here.
- "Send my prospects to my CRM": the Envoyer / Send switch there.
- For a one-off file, `export_leads` (`prospecting.md` section 12).
