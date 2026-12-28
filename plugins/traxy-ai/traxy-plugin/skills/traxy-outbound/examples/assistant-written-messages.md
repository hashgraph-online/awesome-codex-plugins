# Example: you write each lead's messages

This is the default way to run a campaign. Names, companies and ids are made up.

Steps 1 to 6 use `traxy_list_campaign_leads` and `traxy_set_lead_messages`. The last section is for a connection that does not list them.

## The request

> I have about 20 leads who commented on my hiring post. Write each of them a personal message from me. You know how I write.

The offer is known from earlier work with this customer (a recruiting service for early-stage startups). The goal is a reply. Ask nothing.

## 1. Context and audience

`traxy_get_campaign_context` shows a view "Hiring post commenters" with `leads: 23`, `canJoin: 21`, and one sender with LinkedIn connected.

Choices, made without asking: that view, the default LinkedIn sequence with one message, Sam as sender, approval mode, no connection note. Nobody asked for Traxy to write, so you write.

## 2. Draft

`traxy_create_campaign_draft`:

```json
{ "title": "Hiring post commenters - first sales hire", "savedViewIds": ["1111…"],
  "cadence": { "messageCount": 1 }, "senderNames": ["Sam Ortega"], "deliveryMode": "HUMAN",
  "personalization": { "goal": "Start a conversation about their first sales hire" } }
```

No prompts and no research, so the draft is saved with `personalization.writtenBy: "ASSISTANT"`: Traxy writes nothing and there is no test. The result says so in `advisories`, has nothing in `missing`, and its `next` says to show sample messages.

## 3. Show sample messages before launch

Nothing can be stored before launch. `traxy_list_campaign_leads` with `{ "draftId": "…" }` returns sample leads of the audience (state `ABOUT_TO_JOIN`). Read two or three of them (section 4), write their messages (section 5) and show them:

> Draft is ready: 21 of the 23 people who commented on your hiring post (2 are already in another campaign), from Sam's LinkedIn. Connection requests go without a note, which gets accepted more often. Say so if you want one.
>
> I will write each person's message myself. Here is what three of them would get:
>
> **Priya Nair, Ledgerly** (commented "We spent 4 months on our first sales hire and still got it wrong.")
> "priya, "4 months and still got it wrong" is the most honest thing in that thread. …"
>
> **(two more)**
>
> Review and launch here: https://app.traxy.ai/campaigns/drafts/…
> Open it, press Launch campaign, then press Launch campaign again in Saved. Launch the campaign now? Save draft only keeps it for later. Once it is live I write everyone's message and they wait for your approval.

Stop here and wait. Call `traxy_launch_campaign` only when the person says to launch (`reference/safety.md`).

## 4. Read each lead before writing

For each lead you need the role, the company and what they did.

- With `traxy_list_campaign_leads`: one paged call returns the leads with role, company, the signal, their comment and the post text.
- For more: `traxy_list_lead_signals` returns each lead with the post and `commentText`, their exact comment. `traxy_get_lead` adds the profile, `traxy_list_lead_engagements` what else they engaged with.

What comes back for one lead:

```json
{ "leadId": "9a1c…", "name": "Priya Nair", "title": "Co-founder", "company": "Ledgerly",
  "comment": "We spent 4 months on our first sales hire and still got it wrong." }
```

## 5. Write

One lead, one message, built on what that lead did. In the customer's voice (lowercase, blunt, signs as "sam"):

> priya, "4 months and still got it wrong" is the most honest thing in that thread.
>
> we place first sales hires for seed-stage teams, usually in under 5 weeks. want to hear how we screen?
>
> sam

Check it against `reference/messages.md`: the quote is her exact comment, the claim ("under 5 weeks") came from the customer, one ask, 41 words.

Do not reuse the opener. Twenty messages that all start with a quoted comment read like a template. Vary where the detail sits.

A lead with nothing to build on (a bare like, an empty profile): leave them out, and say so in the report. Do not invent a reason.

## 6. After launch: save every lead's messages

1. The campaign is live: the person pressed Launch, or you launched it on their yes. Leads join and wait for you.

2. `traxy_list_campaign_leads` with `{ "draftId": "…", "filter": "WAITING_FOR_MESSAGES" }`:

```json
{ "campaign": { "mode": "HUMAN", "writer": "ASSISTANT",
    "messageSteps": [{ "position": 1, "step": 2, "channel": "LINKEDIN", "kind": "MESSAGE", "maxLength": 8000, "subject": null }] },
  "leads": [
    { "leadId": "9a1c…", "name": "Priya Nair", "title": "Co-founder", "company": "Ledgerly",
      "state": "WAITING_FOR_MESSAGES", "approvalId": "0969…", "revision": 0, "messages": [],
      "comment": "We spent 4 months on our first sales hire and still got it wrong.",
      "sourcePost": { "text": "Hiring your first salesperson? Three mistakes we see…", "author": "Sam Ortega" } }
  ],
  "nextOffset": 10 }
```

