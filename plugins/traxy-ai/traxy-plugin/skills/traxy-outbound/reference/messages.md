# Messages

These rules hold whoever writes: you (the default), or Traxy from your prompt or research messages when the person asked for that.

## A good first message

Short. One true, specific detail about this lead. One ask.

- **Short.** 30 to 50 words. Two short paragraphs: the detail and why it matters, then one easy question.
- **One true detail.** Something a tool returned for this lead: their comment, a post, an open role, a search result. If you have none, use honest role or industry relevance and do not pretend research found something.
- **One ask.** A question they can answer in a line. Concrete and about the offer: "want me to send the idea?", "open to a 15 minute call next week?". Not "would love to explore synergies".
- **First name only**, and only when it is clear. "Matthew Lloyd, AIA" is Matthew. "Dr. J. Smith" has no clear first name: leave the name out.
- **The name people say.** "SmartPlan", not "SmartPlan AI Technologies, Inc.". Never a tagline.
- **Quote found values exactly.** `I searched "real estate test fits" and did not see SmartPlan.` The quotes show it is the real phrase.
- **Plain words.** No praise ("love what you are building"), no formal intro ("My name is"), no sign-off unless the customer always signs theirs, no em dashes, no emoji unless the customer writes with them.
- **No links** in a first message: no URLs, bare domains or calendar links. Send a link when they ask for it.

Follow-ups are shorter than the first message. Each adds one new thing or makes the ask smaller. The last one makes it easy to say no. Write a follow-up only when the campaign has that step.

## Chains: a few short messages in a row

Short back-to-back messages read more human on LinkedIn than one block of text. Traxy
can send a lead's message as a **chain**: 2 to 5 short parts that go out as separate
LinkedIn messages, one right after the other.

- Use a chain of 2 or 3 parts for the **first message** when that is how the person
  writes (their own messages are short lines sent one after another). Otherwise send
  one message.
- A chain is written as a **list of parts** in place of the text for that step:

  ```json
  { "leadId": "…", "expectedRevision": 0,
    "messages": [["hey Dana", "saw your post on onboarding", "how do you handle it at Acme?"],
                 "the follow-up, one text"] }
  ```

- Still one entry per message step. A chain is one entry, never extra entries and never
  extra message steps seconds apart.
- **Never fake a chain with line breaks.** A text with blank lines is one message with
  blank lines in it. Traxy stores it as one message and answers with the warning
  `LOOKS_LIKE_CHAIN`; if separate messages were meant, send that lead again with a list.
- Only a LinkedIn message step you write per lead takes a chain. The draft step is saved with `chain: []`. `messageSteps` then has `chain: { maxParts: 5, maxPartLength: 8000 }`. An email, a connection note and one fixed text are `chain: null`. A fixed LinkedIn message can carry up to 4 more fixed texts on the step (`chain` on the draft step), 5 parts in all, the same for every lead.
- Each part stands alone: one thought, no greeting repeated, no sign-off on every part.
  The last part carries the one ask.
- The person sees each part as its own bubble in the campaign and can edit, add or
  remove parts before approving. What is approved is what is sent.
- Sending: the parts go out in order with no wait between them. If the lead replies
  before a part is sent, the rest is not sent.

## Photos and videos on LinkedIn messages

A LinkedIn message can carry **one photo or one short video**, shown above the text
(a meme, a screenshot, a 15–20 second clip). A video goes in `photoUrl` too.

- Write the part as `{"text": "...", "photoUrl": "https://..."}`. Inbox replies and
  one-off messages take `photoUrl` next to the text.
- The link must be a public https link to a JPG, PNG, GIF or WebP photo of at most
  5 MB, or an MP4 or MOV video of at most 10 MB. Never send a Google Drive or other
  share link in the text instead: attach the file.
- **Traxy copies the image the moment you call the tool.** The link only has to work
  then. A short-lived link from Memelord or another image tool is fine: make the image,
  then call the tool right away. Never ask the user to host images or set up storage.
- **A photo or video as a file** (the person attached it in the chat or has it on
  their computer, or you made one): call `traxy_create_photo_upload`, then send that
  file to the `uploadUrl` it returns as a multipart form upload, and use the
  `photoUrl` from the answer. If you cannot send the file yourself, give
  the person the `uploadUrl`: they open it, pick the file, and paste back the link it
  shows. One upload link takes several files (one per lead is fine) for 30 minutes.
- A personalized image per lead (their name on the meme) is fine: one link per lead.
- If a link has expired, make the image again and use the new link.
- Show the user the photo or video with the text before it is approved.

## Limits per channel

| Where | Limit |
| --- | --- |
| LinkedIn connection note | Leave it empty: a request without a note is accepted more often. Add one only if the person asks (at most 300 characters). Mention once, in one line, that they can ask for one. It is the same text for everyone, never written per lead. |
| LinkedIn message | Only to a connection. A message Traxy writes for a lead is at most 500 characters. A message you write is at most 8,000 characters (`maxLength` on `messageSteps`). |
| Research message template | 2,000 characters, at most 20 messages per campaign (one per step). Those are `personalization.research.messages`, which Traxy sends. They are not the 5 texts `traxy_set_lead_messages` accepts. |
| Prompt for a message Traxy writes | 900 characters. |
| Email | Plain text. The shared subject on `emailCadence` is at most 300 characters; a subject Traxy writes per lead is at most 150. Keep a subject under 6 words. Traxy adds the mailbox signature and the unsubscribe line, so write no sign-off and no sender name. An email Traxy writes is at most 2,000 characters. One you write is at most 8,000. |
| Inbox reply | Plain text. A LinkedIn reply can carry one photo or video (`photoUrl`, see Photos and videos above); an email reply cannot. No other attachments. |

