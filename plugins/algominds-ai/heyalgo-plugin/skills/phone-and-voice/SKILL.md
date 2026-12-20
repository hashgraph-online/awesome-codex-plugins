---
name: phone-and-voice
description: >-
  Set up and operate HeyAlgo Telnyx SMS, SMS Reply Agent, and LiveKit GPT-Live
  1.1 AI Voice calling with 10DLC/UK compliance, TCPA written consent checks,
  opt-out footers, phone DNC enforcement, and explicit user confirmation before
  every purchase, text, call, or number release. Use when the user asks to set
  up SMS lines, configure the SMS reply agent, or place/configure AI voice
  calls.
---

# Operate Telnyx SMS, SMS Reply Agent & AI Voice Safely in HeyAlgo

Follow this workflow when setting up or running phone, SMS, and AI voice workflows on endpoints that expose HeyAlgo telephony tools (excluded from `/api/mcp/openai` and `?profile=research`):

1. **Audit telephony readiness & compliance first**:
   - Call `get_telephony_status`, `get_phone_account`, and `get_telephony_usage` to inspect terms acceptance, daily spend caps, US 10DLC brand/campaign or UK regulatory bundle status, and active `lines`/`connections`.
   - Call `get_sms_reply_agent` and `get_sms_growth_bridge_status` to inspect current SMS Reply Agent configuration.
   - Never assume a phone line exists before checking; `get_ai_voice_settings` requires a real `connectionId` from `get_telephony_status` / `get_phone_account`.
2. **Provision or release Telnyx lines only with explicit user confirmation**:
   - Guide compliance in order: `accept_telephony_terms` -> `register_telephony_brand` + `register_telephony_campaign` (US 10DLC) or `register_uk_telephony_bundle` (UK) -> `sync_telephony_compliance`.
   - Search available inventory with `search_phone_numbers` (`countryCode`, optional `areaCode`). Always show the exact number, upfront and monthly credit cost, and wait for explicit user confirmation before calling `buy_phone_number`, `configure_phone_line`, or permanently releasing a number via `release_phone_number`.
3. **Configure the SMS Reply Agent (draft/review mode by default)**:
   - Inspect defaults with `get_sms_reply_agent` and tailor with `update_sms_reply_agent` only on request:
     - Persona & tone (`personaName`, `personaRole`, `systemPrompt`), company context, and booking CTA (`bookingLink` or calendar slot booking).
     - Natural response pacing (`preBookingMinSec: 90`, `preBookingMaxSec: 210`, `postBookingMinSec: 120`, `postBookingMaxSec: 270`, `maxTurns: 6`).
     - Keep `autoSend: false` (draft/review mode) unless the user explicitly asks to enable live `autoSend: true`.
   - Monitor live conversations via `list_sms_reply_threads` and `list_phone_inbox`.
4. **Configure and run LiveKit GPT-Live 1.1 AI Voice calls safely**:
   - Once an active line `connectionId` exists, inspect `get_ai_voice_settings` and configure greeting, script, voice, and guardrails with `configure_ai_voice_agent`.
   - **Mandatory TCPA / consent gate before any call**: Always call `check_ai_voice_eligibility` for the target number first. If express written consent is not yet recorded and the user confirms verifiable express written consent exists, log it with `record_ai_voice_consent` before calling `start_ai_voice_call`.
   - Review call logs, recordings, and transcripts with `list_ai_voice_calls` and `get_ai_voice_call`.
5. **Enforce phone DNC, opt-outs & explicit target previews strictly**:
   - Keep `appendOptOutFooter: true` ("Reply STOP to opt out") on cold SMS steps.
   - Inspect suppression state with `manage_phone_dnc(action: "list")` and suppress any STOP/opt-out request immediately with `manage_phone_dnc(action: "suppress")`.
   - Always show the exact recipient(s), phone line, and message/script and obtain explicit user confirmation before calling `send_sms`, `send_mms`, `place_phone_call`, `start_ai_voice_call`, or `call_gtm_assistant`.
