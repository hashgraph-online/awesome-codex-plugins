---
name: build-campaign
description: >-
  Draft a compliant outreach campaign in HeyAlgo from an approved buyer list,
  enforce plain-text cold email opt-outs and review mode, verify template
  variables and launch blockers via get_sequence, and wait for explicit user
  confirmation before publishing. Use when the user wants to create, edit,
  review, or launch an outbound campaign.
---

# Build a Compliant Campaign in HeyAlgo

Follow this workflow when designing, editing, reviewing, or launching an outreach sequence:

1. **Inspect channels, Gmail send readiness, and audience list**:
   - Call `list_accounts` (plus `get_telephony_status` and `get_sms_reply_agent` when exposed and requested).
   - Check `canSend` and `readOnly` on every Gmail sender in `list_accounts`: if Gmail is connected read-only (`readOnly: true` / `canSend: false`), share its `reconnectUrl` or call `get_connect_account_link(provider: "gmail")` so the user can grant `gmail.send` in their browser (and share `https://heyalgo.ai/university/certifications#fix-google-calendar-oauth` if Google OAuth prompts stall). Commercial Gmail sends require explicit prior recipient consent per Privacy Policy §26.7.
   - Call `list_lists` if no list ID was provided, then call `get_list_rows` to inspect exact `templateVariables`, custom columns, recipient count, and `onDnc` status.
2. **Draft the sequence with clear opt-outs and review mode**:
   - Call `create_sequence` attached to the People list (optionally pass `timezone`).
   - Build steps with `add_sequence_step`:
     - **Step 1 (`email`):** Plain-text personalized opener (`sendAsHtml: false`, `allowLinks: false`, `threadMode: "new"`, zero cold links/domains, zero `cc`/`bcc`). Include a clear opt-out mechanism: set `includeUnsubscribeFooter: true` (appending an unsubscribe link, sender postal address, and `List-Unsubscribe` headers) or include a clear plain-text opt-out line (such as replying to opt out), consistent with CAN-SPAM, PECR, and GDPR.
     - **Wait (`wait`):** 2-3 days (`waitDays: 2`).
     - **Optional Branch (`condition`):** Only if requested and supported by the connected profile, branch on `check: "has_phone"` when a compliant Telnyx SMS line is active:
       - `branch: "yes"` -> `sms` step (short, conversational text, zero cold links, `appendOptOutFooter: true`).
       - `branch: "no"` -> email follow-up (or blank `linkedin_invite` with `config: {}` only when LinkedIn tools are exposed and requested).
     - **Follow-up (`email`):** `threadMode: "reply"` in the same thread after a wait.
   - **Template variables:** Use ONLY exact display names returned by `get_list_rows.templateVariables` (`{{First name}}`, `{{Name}}`, `{{Company}}`, `{{Email}}`, `{{LinkedIn}}`, plus exact custom column names). Never use camelCase (`{{firstName}}`) or unlisted variables.
3. **Wire senders and default to human review**:
   - Call `update_sequence_settings` to attach `accountIds`, `scheduleId`, and `reviewMode: "every_message"` (only set `reviewMode: "none"` if the user explicitly requests unreviewed sending). Attach `phoneConnectionIds` only when SMS steps are explicitly requested and compliant lines are active.
   - Never enable automatic Reply Agent sending (`campaignMode: "automatic"`, `enableAllActiveCampaigns`, or `autoSend: true`) without a separate explicit user request.
4. **Pre-flight verify & render the Campaigns preview**:
   - Always call `get_sequence` after adding or editing steps. Inspect BOTH `issues` and `warnings`, resolve blockers, and present the draft summary (exact list name, recipient count, channels, senders, opt-out handling, and review mode).
5. **Check billing & require fresh confirmation before publishing or deleting**:
   - Call `get_billing_status` before proposing launch.
   - Never call `set_sequence_status(action: "publish" | "resume")`, `approve_sequence_drafts`, `archive_sequence`, `delete_sequence`, or `remove_sequence_step` without first showing the exact targets and receiving explicit user confirmation.
   - If `canLaunch` is `false` or `publish` returns `billing_required`, stop and explain what is blocked. Only generate a checkout link if the user explicitly asks to subscribe and the tool is exposed. Never poll `get_billing_status` in a loop: wait until the user reports checkout is complete, check `get_billing_status` once, and obtain fresh confirmation before publishing.
