---
name: telbox-ai
description: Milestone walkie-talkie, card, and silent check-ins plus phone approval gates on Telbox for OpenAI Codex. Use when the user asks to send milestone updates to Telbox, enable walkie mode, wait for mobile instructions, or approve risky commands from their phone.
---

# Telbox AI for Codex

Connects Codex to your **Telbox** mobile app as a named **Codex** Connected Bot over `https://api.telbox.ai/mcp`:

1. **`telbox_connect`**: Zero-CLI sign-in! Call this whenever `authenticated: false` to pop open the Telbox consent page (`#user_code=...`) in the default browser and complete RFC 8628 device authorization (`wait_for_approval=true`).
2. **`telbox_status`**: Check OAuth token status, active bot ID, check-in mode (`silent` | `card` | `walkie`), and local TTS engine.
3. **`telbox_configure_checkin`**: Switch between `silent` (log-only), `card` (summary and tappable choices), and `walkie` (spoken briefing generated locally plus a written summary).
4. **`telbox_checkin`**: Report major milestones or pause (`expect_reply=true`) until the developer replies on Telbox. Pass the current Codex chat UUID in `conversation_id` when available so phone replies can return to that chat. For Android, supply the card choices in `options`. On iPhone, the developer can also type a reply.
5. **`telbox_request_approval`**: Gate deploys, schema drops, or force pushes on an explicit 4-character confirmation code (`APPROVE <code>` / `REJECT`) from the developer's phone.