`messageSteps` says how many texts each lead needs and how long each may be. Page with `nextOffset`.

`WAITING_FOR_MESSAGES` means the lead is in the campaign and has no messages yet. It is not an approval: `traxy_list_campaign_approvals` does not list it, and in Traxy the person sees "Waiting for your assistant's messages", not "Needs approval".

3. `traxy_set_lead_messages`, up to 25 leads per call:

```json
{ "draftId": "…",
  "leads": [
    { "leadId": "9a1c…", "expectedRevision": 0,
      "messages": ["priya, \"4 months and still got it wrong\" is the most honest thing in that thread.\n\nwe place first sales hires for seed-stage teams, usually in under 5 weeks. want to hear how we screen?\n\nsam"] }
  ] }
```

No `approve`: in approval mode the messages are saved and wait. The lead is now `WAITING_FOR_APPROVAL` and shows up in the approvals list. Each lead comes back `SAVED` or `REFUSED` with a `fix`, plus `lint`. A lead with a lint error (wrong message count, too long, an unfilled placeholder) is not stored: fix it and send that lead again. `DUPLICATE_ACROSS_LEADS` is a warning that several leads got the same text. Rewrite them.

   **A person who writes in short lines** gets a chain: a list of parts in place of the text.

```json
{ "draftId": "…", "leads": [
  { "leadId": "9a1c…", "expectedRevision": 0,
    "messages": [
      ["priya, \"4 months and still got it wrong\" is the most honest thing in that thread",
       "we place first sales hires for seed-stage teams, usually in under 5 weeks",
       "want to hear how we screen?"]
    ] }
] }
```

   The message goes out as three LinkedIn messages back to back. It is still one entry for the one message step. A campaign with a follow-up step takes a second entry, usually one text. Never fake a chain with blank lines: that is one message (warning `LOOKS_LIKE_CHAIN`). See `reference/messages.md`.

4. A lead who is not in the campaign's view: `traxy_add_leads_to_campaign` with `{ "draftId": "…", "leads": [{ "leadId": "…", "messages": ["…"] }] }`. It answers `ADDED`, `ALREADY_IN_CAMPAIGN` or `REFUSED` with the reason (in another campaign, do not contact, no sender for the channel).

If the campaign were in `AUTO` mode, step 3 would send. Check `campaign.mode` first.

## 7. Show, then approve

> I wrote 19 of the 21. Two only liked the post and have nothing I can honestly build on, so I would skip them.
>
> **Priya Nair, Ledgerly** (commented "We spent 4 months on our first sales hire and still got it wrong.")
> "priya, "4 months and still got it wrong" is the most honest thing in that thread. …"
>
> **(two more)**
>
> All 19 are waiting for approval in Traxy. Want me to approve them, or will you read them first?

On a yes for all: `traxy_decide_campaign_approval` with `decision: "APPROVE"` for each, using the lead's current `revision`, and `SKIP` for the two. Then report the counts.

If the person told you beforehand to send by yourself, approve the ones that pass every check and leave any doubtful one waiting.

## On a connection without these tools: rewrite the drafts that wait

1. Create the draft in approval mode with a plain, honest base message as fixed text (`cadence` or `sequence`), for example: `{{first_name}}, saw you in the thread on first sales hires. we place those for seed-stage teams. open to a quick chat?`
2. Test: `traxy_test_campaign` answers `not_needed` with the text filled in for sample leads. Show three and give `reviewUrl`. Launch on the person's yes.
3. Each lead's draft now waits. `traxy_list_campaign_approvals` with the `campaignId`:

```json
{ "approvals": [
    { "approvalId": "0969…", "revision": 0, "source": "CAMPAIGN_TEMPLATE",
      "lead": { "id": "9a1c…", "name": "Priya Nair", "title": "Co-founder", "company": "Ledgerly" },
      "messages": [{ "position": 1, "text": "Priya, saw you in the thread on first sales hires. …" }] }
  ],
  "waiting": 21, "nextCursor": "WyIy…" }
```

4. `traxy_rewrite_campaign_approval` for each lead:

```json
{ "approvalId": "0969…", "expectedRevision": 0,
  "messages": ["priya, \"4 months and still got it wrong\" is the most honest thing in that thread.\n\nwe place first sales hires for seed-stage teams, usually in under 5 weeks. want to hear how we screen?\n\nsam"] }
```

Same number of messages as the draft, in the same order. No `approve`: the text is saved and keeps waiting.

Then show three and approve on a yes, as in section 7.

## What made this work

- The customer was asked nothing: the leads, the comments and the voice were all available.
- Every message has a detail a tool returned for that lead.
- Leads without a true detail were skipped, not padded.
- The person saw three real messages before launching, and again before anything was sent.
- No connection note was written; the person was told once that they can ask for one.
