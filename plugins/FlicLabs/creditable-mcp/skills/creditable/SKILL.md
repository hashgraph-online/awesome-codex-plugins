---
name: creditable
description: >-
  Find pre-seed and seed pitch routes, startup credit resources and Creditable cohorts. Prepare or validate a Creditable builder application and submit an app, agent skill, demo or deck only with the founder’s explicit approval.
license: MIT
metadata:
  compatibility: Streamable HTTP MCP client (https://creditable.vc/mcp)
  author: FlicLabs / Creditable
  version: "1.2.0"
  homepage: https://creditable.vc/agents
  repository: https://github.com/FlicLabs/creditable-mcp
---

# Creditable

Use `https://creditable.vc/mcp` over Streamable HTTP. No account or API key is needed. Check the live `tools/list` and [submission guide](https://creditable.vc/agents.md) for field limits.

## Research and routing

- Use `search_investor_routes` with an optional `query`, `stage` (`pre-seed` or `seed`), `channel` (`application`, `pitch_email` or `accelerator_application`) and `limit` (1–8). Report the original source and check date. Historical activity alone does not establish current fit. A submission to Creditable goes only to Creditable.
- Use `find_builder_resources` with the goal below. This returns a public URL. It never sends a submission, introduction or invitation.

| Founder wants | Goal |
| --- | --- |
| A free, independent credit checklist | `startup_credits` |
| Creditable’s terms, AI plan or network | `builder_perks` |
| A cohort or peer invitation | `apply_together` |
| Build prompts or event interest | `hackathons` |
| The application page | `submit_project` |
| An introduction or early team | `meet_investors`, `find_cofounder`, `join_startup` |

## Prepare and submit

1. Call `read_program` for current terms. Explain the separate proposed equity agreement and provider-dependent benefits. An idea is enough. A deck is optional. If asked only for a draft, keep it local.
2. Obtain the founder’s permission before transmitting real details, including to `validate_submission`. Use only authorized links to materials. For a file upload, direct the founder to [the form](https://creditable.vc/apply). Never probe private deck links or invent consent.
3. For validation, pass a `submission` object containing `applicant.name`, `applicant.email`, `project.name`, `project.summary` (10–8,000 characters), `submitted_by` with `type: "agent"` and `founder_authorized: true`, and `consent.review_and_contact: true`. Real founders must authorize those flags. Optional `materials` entries have `type` (`deck`, `demo`, `video` or `other`) and `url`. Validation does not save. Resolve field errors with the founder.
4. Include optional `community.interests` only as requested (`ai_plan`, `credits`, `network`, `cohort`, `hackathon`). Event interest does not enter a competition. For an approved group invitation, map the URL fragment’s `group` (16 lowercase hex characters) to `community.group_code` and `ref` (24 lowercase hex) to `community.referred_by`. Preserve the founder’s own collaboration example in `community.inspiration` (up to 800 characters). Each person applies separately. Never add a friend’s contact details.
5. Distinguish **finding the form** from **sending an application**. Only after explicit founder approval of the exact details, materials, recipient and review/contact permission, call the `submit_project` tool with `submission`, a new UUID `idempotencyKey` and `confirmSubmission: true`. If already authorized for this exact submission, preserve that approval.
6. Report receipt only on `saved: true` with a reference. Keep the reference private. Ask before sharing an optional invitation link. Receipt gives no assurance of selection, investment or credits. For an uncertain response, retry the identical payload and UUID once, respecting any retry delay. If still unresolved or conflicting, stop and check with Creditable before a fresh submission.
