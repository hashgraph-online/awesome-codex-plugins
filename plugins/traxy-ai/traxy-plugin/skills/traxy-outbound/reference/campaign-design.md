# Campaign design

You make every choice here. Tell the person what you chose in one line each. They can change anything on the review page.

## Audience

A campaign's audience is a filter view by default, so matching new leads join by themselves and wait for your messages. Use a tag view only for a hand-picked list the person asked for. Don't build daily jobs to add leads by hand unless the person asked for a daily number (for example 20 leads a day per sender): then each day add that many from the audience with their messages, counting leads already waiting. Each view in the context and each draft result says `kind` (`FILTER`, `TAGS` or `MIXED`) and `joinsAutomatically`.

`traxy_get_campaign_context` returns `views`. Each view has:

- `leads`: how many leads it holds.
- `canJoin`: how many would join a new campaign now.
- `cannotJoin`: why the others would not, with counts (for example "Already in another campaign").
- `usedByCampaign`: the campaign already running on this view. A second campaign runs on it only when the two share it: set `shareLeadsWith` to that campaign's id on the draft (and `splitWeight` 1-100, default even). traxy then splits the view's new leads between them, the same lead always to the same campaign; leads already started stay where they are. Share only when the person wants both campaigns on that view (for example two messages tested on one audience); otherwise pick another view. To change a launched campaign's split, on the person's yes, call `traxy_update_campaign_draft` with only `shareLeadsWith` and/or `splitWeight`; if it answers `PERSON_ONLY`, give its `reviewUrl`: a person changes it in traxy.

How to choose:

