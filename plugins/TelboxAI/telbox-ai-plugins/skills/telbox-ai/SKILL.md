---
name: telbox-ai
description: Milestone walkie-talkie, card, and silent check-ins plus phone approval gates on Telbox for OpenAI Codex. Use when the user asks to link Telbox, send milestone updates to Telbox, enable walkie mode, wait for mobile instructions, or approve risky commands from their phone.
---

# Telbox AI for Codex

Connects Codex to your **Telbox** mobile app as a named **Codex** Connected Bot over `https://api.telbox.ai/mcp`:

1. **`telbox_connect`**: When Telbox is disconnected, call it with `wait_for_approval=false`. Show the connection card or the consent link and matching code returned by the tool. Ask the user to review the request and tap **Allow** in Telbox.
   When they confirm, call `telbox_status` to finish that same connection. If it is still pending, ask them to check the original request. Start a new connection when the original request has expired. If the user declines, stop.
2. **`telbox_status`**: Check OAuth token status, active bot ID, check-in mode (`silent` | `card` | `walkie`), and local TTS engine.
3. **`telbox_configure_checkin`**: Switch between `silent` (log-only), `card` (summary and tappable choices), and `walkie` (spoken briefing generated locally plus a written summary).
4. **`telbox_checkin`**: Report major milestones or pause (`expect_reply=true`) until the developer replies on Telbox. Pass the current Codex chat UUID in `conversation_id` when available so phone replies can return to that chat. For Android, supply the card choices in `options`. On iPhone, the developer can also type a reply.
5. **`telbox_request_approval`**: Gate deploys, schema drops, or force pushes on an explicit 4-character confirmation code (`APPROVE <code>` / `REJECT`) from the developer's phone.
6. **`telbox_draft_message`**: Prepare a draft for one of the user's own Telbox chats, only when they ask. Nothing is sent: they approve, edit or reject it in Telbox. It works only for chats they picked for this bot (Telbox: Settings, Connected apps, this bot, Draft messages); call it with no arguments to list them.
