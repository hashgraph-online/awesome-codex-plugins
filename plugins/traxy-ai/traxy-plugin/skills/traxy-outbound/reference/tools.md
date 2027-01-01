# Tools by job

The server lists a core set of tools (campaigns, audience, leads, adding people, the lead-finding agent, approvals, inbox, playbook, senders and settings) plus `traxy_find_tools`, `traxy_call_tool` and `traxy_call_changing_tool`. Use the core tools; call `traxy_find_tools` (`query`: the job in a few words with its verb, like "change the ICP" or "pause a campaign"; or `names`) only when the job needs something else: it returns the matching tools with their input schema, tools that do the action first. On a client that calls any tool by name, call the one you need by name right away. On a client that only calls listed tools, run a found read or additive write through `traxy_call_tool` with its `name` and `arguments` (same permissions, same result). A found tool with `destructiveHint` (it changes or removes data: it sends, deletes, archives or overwrites) is refused there: run it through `traxy_call_changing_tool` with the same `name` and `arguments`, only after the person asked for that change. A person-only tool is refused the same way as a direct call and returns `reviewUrl`: give that link and stop. Do not send `traxy_find_tools`, `traxy_call_tool` or `traxy_call_changing_tool` through either proxy. A tool `traxy_find_tools` does not return needs a permission this connection does not have: say so, do not work around it.

For a common multi-step job `traxy_find_tools` also returns a `recipe` (the steps and their tools). The recipes:

| Job | Steps |
| --- | --- |
| Run the lead-finding agent | `traxy_get_active_icp` → the person says yes (it uses capacity) → `traxy_start_agent_run` → check `traxy_get_agent_status` / `traxy_get_agent_run` every few minutes |
| Find new people from a topic | `traxy_find_posts` (topics) → `traxy_add_lead` with `linkedinUrls` (up to 25, `fromPost` per author) → `traxy_add_leads_to_campaign` or `traxy_build_audience` |
| Add people by LinkedIn URL | `traxy_add_lead` with `linkedinUrls` → `traxy_add_leads_to_campaign` with the ADDED leadIds |
| Add the person's own list as they are (event attendees, customers), whatever their fit | Only when they ask, and only if `traxy_add_lead` offers `addAsIs`: `traxy_add_lead` with `addAsIs: true`, `linkedinUrls` as `{ linkedinUrl, firstName, lastName, position, companyName }` and a `listName` → `traxy_add_leads_to_campaign` with the ADDED and ALREADY_LEAD leadIds. Never change the lead criteria to get people in |
| A post's engagers as leads | `traxy_preview_post_engagers` → yes → `traxy_qualify_linkedin_post` → `traxy_list_post_qualified_leads` |
| Write messages for waiting leads | `traxy_get_work_queue` → `traxy_list_campaign_leads` → `traxy_set_lead_messages` |
| Approve messages | `traxy_list_campaign_approvals` → `traxy_rewrite_campaign_approval` if needed → `traxy_decide_campaign_approval` |
| Reach profile viewers, new followers or new connections | `traxy_build_audience` with `linkedinActivity`: `kinds` (`viewed_profile`, `followed`, `connected`: people who sent a request, not those who accepted one), `account` (whose LinkedIn account, by name; left out means any) and `withinDays` (7, 30 or 90). It counts the leads and shows samples. Confirm, then call it again with `saveAsView`. `traxy_create_campaign_draft` with that `viewId` in `savedViewIds`. The recipe also names `traxy_test_campaign`: run it only when Traxy writes. `traxy_find_leads` with a `lead.linkedinActivity` rule only to list them |
| Build a campaign | `traxy_get_playbook` → `traxy_build_audience` → confirm → `traxy_create_campaign_draft` → `traxy_launch_campaign` on the person's yes (or give them its link). `traxy_find_tools` still names `traxy_test_campaign` after the draft: run it only when Traxy writes. A draft you write answers `not_needed` |

Every campaign tool result has `next` (what to do now). Draft results have `reviewUrl`.

## Start

