# Example: Traxy writes, for people who engaged with a post

The person asks for Traxy to write here. Without that, you write each lead's messages yourself: see `examples/assistant-written-messages.md`.

Names, companies and ids are made up. The tool inputs and result shapes are the real ones.

## The request

> Reach out to the people who engaged with my personal branding posts. We ghostwrite LinkedIn for B2B founders. I want calls. Let Traxy write the messages, new people will keep joining.

The offer and the goal are both there. Ask nothing.

## 1. Context

`traxy_get_campaign_context` with `{}`. The parts that matter:

```json
{
  "views": [
    { "id": "c842…", "name": "Personal branding engaged leads", "leads": 42, "canJoin": 40,
      "cannotJoin": [{ "reason": "Already in another campaign", "count": 2 }], "usedByCampaign": null },
    { "id": "216a…", "name": "SF founders", "leads": 72, "canJoin": 30,
      "cannotJoin": [{ "reason": "Already in another campaign", "count": 42 }],
      "usedByCampaign": { "id": "c419…", "title": "SF founders - LinkedIn activity" } }
  ],
  "senders": [{ "name": "Dana Levi", "channels": ["EMAIL", "LINKEDIN"] }],
  "plan": { "campaignsAllowed": 5, "campaignsRunning": 1, "canLaunchAnother": true }
}
```

Choices, made without asking:

- Audience: "Personal branding engaged leads". It is what the person described. "SF founders" already runs a campaign and cannot be used.
- Steps: the default LinkedIn sequence. They named no channel, so no email.
- Sender: Dana, the only one.
- Mode: approval.
- Writing: the person asked for Traxy to write, so Traxy writes per lead from the signal it already has (the post they engaged with). No research needed.
- Connection request: no note.

## 2. Draft

`traxy_create_campaign_draft`:

```json
{
  "title": "Personal branding engagers - ghostwriting",
  "savedViewIds": ["c842…"],
  "cadence": { "followUpDelaysDays": [3] },
  "senderNames": ["Dana Levi"],
  "deliveryMode": "HUMAN",
  "personalization": {
    "goal": "Book a short call about ghostwriting their LinkedIn",
    "tone": "lowercase, direct, no greeting line, under 40 words",
    "prompts": [
      { "prompt": "Name the topic of the post they engaged with and, if they commented, what they said. Say we ghostwrite LinkedIn for B2B founders. Ask if they are writing their own posts today." },
      { "prompt": "One line. Offer to send two sample posts written in their voice. No pressure." }
    ]
  }
}
```

The result has `draftId`, `reviewUrl`, `missing: ["A test of this version: run traxy_test_campaign."]` and `next`.

Update to the person:

> Draft is ready: 40 of the 42 people who engaged with your personal branding posts (2 are already in another campaign), from Dana's LinkedIn, connect then two short messages. Testing it on real leads now.

## 3. Test

`traxy_test_campaign` with `{ "draftId": "…" }`. First answer: `status: "running"`. Call again with the same arguments. Second answer:

```json
{
  "status": "done", "current": true,
  "counts": { "tested": 5, "willMessage": 4, "skippedByRule": 0, "missingData": 1, "failed": 0, "running": 0 },
  "examples": [
    { "name": "Maya Cohen", "company": "Brightlane", "outcome": "will_message",
      "messages": [
        { "slot": 1, "text": "maya, you commented that posting daily feels like a second job.\n\nwe ghostwrite linkedin for b2b founders so it stops being one. are you writing your own posts right now?" },
        { "slot": 2, "text": "happy to send two sample posts in your voice, no strings." }
      ],
      "found": "Commented on a post about founder-led content: \"posting daily feels like a second job\".",
      "skipReason": null },
    { "name": "Tom Reed", "company": "Stealth", "outcome": "missing_data", "messages": [],
      "skipReason": "Nothing saved about this lead to write from." }
  ]
}
```

Read it before showing it: 4 of 5 get a message, each built on the lead's own engagement. One has nothing to write from and gets nothing. That is a healthy result.

## 4. Show and hand over

> Tested on 5 real leads. 4 would get a message, 1 is skipped because Traxy has nothing specific about them.
>
> **Maya Cohen, Brightlane** (commented "posting daily feels like a second job")
> "maya, you commented that posting daily feels like a second job. we ghostwrite linkedin for b2b founders so it stops being one. are you writing your own posts right now?"
>
> **(two more examples in the same form)**
>
> Review and launch here: https://app.traxy.ai/campaigns/drafts/…
> Open it, check the audience and the steps, press Launch campaign, then press Launch campaign again in Saved. Launch the campaign now? Save draft only keeps it for later. Each lead's messages will wait for approval. I can go through them with you once it is live.

Stop here and wait. Call `traxy_launch_campaign` only when the person says to launch (`reference/safety.md`).

## What made this work

- No question was needed, so none was asked.
- Four updates in total: draft ready, testing, results, link.
- The gap between 42 and 40 was explained once.
- The examples are real test output, not rewritten.
