---
name: triage-inbox
description: >-
  Inspect HeyAlgo replies across Master Inbox (and phone/SMS threads when
  exposed), classify prospect sentiment, suppress opt-outs immediately via DNC,
  and save concise reply drafts for human review. Use when the user asks to
  check replies, triage their inbox, or draft follow-ups.
---

# Triage Replies Safely in HeyAlgo

Follow this workflow when reviewing prospect replies across HeyAlgo channels:

1. **Load Master Inbox (and phone threads when exposed and requested)**:
   - Call `list_conversations` (pass `unreadOnly: true` when asked for unread replies) to inspect inbox threads and render the Master Inbox view.
   - Check `list_sms_reply_threads`, `list_phone_inbox`, and `list_ai_voice_calls` only when exposed and when the workspace uses phone/SMS.
2. **Read full thread context & enforce opt-outs immediately**:
   - Call `get_conversation_thread` for selected threads to inspect full message history, sender identity, and contact flags (opt-out, bounce, DNC).
   - Call `get_ai_voice_call` for any voice call needing transcript/outcome review (when exposed).
   - Never draft or send follow-ups to opted-out, bounced, stopped, or DNC prospects. When a prospect asks to opt out, unsubscribe, or stop receiving messages, suppress them immediately via `add_dnc_entries` (and `manage_phone_dnc(action: "suppress")` for SMS/phone when exposed).
3. **Classify and save reply drafts for review**:
   - Update intent labels with `classify_reply` (`positive`, `objection`, `out_of_office`, `not_interested`, `referral`) using the inbound `replyId`.
   - Save concise, human-sounding booking or objection-handling responses with `save_reply_draft` (direct booking links belong here once a prospect replies positively).
   - Never discard existing drafts (`discard_reply_draft`) without showing the draft target and getting user confirmation.
4. **Confirm before live sends or enabling automatic replies**:
   - Keep replies as drafts (`save_reply_draft`) and keep Reply Agent in draft/review mode (`campaignMode: "review"`, `autoSend: false`) unless the user explicitly asks to enable automatic replies for named campaign(s). Never enable `enableAllActiveCampaigns: "automatic"` without showing all affected active campaigns and getting an explicit yes.