| Job | Tool |
| --- | --- |
| Which workspace | `traxy_list_workspaces`. Pass `workspaceId` on every later call. |
| Is the connection healthy, what may it do | `traxy_get_mcp_connection_status`, `traxy_get_workspace_access` |

## Keep it running

| Job | Tool |
| --- | --- |
| The guide itself: the overview, or one topic (`campaign-design`, `research`, `messages`, `approvals-and-replies`, `operating-loop`, `safety`, `tools`, `example-...`). For an assistant without the skill files | `traxy_get_guide` |
| The workspace's notes, read at the start of every run: `sections` (`offer`, `audience`, `voice`, `rules`, `replyRules`, `learnings`, `tasks`), `goal`, `bookingLink`, `setupNeeded`, `revision` | `traxy_get_playbook` |
| Change the playbook: `expectedRevision` and `sections` (replace a section), `append` (one entry added at the end of a section: `{ "rules": "never mention price" }`), `goal` (`type`: `BOOK_MEETINGS`, `START_CONVERSATIONS`, `GET_REPLIES`, `DRIVE_TO_LINK` or `OTHER`; `text`), `bookingLink` (https, or `null` when they have none), `clear` (fields to empty: `["goal", "bookingLink", "rules"]`; a cleared goal or link is asked again; `goal: null` also clears the goal), or `restoreRevision` alone (`0` is the empty playbook: it undoes the first write). A stale revision saves nothing: read again and resend. Send `expectedRevision`, the `revision` you just read. A section is at most 2,000 characters. `goal.text` is at most 300 and `bookingLink` at most 500. `campaignRules` is separate: one line per campaign, at most 1,000 characters, at most 25 campaigns | `traxy_update_playbook` |
| Everything waiting for you, in one call: `leadsWaitingForMessages`, `approvalsWaiting`, `replies`, `campaignsNeedingAttention`, `checkAgainInMinutes`, `next`. Counts and ids only | `traxy_get_work_queue` |

`traxy_get_campaign_context` and `traxy_get_work_queue` also return a compact `playbook` and `setupNeeded`. See `reference/operating-loop.md`.

## Build a campaign

| Job | Tool |
| --- | --- |
| Everything a campaign can use: views with join counts, senders, sequences, research sources, ideal customer, plan limit, open drafts, and the launched campaigns. Always the first campaign call | `traxy_get_campaign_context` |
| Who the campaign reaches, in one call: plain targeting in, `total`, breakdown, 10 samples, `resolved`/`unresolved` out; `saveAsView` returns `viewId` and `canJoinCampaigns`. Confirm with the person before the draft | `traxy_build_audience` |
| Look at sample leads of a view or draft | `traxy_inspect_campaign_leads` |
| Try one research source on up to 5 leads | `traxy_probe_campaign_research` |
| Create the draft (once per campaign). With message steps and no prompts or research, you write the messages (the default) | `traxy_create_campaign_draft` |
| Change the draft (only the fields that change) | `traxy_update_campaign_draft` |
| Read a draft with its latest test | `traxy_get_campaign_draft` |
| Find a draft from an earlier conversation | `traxy_list_campaign_drafts` |
| Delete a draft that was never launched (returns `alreadyGone: true` when it was already deleted; a launched one is a campaign: `traxy_archive_outbound_campaign`) | `traxy_delete_campaign_draft` |
| Copy a campaign (`campaignId`) or a draft (`draftId`) into a new draft named "<title> (copy)" (`newTitle` to rename): steps, who writes, senders and delivery mode, never leads, messages, approvals, tests or results. A live campaign's copy starts with no audience (set `savedViewIds`; `keepAudience: true` keeps the original's) | `traxy_duplicate_campaign` |
| Sample leads of a draft's audience, to show 2 or 3 messages you would write before launch | `traxy_list_campaign_leads` with `draftId` |
| Only when Traxy writes: run the draft on up to 5 real leads; call again while `running`. A draft you write answers `not_needed` | `traxy_test_campaign` |
| Launch the draft (`draftId`), only on the person's yes. It answers `launched: true` with `campaignId` and `campaignUrl`, or, where a person launches, `launched: false` with `reviewUrl`: give that link and stop | `traxy_launch_campaign` |