- Take the view that matches what the person asked for ("founders in NYC" means the view named that way). Match by name and by what the ideal customer says.
- If two views fit, take the one with more leads that can join. Say which one you took.
- If `canJoin` is 0, do not use the view. Say why in the words of `cannotJoin`.
- If `canJoin` is under 10, say so. The campaign will be small.
- Always explain the gap between `leads` and `canJoin` in one line: "124 leads, 70 can join. 54 are already in another campaign."
- `otherCampaignLeads` is `SKIP` by default: leads in another campaign stay there. Use `MOVE` only when the person asks to move them.
- `audience: "ALL_LEADS"` reaches the workspace's Active leads: every lead that is not Snoozed, Done or a Client (those never join a campaign). Use it only when the person asks for everyone; call it "Active leads" to the person.
- Only the first 10 views are counted. Pass `viewIds` to count others.
- No view fits: `traxy_build_audience` with the targeting in plain words (`titles`, `seniorities`, `locations`, `industries`, `companySizes`, `keywords`, `signals`, `engagedWithinDays`, `icpMin`). One call returns `total`, a breakdown, 10 sample leads, `resolved` (what each value became: "NYC" is the workspace's New York locations) and `unresolved` with suggestions. Do not look values up first, and never page through `traxy_find_leads` to count or collect leads.
- Confirm before you build: tell the person the headcount and 2–3 sample leads, and ask if this is the right audience. On a yes, call it again with `saveAsView: { name }`; it returns `viewId` (for `savedViewIds`) and `canJoinCampaigns`. With `unresolved`, pick a suggestion or ask once; nothing is saved while a value is unresolved.

### Exact leads (the exception)

Only when the person names the exact leads ("these 12", "everyone I starred") is the audience a tag. A tag view holds only the leads tagged, so it does not fill by itself:

- Before launch: tag the leads with `traxy_tag_leads`, save a view of that tag with `traxy_save_lead_view`, and use the view in `savedViewIds`. Say in one line what you tagged.
- Tagging more leads later makes them join through the view, but nothing joins on its own: never plan a job to tag or add leads by hand, unless the person asked for a daily number of leads (then add that many each day). A draft on a `TAGS` view says so in `advisories`.
- After launch you can also put a lead in directly: `traxy_add_leads_to_campaign`, whether or not the view holds it.

Look at real leads before you write or design research: `traxy_inspect_campaign_leads` with the `draftId` returns up to 10 sample leads with title, company, whether the company has a website, and the post that produced the lead.

## Steps

Set the steps one of four ways. Pass only one per call.

- `cadence`: a LinkedIn sequence built for you. A profile view and a like on their latest post (the warm-up), the connection request with no note, then the messages written for each lead: `messageCount` of them when you write (1 when left out, and at most 5, because `traxy_set_lead_messages` and `traxy_add_leads_to_campaign` take at most 5 texts), or one per entry of `personalization.prompts` or `personalization.research.messages` when Traxy writes (the sequence holds at most 16 of those with the default warm-up and no email bridge). `{}` is the default. Fields: `warmUp` (default true), `connectionNote` (at most 300 characters, default none; see below), `messageConnected` (default true: people the sender is already connected with skip the request and get message 1; false leaves them out of the campaign), `acceptanceWindowDays` (default 14), `firstMessageDelayDays` (default 1), `followUpDelaysDays` (default `[2, 3]`), `messageCount`, `emailBridge` (`{subject, text}`: one email to leads who did not accept and have an address).
- `emailCadence`: an email-only sequence (no LinkedIn steps), built for you. Email 1 goes the day the lead joins with `subject` (required, at most 300 characters, the same for every lead; `{{first_name}}` and `{{company}}` are filled in), then each follow-up in the same thread. `emailCount` emails when you write (1 when left out, and at most 5), or one per entry of `personalization.prompts` or `personalization.research.messages` when Traxy writes (at most 20). `followUpDelaysDays` defaults to `[3, 4]`. The sender needs a connected mailbox.
- `sequenceTemplateId`: one of Traxy's templates from `sequences` in the context. Its steps are copied into the draft. Traxy's templates are "LinkedIn and email", "LinkedIn only" and "Email only".
- `sequence`: the full steps. Use it only when none of the others fits. Its shape is in the input schema of `traxy_update_campaign_draft`.

Shapes that work:

- Connect, then one message, then one or two short follow-ups. This is the default and the right start for most campaigns.
- No connection note. A blank request is accepted more often than a pitch. Add a note (`cadence.connectionNote`) only when the person asks for one. Tell them once, in one line, that they can ask for a note ("Connection requests go without a note, which gets accepted more often. Say so if you want one."). Do not make it a question. A note is the same text for everyone; you never write a note per lead, and it is not one of the messages a lead waits for. A note the person or you already set stays.
- Follow-ups add something new or make the ask smaller. They never repeat the first message.
- Use the channel the person named. If they said LinkedIn, do not add email. If they named none, start with LinkedIn. Add email only when a sender has a connected mailbox and the person wants more reach.

## Sender

`senders` in the context lists each sender with the channels it can send on.

- Pick the sender whose connected accounts cover every channel the steps use. Set `senderNames`.
- One sender: use it. Several: use the one named like the person you are talking to, otherwise the first that covers the channels. Say who sends in one line.
- Never ask who sends. The person can change it on the review page.
- No connected account for a channel: either drop that channel from the steps, or call `traxy_open_sender_connect`. `method` is required: `LINKEDIN`, `GMAIL`, `GOOGLE_WORKSPACE`, `PERSONAL_GMAIL`, `MICROSOFT_365`, `OUTLOOK`, `IMAP`, or `INSTAGRAM` when that call is accepted. `reconnectSenderId` reconnects an account in `NEEDS_RECONNECT`. Outside the app the result is `connectUrl` for Sender accounts. Give that link. Never ask for a password. `SENDER_LIMIT_REACHED` means the plan has no free slot. When context already returns `noSenderConnected` and `connectUrl`, give that link.

Limits to plan with:

- A new LinkedIn account starts at 20 connection requests a day. `dailyConnectionLimit` can be set from 0 to 50; 51 or more is refused. Warmup is separate: `targetDaily` is 1 to 25, and an account with under 500 connections warms up toward its daily limit, starting at 5, 10, or 20 a day by how many connections it already has. The week is derived from the daily limit and the active days, then capped at 150 in any 7 days when the account is free or Premium has not been read yet, and at 200 when Sales Navigator is on or Premium has been read. Traxy paces them. A view of 600 leads takes one sender about four weeks at 150 a week, or about three weeks at 200.
- More reach needs more senders, not more messages per sender.
- `plan` in the context says how many campaigns can run. If `canLaunchAnother` is false, say so before you build.

## Mode

`deliveryMode` on the draft:

- `HUMAN` (approval mode): each lead's messages wait as a draft until someone approves them. Always start here. Do not ask.
- `AUTO`: messages go out as written, with nobody reading them first. Set it only when the person says, in their own words, to send without approval. Say clearly that you set it.

On a launched campaign, change the mode only on the person's explicit yes, with `traxy_set_outbound_delivery_mode`. If it answers `PERSON_ONLY`, give the link: they change it in Traxy.

## Three ways to write messages

### 1. You write per lead

The default. You read each lead and write that lead's messages yourself, with Traxy's tools for the research and what you know about the customer for the voice. If the person says what to write, write that.

- Set it up: set the steps with `cadence` (`{}` for one message, `{"messageCount": 2}` for a follow-up), or for an email-only campaign `emailCadence` (`{"subject": "..."}` for one email, `"emailCount": 2` for a follow-up), and give no `personalization.prompts` and no `personalization.research`. The draft is saved with `personalization.writtenBy: "ASSISTANT"`. You may still set `personalization.goal` and `personalization.tone`. Traxy writes nothing and the draft needs no test; `traxy_test_campaign` answers `not_needed`.
- Save how the campaign is written as `writingBrief` on the draft (angle, personas, an example message each, do's and don'ts; up to 10,000 characters). It stays with the campaign after launch and comes back with its leads, so any assistant writes the same way. See `reference/messages.md`.
- Before launch nothing can be stored, so show the person what will go out: `traxy_list_campaign_leads` with the `draftId` returns sample leads of the audience. Look at 2 or 3 of them (`traxy_get_lead`, `traxy_list_lead_signals`), write their messages in the chat, each with the detail it is built on, and give `reviewUrl`. Launch on their yes (`reference/safety.md`).
- After launch: `traxy_list_campaign_leads` returns the campaign's leads with what you need to write (role, company, the signal, their comment, the post text), each lead's `state` and `revision`, and `campaign.messageSteps`: the texts a lead needs, in order, each with its channel and `maxLength`. The connection request is never one of them.
- Research each lead yourself before you write: `traxy_get_lead`, `traxy_list_lead_engagements`, `traxy_read_post` (the post they engaged with), and through `traxy_find_tools` when needed `traxy_list_lead_signals`, `traxy_get_lead_comments` (spends a LinkedIn request) and `traxy_probe_campaign_research`. Never hand the writing to `traxy_work_on_leads`: that is background research for leads outside a campaign.
- `traxy_set_lead_messages` writes the messages of leads already in the campaign, up to 25 leads per call. `traxy_add_leads_to_campaign` puts chosen leads in, each with optional messages, whether or not the campaign's views hold them.
- It needs you to come back: messages wait until you write them. For a big audience say so once, and that Traxy can write them instead if the person prefers.
- In approval mode what you write waits for approval. In `AUTO` mode a lead is sent as soon as it has its messages: the person chose that, so write and save each waiting lead with no yes per lead, in a scheduled run too, and leave the doubtful ones unwritten.
- These tools also work on other campaigns: `traxy_set_lead_messages` replaces a waiting draft's text for many leads at once, the same job `traxy_rewrite_campaign_approval` does for one.
- If your connection does not list them: build the campaign in approval mode with a plain base message as fixed text, and after launch rewrite each waiting draft with `traxy_rewrite_campaign_approval`.
- See `reference/messages.md` and `examples/assistant-written-messages.md`.

### 2. Traxy writes per lead

Only when the person asks for it: "let Traxy write them", "use Traxy's research", or they prefer automation for a big audience. You give the instruction. Traxy writes for each lead when the lead joins.

- From what Traxy already has (the lead's role, company and the signal that produced the lead): set `cadence` (`emailCadence` for email only) and `personalization.prompts`, one `{prompt}` per message, at most 900 characters each. A prompt says what the message is about and what to ask. Example: "Mention the post they commented on and what they said. Ask if they want our checklist for founder-led content."
- From research per lead: set `cadence` (`emailCadence` for email only) and `personalization.research`. See `reference/research.md`.
- Also set `personalization.goal` (what the campaign is for) and, when the customer has one, `personalization.tone`.
- Always test, and read the examples before you show them.

### 3. Same text with variables

Everyone gets the same text with `{{first_name}}`, `{{last_name}}` and `{{company}}` filled in.

- Use it when the person gives one text for everyone: an event invite, a follow-up to one post they all engaged with.
- Set it with `sequenceTemplateId` or `sequence`. The text lives in the steps.
- It needs no test. `traxy_test_campaign` answers `not_needed` with the text filled in for sample leads. Show those.
- Weak point: nothing is specific to the lead. Keep the audience tight so the same reason is true for all of them.

### Choosing

- The person said nothing about who writes: mode 1. Do not ask.
- The person said what to write: mode 1, following what they said. If they gave the exact text for everyone, mode 3.
- The person asked for Traxy to write, for Traxy's research, or for a campaign that keeps writing by itself for a big audience: mode 2. A check that must run for every new lead without you ("only if they are hiring", "skip if they already rank") is mode 2 with research and a skip rule, when they asked for Traxy to do it.
- Unsure: mode 1.
