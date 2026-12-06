# Continuous tour: Workspace, account mode and completion notifications (V1.48, V1.36)

Moved word for word from `continuous-tour/SKILL.md` (runbook V1.61). Which rule wins, and where every version lives: the SKILL.md section "How this skill is organised".

## V1.48 — Workspace, catalog and account mode (ACTIVE)

- Resolve tools against the connected Bull Estate server's live namespace and schema. Prefer the Bull Estate workspace for the whole workflow where the required capability and parameters are supported; its catalog includes Seedance 2.5 Flash, Kling 4.0 Omni and ElevenLabs Music v2.5. Verify exact inputs, limits and current quotes before use; use another connected workspace only when necessary and with explicit disclosure of the transfer and separate credits. A listed capability is not an end-to-end quality regression pass.
- The account's Review/Auto setting is user-controlled. Read it with `manage_account`; never claim to change it through that read-only tool. In Review, present the actual design gallery, quote and provider approval action in the proper order. In Auto, obtain explicit scope/cost approval before paid work; never silently change account mode.

## Mandatory Seedance completion notification (1.36)

- [ ] After every Seedance generation, send an explicit chat update at the first opportunity when the assistant receives a verified terminal result (`completed` or `failed`), without requiring the user to ask for status. A completed media card alone does not satisfy this communication rule. In an active workflow, use the actual completion event or `check_job` for dependent work according to the tool contract; do not poll merely to duplicate a live viewer.
- [ ] For completed jobs, state the project/segment, status, playable media or permanent URL, actual credits when reported, whether visual QA has been performed, and the next action. For failed jobs, state the verified error and any reported charge/refund, and obtain approval before a paid retry. Do not describe queued, approval-required or running work as completed.
- [ ] If multiple jobs settle together, report each job once and avoid duplicate alerts for the same job ID. For sequential continuous tours, report completion before proceeding with QA and the next dependent generation. The next clip still requires the actual accepted final frame and the existing budget gate.
- [ ] Capability boundary: the rule applies whenever the assistant receives a terminal event or checks status. It does not establish a background process, webhook, push notification or guaranteed alert while the chat is closed. Only claim autonomous notification when a supported, configured event or monitoring mechanism has actually been verified; otherwise disclose the limitation and use the viewer/chat status. Never promise unsupported background work.