Draft result: `draftId`, `reviewUrl`, `revision`, `draft`, `ready`, `missing` (what it still needs, in plain words), `lint` (step problems), `advisories`, `next`.

Test result: `status` (`done`, `running`, `blocked`, `not_needed`), `current` (false when the draft changed after the test), `counts`, `examples`, `next`.

## Leads in a campaign

| Job | Tool |
| --- | --- |
| Read one lead | `traxy_get_lead` |
| What a lead engaged with, and their exact comment | `traxy_list_lead_signals`, `traxy_list_lead_engagements` |
| What a lead has been saying lately (spends a LinkedIn request) | `traxy_get_lead_comments` |
| Look up leads: put every condition in `rules` and ask for one page (`limit` up to 200). Returns `total`; there is no next page, so never call it again and again to count or collect | `traxy_find_leads` |
| Add people as leads from LinkedIn URLs: `linkedinUrls` with up to 25 per call, one outcome each (`ADDED`, `BELOW_LEAD_BAR`, `CAPACITY_FULL`, `NOT_ADDED`, `NOT_FOUND`, `REFUSED`, `FAILED`). Each added person uses capacity: confirm the list first. With `addAsIs: true` (when offered, and only when the person asks) they are imported as they are: no score, no capacity, campaigns take them | `traxy_add_lead` |
| Find posts about a topic and who wrote or engaged with them | `traxy_find_posts` |
| Read the post a lead engaged with | `traxy_read_post` |
| Other lead lookups (through `traxy_find_tools`) | `traxy_list_leads`, `traxy_list_lead_fields`, `traxy_list_lead_views` |
| Background research on leads outside a campaign, only when the person asks Traxy to. Never for a campaign's messages | `traxy_work_on_leads` |
| A CSV file, only when the person asks for one. Not part of campaign building | `traxy_export_leads` |
| Pick exact leads the person named for a campaign before launch: tag them, then save a view of the tag (leads tagged later join through the view). Not for a trial on a few leads: that runs on the real audience | `traxy_tag_leads`, `traxy_save_lead_view` |
| The leads of a campaign with what you need to write, each lead's state, the campaign's `messageSteps` and its `writingBrief` (how its messages are written) | `traxy_list_campaign_leads` |
| Save or change a campaign's writing brief, before or after launch (`campaignId` or `draftId`, `expectedRevision`, `writingBrief` or `restoreRevision`) | `traxy_update_campaign_brief` |
| Put chosen leads into a launched campaign, each with optional messages (up to 25 leads per call, at most 5 message texts per lead) | `traxy_add_leads_to_campaign` |
| Write or replace the messages of leads already in a campaign (up to 25 leads per call, at most 5 message texts per lead) | `traxy_set_lead_messages` |
| Put a photo or video file on a LinkedIn message (a file the person gave you, or an image you made): get an upload link, send the file to it, use the `photoUrl` it answers | `traxy_create_photo_upload` |
| A lead's LinkedIn posting activity: original posts and reposts in the window, latest posts, followers, connections (up to 25 leads per call). `days` is 1 to 90, default 30. `postsStatus: "UNAVAILABLE"` means LinkedIn did not answer: try that lead later, never count it as zero. Use it for any rule about posts or followers | `traxy_get_lead_activity` |
| Skip leads that fail a rule the person gave, each with a short reason people read in Traxy (up to 50 per call) | `traxy_skip_campaign_leads` |
| Pause or remove leads that already started (queued, in the sequence, waiting for a connection), after the person agreed (`confirm: true`, up to 50 per call). `RESUME` continues a lead you paused here. It does not resume an inbox sequence a person paused. Remove is for good: a queued message never sends. `MARK_MEETING_BOOKED` records a meeting the person told you a lead booked, also after its sequence finished or stopped; `MARK_REPLIED` records a lead who answered outside traxy. Both send nothing. Unlisted and `destructiveHint`: on a listed-only client, `traxy_call_changing_tool` | `traxy_act_on_campaign_leads` |
| Fix the messages of a lead that already started, before they send: `traxy_set_lead_messages` with `confirmStarted: true` after the person agreed. Only messages not sent yet change | `traxy_set_lead_messages` |
| Change the steps not sent yet of leads already in the sequence (each lead's own edits, or one edit for up to 100 leads), after the person agreed to the exact change. `step` counts from 1 as the campaign's steps list them; `reset: true` sends the campaign's text again. Sent steps never change or send again. Listed only when the workspace has it | `traxy_edit_scheduled_messages` |
| After the campaign's steps changed, move its leads on earlier steps to the current ones, after the person agreed. Leads whose earlier steps have another layout stay on them. Listed only when the workspace has it | `traxy_update_campaign_leads_to_current_steps` |
| After an ICP change, check the leads already waiting against it and move the ones that no longer fit to Done: preview, show the count and sample, apply with that count | `traxy_preview_icp_pool_check` → `traxy_apply_icp_pool_check` |

Lead states in `traxy_list_campaign_leads`: `WAITING_FOR_MESSAGES` (in the campaign, you have not written its messages yet; not an approval, so the approvals list does not show it), `WAITING_FOR_APPROVAL`, `QUEUED`, `SENT`, `REPLIED`, `FINISHED`, `SKIPPED` (a person or you skipped it; not a failure), `FAILED` (its hand-over failed; `note` says why), `NEEDS_CHECK` (a person checks it in Traxy), `ABOUT_TO_JOIN`, `TRAXY_IS_WRITING`, `NOT_JOINING` (with the reason). A lead in the campaign also has `approvalId`, `revision` and `messages`. `addedBack: true`: a person added the lead back after it was skipped; write its messages, never skip it by a rule. `filter: "WAITING_FOR_MESSAGES"` returns only the leads nobody wrote for yet; `filter: "NEEDS_MESSAGES_OR_APPROVAL"` adds the ones waiting for approval. Page with `nextOffset`.

Both writes take at most 5 texts in `messages`. A LinkedIn cadence holds at most 16 message steps with the default warm-up and no email bridge (20 sequence steps, minus the warm-up, the request and the withdrawal). An email cadence holds at most 20. Those longer counts are for a campaign Traxy writes. When you write, set `messageCount` or `emailCount` to at most 5. Both writes return a result per lead (`ADDED`, `ALREADY_IN_CAMPAIGN`, `SAVED`, `APPROVED` or `REFUSED` with `reason`, `problem` and `fix`) and `lint` per lead: `MESSAGE_COUNT`, `EMPTY`, `TOO_LONG`, `UNFILLED_PLACEHOLDER`, and the warning `DUPLICATE_ACROSS_LEADS`. A lead with a lint error is not stored: fix its text and send that lead again. The other leads of the call are stored.

Chains (a message sent as 2 to 5 separate LinkedIn messages, see `reference/messages.md`):

- `traxy_list_campaign_leads`: each `campaign.messageSteps[]` entry has `chain` (`{ maxParts, maxPartLength }` or `null`). A stored chain comes back in `messages` as the list of its parts.
- `traxy_add_leads_to_campaign`, `traxy_set_lead_messages`: `customFields` fill `{{custom.key}}` in that lead's messages. A key starts with a letter, then lowercase letters, digits and underscores, at most 40 characters. At most 20 keys per lead, each value at most 500 characters.
- `traxy_add_leads_to_campaign`, `traxy_set_lead_messages`, `traxy_rewrite_campaign_approval`: an entry of `messages` is a text, or a list of parts (a chain). To keep a listed chain a chain when rewriting, send its parts as a list again; one text replaces it with one message.
- `traxy_list_campaign_approvals`: a chained message has `parts[]` next to `text` (`text` is the parts with a blank line between them) and `maxParts`.
- Lint codes for chains: `CHAIN_NOT_SUPPORTED` (a list on a step that sends one text), `CHAIN_TOO_MANY_PARTS` (more than 5), `EMPTY` / `TOO_LONG` / `UNFILLED_PLACEHOLDER` with `part` naming the part, and the warning `LOOKS_LIKE_CHAIN` (one text with blank lines: stored as one message).
- `traxy_create_campaign_draft` / `traxy_update_campaign_draft`: a fixed-text `LINKEDIN_MESSAGE` step in `sequence.steps` can carry `chain`: up to 4 more fixed texts after its message (5 parts in all), the same for every lead. A step you write per lead is saved with `chain: []` on that draft step. `messageSteps` then shows `chain: { maxParts: 5, maxPartLength: 8000 }`, or `null` for an email, a connection note, or one fixed text. The parts of a per-lead chain are written on the lead, not on the step.

`traxy_skip_campaign_leads` returns per lead `SKIPPED` (with the stored `note`, "Skipped by <you>: <reason>"), `ALREADY_SKIPPED` or `REFUSED` with `reason` (`ALREADY_STARTED`, `NOT_IN_CAMPAIGN`, `NOT_JOINING`, `NOT_READY_YET`, `STALE`, `ADDED_BACK_BY_PERSON`). Only a person undoes a skip, with Add back to campaign in Traxy; that lead is then refused `ADDED_BACK_BY_PERSON` by the skip tool and by `traxy_decide_campaign_approval` with `SKIP`. A lead refused with `ALREADY_STARTED` is paused or removed with `traxy_act_on_campaign_leads` (`PAUSED`, `RESUMED`, `REMOVED`, `MARKED_REPLIED`, `MEETING_BOOKED` or `REFUSED` with `NOT_IN_SEQUENCE`, `ENDED`, `ALREADY_DONE`). A call refused with `NOT_AVAILABLE` marked nothing: the person marks the lead on the campaign's Leads tab (`reviewUrl`). Marking a lead Done does not take it out of a campaign it started.

`traxy_set_lead_messages` with `confirmStarted: true` rewrites a `QUEUED` or `SENT` lead: send every message, the sent ones exactly as listed; it refuses with `ALREADY_SENT` (you changed one that went out), `SENDING_NOW` (try again in a minute) or `ENDED`. The lead keeps its place and approval. Research rules, variables, branches and A/B tests: `reference/smart-campaigns.md`.

A draft that is not launched, a campaign that is turned off, and a campaign Traxy researches and writes itself take no added leads: the result has `blocked` and says why. A campaign with Add new leads off (Traxy shows it as Running, with "Existing leads" as its audience) still sends: it takes the leads that were in its list before new leads were turned off, when the person asks you to start them, and refuses any other lead with `NEW_LEADS_OFF`.

## Approvals

| Job | Tool |
| --- | --- |
| List the drafts that wait | `traxy_list_campaign_approvals` |
| Rewrite one lead's draft (saves; sends only with `approve: true`) | `traxy_rewrite_campaign_approval` |
| Approve or skip one draft | `traxy_decide_campaign_approval` |

The list returns `approvals`, `waiting`, `nextCursor` and `next` at the top level of the result. Each draft has `senderName` (the sender it goes out from, when known) and `campaignSenderNames` (every sender of its campaign; with several, the campaign picks one at approval).

A lead in state `WAITING_FOR_MESSAGES` is not in this list: it has nothing to approve yet. Write its messages with `traxy_set_lead_messages`. `traxy_rewrite_campaign_approval` also takes them, with the lead's `approvalId` and `revision` from `traxy_list_campaign_leads` and one text per entry of `messageSteps`. Once written, the lead waits for approval, or is sent in a campaign in `AUTO` mode.

## Replies

| Job | Tool |
| --- | --- |
| List conversations (default: waiting for an answer) | `traxy_list_inbox_conversations` |
| Read one thread before acting | `traxy_get_inbox_conversation` |
| Reply | `traxy_reply_inbox_conversation` |
| React to a LinkedIn message | `traxy_react_inbox_message` |
| Mark read or unread, archive | `traxy_mark_inbox_conversations`, `traxy_archive_inbox_conversations` |
| Pause or stop the lead's sequence | `traxy_pause_inbox_sequence`, `traxy_stop_inbox_sequence` |
| Resume a sequence a person paused, only when the person asks you to. If it answers `PERSON_ONLY`, give its `reviewUrl` (the Campaigns page) and stop | `traxy_resume_inbox_sequence` |
| The lead asked to stop | `traxy_unsubscribe_inbox_lead` |
| Take a lead out of a sequence | `traxy_remove_sequence_enrollment` |

## One message to one lead, outside a campaign

| Job | Tool |
| --- | --- |
| What can be sent to this lead now, from which sender | `traxy_preview_outreach_message` |
| Send it (once, after a yes, `confirmSend: true`) | `traxy_send_outreach_message` |
| What was sent to a lead and what happens next | `traxy_get_outreach_status` |

## Run and check a campaign

| Job | Tool |
| --- | --- |
| Status, leads per state, sender, mode | `traxy_get_outbound_performance` |
| An A/B test: the campaign's leads split by a custom field, per value leads, contacted, accepted, replied, meetings | `traxy_get_outbound_performance` with `campaignId` and `groupBy: "custom.variant"` |
| A campaign's native A/B test: per variant leads, contacted, acceptance and reply rates, meetings, sends per step | `traxy_get_outbound_performance` with `campaignId` (`abTest`) |
| Pick the winner of an A/B test, only on the person's yes. Pass `campaignId` and `variant` (`A`, `B` or `C`). It answers `picked: true` with `campaignUrl`, or, where a person picks, changes nothing and answers `PERSON_ONLY` with `reviewUrl` (the campaign page): give that link and do not retry. Unlisted: on a listed-only client, `traxy_call_changing_tool` when `traxy_find_tools` marks it `destructiveHint`, otherwise `traxy_call_tool` | `traxy_pick_ab_winner` |
| The launched campaigns (`campaigns`: `campaignId`, `title`, `running`) | `traxy_get_campaign_context` |
| Turn a campaign off | `traxy_set_outbound_play_live` with `enabled: false` |
| Meetings | `traxy_list_meetings`, `traxy_get_meetings_summary` |
| Senders and their state | `traxy_list_senders` |

## Senders and settings

These change settings, so the client asks the person before each call. Change only what the person asked for.

| Job | Tool |
| --- | --- |
| A sender's daily connection limit (settable 0 to 50; a new account starts at 20) or message limit, active hours and days, timezone, warmup (`targetDaily` 1 to 25), or pause (`status: PAUSED`) / unpause (`ACTIVE`). The week is not a field you set: it follows the daily limit and the active days, then caps at 150 connection requests in any 7 days when the account is free or Premium has not been read yet, and at 200 when Sales Navigator is on or Premium has been read. Ids from `traxy_list_senders`; send only the fields to change | `traxy_update_senders` |
| The lead-finding agent's settings | `traxy_update_discovery_agent_settings` |
| Slack, HubSpot or Attio settings | `traxy_update_slack_integration_settings`, `traxy_update_hubspot_integration_settings`, `traxy_update_attio_integration_settings` |
| HeyReach settings (destination, list, account; turning it off). Fields left out keep their saved value. Turning it on, to automatic sending or resuming a campaign needs the person's explicit yes (below) | `traxy_update_heyreach_integration`, `traxy_update_outbound_heyreach` |
| Connect a sending account, or reconnect one in `NEEDS_RECONNECT`. `method` is required: `LINKEDIN`, `GMAIL`, `GOOGLE_WORKSPACE`, `PERSONAL_GMAIL`, `MICROSOFT_365`, `OUTLOOK`, `IMAP`, or `INSTAGRAM` when that call is accepted. `reconnectSenderId` reconnects that account and keeps its name. Outside the app there is no connect card: the result is `connectUrl` for Sender accounts (`/settings/senders`). Never ask for a password. A plan with no free slot answers `SENDER_LIMIT_REACHED` | `traxy_open_sender_connect` |
| A Tracking profile | `traxy_update_watchlist_profile` |

Read the current settings first with the matching `traxy_get_...` tool (through `traxy_find_tools`, then `traxy_call_tool` when the client only calls listed tools). `dailyConnectionLimit` outside 0 to 50 is refused. A new LinkedIn account is stored at 20. Warmup `targetDaily` is 1 to 25, separate from that cap.

## Only on the person's yes

These change what real people receive. Call one only when the person asked for that exact change, after you said what it will do. Where a person does it in Traxy (on some connections, and always for billing, the plan and the team), the call changes nothing and answers with a link: `traxy_launch_campaign` with `launched: false` and `reviewUrl`, the others with `reason: "PERSON_ONLY"` and `reviewUrl`. Give that link and stop.

| Action | Tool |
| --- | --- |
| Launch a campaign | `traxy_launch_campaign` with `draftId` (`launched: true`, `campaignId`, `campaignUrl`). A campaign with a gift step launches only in the campaign builder |
| Pick an A/B test winner | `traxy_pick_ab_winner` (`campaignId` and `variant`) |
| Resume a sequence a person paused, only when the person asks | `traxy_resume_inbox_sequence` (a `PERSON_ONLY` answer has `reviewUrl` for the Campaigns page) |
| Turn a campaign on | `traxy_set_outbound_play_live` with `enabled: true` |
| Turn Add new leads back on | `traxy_set_outbound_runs_enabled` with `enabled: true` |
| Choose approval or automatic sending for a launched campaign | `traxy_set_outbound_delivery_mode` |
| Choose where a campaign sends its leads | `traxy_set_outbound_destination` |
| Point a campaign at a sequence and start it with a `deliveryMode` | `traxy_set_outbound_sequence_destination`, `traxy_create_outbound_heyreach` |
| Approve a campaign plan | `traxy_approve_outbound_plan` |
| Turn HeyReach on, to automatic sending, or resume a HeyReach campaign | `traxy_update_heyreach_integration` switching `enabled`, `autoSend`, `resumePausedCampaign` or `resumeFinishedCampaign` from off to on |
| Change the plan, pause or cancel billing, or who is in the workspace or a team | Always a person: these answer `PERSON_ONLY` with a link |

## Deprecated

These work on one shared studio draft and were made for the chat inside Traxy. Do not use them. The server no longer lists them; if your connection still shows one, its description starts with "DEPRECATED".

| Old | Use |
| --- | --- |
| `traxy_draft_campaign` | `traxy_create_campaign_draft`, `traxy_update_campaign_draft` |
| `traxy_test_outbound_plan` | `traxy_test_campaign` |
| `traxy_get_outbound_launch_preview` | `traxy_get_campaign_draft` and its `reviewUrl` |
| `traxy_get_outbound_planner` | `traxy_get_campaign_context` (it lists the launched campaigns too), `traxy_get_campaign_draft` |

## Errors

A failed call returns `error` with `code`, `message` and often `howToFix`, `next`, `reason` or `reviewUrl`.

| You see | Do |
| --- | --- |
| `validation_failed` with `howToFix` | Fix the named argument and retry. Leave an optional field out when unsure. |
| `not_found` for a draft | `traxy_list_campaign_drafts`, then use an id it returns. |
| `not_found` for an approval | `traxy_list_campaign_approvals` again. |
| A stale revision | Read again (`traxy_get_campaign_draft` or the approvals list) and send the change again. |
| `insufficient_capability` with `reason: "PERSON_ONLY"` | Give the person the link. Do not retry. |
| A test with `status: "blocked"` | Fix what `blocked` and `missing` say, then test again. |
| A missing permission | Tell the person which permission the connection needs. They reconnect in Traxy, Integrations. |

Fix and retry without telling the person. Tell them only when it still fails after two tries, in plain words.

## Paging

Cursors are opaque. Pass `nextCursor` back unchanged with the same filters. If a cursor is refused, start again without it.