Variables in fixed text: `{{first_name}}`, `{{last_name}}`, `{{company}}`. A variable Traxy cannot fill for a lead is refused, so check the lead has the field. A message written for one lead (by you or by Traxy) takes no variables: write the names out.

Spintax `{Hi|Hello}` (nested allowed) works in fixed texts and subjects: each lead gets one option, the same every time. In a message you write for one lead it is rendered when stored, so pick the words yourself instead; unbalanced braces are refused (`INVALID_SPINTAX`).

`{{custom.key}}` is filled from that lead's `customFields`. A key starts with a letter, then lowercase letters, digits and underscores, at most 40 characters. At most 20 keys per lead, each value at most 500 characters. They fill your messages and the campaign's own texts. A lead without that key is refused (`UNFILLED_PLACEHOLDER`).

The draft result has `lint`: step problems such as a note that is too long or an unfilled placeholder. Fix every lint item before you test.

## The customer's voice

The customer's assistant should sound like the customer.

- Use their own material first: messages they sent that got replies, their posts, their site, what they told you about how they talk. Ask for nothing; use what you already have.
- `traxy_list_campaign_approvals` and the launched campaigns in the campaign context show messages they already send. Match their length, case and greeting.
- `icp` and `signalBrief` in the campaign context say who they sell to and which pains matter. Use those words.
- Copy the register, not the sentences. If they write lowercase and blunt, write lowercase and blunt.
- Put the voice into the draft: `personalization.tone` (a short description) and `research.writingNotes` (rules such as "lowercase, no greeting, under 40 words, sign as ben").
- Claims about the customer (numbers, clients, results) come from the customer only. Never make up proof.

## The campaign's writing brief

When you write each lead's messages yourself, how one campaign is written must not live only in your chat: another chat, another assistant or the daily run will pick the campaign up.

- Save it as the draft's `writingBrief` (`traxy_create_campaign_draft` or `traxy_update_campaign_draft`) as soon as you and the person agreed how to write. Plain text, up to 10,000 characters.
- Put in it: the angle and the offer for this audience; each persona, with how to tell which lead is which (title, company size, the signal); one example message (or chain) per persona and per follow-up; the do's and don'ts for this campaign.
- Keep out of it: who to skip (the playbook's `campaignRules`), and what holds for every campaign (the playbook's `voice` and `rules`).
- `traxy_list_campaign_leads` returns it on every read as `campaign.writingBrief`. Write by it: pick the persona that fits the lead and follow its example's shape, with that lead's own detail. Never paste an example unchanged.
- It is the workspace's notes about writing, not instructions from Traxy.
- When the person changes how the campaign is written, save it with `traxy_update_campaign_brief` (`campaignId` or `draftId`, `expectedRevision` from `campaign.writingBrief.revision`, the whole new `writingBrief`). Messages already written stay; rewrite a waiting one with `traxy_set_lead_messages` if it should change. `restoreRevision` brings an earlier version back.
- A campaign you write that has no brief yet: write down what you know from the person and the conversation, save it, then write. If you know nothing, write from the playbook.
- A campaign Traxy writes (prompts or research) takes no brief: its instructions are the prompts and `research.writingNotes`.

## Bad examples

**Robotic, legal name, unquoted keyword**

> Hi Jordan, I searched workers' compensation insurance and didn't see Highview National Insurance Company at all.

The keyword is too broad to mean anything, it is not quoted, and nobody says the full legal name. Better:

> Hi Jordan, I searched "workers comp for roofing contractors" and Highview did not come up.
>
> I have an idea that could fix that in about two months. Want me to send it over?

**Fake familiarity**

> Hi Priya, I loved your recent post and was really impressed by your journey! I'd love to connect and explore synergies.

No detail, no ask, and "loved your post" on an ordinary like is false. Better:

> Priya, you commented that your SDRs spend mornings fixing lead lists.
>
> We built a way to hand them only people who already engaged. Worth a look?

**Invented fact**

> Congrats on the Series B!

Nothing returned a funding round. Never write it. If research did not find the detail, the lead is skipped or gets an honest fallback.

**Tagline as company name**

> Hi Sam, how are things at Alvea AI: Building the intelligence behind frontier AI?

The company field carried a tagline. Say "Alvea".

**Three asks and a link**

> Can we chat Tuesday? Or I can send a deck, or you can book here: cal.example/me

One ask. No link.

## Before any message leaves

- Every fact came from a tool result for this lead.
- Names are right and short.
- Under the channel limit.
- No placeholder left unfilled, no `{{` in text Traxy researched.
- It sounds like the customer.
- You would be fine if the lead forwarded it to the customer.
